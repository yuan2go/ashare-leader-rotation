# R103　复算与审计

[主报告](README.md) · [协议](protocol.md) · [开发锁](report/lock.json) · [校验清单](report/audit.json) · [上游](../R102/reproduce.md)

基线 7908720751ddb1683e896a612a33ba1a79dd9813。协议提交 6dc9b32c9a0b56150d061f946943e5a96e7edaad。已知 R102 全部历史与指定案例。先登记、再封存开发结果、再生成本轮评价。重复历史，新增自然 OOS 0。

|文件|SHA-256|
|---|---|
|protocol.md|799d6e95ac03020ac7a0619b85ce39daed1013ba5cc9b07699272a31459cf0a7|
|report/lock.json|b563ed65c6068bf7afc2477d228987ad043422454703cf5e939b307fddc6589a|
|report/audit.json|d38b740252a182cded83849b0377c945e02d82d562e1d64afb1d1e669a5af751|
|本地 index.html|44e8c72144e78e765d37ab555b4e1ee4754ee568428a833f50abe820ffb82f18|
|本地 single.csv|c6c0d956bd1ddaf88667e56960c369a1cb768493bd161add5c5fe8657d753471|
|本地 opportunities.csv|d68c25b6434a8db182a39421720df669c218ccecc8d507ed85bda41311164134|

## 运行路径

仓库根，Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1、Node.js 14.15.4。启用断言与 UTF-8，LF，OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS 均为 1。用实际路径替换 EV（授权证据根）、LAKE（Alpha Lake 的 data/lake）、SEC（新建同行输出）、OUT（EV/R103 下全新输出）。前两条命令只需仓库及依赖，其他命令依赖授权本地材料。不能用空表替代行情。

~~~text
python -B scripts/check_integrity.py
python -B research/muyuan/R103/test103.py
python -B research/muyuan/R102/test102.py EV/R102/v1
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R103/data103.py dev EV SEC OUT
python -B research/muyuan/R103/fit103.py dev EV OUT
python -B research/muyuan/R103/book103.py dev EV OUT
python -B research/muyuan/R103/score103.py dev OUT
python -B research/muyuan/R103/data103.py eval EV SEC OUT
python -B research/muyuan/R103/fit103.py eval EV OUT
python -B research/muyuan/R103/book103.py eval EV OUT
python -B research/muyuan/R103/score103.py eval OUT
python -B research/muyuan/R103/attribute103.py OUT
python -B research/muyuan/R103/route103.py EV OUT
python -B research/muyuan/R103/report103.py OUT
python -B research/muyuan/R103/test103.py OUT
python -B research/muyuan/R103/private103.py EV OUT
node research/muyuan/R103/test_view.cjs OUT
~~~

OUT/index.html 可按代码、名称、规则查看原池、独立牧原、两批外部及两个 7 月现金起点。单股页面在 stocks 下，以代码命名。single.csv 为逐股账户。opportunities.csv 按 pool、code、watch、arm 唯一，代码按六位文本读。展示概率为 K 收盘可知的 Offset 增强价格分，Lake 行切换为同行分。其余对照中仅 K7 按 K 对齐，其余策略看独立账。代码名称只用于本地页面，来自 EV/R63/v1/raw/20261224 的 basic_D、basic_P、basic_L 三个 JSON。无名称用历史代码。行情、股票明细与特征不发布。

## 时序与输入

[data103.py](data103.py) 从 R102/v1 回查 R101/v1、R100/v1、R99/v1、R98/v2，核对开发、评估和上游面板摘要。R99 的波段库与原 745/33 样本沿用。R34、R54、R62、R79、R83、R91、R96 输入沿 [既有证据链](../R100/reproduce.md) 核查。以 R92 代码重建 Alpha Lake 408 个分区的同行矩阵，先排除 281 只股票，每组至少 20 个有效同行且覆盖率不少于 80%。矩阵及清单摘要分别为 8529f49c499329807f9bdeb21ddb99aff8854a0071d6c9ee9e393537e5b56358、43b733b18665b2db2de1bfe4169024665def0512cbefa495e1c5115d6d8b343c。随后复用逐行相同的冻结特征。无新行情拉取。

原池纯价格与牧原纯价格 FIXED_ONLY，行业及外部 REVISED_PROXY。首见、历史版本与完整授权条件不足，不视为正式 PIT。开发含 2015–19 原池前史 625 个 K，2020–22 四组 6,204 个 K。主评价 2023-01-03 至 2026-06-30 共 843 个市场日，原池 344、牧原 14、外部 EXT59 与 EXT90 分别 2,720 和 2,890 个 K。各组 D 成熟 338、13、2,661、2,825。另有牧原两个起点各 2 个 K，复用同段，不加入推断。分窗重置持仓和前序交易史。全空样本在原分组交易差中为零差，逐股报告指标未知。停更日延续末价，持股终值归零另列。

### 决策特征与标签

K 是原 R99 影子 K7 根据低收反弹 ≥7% 确认并实际发出买单的收盘日。只用该日已确认的最近高低点。前序交易只滚动至当天开盘已经完成卖出的同股 K7。数据保存标签和日期供核查，模型采用明确特征白名单。

- [fit103.py](fit103.py) 的 B 保留原 R102 Z 的完整训练变换，K20 的基准概率逐行核至 1e−9。设 H、L 为最近确认高、低收，C 为 K 收盘，σ 为含当日的 20 日对数收益样本标准差。Z 再加有无 H、ln(H/L)/σ、ln(C/H)/σ、ln(1+低点至 K 有效日数)、ln(C/L)/区间逐日绝对对数变化之和、有无前笔、前笔同本金净收益、ln(1+清算至 K 有效日数)、原影子连亏数。无历史的相应值置零并单列标志。同行齐全行在 Z 上重估 R，I 再加同行 1/5/10 日收益、相对同行十日强弱和方向同步。新增列在训练折内对前一层残差化、标准化和 ±5 截断。逻辑回归 C=0.1。
- KLoss 与 K20 用实际可卖开盘扣费净收益 r，分别为 r<0 和 r≥0.20，D 成交才成熟。其他任务沿用 [R100 清算网格](../R100/data100.py)。K 后第 1 个有效开盘入场，在第 2 至 21 个有效开盘、最迟 D 实际卖出之间的可卖净收益与零取最大值，分别判断 ≥5%、10%、15%。即使提前退出，也要完整观察至第 21 个有效日才计入训练。报表 space.csv 另要求已知最终退出收益。可达空间与最终清算分开拟合。
- 仅原 20 股年度扩窗，目标、固定同行和历史重合行业排除，牧原额外排除养殖。训练决定日加 60 个市场日及成熟日均严格早于折首，内层逐年前推。Offset 调截距，Free 再估斜率。正式外层至少 1000 条且每类 50，内层至少 100 条且每类 20，受限诊断两层至少 50 条且每类 10。[240 个折](report/folds.csv) 中每项任务的价格正式支持仅 8/24，同行仅 2/24。未补缺分。
- [预警检验](report/scores.csv) 按内层第 90 分位严格超过、同股 10 市场日冷却，前 241 日待定与误报不足 8，成熟真阳性次日释放，另列等误报、年度前一成与日期错位。交易仅用未冷却 Offset 分数。低半区属于非高分子集，见 [分数统计](report/tails.csv)。

### 下单与现金

[book103.py](book103.py) 复用原 K7 的 orders 和 R97 逐笔撮合。Wait1、Wait3 仅在原 K 后第 1 或 3 个有效收盘判断一次，要求原买已成交、D 未触发、具备资格且严格高于 K 收盘。Skip 按自身已完成交易的实际净损益判断，亏后跳过下一 K 一次，跳过即消耗。Price、Lake 分别用 Z、I 的亏损概率严格超过内层 90 分位且 K20 分数未超过对应分位才跳过一次，下一信号恢复。任一缺分不否决。新账户有持仓时不叠单。K7 每笔用实际入场开盘及其后最高收盘的 93% 线，触及或更低决定全卖。

下一有效开盘全额成交，买阻放弃，卖阻顺延。非牧原复权比例净值，买卖佣金各 2.5bp，2023-08-28 前卖出税 10bp、此后 5bp，正常滑点 2bp。牧原每账 40 万，R78 原价整手、按分计费、最低佣金及分红送转，复权研究信号。另测 7bp 与原决定流延迟一天。压力下未决订单可能阻挡后续成交。[成交日期表](report/entry_alignment.csv) 对比相同信号与买入日，延迟确认的日期自然不同，配对用原 watch。两个 7 月现金起点主体至 12-29，另用 EV/R101/Single-20261230/source 下 live/rt_k.json、raw/adj_factor.json、raw/stk_limit.json 的锁定 12-30 快照，核摘要、前收、代码、时间、因子与涨跌停，核对延伸前曲线，缺同行不运行 Lake。仅案例延伸。

[attribute103.py](attribute103.py) 逐笔对账现金、浮盈兑现、运行峰谷、年度复利与波段。每股净收益 = 已平盈利贡献 + 已平亏损贡献 + 未平贡献。回撤含期初 1，按峰谷内交易部分、隔夜、日内、摩擦、整手及权益差分拆。同暴露仅事后反求被动持有比例。大段捕获按各股完整低高收对数宽度加权，以确认日进入重抽。三项核心指标之外还需对 E、Hold、K7、Early、Path、Direct、同暴露净值对数差乘 100 均超过 1，回撤不劣 E 与 K7，成本和延迟压力下不反转。原 U 中组平均改善及全中组总额提高，大组同本金保留 ≥90%。缺失未知。另需同股少亏且保住原大赢家的笔数与盈利各 ≥90%。45 万、136/86、逐年同暴露增股与净值双胜及尾部门槛不变，本轮未重签。

[route103.py](route103.py) 按原机会同额本金清算。原收益 r，跳过后为 0，实际延迟入场并按新 D 卖为 y，延迟入场但沿用原卖出日期为 b。未平、未成交的原单不参加已平差额。未参与贡献 −r，参与的买价贡献 b−r、退出日期贡献 y−b。对原机会等权平均后乘 10000 得 bp。b 是事后反事实。原大赢家金额保留对原赢家集合取 Σy/Σr，包含改为亏损的交易，不以新产生赢家替代。[report103.py](report103.py) 按原日期、逐股、样本组分别核对。错位对照只移动成熟序列中的主动放弃指示，按每股长度乘 j/1000 向下取整循环平移，j 取 1 至 999，保留各股数量，不计成交受阻和持仓冲突为主动放弃。小样本错位会重复，仅作描述。

### 检验与复现

[score103.py](score103.py) 预测 160 项、交易 140 项、大段捕获 20 项、预留 4 项。Holm 324，累计首位界 0.05/6885。Brier 相对改善、召回差、捕获差、单股配对全期对数差均乘 100，要求 >1。全组只汇总逐股配对效应，账户不合并。开发 60 日块抽到 843 日，种子 5303，3 对 1 的两单位差，正态与模拟低者 ≥80%。[功效](report/power.csv) Brier 19、召回 7、捕获 3、交易 2。评价含空日同步循环块 60、20、120 日，种子 5301，每宽 250000 次，基本 95% 区间，中心化单侧加一，空分母按不利计。100 个决定日、正负各 100、独立正例 100、3 年 3 行业、删最佳日、任一年或行业仍正等要求保留。交易笔数不代表独立事件支持。正式 PIT 等前提不足，保留诊断值，正式 p 统一为 1。

**核验中修正了两处实现问题。** 开发锁前，旧脚本固定检查 128 项预测，R103 按本轮协议改为 160 项。归因初算中，非牧原按原卖出日清算误用了实际交易收益。现按两日开盘价各自重算，在 [回归测试](test103.py) 中另用独立公式逐笔复核原池及两外组 5,446 笔延迟成交，含 605 笔卖出日期不同。牧原整手独立重算。修正未改变信号、实际交易、净值、阈值和推断。两套最终输出均已重新生成相关文件。

两套输出从同一核验输入开始，各 356 个文件逐路径逐字节相同。检查前缀、原 K 键、跳过后恢复、受阻、到期、延迟峰值、35,828 条决策、35,042 条原已平配对、9,333 个账户场景、158,682 条含对照与压力的交易记录及 960 行推断。[页面检查](test_view.cjs) 在 Node 模拟节点下验证 283 页、3,034 个可用规则视图和 7 个空页，未做浏览器像素级检查。最终执行步骤退出码均为 0。冻结引擎与三份输入锁实测摘要见 [audit.json](report/audit.json)。未运行正式全池或 ETF 回放，stock_issues、etf_issues、etf_coverage、production_replay 本轮均未测。无正式 CI、实盘或新样本外签发。
