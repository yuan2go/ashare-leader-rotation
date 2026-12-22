# R54 复核

在仓库根目录使用 Python 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1。保持断言开启，固定单线程。只读本地数据，输出在仓库外的全新目录。不得运行原包内脚本。没有下载、密钥或交易依赖。

## 输入

- EV 为本地证据父目录。R34-verified 包含 assets.csv.gz、universe.csv 与 21 个代码的 npz。由 [R42 摘要](../R42/inputs.sha256) 核验 23 项，使用 [R44 隔离表](../R44/report/bar_review.csv)、[R50 代码组别](../R50/report/coverage.csv) 及 data/calendar.csv。
- EV/ALR-R01-R53-review-20261222/amount-audit.csv 为上轮 110 键清单。EV/R53-diagnostic 下需要 sources.json、panel.parquet、features.parquet。后者是本地 R53 增补 f75fc8d 生成的私有无标签特征底稿，包含价格、同行背景及分钟控制。本次按固定摘要复用，并核收盘、波动与隔离。未重建旧行业篮子或重新拟合旧模型。仅克隆公开仓库无法复算私有样本。
- LAKE 指向 Alpha Lake 的 data/lake。使用 step1b_catalogs 下 0c4932fcbede084b 和 8ba027d4663de16e 两个目录后缀，sidecars 下 moneyflow、sw2021_industry 的 is、oos 分区，以及相邻 data/raw/tushare_sidecars/moneyflow 下原始响应和索引。ALR 指向保存 data/pit_csi300/compiled/pit_membership_monthly.csv 的本地工作区。原始数据和逐行输出不发布。
- [本次摘要](report/manifest.json) 给出输入与本地输出 SHA-256。raw.json 仅留本地，逐份记录 20 份原始响应的 SHA、取得时间和行数。审计读取两个时期合计 552 个清单成员，含历史名单、日线、换手、行业及资金流。源文件身份匹配不能独立证明时间戳。公开 JSON 和 CSV 使用 LF。manifest 的 artifacts 保留本机原始摘要，public_lf 记录统一换行后的发布摘要。

## 命令

先设置环境变量 R54_EV、R54_LAKE、R54_ALR，分别为上述三个既有目录的绝对路径。脚本在输出目录内拒绝覆盖已有锁。例中 OUT 必须尚不存在。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R54'
$ev = $env:R54_EV
$lake = $env:R54_LAKE
$alr = $env:R54_ALR
$out = Join-Path $ev 'R54/reproduction'
function Invoke-R54Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R54 exit $LASTEXITCODE" }
}
Invoke-R54Python scripts/check_integrity.py
Invoke-R54Python "$r/test_r54.py" -v
Invoke-R54Python "$r/audit.py" $ev $lake $alr $out
Invoke-R54Python "$r/fit.py" prepare $ev $out
foreach ($phase in @('dev','eval')) {
    Invoke-R54Python "$r/fit.py" $phase $ev $out
    Invoke-R54Python "$r/score.py" $phase $ev $out
}
Invoke-R54Python "$r/crosscheck.py" $ev $out
Invoke-R54Python "$r/venue.py" $lake $out
Invoke-R54Python "$r/verify_report.py" $out
```

未提供私有输入时可单独运行 python -B research/muyuan/R54/test_r54.py 和 python -B research/muyuan/R54/verify_report.py 检查合成样本与公开汇总。不得以此替代真实样本复算。

## 复算细节

1. audit.py 将超限标志、时钟和隔离写入独立派生表，private-gaps.parquet 仅用于本地异常核对。公共 audit.json 为日键数量，eligible 尚未排除任一大档无成交。features.lock 另存各股真实有效数和错位滞后。
2. fit.py 的 BASE 在 R53 日线与行业 18 项上加 5 日收益标准差、(高−低)/收、turnover_rate_f、负 20 日复权收盘与换手率相关，以及 L、S 和小中超大成交占比的滞后均值。L 和 S 按 Alpha Lake Step 7A 的档位合计定义，价换手参考 Step 4。资金时钟应用本轮额外滞后。错位在过去有效观测序列内回看每股固定的 21–60 条，三臂共用可用键。开发训练前确认 Z 在资金控制矩阵上增加一维秩。主敏感性均不改原标签。整日口径排除 20 同业任一超限，牧原不得反向决定同业可用性。
3. 先封存开发预测、训练折与功效，再按年封存评价预测。评分单独启动。所有损失同股日等权，空日仍在重抽日历。diagnostics.json 中 skill、placebo、区间及分组改善均为比率，乘 100 显示百分比。coverage 每行为牧原标志、风险数、可用数。drop_i 和 drop_sector 分别剔除样本最多的日期和一级行业，平手取排序最小。R54 单假设，Holm 等于单项 p。功效仍使用四项首位阈值。
4. crosscheck.py 读取独立的 R34 复权路径，以价格水平跨越指数屏障重新生成标签，检查 16 组的成熟数、正例、相对误差和错位改善。对两层主模型直接索引循环样本，复核 6 个区间及单侧诊断 p。venue.py 为评分后的来源分析，按共同三日可比键核查市场广度，不回流预测。
5. 本次完整执行上述核心流程退出 0。只对派生汇总和合成逻辑作公开测试，不包含正式回放、CI、下单、基金或大宗事件预测。冻结引擎与三份输入锁实测通过。engine.py SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。未生成新的 stock_issues、etf_issues 或 production_replay。
