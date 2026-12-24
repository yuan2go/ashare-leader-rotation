# R56 复现、统计与勘误

[协议](protocol.md) · [研究报告](README.md) · [文件摘要](report/manifest.json) · [40 组终点的复算记录](report/crosscheck.json)

## 一　私有输入

在 ALR 根目录运行，保持断言开启。本次 Python 3.11、numpy、pandas、pyarrow，与 R55 同一环境。读取 R54 和 R55 既有 Python 函数，无需下载包中的程序。以下 EV、LAKE、ALR 为环境变量指向的本地目录，OUT 必须全新且位于仓库外。

- EV/R34-verified 持有 R42 清单锁定的 assets.csv.gz、universe.csv、21 个 npz，EV/R53-diagnostic 持有 features.parquet、panel.parquet、sources.json。R54/v1 需要 extras.parquet。EV/R55/v1 需要 [R55 manifest](../R55/report/manifest.json) 列示的本地原始制品，包含 panel.parquet 和 eval.parquet，逐项检查摘要。公开报告 LF 和本机原摘要分别记录，不能只靠克隆代码还原私有输入。
- LAKE 是 Alpha Lake 的 data/lake。核对两套 step1b_catalogs、sw2021_industry 与 moneyflow 清单。peers.py 基于 R55 截面逻辑重读日线、ST、停牌、名册与申万分区，对照原组统计。其余资金控制复用 R54 和 R55 的封存特征，1% 超限行置缺、滞后一日、过去 20 个交易日至少 15 条。ALR 是保有 data/pit_csi300/compiled/pit_membership_monthly.csv 的主项目路径。行业和指数调整信息仍为代理。
- 日高、低、收乘同日因子。R44 收盘冲突日整行无效，分钟隔离不扩展到可用日线。本轮没有重新使用分钟变量。日期和行业信息不足不插值。时钟按北京时间 t 日 20:00，四时钟要求见原协议。行业外控制、行业内冲击和同日压缩只在日终构造，标签到 t+11 后且路径完整才能入训或评分。

## 二　命令

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R56'
$ev = $env:R56_EV
$lake = $env:R56_LAKE
$alr = $env:R56_ALR
$out = Join-Path $ev 'R56/reproduction'
function Invoke-R56Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R56 exited $LASTEXITCODE" }
}
Invoke-R56Python scripts/check_integrity.py
Invoke-R56Python "$r/test_r56.py" -v
Invoke-R56Python "$r/data56.py" $ev $lake $alr $out
Invoke-R56Python "$r/peers.py" $ev $lake $out
foreach ($phase in @('dev','eval')) {
    Invoke-R56Python "$r/train56.py" $out $phase
    Invoke-R56Python "$r/score56.py" $out $phase
}
foreach ($phase in @('prepare','score')) {
    Invoke-R56Python "$r/bridge.py" $out $phase $ev
}
foreach ($phase in @('prepare','score')) {
    Invoke-R56Python "$r/detail.py" $out $phase
}
Invoke-R56Python "$r/crosscheck56.py" $out $ev
Invoke-R56Python "$r/verify_report.py" $out
```

主预测不读取附加篮子或归因结果。peers.py 可与主流程并行，须在 bridge.py 前完成。verify_report.py 不带参数只查发布文件，带 OUT 则校验与私有复跑汇总一致。其 export 模式只向全新目录写五份白名单统计及摘要。没有私有数据时可运行合成测试和无参数汇总校验。内部账本、时间序列特征、行情、凭据一律不发布。

## 三　设计与口径

1. 读取 R55 两层全日面板。2016-12-09 起构造风险集，股票上市至少 120 日，收盘有效、近期 σ>0，剔除不合格状态。牧原不参与任何同行、市场分母和训练。固定层四组，申万回填层按二级比较、一级留出。训练包含曾跨入留出行业者的历史行也剔除。按每年首个会话截尾，只从过去计算真实标签，先封存开发期功效。预测文件只含预测、键和当时已知的压缩状态及历史区间。
2. 主检验以 [R55 基准](../R55/protocol.md) 的 40 项加组外 6 项和自身历史区间 6 项为 B*。上距为 log(窗口最高/Ct)，下距为 log(Ct/窗口最低)，压缩比的分子、分母都是对应高低对数差。P 的截面量为当日均方根、总体标准差、绝对收益达到此前 20 日日波动两倍的占比及各自五日均值。C 为四项压缩度量和六项交互。随机滞后按固定层先于回填层、代码升序、P 后 C 生成，不循环借未来。年初扩窗，训练内标准化和截尾，使用相同的非截距 0.05 正则，连续三列同时求解与三个单独岭回归等价。
3. 主统计为同键等权平方误差比。对 0.99 倍基线损失减扩展损失的均值中心化单侧检验。同步循环重抽完整 870 日含空日，截断最后一块，60 日为主，另报 20/120 日。基本区间为 2S 减重抽分位数。功效重抽开发损失 10,000 次，3% 对 1%，按首位 0.05/6 的模拟比例和正态近似取低值。分母无效不得通过。分组按年、一级行业，最大日期和行业按样本量分别删除，平手取排序最小者。
4. [results.json](report/results.json) 中 P/C 对应两组三项，A/U/D 为三个幅度，T 为任一侧达到固定 5 个对数百分点，up 为十日末收盘上涨。base、plus 分别是基准和扩展 MSE 或 Brier，skill、fake、delay、interval 均为比率，乘 100 后显示百分数。coverage 各行依次为是否牧原、风险数、共同键数，issued 只计合格训练折预测。regime 中的 first 先依据当时已发预测确定首入与冷却，再取已成熟项。该组不据此调整标签或主检验。
5. [attribution.json](report/attribution.json) 的四位依次为基准、留出、组内和组外，0 固定、1 回填。测试贡献为两层原差减共同测试差，训练贡献为共同测试差减共同训练及测试差。其余四项对 24 种替换顺序求平均边际差。独立校验使用子集权重 1/[4×组合数(3,k)]。组内及组外各含当日与五日均值，互换的是整组输入，所有混合组合只作解释。年度差按各年损失单独计算，不相加。追加的 detail.py 在每种外部替换背景内再用 3! 次序分摊三类变量，产生 64 个组合，检查全固定和全回填外部端点与原 16 组完全衔接。按月贡献用全期分母，分解不等于因果识别。
6. 同规模组的每次抽样对每个代码赋予稳定随机优先级，再按当日可用名册截取 K。固定池和申万母组均排除牧原和目标。前 120 市场日相关性至少 100 对，同分按代码。各组用同一批训练与评分键，按股、按日仅要求 K 一致，无择优拼接。均值特征仍为五个连续会话。对照使用原 R55 的 B 与组外 G，故与加入历史区间项的主检验并不等价。

## 四　核验记录

- 通过九项合成检查。独立从 R34 价格对数滚动求未来高低和收盘变化，校验 40 组终点、88 个改善值和 44 个区间与诊断 p，最大容差 1e−10。主统计用前缀和求块损失，复算用直接取模索引。
- **勘误**。首次复算发现 log(H/L) 与 log(H)−log(L) 在相等区间可差约 10⁻¹⁶。仅对描述性“未来区间更宽”将差值不超过 1e−12 视作相等。固定及回填层非压缩组各去掉两个舍入误报，46.4875% → 46.4722%、46.5977% → 46.5826%。保留本地原始汇总 before-tie-check.json。重读封存预测评分，逐项对比仅这两个比例改变，模型、主检验、样本和协议未改动。
- 数据核查、拟合、评分、归因、修正后复算和汇总校验均退出 0。脚本只读取原料。未执行 CI、双端回归、生产回放或真实交易，没有新增 stock_issues、etf_issues 或 production_replay。scripts/check_integrity.py 核对三份输入锁和两份冻结引擎，engine.py SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。
