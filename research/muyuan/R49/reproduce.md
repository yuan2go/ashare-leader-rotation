# R49 复算、数据口径与失败记录

[结论](README.md) · [协议](protocol.md) · [公式对应列](report/schema.json) · [清单](SHA256SUMS) · [私有输出指纹](report/private_index.csv)

## 版本与复现

分支 research/muyuan-volume-price，启动时远端和本地同为 0ccf4fb0857f951c005dfa5d70a7c5a53819546e。已读两级 AGENTS。R42 锚点 3e501bdfa56577b0ed575ef618a50a9184c781c7，其后 addendum 已有公开结果，未改写前轮。R48 归档清单 SHA-256 为 3422b77a6abb1f2b22550babd292d294ec542ef43aac3f53b24310c94d85f8de。R49 先提交 [协议](https://github.com/yuan2go/ashare-leader-rotation/commit/a4c1613af67dfde55833543f3c8c4a96149ed725)，再提交[主实现及已见基准后的附加对账计划](https://github.com/yuan2go/ashare-leader-rotation/commit/9a3d710af352aba6cc9933f73589bfc3c43e2a8a)和[对账与验证](https://github.com/yuan2go/ashare-leader-rotation/commit/346648727e19766512d1a78dd6ebb55657b797d4)。所有结果在实现后独立追加。

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。以下从完整仓库根目录执行。公开复算不需要原始行情，验证已有的衍生证据、档位、事件、随机带、汇总、检验、风险和逐股差额，无法由此核实真实逐笔成交。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
repo="$PWD"
src="$repo/research/muyuan"
work=$(mktemp -d)
cd "$work"
(cd "$src/R42" && sha256sum -c SHA256SUMS --quiet && python verify_public.py)
(cd "$src/R42/addendum" && sha256sum -c SHA256SUMS --quiet && python verify.py)
for n in 48 49; do
    (cd "$src/R$n" && sha256sum -c SHA256SUMS --quiet)
    python "$src/R$n/verify$n.py"
done
~~~

行情重放使用同一临时目录，PRIVATE 指向持有使用权限的原快照，原料文件名和摘要见 [R42 36 项清单](../R42/inputs.sha256)。先核对身份，拒绝正式前瞻。不要载入他人提供的 pickle，断点验证只读本地当次生成的文件。

~~~bash
mkdir -p stage prior42/R05 prior42/R33 prior43
for f in data.csv input float36.csv r34; do ln -s "$PRIVATE/$f" "$f"; done
for n in 37 38 39 42 43 44 45 46 47 48; do ln -s "$src/R$n" "stage/R$n"; done
tar -xJf "$src/R05/evidence.tar.xz" -C prior42/R05 base.py feature.py
cat "$src"/R33/evidence.tar.xz.0* | tar -xJf - -C prior42/R33 signals.csv accounts.csv
git -C "$repo" show 0ccf4fb0857f951c005dfa5d70a7c5a53819546e:data/actions.csv >prior43/data_actions.csv
sha256sum -c stage/R42/inputs.sha256 --quiet
python stage/R43/admission.py historical
cp -R "$src/R49" stage/R49
mv stage/R49/report expected49
mv stage/R49/SHA256SUMS expected49.sha
for f in fit49 random49 replay49 eval49 audit49 contracts49 bundle49 verify49; do
    python "stage/R49/$f.py"
done
for f in summary accounts scores bands effects risk tests stress raw_bridge pool_bridge posthoc restart; do
    cmp "expected49/$f.csv" "stage/R49/report/$f.csv"
done
~~~

## 预测定义

- [信号与标签](fit49.py)沿用 [R43 输入](../R43/data43.py)。高位为 20 日收益正、收盘高于 MA20、MA20 高于 MA60、距近 20 日最高收盘不低于 −3%。固定 R42 的 F 在一波内首次出现后 1 至 3 市场日的首次再确认产生 B。前次高位距今超过 5 个市场日重启一波。B 仍在途或决定日在前次 T 之前不另授权。核对每个标的、日期及对应 R48 意向，不看未来是否成交决定入样。
- 收盘后对所有高位日构造 H_R 半仓克隆。T 是计划卖出日 D 起第六市场日收盘，T 后一日才成熟。卖后相对持有损失 L=max(0,1−W/H)，W、H 分别是该半仓卖出接回与原样持有的终值。严重标签为 L≥0.05。复权 8,946 个候选中 6,008 成熟、2,885 缺早期分钟、8 未知、39 越界、6 待成熟。原价 2,850 中 1,834 成熟、992 缺早期分钟、21 越界、3 待成熟。均含牧原。与 R47 的标签逐笔核对。缺行情、未成熟和未完成不记零，已核验未成交才记零。
- 2023 至 2026 每个决定年初扩窗一次。按固定行业留组，同时剔除 002714，要求 T 后一日严格早于年初。两个面板分别拟合，按高位事件等权。每折训练标准化只在训练集取中位数补缺并附缺失标记，用总体标准差缩放（极小值取 1），截断至 ±5 后重新中心化。logistic 最小化平均交叉熵加 0.05 倍斜率平方和，辅助 Ridge 最小化 L 的平均平方误差加 0.1 倍斜率平方和，截距均不罚。36 个年与组组合各有 4 套系数对，均通过最低训练门槛。[复权折](report/pool_fits.csv)、[原价折](report/raw_fits.csv)
- S 仅用 20 日收益样本标准差。D 为 5、20、60 日复权收益、该标准差、日内收盘位置（平盘 0.5）、收盘/MA20−1、MA20/MA60−1、收盘/20 日最高收盘−1、此前五日高位次数。P 加 [R46 五个冲击保留与恢复量](../R46/reproduce.md)，再加最后收盘/第 43 柱开盘−1、阳柱数减阴柱数除以 48、收盘/当日最高五分钟收盘−1、柱内收益和除以绝对收益和。五分钟收益 r=收/开−1。V 再加 R46 七个量价量（涨跌效率、效率差变化、负柱相对量与跌幅占比之差及变化、放量恢复与延续），最后六柱相对量均值和全日 u≥1.5 且 r≤0 的比例。u=柱量/max(1,前 20 市场日同槽量中位数)。缺口及隔离日作缺失，绝对股价、资金、股数均未作为预测特征。只在决定日收盘后形成动作。
- 同一年度模型重打本股此前 252 个市场日的高位风险分数。分位=(较低个数+0.5×相等个数)/历史个数。门槛与支持按[先行协议](protocol.md)。S、D、P、V 分别用自己的分位。P25 把 P 的零档替换为 25%。高位 Brier 是概率和严重标签差的平方均值，AUC 由跨折合并的绝对预测平均秩计算，并列给一半，只有一类时留空。校准按概率每 10 个百分点分箱。flagged 是计划卖量低于 50% 的事件数，precision 为其中基准严重占比，recall 为全部基准严重中被覆盖的比例。mse_loss_bp2 为辅助 Ridge 误差，单位 bp²。

## 执行、账本与检验

- 复用 [R43 单执行器](../R43/kernel.py)。决定收盘锁定可卖库存一半 q、参考价、计划名义额 N、D 与 T。原价 q 向下取百股，四分之一量再按 q 的一半向下取百股。卖单只在指定槽有效，买入当日不可卖。按卖出后经济成交价回落 3% 触发，开盘观察至少隔一槽，收盘观察跳过同时刻开盘，午休和隔夜按下一合法槽。未触发在 T 开盘超时回补，另加压力延迟。Repair 读取 R47 固定权重，只有首次合法 +3% 触线且预估净优势超过 10 bp 才发出一次提前请求。[具体实现](replay49.py)
- 每边滑点基准 2 bp，压力分别 7 bp、多一槽、多一市场日，卖单延迟可改变 D。佣金每边 0.025% 最低 5 元，过户费 2022-04-29 前后 0.002%/0.001%，印花 2023-08-28 前后卖出 0.1%/0.05%，FIFO 股息税分档 20%/10%/0。这些是模拟假设。回补资金仅来自本笔净卖款，储备、股息和新余款按来源分账，最早次日开盘再投资。强制检查零外部注资。以 R44 Quarter 和 R48 H_R、B、P 为账本锚点核对。
- 共同反事实从 B 的同一半仓 FIFO 批次克隆，含收益权与税批，四分之一臂只卖其中一部分，其余保留。局部不动用额外储备，按 Y=(W−H)/N、K=(股数−持有股数)/持有股数评价，extra 是原价绝对股数差。连续账户另行重放，按股合计后计算增长。平均日差为每日两臂对数增长之差的均值乘 10,000。顺序替换每次从初始资金重算，给定顺序的期末差包含所有后续交互。事后分解先对每股用本股各档实际比例加权同一机会的三个结果，再算加权结果减 B 和 P 减加权结果。该分解不回流策略。
- [随机实现](random49.py)按旧年份、非牧原且非本组 P 的各档计数各加一平滑，随机预配与当日 B 意向一一对应，不按未来次数重抽。每股 1,000 路共用相同日历和市场，两条边界路径另以不合并的原始账户逐日验证。组合按同一路号合并再平均日对数增长。报告按意向等权的计划卖出比例，和实际成交金额权重有区别。
- [统计](stats49.py)以 T 聚合事件，按同步日历循环块重抽并重算分母。预测比较使用 0.99×基准 Brier−模型 Brier，门槛 0。收益比较门槛 0.5 bp/日。观测 x、阈值 c、抽样 s，单侧 p=(1+计数[s−x≥x−c])/10001，基本区间为 2x 减倒序 97.5%、2.5% 分位。缺分母或退化置 p=1 并标识。交并取最大 p 再对四项 Holm。最差一成为向上取整的样本数，严重率和最差一成差值的上界为 2x 减 5% 分位。正收益保留为逐笔 min(max(0,Y_P),max(0,Y_B)) 之和除以基准正 Y 之和。仅主面板基准作主检验。
- 两面板四场景共 2,285,388 条账户行、45,479 条订单和状态日志、108,000 条单股随机路径。[删尾](report/prefix.csv)在 247 次基准意向逐点截断计算，988 套风险、辅助损失预测与分位一致。[断点恢复](report/restart.csv)另起解释器按已锁定的决定流恢复 P 账户，5,734 个边界含挂卖 1,075、已卖 3,467、挂买 751，类别重叠。逐日核对 253,932 个标的场景日和 5,230 条日志。该测试覆盖历史持仓、税批、在途和余额，不证明交易网关或信号服务可恢复。
- models 包保留高位标签、预测与系数。八个场景包保留 events、ignored、脱价 journal、余额变动点 balances、组合逐日资产与差值、概率、抽样和随机终值。余额延续至下个变动点。原始 OHLCV、含价逐笔、每股逐日净值、随机明细和断点不发布。[受限文件索引](report/private_index.csv)列出本轮临时工作区的文件名、大小和摘要。版本与序列化可影响二进制指纹。

## 失败与隔离记录

首次账户重放在额外一日场景因 Repair 缺值位置不一致退出 1。该场景复权含牧原有 39 笔 Repair 已完成但 B 尚未完成，R48 只对 B 已完成时报告配对损失。本轮逐项核对独立状态、原因和未知标志，再对齐 B 的成熟掩码核对配对损失，重跑八组。首次公开复算因 pandas 将名称 null 读为空值而退出 1，改为仅将空字段视作缺失。两处仅修复核验逻辑。R42、补充、R48 公开核验，36 项指纹及准入，R49 模型、随机、修正后全部账户、统计、合成边界测试、删尾、跨进程恢复、打包和公开复算最终退出码均为 0。

固定 20 股分钟 2020-07-01 至 2026-08-06 共 1,420,800 柱，牧原 2020-09-01 至 2026-12-10 共 73,008 柱。原价仅 002311、600428、601600、601899、601919 及 002714。后四只同业有早期不确定状态。沿用 [R48 数据边界](../R48/reproduce.md)，305 个缺失股日未逐一证实、600428 三日隔离、最后 13 个市场日的日历未完成交叉核验。固定存续样本、权益信息、历史修订、交易费用与队列假设仍限制外推。未做生产全池、CI、Python 3.11 正式双端或真实成交验收。未创建 T_lock，未启动 504 日前瞻。

[原包审计](../../../results/data_audit.json)记载 stock_issues=0、etf_issues=0、production_replay=true，50 股 136,476 行。2020 年起至 2026-11-20，159915 共 1,667 行可见 1,666，缺 2021-02-08。159919、510050、510300、510330、510500 各 1,668 行可见 1,667。588000 从 2020-11-16 共 1,459 行可见 1,458。这些是生产原包的记录。

实测 SHA-256 与既有锁相符，原始基线至本轮正式配置与 results 未改变。

~~~text
090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80  engine.py
26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945  offline/engine.js
3dc3639a1b498c2e1620a9d5eecb18da477357293005f75826dcdd8bd717f55a  policy.json
3d7368c679d4ed6935bbd0769cd0acf96f29b5a6bdbe9ba77d46de0878dc2c75  inputs.py
ee9336ef3e41da02d0dd1e9045eeb6e623465d6ec1727d52123b38ebd3b2ffca  offline/input.js
~~~
