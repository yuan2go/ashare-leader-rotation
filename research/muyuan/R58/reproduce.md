# R58　复现与证据核验

[研究报告](README.md) · [先行协议](protocol.md) · [输入和制品摘要](report/manifest.json) · [复算记录](report/crosscheck.json)

## 数据和命令

在仓库根目录运行，启用断言。实测 Python 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1。公开仓库可以运行 test_r58.py 和不带参数的 verify58.py。完整重算需要未公开的本地授权数据。

- EV 沿用 [R57 原料](../R57/reproduce.md)，包括 R34-verified、R53-diagnostic、R54/v1、R55/v1、R56/v1、R57/v2。ALR 为包含 data/pit_csi300/compiled/pit_membership_monthly.csv 的主项目。LAKE 是 Alpha Lake 的 data/lake。输出目录必须位于仓库外且尚不存在。
- 读取 R42 摘要固定的原始价格和 21 个分钟文件。收盘按当日因子复权。R44 收盘冲突日留缺，隔离分钟日不合成。R54 治理资金使用原超限置缺、滞后一日和 20 日至少 15 条条件。R57/v2 的原始摘要、R55 面板和 R56 派生制品按历次清单核对。
- ALR 日历及 Alpha Lake 的两套 step1b_catalogs、sw2021_industry 和 moneyflow 清单沿用 R57 锁。重读日线、ST、停牌、daily_basic、名册和行业分区，逐文件比 SHA-256 与行数。收盘后北京时间 20:00 为假设决策时点，原件公开、供应商可见、系统首次取得、质检完成取最晚，另须满足生效与许可时间，日期精度按 23:59:59。当前历史快照无法逐日证明所有时点。文件夹名 oos 不构成自然样本外。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R58'
$ev = $env:R58_EV
$out = Join-Path $ev 'R58/reproduction'
function Invoke-R58Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R58 exited $LASTEXITCODE" }
}
Invoke-R58Python scripts/check_integrity.py
Invoke-R58Python "$r/test_r58.py" -v
Invoke-R58Python "$r/market58.py" $ev $env:R58_LAKE $env:R58_ALR $out
Invoke-R58Python "$r/features58.py" $ev $out
foreach ($phase in @('dev','eval','minute')) {
    Invoke-R58Python "$r/fit58.py" $out $phase
    if ($phase -ne 'minute') {
        Invoke-R58Python "$r/score58.py" $out $phase
    }
}
Invoke-R58Python "$r/diagnostics58.py" $out
Invoke-R58Python "$r/fit58.py" $out ablation
Invoke-R58Python "$r/attribution58.py" $out
Invoke-R58Python "$r/check58.py" $ev $out
Invoke-R58Python "$r/verify58.py"
foreach ($k in @('results','power','diagnostics','attribution','crosscheck')) {
    $a = Get-Content -Raw -Encoding utf8 "$out/$k.json"
    $b = Get-Content -Raw -Encoding utf8 "$r/report/$k.json"
    if ($a.Replace("`r`n","`n") -cne $b.Replace("`r`n","`n")) {
        throw "inspect numeric differences in $k"
    }
}
```

首次归档时才给 verify58.py 传 OUT，生成五个汇总文件和清单，拒绝覆盖已有 report。私有制品哈希使用本机原字节，公开 JSON 统一 LF。精确文本比较要求相同依赖和线程，跨环境检查须区分浮点舍入和实质差异。

## 实现细节与结果索引

1. market58.py 复用 R57 的逐日读取器。沪深代码按 00、30、60、68 开头筛选。先限定可交易、上市与 ST 资格并排除研究池，后查当日和前 20 个市场日复权收益覆盖。市场分位是直接比较当前五日压力与之前 252 日的有效历史值。市场状态首次可用为 2016-12-06。两层均以 R50 固定研究池为目标。固定按组留出，回填按申万一级留出、二级算同行。
2. features58.py 逐股计算 EWMA、日线和分钟 HAR、R/D/C。R55 u0 与重新读取的 48 槽路径逐项核对，日内第一槽开到收，后续收盘到收盘。HAR 三项是日方差与过去 5、22 个交易日日方差的简单均值，滚动窗需完整。EWMA 方差在缺日后重新预热，不插值。历史校准对 EWMA、HV20 两种机械基准分别计算，使用可得的连续价格路径，不要求该历史日曾发出本轮模型预测。t 时最近一条误差使用 t−11 的预测和 t−10 到 t−1 共十个收益。过去 60 个决定日中有效少于 45 个即缺失。每组原值与交互同移，不循环至未来。
3. fit58.py 的 Z 复用 R57 H4 扩展设计并加入 X/W、日线 HAR、EWMA 和市场项。按每年首日截尾，训练仅取截至上年末已成熟的完整标签。剔除目标、牧原和历史曾属留出行业的股票。每折仅用训练均值及总体标准差，截到 ±5，半均方误差加 0.05 倍非截距平方和，预测下限 0。采用 R57 的多设计矩阵求解。开发和评价分别封存，预测文件不含评价标签。分钟辅助折和事后消融沿用主比较的完整资格，分钟折额外要求三个日内 RV 尺度可用。所有开发折最小训练量 3,333，日线评价折 13,265，分钟评价折 7,938。
4. score58.py 的 H1–3 比较 Z→R→RD→RDC 逐步增量，H4–6 同时比较 Z→RDC。高估、低估门槛仍为各自基线损失的 1%。按市场日同步循环分块，包含无极端样本的空日。60 日为主，20、120 日敏感性。区间为基本区间，单侧统计以 0.99 倍基准损失减扩展损失作中心化检验。模拟和正态开发功效取较低者。历史诊断 p 与正式缺证据占位 p 分列。结果的 year、sector 三列为样本量、组内改善和去组后改善，drop_i、drop_sector 按样本量最大剔除。clean 仅删除评价时 t 到 t+10 与 2024 年 10–11 月相交的行。结果比例乘 100 后为百分数。
5. diagnostics58.py 中 hv、ew、har、harRV 分别为 HV20、EWMA、日线 HAR 代理和分钟 HAR-RV。Zrv 和 ZrvAll 是分钟共同历史下的加入分钟基准及其校准模型。high、low 是全体股日平均的正负误差平方部分，mse 为两者之和。均值、偏差和 MAE 乘 100 为日对数百分点。bins 按每年基准预测排序，同分按日期、代码，按五档合并年度。hot、cool 比较五日与六十日波动，slower、faster 比较个股和市场的短长比，均在极端市场内。常态和极端期不混用分母。
6. attribution58.py 是见到 H2、H3 结果后的说明性对照。原 Z 和 RDC 预测重估后逐条检查一致。ZC 为单加 C，RC 为加 R 和 C。每个对照的三项依次是总、高估、低估损失改善。year 中 share 是年度基准损失占全期极端样本的比例，contribution 是以相同全期分母计算的年度改善贡献。未以事后结果替换主规格。

## 核验记录

- 八项合成测试通过，涵盖 EWMA 重启、市场覆盖、分位历史边界、t+11 成熟、截断一致性、跨侧损失、基准嵌套与 Holm。check58.py 从 R34 价格比独立重算 V，直接提取 t−11 至 t−70 误差复核 252 条序列，复查市场分位。用取模索引复核 36 组区间和 p，核对 48 个改善率、180 个基准损失和 38 组单独回归，容差 1e−10。单独回归限于两层 2025 年首个留出折。市场数据源本身未由另一个供应商独立核实。
- 数据核验、特征、拟合、评分、对照、复算、合成测试、汇总与冻结检查最终退出码均为 0。三份输入锁一致。engine.py SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。
- 仅运行研究脚本。未执行 CI、双端回归、生产回放或实际交易，未生成新的 stock_issues、etf_issues、ETF 覆盖或 production_replay 结果。
