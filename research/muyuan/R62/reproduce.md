# R62　复现、勘误和年度交接

[主报告](README.md) · [协议](protocol.md) · [明细表](tables.md) · [源文件与制品摘要](report/manifest.json) · [核验结果](report/crosscheck.json)

## 历史复算

仓库根目录，沿用 [R60](../R60/reproduce.md) 与 [R61](../R61/reproduce.md) 的证据目录和 Python 3.11 研究环境。EV 含 R34-verified、R53-diagnostic、R54–61 各封存目录，须有 R60/v1/recheck 和 R61/v1 起始记录。ALR 指有历史日历和指数名册的主项目，LAKE 指 Alpha Lake 的 data/lake。原包不公开分发。输出须为全新私有目录。实测 CPython 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1、scipy 1.17.0。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$r = 'research/muyuan/R62'
$ev = $env:R62_EV
$lake = $env:R62_LAKE
$out = Join-Path $ev 'R62/reproduction'
function Invoke-R62Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw 'R62 failed' }
}
Invoke-R62Python scripts/check_integrity.py
Invoke-R62Python "$r/verify62.py"
Invoke-R62Python "$r/test_r62.py"
Invoke-R62Python "$r/inputs62.py" $ev $lake $env:R62_ALR $out
Invoke-R62Python "$r/fit62.py" $out dev
Invoke-R62Python "$r/power62.py" $out
Invoke-R62Python "$r/fit62.py" $out eval
Invoke-R62Python "$r/score62.py" $ev $out
Invoke-R62Python "$r/decision62.py" $ev $out
Invoke-R62Python "$r/exposure62.py" $out
Invoke-R62Python "$r/bridge62.py" $ev $lake $out
Invoke-R62Python "$r/supply62.py" stage $ev $lake $out
Invoke-R62Python "$r/forward62.py" init $out
Invoke-R62Python "$r/forward62.py" audit $out
Invoke-R62Python "$r/check62.py" $ev $out
```

无参数 verify62.py 只需标准库。首次归档才加私有目录参数，要求 report 不存在，且账本只有初始化。公开 JSON 采用 LF，私有摘要按原字节。复算按解析值比较，浮点末位、开账时间和网关状态不作字节一致要求。登记前后没有改变正式引擎、政策或输入锁。

## 方法和勘误

- inputs62 递归校验既有证据、R61 起始链和分区摘要。基础向量为 [R60 的 M2](../R60/protocol.md)，实际特征列表见 manifest。市场先剔除全部原池，行业对市场做同期差值。投影只在训练期估计。I 的输入为 B、M 新列和行业残差，J 为 B 加原行业差值。raw 为不做条件投影的完整输入。fM、fI 仅移动新增组，dM、dI 迟一个完整市场日。标准化及惩罚使 raw 与 I 即使具有近似相同的线性张成空间也可能产生不同预测。
- 两个代理层按年扩窗，剔除牧原、目标和历史曾属留出行业者。训练至少 1000 行且 E 及两终点正负各至少 50。E 是十日内任一收盘对起点的绝对对数变化 ≥1.5σ√10，σ 为截至决定日的 20 日对数收益样本标准差。评价至少 100 决定日、E 和目标正负各 100、至少三行业和三年，事件另需至少 100 可评首发、三行业和三年。开发 728 日，评价 870 日。投影后按原逻辑损失和 0.05 倍非截距平方和训练。R61 的一对一首发、预热分位和占额规则不变。模型选择不使用牧原。
- 评分表中的 market 比较 M 对 B，industry 比较 I 对 M。复用 R61 的成对字段，hit2 / hit4 和 unique2 / unique4 各指前层 / 后层。groups 每组数组依次为首发数、不同日期数、前层命中、后层命中、召回差、等日权召回差、同捕提前差中位和漏报记零平均提前差。kind、market、joint 分别为同行同步、全市场广泛冲击和组合。unknown 不替换为低风险。事件日标签只作解释。
- 抽样单位是决定日或首发日，含空日。开发以 3% 对 1% 或对应百分点、首位 0.05/32，正态与模拟取较小值。评价按中心化单侧检验、基本区间、20/60/120 日同步重抽，按同层 32 项 Holm 0.05，原轮结论不改。去最大日期和行业按样本量。等误报截尾使用事后信息，不得转用作交易规则。
- 模拟账本逐股逐日保存总权益、持仓市值、佣税、滑点、有符号开盘成交额（以上均为分）、受阻、整手受限、减仓请求、已减仓及尚未建仓标识。第一个可买开盘买入可负担的百股，价格按限价条件检查，单边 2bp 或 7bp 成本另计。卖股数为当时等效股数除以 200 向下取整再乘 100。每笔现金、佣税、滑点按分取整。现场判断只依赖开盘和此前状态。持仓市值以等效份额乘当日收盘与复权因子计算，缺失时沿用最近复权收盘估值。无跨股调拨，现金零息。组合回撤用含初始资本的逐日收盘权益，波动为日简单收益样本标准差乘 √242。权益折算忽略真实分红到账和零股处置，模拟不保证成交。
- exposure62 是额外事后归因。对同一持有账本和零息现金按初始权重 α 混合，二分求解使全期平均股票市值占比相同的 α。只对账本线性混合，不重下整手订单。全期权重有未来信息，不能作为可执行基准。check62 独立按有符号成交额反算股数，重建现金及市值，另从 R34 反算标签、警报和日期重抽。
- **勘误记录**。初版 v1 的功效锁误引输入锁，评价进程拒绝启动。v2 修正为开发预测锁，功效与 v1 完全一致。首次评分调用旧轮函数时依赖 M3 列，已改为直接比较指定概率列。v2 首版模拟持仓估值误把元当分，结果全部作废。v3 逐文件校验后复用相同预测与评分，修正为分并重算全部账本，独立复核通过。跨源对账时统一日期精度为纳秒。已保留旧私有记录，仅 v3 为有效交付。

## 前瞻数据和年度切换

实际私有工作目录为 EV 下的 R62/v3。历史重建和新账本严格隔离。R61 不改写。新版本从零预热，单股、单层、单模型、单终点计算。

1. 原始数据与补缺。R34 assets.csv.gz 为原池股价及复权因子来源。湖端通过 R59 的读取器核对证券、日线、申万一级、ST、停牌和日限价。bridge62 从原始数据独立复原 52 列，比较与主样本重叠的合格行。stocks.parquet、market.parquet、eligibility.parquet 存在私有 staging 下，stock_only.parquet 是缺市场环境的个股尾段。重建模板的 common 全为 false。不能仅通过改该标记启用。
2. 只读联网命令为 supply62.py probe 后接 ALR 根、Alpha Lake 根、私有工作目录。调用仓库原生 HTTPS 客户端，不打印凭据。起始 2026-12-01，截止运行前一天。先查 trade_cal、样本 daily 和 adj_factor。三项均有数据后再按原池抓取其余股价与因子。每次单独保存原始回执和状态，不自动接入已认证链。该探测不能替代全市场及历史行业数据源。12 月 24 日两套本机配置的三项都返回 2002。没有证据确认具体拒绝原因。仍需经授权恢复数据服务并提供有版本的全市场日线、资格、行业、日历和 R60 同键资格。
3. 入账命令为 forward62.py ingest 后接私有工作目录、EV 和已核验的批次 JSON。沿用 [R61 凭证字段](../R61/reproduce.md)，同名 .receipt.json 绑定批次和源证据摘要。sessions 从 2026-11-20 起覆盖到当前已确认交易日，必须与已写前缀一致。时间用带时区 ISO，纯日期按日末，四时钟、生效日和许可时间必须已到。ANNUAL 和 FORECAST 还需上游完整性与共同资格核验，凭证中 complete_market 和 r60_eligibility_verified 均为真。程序验证摘要和声明，不能替代独立审计。按批次留存带凭证原件。
4. 这两种批次都要在证据文件中包含三份 Parquet。stocks 含 date、code、h、l、c、f、suspended，从 2026-08-06 锚点覆盖到批次日，停牌无价格，接续时按锚点统一因子基准。market 为沪深市场从不晚于 2026-06-01 开始的逐日历史，含 trade_date、ts_code、close、adj_factor、is_suspended、is_st、is_suspended_at_open、list_date、delist_date、l1_code。eligibility 包含锚点后各交易日每一层每只股票的 date、code、layer、common，后者为经过上游核验的共同可用布尔值。日期列用时间戳，股票代码保留前导零。
5. kind 为 ANNUAL 时，仅 2027 年收取一次有 full_year_complete 和 training_verified 证明的 2026 年完整年度批次，按年末已成熟标签重新训练，模型摘要入链，绝不直接启用 candidate.json。kind 为 FORECAST 时，要求当年模型已登记，day 等于当前交易日，北京时间 15:00 至 20:00 收取，市场行与原池齐全，一日一批。新行业映射、缺证、重复和迟到均拒绝。kind 为 OUTCOME 时引用 forecast 序号和 code，附 t−19 至 t+11 的 31 个 dates、close，按 R61 结算，迟到不改历史。未知路径不释放额度。仅在收到合格数据后才产生新记录。
6. forward62.py audit 后接工作目录检查顺序、时间、链头、协议及模型。单机哈希链不能替代外部时间戳及链尾托管。未设置定时任务，未运行未来年度的真实批次，未签发 T_lock。年末资格、源版本、第一批实到时间和后续连续性仍需独立验证。
