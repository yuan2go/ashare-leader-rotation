# R51 数据、公式与复现

[研究报告](README.md) · [协议](protocol.md) · [参数](design.json) · [校验清单](SHA256SUMS) · [私有中间文件摘要](report/private_index.csv)

## 版本与范围

2026-12-21。已读两级 AGENTS。research/muyuan-volume-price 在 R50 的 51d52cfc6aca9122a1846cc92bcf3ba8d09ad59b 基础上追加 R51。R42 锚点 3e501bdfa56577b0ed575ef618a50a9184c781c7。先提交[协议](https://github.com/yuan2go/ashare-leader-rotation/commit/c24b894776d63bee953cf3b56591e8c35d39f683)，再提交[主实现](https://github.com/yuan2go/ashare-leader-rotation/commit/d2061a0b61d05281ff3b60fa3568d81b3dd01229)。已看主结果后才登记[附加时序诊断](https://github.com/yuan2go/ashare-leader-rotation/commit/6254039625136609826f8d4ea6e8514cd15cdf28)。第二项突破条件对照是在读取时序诊断后追加，两项均属[描述性实现](https://github.com/yuan2go/ashare-leader-rotation/commit/af951de3dea67d7a47140bce1151d9fcd353d4f7)，不改变任何主预测、阈值或结论。

[原料清单](../R42/inputs.sha256)36 项已核对。只需其中 r34/assets.csv.gz，SHA-256 为 b76d9e69caa3de83908d58b0e40a4029008ad48695f9d0830eed29b931467081。R50 清单 SHA-256 为 0e22d8f1ac38701df106a2c7a296c6fd437454bfb054124e10bc8fbb8cc26bd8。R50 私有面板原件三项指纹也已核对，本轮重新从日线构造，无需 R50 私有面板。调用已验哈希的 R50 特征、日期、数据校验、标签、年度留组及拟合原语。R43 固定组与统一日历，R44 三个不符日继续隔离。R50 公开复算通过。

[日线覆盖](../R50/report/coverage.csv)为 2015-01-05 至 2026-11-20，2,887 个市场日，21 股共 59,307 条原始记录，1,320 个空格含上市前。原价乘当日 f 得复权高低收。600428 的 2020-09-17、10-16、10-20 不使用。固定存续行业和全期修订行情不能恢复完整历史可见性，未知空格不补价。无 ETF 信号，不读分钟、账户或卖单。只评价价格路径，未计算成本、税费或可交易收益。临近截止的 2026 年 11 月部分案例未成熟，未引入后续日期。DRAFT_NOT_LOCKED，T_lock 为空，历史资料已多轮使用，新增自然 OOS 为 0。

## 逐日口径与证据索引

1. [输入与特征](paths51.py)只读收盘及以前。方向 d 为过去 20 日复权对数收盘变化符号，S 的五类历史分位见 [R50](../R50/protocol.md)。评价期每期限 19,740 股日，238 次无信号（缺当日 10，历史不连续 115，方向持平 113）。其余 19,502 次中有 1,029 次缺少连续 11 个有效 S，置 incomplete，变化量记零并附指示，不以缺失触发背离或衰竭。稳定方向需 11 个有效且同向。年龄从首次连续有效同方向开始计，最大 60。配对和训练都在读取未来标签之前确定可用特征。
2. v、acc、positive 见[参数和先验定义](protocol.md)。顺向收盘 y=d×log(复权收盘)，区间内用同一当前方向定向。efficiency5=(y[t]−y[t−5])/五日逐日绝对变化和，分母为零记零。push 为最近五日效率减此前五日效率。depth 为最近十一收盘内最大运行峰谷差除以日波动。recovery10 为自首次最深谷至今收复的峰谷差比例，封顶 1，无跌幅为 1。new 为严格超过前 20 日顺向最高收盘，divergence 要求同时低于前十日 S 峰值至少 10 分。spacing 是最近两个创新间隔的差，few 为创新不足三次，since 为距最新创新日数。exhaust、first 为衰竭和首次进入，逻辑见协议。以上列无未来成交输入。
3. [预测](fit51.py)从 2016-12-09 起采训练决定日。每年初使用成熟日严格早于当年首日的 15 只股票，固定行业留出。各折训练标准差为总体值，极小值用 1，标准化后截断至 ±5，截距不罚。最小化平均交叉熵加 0.05 倍非截距斜率平方和。每期限 4 年、5 组、5 个模型、4 个任务，合计 1,200 次拟合。预测保留 8 位小数计分。[年折与股票](report/folds.csv)、[完整参数与列顺序](report/models.json)中截距在首位。T 为 R50 基准，V、A、E、X 见协议。F_T 表示 T 对 F 的预测，其他类推。
4. [5 日](report/events5.csv.xz)、[10 日](report/events10.csv.xz)、[20 日](report/events20.csv.xz)分别含 19,372、19,262、19,042 个成熟股日。i 为 R43 零基市场日序号，maturity 为终点后一日，无标签时 −1。主期 230 次待成熟、10 次未知。空标签不计零。[完整状态](report/counts.csv)。z[j]=d×(x[t+j]−x[t])，R 屏障为 0.75 倍过去 20 日对数差样本标准差乘 √h，K 固定 0.05。连续两收盘 z 不高于负屏障，期末 z 不高于负半屏障。safe_days 在 R 第一次连续两日触线时记第二日序号减一，无则 h，不要求终点确认。recovery 为曾触及负 R 屏障且终点回到顺向。它和历史特征 recovery10 含义不同。
5. [检验](stats51.py)按有效股日等权，保留完整决定日向量，误差 L=(预测−实际)²。g=1−均值 L新/均值 L旧，统计量 u=均值(0.99L旧−L新)。同日所有股票一起按循环块重抽，每次截尾至 940 日并重算分母。用重抽偏差 u*−u 不小于 u 的次数加一除以 10001 得单侧 p。g 基本区间为 g 减重抽偏差的 97.5% 和 2.5% 分位。交并取较大 p 后做 Holm。区间未多重校正，未在重抽内部重训。非重叠起点 offset 是决定日相对首日模 h。drop 指逐一删除股票后重算评分。[校准表](report/calibration.csv)按概率 0.1 等宽分箱，编号从 0 起。
6. [配对](report/pairs.csv)各设计独立无放回。在时间扫描中仅配对先前尚未使用的合格日期，先锁日期再看双方成熟，pos 和 neg 指强度增强与减弱，或衰竭首日与未衰竭，日期顺序可能任一在前。S_gap、return_gap 和 vol_ratio 为绝对 S 差、20 日绝对对数变化量的差的绝对值及日波动比。距离为三项规范差平方和，最后一项为 log(比值)/log(1.3)。主表中未成熟的配对保留。按各年初截断重配与全路径一致。没有随机分派，不作因果断言。
7. [预警明细](report/alerts.csv.xz)的 pctT、pctX 以本股此前 252 市场日滚动排序，历史包含各年当时预测，至少 120 个有效，半并列。topT、topX 为分位≥0.9。first 后缀指评价期内首次进入，前日无提示即重启。配对所用无后缀 first 读取期前状态，故同业首次预警 530 个、配对首日 526 个。spaced 以每股最近一次采纳的同类预警隔 10 市场日。recall 分母为该类有资格的全部转折股日，非独立事件数。空白预测日无预警，但不会记为未来无转折。
8. [极值诊断](timing_plan.md)使用[事后时钟](report/pivot_clock.csv.xz)，信号日要求前后十日完整，仅为完整核对，不能回填预测。按各股各方向机会时钟穷举非零错位，按提示跨股加总。[条件对照](breakout51.py)仅留能观察提前窗口、S 完整且标签成熟的创新股日。daily 每日计数，first 仅计连续创新首日，此处 hits 为提示后五日内有极值的提示数，可重复覆盖同一极值。[逐条证据](report/breakout_events.csv.xz)。两项均已看历史结果，未设新增显著性主张。

## 复现与边界

使用 Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。仓库根目录执行，公开部分不依赖私有行情，检查事件、年界、模型、配对限制、合成路径和汇总，不能由此证明原始价格正确。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root="$PWD"
study=research/muyuan/R51
python scripts/check_integrity.py
(cd "$study" && sha256sum -c SHA256SUMS --quiet)
python "$study/verify51.py"
python "$study/timing51.py"
python "$study/breakout51.py"
~~~

有权限使用原快照时，在 PRIVATE 设置含 r34/assets.csv.gz 的绝对目录，沿用上述环境。只在临时副本中生成受限面板。

~~~bash
work=$(mktemp -d)
mkdir -p "$work/$study" "$work/data"
cp data/calendar.csv "$work/data/"
cp "$study"/*.py "$study"/*.md "$study"/*.json "$work/$study/"
cd "$work"
for n in 42 43 44 49 50; do
    ln -s "$root/research/muyuan/R$n" "research/muyuan/R$n"
done
ln -s "$PRIVATE/r34" r34
for f in fit51 evaluate51 audit51; do python "$study/$f.py"; done
python "$study/timing51.py" build
python "$study/breakout51.py" build
diff -qr "$study/report" "$root/$study/report"
~~~

[截断](report/cuts.csv)覆盖 1,751 个日期，含全部衰竭首日、背离日及周期抽查，重算 [105,060 个预测](report/prefix.csv)，最大差低于 3e−16。[独立审计](audit51.py)标量复核训练和评价 [144,224 条成熟记录](report/labels.csv)及[全部预测方程](report/equations.csv)。梯度绝对值上限低于 1.17e−7，预测与公开值最大差低于 5.1e−9。公开重建主表 11 张、时序 3 张、条件对照 2 张，所有主检验失败均保留。另在干净临时副本从日线重新生成 report，逐文件比较退出 0。拟合、评分、审计、公开复算与两项补充诊断退出码均为 0。汇总查阅中一次透视表因方向和稳定标志共用数字键报错，改为维度和键联合索引后核读，不影响生成文件。

[生产原包](../../../results/data_audit.json)记载 stock_issues=0、etf_issues=0、production_replay=true，50 股 136,476 行。ETF 截至 2026-11-20，159915 自 2020-01-02 共 1,667 行可见 1,666，缺 2021-02-08。同期 159919、510050、510300、510330、510500 各 1,668 行可见 1,667。588000 自 2020-11-16 共 1,459 行可见 1,458。这些是既有记录。本轮未做生产回放、正式双端验收、CI、交易或真实前瞻。正式配置、两引擎、三输入锁、results 与 R42 锚点无差异。完整性检查退出 0，以下为实测 SHA-256。

~~~text
090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80  engine.py
26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945  offline/engine.js
3dc3639a1b498c2e1620a9d5eecb18da477357293005f75826dcdd8bd717f55a  policy.json
3d7368c679d4ed6935bbd0769cd0acf96f29b5a6bdbe9ba77d46de0878dc2c75  inputs.py
ee9336ef3e41da02d0dd1e9045eeb6e623465d6ec1727d52123b38ebd3b2ffca  offline/input.js
~~~
