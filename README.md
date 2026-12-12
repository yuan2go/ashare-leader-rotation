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
- 月末代理池从摘牌日起剔除有名录日期证据的证券。验收逐指数逐日核对有效成分数与摘牌剔除数之和，并保留原样本成员数。已核验的同一证券改码在生效日起沿用原权重切换到新代码。同一源快照同时含旧码与新码时阻断。规则市值池也从摘牌日起排除该证券。
- `--index-evidence data/raw/index_releases.json` 选择 `daily_official_weightnextday`。证据条目含 `index_code`、`snapshot_date`、`effective_from`、`valid_through`、`published_at`、`snapshot_sha256` 和 `source_ref`。程序校验哈希及唯一有效区间，并要求在会话当天北京时间 09:15 前已发布。
- 证券名录保留沪深上市、退市、暂停三种状态。回溯标注的北交所记录分开计数。有正式代码变更证据的证券以当日有效代码归档。只有两条原始日线的开高低收、昨收、成交量和成交额完全一致时才去重，原始回执和去重行哈希保留在审计记录中。沪深成交量按手转股，成交额按千元转元。仅全日停牌证据可解释无日线。
- 未复权日线成交量为正、开高低收有限且有效时，非全日停牌记录按 `retain_observed_daily_bar_intraday_halt` 保留日线。月报的 `session_issues[].observed_intraday_halts` 记录类型、时段、开盘限制及原始行哈希。明确全日停牌与成交冲突仍须核验。
- 从名录上市日起按交易日历跨月数五个会话。适用范围为 2019-07-22 起的科创板 `688`、2020-08-24 起的创业板 `300/301` 和 2023-04-10 起的沪深主板 `60/00`。有有效双板时沿用原值。首五日内已取得板价回执但缺有效双板时，记为 `unbounded / exchange_ipo_rule`，保留日线并禁止开盘撮合。第六日起及其他股票仍需有效双板或独立核验证据。
- 月报 `market_coverage` 分别统计 `sh_sz_ipo_unbounded_rows` 和 `sh_sz_notice_unbounded_rows`，合计为 `sh_sz_verified_unbounded_rows`。双边板价匹配率只计算适用日线。
- 历史重建同时采集沪深日频、成分更名公告和全市场 `stock_st`。DuckDB 自动注册 `v_rule_mid_small_universe`，按上月末全市场总市值降序取第 301–1800 名，再按当日风险警示、开盘停牌和开盘前已满 120 个交易日的上市资格筛选。市值并列时按证券代码稳定排序。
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

### 2019-01 至 2026-11 无人值守回填

以下两个入口按年接力，允许访问行情网关。每轮最多尝试 1,500 次，每批最多 35 次，请求间隔至少 0.35 秒。启动或续跑 2019-01 至 2026-11 共 95 个月，最后一年只处理 1–11 月。未指定截止月时按完整自然年处理。日志追加至 `data/raw/step1b/backfill_logs/backfill_<year>.log`。

```powershell
powershell.exe -NoProfile -File .\scripts\run_backfill_unattended.ps1 -StartYear 2019 -ThroughMonth 2026-11 -ContinueOnBlock -MaxPasses 0
```

```sh
bash scripts/run_backfill_unattended.sh --start-year 2019 --through-month 2026-11 --continue-on-month-block --max-passes 0
```

- `MaxPasses=0` 不限制轮数，正数限制整个运行的轮数。退出码 75 可续跑，连续 429 采用 10、20、40、60 秒退避。目标月尚未收官时脚本返回 75，等收官后再启动。
- `--continue-on-month-block` 只跳过回执采集完毕后未通过离线验收的月份。原始回执保留，明细见 `reports/backfill_blocked_months.json` 和对应月报。阻断月及包含它的目录不发布。其余月份跨年继续，结束时列出待核验月份并退出 2。其他错误如凭据无效、回执校验失败或磁盘故障仍会停止队列。
- 修复证据后，可按原断点范围离线复验。已经通过的月份仅核对快照，复验成功的月份从待核验清单移除。以下示例复验末年，完整年份改用同年的 `--start-year` 和 `--end-year`。

```sh
uv run python -B -X utf8 scripts/backfill_step1b.py --start-year 2026 --through-month 2026-11 --continue-on-month-block --resume
```

### 可选的早期快报刷新

此步骤独立于常规回填。第一条命令显式允许最多 5 次请求，每个报告期只取缺少的完整字段回执，保留旧版。去掉 `--fetch` 可离线检查，缺回执时返回 75。第二条命令仅从本地重投影 2016–2017，核对原有主键、时钟、已观测值和其他表，另存新快照。

```sh
uv run python -B -X utf8 scripts/backfill_step1b.py --refresh-express-periods 20151231,20160331,20160630,20160930,20161231 --fetch --max-requests 5
uv run python -B -X utf8 scripts/reproject_step1b_early_express.py
```

### 离线构建并核验 IS 和 OOS

```sh
uv run python -B -X utf8 scripts/audit_step1b_history.py --build-is-oos
```

所有目标月通过后，命令用独立的只读 Parquet 副本和 DuckDB 视图分别核验 IS（2016-01 至 2022-12）与 OOS（2023-01 至 2026-11）。如有已核验的快报重投影，优先使用。两目录按首次可交易日划分公告，窗口前的日历和月末市值仅供预热。命令核对主清单、主键、逐日覆盖和板价，输出路径见[总验收报告](reports/step1b_2016_2026_master_acceptance.md)。该操作不启动 Step 2 样本外回放。

[2016 年度实测验收](reports/step1b_2016_full_year_acceptance.md) · [2017–2026 基础请求预算](reports/step1b_backfill_2017_2026_budget.json)

### 2016 年板价与研报诊断

`--diagnostics` 默认逐证券比对已缓存的同日未复权日线和有效双板价。单次显式诊断计划为 28 个请求，覆盖 2016 年首个开市日和 12 个月末开市日，以及一只股票的研报字段样本。增加 `--full-year` 会把核查范围扩到全年的开市日，仍按相同硬上限分批续查。

```sh
uv run python -B -X utf8 scripts/run_step1b.py --diagnostics
uv run python -B -X utf8 scripts/run_step1b.py --diagnostics --fetch --max-requests 28
```

研报 `np` 按接口文档记录为预测净利润（万元）。当前诊断检验有限数值和供应商更新时间相对报告日期的分布。归母口径及单条版本的历史首次可见时点需要原始研报和收包档案才能准入。离线重算报告另存为 `_offline` 版本。本阶段分钟线等待权限。

## Step 2 离线策略研究

从本地 Step 1B 已验收目录读取 Parquet 和 DuckDB 视图。输出目录须为新目录，且在行情和快照目录之外。

```sh
uv sync --locked --offline
uv run --offline python -B -X utf8 scripts/run_step2_research.py \
  --snapshot-dir /path/to/ashare-alpha-lake/data/lake/step1b/2016-01-01-2016-01-31-cc5860a64f47bfec \
  --strategy all --universe index_proxy --mode smoke
uv run --offline python -B -X utf8 -m pytest -v tests/
```

- `--universe rule_pool` 切换到上月末市值第 301–1800 名的规则池。基准沿用指数代理池，按前一收盘的成分等权计算。缺价成员保留资金和最近可用估值，并在基准与广度报告中披露实际有效和沿用估值的成员数。
- Track B 用 5 个独立资金子仓各持 4 只、前 40 名缓冲、上市年龄和成交额过滤。指数成分和规则名次分别提供两条市值范围。选股优先保持 20 个不同标的，按全组合开盘市值执行 10% 买入上限。价格波动可令已有持仓超限。`--capital 2000000` 可作容量场景。
- Track C 对同证券和报告期按可见时钟只接纳首发证据。同日先后不明的首发和档案范围外的记录单列。快报 C1 的同比门槛为 30%。直接同比缺失时，用有限的当期净利润与正的上年同期净利润计算同比，并在信号中注明来源。C1 封涨停即放弃，C2 从反应日收盘筛选，次日开盘起两会话内有效。C2 的成交额须大于反应日前 20 日均值，倍率可由 `--c2-volume-multiple` 固定。持有期可由 `--hold-sessions` 设为 15 或 20。
- `--strategy track_bc_blend` 单独预演 B+C，`--blend-events c1|c2|c1_c2` 指定信号源，默认 C2。B 初始获得全部资金。事件优先使用账户闲置现金，资金不足时可减持当日到期的 B 子仓。事件袖子限 3 只，买入时合计与单票市值分别限账户权益的 30% 和 10%，单笔买入成交额至少 ¥20,000。事件卖出所得回流下一轮到期的 B 子仓。两个袖子共用撮合及持仓上限，现金划拨计入账本。
- 主场景按原始开盘价判断板价及停牌，再按每侧 7 bp 计入成本。压力场景重放同一信号，计划入场和轮换各加一会话并用每侧 14 bp。已入场事件的固定持有期自压力场景实际买入开始。物理股数按原始价和整手约束成交。持仓以因子比值计入经济敞口，平仓时单列代理结算，真实税费以未复权成交价计收。代理口径未单列个人红利税。
- 持仓在摘牌日或之后首个回放会话开盘按此前最后有效收盘价及复权因子模拟结算，资金返还原袖子。结算单列为 `delist_settlement`，不计入市场成交额。当回放范围内缺少有效收盘时，使用最后已知估值并标记依据。实际退市对价与结算时点须另核。
- Factor Court 以信号次日开盘至第六日开盘的动态复权收益为标签，只统计窗口内已成熟的标签。报告四个单因子与等权合成因子的 Rank IC、ICIR、四阶 Newey-West t 值、五分位年化超额和截面秩相关。组合统计检验采用配对 20 会话块内标签交换和 Holm 校正。P0-3 在每周第一个交易日取样，训练及验证标签均落在各自边界内，逐年报告相对 Log-Loss 改善及有效分母。每次运行生成 `report.md`、`report.json` 与成交账本。
- 默认 `is-only` 仅读取截至 2022-12-31 的月度分区。覆盖完整 IS 时，运行目录签发 `is_lock.json`。显式同时传入 `--run-oos --is-lock <IS 输出目录>/is_lock.json` 才会开始 OOS。参数、代码和 IS 分区指纹须匹配，保留原签发目录及其中的 `report.json`。OOS 用全新组合并沿用 IS 特征历史，P0-3 仅用已净化的 IS 标签拟合。首次放行会写 `.oos_started`，包含失败在内的后续运行均须保留该标记。
- 2016 年 1 月适合验证连接、时钟和账本，覆盖 20 个交易日。B 的波动要求 21 个收盘，C2 要求事件前 20 个交易日，P0-3 要求 252 日及验证期。该样本可报告 C1 订单和成交，缺少历史的路径须用独立合成测试验证。

### Step 3A 七年样本内双池基线

[双池结论与账本复核](reports/step3a_is_baseline.md) · [指数代理池裁决](reports/step3a_is_baseline_index_proxy/report.md) · [规则池裁决](reports/step3a_is_baseline_rule_pool/report.md)

从项目根目录复核时使用新的输出目录。下面的 PowerShell 命令只挂载 2016–2022 快照，校验主清单 ID 后才开始回放。研究脚本不加载网关配置。

```powershell
$snapshot = 'data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b'
$identity = 'c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c'
$run = Get-Date -Format 'yyyyMMdd-HHmmss'
foreach ($pool in 'index_proxy','rule_pool') {
    uv run --offline python -B -X utf8 scripts/run_step2_research.py --mode is-only --snapshot-dir $snapshot --expected-snapshot-id $identity --strategy all --universe $pool --capital 450000 --capacity-capital 2000000 --blend-events c2 --n-perm 999 --family-size 5 --output-dir "step2-output/$run/$pool"
    if ($LASTEXITCODE -ne 0) { throw "IS replay failed for $pool" }
}
```

- 两池使用同一滞后指数等权基准及广度。每池的五项主检验为 B、C1、C2、B+C 和 P0-3，使用 20 会话分块和池内 Holm 校正。200 万元档复用因子排序，独立按资金和整手约束生成轮换与成交，仅作容量对照。
- 成本分解按实际成交把当日佣金、过户费、印花税和滑点加回当日净权益，再除以前一日净权益，复利得到毛 CAGR。压力场景额外延迟一个会话，净收益差同时包含交易时点和成本变化。
- 每个账本逐日复算股份、成交现金流、退市结算和总权益。常规受限卖出逐会话重试，期末未成交继续列为待售。协同组合为事件临时筹资的减持仅当次有效，受限时单列。快报可衍生比例取首次可交易日在窗口内的全目录快报，另列通过当日入池、首发和增幅条件的 C1 信号数。

### Step 3B 七年样本内归因

[双池诊断结论](reports/step3b_is_diagnostics/findings.md) · [逐项归因报告](reports/step3b_is_diagnostics/report.md) · [机器可读结果](reports/step3b_is_diagnostics/report.json)

只读取指定的 2016–2022 独立目录和 Step 3A 已签发的报告、信号及账本。核对主清单、代码身份与每池 12 个输入文件的哈希。复核时指定一个新目录。

```powershell
uv run --offline python -B -X utf8 scripts/run_step3b_diagnostics.py --mode is-only --output-dir "step2-output/step3b-$(Get-Date -Format yyyyMMdd-HHmmss)"
```

Track B 按相同五日窗口比较有效样本、Q5、前四名、实际轮换目标和成交后子仓。逐日账户单独计算毛净 CAGR 与不同费用的拖累。C2 按实际买入的公告修订版本归属损益，按日核对持仓与退出，统计年度集中度和基准及截面风险暴露。两份 `*_observations.json` 保留匹配窗口和入场前特征，不改变策略和交易参数。

### Step 3C 七年样本内预注册验证

[预注册协议](docs/step3c_preregistration.md) · [双池结论](reports/step3c_is_validation/findings.md) · [逐项结果](reports/step3c_is_validation/report.md) · [机器可读结果](reports/step3c_is_validation/report.json)

仅在 2016–2022 双池 IS 上验证一项 Track B 持仓保留规则和一项 C2 同仓位、相近波动率与动量的配对归因。协议先于实验单独提交，保留 Step 3A 签发文件。两池四项主检验统一作 Holm 校正。复核时指定一个新目录。

```powershell
uv run --offline python -B -X utf8 scripts/run_step3c.py --mode is-only --output-dir "step2-output/step3c-$(Get-Date -Format yyyyMMdd-HHmmss)"
```

按阶段运行可依次指定 `--stage b`、`--stage c2`、`--stage report` 并共用同一个新目录。前两步保存信号、逐日账本和逐笔对照，最后一步校验文件哈希、公告时点及账本，生成双池报告。已存在的结果文件不会覆盖。

### Step 3D 事件超额稳健性

[预注册协议](docs/step3d_preregistration.md) · [双池结论](reports/step3d_is_robustness/findings.md) · [完整报告](reports/step3d_is_robustness/report.md) · [机器可读结果](reports/step3d_is_robustness/report.json)

使用锁定的 2016–2022 IS 和原 C2 成交，复核 3C 对照，再增加总市值、日均成交额和历史收益联动约束。该目录没有历史行业分类，无法确认行业中性。两池分别检验扣除对照后续公告影响区间的全期净差，以及剔除 2020、2021 后其余五年的净差。

```powershell
uv run --offline python -B -X utf8 scripts/run_step3d.py --mode is-only --output-dir "step2-output/step3d-$(Get-Date -Format yyyyMMdd-HHmmss)"
```

分阶段复核可在同一新目录依次运行 `--stage extract` 与 `--stage report`。前者写入四份逐笔证据和哈希清单，后者生成逐日差额、双池分解及检验结果。保留原 3A–3C 文件。

## 三层契约

| 层 | 数据集 | 存储分区 |
| --- | --- | --- |
| 1 | `instruments_all` | `exchange` |
| 1 | `pit_index_members`、`raw_daily_bars`、`daily_basic`、`daily_stk_limit`、`pit_st_status`、`trading_sessions` | 交易日 `year/month` |
| 2 | `events_forecast`、`events_express`、`events_disclosure` | 公告日 `year/month` |
| 3 | `raw_bars_5m`、`intraday_exec_slices` | 交易日 `year/month` |

`events_express` v2 保留 Tushare 的 `yoy_net_profit`（上年同期修正后净利润，元），并把 `yoy_dedu_np` 映射到 `net_profit_yoy_pct`（归母净利润同比，%）。两列均可空。旧回执按原请求哈希读取，旧快照在查询时将缺列投影为空。2016 年 1 月正式归档没有保存这两列。[Tushare 业绩快报字段定义](https://tushare.pro/document/2?doc_id=46)

Arrow 元数据记录契约身份、版本、来源、主键、分区和时区。日期使用 `date32`，时钟用上海时区的微秒时间戳。价格用元，标准化成交量用股、成交额用元。采集层应查明来源单位后转换。历史日线和分钟线落盘都使用未复权价。相对复权只在计算时按标的使用当时可用的最近因子，停牌缺价不向前填充。

日历需覆盖公告、可见性时钟及其下一交易日。分钟事件取有据可核的最晚时钟。09:15 前可进入当日开盘；此后进入严格晚于事件的当日窗口，14:15 起归次一交易日。日期级事件最早为公告日后首个交易日开盘。历史重构可缺少未观测时钟，不补造实时收包；实时行需要供应商收包、首次见证和准入时钟。

分钟柱统一记录柱结束时点。独立开盘见证才可为 09:30 提供价格。后续切片使用已经结束的柱以及此前连续竞价累计额和 VWAP。缺柱时累积值标记缺失。缺板价和缺价格分别报告，封板布尔位在证据不足时为空。无板行必须具有来源证据。

## 快照查询

`alpha_lake.catalog.write_partition` 接收使用 `alpha_lake.schemas.SCHEMAS` 构造的 Arrow 表。写入时检查列类型、空值、主键及日期或交易所分区，成功后原子发布新文件。分区路径如 `data/lake/raw_daily_bars/year=2025/month=06/part-000.parquet`。

`create_snapshot_manifest(root)` 在已停止写入的快照目录生成 `snapshot_manifest.json`。它记录创建时间、内容标识及每个文件的路径、行数、日期范围与 SHA-256。快照发布后用新目录写下一个版本。`verify_snapshot_manifest(root)` 遇到缺失、额外文件、字节差异或分区不一致即失败。`register_parquet_views(root)` 验证快照并创建内存 DuckDB 的不可更新视图。视图直接读 Parquet；查询期间应保持该快照目录只读。

## 探针口径

[探针报告](reports/probe_tushare_lake.md)按实测样本区分权限、字段、空集与截断风险。2016 年板价为空不能推导为无板，2025 年存在也不能证明中间年份完整。月度成分抽样不等于每日成分或公告时点审计。研报预测和分钟数据的权限、时钟、口径及覆盖都需要后续抽查确认。Step 1A 未采集或回补生产行情。

接口背景参见 [指数成分](https://tushare.pro/document/2?doc_id=96)、[历史日线](https://tushare.pro/document/2?doc_id=27)、[每日板价](https://tushare.pro/document/2?doc_id=183)、[每日停复牌信息](https://tushare.pro/document/2?doc_id=214)、[业绩预告](https://tushare.pro/document/2?doc_id=45)、[财报披露计划](https://tushare.pro/document/2?doc_id=162)、[券商盈利预测](https://tushare.pro/document/2?doc_id=292) 和 [历史分钟行情](https://tushare.pro/document/2?doc_id=370)。
