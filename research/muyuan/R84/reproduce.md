# R84 复现与审计

[原方案](protocol.md) 登记于 b984f9d，[趋势中段补充](trend_protocol.md) 登记于 bae12c9。后者在已见原试验汇总后独立登记。原 24 项和预留的 4 项都未调整。两个方案都使用已看过的历史。状态为 DRAFT_NOT_LOCKED，新增自然 OOS 为 0。

## 环境和输入

仓库根运行，启用断言，保留 LF。实测 Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、PyArrow 23.0.1、SciPy 1.17.0，依赖沿用 [R82](../R82/reproduce.md)。[输入摘要](report/audit.json) 包含两份冻结引擎、三份输入锁、原协议和私有中间产物身份。公开复核可在安装依赖后直接运行 `python -B research/muyuan/R84/test84.py`，仅跳过私有数据回放。

完整运行须先设置 PowerShell 变量 $EV 为私有证据根、$O 为仓库外尚不存在的输出目录。原始行情、面板、模型预测和本地凭据均不入库。每步检查退出码为 0 后继续。最后的差异比较以相同依赖及文件编码为准。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R84"
python -B scripts/check_integrity.py
python -B "$n/data84.py" $EV $O
python -B "$n/fit84.py" $EV $O dev
python -B "$n/score84.py" $O
python -B "$n/fit84.py" $EV $O eval
python -B "$n/score84.py" $O "$O/report"
python -B "$n/entry84.py" $EV $O "$O/report"
python -B "$n/trend84.py" $EV $O "$O/report"
python -B "$n/review84.py" $O
python -B "$n/test84.py" "$O/report" $O $EV
git diff --no-index -- "$n/report" "$O/report"
git diff --no-index -- "$n/review.html" "$O/review.html"
```

- data84 按 [R83](../R83/reproduce.md) 核对 R83/build/panel.parquet、原 cases.csv 和 R34-verified/assets.csv.gz。R79/v1 沿用牧原原始开盘、权益、限制价和日历的身份核对。R54/v1/governed.parquet 及 R62/v3 下的 lake、FIXED_ONLY、REVISED_PROXY 三份 parquet 均核哈希。分钟路径和治理后资金从 R83 面板复用。未更新数据版本。
- 20 股评价期逐日核对 ALR 开收与 Alpha Lake 未复权开收，用 ALR 的复权因子还原毛路径，叠加开盘限制。牧原独立留出，单独使用 R79 的因果复权及原价现金账。FIXED_ONLY 和 REVISED_PROXY 分开报告，首见、许可和修订证据未齐，严谨 PIT 仍为 INCONCLUSIVE。
- fit84 与 score84 依次封存开发预测、功效、评价预测。复用 R83 标准化、留行业年度扩窗和内层前推校准，标签成熟与 60 日隔离同时满足。训练、阈值与校准均排除牧原。统一 s+5 比较，模型按决定日入窗，事件按观察日入窗，完整路径不得跨评价边界。历史低支持拟合只供诊断。
- 同步市场日循环块长 60，另报 20、120，各 10,000 次。相对 Brier 改善按 100 × (1 − 新损失 / 基准损失)，事件召回差按百分点计。基本区间及中心化单侧检验遵循原协议。每种块长独立列 24 行，另留四项 p=1 做 Holm 28。样本数、功效、跨行业年份、删除检验和正式 PIT 门槛见原协议。

## 事件、账户与趋势中段

1. entry84 以首次反弹 s 为共同起点。八种规则各保留 140 行，原标签不随买点改变。共同 s+20 和入场起等长 20 个交易日的再破低各有独立分母。未成交计零，路径未成熟留空。match84 的对照按等待日分层，剔除先前已触发者与次开受限者，按有双边样本的触发数加权。R 的对照仅限首次破低后 1 至 3 日、未下破 0.97L 且未触及上界者，可能仍在 L 下方。相同等待时间和随机同频均为描述性对照。
2. cash84 复用 R78 成交函数。40 万元为本轮牧原独立研究账户，100 股整手，双边佣金各 2.5bp、每笔至少 5 元。卖税在 2023-08-28 前为 10bp，之后 5bp。计红利、送转、开盘限价，滑点 2bp，另测 7bp 或双边额外迟一日。未模拟排队、账户专属税费和冲击。固定期限账户在 s+20 收盘决定退出，正常最早 s+21 开盘成交。连续账户有持仓时不叠加，独立事件允许重叠。
3. trend84 在整个日历运行，信号只在收盘后可见。未决订单不重复下单，开盘买入受限取消、卖出受限顺延。评价期从空仓开始，指标可读此前历史。完整账户包括未处于上涨波段时的所有损益。早期补充实现的延迟情景误在次开执行，已修正待成交日期，新增双边日期断言并重算。正常与高滑点未用延迟结果。
4. 对波谷 a 至波峰 b，设 W = log(Cb/Ca)，中段为 [0.2W, 0.8W]。每个交易日把此前最高收盘至今日新高的对数增量截在此区间，再按开盘价分开隔夜与日内两部分，分别乘对应持仓标记，合计除以 0.6W。另算实际持有的隔夜与日内有符号对数收益之和除以 W。前者量参与程度，后者计回撤，二者都不代表账户净收益。趋势补充没有独立预测检验资格。
5. review84 将派生表嵌入单文件 HTML，可离线筛选。test84 核对原事件身份、因果前缀、标签、成本到分、延迟、涨跌停、账本衔接、参与度、校正和预警预算。两次生成的 29 个报告文件一致。本轮未执行正式 50 股或 ETF 回放，未测 stock_issues、etf_issues、etf_coverage 和 production_replay，未改变正式配置。
