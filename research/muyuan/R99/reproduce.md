# R99　复算、证据链与逐段库

[主报告](README.md) · [事前协议](protocol.md) · [R98 依赖](../R98/reproduce.md) · [摘要](report/audit.json) · [开发锁](report/lock.json)

基线 61f2a6871db6c3d854ce4885b6c9643fc89ec2ca，登记 48fd67585120c32341be16b848bf8200805ac0d9，协议 SHA-256 8791104c8e1d9e542c1aab59b121fa22c18898c49fd738ac3b800688c76d3e01。仅历史研究。没有访问真实下单接口。

## 执行顺序

从研究分支根目录启动。Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1，UTF-8、LF，开启断言。OPENBLAS_NUM_THREADS、MKL_NUM_THREADS、OMP_NUM_THREADS 均为 1。EV 表示授权证据目录，LAKE 为 Alpha Lake 的 data/lake，SEC 是仓库外新同行目录，OUT 取 EV/R99/v1 或 EV/R99/repeat，必须为空或尚未创建。命令中以实际路径替换。下列前三步可只用公开仓库执行，完整核验依赖本地证据。

```text
python -B scripts/check_integrity.py
python -B research/muyuan/R99/test99.py
python -B research/muyuan/R99/view99.py
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R99/book99.py dev EV SEC OUT
python -B research/muyuan/R99/score99.py dev OUT
python -B research/muyuan/R99/book99.py eval EV SEC OUT
python -B research/muyuan/R99/score99.py eval OUT
python -B research/muyuan/R99/library99.py OUT
python -B research/muyuan/R99/report99.py OUT
python -B research/muyuan/R99/test99.py OUT
python -B research/muyuan/R99/view99.py OUT
python -B research/muyuan/R99/private99.py OUT
```

每步须退出 0。公开视图无参数从本轮 report 重建。完整复算依赖 R98/v2、R91/source、R79/v1 及 R96/MY_20260731_20261229 等上轮锁定输入。不要使用实时接口覆盖冻结快照。先核对 R98 开发锁和公开聚合，再核对授权面板、旧分数、账户和新同行摘要。R99 在两个独立输出目录分别跑完开发、封存、评价、逐段库、报告和打包，最终 62 个文件的 SHA-256 逐一相同。共用同一冻结历史、R98 预测和执行原语，重复构建只证明可复算。

|文件|SHA-256|
|---|---|
|report/lock.json|a6b1b308a15f44cf9dd3149173617ad63af314bc1b6f4c225a845bec403835f1|
|report/audit.json|878aa32f5997ebc19b0bf4d316d3dc23d892cddfe59c4bbba92bad839b7a1492|
|review.html|029a1cd1a760964ce520e49feabd46334385edb42d160eee2acf04f47f2a04da|
|私有 waves.html|9653d0ee1940f4857bc51fc94e21e5ccaaf55dc7bedb2145e9132eff214c7338|
|私有 wave_tables.zip|3ea3ab3b657238755b766a50ac3387eadd843fad2dedc47a607ffe24711d5474|

## 覆盖与限制

- [core99.py](core99.py) 验证 R98 审计、R34 原始资产、R54 治理版、R62、R83、R91 输入与两份冻结引擎和三份输入锁。R54 资金流不参与交易。牧原沿 R79 与 R96 日线、复权、日历、限价和停牌快照，至 2026-12-29。原 20 股及牧原纯价 FIXED_ONLY。R92 从 408 个分区重建剔除 281 股的同行序列，要求至少 20 个有效同行和 80% 覆盖。回填行业、外部均属 REVISED_PROXY，不作严格 PIT。行业日对数均值只在整段有效时求和，超额为个股累计对数涨幅减同行和。停牌日跳过，按个股有效日计。
- 2020–2022 开发期原池缺开盘限制，沿无阻塞规划。共同评价 843 日，原池 16,850 有效股日、10 停牌股日，牧原 843。外部两组各 26 个抽样行业，102,140 / 101,494 有效股日，2 / 5 只无记录保留现金，11 / 7 只中途终止沿末值，另计剩余股票市值归零。外部入场继承 R98 的非 ST、开盘状态可查、行业可用且不重叠门槛，退出不受行业限制。连续目录不补上市前和停更后行情。存活者、选池、历史重用及回填风险仍在。两次牧原复盘为 124 和 102 个市场日。
- 未运行正式 50 股加 ETF 回放、生产准备、双端验收或 CI。stock_issues、etf_issues、etf_coverage 和 production_replay 未测。研究样本覆盖不代替生产状态。未修改策略版本、仓位或生产配置。

## 决策和标签

[book99.py](book99.py) 重新执行五条原账户路径并逐股逐日核对净值、收盘及开盘后暴露，绝对容差 1e−12。沿 R98 的 T/F、C5、P/D 三节点决策及缺分回退。详见 [R98 特征与决策](../R98/reproduce.md)。新增三条只读有效收盘、开盘约束和历史状态。B10 为收盘严格超过此前 10 收盘最高，X5、X10 为严格低于此前 5、10 收盘最低。K 为 R84 转向状态机从跟踪最低收盘起反弹至少 7% 当日的一次性确认。持有时峰值从买入开盘开始，随后仅以收盘抬升，收盘不高于峰值的 93% 触发退出。受阻买单取消、卖单顺延，未决不叠单。延迟压力沿原决定流延迟撮合。

牧原 R78 按分记账、100 股整手、佣金下限、权益及滑点取整。非牧原全买全卖按比例扣费，买入乘 1−(2.5+s)/10000，卖出乘 1−(2.5+s+税)/10000，税在 2023-08-28 前为 10bp，此后 5bp，s 正常 2bp、压力 7bp。期末未平按收盘估值。账户收益为各股归一净值均值减一，回撤相对含期初本金的运行最高值。等暴露通过匹配持有与现金被动组合的全期平均持股比例计算。

E 机会用实际该笔买入前净值，K 机会各自从单位本金开始，牧原对应 40 万元。每一开盘的清算净收益等于卖完后的现金除以入场前本金减一。受阻不能计作达标，首次破坏收盘之后再无正向达标机会。Fixed20、Trail7 参考卖出受阻分别延后到首个可卖开盘，未卖保持缺失。Body 的成熟日与参考退出日分别记录。旧 E 参考使用真实连续账的已平净损益除入场前净值。K 时钟即使当下已有仓位仍保留独立机会，实际账户不叠加。

## 本地文件怎样使用

- OUT/waves.html 可离线筛选研究组、代码前缀、低点年份、涨幅档、账户，含牧原案例快捷键。OUT/wave_tables.zip 含 15 张带 UTF-8 BOM 的 CSV。私有脚本 [private99.py](private99.py) 在仓库外生成，代码列请按文本读取。网页仅用自动段，显示值有舍入，复算以 Parquet 及账户数组为准。
- eval/history 按 pool、code、serial 唯一。eval/boundary 包含头尾状态、有效日及末次确认。eval/labels 按 pool、code、clock、stamp 唯一。eval/signals 为各账户原始买单，eval/fills、trades、accounts 为各成本场景的成交、交易和总账。本地 dev 与 eval 的每组 NPZ 另存逐市场日净值、收盘和开盘后持股比例。
- planning 为开发，library 为评价和两个独立案例。各自序号重新从 1 起算，跨视图按代码及低高日期对照。opportunities 一段一行，waves 每段每账户一行，含未参与。matched 每次实际买入一行，仅按开盘落在低点之后至峰值当日的区间归属，serial=0 为段外。attribution 为头段、完整上涨、峰后及未确认尾段的账户净值差。指定 wave1 / wave2 与 auto 单列，禁止重复汇总。ZIP 的 waves 还按已匹配交易提供 cohort_net、realization、open_n，没有段内新买时为空。低点带仓会计入段内收益，入场交易盈亏归回原段。
- [library99.py](library99.py) 用账户峰低净值比的自然对数除以高低收盘比的自然对数得到单段 signed。合计按对数宽度加权。中间 60% 首次越过的对数空间，以开盘切开隔夜与日内贡献并按当时暴露加权。off 为每次完全退出至再入或峰收的缺席对数收益和。兑现率为已平正利润合计除已平非负峰值浮盈之和。峰前卖出含峰日开盘，峰收持仓另列。期末未平保留损益。共核对 138 组账户场景和 134,132 笔交易记录，含压力重复。
- [review99.py](review99.py) 与 [report99.py](report99.py) 仅生成聚合及指定案例。entry_bands 和 paired_K 是事后解释项，无新增择优和显著性声明。paired_K 以代码、信号日、买入日对齐，比较两个不同账户该笔已平的符号，不能作同本金的盈亏差检验。

## 统计和验证

[score99.py](score99.py) 沿用年度扩窗、训练区间隔离、留行业及 60 市场日禁入后的 R98 预测。Z 对 B 加价格路径，I 对 R 在同行可得行加行业，Offset 和 Free 都保留。未用 Body 训练或校准。预警严格超过内层第 90 分位，10 日冷却，前 241 市场日误报与待定合计少于 8。按 Body 成熟后的次日释放，等误报截断只作评价。主召回统计公共决定键，另对同股重叠正例去重检查支持。

标签误差相对改善为 100 × (对照错误数−Body 错误数) / 对照错误数，召回差为 100 × (多命中盈利数) / 盈利数。迁移比较用同形式 Brier 损失及召回差。账户比较为 100 × ln(终值比)。合并日分子分母，含空市场日同步循环块重抽，门槛为 1。主宽 60，另报 20 和 120，每宽 250,000 次种子 5301，基本区间、中心化单侧加一，空分母保守计入。开发块 60，抽到 843 日，种子 5303，取模拟与正态功效较低值。完整支持、删组和判定标准见协议。受限结果只用 diagnostic 字段。

[test99.py](test99.py) 复核未来截断、连续计数、费用、受阻与顺延、原 745/33、标签成熟、边界、成交全额、两种损益归属、自动案例一致和推断行数。非牧原 5,872 笔 K7 逐笔与独立清算网格交叉检查。校验成功不代表模型有效。
