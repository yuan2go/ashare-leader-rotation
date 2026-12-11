# A 股 PIT 数据底座

Step 1A 提供 Arrow 契约、PIT 规则、Parquet 快照、DuckDB 查询入口与有限额的 Tushare 探针。Step 1B 增加中证 500 与中证 1000 日频和业绩事件的分块计划、可续采原始回执及月度验收。研究起点为 2016-01-01，交易时钟统一为 `Asia/Shanghai`。中证 500 与中证 1000 的成分证据供赛道 B 的滚动多因子、赛道 C 的业绩事件与 ORJ，以及后续的市场广度风控插件使用。

## 运行

```sh
uv python install 3.11
uv sync --locked
uv run python -B -X utf8 -m pytest -v tests/
uv run python -B -X utf8 scripts/probe_tushare_lake.py
```

将 `.env.example` 复制为本项目的 `.env`，在本机配置 `TUSHARE_TOKEN` 和可选的 `TUSHARE_HTTP_URL`。下面这条命令允许访问行情网关。单次最多尝试 35 次，关闭请求重试及重定向。探针只写两份脱敏报告，不落盘行情正文。无 `--fetch` 时只检查配置，并保留已有的实测报告。

```sh
uv run python -B -X utf8 scripts/probe_tushare_lake.py --fetch
```

## Step 1B 分块采集和验收

新的历史采集使用下文的分年回填入口。以下单月命令保留给既有回执复核与官方权重层。

每次规划指定一个自然月内的日期窗口。默认从本地回执生成计划，`--build` 从本地回执按所选成分层级验收。显式 `--fetch` 每次最多尝试 35 次，跳过已有回执的块。每个请求及其字段、参数、采集时钟、供应商原始行和 SHA-256 一起写入 Git 忽略的 `data/raw/step1b/<archive>/`。重复采集原始版本需要另设 `--archive` 保存。

```sh
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31 --fetch --max-requests 35
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31 --build
```

- 历史重建默认使用 `monthly_lagged_proxy`。程序按指数检查成分数、权重和及交易月末，再选择目标月份之前最近一份完整归档。Parquet 保留源日期、原快照哈希及层级。源权重仅用于历史月末描述，`source_asof` 为空。
- `--index-evidence data/raw/index_releases.json` 选择 `daily_official_weightnextday`。证据条目含 `index_code`、`snapshot_date`、`effective_from`、`valid_through`、`published_at`、`snapshot_sha256` 和 `source_ref`。程序校验哈希及唯一有效区间，并要求在会话当天北京时间 09:15 前已发布。
- 证券名录保留沪深上市、退市、暂停三种状态。回溯标注的北交所记录分开计数。有正式代码变更证据的证券以当日有效代码归档。只有两条原始日线的开高低收、昨收、成交量和成交额完全一致时才去重，原始回执和去重行哈希保留在审计记录中。沪深成交量按手转股，成交额按千元转元。停牌记录须有全日停牌证据。活动成分缺板价会阻断验收。
- 历史重建同时采集沪深日频、成分更名公告和全市场 `stock_st`。DuckDB 自动注册 `v_rule_mid_small_universe`，按上月末全市场总市值降序取第 301–1800 名，再按当日风险警示、全日停牌和开盘前已满 120 个交易日的上市资格筛选。市值并列时按证券代码稳定排序。
- 预告和快报先按公告日窗口采集。若快报区间回执混入窗外公告，改用单日 `ann_date` 请求。财报披露按实际披露日和公告日双路径收录。日期级事件归到下一交易日开盘，财报披露有多个修订日期时按最晚已知日期准入。同事件同日的内容冲突会阻断验收。
- 通过验收后发布到 `data/lake/step1b/` 的独立不可变快照目录。离线验收不调用网关。2016 年 1 月的覆盖、请求限额和快照校验见 [正式验收摘要](reports/step1b_jan2016_acceptance.md)。

### 2016–2026 历史回填

回填默认离线。`--estimate` 根据已归档回执计算基础请求量。`--compare-legacy` 把已有的 2016 年 1 月逐日事件回执投影为报告期切片，独立运行新入库规则。该对账不向供应商验证报告期接口。

```sh
uv run python -B -X utf8 scripts/backfill_step1b.py --start-year 2016 --end-year 2016 --estimate
uv run python -B -X utf8 scripts/backfill_step1b.py --month 2016-01 --compare-legacy
```

预算确认后可启动或续跑同一范围。`--max-requests` 是每次进程的 HTTP 尝试预算，每个网关批次最多 35 次。`--rate-limit-sec` 指定两次请求开始之间的最短间隔。即使没有断点，`--resume` 也可启动首次回填。

```sh
uv run python -B -X utf8 scripts/backfill_step1b.py --start-year 2016 --end-year 2016 --max-requests 500 --rate-limit-sec 0.35 --fetch --resume
```

- 校验通过的回执跨月、跨年复用。日历固定使用 2015-11-01 至 2026-12-31 的主日历和一段上市年龄预热日历。证券名录按 L/D/P 归档，更名按固定年度窗口归档。
- 事件从 2015Q4 起按报告期缓存。预告和快报用 `period`，财报披露用 `end_date`。触及上限或网关明确告知还有数据时才扩展偏移页。页面内容重复、报告期错配或必要回执不可用时，当前验收停在相应数据块。
- 预告和快报用公告日，财报实际披露用 `actual_date`，三者统一在下一交易日 09:30 准入。`modify_date` 的原始修订记录保存在回执中。实际披露之后的修订不会推迟该次披露，晚到的预约信息也不会写入较早版本。[Tushare 财报披露字段定义](https://tushare.pro/document/2?doc_id=162)
- 达到预算、遇到 429 或传输错误时，程序保存断点并返回退出码 75。续跑跳过所有已归档回执，重新尝试尚无回执的请求。每个自然月通过后发布快照和校验报告，年末汇总完整自然年，完成所选范围后生成统一目录。`register_parquet_views(path)` 先校验主清单，再注册 DuckDB 只读视图。
- 断点位于 `data/raw/step1b/backfill_state/`，全年与跨年目录位于 `data/lake/step1b_catalogs/`，发布路径记录在对应验收报告里。每次回填冻结 `--as-of`，尚未完成的月份单列为延后处理。更新未完成报告期的数据时使用独立的原始档案版本。
- [已核验代码变更表](src/alpha_lake/verified_code_changes.json) 是自动去重的依据。对 OHLCV 与昨收、成交额完全相同且一方缺板价的其他证券，只记录为待核实候选，原有板价验收规则继续执行。候选按月汇总在 `reports/unverified_code_change_candidates.json`。

[2016 年预算](reports/step1b_backfill_2016_budget.json) · [2016 年 1 月离线对账](reports/step1b_backfill_jan2016_reconciliation.json)

### 2016 年度验收与夜间接力

全年回填结束后，离线运行年度验收。命令逐月核对清单，验证年度 DuckDB 主键、244 个交易日、成分层级和沪深板价，并记录各报告期的实际网关分页结果。

```sh
uv run python -B -X utf8 scripts/audit_step1b_2016.py
uv run python -B -X utf8 scripts/backfill_step1b.py --start-year 2017 --end-year 2026 --estimate
```

在本机终端启动对应系统的接力脚本。每轮预算为 1,500 次，单批最多 35 次，请求间隔 0.35 秒。日志追加到 `data/raw/step1b/backfill_logs/backfill_<year>.log`。

```powershell
pwsh -NoProfile -File ./scripts/run_backfill_unattended.ps1 -StartYear 2017 -EndYear 2026 -MaxPasses 0
```

```sh
bash scripts/run_backfill_unattended.sh --start-year 2017 --end-year 2026 --max-passes 0
```

`MaxPasses=0` 表示本次终端运行不限制轮数，正数限制整个运行的轮数。只有退出码 75 会自动续跑，连续 429 采用 10、20、40、60 秒退避。其他失败立即停止并保留日志。接力按完整自然年处理，尚未结束的年份返回 75 并等待下次启动。需要单独查看未结束年份的已完成月份时，使用 `backfill_step1b.py`。

[2016 年度实测验收](reports/step1b_2016_full_year_acceptance.md) · [2017–2026 基础请求预算](reports/step1b_backfill_2017_2026_budget.json)

### 2016 年板价与研报诊断

`--diagnostics` 默认逐证券比对已缓存的同日未复权日线和有效双板价。单次显式诊断计划为 28 个请求，覆盖 2016 年首个开市日和 12 个月末开市日，以及一只股票的研报字段样本。增加 `--full-year` 会把核查范围扩到全年的开市日，仍按相同硬上限分批续查。

```sh
uv run python -B -X utf8 scripts/run_step1b.py --diagnostics
uv run python -B -X utf8 scripts/run_step1b.py --diagnostics --fetch --max-requests 28
```

研报 `np` 按接口文档记录为预测净利润（万元）。当前诊断检验有限数值和供应商更新时间相对报告日期的分布。归母口径及单条版本的历史首次可见时点需要原始研报和收包档案才能准入。离线重算报告另存为 `_offline` 版本。本阶段分钟线等待权限。

## 三层契约

| 层 | 数据集 | 存储分区 |
| --- | --- | --- |
| 1 | `instruments_all` | `exchange` |
| 1 | `pit_index_members`、`raw_daily_bars`、`daily_basic`、`daily_stk_limit`、`pit_st_status`、`trading_sessions` | 交易日 `year/month` |
| 2 | `events_forecast`、`events_express`、`events_disclosure` | 公告日 `year/month` |
| 3 | `raw_bars_5m`、`intraday_exec_slices` | 交易日 `year/month` |

Arrow 元数据记录契约身份、版本、来源、主键、分区和时区。日期使用 `date32`，时钟用上海时区的微秒时间戳。价格用元，标准化成交量用股、成交额用元。采集层应查明来源单位后转换。历史日线和分钟线落盘都使用未复权价。相对复权只在计算时按标的使用当时可用的最近因子，停牌缺价不向前填充。

日历需覆盖公告、可见性时钟及其下一交易日。分钟事件取有据可核的最晚时钟。09:15 前可进入当日开盘；此后进入严格晚于事件的当日窗口，14:15 起归次一交易日。日期级事件最早为公告日后首个交易日开盘。历史重构可缺少未观测时钟，不补造实时收包；实时行需要供应商收包、首次见证和准入时钟。

分钟柱统一记录柱结束时点。独立开盘见证才可为 09:30 提供价格。后续切片使用已经结束的柱以及此前连续竞价累计额和 VWAP。缺柱时累积值标记缺失。缺板价和缺价格分别报告，封板布尔位在证据不足时为空。无板行必须具有来源证据。

## 快照查询

`alpha_lake.catalog.write_partition` 接收使用 `alpha_lake.schemas.SCHEMAS` 构造的 Arrow 表。写入时检查列类型、空值、主键及日期或交易所分区，成功后原子发布新文件。分区路径如 `data/lake/raw_daily_bars/year=2025/month=06/part-000.parquet`。

`create_snapshot_manifest(root)` 在已停止写入的快照目录生成 `snapshot_manifest.json`。它记录创建时间、内容标识及每个文件的路径、行数、日期范围与 SHA-256。快照发布后用新目录写下一个版本。`verify_snapshot_manifest(root)` 遇到缺失、额外文件、字节差异或分区不一致即失败。`register_parquet_views(root)` 验证快照并创建内存 DuckDB 的不可更新视图。视图直接读 Parquet；查询期间应保持该快照目录只读。

## 探针口径

[探针报告](reports/probe_tushare_lake.md)按实测样本区分权限、字段、空集与截断风险。2016 年板价为空不能推导为无板，2025 年存在也不能证明中间年份完整。月度成分抽样不等于每日成分或公告时点审计。研报预测和分钟数据的权限、时钟、口径及覆盖都需要后续抽查确认。Step 1A 未采集或回补生产行情。

接口背景参见 [指数成分](https://tushare.pro/document/2?doc_id=96)、[历史日线](https://tushare.pro/document/2?doc_id=27)、[每日板价](https://tushare.pro/document/2?doc_id=183)、[每日停复牌信息](https://tushare.pro/document/2?doc_id=214)、[业绩预告](https://tushare.pro/document/2?doc_id=45)、[财报披露计划](https://tushare.pro/document/2?doc_id=162)、[券商盈利预测](https://tushare.pro/document/2?doc_id=292) 和 [历史分钟行情](https://tushare.pro/document/2?doc_id=370)。
