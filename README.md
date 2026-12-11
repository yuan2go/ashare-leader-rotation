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

每次规划指定一个自然月内的日期窗口。默认从本地回执生成计划，`--build` 从本地回执与成分发布证据验收。显式 `--fetch` 每次最多尝试 35 次，跳过已有回执的块。每个请求及其字段、参数、采集时钟、供应商原始行和 SHA-256 一起写入 Git 忽略的 `data/raw/step1b/<archive>/`。重复采集原始版本需要另设 `--archive` 保存。

```sh
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31 --index-evidence data/raw/index_releases.json --fetch --max-requests 35
uv run python -B -X utf8 scripts/run_step1b.py --start 2016-01-01 --end 2016-01-31 --index-evidence data/raw/index_releases.json --build
```

- 成分先按指数和月份下载，核对 500/1000 个唯一成分和权重和。离线计划报告提供候选权重快照的 SHA-256。用于准入的本地 JSON 是数组，每条包含 `index_code`、`snapshot_date`、`effective_from`、`valid_through`、`published_at`、`snapshot_sha256`、`source_ref`。研究者须用独立公告核定发布时间及有效区间并保留来源。程序核对快照哈希和时钟，逐日要求在北京时间 09:15 前已发布且区间唯一覆盖当日。
- 证券名录分上市、退市、暂停三种状态，触及上限时再按交易所拆分。日线、因子、日指标、板价及停复牌按交易日分块，再按证券核查目标成分缺口。深沪日线成交量按手转股，成交额按千元转元。停牌记录须有全日停牌证据。板价缺失继续阻断活动成分验收。ST 状态须有公告日早于该会话的更名区间。
- 业绩预告和快报按公告日窗口采集，触及上限时缩短窗口，VIP 权限受限时按有资格的证券补采。财报披露以实际披露日和公告日双路径收录，仅有预约时间的记录不产生财报事件。日期级公告用下一交易日开盘准入，按该会话的成分资格过滤。同事件同日内容冲突进入验收阻断项。原始公告日作为稳定的修订排序键，历史重构保留采集回执，不回填实时见证。
- 验收通过后发布到 `data/lake/step1b/` 的独立不可变快照目录。未经核证的成分、截断未解、主动交易标的板价缺失或事件版本冲突会返回阻断报告。验收不调用网关。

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
| 1 | `pit_index_members`、`raw_daily_bars`、`daily_basic`、`daily_stk_limit`、`pit_st_status` | 交易日 `year/month` |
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
