# R96　复算与口径

[主报告](README.md) · [协议](protocol.md) · [R95 输入链](../R95/reproduce.md) · [锁与结果摘要](report/audit.json)

父提交 4a0f2674e0057053c6ae4fd3cfff41b088c0f482。事前协议提交 4e96ebe13fe26a9643a204ecbe3fce23eaabfc5d。沿用 Windows、Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1。根目录运行，保留 LF，启用断言。

## 命令

公开版 `python -B research/muyuan/R96/test96.py` 运行 11 项，另 5 项依赖授权数据。可用 `python -B research/muyuan/R96/review96.py` 重建本地复盘页。完整复算先按上游手册恢复研究证据。EV 为仓库外证据根，R91、R94、OLD、SRC 分别指 R91/repeat、R94/v1、R95/v1 和 R91/source。LAKE 指 Alpha Lake 的 data/lake。SEC 与 O 为仓库外两个尚不存在的目录。每步须独立退出 0 后才继续。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R96"
python -B scripts/check_integrity.py
python -B research/muyuan/R92/lake92.py $LAKE $SRC $SEC
python -B "$n/data96.py" $EV $R91 $R94 $OLD $SRC $SEC $O
python -B "$n/fit96.py" dev $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/score96.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/fit96.py" eval $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/infer96.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/report96.py" summaries $O
python -B "$n/report96.py" publish $O
python -B "$n/review96.py" $O
python -B "$n/test96.py" $O $OLD $EV $SRC
```

## 数据与时钟

- [重建](data96.py) 读取 R95 的 78,695 行事件表，先查三道私有锁、全部公开表、R94 五日标签及 R88 原表。745、170、98 三组用原顺序案例号的集合摘要确认，逐笔核对长期标签与原持有天数。重建 D5 并核对旧时点的全路径空间。输出 events.parquet 共 59,331 行，含训练历史、多个时点及不合格观察。评价预测表 151,042 行含多层、多任务、待定和缺分行。均保留在仓库外。
- ALR 原池使用 R34-verified/assets.csv.gz、R79 权益、R83/build/panel.parquet 及 R84–95 事件链。宽模型控制项沿用 R83 与 R62/v3，R83 面板 SHA-256 为 fbe90138d8a3652f3d6afe835198686d996de7061ed0738d00d177f398c7f40f。保留 R54/v1/governed.parquet 的治理链。原池价格与锁定版一致，外部原价乘同日复权因子，入场及可卖资格按未复权价格和原状态判断。跳过停牌，不插价。按 R88 原池拟合历史和评价期分别重启，评价用原限制，外部按 R91 两段均用限制。保留入场日首破。
- Alpha Lake 的 bars.parquet 与 sample.parquet 沿原锁，外部原始面板 455,145 行。重读 4 份清单及 408 个分区，重建的 industry.parquet 和 lake.json 与 R95 相同。SW2021 区间回填，两份主快照为 2026-12-11。共同可用特征中的行业对照剔除全部 281 股，至少 20 个有效同行、覆盖至少 80%。外部在锚点及更新点均查状态和行业隔离。股票和市场交易日不连续时，相关同行特征留缺。固定同行宽层按旧成员定义单独比较。未发布行情、逐日分数、外部名单或凭据。
- t 为突破此前十个收盘最高的信号日。u 为首次收盘严格低于前五个收盘的最低值。d=t+5。D 以 d 为锚点 b，未触发 u，普通开局要求 max(C_{t+1}…C_d)/O_{t+1}<1.05，且 |ln(C_d/O_{t+1})|≤σ_d。U 以 u 为 b。按有效交易日推进，j=b+k，北京时间 20:00 使用截至 j 的前缀。σ 为截至当天的 20 个收盘对数收益的总体标准差。
- 长趋势指标为 u>t+20，在 t+20 成熟。其余预测截止并成熟于 b+20。主路径从 j+1 开盘起算，第 i 日收盘对数涨幅为 r_i=ln(C_i/O_{j+1})。R 为首个 r_i≤−1.5σ_b 的日期，D 只查至 u 当天。风险前空间 A=max({0}∪{r_i | j<i≤b+20，i<R，且 D 时 i<u})。全路径空间取消 i<R。目标 x 先达要求 A≥log1p(x)，未达先查风险、再查 X5、否则到期。D 若同日风险与破位并发计风险。等长敏感性将 b+20 换成 j+15。整窗未满留缺，分段截断不跨开发期取未来标签。
- K 在 D 取 t…d、U 取 t…u−1 的最高收盘，M=max(K,C_b…C_j)。High 要求后续收盘严格突破 M，New5 要求后续收盘较 max(M,O_{j+1}) 再涨至少 5%。不受风险线限制，D 仍排除 u 及以后。post 以首次创新高的次开盘为基数重新量全路径，剩余收盘为空时留缺。
- [路径统计](diag96.py) 的 coverage、races、peaks、waiting 限原有身份及当时状态。waiting 对第三日合格事件做左连接。第五日缺状态另计，因破位而不能等到的仅在全组机会核算计零。每档 start=miss+lost+keep，end=keep+new。踏空和改善取两次简单空间差的正负两部分，单位百分点。opening 只比较仍合格者的两次次开盘，during 为等待期间从早一次次开盘起算、破位前的最大非负收盘涨幅。价格可达性不含费用或成交假设。

## 训练及推断

- [拟合](fit96.py) 以年首为界，决定日加 60 市场日及标签成熟日均严格早于当年首日。外层排除目标、历年同行和牧原，预测牧原另排养殖。原池 BRIDGE 按固定行业留出，外部按申万隔离。两批外部样本只做各层历史功效和迁移评价。模型训练、内层前推校准和阈值均来自原池历史。迟到更新各用当时可见的风险集，不能按后来是否能观测而缩小早期样本。普通开局按 R94 在各时点全部合格历史拟合，在普通子集取阈值、评分及另查正式支持。
- B 在 [R92 控制项](../R92/protocol.md) 上增加 ln(1+j−t)、ln(C_j/原峰值)/σ_j、ln(C_j/F_b)/σ_j。b 为 u 或 d，F_b 为 b 之前五日最低收盘。原峰值取破位前或截至 d 的最高收盘。基准还加入锚点 σ_b。宽层增加 WIDE。Z 保留 R92 推进、高低点、回撤、最近五日相对强弱，短窗为 min(5,j−t)。另含 ln(F_b/F_{b−1})、ln(C_b/F_{b−1})、锚点单日对数收益、同行日收益及个股超额，均除 σ_b。更新加入截至 j 相对 C_b 的收盘、高低对数距离除 σ_j，以及是否曾收复和当前是否守住。新增量为 ln(M/K)/σ_j、ln(C_j/M)/σ_j、b…j 严格高于 K 的收盘比例、距该段最新严格新高的有效日数（无新高取 j−b+1），以及相邻两日是否高于 K 的状态变化次数。仅使用前缀。特征不含案例号、未来资格和结果。
- TD_Long、TD_Win10、TU_Win10 以第五日为预测时钟，匹配相同证券和突破日，要求两时点信息齐全。B 在这三项使用第三日全量特征，Z 使用第五日全量特征。均在第五日风险集内直接拟合二元目标。其他比较在同一时点以基准 B 对扩展 Z。D5_Win10 是由空间分布推导的概率，与 TD_Win10 的直接二元拟合分开。
- 仅用训练折估计线性投影、残差与标准化，截于 ±5。逻辑 C=0.1。Free 对原分数做自由斜率校准，Offset 只校准截距，沿 [R94](../R94/protocol.md)。内外层受限拟合各至少 50 条且各类 10 条。正式外层至少 1,000 且各类 50，内层至少 100 且各类 20，达标概率同时查 First 和本身标签。First 指 A≥3σ_j。历史前推 First 概率三等分，档内对 A/σ 取分位后乘当前 σ 并用 expm1 还原。三档概率为同档中 A/σ≥log1p(x)/σ_j 的频率，保证单调。未获评分保留缺失。
- [功效和提示](score96.py) 保留每股、时点、臂和任务独立内层 90 分位严格超过、10 市场日冷却、前 241 日成熟误报和待定少于 8。命中在统一成熟后释放。共同误报按每股两臂较小值各截到该次成熟误报，零额度不计。年度前 10% 按分数降序、日期代码升序。每个检验内同一突破仅有一个时点。同步错位以相同市场日偏移移动候选与参照预测差，保留有配对的同股同日观察。逐年、逐行业及删除最大贡献日单列。
- [检验](infer96.py) 按上述两种设计比较同校准下 Z 对 B。Brier 改善为 100×(1−候选误差/参照误差)，召回差为 100×(候选命中−参照命中)/独立正例数，分别检验超过 1% 与 1 个百分点。先锁定开发及功效，再生成评价预测。开发 728 日，60 日同步循环块模拟至 843 日，种子 5303，设计 3 对 1，水平 0.05/5081，模拟与正态功效取低。评价 843 日含空日，市场日期同步，种子 5301，60 日主块与 20、120 日敏感性各 250,000 次。基本 95% 区间、中心化单侧加一。分母退化或零噪声保守置 1。表内 p、holm604、bound5081 为受限历史诊断，正式值看 strict_p，证据不满足时为 1。

## 分母和核验

- [报告](report96.py) 中 models 的 scored 含待定，n 要求成熟且各臂有分，support 为其中满足正式训练支持的行数。long 固定 170、98 和当时仍合格三种分母，未进入当时时钟的只计 not_active。fourteen 保留 R88 相对编号及原有预算下各臂提示，未按后验分组重置预算。annual 按各自决策年汇总。spaces 的预测中位数为逐笔条件中位数的中位数，覆盖率为实际风险前空间落入预测四分位区间的比例。
- matched 按同笔预测交集比较同一个 Long 终点，早期预测事后取交集，不能当成当时已知的筛选。补充的事后代数分解利用 Brier=mean(p−y)²+Var(p−y)，第一项是平均残差的平方，第二项用总体方差。两项各自的前值减后值除以前次 Brier 再乘 100。只解释误差来源，不重新校准，不增加主检验。
- 事后核查数值边界，筛选 events 中 case>0、ordinary、eligible、space 非空且非 D0，按 clock 汇总 space≥log1p(x)+δ 的个数。δ 依次为 −10⁻¹²、0、+10⁻¹²。D5 的 5% 为 18/17/17，U5 的 5% 为 267/267/266。U3 和 U5 的 10% 分别为 136/136/135 和 120/118/118。其余不变。主表保留原对数门限，不改标签。
- [测试](test96.py) 独立重建评价期所有路径与首个障碍，核对 X5、旧高等号、等待恒等式、前缀、成熟、年度清洗、概率单调、预算、两种时钟及 Holm。对主块最低名义 p 的 Brier 项用逐日索引独立重抽 25 万次。完整 16 项通过，公开版 11 项通过、5 项依赖私有输入跳过。研究脚本、完整性与测试退出 0。两引擎与三输入指纹见 audit.json 中 inputs.upstream.frozen。未运行正式股票和 ETF 回放，stock_issues、etf_issues、etf_coverage、production_replay 均未测，无真实交易。
- [离线复盘](review.html) 为无脚本本地页面，SHA-256 为 `2ed8ae2b6ef570ec4e9ac62942e16f3b31ce354be98586d15656f154d9dde7de`。
