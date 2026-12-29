# R94　复算手册

[主报告](README.md) · [事前协议](protocol.md) · [上游复算](../R93/reproduce.md) · [摘要](report/audit.json)

父提交 efbb06b3a302c3fde02c6c7249cbc10b18ee21f9，协议提交 e76796a67e59077f74e98062de8446477c7c73bb。实测 Windows、Python 3.11.18、NumPy 2.4.6、pandas 2.3.3、SciPy 1.17.0、PyArrow 23.0.1。以下从仓库根目录运行，文件使用 LF，启用断言。公开核对可直接执行 `python -B research/muyuan/R94/test94.py`，9 项运行，5 项依赖本机授权数据。

## 输入和执行顺序

EV 为仓库外研究证据根，LAKE 为 Alpha Lake 的 data/lake。R91 指已有的 R91/repeat，SRC 指 R91/source，OLD 指 R93/v2。SEC、O 为仓库外两个尚不存在的新目录。须先按上游手册恢复输入和依赖。每条命令独立退出 0 才继续。不能用另一批行情代替锁定文件。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R94"
python -B scripts/check_integrity.py
python -B research/muyuan/R92/lake92.py $LAKE $SRC $SEC
python -B "$n/data94.py" $EV $R91 $OLD $SRC $SEC $O
python -B "$n/fit94.py" dev $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/score94.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/fit94.py" eval $EV $O
$env:OPENBLAS_NUM_THREADS="4"
python -B "$n/infer94.py" $O
$env:OPENBLAS_NUM_THREADS="1"
python -B "$n/report94.py" diagnostics $O $OLD
python -B "$n/report94.py" report $O
python -B "$n/review94.py" $O
python -B "$n/test94.py" $O $OLD $EV $SRC
```

- [输入重建](data94.py) 核对 R93 公开表、私有开发/功效/评价锁、R88 交易账本及沿用的原始摘要。ALR 原池使用 R34 复权、R44 分钟隔离、R79 权益、R83 特征和 R88–93 事件链。R88/report/pairs.csv 按 peers 与 E 筛选，保留原顺序编号 1–745。复建首次触发、实际入场和退出，与原记录逐笔核对。冻结引擎及三份输入锁见 [摘要](report/audit.json) 的 inputs.upstream.frozen。
- Alpha Lake 沿用 R54 治理资金、R62/v3 固定及回填宽层和 R91/source 的 bars.parquet、sample.parquet、source.json。外部原始面板 455,145 行。重读四份清单和 408 个分区重建行业表，逐日同行剔除全部 281 股，要求合格同行至少 20 只且覆盖率至少 80%。两份主快照日期均为 2026-12-11，SW2021 为区间回填。宽层沿用原聚合口径。历史未证明首见、修订、披露和许可条件，不能据此认定严格 PIT。
- 本机首轮使用 R93/industry 已锁定同行，第二次使用重新提取的 R94/industry。两份行业包及两次生成的事件、开发预测和评价预测校验一致。第二次在相同开发锁下复用首轮封存的功效表和锁。完整功效和三组 25 万次推断各执行一遍，另对主块最小 p 的 Brier 比较独立按日期索引重抽核对。私有行情、名单、逐行预测和凭据不入库。

## 预测时钟和校准

- 45,039 行事件历史中，评价期合格的 21,754 个时点来自 8,816 个不同的证券与突破日组合。按个股有效交易日计时，停牌跳过，不插补，外部开收盘乘当日复权因子。决定日 d 使用截至 d 的数据。20 日总体波动标准差为 σ，支撑线 F 为此前五日收盘最低。第 d+2 和 d+3 日可能的支撑上界分别是截至 d 最近四、三日收盘最低。对 F(d+1) 取对数比再除以 σ。只在 Tech 和 Damage 的 Z 中增加这两项。
- Long 在 t+20 成熟。Break3 在 d+3 成熟。Tech 与 Damage 到 d+8 统一成熟。First 要求首破前相对下一有效开盘的最大对数涨幅达到 3σ，最远 d+20。Late 和 First 到 d+20 成熟。触线日不计入达标。开发末和评价末分别截断。未来路径只用于标签与事后归因。普通前缀只限制 Late 的预测和阈值范围，拟合及校准使用全部合格历史，正式支持另查普通子样本。
- [训练](fit94.py) 复用 [R92 特征公式](../R92/protocol.md) 及 [R93 训练逻辑](../R93/fit93.py)。每时点按年扩窗，排牧原、目标股票与历年同业，预测牧原另排养殖。原池决定日加 60 市场日及标签成熟日均严格早于年份起点。内层逐年前推。BRIDGE 用固定行业留出，外部按申万隔离，宽层单列。只在训练折内估计投影及标准化，截于 ±5，逻辑回归 C=0.1。外部仅做迁移评价及本层历史功效规划。
- 四种映射及自由斜率惩罚见 [协议](protocol.md)。受限拟合和内层校准各至少 50 条且每类至少 10 条。正式外层至少 1,000 条且各类至少 50，内层至少 100 且各类至少 20。[类别数](report/class_support.csv) 为年度训练折极值，Late 的额外限制计入 [支持统计](report/folds.csv)。[R93 对账](report/prior.csv) 覆盖三个复用端点，开发和评价匹配 64,308、73,509 行，其中有分数 58,118、70,850 行。概率和提示线最大差为零。
- 逐股、逐时点、逐臂独立采用内层概率 90 分位，严格超过才提示。冷却 10 市场日，前 241 日误报和待定合计少于 8，命中在统一成熟日之后释放。Raw 与 Offset 在同一折严格保序，但概率空间线性插值的分位数会受变换影响。测试中对 3 个差异重新拟合并手算两端点插值，均来自 FIXED_ONLY 的 Z，分别为第 3 日 Damage、第 3 日 Break3（牧原）、第 5 日 First。保留原协议阈值，Long 完全一致。非负约束出现常量时保留平分，不能靠原分数打破平局。

## 统计与复核

- [开发功效](score94.py) 用 2020–22 年 728 个市场日的日序列，60 日同步循环块重抽至评价期 843 日长度，种子 5303。以 3 对 1 为设计差异，累计首位水平 0.05/3793，正态和模拟功效取小。先锁开发及功效，再算评价。[评价](infer94.py) 用实际 843 日含空日的日序列，所有股票、层和任务共享市场日期抽样。种子 5301，60、20、120 日各 250,000 次，基本 95% 区间和中心化单侧加一检验。重抽分母存在零或噪声退化时保守置 p=1。
- [检验表](report/tests.csv) 中 arm 相对 ref，Brier 改善为 100×(1−候选误差/参照误差)，召回差为 100×(候选命中−参照命中)/正例数，分别检验超过 1% 和 1 个百分点。每个时点同一突破只计一次。每宽 1,260 个比较，另保留 4 个位置。p、holm1264、bound3793 为受限诊断，strict_p 才是正式值。删行业、年份、最大贡献日后仍须为正。规模、支持、稳定性、功效和 PIT 分开核查。未因缺分或结果相同减少检验数。
- [模型表](report/models.csv) 的 scored 含未成熟，n 为各臂共同评分且成熟，support 为其中满足训练支持的行数。年度前 10% 按成熟数向下取整，同分按日期和代码排序，不能将常量概率的名单解释为排序能力。逐股共同误报取两臂成熟误报较小值，截到各自达到该值的时点，零额度不计。同步错位按相同市场日偏移移动候选与参照之差，只保留同股有效配对。
- [诊断表](report94.py) 中 year=0 代表跨年合并，calls 的 k=0 为三时点去重。触发分组覆盖 745 笔已平，机制表覆盖各时点成熟观察，条件 AUC 仅覆盖其中可评分且实际随后破位的观察。晚加速表区分普通和其他前缀。各表分母不能互换。
- [回归核对](test94.py) 覆盖合成边界、日历抽样、旧轮一致性、逐行标签重建、原提示预算、分位数插值、各表恒等式、主检验与 Holm 重算。完整 14 项通过，退出 0。完整性检查及研究脚本退出 0。未执行正式股票或 ETF 回放，stock_issues、etf_issues、etf_coverage、production_replay 本轮均未测。未使用冻结日之后的数据形成新自然 OOS。
- [复盘页](review.html) 为无脚本离线文件，SHA-256 为 `c4315641400723ffca8cd23ec01114c043a7fe739cf8b7dda05454d3b24ed459`。
