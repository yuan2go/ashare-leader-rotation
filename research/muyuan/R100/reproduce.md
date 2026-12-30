# R100　复算、公式与数据边界

[主报告](README.md) · [事前登记](protocol.md) · [R99 输入说明](../R99/reproduce.md) · [审计](report/audit.json) · [开发锁](report/lock.json)

父提交 58ecc1161d6faffd4c4cf7eb4cd5c6d5808af68a，先行登记 86981202f365b75ea0929d72eb59b875b2176cd4。协议、公开聚合、私有输出分别核验。

|文件|SHA-256|
|---|---|
|protocol.md|505f128f0e761273f3fc57b26271e97fe13cf253a738f4f14f8ad40bbc43fca5|
|report/audit.json|9c93cdb7af1352475b305d004ea0d4325b8ab1430ee360913f26384f024afa95|
|report/lock.json|75c3d9ebf13f93ec1393c65a9c4a61c98e53fb0587e3e004dbbdb72ece77ef5a|
|review.html|573b4aca2aca5c6235c41df9b907b49122779a63beb1f6b5e93aaef2c1da401f|
|本地 decisions.html|0c84c7a1e0e25e359662f469d4802b0eaedbf72771d002be40c974bb92bb6451|
|本地 exit_ledger.zip|b32f8f5f744a48d6f140ef0a1ba4cce3b904943f1592718dd2efe860544b7932|

## 复算命令

从该分支仓库根运行。Python 3.11.18，NumPy 2.4.6，pandas 2.3.3，SciPy 1.17.0，PyArrow 23.0.1。启用断言、UTF-8 和 LF，OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS 设 1。EV 为授权证据根，LAKE 为 Alpha Lake 的 data/lake，SEC 为新的仓库外同行目录。OUT 取 EV/R100/v1 或 EV/R100/repeat，必须为新输出，已封存目录不得复用。用实际路径替换占位符。所有步骤须退出 0。前三步只需公开仓库及依赖。

```text
python -B scripts/check_integrity.py
python -B research/muyuan/R100/test100.py
python -B research/muyuan/R100/view100.py
python -B research/muyuan/R99/test99.py EV/R99/v1
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R100/data100.py dev EV SEC OUT
python -B research/muyuan/R100/fit100.py dev EV OUT
python -B research/muyuan/R100/book100.py dev EV OUT
python -B research/muyuan/R100/score100.py dev OUT
python -B research/muyuan/R100/data100.py eval EV SEC OUT
python -B research/muyuan/R100/fit100.py eval EV OUT
python -B research/muyuan/R100/book100.py eval EV OUT
python -B research/muyuan/R100/score100.py eval OUT
python -B research/muyuan/R100/delay100.py EV OUT
python -B research/muyuan/R100/report100.py OUT
python -B research/muyuan/R100/test100.py OUT
python -B research/muyuan/R100/view100.py OUT
python -B research/muyuan/R100/private100.py OUT
```

从同一冻结输入重复构建两次，开发锁、预测、推断、各账本、HTML、ZIP 共 64 个文件逐字节一致。回放与核验共 138 组累计账户场景、131,789 条交易记录，含压力重复。开发与评价分别重置空仓，历史只作必要预热。两次运行共用同一历史与基层成交原语。

## 输入、覆盖、隔离

- [data100.py](data100.py) 核对 R99/v1 的开发锁、审计和评价文件，沿 R98/v2、R34、R54、R62、R79、R83、R91、R96 证据链验证冻结入参。滚动行业排除用 R62/v3/REVISED_PROXY.parquet，固定行业见 R50。R54 资金流未加入本轮特征。R99 原 745/33、E、K5、K7 和波段库保留原键，新策略不筛掉旧亏损。每个开发和评价 K 的日期、入场及独立回撤清算额均与 R99 对齐。
- 同行层重建 Alpha Lake 408 个分区，剔除全部 281 只研究股票，至少 20 个同行、80% 覆盖，不满足时缺失。行业矩阵与清单摘要分别为 8529f49c499329807f9bdeb21ddb99aff8854a0071d6c9ee9e393537e5b56358、43b733b18665b2db2de1bfe4169024665def0512cbefa495e1c5115d6d8b343c。复用已锁定面板，未重新拉取行情。原池和牧原纯价 FIXED_ONLY，回填同行及外部 REVISED_PROXY，非正式 PIT。
- 原 20 股有 16,850 个评价有效股日，10 个停牌股日，牧原 843 日。外部两组各 26 个抽样行业，102,140 / 101,494 有效股日，2 / 5 只全程无数据留现金，11 / 7 只中途结束沿最后估值，另算持股终值归零。外部只在信号日非 ST、开盘状态可用、行业存在且不与原池重叠时新买入。停牌按有效日跳过。原池前史与开发缺完整开盘阻塞，沿无阻塞规划，不能充当执行证明。案例独立延至 12-29，124 / 102 个市场日。
- [覆盖表](report/coverage.csv) 只核对本研究。正式 50 股及 ETF 全池回放、生产准备、CI 和冻结双端成交对账未运行，stock_issues、etf_issues、etf_coverage、production_replay 未测。未变更正式引擎、输入协议、配置或既有轮次，无真实交易。

## 标签时点和量纲

1. 在 K 收盘保留独立可买机会，U 仅在 K7 真正买入后首次出现 X 且尚无 D 的收盘记录。D 及 X 同时触发不计 W。受阻不能卖时延后，缺实际成交就保持未成熟。U 对照只看已经知道的是否先触发 X，不要求将来能等到 D。每一股每日最多一个同类决定。
2. 设 V(j) 为在第 j 个有效日开盘全部清算的扣费终值除独立本金。非牧原 V(j) = O(j)/O(a) × [1−(2.5+s)/10000] × [1−(2.5+s+税)/10000]，复权开盘价 O，正常滑点 s=2bp，压力 7bp，2023-08-28 前税为 10bp，之后 5bp。牧原用 R78 40 万整手、按分计价、最低佣金与现金分红、送转，重新计算持有数量和余款。标签只用正常成本。a 为 K 后次开。
3. e 为 U 后首个可卖开盘，l 为 D 后首个可卖开盘。W = 1[V(l)>V(e)]，Δ = V(l)−V(e)，在 l 成熟，现金不计息。K 空间为 V(j)−1 最大正部，j 从 a+1 到 a+20。U 空间为 V(j)/V(e)−1 最大正部，j 从 e 到 U+21。两者只取可卖日且不晚于 l，窗口尚未到 l 则用已观察的可卖日。统一到各自决定日后 21 个有效日才成熟。U 窗内不能卖也记缺失。目标阈值 5%、10%、15%。新高比较 U 以后至 l 之前的最高收盘与 U 已知持有峰值。
4. [review100.py](review100.py) 的分段回吐以入场后至 e 能卖出的最高净收益与零取大作为共同参考，减各自卖出净收益。负值表示之后赚得更多。大段保留 = 全部同买点双边已平的方案净收益之和 / 对应 K7 净收益之和，分母非正不判。中等组另要求回吐均值降低、同本金合计净收益增加。最终分档按 R99 买入开盘落在低收之后至峰收的区间，段外独列。按同本金计量与按连续账归属各自独立。
5. 报表里的收益、覆盖、误差原始数值通常用小数，inference 表的效应及区间、删组效应用乘 100 的量纲。正负机会和、等对少赚或等错损失为单机会本金单位之和，不是账户收益。wait 表的 delayed 列为 X 先触发但两次清算落在同一开盘的次数。去掉最好 5%、转化率和按动作校准仅作事后解释。

## 训练与执行

[fit100.py](fit100.py) 复用 [R98 特征与拟合方法](../R98/reproduce.md)。只训练原池 20 股。2015–19 前史、2020–22 开发、2023–26 评价。逐年扩窗，排除固定同行和历年与测试行业重合的股票，牧原额外排除养殖。牧原及两批外部不进入训练。训练决定加 60 市场日与成熟日均早于目标年首。内层逐年用此前数据预测并校准，禁用当前折答案。

- 用含当日的 20 日对数收益样本标准差 σ 缩放。B 包括 σ，1/5/20 日对数推进、相对 K 收盘、前 5/10 日最低收盘、持有峰值、0.93 倍持有峰值和入场开盘的对数距离除以 σ，以及 ln(1+K 后有效日)。K 时用当日收盘占位，绝不读取次开。
- Z 加 R98 十日效率、广度、正负极值、两段五日推进差、20 日最大回撤与高点年龄、低点恢复、隔夜与日内差。新增 K 后净对数推进 / 绝对对数变化和，ln(1+离最近持有最高点日数)，五日破位正深度除 σ。R 用同行齐全行的 Z。I 加同行 1/5/10 日对数收益、个股相对同行 10 日对数收益，各除 σ，及近 10 日方向符号乘积均值。
- 训练折内残差化、标准化、±5 截断、逻辑 C=0.1。Offset 只调截距，Free 重估斜率。正式外层 1000/每类50、内层 100/每类20，受限两层 50/每类10。K 和 U 三档分别拟合，未强制概率单调，不用空间标签直接下单。模型 W 按 Offset 概率 p 与同折训练集 Δ 正、非正均值估算增量。估算严格大于零才等，缺分回退 K7。Peer 在外部 A、B 的有完整结果选择中分别有 93、53 笔缺分回退。案例无同行模型。
- [book100.py](book100.py) 锁定 K7 的因果订单流，正常和 7bp 买入键全等。单股全额进出，余款留现金。原池和外部初始等本，不跨股调配，净值为各自归一净值的均值。回撤按含初始本金的运行峰值，未平按期末收盘。已平兑现为正利润之和 / 各笔非负峰值盈利之和。波段捕获与中间覆盖沿 R99。等暴露用事后匹配平均持股的被动净值，仅供归因。
- 预登记延迟压力按原订单流晚一个有效日撮合，挂单时不叠单，买受阻放弃、卖受阻顺延。提前退出会改变下次买单可否受理。额外 [delay100.py](delay100.py) 显式记录延迟 K7 在开盘处理前接受的买单，四个方案仅用这些买单，保留 D 作为仍有未决买单而错过早卖时的兜底。22 组逐笔对到延迟 K7，仅作事后敏感性检查。

## 统计与本地复核

[score100.py](score100.py) 预警用内层 90 分位严格超过，同股 10 市场日冷却，前 241 日误报及待定不足 8，命中成熟次日释放。按共同有分成熟键评 Brier 相对改善、召回差，各须超过 1% 或 1 个百分点，另列等误报截断、年度前一成及同股非重叠支持。交易指标为 100 × ln(模型终值 / 基准终值)，门槛 1。等暴露、净盈利、回撤、压力、删最有利日及各年各行业、跨池重复和正式支持要求不变。

全池同市场日合并分子分母，含空日同步循环块 60 为主，20、120 单列，每宽 250,000 次种子 5301，基本 95% 区间、中心化单侧加一，空分母保守计入。开发 60 日块抽至 843 日，250,000 次种子 5303，原 3 对 1，正态和模拟功效取低，要求 ≥80%。Holm 304，累计首位界 5841。受限证据不解锁正式 p。

[test100.py](test100.py) 核验前缀时点、成熟与卖出受阻、相同买点、订单全额、账本、预测和 900 行重抽结果。[private100.py](private100.py) 仅向本地 OUT 生成 decisions.html 和 exit_ledger.zip。网页支持股票、入场年份、触发顺序、最终波段和模型筛选。ZIP 含 8 张 UTF-8 BOM CSV，代码按文本读。按 pool、code、watch、arm 对照逐笔结果，跨场景加 scene。K7、Early 无模型概率，订单原因与退出日期见 fills 和 trades。独立单机会与连续账户的本金、复利和舍入不同。公开结果只保留聚合和指定案例，不含凭据和私有行情。
