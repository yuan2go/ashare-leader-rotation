# R104　复算与审计

[主报告](README.md) · [协议](protocol.md) · [开发锁](report/lock.json) · [校验清单](report/audit.json) · [上游](../R103/reproduce.md)

基线 5d193fe97d8984e6fd8f977fe9a0062e7d365389。协议提交 242ba8ec169bc8203bb3b4ef63d06edb6777d40b。已知 R103 全部历史与指定案例。先登记、再封存开发结果、再生成本轮评价。重复历史，新增自然 OOS 0。

|文件|SHA-256|
|---|---|
|protocol.md|61d5dd427544300095c68f7431627caecc0edc4700efa7d0d98e88962b55c4ef|
|report/lock.json|65df9170cb370989bd117bc9940748eab43265598f13a7bb8d746db31b2ed88e|
|report/audit.json|112deb8263f48e56cf9f251a8d1ccaaf7f930ada6ffc6d8ba33e800e3a67a7ba|
|本地 index.html|c77df954f97a0cd30672eb2c79c9208e09af1a1cbc4def0501696ff382c0a82d|
|本地 single.csv|30acac8d0548bbc009a899d38d2361bf14ea1d94f47ac2030a24a0e2b7a89463|
|本地 opportunities.csv|b5b57e97050f4a08a1f86f871249812e355ff95f2d3e705b5ae418fabff9d26f|

## 运行路径

仓库根，Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1、Node.js 14.15.4。启用断言与 UTF-8，LF，OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS 均为 1。用实际路径替换 EV（授权证据根）、LAKE（Alpha Lake 的 data/lake）、SEC（新建同行输出）、OUT（EV/R104 下全新输出）。前两条命令只需仓库及依赖，其他命令依赖授权本地材料。不能用空表替代行情。

~~~text
python -B scripts/check_integrity.py
python -B research/muyuan/R104/test104.py
python -B research/muyuan/R103/test103.py EV/R103/v1
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R104/data104.py dev EV SEC OUT
python -B research/muyuan/R104/fit104.py dev EV OUT
python -B research/muyuan/R104/book104.py dev EV OUT
python -B research/muyuan/R104/score104.py dev OUT
python -B research/muyuan/R104/data104.py eval EV SEC OUT
python -B research/muyuan/R104/fit104.py eval EV OUT
python -B research/muyuan/R104/book104.py eval EV OUT
python -B research/muyuan/R104/score104.py eval OUT
python -B research/muyuan/R104/attribute104.py OUT
python -B research/muyuan/R104/route104.py EV OUT
python -B research/muyuan/R104/report104.py OUT
python -B research/muyuan/R104/test104.py OUT
python -B research/muyuan/R104/private104.py EV OUT
node research/muyuan/R104/ui104.cjs OUT
~~~

OUT/index.html 可按代码、名称、规则查看原池、独立牧原、两批外部及两个 7 月现金起点。单股页面在 stocks 下，以代码命名。single.csv 为逐股账户。opportunities.csv 按 pool、code、watch、arm 唯一，代码按六位文本读。盘中概率取实际确认时刻的 Offset Z。无分钟、校准不足或仅作日线对照时不显示概率。股票名称只用于本地页面，来自 EV/R63/v1/raw/20261224 的 basic_D、basic_P、basic_L 三个 JSON。代码名称、原始行情、逐股交易和特征不公开。

## 输入与时钟

[data104.py](data104.py) 从 R103/v1 回查 R102/v1、R101/v1、R100/v1、R99/v1、R98/v2、R99 波段库与 745/33 旧样本。以 R92 代码重建 Alpha Lake 408 个分区的同行矩阵，先排除 281 只股票，每组至少 20 个有效同行且覆盖率不少于 80%。矩阵及清单摘要分别为 8529f49c499329807f9bdeb21ddb99aff8854a0071d6c9ee9e393537e5b56358、43b733b18665b2db2de1bfe4169024665def0512cbefa495e1c5115d6d8b343c。随后复用逐行相同的冻结特征。

- EV/ALR-20261222/attachments/Muyuan_R34.zip 中 21 个矩阵逐个对比 EV/R34-verified 的同名 NPZ，禁止 pickle。dt 升序唯一，o/c/v 各 48 列。5 分钟分段按北京时间，首柱结束 09:35，上午最后一柱结束 11:30，下午首柱结束 13:05。原池 20 股自 2020-07-01 至 2026-08-06，牧原自 2020-09-01 至 2026-12-10。完整先验日要求各槽开收和成交量有限为正，并排除 R44/report/bar_review.csv 列出的 19 个股日。有效日覆盖按 R98 可交易序列计，dated 为日矩阵存在，usable 还要求前 20 日历史与确认窗口可用，executable 再扣价格边界，尚未扣持仓冲突与筛选。
- 对原 K7 开盘已成交机会，用原日开价乘执行柱开价与首柱开价的比值，还原到分后回到当日复权尺度。非牧原取 EV/R63/v1/prices.parquet 的原开盘和价格上下限，牧原取 R79 的原价及界限。只允许严格位于两界之间的报价。全日开收比误差只作事后审计，主样本任何失败均停止整批验收。当天全日成交量及收盘不参与确认。设 s=6 或 24，只能读下标 [0,s) 的 o/c/v，成交只读下标 7 或 24 的开价。股票临停、竞价队列、部分成交、冲击与小时内时延未获逐笔验证。价格和时刻均为历史模拟。
- 原池纯价格与牧原纯价格 FIXED_ONLY，行业及外部 REVISED_PROXY。首见、历史版本与完整授权条件不足，不视为正式 PIT。开发含 2015–19 原池前史 625 个 K，2020–22 四组 6,204 个 K。主评价 2023-01-03 至 2026-06-30 共 843 个市场日，原池 344、牧原 14、外部 EXT59 与 EXT90 分别 2,720 和 2,890 个 K。各组 D 成熟 338、13、2,661、2,825。另有牧原两个起点各 2 个 K，复用同段，不加入推断。分窗重置持仓和前序交易史。全空样本在上游日线分组交易差中为零差，逐股报告指标未知。停更日延续末价，持股终值归零另列。 外部只复用原日线对照，分钟检验无估计。历史行业和外部组为 REVISED_PROXY，原池与牧原固定分钟规则为 FIXED_ONLY。样本是事后选定，数据也缺历史首见与完整修订证据。
- 额外审计材料为 Alpha Lake 的 reports/probe_tushare_lake.md 与本机分钟接口可用性探测。仅抽测 stk_mins，000049.SZ，5min，2024-01-02 09:00 至 15:05。HTTP 403，仅记录一次请求被拒，不推断全部历史权限。重算无需联网。

## 逐年预测

K 是原 R99 影子 K7 根据低收反弹 ≥7% 确认并实际发出买单的收盘日。只用该日已确认的最近高低点。前序交易只滚动至当天开盘已经完成卖出的同股 K7。数据保存标签和日期供核查，模型采用明确特征白名单。


- [fit104.py](fit104.py) 的 B 包含 R103 价格与前序状态列、开盘对 K 缺口、确认时对开盘累计涨幅和路径绝对长度。后三项为对数变化除 K 日 20 日波动率。Z 追加[协议](protocol.md)的量价变量，连续亏损按 ≥2 指示与效率、末阴收复交互。R 与 I 在同一可用行比较加同行前后，同行含 K 日 1/5/10 日收益、十日相对强度和方向同步。各新层逐层在训练折对前层回归取残差、标准化并截断至 ±5。逻辑回归 C=0.1。比较标签均为原开盘对应结果，切勿当作确认后剩余收益。
- KLoss 与 K20 用实际可卖开盘扣费净收益 r，分别为 r<0 和 r≥0.20，D 成交才成熟。其他任务沿用 [R100 清算网格](../R100/data100.py)。K 后第 1 个有效开盘入场，在第 2 至 21 个有效开盘、最迟 D 实际卖出之间的可卖净收益与零取最大值，分别判断 ≥5%、10%、15%。即使提前退出，也要完整观察至第 21 个有效日才计入训练。报表 space.csv 另要求已知最终退出收益。可达空间与最终清算分开拟合。
- 仅原 20 股年度扩窗，目标、固定同行和历史重合行业排除，牧原额外排除养殖。训练决定日加 60 个市场日及成熟日均严格早于折首，内层逐年前推。Offset 调截距，Free 再估斜率。正式外层至少 1000 条且每类 50，内层至少 100 条且每类 20，受限诊断两层至少 50 条且每类 10。[320 个折](report/folds.csv) 中 288 个达到受限下限，正式支持为 0。以盘中观察日做训练时间隔离。
- [预警检验](report/scores.csv) 按内层第 90 分位严格超过、同股 10 市场日冷却，前 241 日待定与误报不足 8，成熟真阳性次日释放，另列等误报、年度前一成与日期错位。本轮分数只做诊断。

## 回放与对账

[book104.py](book104.py) 读取 R103 封存对照。Wait1、Wait3 只看 K 后第 1、3 个有效收盘，原买已成交、D 未触发、具备资格且收盘严格高于 K 才在次有效开盘买。盘中规则只从此次原影子 K 选择。日级 signal 字段为关联 K 的键，盘中决定与模拟执行时间读 actions 和 decisions 的 day 或 original_entry、confirm、execution。逐日状态机仍按原 K7 运行，只有实际买入日的开盘替换为执行价，未买入的候选不改卖出价格。不得把日级键当作 K 收盘已知盘中决定。旧仓和待执行卖单优先。入场后的运行峰值初始化为执行价，仅以随后收盘更新。收盘不高于峰值 93% 即提交下一可卖开盘退出。

非牧原复权比例净值，买卖佣金各 2.5bp，2023-08-28 前卖出税 10bp、此后 5bp，正常滑点 2bp。牧原每账 40 万，R78 原价整手、按分计费、最低佣金及分红送转，复权研究信号。另测 7bp 与原决定流延迟一天。压力下未决订单可能阻挡后续成交。[成交日期表](report/entry_alignment.csv) 对比相同信号与买入日，延迟确认的日期自然不同，配对用原 watch。两个 7 月现金起点主体至 12-29，另用 EV/R101/Single-20261230/source 下 live/rt_k.json、raw/adj_factor.json、raw/stk_limit.json 的锁定 12-30 快照，核摘要、前收、代码、时间、因子与涨跌停，核对延伸前曲线，日线延伸对照直接读 R103，盘中臂重算。晚一天使用原始日开价及冻结决定序列。正常和 7bp 才使用盘中价。

[attribute104.py](attribute104.py) 逐笔对账现金、浮盈兑现、运行峰谷、年度复利与波段。每股净收益 = 已平盈利贡献 + 已平亏损贡献 + 未平贡献。回撤含期初 1，按峰谷内交易部分、隔夜、日内、摩擦、整手及权益差分拆。同暴露仅事后反求被动持有比例。大段捕获按各股完整低高收对数宽度加权，以确认日进入重抽。三项核心指标之外还需对 E、Hold、K7、Early、Path、Direct、Wait1、Wait3、同暴露净值对数差乘 100 均超过 1，回撤不劣 E 与 K7，成本和延迟压力下不反转。原 U 中组平均改善及全中组总额提高，大组同本金保留 ≥90%。缺失未知。另需同股少亏且保住原大赢家的笔数与盈利各 ≥90%。45 万、136/86、逐年同暴露增股与净值双胜及尾部门槛不变，本轮未重签。

[route104.py](route104.py) 按原机会同额本金清算。原收益 r，跳过后为 0，实际延迟入场并按新 D 卖为 y，延迟入场但沿用原卖出日期为 b。未平、未成交的原单不参加已平差额。未参与贡献 −r，参与的买价贡献 b−r、退出日期贡献 y−b。对原机会等权平均后乘 10000 得 bp。b 是事后反事实。原大赢家金额保留对原赢家集合取 Σy/Σr，包含改为亏损的交易，不以新产生赢家替代。[report104.py](report104.py) 按原日期、逐股、样本组分别核对。错位对照只移动成熟序列中的主动放弃指示，按每股长度乘 j/1000 向下取整循环平移，j 取 1 至 999，保留各股数量，不计成交受阻和持仓冲突为主动放弃。小样本错位会重复，仅作描述。


盘中买入时，首开到执行价的对数变化从持仓日内段移至入场前，保持全天价格路径总和，避免把追价归入手续费。phase.csv 是给定实际买日价格分割的头寸平移描述，未重建其他平移日的可成交盘中价。严格推断用逐股实际净值。costs.csv 的 relative 是双方实际共同入场的平均价比减一，按当日复权价格可跨日比较。industries.csv 与 winners.csv 为事后解释，不增设显著性检验。

## 推断与交付边界

[score104.py](score104.py) 预测 320、交易 288、捕获 32、预留 4，Holm 644，累计首位界 0.05/7529。Brier 相对改善、召回差、捕获差、单股配对全期对数差均乘 100，要求 >1。全组只汇总逐股配对效应，账户不合并。开发 60 日块抽到 843 日，种子 5303，3 对 1 的两单位差，正态与模拟低者 ≥80%。开发期可用分钟样本始于 2020 年中，前史与校准不足使开发预测无可用配对，功效表中的零为未通过占位，无法估计真实功效。交易开发时段遇缺分钟或不足预热不发单，旧对照保留全期，功效只用于拦截。外组无分钟，power 留空。评价含空日同步循环块 60、20、120 日，种子 5301，每宽 250000 次，基本 95% 区间，中心化单侧加一，空分母按不利计。100 个决定日、正负各 100、独立正例 100、3 年 3 行业、删最佳日、任一年或行业仍正等要求保留。交易笔数不代表独立事件支持。正式 PIT 等前提不足，保留诊断值，正式 p 统一为 1。

外组在 inference 中标记 NO_MINUTE，空分母不报告效应。scores 中 scored 为 0 时，告警计数不代表没有风险。三种块宽沿用同一家族，不从中选择优势结果。

测试含合成前缀、末阴收复、限价、成交后峰值、两档执行柱复核、单股年度、逐笔、回撤和波段恒等式、延迟入场重估、赢家核对及 Holm。测试中的场景包括空行情保留行。正式引擎未运行，stock_issues、etf_issues、etf_coverage 和 production_replay 未重测。不具备正式 PIT 证据，新增自然 OOS 为 0，未执行交易。
