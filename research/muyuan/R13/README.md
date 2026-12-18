# R13 · 价格路径与分批接回

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

在相同卖点比较先涨先跌、回调深度和分批接回。明确差一点触价究竟出现多少次。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 63行 × 10列

```text

牧原股份   /   13     价格路径、分批接回与踏空

十年 51 笔完整观察中，37 笔回调至少 3%，3 笔只差一点，11 笔不足 2%。

原 Q 在分钟窗口比 QE 多 100 股。等待涨十统计未补齐时出现至少一次收盘上涨 10% 的轮次。

十年    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

L | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0 | 10

LG | 3941774.274620001 | 8.854435686550003 | -0.6040356093307351 | 91160 | 2750.674620000878 | 91223.65828789637 | 55 | 0 | 11

LS | 3592596.198339497 | 7.981490495848742 | -0.5909620823776373 | 70631 | 540630.688339497 | 83142.70303956253 | 50 | 1 | 16

LD | 3640196.816577 | 8.100492041442498 | -0.6021653867889001 | 84146 | 4248.15657699958 | 84244.31419988428 | 64 | 0 | 1

LR | 3618748.987717 | 8.0468724692925 | -0.6071770218282712 | 83726 | 948.5277169997572 | 83747.95157873177 | 64 | 0 | 1

LE | 3169333.214683998 | 6.923333036709996 | -0.6443224453750054 | 73312 | 1521.694683998299 | 73347.21626206892 | 36 | 0 | 6

分钟    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 8160 | 3416.637219999946 | 8236.657779223693 | 30 | 0 | 6

AM | 382460.26206 | -0.04384934485 | -0.5629768738396195 | 8500 | 3615.262059999979 | 8581.11424859771 | 29 | 0 | 6

Q | 405067.8852399999 | 0.0126697130999997 | -0.5642659729755625 | 9060 | 1263.685239999904 | 9088.352821180164 | 27 | 0 | 4

QG | 371699.1571 | -0.0707521072500001 | -0.5707844936202182 | 8320 | 876.7570999999589 | 8339.671462867398 | 29 | 0 | 5

QS | 367184.9839600001 | -0.0820375400999997 | -0.5870522713693082 | 6960 | 56977.78396000009 | 8238.388691047792 | 25 | 1 | 5

QD | 370073.3973399999 | -0.0748165066500002 | -0.5960664434774574 | 8220 | 3707.997339999885 | 8303.194914516489 | 32 | 0 | 0

QR | 389216.7278299999 | -0.0269581804250002 | -0.5859726742549858 | 8660 | 3240.527829999934 | 8732.706480367959 | 29 | 0 | 1

QE | 402035.7596099999 | 0.0050893990249998 | -0.5642659729755625 | 8960 | 2688.559609999895 | 9020.322181063491 | 26 | 0 | 3

QM | 385085.24359 | -0.037286891025 | -0.5604088477841331 | 8560 | 3566.043589999928 | 8640.009952658738 | 30 | 0 | 4

主期    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

L | 405252.88821 | 0.0131322205249999 | -0.3518921663913141 | 8000 | 612.8882100000046 | 8012.117204626335 | 16 | 0 | 4

AM | 399809.80388 | -0.0004754903 | -0.3518921663913141 | 7900 | 227.8038799999631 | 7904.503833135626 | 16 | 0 | 5

Q | 431958.41238 | 0.07989603095 | -0.3518921663913141 | 8500 | 2028.412379999994 | 8540.103052194543 | 14 | 0 | 3

QG | 411680.12537 | 0.029200313425 | -0.3518921663913141 | 8100 | 1982.125369999994 | 8139.187927441677 | 16 | 0 | 4

QS | 423659.71289 | 0.0591492822250001 | -0.3543216810480625 | 8300 | 3845.71289000001 | 8376.032283313563 | 14 | 0 | 3

QD | 423319.76018 | 0.0582994004499999 | -0.3827418115289989 | 8300 | 3505.760180000005 | 8369.311193752472 | 16 | 0 | 0

QR | 428144.22672 | 0.0703605668 | -0.3827418115289989 | 8400 | 3272.226720000028 | 8464.694083036775 | 16 | 0 | 0

QE | 440578.6601699999 | 0.1014466504249997 | -0.3523930106220958 | 8700 | 532.6601699999592 | 8710.531043297746 | 13 | 0 | 2

QM | 422687.24694 | 0.0567181173500002 | -0.3518921663913141 | 8300 | 2873.246940000041 | 8356.805989323844 | 15 | 0 | 4

今年    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

L | 362687.20527 | -0.0932819868249998 | -0.3664074274756056 | 8100 | 1670.205270000064 | 8137.473755216514 | 4 | 0 | 1

AM | 382084.0921300001 | -0.0447897696749998 | -0.3317961495867456 | 8500 | 3239.092130000063 | 8572.67426811757 | 4 | 0 | 0

Q | 375463.10419 | -0.0613422395249998 | -0.3434635275080355 | 8400 | 1075.104190000042 | 8424.12170047117 | 3 | 0 | 0

QG | 373363.57805 | -0.0665910548749999 | -0.3453591070367269 | 8300 | 3432.57805000004 | 8377.015437514023 | 3 | 0 | 0

QS | 368880.6233500001 | -0.0777984416249997 | -0.3435454035035734 | 7000 | 56890.6233500001 | 8276.433101862242 | 3 | 1 | 0

QD | 363493.2421500001 | -0.0912668946249998 | -0.3435454035035734 | 8100 | 2476.242150000093 | 8155.558495624861 | 3 | 0 | 0

QR | 363493.2421500001 | -0.0912668946249998 | -0.3435454035035734 | 8100 | 2476.242150000093 | 8155.558495624861 | 3 | 0 | 0

QE | 364515.38269 | -0.0887115432749999 | -0.3434635275080355 | 8100 | 3498.382690000028 | 8178.491870989455 | 3 | 0 | 0

```

### 方法 · 8行 × 1列

```text

牧原股份 002714  第十三轮  |  价格路径、分批接回与踏空

复现  使用 requirements.txt，先运行 python run13.py，再运行 python export13.py。建议 OPENBLAS_NUM_THREADS=1。hash13 对应主方案。代码复核旧版 L、AM、Q 账户，检查整手、现金、每日持仓及截断输入后的接回信号。历史多次探索，无独立盲测，未接入实盘。

数据  十年日线2016-12-19至2026-12-17，早期仅预热。分钟2020-09-01至2026-12-10共73008根，来源、早期极值差异与拼接说明见 input/data_notes.md。主期2023—25，近四年从2023年首日至分钟末，今年从2026年首日到分钟末，七月底从2026-07-31到分钟末。各起点独立40万元，数字年份独立重启。沿用旧归档，行业字段不入本轮模型。

基准  前缀L取原影子账户趋势破坏或ATR保护的减仓时点，Q再取消第十一轮满足连续量价保护的信号。两者均卖至约半仓，跌3%次开全补。AM是独立基准，用当日半恢复时间≤15分钟保护，按信号日ATR比例限1.5%至6%回补。所有回调相对复权卖出开盘，订单以原价模拟。除M外按收盘触发，次开成交。统一最迟第20次开盘接回，受限顺延，等待中不重复减仓，买回当日不再卖。

后缀  G跌2%回补净卖款的一半，再跌到3%或从最低收盘反弹1%回补余款。S跌至1.5/3/5%按净卖款累计30/70/100%接回。D在S上增加已跌至少1.5%且较最低收盘反弹1%，或相对卖价涨3%时次开全补。M五分钟收盘跌到3%后，跳过一根完整线再下一根开盘，日终无完整窗口时次开。R按D，极端风险超过训练基率时只减约25%。E在跳过、固定3%、S、D、只减25%的D中选预测净等值股最多者。符号只在本轮有效。模型未训练前沿用基准。

预测  日线从2017年起、分钟从2023年起，每年年初重训，训练信号后21交易日均须在年初前。按所有可用日训练，评分为完整标签日，卖点预测仅用真实基准减仓且有预测的子集。逻辑回归独立预测各门限，概率未经联合校准，未强制单调。首触为卖出开盘起20个收盘先涨或先跌3%，未决单列。极端为收盘跌到3%前已有收盘涨10%。分钟首触另按五分钟收盘。Ridge按1万股模拟整手交易，增益除以第20开盘股价并还原送转，预测净等值股。择优表含各动作预测，跳过为零。

交易  以股数和现金合计盯市，回撤为收盘权益最大回撤。佣金万2.5最低5元、单边滑点万2，卖税2023-08-28前千1以后万5，成本2仅翻倍佣金滑点。整手、10%限价近似、除权日税前分红，未计过户费、红利税、排队、盘口冲击。负贡献为各轮相对不卖的负差额之和。净增股扣除同期不卖的持股及相同余额和分红可买的整手，净增合计未折算后续送转。等待涨十指尚未全补期间有收盘较卖价上涨10%，与极端标签和误卖不同。误卖沿用20个收盘先涨5%，成熟按可评价笔数。未完仍持现金，应结合等值股看。

对照  同卖点使用原账户每次卖前实际股数及现金独立回放，不接续到下一轮。要求有20次后续开盘，10年首触与回调统计51笔。等待表按原策略卖出后仍未达标的子组统计，均值不能当作继续等待的因果损益。检验为日均净收益差基点、60日循环块5000次、双侧中心化p及六项Holm。附加补测W为在3%常规触发外，日低触3%且收盘跌2%至不足3%也次开补齐；U只先补一半，之后跌3%或反弹1%全补。限制再卖只允许基准实际卖日，供事后归因。案例用第十二轮QR的2021-12-17及本轮分钟Q的2024-01-24原持仓逐笔复原。案例、限制再卖、W/U均属事后诊断。

```

### 账户 · 262行 × 18列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 成熟 | 误卖 | 亏损 | 净增合计 | 负贡献 | 等待涨十

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0 | 51 | 23 | 12 | 12050 | -1509973.11062 | 10

十年 | L | 2 | 4226256.8402505 | 9.56564210062625 | -0.5802113451092336 | 0.8891554698556038 | 97769 | 1658.350250500487 | 97807.37885328628 | 52 | 0 | 51 | 23 | 12 | 10390 | -1498452.176839999 | 10

十年 | LG | 1 | 3941774.274620001 | 8.854435686550003 | -0.6040356093307351 | 0.8962480062967849 | 91160 | 2750.674620000878 | 91223.65828789637 | 55 | 0 | 54 | 25 | 13 | 5820 | -1468119.86122 | 11

十年 | LG | 2 | 3838839.028343 | 8.597097570857501 | -0.6089417871765067 | 0.8958560882988055 | 88834 | 321.8883430005517 | 88841.44939465402 | 55 | 0 | 54 | 25 | 13 | 4190 | -1458689.260879999 | 11

十年 | LS | 1 | 3592596.198339497 | 7.981490495848742 | -0.5909620823776373 | 0.8831209824504457 | 70631 | 540630.688339497 | 83142.70303956253 | 50 | 1 | 49 | 23 | 17 | 1600 | -1372407.189410001 | 16

十年 | LS | 2 | 3512688.482 | 7.781721205 | -0.5957279791587813 | 0.8835034852044708 | 69080 | 527741.682 | 81293.41545938441 | 50 | 1 | 49 | 23 | 17 | 1070 | -1368854.191800001 | 16

十年 | LD | 1 | 3640196.816577 | 8.100492041442498 | -0.6021653867889001 | 0.9380791594658332 | 84146 | 4248.15657699958 | 84244.31419988428 | 64 | 0 | 63 | 27 | 28 | 6300 | -1274498.82572 | 1

```

### 同卖点 · 246行 × 23列

```text

区间 | 方案 | 卖日 | 类型 | 首触 | 回调 | 低接前最大上涨 | 达标天数 | 分钟首触 | 分钟收盘深度 | 分钟最低深度 | 极端 | 到期涨价比例 | L元 | L股 | G元 | G股 | S元 | S股 | D元 | D股 | M元 | M股

十年 | L | 2016-12-20 | 已达3% | 先跌 | 0.070204081632653 | 0 | 5 |  |  |  | False | -0.0612244897959184 | 6750.963900000004 | 300 | 3399.472049999999 | 200 | 7938.586799999992 | 400 | 3043.397700000004 | 100

十年 | L | 2017-02-16 | 不足2% | 先涨 | 0 | 0.1124531445231151 |  |  |  |  | True | 0.1107871720116617 | -22456.97160000001 | -800 | -22456.97160000001 | -800 | -22456.97160000001 | -800 | -10421.61745000001 | -400

```

### 等待 · 19行 × 8列

```text

区间 | 方案 | 等待日 | 样本 | 仍未触及 | 后续仍可达标 | 次开平均涨幅 | 已涨十

十年 | L | 1 | 51 | 47 | 33 | 0.0059995882408289 | 0

十年 | L | 3 | 51 | 37 | 23 | 0.0114924867010138 | 0

```

### 案例 · 15行 × 12列

```text

卖日 | 规则 | 卖股 | 首接 | 末日 | 原因 | 等待 | 最大上涨 | 增益 | 净增股 | 等值增股 | 相对增益

2021-12-17 | L | 3300 | 2022-01-17 | 2022-01-17 | 到期 | 20 | 0.242767295597484 | -26698.4265 | -500 | -479.3254308797128 | -0.0816657514136584

2021-12-17 | G | 3300 | 2021-12-21 | 2021-12-23 | 反弹 | 4 | 0.0077568134171905 | -873.3372999999983 | 0 | -17.89625614754095 | -0.002671383905043

```

### 案例成交 · 37行 × 10列

```text

卖日 | 日期 | 时刻 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用 | 规则

2021-12-17 | 2021-12-17 | 开盘 | 卖 | 47.7 | -3300 | 3480 | 160698.92755 | 228.2445 | L

2021-12-17 | 2022-01-17 | 开盘 | 到期 | 55.7 | 2800 | 6280 | 4668.745549999992 | 70.182 | L

```

### 成交 · 8447行 × 12列

```text

区间 | 方案 | 成本 | 日期 | 时刻 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用 | 规则

十年 | L | 1 | 2016-12-19 | 开盘 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | L | 1 | 2016-12-20 | 开盘 | 卖 | 24.5 | -8100 | 8100 | 199624.9864 | 287.7525000000001 | L

```

### 往返 · 3325行 × 15列

```text

区间 | 方案 | 成本 | 卖日 | 规则 | 卖股 | 首接 | 末日 | 原因 | 等待 | 最大上涨 | 增益 | 净增股 | 等值增股 | 相对增益

十年 | L | 1 | 2016-12-20 | L | 8100 | 2016-12-27 | 2016-12-27 | 回调 | 5 | 0 | 6750.963900000002 | 300 | 285.8155757832346 | 0.0169467754907034

十年 | L | 1 | 2017-02-16 | L | 8300 | 2017-03-16 | 2017-03-16 | 到期 | 20 | 0.1124531445231151 | -22456.97160000002 | -800 | -842.0311811023629 | -0.0565250039623934

```

### 检验 · 7行 × 7列

```text

比较 | 日数 | 日差bp | 下界 | 上界 | p | Holm

十年LS-L | 2428 | -0.8150975613086909 | -1.531564403636955 | -0.1801730995242267 | 0.0185962807438512 | 0.1115776844631073

十年LG-L | 2428 | -0.3571421105747039 | -0.930421632812346 | 0.2235090499864194 | 0.2153569286142771 | 1

```

### 评分 · 25行 × 8列

```text

区间 | 目标 | 数量 | 真实率 | 预测率 | Brier | 基准Brier | AUC

日线 | 1% | 2397 | 0.7880684188569045 | 0.7842617832530883 | 0.1712703042828401 | 0.1692142721240885 | 0.4745230363938758

日线 | 1.5% | 2397 | 0.7463496036712557 | 0.7421445553359833 | 0.1947721025949187 | 0.1927561072037242 | 0.4832299358653761

```

### 卖点预测 · 17行 × 9列

```text

区间 | 方案 | 目标 | 数量 | 真实率 | 预测率 | Brier | 基准Brier | AUC

十年 | L | 1% | 50 | 0.82 | 0.7965700178413485 | 0.1526115258764371 | 0.1523589801863081 | 0.4715447154471545

十年 | L | 1.5% | 50 | 0.78 | 0.7610405915263757 | 0.1733236038958181 | 0.1769168498782635 | 0.5291375291375292

```

### 训练 · 15行 × 6列

```text

模型 | 年 | 样本 | 训练截止 | 最晚标签 | 测试样本

日 | 2017 | 380 | 2016-12-01 | 2016-12-30 | 244

日 | 2018 | 624 | 2017-11-30 | 2017-12-29 | 243

```

### 择优 · 3371行 × 9列

```text

频率 | 信号日 | 卖日 | 固定 | 分批 | 动态 | 小仓 | 择优 | 高风险

日 | 2017-01-03 | 2017-01-04 | 51.17258553966848 | 48.88444162869931 | 33.19169973869334 | 16.41624409839303 | L | False

日 | 2017-01-04 | 2017-01-05 | 40.46741126175674 | 35.10571500779539 | 40.78501354564148 | 20.35603682715893 | D | False

```

### 预测 · 26961行 × 7列

```text

模型 | 日期 | 年 | 目标 | 概率 | 训练基率 | 实际

日 | 2017-01-03 | 2017 | 先涨 | 0.2848989261402768 | 0.4736842105263157 | 1

日 | 2017-01-04 | 2017 | 先涨 | 0.2764056577966614 | 0.4736842105263157 | 0

```

### 路径 · 2861行 × 10列

```text

卖日 | 首触 | 回调 | 低接前最大上涨 | 达标天数 | 分钟首触 | 分钟收盘深度 | 分钟最低深度 | 极端 | 到期涨价比例

2015-01-06 | 先涨 | 0 | 0.2733500799269239 |  |  |  |  | True | 0.1961635076501484

2015-01-07 | 先涨 | 0 | 0.169463087248322 |  |  |  |  | True | 0.0866191275167787

```

### 补测 · 73行 × 18列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 成熟 | 误卖 | 亏损 | 净增合计 | 负贡献 | 等待涨十

十年 | LW | 1 | 3986819.910090499 | 8.967049775226247 | -0.5906034263047193 | 0.8939031890470462 | 92229 | 1604.820090499241 | 92266.14001598008 | 53 | 0 | 52 | 24 | 12 | 7110 | -1510150.75318 | 11

十年 | LW | 2 | 3893949.851159501 | 8.734874627898753 | -0.5955370975515053 | 0.8941159858670478 | 90031 | 3710.34115950088 | 90116.86765006944 | 53 | 0 | 52 | 24 | 12 | 5250 | -1501462.993830001 | 11

```

### 补测成交 · 2026行 × 12列

```text

区间 | 方案 | 成本 | 日期 | 时刻 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用 | 规则

十年 | LW | 1 | 2016-12-19 | 开盘 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | LW | 1 | 2016-12-20 | 开盘 | 卖 | 24.5 | -8100 | 8100 | 199624.9864 | 287.7525000000001 | W

```

### 限制再卖 · 171行 × 18列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 成熟 | 误卖 | 亏损 | 净增合计 | 负贡献 | 等待涨十

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0 | 51 | 23 | 12 | 12050 | -1509973.11062 | 10

十年 | LG | 1 | 3960445.687723999 | 8.901114219309997 | -0.5933925602495496 | 0.9033535609412564 | 91612 | 1891.16772399866 | 91655.7668994214 | 52 | 0 | 51 | 23 | 12 | 6600 | -1285243.96988 | 10

```

## 来源与复核

原研究包 `Muyuan_R13.zip` SHA256 `3b6ec4c536b4215ca889d3c0027a0c27fcbcf9a10ad175c93313610a82b4eff4`

原表 `Muyuan_R13.xlsx` SHA256 `19a2b938f622bc50b72bf55fa3e552c5e6d59d099e14330adcf646e611b8a859`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README13.txt

````text
牧原股份 002714  第十三轮  |  价格路径、分批接回与踏空
复现  使用 requirements.txt，先运行 python run13.py，再运行 python export13.py。建议 OPENBLAS_NUM_THREADS=1。hash13 对应主方案。代码复核旧版 L、AM、Q 账户，检查整手、现金、每日持仓及截断输入后的接回信号。历史多次探索，无独立盲测，未接入实盘。
数据  十年日线2016-12-19至2026-12-17，早期仅预热。分钟2020-09-01至2026-12-10共73008根，来源、早期极值差异与拼接说明见 input/data_notes.md。主期2023—25，近四年从2023年首日至分钟末，今年从2026年首日到分钟末，七月底从2026-07-31到分钟末。各起点独立40万元，数字年份独立重启。沿用旧归档，行业字段不入本轮模型。
基准  前缀L取原影子账户趋势破坏或ATR保护的减仓时点，Q再取消第十一轮满足连续量价保护的信号。两者均卖至约半仓，跌3%次开全补。AM是独立基准，用当日半恢复时间≤15分钟保护，按信号日ATR比例限1.5%至6%回补。所有回调相对复权卖出开盘，订单以原价模拟。除M外按收盘触发，次开成交。统一最迟第20次开盘接回，受限顺延，等待中不重复减仓，买回当日不再卖。
后缀  G跌2%回补净卖款的一半，再跌到3%或从最低收盘反弹1%回补余款。S跌至1.5/3/5%按净卖款累计30/70/100%接回。D在S上增加已跌至少1.5%且较最低收盘反弹1%，或相对卖价涨3%时次开全补。M五分钟收盘跌到3%后，跳过一根完整线再下一根开盘，日终无完整窗口时次开。R按D，极端风险超过训练基率时只减约25%。E在跳过、固定3%、S、D、只减25%的D中选预测净等值股最多者。符号只在本轮有效。模型未训练前沿用基准。
预测  日线从2017年起、分钟从2023年起，每年年初重训，训练信号后21交易日均须在年初前。按所有可用日训练，评分为完整标签日，卖点预测仅用真实基准减仓且有预测的子集。逻辑回归独立预测各门限，概率未经联合校准，未强制单调。首触为卖出开盘起20个收盘先涨或先跌3%，未决单列。极端为收盘跌到3%前已有收盘涨10%。分钟首触另按五分钟收盘。Ridge按1万股模拟整手交易，增益除以第20开盘股价并还原送转，预测净等值股。择优表含各动作预测，跳过为零。
交易  以股数和现金合计盯市，回撤为收盘权益最大回撤。佣金万2.5最低5元、单边滑点万2，卖税2023-08-28前千1以后万5，成本2仅翻倍佣金滑点。整手、10%限价近似、除权日税前分红，未计过户费、红利税、排队、盘口冲击。负贡献为各轮相对不卖的负差额之和。净增股扣除同期不卖的持股及相同余额和分红可买的整手，净增合计未折算后续送转。等待涨十指尚未全补期间有收盘较卖价上涨10%，与极端标签和误卖不同。误卖沿用20个收盘先涨5%，成熟按可评价笔数。未完仍持现金，应结合等值股看。
对照  同卖点使用原账户每次卖前实际股数及现金独立回放，不接续到下一轮。要求有20次后续开盘，10年首触与回调统计51笔。等待表按原策略卖出后仍未达标的子组统计，均值不能当作继续等待的因果损益。检验为日均净收益差基点、60日循环块5000次、双侧中心化p及六项Holm。附加补测W为在3%常规触发外，日低触3%且收盘跌2%至不足3%也次开补齐；U只先补一半，之后跌3%或反弹1%全补。限制再卖只允许基准实际卖日，供事后归因。案例用第十二轮QR的2021-12-17及本轮分钟Q的2024-01-24原持仓逐笔复原。案例、限制再卖、W/U均属事后诊断。

````

### input/data_notes.md

````text
# 牧原股份五分钟行情说明

从 2020 年 9 月 1 日至 2026 年 12 月 10 日，合计 1,521 个交易日、73,008 根五分钟线。2020 年 82 天，2021 年 243 天，2022 至 2024 年各 242 天，2025 年 243 天，2026 年至截止日 227 天。

## 数据字段

- bars.csv.gz 中 day 是北京时间的五分钟结束标签。每日 09:35 至 11:30、13:05 至 15:00 各 24 根。open、high、low、close 为人民币不复权价格，volume 为股。
- peer 是温氏股份 300498、新希望 000876、天康生物 002100、大北农 002385 及海大集团 002311 当天开盘到已结束五分钟线收盘的简单收益率等权平均，0.01 表示上涨 1%。只使用当日当时已完成的行情。每个时点的五只同行均有数据。同行固定选取，未按各历史日期重建行业成分，不代表可投资行业指数。

## 数据拼接

[neigezhu 的中国 A 股一分钟不复权行情](https://huggingface.co/datasets/neigezhu/china-a-share-1min-ohlcv/tree/ba589a11534825044fe5a6b84838f50ba8d8d188/data/stock_1m/SZ) 使用 Apache 2.0 许可。本次将上述 6 个证券 2020 年 9 月 1 日至 2025 年 10 月 31 日的时间标签向上归到 5 分钟边界，开盘标签 09:30 归入第一根。每个交易日每股有 241 个一分钟标签，合成五分钟首开、最高、最低和末收，求和成交量。2025 年 11 月 3 日起沿用前一轮快照的五分钟线，至 2026 年 7 月 8 日来自同一数据集，2026 年 7 月 9 日起来自新浪财经。后段成交量与不同来源的分钟边界可能存在轻微差异。

prepare_history.py 记录了预处理流程。直接使用 bars.csv.gz 回测不需要运行该脚本。若从原始文件重建，--parquet-dir 指向以上 6 只股票的原始分钟文件夹，--recent-dir 指向上一轮回测的 input 目录，--reference-csv 指向历史项目导出的牧原日线（date,open,high,low,close），--sina-daily 指向新浪日线 JSON，--out-dir 指向结果目录。重建需要 duckdb、pandas 及 numpy。

## 质量检查

所有交易日均有 48 个不同五分钟时点，各股票全期没有缺失或零成交量的五分钟线。与原项目日线及新浪日线的日期并集完全一致，开盘与收盘精确到分一致。2020 年 67 天、2021 年 61 天以及 2022 年 1 月 10 日的五分钟线汇总极值与日线不完全一致。后者的最低价分别为 55.99 和 55.90 元。2022 年 1 月 11 日以后的日线四价全部匹配。没有用日终极值回填盘中价格。2025 年 11 月 3 日以后的开高低收与成交量逐行对照前次输入无差异。

````

### plan.txt

````text
牧原股份｜持续持有与接回｜第四轮｜历史探索，已看过案例。首算前写定，不寻优。
共同起点40万元满仓，持有基准H不变。收盘决定，次日开盘成交。日线2016-12-19起至2026-12-17。五分钟和日线同期自2020-09-01起至2026-12-10，预热期无分钟确认。2026-07-27至31五个开盘各自重启，主展示31日。分钟截止后不填数据。另报连续带仓。
收盘价相对复权入场价上涨2倍ATR20后激活保护，按持仓最高收盘减2.5倍ATR20，止盈线只升不降。ATR为20日平均真实波幅。无固定天数。另有趋势破坏：收盘低于MA60且MA20低于MA60。触发则保护；分钟版另在已激活且收盘跌破MA5、5日上涨后回吐大于0且上涨量份额较前5日降低时保护。
保护时全进全出F清仓、底仓B留50%、动态D趋势破坏时清仓否则留50%，保护期若趋势破坏D再清。仓位按切换时资金定，底仓随市值漂移。接回：突破此前10日最高收盘，或曾较保护卖价跌至少1ATR后站上MA5且日涨。分钟版另允许同样回落后当日上涨且5日下跌后修复为正、下跌冲击较前5日减弱。趋势破坏期禁接回。D接回仅至50%或在收盘高于MA20且MA20上行时至100%。已持有且无保护时D仅在跌破MA20且MA20下行减半，相反补足。重接后重置保护。
固定对照：关利润保护、只用突破接回、关趋势与保护只持有H；另报2与3倍ATR及双倍佣金滑点，不据此选参。三种日线相对H及分钟相对同模式日线，2025年底前每日净收益差，60日循环块5000次，双侧Holm六项。截图区间只诊断，按8/4至9/4、9/4至10/15、10/15至11/16、11/16至11/30、11/30至12/10收盘切段。上涨收益捕获率=账户段收益/标的段收益，另报平均隔夜股票权重。每段至少80%上涨收益作为接住的描述线。

````

### plan10.txt

````text
第十轮。已看过历次结果，历史开发，不能视为新盲测。原L=第八轮50%基准，B=第八轮2%反转，均跌3%次开回补/第20开到期。A=L改用信号收盘ATR20/收盘，冻结于首卖，回调距离1ATR限制1.5%至6%，0.75与1.25仅敏感性。V=B改成创10日新高当日冻结1ATR（相同限幅）回落后首次卖，5日有效、冷却5日，接回同A。所有均次开、同成本、同限制。
T=20>60>120日线且20线上行，W=收跌且量小于过去20日中位数；M=当天每半天选跌幅最大且后面至少有6根的5分钟阴线，收复开收跌幅50%的首次收盘根数，两半天取中位，6根内未修复记7，15分钟内为快。I=生猪期货固定近腿20交易日动量、全国生猪出场价较4份前周报变化、牧原近5日开收收益减同行等权开收收益之和，至少两项为正。周报按发布日严格早于当日，观测超过35天作缺失，LH及板块按收盘。缺失不保护，禁止以未来值补齐。J=趋势强或缩量、快速修复、行业强三组中两组成立。A加J为联合方案AJ；BJ和VJ另测。各模块单独加B只作诊断。
预测：2023年起每年扩展训练，用过去已成熟20日的最高最低相对次开空间（含0），标准化Ridge 100，价格+量、再加半衰时间、再加行业，同一完整样本。上行预测大于下行则取消卖出。比较空间差MAE与方向，所有预警独立于账户。误卖统计按未来20收盘相对卖出开盘先涨5%还是先跌5%，未决独列；账户另记实际接回损失、现金等值、未完仓位。固定分窗十年、分钟、共同、2023—25、2026年及7月底案例。主检验十年A-L、共同AJ-L、VJ-B、2023—25预测全量对价格量的绝对误差改善。60日循环块5000次，双侧Holm。成本倍增。仅基础规则做年度重启，禁按回测改阈值。

````

### plan11.txt

````text
牧原股份第十一轮 | 已知历史开发。日线2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10，现货截至11月13日发布，联合版止于11月18日。原L、AM复现。预设三种测试：日线低位缩量下跌或放量抗跌保护L（仅代理）；分钟路径保护L和AM；实际整手增股模型保护AM。均只取消首卖、不增加买入资金、不改原接回。分钟AM路径为主比较，模型版用2023—25，2026单列。无事后阈值搜索。
连续特征按最近3日与此前2日比较：最大阴线半恢复变快、单位相对量阴线冲击变小、五日内至少两天放量不跌（量比大于1且收不低于前收减0.25ATR）、近3日尾盘开收收益为正且强于开盘。四票至少三票判承接，五日均有历史并至少20个分钟交易日预热。猪价4期下跌而股票20日不跌且5日跑赢同业（日内等权）作第五票，仍需三票。四时段分别计算收益、量、方向。事件检验：20日距高收盘回落≥3%且前5日收益≤0时，预测未来1—5日出现7%反转收盘底（60日内确认），另看次开后20收盘先涨/跌5%，按信号后5日冷却。
每天固定10000股反事实，从次开卖出5000至触发AM接回或20开到期，标签为整手买回后实际净增股，减去同期未卖持股和分红再投可买整手；执行限制导致超期标缺失。Ridge100按年扩展隔离21交易日，2023年起，量价基础、加路径、再加猪价背离分开，预期正增股才放行。以实际账户、等值股、现金、回撤、单次净增股、误卖与亏损为准。交易成本翻倍、逐年重启。四检验为分钟路径AM对AM及L、主期模型路径对AM、主期增股模型路径相对基础预测绝对误差改善。60日块5000次Holm。不可把分钟量价推断为真实机构持仓。

````

### plan13.txt

````text
第十三轮 | 单股历史开发，非独立盲测，沿用冻结输入。L、AM、Q与前轮完全一致。每日收盘信号，次开卖，之后从卖日开始20个收盘评价，强制第20次开盘买回。1）次开作锚点，先触及±3%或未决，并单列5分钟收盘顺序。2）最低收盘回调达到1、1.5、2、3、5%的概率，条件“差一点”为2%至不足3%，另记盘中已达3%而收盘未达。3）S卖出净款按30/40/30在1.5/3/5%收盘分批触发、次开按累计目标买，G仅为差一点保险：达到2%先买半数，3%买全；2%后反弹1%（相对最低收盘）买全。D在S上加已跌1.5%后从低收盘回升1%或相对卖出涨3%次开全补。M按5分钟收盘到3%，跳过一根完整线再在下一根开盘回补，跨日未及则次开。4）原单逐笔对照与动态账户分开，记等待期间最大踏空及到期。5）预测先触+3%与深度、先冲+10%且仍未低接的风险；独立风险规则R：D遇极端风险预测高于训练基率时只卖25%。6）E逐年预测不交易、固定3%、S、D及25% D相对不卖的净等值增股择最大者，训练以1万股实际整手、20开后现金按当期开盘折算、送转还原，训练目标稳定到初始股本，最终同时比较期末实股及含现金等值股。全部同费用。卖点来自原L或Q，AM独立对照。预先设定日线2017年起，分钟2023年起逐年扩展训练，隔离21日，Ridge100及逻辑回归C0.1，未训练时回退原策略。概率用训练基率和Brier比较。无逐参搜索。
十年日线2016-12-19至2026-12-17。分钟2020-09-01至2026-12-10，独立重启2023—25主期及2026，7月底重启。提前锁定主检验十年G、S、D相对L，分钟M相对L，主期分钟E相对Q及AM（E基于Q）。日净收益差60日循环块5000次双侧Holm。佣金滑点翻倍，逐年重启，2025-08-01强制取消。事后诊断不据此调参。

````

### protocol.txt

````text
牧原五分钟第二轮 · 看过旧结果后的探索协议，首算前定稿，不宣称独立盲测
截至2026-12-10，沿用前轮日线和五分钟快照。2023/24/25/26每年重拟合；训练排除年初前60个交易日。2026只诊断，不参与初步证据判定。
主任务：7%收盘反转极值在未来5至20个交易日且在预测后60日内确认。辅助1至5日同口径。评分剔除末60日。仅对已确认事件另做截图核对，含末尾不成熟日。
底顶各分两类，按极值前一日MA20>=MA60分为上行回调底/上行冲高顶，否则下行反转底/下行反弹顶，只在训练标签使用此分类，推理累加两类预测。重叠用最近极值。
A日线为原九特征；B加成交量与价格变化关系（同槽相对量与方向收益、绝对收益相关，日涨跌×异常量）；C在B上加五分钟下跌/上涨量份额、单位相对量价格冲击、同日后续15分钟修复或回吐、动能变化；D同C分型。共同完整行年扩展，标准化后L2逻辑回归C=0.1，训练分数90分位预警。另重建上轮长历史量价作为参照。
D对A为主比较，B对A量价增量。底顶合计4检验，2023-25配对60日块Bootstrap 2000次，双侧中心化p，Holm 5%。辅报分年、等预警预算、漏报及误报。无参优选。
交易按各段40万空仓独立启动，主任务底警买顶警卖，冲突卖优先，最多持有20个交易日，次日开盘，旧费用。另报不限定持期便于对比。上涨下跌同一规则，不增设止损。末日盯市。
另做10日收益Ridge(alpha=100)预测，过去5/10/20日价格收益对照增加成交量、量价交互。标签T+1开至T+11开。比较样本外秩相关、误差、训练最高十分位门槛触发后的收益。仅诊断。

````

### protocol8.txt

````text
牧原第八轮 | 已知样本上的规则探索。按第七轮复权收盘交替反向7%确认高低点。标签仅用于评价。信号在收盘生成，次开模拟，信号日减极值日为偏移。预警A为当日收盘距含当天10日最高/最低收盘不超1%且5分钟反向量价确认。转折B为过去1至5日某日创当时10日收盘新高/低，从最近一次该极值首次反向走2%（未被刷新）。C为B当天也满足分钟确认。分钟确认要求收盘在全天典型价成交均价不利侧且下跌五分钟线量超过上涨量（底部相反）。各侧各规则信号后5日冷却。固定2%，另报1.5%、2.5%敏感性。禁止按目标日选参。
评价按同侧先后匹配，每个极值和警报至多一次，分±1、±3、±5。误报含重复，主期2023—25，2026单独描述。另看十年B和分钟共同窗。模拟40万，H+和原版L，分别用A/B/C替代卖点，沿用3%低接或20日到期，另试B顶底、L加B底（底部出现提前接回，无信号保留20日到期，替代3%）。7月底独立重启。非盲测。

````

### requirements.txt

````text
numpy==2.3.5
pandas==2.2.3
scikit-learn==1.8.0
scipy==1.17.0
xlsxwriter==3.3.5

````

## 完整计算式与实现

### base.py

````python
from feature import *
for line in open('frozen'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
d=pd.read_csv('data.csv',index_col=0);D=d.index;C=d.close*d.factor;H=d.high*d.factor;L=d.low*d.factor
atr=(pd.concat([H,C.shift()],axis=1).max(axis=1)-pd.concat([L,C.shift()],axis=1).min(axis=1)).rolling(20).mean()
M=C.rolling(20).mean();slow=C.rolling(60).mean()
weak=((C<slow)&(M<slow)).values
high=((C>M)&(M>M.shift())).values;low=((C<M)&(M<M.shift())).values
br=(C>C.shift().rolling(10).max()).values;green=(C>C.shift()).values;ma5=C.rolling(5).mean()
fade=((X.涨后反向>0)&(X.涨量占比变化<0)).reindex(D,fill_value=False).values
bid=((X.跌后反向>0)&(X.跌冲击变化<0)).reindex(D,fill_value=False).values
assert len(b)==73008 and d.index.is_unique and d.index.is_monotonic_increasing
O=(d.open*d.factor).values;cp=C.values;av=atr.values;fast=ma5.values
op,cl,div,split,ref=[d[k].values for k in ['open','close','div','split','ref']]
def frame(arr,cols):return pd.DataFrame(arr,columns=cols.split())
def replay(start,end,mode,micro=False,k=2.5,cost=1,protect=True,dip=True):
 cash=400000.;q=target=0;pending=(1,'起始');guard=False;trail=0;pulled=False;activated=False;changes=[];path=[]
 for i in range(D.get_loc(start),D.get_loc(end)+1):
  dt=D[i];p=op[i];cash+=div[i]*q;q=round(q*split[i]);action=''
  if pending:
   t,reason=pending;eq=cash+q*p
   goal=int(eq*t/(100*p))*100
   def fees(n):
    value=abs(n)*p
    return cost*(max(5,value*.00025)+.0002*value)+(value*(.001 if dt<'2023-08-28' else .0005) if n<0 else 0) if n else 0
   while goal>q and (goal-q)*p+fees(goal-q)>cash:goal-=100
   delta=goal-q
   if delta<0 and goal:delta=-((-delta)//100*100)
   if (delta>0 and p>=round(ref[i]*1.1,2)) or (delta<0 and p<=round(ref[i]*.9,2)):
    changes.append([dt,reason+'未成交',p,0,q,cash,0,t])
   else:
    cash-=delta*p+fees(delta);q+=delta;action=reason
    changes.append([dt,reason,p,delta,q,cash,fees(delta),t])
    if reason in ['起始','突破接回','回调接回','分钟接回']:
     anchor=O[i];peak=0;trail=0;guard=False;activated=False
    elif reason in ['趋势破坏','利润保护','分钟衰减','二次降仓']:
     guard=True;exitp=O[i];pulled=False;trail=0;activated=False
    target=t;pending=None
  c=cp[i];a=av[i];eq=cash+q*cl[i]
  assert cash>=-.01 and q>=0
  if mode!='H' and not pending:
   if not guard:
    peak=max(peak,c)
    if protect and c>=anchor+2*a:activated=True
    if activated:trail=max(trail,peak-k*a)
    why='趋势破坏' if weak[i] else '利润保护' if trail and c<trail else '分钟衰减' if micro and activated and c<fast[i] and fade[i] else None
    if why:pending=(0 if mode=='F' or mode=='D' and weak[i] else .5,why)
    elif mode=='D':
     if target==1 and low[i]:pending=(.5,'趋势减半')
     elif target==.5 and high[i]:pending=(1,'趋势补足')
   else:
    if c<=exitp-a:pulled=True
    if weak[i]:
     if mode=='D' and target:pending=(0,'二次降仓')
    else:
     why='突破接回' if br[i] else '回调接回' if dip and pulled and green[i] and c>fast[i] else '分钟接回' if dip and pulled and green[i] and micro and bid[i] else None
     if why:pending=(.5 if mode=='D' and not high[i] else 1,why)
  path.append([dt,eq,q,cash,q*cl[i]/eq,trail/d.factor.iloc[i] if trail else None,action,pending[1] if pending else '',guard])
 return frame(path,'日期 权益 股数 现金 仓位 保护线 动作 收盘信号 保护中').set_index('日期'),frame(changes,'成交日 触发 开盘 变动 股数 现金 费用 目标')
def perf(p,base=400000):
 v=np.r_[base,p.权益];return [v[-1],v[-1]/base-1,min(v/np.maximum.accumulate(v)-1),p.仓位.mean()]
long='2016-12-19';short='2020-09-01';end='2026-12-10';last='2026-12-17';jul='2026-07-31'

````

### export13.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R13.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份   /   13     价格路径、分批接回与踏空',nav)
line(1,'十年 51 笔完整观察中，37 笔回调至少 3%，3 笔只差一点，11 笔不足 2%。')
line(2,'原 Q 在分钟窗口比 QE 多 100 股。等待涨十统计未补齐时出现至少一次收盘上涨 10% 的轮次。')
a=pd.read_csv('账户.csv')
for k,sc in enumerate(['十年','分钟','主期','今年','七月底']):
 j=4+k*12;line(j,sc+'    /    初始 40 万元    ·    基础成本',teal)
 cols='方案 期末 收益 回撤 实股 现金 等值股 卖出 未完 等待涨十'.split();s.write_row(j+1,0,cols,teal)
 u=a[(a.成本==1)&(a.区间==sc)&a.方案.isin(['L','AM','Q','QG','QS','QD','QR','QE','QM'] if k else ['L','LG','LS','LD','LR','LE'])]
 for i,row in enumerate(u[cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in (2,3) else num if x in (1,5,6) else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('方法');sh.set_column(0,0,125)
for i,t in enumerate(open('README13.txt').read().splitlines()):
 sh.set_row(i,145 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '账户 同卖点 等待 案例 案例成交 成交 往返 检验 评分 卖点预测 训练 择优 预测 路径 补测 补测成交 限制再卖'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 均仓 相对增益 最大上涨 回调 低接前最大上涨 分钟收盘深度 分钟最低深度 到期涨价比例 次开平均涨幅 真实率 预测率 概率 训练基率'.split() else num if a[c].dtype.kind=='f' and name not in ['检验','评分','卖点预测'] else None
  sh.set_column(j,j,18,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
w.close()

````

### feature.py

````python
import numpy as np,pandas as pd,hashlib
from sklearn.metrics import roc_auc_score as auc
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.stats import spearmanr
for line in open('locked2.sha256'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
d=pd.read_csv('data.csv',index_col=0).loc[:'2026-12-10'];D=d.index;C=d.close*d.factor;N=len(d);ids=np.arange(N)
b=pd.read_csv('input/bars.csv.gz');b['dt']=b.day.str[:10];b['slot']=b.day.str[-8:]
assert b.day.is_monotonic_increasing and b.day.is_unique and (b.volume>0).all() and b.groupby('dt').slot.nunique().eq(48).all()
g=b.groupby('dt')
assert np.allclose(g.close.last(),d.close.reindex(g.size().index))
b['rel']=b.volume/b.groupby('slot').volume.transform(lambda s:s.shift().rolling(20).median())
b['rel']=b.rel.clip(.1,10);b['r']=1e4*np.log(b.close/b.open);b['future']=1e4*np.log(g.close.shift(-3)/b.close)
b.loc[g.cumcount().between(21,23),'future']=np.nan
def day(x):return x.groupby(b.dt)
def features(b):
 a=pd.DataFrame(index=g.size().index)
 v=np.log(b.rel);r=b.r
 for k,t in [('量价相关',r),('量幅相关',abs(r))]:
  a[k]=(day(v*t).mean()-day(v).mean()*day(t).mean())/(day(v).std(ddof=0)*day(t).std(ddof=0))
 for sign,tag in [(-1,'跌'),(1,'涨')]:
  w=b.rel.where(sign*r>0,0)
  a[tag+'量占比']=day(w).sum()/day(b.rel).sum()
  a[tag+'冲击']=day((sign*r).clip(lower=0)).sum()/day(w).sum()
  a[tag+'后反向']=day(-sign*b.future*w).sum()/day(w.where(b.future.notna())).sum()
 a.iloc[:20]=np.nan
 return a
raw=features(b)
V=d.volume/d.split.cumprod();pos=(d.close-d.low)/(d.high-d.low).replace(0,np.nan)
X=pd.DataFrame(index=D)
for n in [5,10,20]:
 X[f'涨跌{n}']=C.pct_change(n)
 X[f'量比{n}']=V.rolling(n).mean()/V.shift(n).rolling(20).mean()
 X[f'位置{n}']=pos.rolling(n).mean()
A=list(X)
for k in list(raw)[:2]: X[k]=raw[k].rolling(5).mean()
X['量价交互']=(C.pct_change()*np.log(V/V.shift().rolling(20).mean())).rolling(5).mean()
B=list(X)
for k in list(raw)[2:]:
 m=raw[k].rolling(5).mean()
 X[k]=m;X[k+'变化']=m-m.shift(5)
F=list(X);ok=X.notna().all(axis=1).values

````

### input/prepare_history.py

````python
"""Build point-in-time OHLCV and peer panel from historical one-minute and prior five-minute snapshots.
Requires Python 3.10+, duckdb, pandas 2.x, numpy. Provide --parquet-dir, --recent-dir,
--reference-csv, --sina-daily and --out-dir to override paths. Input file details in data_notes.md.
"""
from pathlib import Path
import argparse, sys, hashlib, io
import pandas as pd
import numpy as np
base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parent/'publicdata/depp'))
import duckdb
parser = argparse.ArgumentParser()
parser.add_argument('--parquet-dir', type=Path,default=base.parent/'publicdata')
parser.add_argument('--recent-dir', type=Path,default=base.parent/'bt/input')
parser.add_argument('--reference-csv',type=Path,default=base/'reference.csv')
parser.add_argument('--sina-daily',type=Path,default=base.parent/'publicdata/sina240_1023.raw')
parser.add_argument('--out-dir',type=Path,default=base)
args=parser.parse_args()
out=args.out_dir
out.mkdir(exist_ok=True,parents=True)
codes=['002714','300498','000876','002100','002385','002311']
cols=['open','high','low','close','volume']
hlc=cols[:-1]
stats=[]
def record(*a):
    print(*a,flush=True)
    stats.append(' '.join(map(str,a)))
def fetch(code):
    p=args.parquet_dir/f'hug{code}.parquet.raw'
    if not p.is_file():p=args.parquet_dir/f'{code}.parquet'
    d=duckdb.execute("""SELECT timestamp,open,high,low,close,volume FROM read_parquet(?)
       WHERE timestamp>='2020-09-01' AND timestamp<'2025-11-03' ORDER BY timestamp""",[str(p)]).df()
    assert d.timestamp.is_unique
    stamp=d.timestamp.dt.ceil('5min')
    d['day']=stamp+pd.to_timedelta((stamp.dt.hour*60+stamp.dt.minute).isin([570,780]).astype(int)*5,unit='min')
    a=d.groupby('day').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).round(2)
    b=pd.read_csv(args.recent_dir/f'sz{code}_5.csv',parse_dates=['day'],index_col='day')[cols]
    assert b.index.min()==pd.Timestamp('2025-11-03 09:35:00')
    c=pd.concat([a,b],axis=0)
    c.volume=c.volume.astype('int64')
    assert (c.index.is_unique and c.index.is_monotonic_increasing)
    assert c[hlc].notna().all().all() and (c[hlc]>0).all().all()
    assert (c.high>=c[['open','low','close']].max(axis=1)).all() and (c.low<=c[['open','high','close']].min(axis=1)).all()
    bars=c.groupby(c.index.normalize()).size()
    assert bars.eq(48).all()
    times=np.r_[np.arange(575,691,5), np.arange(785,901,5)]
    assert np.array_equal(c.index.hour*60+c.index.minute,np.tile(times,len(bars)))
    assert c.index[-1]==pd.Timestamp('2026-12-10 15:00:00')
    record(code,'HF_1m_rows',len(d),'HF_5m_rows',len(a),'prior_5m_rows',len(b),'sessions',len(bars),'zero_vol_bars',int((c.volume==0).sum()),'max_minute_rows_per_day',d.groupby(d.timestamp.dt.normalize()).size().max(),'min_minute_rows_per_day',d.groupby(d.timestamp.dt.normalize()).size().min())
    return c
stock=fetch(codes[0])
peer=[]
for code in codes[1:]:
    p=fetch(code)
    idx=p.index.normalize()
    assert p.index.equals(stock.index)
    peer.append((p.close/p.open.groupby(idx).transform('first')-1).rename(code))
peers=pd.concat(peer,axis=1)
stock['peer']=peers.mean(axis=1,skipna=True)
assert stock.peer.notna().all()
record('total_5m',len(stock),'npeer_min',peers.notna().sum(axis=1).min(),'stock_no_volume',int(stock.volume.eq(0).sum()))
record('stock_years',stock.groupby(stock.index.year).size().div(48).astype(int).to_dict())
daily=stock.groupby(stock.index.normalize()).agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'})
def chk(ref,source):
    ref=ref.loc[daily.index[0]:daily.index[-1]]
    assert ref.index.is_unique
    diff=(daily.loc[ref.index,hlc]-ref[hlc]).abs().max(axis=1)
    record(source,'daily_records',len(ref),'mismatches_rounded_to_cent',int(diff.gt(.0049).sum()),'max_error',diff.max())
    if diff.gt(.0049).any():
        sel=diff[diff.gt(.0049)].index
        record('mismatches',pd.concat([daily.loc[sel],ref.loc[sel]],axis=1).head(15).to_string())
    return ref
prior=chk(pd.read_csv(args.reference_csv,parse_dates=['date'],index_col='date'),'prior_project')
sina=pd.read_json(args.sina_daily);sina.index=pd.to_datetime(sina.pop('day'))
live=chk(sina,'sina')
assert daily.index.equals(prior.index.union(live.index))
record('calendar_union_exact',True)
stock.to_csv(out/'bars.csv.gz',date_format='%Y-%m-%d %H:%M:%S',compression={'method':'gzip','compresslevel':4,'mtime':1})
# optional disaggregated auditable peers
peers.to_csv(out/'peer_returns.csv.gz',date_format='%Y-%m-%d %H:%M:%S',compression={'method':'gzip','compresslevel':4,'mtime':1})
record('sha256_bars',hashlib.sha256((out/'bars.csv.gz').read_bytes()).hexdigest())
(out/'history_qa.txt').write_text('\n'.join(stats)+'\n',encoding='utf-8')

````

### run13.py

````python
from base import *
for line in open('lock8'):
 h,file=line.split();assert hashlib.sha256(open(file,'rb').read()).hexdigest()==h
n=len(D); events={'顶':{},'底':{}}
a=l=s=0
for i,x in enumerate(cp):
 if x>cp[a]:a=i
 if x<cp[l]:l=i
 if s>=0 and x<=cp[a]*.93:events['顶'][a]=i;s=-1;l=i
 elif s<=0 and x>=cp[l]*1.07:events['底'][l]=i;s=1;a=i
v=b.volume
vw=day(v*(b.high+b.low+b.close)/3).sum()/day(v).sum()
imb=day(v*np.sign(b.close-b.open)).sum()/day(v).sum()
def get(price,z,typ,delta):
 ex=-100;out=[];last=-100
 for t in range(9,len(price)):
  x=price[t];hi=max(z*price[t-9:t+1])
  if z*x==hi:ex=t
  if t-last<=5:continue
  if typ=='A':ok=z*(x/(hi*z)-1)>=-.01
  else:ok=1<=t-ex<=5 and z*(x/price[ex]-1)<=-delta<min(z*(price[ex:t]/price[ex]-1))
  if ok and typ in ['A','C']:ok=z*imb.get(D[t],np.nan)<0 and z*(cl[t]-vw.get(D[t],np.nan))<0
  if ok:out.append(t);last=t
 return out
for line in open('hash10'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
idx=np.arange(n)
def avd(mult):return np.clip(mult*av/cp,.015,.06)
atrpct=avd(1)
def cross(x,span):
 out=[];peak=prev=-100
 for t in range(9,len(x)):
  if x[t]==max(x[t-9:t+1]):peak=t
  if t-prev>5 and 1<=t-peak<=5 and x[t]<=x[peak]*(1-span[peak])<min(x[peak:t]):out.append(t);prev=t
 return out
B=get(cp,1,'B',.02);V=cross(cp,atrpct)
half=[]
for dt,rows in b.groupby('dt'):
 o=rows.open.values;c=rows.close.values
 hits=[]
 for k in [0,24]:
  j=k+np.argmin(c[k:k+18]/o[k:k+18])
  if c[j]>=o[j]:continue
  ok=np.flatnonzero(c[j+1:j+7]>=(c[j]+o[j])/2)
  hits.append(int(ok[0])+1 if len(ok) else 7)
 half.append((dt,np.median(hits)*5 if hits else np.nan))
ht=pd.Series(dict(half)).reindex(D)
wk=pd.read_csv('weekly.csv').sort_values('observation')
assert wk.observation.is_unique and len(wk)==438
wk['change']=wk.hog.pct_change(4)
rec=[]
for dt in D:
 known=wk[wk.release<dt]
 if not len(known):rec.append([None,None,None,None]);continue
 r=known.iloc[-1];fresh=(pd.Timestamp(dt)-pd.Timestamp(r.observation)).days<=35
 rec.append([r.observation,r.release,r.hog,r.change if fresh else np.nan])
spot=frame(rec,'采集 发布 猪价 现货');spot.index=D
lh=pd.read_csv('lh.csv',index_col=0)
fut=(lh.lh_near/lh.lh_near_past-1).reindex(D)
assert np.allclose(fut,d.hog,equal_nan=True)
peer=d.vs.rolling(5).sum()
assert np.allclose(d.vs.dropna(),(g.close.last()/g.open.first()-1-g.peer.last()).values)
ext=pd.concat([fut,spot.现货,peer],axis=1);industry=(ext.gt(0).sum(axis=1)>=2)&ext.notna().all(axis=1)
trend=(M>slow)&(slow>C.rolling(120).mean())&(M>M.shift())
vol=d.volume/d.volume.shift().rolling(20).median()
thin=(C<C.shift())&(vol<1)
fastfix=ht<=15
joint=((trend|thin).astype(int)+fastfix.astype(int)+industry.astype(int))>=2
protect={k:v.values for k,v in zip('TWMIFNPJ',[trend,thin,fastfix,industry,fut>0,spot.现货>0,peer>0,joint])}
hist={};trades=[];rounds=[];summary=[];annual=[]
def fees(i,p,q,m):
 return (max(5.,abs(q)*p*.00025)+abs(q)*p*.0002)*m+max(-q,0)*p*(.001 if D[i]<'2023-08-28' else .0005) if q else 0
factor0=d.factor.values
def lab(i):
 r=cp[i+1:i+21]/O[i+1]-1;q=np.flatnonzero(abs(r)>=.05)
 return ('先涨' if r[q[0]]>0 else '先跌') if len(q) else '未决'
rng=np.random.default_rng(1010);checks=[]
def test(tag,r):
 r=np.asarray(r)*10000;l=len(r);obs=r.mean()
 w=np.array([r[((rng.integers(l,size=((l+59)//60,1))+np.arange(60))%l).flatten()[:l]].mean() for _ in range(5000)])
 checks.append([tag,l,obs,*np.quantile(w,[.025,.975]),(1+sum(abs(w-obs)>=abs(obs)))/5001])
assert hashlib.sha256(open('plan11.txt','rb').read()).hexdigest()==open('hash11').read().split()[0]
def series(x):return pd.Series(x,index=g.size().index).reindex(D)
def grid(k):return b[k].values.reshape(-1,48)
rv,r,o,c=[grid(k) for k in ['rel','r','open','close']]
down=series((-np.minimum(r,0)).sum(1)/np.maximum(.01,(rv*(r<0)).sum(1)))
def rise(s):return s.rolling(3).mean()-s.shift(3).rolling(2).mean()
f=pd.DataFrame({'恢复分钟':ht,'修复加快':-rise(ht),'阴线冲击':down,'冲击衰减':-rise(down),'量比':vol})
for k,name in enumerate(['开盘','上午','午后','尾盘']):
 sl=slice(k*12,(k+1)*12)
 f[name+'收益']=series(c[:,sl][:,-1]/o[:,sl][:,0]-1)
 f[name+'量']=series(rv[:,sl].mean(1))
 f[name+'量差']=series((rv[:,sl]*np.sign(r[:,sl])).sum(1)/rv[:,sl].sum(1))
f['放量天数']=((vol>1)&(C>=C.shift()-.25*atr)).rolling(5).sum()
f['尾强']=f.尾盘收益.rolling(3).mean()-f.开盘收益.rolling(3).mean()
valid=f.冲击衰减.notna()&f.修复加快.notna()
f['股价20日']=C.pct_change(20);f['相对5日']=peer;f['发布']=spot.发布;f['现货4期']=spot.现货
diverge=(spot.现货<0)&(f.股价20日>=0)&(peer>0)
flags={'修复':f.修复加快>0,'卖压':f.冲击衰减>0,'放量':f.放量天数>=2,'尾强信号':(f.尾强>0)&(f.尾盘收益.rolling(3).mean()>0),'背离':diverge}
for name,vv in flags.items():f[name]=vv
f['票数']=f[list(flags)[:4]].sum(axis=1).where(valid)
strong=(f.票数>=3);strong5=(f.票数+diverge.astype(int)>=3)
pull=(C/C.rolling(20).max()-1<=-.03)&(C.pct_change(5)<=0)
daily=(pull&(thin|(f.放量天数>=2)))
f['回调']=pull;f['路径']=strong;f['行业路径']=strong5
assert hashlib.sha256(open('plan13.txt','rb').read()).hexdigest()==open('hash13').read().split()[0]
from functools import lru_cache
di=D.get_indexer(g.size().index);assert (np.diff(di)==1).all()
mo=grid('open');mc=grid('close')*factor0[di,None];ml=grid('low')*factor0[di,None]
def first(x):
 k=np.flatnonzero((x<=-.03)|(x>=.03))
 return ('先跌' if x[k[0]]<0 else '先涨') if k.size else '未决'
def detail(i):
 x=cp[i:i+20]/O[i]-1
 q=np.flatnonzero(x<=-.03);j=q[0] if q.size else 20
 hit=first(x);dep=max(0,-x.min());pre=max(0,max(x[:j],default=0))
 five=None;fd=None;ld=None
 if di[0]<=i<=di[-1]-19:
  k=i-di[0];bars=mc[k:k+20].ravel()/O[i]-1
  five=first(bars);fd=max(0,-bars.min());ld=max(0,1-ml[k:k+20].min()/O[i])
 return [D[i],hit,dep,pre,j+1 if j<20 else None,five,fd,ld,pre>=.1,1-O[i]/O[i+20]]
df=frame([detail(i) for i in range(1,n-20)],'卖日 首触 回调 低接前最大上涨 达标天数 分钟首触 分钟收盘深度 分钟最低深度 极端 到期涨价比例')
df['到期涨价比例']=1/(1-df.到期涨价比例)-1
df.index=np.arange(len(df))
@lru_cache(None)
def plan(i,k):
 # orders implied by completed bars only. End of data is never an artificial deadline.
 stage=0;low=1.;q=[];k='D' if k=='T' else k
 for j in range(i,min(i+20,n)):
  r0=cp[j]/O[i];low=min(low,r0);depth=1-low
  frac=stage;why='回调'
  if k=='M' and di[0]<=j<=di[-1]:
   x=j-di[0];hit=np.flatnonzero(mc[x]<=O[i]*.97)
   if len(hit):
    u0=hit[0]+2
    if u0<48 and mo[x,u0]<round(ref[j]*1.1,2):
     q.append((j,1.,mo[x,u0],str(b.slot.iloc[u0-1])[:5],'分钟低接'));return q
    frac=1.
  elif k in ['L','AM']:
   frac=float(r0<=1-(atrpct[i-1] if k=='AM' else .03))
  elif k in ['W','U']:
   if r0<=.97:frac=1.
   elif L.iloc[j]<=O[i]*.97 and r0<=.98:frac=1 if k=='W' else .5;why='触及收回'
   elif k=='U' and stage>0 and r0>=1.01*low:frac=1;why='反弹'
  elif k=='G':
   if low<=.97:frac=1.
   elif low<=.98:
    frac=.5
    if r0>=low*1.01:frac=1.;why='反弹'
  elif k in ['S','D']:
   frac=1. if low<=.95 else .7 if low<=.97 else .3 if low<=.985 else 0
   if k=='D' and (r0>=1.03 or (low<=.985 and r0>=low*1.01)):
    frac=1.;why='纠错' if r0>=1.03 else '反弹'
  if j==i+19 and frac<1:frac=1.;why='到期'
  if frac>stage:
   t=j+1
   while t<n and op[t]>=round(ref[t]*1.1,2):t+=1
   if t>=n:return q
   q.append((t,frac,op[t],'开盘',why));stage=frac
   if stage==1:return q
 return q
def lots(t,p,m,budget):
 x=int(max(0,budget)/(100*p))*100
 while x and x*p+fees(t,p,x,m)>budget:x-=100
 return x
def execute(i,k,q,cash,m,z,log=None):
 p=op[i];eq=cash+q*p;goal=int(eq*(.75 if k=='T' else .5)/(100*p))*100;qty=max(0,(q-goal)//100)*100
 if not qty or p<=round(ref[i]*.9,2):return None
 h=q;hc=cash;fee=fees(i,p,-qty,m);pot=qty*p-fee;cash+=pot;q-=qty
 if log is not None:log.append([D[i],'开盘','卖',p,-qty,q,cash,fee,k])
 fills=plan(i,k);a=0;spent=0.;firstbuy=None;hi=0;filled=False;why='未完'
 for t in range(i,z+1):
  if t>i:
   cash+=q*div[t];hc+=h*div[t];q=round(q*split[t]);h=round(h*split[t])
  while a<len(fills) and fills[a][0]==t:
   _,frac,px,tm,why=fills[a];a+=1
   amount=lots(t,px,m,cash if frac==1 else min(cash,frac*pot-spent))
   cost=fees(t,px,amount,m);spent+=px*amount+cost;cash-=px*amount+cost;q+=amount
   if firstbuy is None and amount:firstbuy=t
   if log is not None and amount:log.append([D[t],tm,why,px,amount,q,cash,cost,k])
   if frac==1:filled=True;break
  assert cash>=-.01 and q>=0
  if log is not None:log.path.append([D[t],cash+q*cl[t],q,cash,q*cl[t]/(cash+q*cl[t])])
  if filled:break
  hi=max(hi,cp[t]/O[i]-1)
 if not filled:px=cl[t];why='未完'
 gain=(q-h)*px+cash-hc
 return t,q,cash,filled,[D[i],k,qty,D[firstbuy] if firstbuy is not None else '',D[t],why,t-i,hi,gain,q-h-lots(t,px,m,hc),gain/px,gain/eq]
actions=['L','S','D','T']
Y=np.full((n,4),np.nan)
for i in range(1,n-20):
 for j,k in enumerate(actions):
  v0=execute(i,k,10000,0.,1,i+20)
  if v0 and v0[3]:
   t,q,cash,_,out=v0
   Y[i-1,j]=out[-1]*10000*O[i]/O[i+20]
# gain versus passive in currency, divided by terminal price expressed in original shares
dailyx=pd.DataFrame(dict(r1=C.pct_change(),r5=C.pct_change(5),r20=C.pct_change(20),r60=C.pct_change(60),ma=M/slow-1,atr=atr/C,vol=vol,gap=C/C.rolling(20).max()-1))
mx=pd.concat([dailyx,f[['修复加快','冲击衰减','尾强','恢复分钟','放量天数','相对5日']]],axis=1)
models={};metrics=[];training=[];preds=[]
for key,Xi,year in [('日',dailyx,2017),('分',mx,2023)]:
 ok=Xi.notna().all(axis=1).values
 cutend=D.get_loc(last if key=='日' else end)
 pred=np.full((n,4),np.nan);risk=np.zeros(n,bool)
 for yr in range(year,2027):
  cut=D.searchsorted(str(yr));tr=ok&(idx<cut-21)&np.isfinite(Y).all(1);te=ok&D.str.startswith(str(yr))&(idx<cutend)
  Xtr=Xi.values[tr];Xte=Xi.values[te]
  training.append([key,yr,tr.sum(),D[idx[tr][-1]],D[idx[tr][-1]+21],te.sum()])
  pred[te]=make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(Xtr,Y[tr]).predict(Xte)
  for title,y in [('先涨',df.首触=='先涨'),('先跌',df.首触=='先跌'),('极端',df.极端)]+[(str(pct)+'%',df.回调>=pct/100) for pct in [1,1.5,2,3,5]]:
   y=y.reindex(idx,fill_value=False).values.astype(int);prior=y[tr].mean()
   prob=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(Xtr,y[tr]).predict_proba(Xte)[:,1]
   if title=='极端':risk[te]=prob>prior
   for t,pr in zip(idx[te],prob):preds.append([key,D[t],yr,title,pr,prior,y[t] if t+21<=cutend else None])
 best=pred.argmax(axis=1)
 models[key]=[np.where(pred.max(axis=1)>0,np.array(actions)[best],'跳过'),risk,np.isfinite(pred[:,0]),pred]
class Book(list):
 def __init__(self):self.path=[]
scens=[('十年',long,last),('分钟',short,end),('主期','2023-01-03','2025-12-31'),('近四年','2023-01-03',end),('今年',D[D.searchsorted('2026')],end),('七月底',jul,end)]+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]
raw={};paired=[]
def sim(sc,nm,a,z,ss,m):
 book=Book();q=0;cash=400000.;t=a;cycles=[];src=nm[0];mode=nm[1:] or 'L'
 if nm=='AM':mode='AM'
 if mode in ['R','E']:model=models['分' if src=='Q' else '日']
 while t<=z:
  if t>a:cash+=q*div[t];q=round(q*split[t])
  if t==a:
   x=lots(t,op[t],m,cash);fee=fees(t,op[t],x,m);cash-=x*op[t]+fee;q+=x;book.append([D[t],'开盘','起始',op[t],x,q,cash,fee,''])
  elif t in ss:
   k=mode
   if k in ['E','R']:
    k=('T' if model[1][t-1] else 'D') if mode=='R' else model[0][t-1]
    if not model[2][t-1]:k='L'
   v0=execute(t,k,q,cash,m,z,book) if k!='跳过' else None
   if v0:
    t,q,cash,filled,row=v0;cycles.append(row);t+=1;continue
  book.path.append([D[t],cash+q*cl[t],q,cash,q*cl[t]/(cash+q*cl[t])]);t+=1
 path=frame(book.path,'日期 权益 股数 现金 仓位').set_index('日期')
 assert path.index.equals(D[a:z+1]) and cash>=-.01
 if m==1:hist[sc,nm]=path
 done=[v for v in cycles if v[5]!='未完']
 r0=[D.get_loc(v[0]) for v in cycles if D.get_loc(v[0])+19<=z]
 summary.append([sc,nm,m,*perf(path),q,cash,path.权益.iloc[-1]/cl[z],len(cycles),len(cycles)-len(done),len(r0),sum(lab(i-1)=='先涨' for i in r0),sum(v[8]<0 for v in done),sum(v[9] for v in done),sum(min(v[8],0) for v in done),sum(v[7]>=.1 for v in cycles)])
 for row in cycles:rounds.append([sc,nm,m]+row)
 for row in book:trades.append([sc,nm,m]+row)
 return cycles
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en);has=st>=short and en<=end
 sh,tr=replay(st,en,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
 for src in (['L','AM','Q'] if has else ['L']):
  ss={i for i in cand if not (src=='AM' and fastfix.iloc[i-1] or src=='Q' and strong.iloc[i-1])}
  raw[sc,src]=ss
  for suffix in ([''] if src=='AM' else ['','G','S','D','R','E']+(['M'] if has else [])):
   nm=src+suffix
   for m in ([1] if sc.isdigit() else [1,2]):
    cs=sim(sc,nm,a,z,ss,m)
    if m!=1 or suffix or sc.isdigit():continue
    for row in cs:
     i=D.get_loc(row[0])
     if i+20>z:continue
     y0=df.loc[i-1];d0=y0.回调
     cat='已达3%' if d0>=.03 else '差一点' if d0>=.02 else '不足2%'
     q1=next(v for v in reversed(trades) if v[0:3]==[sc,nm,m] and v[3]==row[0] and v[5]=='卖')
     c0=q1[9]+q1[7]*op[i]+q1[10];q0=q1[8]-q1[7]
     ref0=[sc,src,D[i],cat,*y0.tolist()[1:]]
     for k in ['L','G','S','D']+(['M'] if has else []):
      v0=execute(i,k,q0,c0,1,i+20)
      ref0+=v0[-1][8:10] if v0 and v0[3] else [None,None]
     paired.append(ref0)
acc=frame(summary,'区间 方案 成本 期末 收益 回撤 均仓 实股 现金 等值股 卖出 未完 成熟 误卖 亏损 净增合计 负贡献 等待涨十')
tx=frame(trades,'区间 方案 成本 日期 时刻 动作 价格 变动 持仓 现金 费用 规则')
rr=frame(rounds,'区间 方案 成本 卖日 规则 卖股 首接 末日 原因 等待 最大上涨 增益 净增股 等值增股 相对增益')
pair=frame(paired,'区间 方案 卖日 类型 首触 回调 低接前最大上涨 达标天数 分钟首触 分钟收盘深度 分钟最低深度 极端 到期涨价比例 L元 L股 G元 G股 S元 S股 D元 D股 M元 M股')
for sc,k,am in [('十年','L',4328642.84788),('分钟','L',367107.83722),('分钟','AM',382460.26206),('分钟','Q',405067.88524),('七月底','Q',468671.8802)]:assert abs(hist[sc,k].权益.iloc[-1]-am)<.01,(sc,k,hist[sc,k].权益.iloc[-1])
for sc,k,vv in [('十年','LG','L'),('十年','LS','L'),('十年','LD','L'),('分钟','LM','L'),('主期','QE','Q'),('主期','QE','AM')]:
 def ret(key):
  w=np.r_[400000,hist[sc,key].权益];return w[1:]/w[:-1]-1
 test(sc+k+'-'+vv,ret(k)-ret(vv))
checks=frame(checks,'比较 日数 日差bp 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*np.arange(6,0,-1)).cummax().clip(upper=1)
fore=frame(preds,'模型 日期 年 目标 概率 训练基率 实际')
for key,st,en,kind in [('日',D[D.searchsorted('2017')],last,'日线'),('分','2023-01-03','2025-12-31','主期'),('分',D[D.searchsorted('2026')],end,'今年')]:
 h=fore.loc[(fore.模型==key)&(fore.日期>=st)&(fore.日期<=D[D.get_loc(en)-21])]
 for what,v in h.groupby('目标'):
  metrics.append([kind,what,len(v),v.实际.mean(),v.概率.mean(),((v.概率-v.实际)**2).mean(),((v.训练基率-v.实际)**2).mean(),auc(v.实际,v.概率) if v.实际.nunique()==2 else None])
for nm,obj in zip(['账户','成交','往返','同卖点','检验','预测','训练','评分','路径','持仓'],[acc,tx,rr,pair,checks,fore,frame(training,'模型 年 样本 训练截止 最晚标签 测试样本'),frame(metrics,'区间 目标 数量 真实率 预测率 Brier 基准Brier AUC'),df,pd.concat(hist,names=['区间','方案']).reset_index()]):obj.to_csv(nm+'.csv',index=False)
print(checks);print(acc.query("区间 in ['十年','分钟','七月底'] and 成本==1").round(4).to_string(index=False))
# Exploratory only. Never use the full-window depth as a trading feature.
off=len(summary);ot=len(trades);oc=len(rounds)
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en)
 for src in ['L','Q']:
  if (sc,src) not in raw:continue
  for k in ['W','U']:
   for m in ([1] if sc.isdigit() else [1,2]):sim(sc,src+k,a,z,raw[sc,src],m)
extra=pd.DataFrame(summary[off:],columns=acc.columns);extra.to_csv('补测.csv',index=False)
pd.DataFrame(trades[ot:],columns=tx.columns).to_csv('补测成交.csv',index=False)
case=[];clog=[]
for dt,q,cash0 in [('2021-12-17',6780,160698.92755-3300*47.7+228.2445),('2024-01-24',8560,155090.91057799998-4200*36.23+152.2185)]:
 i=D.get_loc(dt)
 for k in ['L','G','S','D','M','W','U']:
  ll=Book();res=execute(i,k,q,cash0,1,i+20,ll)
  case.append(res[-1]);clog.extend([[dt]+x for x in ll])
pd.DataFrame(case,columns=rr.columns[3:]).to_csv('案例.csv',index=False)
pd.DataFrame(clog,columns=['卖日',*tx.columns[3:]]).to_csv('案例成交.csv',index=False)
assert abs(case[0][8]+26698.4265)<.01
assert abs(case[7][8]+8655.3897)<.01
# Validate triggers without later data at selected horizons, purchase legs and actual account arithmetic.
for k in ('L','S','G','D','M','W','U'):
 for i in range(di[0]+20,di[-1]-20,17):
  full=plan(i,k);origN=n
  for inc in [1,4,15]:
   n=i+inc;plan.cache_clear();assert plan(i,k)==[a0 for a0 in full if a0[0]<n]
  n=origN;plan.cache_clear()
for (sc,nm),pp in hist.items():
 assert (pp.现金>=-.01).all() and np.allclose(pp.权益,pp.股数*d.close.loc[pp.index]+pp.现金)
assert (tx.变动%100==0).all()
print('ok')
# Post-hoc decomposition. Restrict sales to the dates executed by the baseline account.
locked=[]
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en)
 for src in ['L','Q']:
  if (sc,src) not in raw:continue
  mask=(tx.区间==sc)&(tx.方案==src)&(tx.成本==1)&(tx.动作=='卖')
  entries=set(D.get_indexer(tx[mask].日期))
  for k in ['','G','S','D','W','U']+(['M'] if src=='Q' or st>=short and en<=end else []):
   sim('固定',src+k,a,z,entries,1)
   locked.append([sc,*summary[-1][1:]])
   if not k:assert abs(hist['固定',src].权益.iloc[-1]-hist[sc,src].权益.iloc[-1])<.01
locked=pd.DataFrame(locked,columns=acc.columns);locked.to_csv('限制再卖.csv',index=False)
waits=[]
for tag,nm in [('十年','L'),('分钟','L'),('分钟','Q')]:
 aa=pair[(pair.区间==tag)&(pair.方案==nm)]
 for h in [1,3,5,10,15,20]:
  ids0=D.get_indexer(aa.卖日)
  active=[i for i in ids0 if not (cp[i:i+h]<=.97*O[i]).any()]
  waits.append([tag,nm,h,len(ids0),len(active),sum(any(cp[i+h:i+20]<=.97*O[i]) for i in active),np.mean([O[i+h]/O[i]-1 for i in active]),sum(max(cp[i:i+h])>=1.1*O[i] for i in active)])
frame(waits,'区间 方案 等待日 样本 仍未触及 后续仍可达标 次开平均涨幅 已涨十').to_csv('等待.csv',index=False)
choices=[]
for key,(best,risk,available,vals) in models.items():
 for t in idx[available]:
  choices.append([key,D[t],D[t+1],*vals[t],best[t],risk[t]])
frame(choices,'频率 信号日 卖日 固定 分批 动态 小仓 择优 高风险').to_csv('择优.csv',index=False)
selling=[]
for sc,key,src in [('十年','日','L'),('近四年','分','Q')]:
 signals=tx[(tx.区间==sc)&(tx.方案==src)&(tx.动作=='卖')&(tx.成本==1)].日期.map(lambda dt:D[D.get_loc(dt)-1])
 pool=fore[(fore.模型==key)&fore.日期.isin(signals)&fore.实际.notna()]
 for title,h in pool.groupby('目标'):
  selling.append([sc,src,title,len(h),h.实际.mean(),h.概率.mean(),((h.概率-h.实际)**2).mean(),((h.训练基率-h.实际)**2).mean(),auc(h.实际,h.概率) if h.实际.nunique()==2 else None])
frame(selling,'区间 方案 目标 数量 真实率 预测率 Brier 基准Brier AUC').to_csv('卖点预测.csv',index=False)

````
