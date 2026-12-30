# R101　复算与指标说明

[主报告](README.md) · [协议](protocol.md) · [R100](../R100/reproduce.md) · [R99](../R99/reproduce.md) · [开发锁](report/lock.json) · [审计清单](report/audit.json)

基线 547ae8641270932f679bb598d5648ee1a6a4ce97，事前协议提交 7807848dfc433fe86b777f251afc3ea6d91dfa57。R100 上游审计摘要及开发锁见协议，代码逐项比对。所有文件采用 LF。

|文件|SHA-256|
|---|---|
|protocol.md|e075ff03e2f1736394f915cff7d4e7dafbef3f16751d49135ec2f26b3ca632d6|
|report/lock.json|5aa181bdcd9179ff1ea42f4a6ff87d395f950c1ec293d0e57a0955a68299414c|
|report/audit.json|fd3a75bb571c6d722037215ddc123fb49573b508c72af426b6fb185b556a8fa8|
|review.html|3af4e96db55325e9147b0e365fcb2abc0c370842a2d8471db14d5b0a77a27f58|
|本地 decisions.html|ce58e948a6fa83385e0e8f93a8816e3f64d48406dc17678c3b6b3888d0239c37|
|本地 exit_ledger.zip|65be175872d486c9cad072b0c16b5e8f1726a5c61a7dbc4e63e0799b919f76ae|

## 复算命令

从该分支仓库根运行。Python 3.11.18，NumPy 2.4.6，pandas 2.3.3，SciPy 1.17.0，PyArrow 23.0.1。启用断言、UTF-8 和 LF，OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS 设 1。EV 为授权证据根，LAKE 为 Alpha Lake 的 data/lake，SEC 为新的仓库外同行目录。OUT 取 EV/R101/v1 或 EV/R101/repeat，必须为新输出，已封存目录不得复用。用实际路径替换占位符。所有步骤须退出 0。前三步只需公开仓库及依赖。

```text
python -B scripts/check_integrity.py
python -B research/muyuan/R101/test101.py
python -B research/muyuan/R101/view101.py
python -B research/muyuan/R99/test99.py EV/R99/v1
python -B research/muyuan/R100/test100.py EV/R100/v1
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R101/data101.py dev EV SEC OUT
python -B research/muyuan/R101/fit101.py dev EV OUT
python -B research/muyuan/R101/book101.py dev EV OUT
python -B research/muyuan/R101/score101.py dev OUT
python -B research/muyuan/R101/data101.py eval EV SEC OUT
python -B research/muyuan/R101/fit101.py eval EV OUT
python -B research/muyuan/R101/book101.py eval EV OUT
python -B research/muyuan/R101/score101.py eval OUT
python -B research/muyuan/R101/delay101.py EV OUT
python -B research/muyuan/R101/report101.py OUT
python -B research/muyuan/R101/test101.py OUT
python -B research/muyuan/R101/view101.py OUT
python -B research/muyuan/R101/private101.py OUT
```

两次从同一冻结输入开始，63 个文件逐字节一致，包括开发锁、评价事件、预测、账户、汇总、推断、两个页面和逐笔压缩包。评价 228 组累计账户场景，共 219,074 条交易记录，含对照及成本、延迟压力重复。重复构建核验确定性，不能增加统计证据。原始数据、开发期和逐股结果仅在授权本机可用。公开仓库可核验协议、汇总摘要、合成时点夹具和交互页。

**开发期勘误。** 第一版开发构建把未来路径的下行幅度写入了已有历史特征 down，U0 与 R100 的概率核对失败。在开发锁生成和本轮评价前隔离作废。修正版使用独立标签 adverse，禁用所有未来标签作为特征，新增 U0 全部输入列逐行相等断言及未来价格截断检查，重新从头构建。U0 的两层、两种校准、正负均值和标签与 R100 整体对账，数值绝对容差 1e−10。未改变协议、样本或阈值。

## 输入、覆盖、隔离

- [data101.py](data101.py) 经 R100/v1 核对 R99/v1 的开发锁、审计和评价文件，沿 R98/v2、R34、R54、R62、R79、R83、R91、R96 证据链验证冻结入参。滚动行业排除用 R62/v3/REVISED_PROXY.parquet，固定行业见 R50。R54 资金流未加入本轮特征。R99 原 745/33、E、K5、K7 和波段库保留原键，新策略不筛掉旧亏损。每个开发和评价 K 的日期、入场及独立回撤清算额均与 R99 对齐。
- 同行层重建 Alpha Lake 408 个分区，剔除全部 281 只研究股票，至少 20 个同行、80% 覆盖，不满足时缺失。行业矩阵与清单摘要分别为 8529f49c499329807f9bdeb21ddb99aff8854a0071d6c9ee9e393537e5b56358、43b733b18665b2db2de1bfe4169024665def0512cbefa495e1c5115d6d8b343c。复用已锁定面板，未重新拉取行情。原池和牧原纯价 FIXED_ONLY，回填同行及外部 REVISED_PROXY，非正式 PIT。
- 原 20 股有 16,850 个评价有效股日，10 个停牌股日，牧原 843 日。外部两组各 26 个抽样行业，102,140 / 101,494 有效股日，2 / 5 只全程无数据留现金，11 / 7 只中途结束沿最后估值，另算持股终值归零。外部只在信号日非 ST、开盘状态可用、行业存在且不与原池重叠时新买入。停牌按有效日跳过。原池前史与开发缺完整开盘阻塞，沿无阻塞规划，不能充当执行证明。案例独立延至 12-29，124 / 102 个市场日。
- [覆盖表](report/coverage.csv) 只核对本研究。正式 50 股及 ETF 全池回放、生产准备、CI 和冻结双端成交对账未运行，stock_issues、etf_issues、etf_coverage、production_replay 未测。未变更正式引擎、输入协议、配置或既有轮次，无真实交易。

R100 K 与 U 的原标签、空间分数和案例概率保留在上轮目录。两轮 7 月起点重复使用两笔交易，进入本地账本的 5,890 条 K7 与 3,679 次 U 包含这四行。主样本剔除两次启动各两笔。按组重置账户。外部 A、B 的 U0 成熟机会分别 1,681、1,706，同行层有分 1,588、1,653，缺分的 93、53 个时点当日不提前卖，后续仍按时钟重算。

## 从收盘到清算

1. R99 K7 影子决定唯一买单。U 为 X 先于 D 的首次收盘。S 为 U 之前五个有效日的最低收盘。D 用入场开盘和此后最高收盘的较大者乘 0.93 比较当日收盘。U0 至 U3 包括 U 当天和其后三个有效收盘，只要当日未 D 即保留，后续决策不筛掉此前任何模型已卖的影子行。R1、R2、R3 遇到首次收盘 ≥S 即转为等 D，即使再次跌回也不撤销。D 与收复、超时同日时 D 优先。提前卖完不重新买入，继续等影子 K7 的下一笔。真实受阻与卖出顺延逐笔回放。未平保留期末估值。
2. 设 V(j) 为在第 j 个有效日开盘全部清算的扣费终值除独立本金。非牧原 V(j) = O(j)/O(a) × [1−(2.5+s)/10000] × [1−(2.5+s+税)/10000]，复权开盘价 O，正常滑点 s=2bp，压力 7bp，2023-08-28 前税为 10bp，之后 5bp。牧原用 R78 40 万整手、按分计价、最低佣金与现金分红、送转，重新计算持有数量和余款。标签只用正常成本。a 为 K 后次开。
3. 每个收盘 j，用 e 表示现在决定退出后首个可卖开盘，l 表示等 D 后首个可卖开盘。Δ=V(l)−V(e)，平局归非正，l 成熟。没有 l 就没有成熟标签。W=1[Δ>0]，正类条件均值 G 和非正类损失 L 都以初始本金为单位。现金不计息。
4. 从 e 至 j+21 的可卖日，最晚止于 l，以 V(k)/V(e)−1 的最大值、最小值的相反数记录剩余上行与下行，含 e 的零。统一 j+21 才成熟，缺可卖日或未到期记缺失。update_distribution 的 up5 等为达标次数，除以 window 得频率。路径统计与 W 的方向、期限和本金不同。K/U 触达目标的原概率见 [R100](../R100/report/case_probabilities.csv)，本轮动态概率针对扣费等待更赚钱。
5. 同买点双边已平才进入同本金对照。中等组回吐为入场至 e 可卖净盈利峰值与零取大，减实际退出净收益。分母仅含 X 先到、两侧已平的选择。大组保留为所有同买点双边已平的该规则净收益之和除以对应 K7 合计，分母非正或缺组不判。按 R99 买入落在低收之后至峰收的区间分档。波段捕获按对数宽度加权，另计 20% 至 80% 的中段覆盖。连续账户按入场当时可用资金计算，交易归属与净值分段归因分列。

## 拟合、动作和检验

[fit101.py](fit101.py) 按年度扩窗。2015–19 前史，2020–22 开发，开发封存后才进入评价，评价按年吸收原 20 股已经成熟且决定日后 60 个市场日严格早于折首的样本，剔除固定及历史重合行业，牧原额外排除养殖。内层逐年仅用此前训练数据生成校准分数。牧原与两批外部始终不训练。每个时点单独拟合。

- 价格层 B 为 20 日波动率、推进、支撑距离、持有时长和回撤距离等，Z 增加路径效率、高点年龄及破位深度。U1–U3 另加 ln(Cj/S)/σ、ln(Cj/Cu)/σ、曾经收复的指示值。同行层 R 使用有同行数据时的 Z，I 加同行收益、相对强度与方向同步。σ 为截至当日的 20 个对数收益样本标准差，其余公式沿用 [R100](../R100/reproduce.md)。
- 训练折内残差化、标准化、±5 截断。逻辑 C=0.1。Offset 只校截距，Free 同时校斜率。外层至少 1000 笔且各类 50，内层至少 100 笔且各类 20 才有正式支持。受限外内均要求至少 50 笔各类 10。folds 的 inner_low 为内层 Offset 分数不高于 20 分位的样本。calibration 的 Q1 至 Q5 按各组成熟有分机会排序切成五份，仅供事后校准诊断。
- 对 Z 与 I 的变换特征分别拟合正类 Δ、非正类 −Δ 和全体 Δ，最小化均方误差加斜率平方和，截距不惩罚。前两项估计取非负。Path 仍用同训练折类别均值，Dynamic 用 EV=pG−(1−p)L，Direct 直接估 Δ。三者只在 U 选择。Refresh 用逐日价格 EV，Lake 用逐日同行 EV。交易概率只用 Offset，预计差首次非正则次开全卖，缺分当次不卖。三日结束仍持有则交给 D。
- [book101.py](book101.py) 沿 [R100](../R100/book100.py) 的成交原语，E、K5、K7、Early、Path、Hold 从已核验的原始账户复用。各股初始等本，独立全进全出，组合净值为各自归一净值均值。回撤含初始本金。同暴露对照为事后匹配平均持股比例的被动净值，不能用来下单。正常与 7bp 逐一核对买入。原延迟按固定决定流晚一日，不叠未决订单。[delay101.py](delay101.py) 另对齐延迟 K7 实际接受的买单，保留 D 兜底，40 组逐笔核验。
- [score101.py](score101.py) 的预警严格超过训练内 90 分位，同股 10 日冷却，前 241 市场日误报与待定少于 8，命中成熟次日释放。Brier 与 MSE 相对改善须超过 1%，独立召回超过 1 个百分点，交易要求 100 × ln(策略终值 / 对照终值) > 1。G、L 以同折类别均值为对照，EV 和 Direct 对固定幅度 EV。另报等误报、年度前一成、时间错位、删最好日、任一年或行业。不能只用较好分组作结论。
- 同步市场日循环块含空日，主 60、敏感 20/120，每宽 250,000 次种子 5301，基本 95% 区间、中心化单侧加一。开发 60 日块抽至 843 日，种子 5303，原 3 对 1，正态与模拟功效取低，要求 ≥80%。Holm 428，累计首位界 6,269。证据不足时正式 p 固定为 1。inference 的效应、区间、删除效应乘 100，其他表收益通常用小数。条件诊断与功效使用不同窗口和效应设定。

## 本地检索及事后集中度

[test101.py](test101.py) 核验截断、同日优先、受阻、触线相等、收复后再跌、缺分、成熟、拟合、买单、全额进出、58,896 条方案配对、1,272 行推断及审计摘要。[private101.py](private101.py) 在仓库外生成检索页与 9 张 UTF-8 BOM CSV，代码按文本读。paired 按 pool、code、watch、arm 对账，价格及行业的逐日预测见 updates，按 study 和 stamp 区分。actions 用 choices 文件，实际成交见 fills、trades，压力按 scene 分开。网页展示首日估计，逐日结果在压缩包。仅发布汇总及指定牧原案例，跨股逐笔底稿留在本机。

以下只复核主报告的事后集中度，未用于选模型或决定阈值。令 OUT 指向本地结果目录。

```python
from pathlib import Path
import numpy as np
import pandas as pd

f = pd.read_parquet(Path(OUT) / "eval" / "paired.parquet")
f = f[(f.arm == "K7") & (f.order == "X_first") & ~f.pool.str.startswith("JUL")]
for pool, z in f.groupby("pool"):
    x = z.delta.dropna().sort_values(ascending=False)
    n = int(np.ceil(len(x) * 0.05))
    print(pool, n, x.iloc[n:].mean(), x.head(n).sum() / x.clip(lower=0).sum())
```
