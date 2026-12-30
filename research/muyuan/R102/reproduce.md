# R102　复算手册与证据边界

[研究结论](README.md) · [事前登记](protocol.md) · [R101 复算](../R101/reproduce.md) · [开发锁](report/lock.json) · [审计清单](report/audit.json)

父节点 ecc32c9a81b70cb37079f66bf74f267e9124a0cb。协议提交 a5579ea3e1ade658686ea1deec4cfc7ee25ea71d。先提交协议，再开发、封存和评价，结果另交。已看到以往轮次的同段历史。新增自然 OOS 为零。

|文件|SHA-256|
|---|---|
|protocol.md|a494527a45081a15136256a62a478ec9720497418756b02cc6d7a0d47ffeb753|
|report/lock.json|307423a04de3496f69270136a731dde88f88e9a0c13f6ff1e3a3f5a1f377dba3|
|report/audit.json|38db8337c58a3305636d5668a99abe5b8aea636ace36c056d1daa5e3d35889bb|
|本地 index.html|c041738958ec1779f098d34050f66e1a3ef70b7353ccb28849960d412e804aa8|
|本地 single.csv|b47579c1f3319e9e67618b4213043b1d8758720a4702ba9e8057e0c6025c8912|

## 运行

仓库根目录。Python 3.11.18，NumPy 2.4.6，pandas 2.3.3，SciPy 1.17.0，PyArrow 23.0.1。开启断言、UTF-8，输出 LF。OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS 各设 1。Node.js 14.15.4 用于本地脚本测试。以下 EV 代表有权使用的仓库外证据根，LAKE 代表 Alpha Lake 的 data/lake，SEC 是新建的同行输出路径，OUT 是全新本地目录。复算请替换路径。仅前两步可只用仓库与相应依赖。上游材料不完整不能重建真实交易路径。

~~~text
python -B scripts/check_integrity.py
python -B research/muyuan/R102/test102.py
python -B research/muyuan/R101/test101.py EV/R101/v1
python -B research/muyuan/R92/lake92.py LAKE EV/R91/source SEC
python -B research/muyuan/R102/data102.py dev EV SEC OUT
python -B research/muyuan/R102/fit102.py dev EV OUT
python -B research/muyuan/R102/book102.py dev EV OUT
python -B research/muyuan/R102/score102.py dev OUT
python -B research/muyuan/R102/data102.py eval EV SEC OUT
python -B research/muyuan/R102/fit102.py eval EV OUT
python -B research/muyuan/R102/book102.py eval EV OUT
python -B research/muyuan/R102/score102.py eval OUT
python -B research/muyuan/R102/attribute102.py OUT
python -B research/muyuan/R102/route102.py EV OUT
python -B research/muyuan/R102/report102.py OUT
python -B research/muyuan/R102/test102.py OUT
python -B research/muyuan/R102/private102.py EV OUT
node research/muyuan/R102/test_view.cjs OUT
~~~

两个独立输出目录从同一份已核对的上游和同行材料复算。开发、评价、统计、归因、HTML 与明细共 348 个文件逐字节相等。逐一比较相对路径及 SHA-256。重复构建仅验证确定性。每个 OUT 包含一个本地索引、283 个独立页面、逐股 CSV、开发锁及评价底稿，无须服务器。代码按六位文本读取，辅助名称取自 EV/R63/v1/raw/20261224 的 basic_D、basic_P、basic_L 三个 JSON，名称不进入模型，缺名称显示历史代码。仅在授权本机使用这些输出。

## 输入和因果顺序

- [data102.py](data102.py) 逐层核对 R101/v1、R100/v1、R99/v1 与 R98/v2 锁和相关评估文件。固定 R99 波段库及 745/33 旧样本。继续使用 R98 已封存日历和面板、R100 的 K 和 U 快照及 R101 交易基准。沿 [R100 证据链](../R100/reproduce.md) 核对 R34、R54、R62、R79、R83、R91 与 R96。未把资金流或回填数据引入纯价臂。开发阶段不使用本轮评价答案，评价前复核开发锁。开发期受阻事件和历史缺口限制照旧。
- 以 [R92](../R92/lake92.py) 重建 Alpha Lake 408 个分区的同行矩阵。先剔除全部 281 股，同行至少 20 只且有效覆盖至少 80%。核对矩阵和清单摘要，再复用锁定的等价特征。R62 回填行业用于年度隔离，R50 为固定分组。纯价原池及牧原属 FIXED_ONLY，行业特征和外部数据属 REVISED_PROXY。缺逐日首见快照、版本与完整再分发授权证明，均不升为正式 PIT。批次 EXT59、EXT90 各覆盖 26 个行业，始终与训练分离。
- 原池 20 股 2015–2019 前史，2020–2022 开发。主评价窗口为 2023-01-03 至 2026-06-30 共 843 个市场日。主窗口 K 发单 5,968 个、U 机会 3,675 个，D 清算成熟各 5,837、3,664 个。两个指定案例各另有 2 个 K、2 个 U，案例不计入正式检验。7 月初与月底各自现金起步至 12-29。另核 EV/R101/Single-20261230/source 下 live/rt_k.json、raw/adj_factor.json、raw/stk_limit.json 的摘要、前收、时间、代码及开盘边界，只把已知 12-30 收盘快照用于 [延伸核算](report/extension.csv)。对前段净值按 1e−12 核对，无同行分支。没有在线下单或拉取新行情。

## 特征、预测和成交

1. K 为原 K7 实际发单日。U 仅取实际买入后五日破位早于 D 的时点。独立本金计算 K 次开至 D 下一次可卖开盘的扣费收益 rD，提前退出收益 rU。K20 的标签为 rD ≥ 0.20。Uh 的标签为 rD − rU ≥ h/100，h 属于 5、10、15。D 清算日才成熟。未成交、未成熟保留空值。[稀有收益分组](report/tails.csv) 的高分与非高分互斥，低半区是后者子集。K 的 real 是 rD，U 的 real 是差额。
2. [fit102.py](fit102.py) 复用 [R100 快照](../R100/data100.py)。以含当日的 20 日对数波动 σ 缩放。B 含波动、1/5/20 日推进、相对 K、5/10 日支撑、持有峰值、D、入场开盘距离与年龄。K 当日用收盘占位。Z 增加 10 日效率、广度、极值、五日推进差、20 日回撤与高点年龄、低点恢复、隔夜及日内差、K 后净推进相对路径长度、峰值年龄和破位深度。R 取同行齐全子样本上的 Z，I 再加同行 1/5/10 日收益、相对同行十日强弱与同步方向。按训练折标准化、残差化、截断至 ±5，逻辑 C=0.1。
3. 每年滚动，只用原池 20 股已成熟的历史，训练决定加 60 个市场日与标签成熟均严格早于目标年首，排除目标及固定、历史重合行业，牧原再排除养殖。内层逐年向前预测。Offset 调截距，Free 再估斜率。外层 1000 且各类 50、内层 100 且各类 20 才有正式拟合支持。受限诊断两层均需 50 且各类 10。[年度折](report/folds.csv) 共 192 行，K20 价格与同行分别仅 8/24、2/24 折达正式门槛，U 三档均 0。特征、标签与交易决定分离。
4. [book102.py](book102.py) 只读取收盘已知状态。U 保存当时的前五收最低 S 和持仓峰值 H。Line、High 早卖后，分别等合格收盘 ≥ S、严格 > H。若早卖未成交则不行动。每个 K7 周期最多尝试一次，失败不重发，买回仍由原 D 退出。Shield、Lake 对应价格 Z 与同行 I。K20 或 U10 任一 Offset 分数严格超过同折内层第 90 分位就留到 D，两者都缺也留到 D，其他照 Line。[投票](report/votes.csv) 分开记缺失。After 从 D 实际卖出当日计 20 个有效收盘，突破原峰值才允许额外一次买回，按新开盘重启追踪，优先原 K，已持仓不叠加也不递归。E、Hold、Early、Path、Direct 及 K7 的冻结账户和逐笔沿用 R101。
5. 统一下一有效开盘全额买卖，受阻买放弃、卖顺延，不叠未决单。牧原用 R78 每账户 40 万元、整手按分、佣金下限及现金分红送转。其他股票用复权比例净值，佣金单边 2.5bp，卖出税 2023-08-28 前 10bp、之后 5bp，正常滑点 2bp。独立施加滑点 7bp 及原决定流晚一天。原池 K7 在两种成本下均买入 342 次，四条 U 规则均保留。延迟时 K7 成交 334 次，Line、High、Shield、Lake 分别缺 1、2、1、1 个原买点，不能视作完全配对。原池 Line 正常、7bp、延迟的净收益中位数为 +7.63%、+5.13%、−1.15%，Lake 为 +9.22%、+6.76%、+6.50%。[对齐表](report/entry_alignment.csv)
6. [route102.py](route102.py) 用同一原始本金在完整 K7 周期内合并买回，复算 51,816 条含对照的配对。大组保留为同本金新规则净收益之和除 K7 同组之和，分母须正。中组要求 U 决定子集平均差及全部中组差额均正。After 改变入场集合的股票无法匹配，整股标未知。逐股严格筛查另要求相对全部七项参照的对数差乘 100 都超过 1，回撤不劣 E 和 K7，7bp、延迟仍赚钱且优于参照。三项达标只是前置描述。没有可确认通过全部条件的新增规则。

## 核算和统计

[attribute102.py](attribute102.py) 对账现金、持仓与交易。单股期初净值 1。净收益 = 已平盈利 + 已平亏损 + 未平损益。最大回撤取从含期初的历史最高净值至谷底的最小比值减一，恢复为首次回到该高点。每笔持有只截取峰谷内的部分，按各笔净对数变化求和。隔夜归前收持仓，日内归开盘后持仓，另列交易摩擦与整手、权益差额。最差部分占比用各负贡献绝对值之和作分母。连续亏损按这些交易片段计数。

对上涨段 [a,b]，令 w = ln(Cb/Ca)。按前收至开盘、开盘至收盘两段，拆出首次参与前、持有中、两次参与之间、最后一次离场后、全程缺席。五项之和等于 w。净捕获分子为 ln(NAVb/NAVa)，含成本和权益差。先按股内总宽度加权，再汇总股票分布。按主协议用高点确认日归入重抽。[periods.csv](report/periods.csv) 是推断完成后增加的描述性恒等分解，互斥的完整大段、其他完整段与段外各段净对数差相加等于全期，不参与择优、检验或改阈值。

[score102.py](score102.py) 对各股分别反求被动持有比例，使事后日均持股暴露匹配，最大绝对误差小于 3e−14。该混合仅作对照。主交易统计量为 100 乘逐股配对对数增长差的等权均值。预留全空名额在预注册交易差中贡献零差，单股报告将收益标为未知。[分布](report/stocks.csv) 和 [分段解释](report/periods.csv) 只统计有数据股票。捕获只用有大段者，故外部各项分母有别。停更按末价，并另给未平股票终值归零压力。

- 4 任务 × 2 层 × 2 校准 × 2 指标 × 4 样本共 128 项。Brier 取相对改善，召回取差。预警同股冷却 10 市场日，前 241 日误报与待定合计不足 8 才允许触发，成熟真阳性次日释放。[scores.csv](report/scores.csv) 另列等误报、年度前一成、日期错位诊断。交易与预警口径分开。交易 5 臂 × 7 对照 × 4 样本共 140 项，另 20 项大段捕获差。[同步错位](report/phase.csv) 同时移动所有股票的持有路径，主窗 842 次非零错位，只作价格时序诊断。
- 预留 4 项、Holm 292，累计首位界 0.05/6561。同步循环市场日块含空日，开发种子 5303、60 日块、抽至 843 日，按 3 对 1 的差额两单位估功效。正态与模拟取低，门槛 80%。[功效表](report/power.csv) Brier 12、召回 0、捕获 9、交易 1 项达标。评价种子 5301、块长 60/20/120，各 250,000 次。基本 95% 区间，中心化单侧加一，空分母按不利计。[推断](report/inference.csv) 各效应乘 100。100 决定日、正负各 100、独立正例 100、3 年 3 行业、删最佳日或任一年或任一行业仍正等限制不放宽。交易表的正例或上涨改善笔数不证明独立支持。严格 PIT 等必要条件不满足，保留原诊断值并将正式 p 固定为 1。
- [test102.py](test102.py) 检验截断一致、相等与严格突破、D 优先、卖单受阻、额外买单失败不重试、20 日边界、缺分、年度复利、分段、成熟和对照效应。复算 9,333 个账户场景、205,842 条交易记录和 864 行推断，含各类重复对照和压力。公开测试重算摘要、Holm 和阶段恒等式。[test_view.cjs](test_view.cjs) 用 Node 模拟页面节点，测试 283 页、3,034 个有数据规则视图及 7 个空页，未测试浏览器像素渲染。
- 上述执行步骤最终退出码 0。引擎与三份输入锁独立检查通过，实测 SHA-256 见 [audit.json](report/audit.json)。未运行正式全池或 ETF 回放，stock_issues、etf_issues、etf_coverage、production_replay 本轮均未测。没有正式 CI、实盘对账或真实成交结论。
