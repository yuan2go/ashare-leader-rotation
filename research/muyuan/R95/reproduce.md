# R95　复算与口径

[主报告](README.md) · [协议](protocol.md) · [R94 输入链](../R94/reproduce.md) · [锁与结果摘要](report/audit.json)

父提交 f854bcafbe3e418ba17b255bf5c95a4c229b1cd4。事前协议提交 764c7cc244227f67b43ee5a1da8a8897ec425284。沿用 Windows、Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1。根目录运行，保留 LF，启用断言。

## 命令

公开版 `python -B research/muyuan/R95/test95.py` 运行 9 项，另 5 项依赖授权数据。可用 `python -B research/muyuan/R95/review95.py` 重建本地复盘页。完整复算先按上游手册恢复研究证据。EV 为仓库外证据根，R91、OLD、SRC 分别指 R91/repeat、R94/v1 和 R91/source。LAKE 指 Alpha Lake 的 data/lake。SEC 与 O 为仓库外两个尚不存在的目录。每步须独立退出 0 后才继续。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R95"
python -B scripts/check_integrity.py
python -B research/muyuan/R92/lake92.py $LAKE $SRC $SEC
python -B "$n/data95.py" $EV $R91 $OLD $SRC $SEC $O
python -B "$n/fit95.py" dev $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/score95.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/fit95.py" eval $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/infer95.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/report95.py" summaries $O
python -B "$n/report95.py" publish $O
python -B "$n/review95.py" $O
python -B "$n/test95.py" $O $OLD $EV $SRC
```

## 数据与时钟

- [重建](data95.py) 核对 R94 公开表、开发、功效及评价锁和 R88/report/pairs.csv。按 peers、E 的原顺序核对 745 笔交易的信号、入场、退出、破位偏移与 R94 的五日标签。按证券和信号日匹配开发与评价共 10,503 个第 5 日观察，复算普通开局、晚加速、首破前空间及三档目标。全部历史和更新时点共 78,695 行，包含早期训练历史与未通过可见性筛选的记录，不代表独立交易数。
- ALR 原池使用 R34-verified/assets.csv.gz、R79 权益、R83/build/panel.parquet 及 R84–94 事件链。宽模型控制项沿用 R83 与 R62/v3，R83 面板 SHA-256 为 fbe90138d8a3652f3d6afe835198686d996de7061ed0738d00d177f398c7f40f。保留 R54/v1/governed.parquet 的治理链。原池价格与锁定版一致，外部原价乘同日复权因子，入场及可卖资格按未复权价格和原状态判断。跳过停牌，不插价。按 R88 原池拟合历史和评价期分别重启，评价用原限制，外部按 R91 两段均用限制。保留入场日首破。
- Alpha Lake 的 bars.parquet 与 sample.parquet 沿原锁，外部原始面板 455,145 行。重读 4 份清单及 408 个分区，重建的 industry.parquet 和 lake.json 与 R94 相同。SW2021 区间回填，两份主快照为 2026-12-11。共同可用特征中的行业对照剔除全部 281 股，至少 20 个有效同行、覆盖至少 80%。外部在锚点及更新点均查状态和行业隔离。股票和市场交易日不连续时，相关同行特征留缺。固定同行宽层按旧成员定义单独比较。未发布行情、逐日分数、外部名单或凭据。
- 两条时钟从有效交易日的复权开收盘生成。t 为突破此前十个收盘最高的信号日，次开盘按原规则进入。u 为首次收盘低于前五个收盘最低，d=t+5。U0/U3/U5 分别在 u、u+3、u+5，D0/D3/DS 分别在 d、再过三日未破位、五日内首次超过早期峰值且未破位。收盘后北京时间 20:00 才能使用当日信息。标签成熟为 R/D 到 u+5，H/L 到 u+10，S 到 d+5，Late 到 d+20，所有空间目标到 u+20 或 d+20。即使已触发也不提前释放。开发与评价末分别截断。

## 训练及推断

- [拟合](fit95.py) 以年首为界，决定日加 60 市场日及标签成熟日均严格早于当年首日。外层排除目标、历年同行和牧原，预测牧原另排养殖。原池 BRIDGE 按固定行业留出，外部按申万隔离。两批外部样本只做各层历史功效和迁移评价。模型训练、内层前推校准和阈值均来自原池历史。迟到更新各用当时可见的风险集，不能按后来是否能观测而缩小早期样本。普通开局按 R94 在全部第五日合格历史拟合，在普通子集取阈值、评分及另查正式支持。
- B 在 [R92 控制项](../R92/protocol.md) 上增加 ln(1+j−t)、ln(C_j/原峰值)/σ_j、ln(C_j/F_b)/σ_j。b 为 u 或 d。原峰值取破位前或截至 d 的最高收盘。宽层增加 WIDE。Z 保留 R92 推进、高低点、回撤、最近五日相对强弱，短窗为 min(5,j−t)。另含 ln(F_b/F_{b−1})、ln(C_b/F_{b−1})、锚点单日对数收益、同行日收益及个股超额，均除 σ_b。更新加入截至 j 相对 C_b 的收盘、高低对数距离除 σ_j，以及是否曾收复和当前是否守住。统计特征仅由截至 j 的前缀决定。标签和确认后的分组字段不进入特征矩阵。
- 仅用训练折估计线性投影、残差与标准化，截于 ±5。逻辑 C=0.1。Free 对原分数做自由斜率校准，Offset 只校准截距，沿 [R94](../R94/protocol.md)。内外层受限拟合各至少 50 条且各类 10 条。正式外层至少 1,000 且各类 50，内层至少 100 且各类 20，达标概率同时查 First 和本身标签。U 为从决定后次开盘到截止日的最大非负收盘对数涨幅，含截止日，普通路径排除破位当日及之后。First 指 U≥3σ_j。历史前推 First 概率三等分，档内对 U/σ 取分位后乘当前 σ 并用 expm1 还原。三档概率为同档中 U/σ≥log1p(x)/σ_j 的频率，保证单调。未获评分保留缺失。
- [功效和提示](score95.py) 保留每股、时点、臂和任务独立内层 90 分位严格超过、10 市场日冷却、前 241 日成熟误报和待定少于 8。命中在统一成熟后释放。共同误报按每股两臂较小值各截到该次成熟误报，零额度不计。年度前 10% 按分数降序、日期代码升序。每个检验内同一突破仅有一个时点。同步错位以相同市场日偏移移动候选与参照预测差，保留有配对的同股同日观察。逐年、逐行业及删除最大贡献日单列。
- [检验](infer95.py) 比较同校准下 Z 对 B。Brier 改善为 100×(1−候选误差/参照误差)，召回差为 100×(候选命中−参照命中)/独立正例数，分别检验超过 1% 与 1 个百分点。先锁定开发及功效，再生成评价预测。开发 728 日，60 日同步循环块模拟至 843 日，种子 5303，设计 3 对 1，水平 0.05/4477，模拟与正态功效取低。评价 843 日含空日，市场日期同步，种子 5301，60 日主块与 20、120 日敏感性各 250,000 次。基本 95% 区间、中心化单侧加一。分母退化或零噪声保守置 1。表内 p、holm684、bound4477 为受限历史诊断，正式值看 strict_p，证据不满足时为 1。

## 分母和核验

- [价格路径](diag95.py) 以固定 745 或 170 为原池回顾起点，外部按锚点状态，未扣费。wait 中 early 为原目标在等待期间已达的次数，可能与 kept 或 lost 重叠。每档 hit=no+lost+kept，new 另列。未确认只在计算全组机会损失时将余量计零。state 是查看结果后追加的第五日价格位置拆分，precision 是独立复核发现差异后的阈值诊断，均未改目标、拟合或主检验。
- [预测汇总](report95.py) 的 paired 对三个时点取共同可评分交集，refresh 只比较两时点同笔更新前后，后者因起算价改变不用于认定独立预测增益。distribution 中区间覆盖为实际最大涨幅落入四分位区间的比例。晚加速捕获 late_calls 回溯初始标签，hit_target 才是当前目标命中。models 中 scored 含未成熟，n 为共同可评分且成熟，support 为其中正式训练支持数。
- [测试](test95.py) 核对有效日标签、边界、前缀、原始记录、等待恒等式、预算、分位数、Holm 和主块最小名义 p 的 Brier 比较独立 25 万次日期重抽。完整 14 项通过，退出 0。独立比较发现 EXT59 两条 U5 的价格比例恰为浮点 1.15，log(1.15) 比 log1p(0.15) 小约 8.3×10⁻¹⁷。保留沿用的后者作阈值。precision 另报 ±10⁻¹² 对数扰动计数，未用事后容差修改预测。
- 完整性检查、研究脚本退出 0。未执行正式股票和 ETF 回放，stock_issues、etf_issues、etf_coverage、production_replay 均未测。未执行真实交易。
- [离线复盘](review.html) 为无脚本本地页面，SHA-256 为 `c902e9d175300f54b792027de5abdca927484604e976dcd55a52fde6643a81ec`。
