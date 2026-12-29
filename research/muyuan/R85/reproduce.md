# R85 复现与审计边界

父节点 d154c1ded97dbf2eebe104cf40b81d732146c133，事前登记见 [protocol.md](protocol.md)。从仓库根执行。使用与 [R84](../R84/reproduce.md) 相同的 Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1，启用断言并保留 LF。公开复核运行 `python -B research/muyuan/R85/test85.py`，仅私有输入回放跳过。交互复盘只依赖本轮公开派生数据，用 `python -B research/muyuan/R85/review85.py research/muyuan/R85` 可重新生成。

完整复算须先设置 PowerShell 变量 $EV 为私有证据根、$O 为新的仓库外目录。逐步核对退出码 0。未经分发许可的原始行情、私有面板和预测不在仓库中。无原始证据时不能用空表重建结果。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R85"
python -B scripts/check_integrity.py
python -B "$n/data85.py" $EV $O
python -B "$n/model85.py" $EV $O
python -B "$n/trade85.py" $EV $O
python -B "$n/explain85.py" $EV $O
python -B "$n/review85.py" $O
python -B "$n/test85.py" "$O/report" $O $EV
git diff --no-index -- "$n/report" "$O/report"
git diff --no-index -- "$n/review.html" "$O/review.html"
```

## 数据与因果时钟

- [输入和产物摘要](report/audit.json) 记录协议、R84 交易与账户、R83/build/panel.parquet、R34-verified/assets.csv.gz、R54/v1/governed.parquet、R62/v3/{lake,FIXED_ONLY,REVISED_PROXY}.parquet 及 R79 原始输入审计引用。data85 复用 data84.read_inputs 检查 R79/v1 原价、日历、权益、哈希与限制价，逐日核对 20 股评价期 ALR 与 Lake 原开收。20 股按 R34 的 o、c 乘 f，牧原使用 R79 因果复权。分钟特征按 R44 隔离、R83 日内构建，资金用前一市场日截止的五日均值，不补缺。
- 每只股票独立按可交易日编号。R84 基准收盘决策，最早次开，涨停或停牌受限取消买入，跌停或停牌受限顺延卖出。R85 以基准空仓发出的突破信号为机会，止于各自窗口。训练历史在 2020、2023 年初重新空仓，评价前无开盘约束证据时只定位历史决策日。模型数据包含末日信号，标签到第 20 个交易日收盘才成熟。跨截止日仅可发警，评分和训练均掩码。另有固定配对样本按原交易已平定义，不要求标签同时成熟。机会表的 pending 含尚未形成首次破位的情形。
- B 沿用 R84 的前段特征和六个新控制。过去十日上涨比例含当日，区间宽度取不含当日的前十收盘最大/最小减一，隔夜缺口为开盘/昨收减一，五日位置为原始日内收盘位置均值，另加当日收涨和收盘高于 MA20 的指示量。新增 distance 为收盘相对 H 或 L 的变化率，eff10 用十日对数收益和除以绝对值和，volume_sign 为涨跌符号乘当日成交额除以前二十日平均成交额，突破日方向恒正。R62 的 industry_mean5 已扣市场，故 relative 用 r5 − 5 × (market_mean5 + industry_mean5)，单位为五日对数收益。
- model85 复用 fit84 的通用时钟，适配器仅按列位传入 R85 特征。旧四列 V/D/R/H 内部对应 distance、eff10、volume_sign、relative，发布时还原名称。T 与 Y 按事件类型先行拆开，分别传入持续突破与持续破坏目标。Y 不调用 R84 对反弹未决样本的筛选，只保留联合比较。B 为基准，Z 为四项联合，richT、richY 增加分钟和资金控制。先封存开发预测、功效，再核锁执行评价。原 60 市场日隔离、标签成熟、留行业年度扩窗、内层校准、预算、同步块、错位、删除检验按[协议](protocol.md)实施。Holm 28 保留四项 p=1，累计首位界按 151。报告效果和区间单位为百分数或百分点，功效为 0 到 1 的比例。历史低支持折只作诊断。

## 交易与归因

- 7 个入场 × 3 个退出及持有。20 股各 22 本，牧原两个窗口各 22 × 3 本，共 572 本。固定配对分别为 745、132、38 笔，每笔 21 组，共 19,215 行。配对只改入场或卖点，未成交毛收益为 0。连续账本复用 trend84.ledger，单股单仓，未决单不叠加，买卖均不提前读取成交结果。采用 R84 7% 交替极值的 332、91、12 个已完成上涨波段，共 9,570 条比较。中段交集按开盘切分，跳空归隔夜持仓，日内上行归开盘后持仓。收益覆盖只作事后评分。
- 20 股为分别模拟、无交易费的毛路径。牧原按 40 万元、100 股整手，佣金各 2.5bp 最低 5 元，卖出税 2023-08-28 前 10bp，此后 5bp，红利送转、原价和限价按 R78 成交原语。正常滑点 2bp，另测 7bp 或双边额外迟一日。未模拟排队、账户专属税费或冲击。初次对账发现延迟后动态重算空仓与固定机会有差异，legacy.csv 用全量逐日信号独立重现 R84 全部 26 本 B10 账本。R85 固定机会按原正常流，延迟时不新增机会，不能将两列直接拼接。正常和 7bp 均直接核对。
- explain85 是看过结果后追加的归因。concentration 按每笔相对 I_X5 的收益差排序，给出剔除最大改善笔数后的均值。first_break 以首次破位后一天收盘是否达到 L 分层，不能回到当天开盘买卖。exposure 按每个交易日开盘到下个开盘、末日到收盘计算对数收益 r，令 d 为两规则持仓标记之差。实际差为 Σ(d×r)，所有循环错位的平均值等于 mean(d)×Σr。只给出均值参照，未把错位均值当显著性或可交易基准。
- 公开测试核对边界、账户、配对、R84 身份与 Holm，私有测试另查每个评价决定前缀、成熟日、标签及预测锁。两次生成 22 份报告内容一致。离线页通过 Node 模拟 DOM 检查 63 种选择，未作图形浏览器像素验收。无正式股票与 ETF 回放，本轮未测 stock_issues、etf_issues、etf_coverage 或 production_replay。冻结配置、引擎与历史轮次未改，未触发交易。
