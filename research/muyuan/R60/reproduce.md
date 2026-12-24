# R60　复现、核验和结果字典

[主报告](README.md) · [先行协议](protocol.md) · [制品摘要及特征清单](report/manifest.json) · [独立复算](report/crosscheck.json)

## 运行环境与证据

在研究分支的仓库根目录运行。实测 CPython 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1、scikit-learn 1.7.2、scipy 1.17.0、joblib 1.5.2、threadpoolctl 3.6.0。后四项装在本机独立研究依赖目录。未调整主项目依赖。禁用优化模式，保留断言。年度内最多四个留出折并发，每折数值库单线程。公开包校验只需 Python 标准库。

沿用 [R59 的原件和派生文件](../R59/reproduce.md)。EV 为授权证据根，含 R34-verified、R53-diagnostic、R54/v1、R55/v1、R56/v1、R57/v2、R58/v1、R59/v2。ALR 指向带有 data/pit_csi300/compiled/pit_membership_monthly.csv 的主项目，LAKE 指向 Alpha Lake 的 data/lake。把三个路径分别放入下方环境变量。输出目录须为全新目录，历史锁和预测不可覆盖。私有原料、逐股路径、预测及折记录不得入库。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$r = 'research/muyuan/R60'
$ev = $env:R60_EV
$out = Join-Path $ev 'R60/reproduction'
function Invoke-R60Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw 'R60 failed' }
}
Invoke-R60Python scripts/check_integrity.py
Invoke-R60Python "$r/test_r60.py"
Invoke-R60Python "$r/verify60.py"
Invoke-R60Python research/muyuan/R59/lake59.py $ev $env:R60_LAKE $env:R60_ALR "$out/recheck"
Invoke-R60Python "$r/inputs60.py" $ev $out
Invoke-R60Python "$r/fit60.py" $out dev
Invoke-R60Python "$r/power60.py" $out
Invoke-R60Python "$r/fit60.py" $out eval
Invoke-R60Python "$r/score60.py" $out
Invoke-R60Python "$r/check60.py" $ev $out
```

首次归档用 verify60.py 加输出目录作为唯一参数，要求 report 目录尚不存在。已有公开报告时只运行无参数校验，再把重算的五份 JSON 与 report 同名文件按解析内容比较。不同数值库、CPU 或序列化版本可能改变末位或文件摘要。原件校验失败立即停止，不改锁。私有 JSON 使用系统换行，公开采用 LF，分别记录摘要。

## 分阶段核验

1. [上轮清单](../R59/report/manifest.json) 固定原始快照和上游版本。重读 408 个分区及所需的抽样、复权、资格列，重建外部名单和行情，比较 selection.parquet、raw_external.parquet、lake.lock 及 R59 全部 22 个制品的 SHA-256。复用 R59 的四张特征表，不重新挑外部股票。上游治理和原始输入见 [R54](../R54/README.md)、[R57](../R57/README.md)、[R58](../R58/README.md)。
2. inputs60 对每层验证特征分组恰好覆盖 R59 全集，每列只出现一次。生成原始、整组随机后移、严格迟一市场日三组输入。仅共同可用行参评。相邻增量的伪对照只移动新增组，算法对照让同层的两种算法使用相同偏移数据，各组沿用自己的偏移量。条件删除只去该组直接列，其他组中的相关代理保留。
3. 预测进程只把上年末已成熟历史用于拟合。M0 为同折样本频率。M1–M6 按协议顺序。A2、A6 为加性非线性，T2、T6 为浅树提升。分段项在原列标准化及截尾后取绝对值。L-BFGS-B 求惩罚对数损失，最大绝对梯度须小于 1e−7。日期、行业和股票代码仅用于划分、排除和统计。预测表不含真实标签、价格或成熟状态。锁依次覆盖输入、开发预测及折、功效、评价预测及折。
4. 评分进程接回路径。独立复算另读 R34 价格，按 R44 隔离收盘差异，另读重建的外部行情。用前移价格和累计峰值重算两个事件。复核各层首折 M0 和 M6，后者调用 R54 牛顿法。按每次实际抽到的日期频数重算置信区间及 p。用逐对胜负重算 AUC，用滚动触发总数、前序分位顺序统计量、逐警报查找未来首发重算事件。合成测试覆盖阈值相等、成熟边界、已知缺口、停发期、预警时点与峰值先后、并列和校正。

## 读表

- [主表](report/results.json) 的 coverage 依次给出风险集、共同可用、发出、成熟、未知与待成熟，events 是上游双侧 E 的正例数。年度数组为成熟行、股票、行业。contrasts 的 skill、fake、delay 均为相对 Brier 改善的小数。M1 对 M0，之后依次对前一层，A 和 T 对同号 M。桥接和外部的 M6 指简模加 11 个历史量，直接对简模 M2。去最大组以样本量判定，并列取排序第一组。代理 Holm 值只描述历史，正式 20 项缺 PIT 均占位 1。
- [开发功效](report/power.json) 的 power 是正态和模拟的较低值。[分组](report/groups.json) 中 year、sector、stress、normal、oct_nov 和 without_overlap 为行数与 S，without_year 为去相应年后的 S。压力分组沿用 R58，覆盖决定日，去重叠按完整标签路径。2026 年仅为部分年度。
- [诊断](report/diagnostics.json) 中 cross 与 timing 分别为同日和同股 AUC，正负不齐组跳过。conditional 为 M6 相对删去指定组的改善。events.first 统计该层全体股票在价格覆盖内、历史足够的首发，不先筛选股票交易资格。observable 要求有已预热、成熟且能覆盖该首发的决定日，distinct_dates 为这些事件涉及的市场日。issued 为发警数，alerts 为成熟警报，hits 为一对一命中，lead 按交易日，false242 以可评股票日为分母。冷却期从发出时起算，未知或待成熟警报也占用冷却期。空白统计以 null 表示。
