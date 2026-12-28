# R83 复现与解释边界

仓库根执行，Python 3.11，NumPy、pandas、PyArrow、SciPy 沿用 [R82](../R82/reproduce.md)，打开断言并锁定单线程。以下为 PowerShell 示例。EV 指向本地证据根，O 为新私有目录，REF 为手册表 04。公开仓库不含私有快照，无输入时只能复查派生表与合成用例。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R83"
python -B scripts/check_integrity.py
python -B "$n/data83.py" $EV $REF $O
python -B "$n/fit83.py" $EV $O dev
python -B "$n/score83.py" $O
python -B "$n/fit83.py" $EV $O eval
python -B "$n/report83.py" $O "$O/report"
python -B "$n/test83.py" $O "$O/report"
python -B "$n/review83.py" $O
git diff --no-index -- "$n/report" "$O/report"
```

仅核已提交结果时运行 `python -B research/muyuan/R83/test83.py`。私有测试此时跳过。每步要求退出 0。报告、底稿和账本分离。开发预测、输入和开发功效以摘要冻结，评价读取前核锁。R83 没有接入任何下单或资金接口。

## 输入与隔离

- EV/R34-verified 对 [R42](../R42/inputs.sha256) 中 r34 的 23 个摘要。五分钟数据来自 21 个 npz。沿用 [R44](../R44/audit.py)，先用当日日开盘除以首根开盘缩放分钟尾收，偏差不超过 0.005 元，成交量偏差不超过万一。牧原分钟与日线的绝对复权基数不同，不能直接相减。隔离原 19 键后，前 20 个完整同槽交易日才进入量基准，上午和下午各留 21 个可观察起点。
- EV/R62/v3 两份 parquet 复用当时全量同行覆盖和 common 门槛，市场排除原池，同行排除本股和牧原。EV/R54/v1/governed.parquet 按 R54 原锁和 eligible、两大档非空处理。金额半总额比日线偏离超过 1% 则缺测。资金使用市场日 t−5 至 t−1，分母为八档买卖额之和，不是单边成交额。行业回填和供应商重构数据均无完整首版时点。
- EV/R79/v1 复核原始响应、Alpha Lake 摘要和当时对账计数。牧原使用该链的因果复权与资金记录，和 R54 有效重叠行的净额比逐行比对。R34 外延日无分钟信息不补。原 140 行按日期、涨跌、结算和标签对表 04。特征窗口用个股可交易日，行业、预算、资金和滞后对照用市场日。停牌不补价格。模型截止 2026-06-30，之后只有已见案例。
- 末端先按完整路径裁剪，结果窗口须在各自阶段内成熟。窗口跨界的预测可占误报预算，不计评分。附表原口径可显示期外结算，只用于回顾。全日历以 60 个可交易日成熟，单次尝试以 20 日成熟，训练另设 60 个市场日隔离。当天确认的底不算提前。滞后天数在全市场日历上记录，若遇停牌，匹配仍按个股可交易日。

## 如何核对表格

- cases、paths 和 factors 为事后描述。after 指 20 日期限，persist 为严格持续底，worst 取次开至第 20 日每日收盘相对次开的最小收益。MY_unresolved 仅保留锚点加偏移日仍未结算的尝试，也受事后选择影响。auc 为正例高于负例的概率，并列计半，不以结果翻转方向。peers_Y20 按限时标签，不与原无限期结果拼接。
- summary 的 attempt 是首次反弹共同样本，wide 只需日线与市场行业背景。clock 和 clockwide 是全日历同类版本。A 的 1、37 日滞后控制也要求齐全。Z 只加 A，J 加全部四组。训练使用固定惩罚，交叉熵总和加 5 倍斜率平方和。内层扩窗以未见年份的原始 logit 作自变量，截距不罚、斜率惩罚系数 1 的逻辑校准。优化遇机器精度停滞时对同一目标用牛顿步复核梯度。取校准后内部预测第 90 百分位。分箱与评价期校准斜率只用于审计。
- folds 按股票列出外折行数、校准支持与最近成熟日编号。相同训练折不得相加。support 只表示外折及校准的数量条件。未达正式支持的历史诊断仍须满足协议中的诊断下限。power 中零行时 0 为未达门槛的占位，非功效估计。tests 的 p、holm8、bound95 只是历史诊断，strict_p 才表示正式裁决。deletions 按有符号最大增益日、行业及年删除。其余臂不参加择优。
- alerts 只列成熟报警，paired 对两臂按股截至共同误报数。clock 的事件数为合格预测能触及的不同底。full 另按极值日起有完整 60 日且在 60 日内确认的全部底统计，含当天直跨两线的机会。attempt 的 full 为所有限时成功尝试。shifts 同步循环平移 Z−B，再与原日期 B 的残差比较，列出重叠样本数。稀疏尝试日重合很少，只作为负控，不是显著性检验。
- 文件摘要见 [audit.json](report/audit.json)。单股与同业按原身份分别统计。未跑正式股票、ETF 工作区，stock_issues、etf_issues、ETF 覆盖和 production_replay 未评价。
