# R52 口径、证据与独立复现

2026-12-21，已读两级 AGENTS。在 research/muyuan-volume-price 的 1093e21bb0533ef056fde6e815377f7d7e7cf67c 之后仅追加 R52。[协议提交](https://github.com/yuan2go/ashare-leader-rotation/commit/039e1d26ffbae8d2db0e875511fc7d78dd100880)先于[计算代码](https://github.com/yuan2go/ashare-leader-rotation/commit/0317a98ae63623c48dd6a7ea8e648420b704863e)。[复核与事后拆分](https://github.com/yuan2go/ashare-leader-rotation/commit/edc92c31a22ddf0da9637d598b6066a5f70f46cd)在已见主结果后追加。没有改动事前阈值。R42 锚点 3e501bdfa56577b0ed575ef618a50a9184c781c7。

## 数据和边界

[输入清单](../R42/inputs.sha256)36 项核对，R34 包 23 项吻合。本轮计算依赖 r34/assets.csv.gz 和 21 份五分钟 npz。日线 SHA-256 为 b76d9e69caa3de83908d58b0e40a4029008ad48695f9d0830eed29b931467081。日线原始 OHLC 乘当日 f，分钟用同日柱间比率，核对首开至末收同日比率与日线一致。量用股，额用同口径金额比值。未证实逐时历史版本与可成交性。分钟不向后补齐，排除 [R44 异常日](../R44/report/bar_review.csv)中牧原 16 天和 600428 的 3 天，后者日线也隔离。均值窗口和连续性要求会扩大影响。[覆盖](report/coverage.csv)内 bars_days 是隔离前实际有柱日期数。

2023-01-03 起每期限同业每股 870 天、牧原 940 天，合计 18,340 股日。10 日成熟 17,828，未来路径缺失 UNKNOWN 10，PENDING 230，无有效信号 272。[状态表](report/counts.csv)中牧原 41 个 BAR_GAP、1 个方向并列、11 个待成熟。5、20 日各成熟 17,937、17,608。MY_common 的评分要求成熟日在共同截止内，发出数按决定日截取。固定存续样本、行业标签、历史选择、反复迭代、缺失非随机、不同结束日期和相邻窗口重叠均限制推广。

## 公式和证据索引

1. [输入](factors52.py)采用 [R50](../R50/trend50.py) 的 20 日方向 d、20 日对数收益样本标准差 σ、5/10/20/60 日顺向及绝对变化、五类历史强度 S 及 d×S。S 综合斜率、拟合度、方向效率、高低点结构和 ADX 类指标。B 再加收盘位置（无振幅取 0.5）、收盘对数变化、日内各柱对数变化平方和开根、尾六柱首开至末收对数变化、阳柱占比、末收相对最高柱收的对数偏离，以及各自五日均值。stable 表示 11 日同方向，只用于分组。
2. 日线 D 增加量、额相对过去 20 日中位数的倍数，推动效率为日对数变化除以 σ 和相对量，delta 为最近五日效率均值减此前五日均值。push 在量比≥1.5 且上涨时取 delta 符号。stall 表示同等放量且绝对变化≤0.5σ。breakout 为收盘严格突破此前 20 日最高取 1、跌破最低取 −1、其余取 0。加入其与相对量乘积，还有五日内方向签名量占比、距含当日 20 日最高收盘不超过 3% 的成交量占比。
3. 分钟 M 用每柱开收对数变化 r、量占当日比 w、量相对前 20 市场日同槽中位数倍数 u（至少 15 个有效日，分母下限 1 股）。u≥1.5 的阳、阴柱分别取 10000×Σ|r|/Σu，无对应柱取 0。另有放量且 |r|≤0.0005 的柱数除以 48、放量阴柱收复该柱开盘的 Σw、放量阳柱守住该柱收盘的 Σw、距当日最高柱收价不超过 0.5% 的 Σw。守住和收复都用当日末收判断，可能含末柱。absorb、held 分别要求对应权重≥10%。
4. X 对 u≥2 的柱求 I=Σsign(r)w、方向柱数差除以 48、最后六柱对 I 的贡献、异常柱总量占比。另加全日 Σw²、末收相对 Σw×柱收价 的对数偏离、[候选与持续](README.md)、五日 I 均值。B 至 X 各层新变量均加与 d 的乘积。至少五日连续有效才发出预测。持续按过去五日量价条件计算，历史日不另要求 d 可用。所有特征最早当日完整收盘后可用。
5. [预测](fit52.py)以 2016-12-09 起可用的成熟记录训练，实际起点受分钟覆盖限制。年初排除当年及以后成熟、牧原和目标行业，预测牧原还排除养殖。每折 15 股，至少 1,000 行、每类≥50。训练均值和总体标准差（小于 1e−14 取 1）标准化，截至 ±5，最小化平均 logistic 损失加 0.05 倍非截距系数平方和。见[样本](report/folds.csv)和[全部参数](report/models.json)。无调参。模型不读股东表。
6. [5 日](report/events5.csv.xz)、[10 日](report/events10.csv.xz)、[20 日](report/events20.csv.xz)保留全日历状态和 8 位小数预测。i 为零基市场日，期限 h，成熟序号 i+h+1，缺失记 −1。U=1 当 log(C[t+h]/O[t+1])>0。最大不利偏离取次开相对未来 h 个收盘最低的对数差与 0 的较大值。其余目标令 z[j]=d×log(C[t+j]/C[t])。F 要求 z[h]>0，P 再要求至少 70% 的 z[j]>0。R 要求连续两日 z≤−b 且 z[h]≤−b/2，b=0.75σ√h。K 将 b 换为固定 0.05。recovery 指至少一次越过 R 逆向阈值而最终顺向，safe_days 为首次连续越线的首日序号，没发生取 h。
7. [检验](metrics52.py)按可评价股日等权，对每个决定日保留全股损失和及数量，含空日。以 870 日为时钟同步重抽循环块，60 日主、20/120 日辅助，末块截短，10,000 次，seed 52。单侧统计量 v=平均(0.99×旧平方误差−新平方误差)，p=(1+次数[v*−v≥v])/10001。双终点取最大 p，五项 Holm 校正。至少 500 个有效日期且每类 100 例。区间用估计值减重抽偏差的 97.5%、2.5% 分位。[候选差异](report/differences.csv)和[事后分层](decompose52.py)的区间只作描述。每组需 100 股日、50 个日期，重抽分母均非零。对照只按条件筛选，不是随机实验。
8. [提示表](report/alerts.csv.xz)里 first 为评价期连续段首日，spaced 从首个符合日逐次至少间隔 10 日，先发出再看标签。无效日的发出标志 0 只表示未发出，原始信号以 events 为准，不能解释为无买盘。timing 沿用 [R51 事后极值](../R51/report/pivot_clock.csv.xz)的左右五日严格极值及完整路径，首日需有完整时钟且离截止至少十天。极值前后各五日及当天分别计覆盖，可重叠。未按当前方向过滤。边缘和分钟缺口会压低覆盖。
9. [股东表](holders.csv)手工摘录前十大股东，ht300、ef300、hx300 为华泰柏瑞、易方达、华夏沪深 300 ETF，consumer 为中证主要消费 ETF，broker 为中信建投证券，ssf114 为全国社保基金一一四组合。单位股，仅相邻两期都有数值时相减。空白含榜外或未取值，不视作清仓。[披露脚本](institutions52.py)按披露日之后首个市场日对齐，季度内提示和大宗日标志只做事后对照。公开核验复算摘录的算术，不自动识别 PDF，也不推断账户交易意图。

## 验证

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。仓库根目录执行。公开部分比对 R50、R51 清单、折隔离、日历、合成未来扰动、标签、预测边界并重建 14 张表。无法只凭公开输出验证原行情或独立重估系数。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
study=research/muyuan/R52
python scripts/check_integrity.py
(cd "$study" && sha256sum --quiet -c SHA256SUMS)
python "$study/verify52.py"
~~~

有权使用原包时，在上段环境中将 PRIVATE 指向含 r34 目录的绝对路径。临时目录会产生私有中间量，勿发布。不同计算库可能造成末位差异。

~~~bash
root="$PWD"
work=$(mktemp -d)
mkdir -p "$work/$study" "$work/data"
cp data/calendar.csv "$work/data/"
cp "$study"/*.py "$study"/*.json "$study"/*.md "$study"/*.csv "$work/$study/"
cd "$work"
for n in 42 43 44 49 50 51; do ln -s "$root/research/muyuan/R$n" "research/muyuan/R$n"; done
ln -s "$PRIVATE/r34" r34
for f in fit52 metrics52 audit52 decompose52; do python "$study/$f.py"; done
python "$study/institutions52.py" build
diff -qr "$study/report" "$root/$study/report"
~~~

[前缀](report/cuts.csv)截断 1,261 个股日，含每段候选首日及定期抽查，特征最大差 0，[75,660 个概率](report/prefix.csv)最大差低于 3.4e−16。[独立审计](audit52.py)重算训练与评价共 90,007 个成熟股日的次开终点标签，对 10 日面板逐日复核候选规则。[1,200 个方程](report/equations.csv)梯度最大绝对值低于 1.18e−7，公开预测最大误差低于 5.1e−9。[私有文件哈希](report/private_index.csv)只作核对。

初次稀疏检出缺少 core 和部分旧轮资料，补齐后重验。预检时将截止后日期投影到有限日历会造成重复索引，改为先核原始日期严格递增，再仅核界内映射。独立审计首次发现 600428 第 1523 个索引全部柱收价相同，直接计算加权平均多约 4e−15，误判相等边界。审计改用 Σ(末收−柱收)×量 与零比较，原信号及阈值不动。干净副本中的事后拆分首次启动早于事件表生成，待主计算完成后复算。

干净临时副本从原始日线和分钟包重跑，26 个 report 文件逐字节一致。完整性、公开核验、独立重算和目录比对均退出 0。[正式数据审计记录](../../../results/data_audit.json)为 stock_issues=0、etf_issues=0、production_replay=true，50 股共 136,476 行。ETF 截至 2026-11-20，159915 从 2020-01-02 有 1,667 行、可见 1,666，缺 2021-02-08。同期 159919、510050、510300、510330、510500 各 1,668 行、可见 1,667。588000 自 2020-11-16 有 1,459 行、可见 1,458。以上为既有记录，本轮未跑正式回放、双端验收或 CI。未接订单接口，未修改配置、正式 results、两引擎或三份输入锁。下列实测 SHA-256 与 R42 锚点一致。

~~~text
090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80  engine.py
26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945  offline/engine.js
3dc3639a1b498c2e1620a9d5eecb18da477357293005f75826dcdd8bd717f55a  policy.json
3d7368c679d4ed6935bbd0769cd0acf96f29b5a6bdbe9ba77d46de0878dc2c75  inputs.py
ee9336ef3e41da02d0dd1e9045eeb6e623465d6ec1727d52123b38ebd3b2ffca  offline/input.js
~~~
