# R14 · 动态卖量和追补

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

比较减仓强度与追补，删除单笔和双笔高影响事件来检验股数优势的集中度。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 62行 × 10列

```text

牧原股份   /   14     动态减仓与追补

十年动态减仓多 7,103 股，同时删除两笔影响最大的卖出后少 3,466 股。

分钟窗口 QV 比 Q 少 140 股，QX 少 580 股。六项检验均未通过，保留 Q 作为研究对照。

十年    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

H | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 69401 | 373994.4249845 | 78056.27482028466 | 0 | 0 | 0

L | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0 | 10

LF | 3988988.6775015 | 8.972471693753748 | -0.5955193919992634 | 92227 | 3860.007501499728 | 92316.33134694514 | 52 | 0 | 10

LV | 4635608.983733498 | 10.58902245933375 | -0.5783310077985746 | 107203 | 3367.353733498603 | 107280.9299637468 | 52 | 0 | 10

LC | 3964107.8040865 | 8.910269510216251 | -0.6180442681127813 | 91737 | 152.0340865002945 | 91740.51849309188 | 61 | 0 | 1

LX | 4043615.597427 | 9.1090389935675 | -0.6019489868437315 | 93486 | 4085.537427000003 | 93580.55073887989 | 60 | 0 | 3

分钟    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

H | 316161.54985 | -0.2095961253750001 | -0.6229025930582195 | 6300 | 35370.54984999997 | 7093.595464437962 | 0 | 0 | 0

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 8160 | 3416.637219999946 | 8236.657779223693 | 30 | 0 | 6

AM | 382460.26206 | -0.04384934485 | -0.5629768738396195 | 8500 | 3615.262059999979 | 8581.11424859771 | 29 | 0 | 6

Q | 405067.8852399999 | 0.0126697130999997 | -0.5642659729755625 | 9060 | 1263.685239999904 | 9088.352821180164 | 27 | 0 | 4

QF | 368289.1147399999 | -0.0792772131500001 | -0.5925187365402084 | 8180 | 3706.514739999941 | 8263.16164998878 | 27 | 0 | 4

QV | 401008.0870500001 | 0.0025202176250003 | -0.5708576992626907 | 8920 | 3443.687050000066 | 8997.26468588737 | 27 | 0 | 4

QC | 360916.5165299999 | -0.0977087086750002 | -0.6232846379377348 | 8040 | 2573.716529999918 | 8097.745490913168 | 31 | 0 | 0

QX | 378856.0141199999 | -0.0528599647000003 | -0.5929220671279639 | 8480 | 902.414119999914 | 8500.247119587164 | 30 | 0 | 0

主期    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

H | 444223.0395200001 | 0.1105575988 | -0.360215115377803 | 8200 | 29467.03952000002 | 8782.58282957691 | 0 | 0 | 0

L | 405252.88821 | 0.0131322205249999 | -0.3518921663913141 | 8000 | 612.8882100000046 | 8012.117204626335 | 16 | 0 | 4

AM | 399809.80388 | -0.0004754903 | -0.3518921663913141 | 7900 | 227.8038799999631 | 7904.503833135626 | 16 | 0 | 5

Q | 431958.41238 | 0.07989603095 | -0.3518921663913141 | 8500 | 2028.412379999994 | 8540.103052194543 | 14 | 0 | 3

QF | 439333.21736 | 0.0983330434 | -0.3574932764684738 | 8600 | 4345.217360000039 | 8685.907816528272 | 14 | 0 | 3

QV | 448170.6696 | 0.1204266739999999 | -0.3524104973513986 | 8800 | 3066.669600000023 | 8860.630083036775 | 14 | 0 | 3

QC | 423492.6964100001 | 0.0587317410250003 | -0.3835020117459601 | 8300 | 3678.696410000091 | 8372.730257216293 | 15 | 0 | 0

QX | 445613.7642600001 | 0.1140344106500002 | -0.3524104973513986 | 8800 | 509.7642600000545 | 8810.078376037962 | 15 | 0 | 0

今年    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 等待涨十

H | 355556.4162100001 | -0.1111089594749998 | -0.3618009134870341 | 7900 | 3453.416210000028 | 7977.482975319723 | 0 | 0 | 0

L | 362687.20527 | -0.0932819868249998 | -0.3664074274756056 | 8100 | 1670.205270000064 | 8137.473755216514 | 4 | 0 | 1

AM | 382084.0921300001 | -0.0447897696749998 | -0.3317961495867456 | 8500 | 3239.092130000063 | 8572.67426811757 | 4 | 0 | 0

Q | 375463.10419 | -0.0613422395249998 | -0.3434635275080355 | 8400 | 1075.104190000042 | 8424.12170047117 | 3 | 0 | 0

QF | 367332.1302500001 | -0.0816696743749998 | -0.3502707460387965 | 8200 | 1858.130250000075 | 8241.690155934486 | 3 | 0 | 0

QV | 373168.9699900001 | -0.0670775750249997 | -0.3434635275080355 | 8300 | 3237.969990000071 | 8372.649091092664 | 3 | 0 | 0

QC | 375463.10419 | -0.0613422395249998 | -0.3434635275080355 | 8400 | 1075.104190000042 | 8424.12170047117 | 3 | 0 | 0

QX | 373168.9699900001 | -0.0670775750249997 | -0.3434635275080355 | 8300 | 3237.969990000071 | 8372.649091092664 | 3 | 0 | 0

```

### 方法 · 12行 × 1列

```text

牧原股份 002714  第十四轮  |  卖前少卖、卖后追补与期末股数

结论  保留原 Q 为研究对照，所有新规则均未通过晋级要求。日线 LV 比 L 增加 7,103 股和约 30.70 万元，但回撤扩大 0.31 个百分点。每次只删一笔，52 次的权益差都为正。事后同时删除影响最大的 2017-07-18 和 2025-08-01，差额反转为少 3,466 股、少约 14.83 万元。此压力测试说明集中度，不能据此挑选交易日。

分钟  QV 在 2023—25 独立重启多 300 股，2026 年重启少 100 股，全分钟窗口少 140 股。QX 将未接回时收盘涨十的轮数从 4 降至 0，期末却少 580 股。即使只允许在 Q 实际卖日交易，QX 仍比 Q 少约 2.56 万元。2022-03-24 同一卖前账户，等到 4 月 15 日接回可增 100 股，提前于 3 月 31 日追补则少 100 股。逐笔表按各自接回日比较相对持有的差异。

分布  日线全部候选观察日中，主升后回调达 3% 为 436/713，其余为 1069/1694。实际成熟 L 卖点为 1/4 对 36/47。五分钟 Q 成熟卖点里 0 票达标 14/16，1 票为 4/9，3 票为 1/1，2 和 4 票没有样本。卖点极少，连续观察重叠，不能按独立事件解释。信号表须有后续20次开盘，末端不足的交易仍在账户和成交表。

突破  十年放量强收后连续五收盘守住突破前高 67/110，放量弱收 17/46。五分钟区间放量强收且有尾盘确认 18/42，强收未确认 16/22。样本重叠、时段不同，这种确认缺少增量证据。突破表分组逐日记录，不推断交易者身份。五日收益从次开至第5收盘。

数据  十年日线2016-12-19至2026-12-17，早期仅预热。分钟2020-09-01至2026-12-10共73008根，来源、早期极值差异与拼接说明见 input/data_notes.md。主期2023—25，近四年从2023年首日至分钟末，今年从2026年首日到分钟末，七月底从2026-07-31到分钟末。各起点独立40万元，数字年份独立重启。沿用旧归档，行业字段不入本轮模型。

基准  前缀L取原影子账户趋势破坏或ATR保护的减仓时点，Q再取消第十一轮满足连续量价保护的信号。两者均卖至约半仓，跌3%次开全补。AM是独立基准，用当日半恢复时间≤15分钟保护，按信号日ATR比例限1.5%至6%回补。所有回调相对复权卖出开盘，订单以原价模拟。按收盘触发，次开成交。统一最迟第20次开盘接回，受限顺延，等待中不重复减仓，买回当日不再卖。

交易  以股数和现金合计盯市，回撤为收盘权益最大回撤。佣金万2.5最低5元、单边滑点万2，卖税2023-08-28前千1以后万5，成本2仅翻倍佣金滑点。整手、10%限价近似、除权日税前分红，未计过户费、红利税、排队、盘口冲击。负贡献为各轮相对不卖的负差额之和。净增股扣除同期不卖的持股及相同余额和分红可买的整手，净增合计未折算后续送转。等待涨十指尚未全补期间有收盘较卖价上涨10%，与极端标签和误卖不同。误卖沿用20个收盘先涨5%，成熟按可评价笔数。未完仍持现金，应结合等值股看。

四票  收盘高于20均且20均高于60均、20均较五日前上升为主升。20日涨额大于两倍ATR20为加速。近10日最近一次20日收盘新高的成交量达到此前20日中位数1.5倍、收在上三分之一且始终守住前高为突破，Q版另要求当日末小时按同时段相对量加权的阳阴线量差正且收盘高于五分钟典型价加权均价。短强在L用五日涨且收于五均之上，Q用三日尾小时均收益正且超过首小时。不可用的新增条件按未满足。

方案  H持有并留存红利现金。F固定减约30%。V按0至4票减50%、30%、20%、10%、0%。X按V并在计划减仓比例乘卖后累计涨幅达到2%时次开补齐，C仅对半仓使用这一追补。门槛不保证净值损失上限。L前缀使用日线票，Q前缀使用分钟票。所有账户从头独立运行，数字年份至年末。等值股为总权益除末收，含现金无取整，不代表实有股数。同一终点等值股与收益完全同向。

口径  首触为卖出开盘起20个收盘先触±3%，回调是相对卖出开盘的最大收盘跌幅，达标指至少3%，极端为达标前曾涨10%。分钟首触用五分钟收盘。P25至P75为回调分位数。锁日只准在原型实际卖出日卖出。单删与双删均移除卖单，保留原影子信号序列。逐笔沿用基准卖前股数现金，各笔互不接续。检验以配对日收益差计基点，60日循环块5000次，双侧中心化p，六项Holm调整，区间为未调整95%区间。

复现  按 requirements.txt 安装，OPENBLAS_NUM_THREADS=1 python run14.py，再 python export14.py。plan14.txt 记录运行前方案，hash14 校验。锁日、逐笔、单删、双删为事后诊断。历史已多轮使用，全为开发回放。数据沿用存档，未逐笔独立核对交易所行情。无实盘接入。原型等值股数、日线和五分钟区间需分别比较。

```

### 账户 · 245行 × 18列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 成熟 | 误卖 | 亏损 | 净增合计 | 负贡献 | 等待涨十

十年 | H | 1 | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 69401 | 373994.4249845 | 78056.27482028466 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0 | 51 | 23 | 12 | 12050 | -1509973.11062 | 10

十年 | L | 2 | 4226256.8402505 | 9.56564210062625 | -0.5802113451092336 | 0.8891554698556038 | 97769 | 1658.350250500487 | 97807.37885328628 | 52 | 0 | 51 | 23 | 12 | 10390 | -1498452.176839999 | 10

十年 | LF | 1 | 3988988.6775015 | 8.972471693753748 | -0.5955193919992634 | 0.9324149559880208 | 92227 | 3860.007501499728 | 92316.33134694514 | 52 | 0 | 51 | 23 | 12 | 7050 | -826705.51272 | 10

十年 | LF | 2 | 3929917.1613295 | 8.82479290332375 | -0.5967969591236448 | 0.9324143259660012 | 90911 | 1652.851329499856 | 90949.25159290672 | 52 | 0 | 51 | 23 | 12 | 6050 | -827099.3203600002 | 10

十年 | LV | 1 | 4635608.983733498 | 10.58902245933375 | -0.5783310077985746 | 0.9058597751222636 | 107203 | 3367.353733498603 | 107280.9299637468 | 52 | 0 | 51 | 23 | 12 | 16700 | -1057206.536300001 | 10

十年 | LV | 2 | 4540425.690643 | 10.3510642266075 | -0.5800937159786814 | 0.9060079575319192 | 105014 | 2770.750642999541 | 105078.1229031011 | 52 | 0 | 51 | 23 | 12 | 15570 | -1056938.865810001 | 10

```

### 分组 · 33行 × 11列

```text

区间 | 范围 | 特征 | 值 | 样本 | 先涨 | 达标 | 极端 | P25 | P50 | P75

十年 | 所有 | 主升 | 0 | 1694 | 838 | 1069 | 379 | 0.0149175562610288 | 0.0465285412262155 | 0.0922862043990557

十年 | 所有 | 主升 | 1 | 713 | 377 | 436 | 191 | 0.0129282482223658 | 0.0467374125084668 | 0.0949152542372882

```

### 逐笔 · 80行 × 15列

```text

区间 | 卖日 | 票数 | 原补日 | 原因 | 原增益 | 原增股 | V补日 | V原因 | V增益 | V增股 | X补日 | X原因 | X增益 | X增股

十年 | 2016-12-20 | 0 | 2016-12-27 | 回调 | 6750.963900000002 | 300 | 2016-12-27 | 回调 | 6750.963900000002 | 300 | 2016-12-27 | 回调 | 6750.963900000002 | 300

十年 | 2017-02-16 | 0 | 2017-03-16 | 到期 | -22456.97160000002 | -800 | 2017-03-16 | 到期 | -22456.97160000002 | -800 | 2017-02-21 | 敞口 | -10421.61745000002 | -400

```

### 单删 · 80行 × 8列

```text

区间 | 删除日 | 原型市值 | 原型股数 | 动态市值 | 动态股数 | 差额 | 股差

十年 | 2016-12-20 | 4251714.610056 | 98388 | 4560206.076663001 | 105494 | 308491.4666070007 | 7106

十年 | 2017-02-16 | 4563337.596870502 | 105569 | 4894505.804552501 | 113265 | 331168.2076819995 | 7696

```

### 双删 · 3行 × 19列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 卖出 | 未完 | 成熟 | 误卖 | 亏损 | 净增合计 | 负贡献 | 等待涨十 | 删除日

双删 | L | 1 | 5065393.9739055 | 11.66348493476375 | -0.5662494708877286 | 0.8965854745116661 | 117219 | 360.983905499801 | 117227.3541750868 | 50 | 0 | 49 | 21 | 10 | 23040 | -1156575.48984 | 8 | 2017-07-18,2025-08-01

双删 | LV | 1 | 4917118.2576285 | 11.29279564407125 | -0.5783662659278099 | 0.908667003610438 | 113753 | 1851.127628499642 | 113795.8402598588 | 50 | 0 | 49 | 21 | 10 | 21050 | -901327.43946 | 8 | 2017-07-18,2025-08-01

```

### 锁日 · 9行 × 6列

```text

区间 | 方案 | 锁日权益 | 锁日实股 | 自由权益 | 自由实股

十年 | L | 4328642.847879999 | 100100 | 4328642.847879999 | 100100

十年 | LV | 4635608.983733498 | 107203 | 4635608.983733498 | 107203

```

### 检验 · 7行 × 7列

```text

比较 | 日数 | 日差bp | 下界 | 上界 | p | Holm

分钟QX-Q | 1521 | -0.3693086088076404 | -1.119477954876659 | 0.3563956338923434 | 0.3179364127174565 | 1

十年LV-L | 2428 | 0.3277467332975965 | -0.2684828161350166 | 1.102236511350352 | 0.3489302139572086 | 1

```

### 突破 · 467行 × 9列

```text

原型 | 日期 | 分类 | 量比 | 守住 | 首触 | 回调 | 极端 | 五日收益

L | 2017-01-24 | 放量强收 | 1.758302755631321 | False | 先涨 | 0.0191188694929341 | False | -0.0037406483790524

L | 2017-02-13 | 放量强收 | 1.663980061963394 | False | 先涨 | 0.0159509202453986 | False | 0.0323108384458077

```

### 成交 · 7706行 × 12列

```text

区间 | 方案 | 成本 | 日期 | 时刻 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用 | 规则

十年 | H | 1 | 2016-12-19 | 开盘 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | L | 1 | 2016-12-19 | 开盘 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

```

### 往返 · 3733行 × 15列

```text

区间 | 方案 | 成本 | 卖日 | 规则 | 卖股 | 首接 | 末日 | 原因 | 等待 | 最大上涨 | 增益 | 净增股 | 等值增股 | 相对增益

十年 | L | 1 | 2016-12-20 | L | 8100 | 2016-12-27 | 2016-12-27 | 回调 | 5 | 0 | 6750.963900000002 | 300 | 285.8155757832346 | 0.0169467754907034

十年 | L | 1 | 2017-02-16 | L | 8300 | 2017-03-16 | 2017-03-16 | 到期 | 20 | 0.1124531445231151 | -22456.97160000002 | -800 | -842.0311811023629 | -0.0565250039623934

```

### 信号 · 3908行 × 14列

```text

原型 | 信号日 | 卖日 | 主升 | 加速 | 突破 | 短强 | 票数 | 计划减仓 | 首触 | 回调 | 极端 | 分钟首触 | 卖点

L | 2016-12-19 | 2016-12-20 | 0 | 0 | 0 | 0 | 0 | 0.5 | 先跌 | 0.070204081632653 | False |  | True

L | 2016-12-20 | 2016-12-21 | 0 | 0 | 0 | 0 | 0 | 0.5 | 先跌 | 0.0480568324279148 | False |  | False

```

## 来源与复核

原研究包 `Muyuan_R14.zip` SHA256 `0ab574ce3f98b69cc53af9b70ea0f400b352df9ad1fb1b0ba52e68839c50be48`

原表 `Muyuan_R14.xlsx` SHA256 `8544fdd8f600106a88e44312b234d66899dacbd0badb120ac099cae41bd6b2cc`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README14.txt

````text
牧原股份 002714  第十四轮  |  卖前少卖、卖后追补与期末股数
结论  保留原 Q 为研究对照，所有新规则均未通过晋级要求。日线 LV 比 L 增加 7,103 股和约 30.70 万元，但回撤扩大 0.31 个百分点。每次只删一笔，52 次的权益差都为正。事后同时删除影响最大的 2017-07-18 和 2025-08-01，差额反转为少 3,466 股、少约 14.83 万元。此压力测试说明集中度，不能据此挑选交易日。
分钟  QV 在 2023—25 独立重启多 300 股，2026 年重启少 100 股，全分钟窗口少 140 股。QX 将未接回时收盘涨十的轮数从 4 降至 0，期末却少 580 股。即使只允许在 Q 实际卖日交易，QX 仍比 Q 少约 2.56 万元。2022-03-24 同一卖前账户，等到 4 月 15 日接回可增 100 股，提前于 3 月 31 日追补则少 100 股。逐笔表按各自接回日比较相对持有的差异。
分布  日线全部候选观察日中，主升后回调达 3% 为 436/713，其余为 1069/1694。实际成熟 L 卖点为 1/4 对 36/47。五分钟 Q 成熟卖点里 0 票达标 14/16，1 票为 4/9，3 票为 1/1，2 和 4 票没有样本。卖点极少，连续观察重叠，不能按独立事件解释。信号表须有后续20次开盘，末端不足的交易仍在账户和成交表。
突破  十年放量强收后连续五收盘守住突破前高 67/110，放量弱收 17/46。五分钟区间放量强收且有尾盘确认 18/42，强收未确认 16/22。样本重叠、时段不同，这种确认缺少增量证据。突破表分组逐日记录，不推断交易者身份。五日收益从次开至第5收盘。
数据  十年日线2016-12-19至2026-12-17，早期仅预热。分钟2020-09-01至2026-12-10共73008根，来源、早期极值差异与拼接说明见 input/data_notes.md。主期2023—25，近四年从2023年首日至分钟末，今年从2026年首日到分钟末，七月底从2026-07-31到分钟末。各起点独立40万元，数字年份独立重启。沿用旧归档，行业字段不入本轮模型。
基准  前缀L取原影子账户趋势破坏或ATR保护的减仓时点，Q再取消第十一轮满足连续量价保护的信号。两者均卖至约半仓，跌3%次开全补。AM是独立基准，用当日半恢复时间≤15分钟保护，按信号日ATR比例限1.5%至6%回补。所有回调相对复权卖出开盘，订单以原价模拟。按收盘触发，次开成交。统一最迟第20次开盘接回，受限顺延，等待中不重复减仓，买回当日不再卖。
交易  以股数和现金合计盯市，回撤为收盘权益最大回撤。佣金万2.5最低5元、单边滑点万2，卖税2023-08-28前千1以后万5，成本2仅翻倍佣金滑点。整手、10%限价近似、除权日税前分红，未计过户费、红利税、排队、盘口冲击。负贡献为各轮相对不卖的负差额之和。净增股扣除同期不卖的持股及相同余额和分红可买的整手，净增合计未折算后续送转。等待涨十指尚未全补期间有收盘较卖价上涨10%，与极端标签和误卖不同。误卖沿用20个收盘先涨5%，成熟按可评价笔数。未完仍持现金，应结合等值股看。
四票  收盘高于20均且20均高于60均、20均较五日前上升为主升。20日涨额大于两倍ATR20为加速。近10日最近一次20日收盘新高的成交量达到此前20日中位数1.5倍、收在上三分之一且始终守住前高为突破，Q版另要求当日末小时按同时段相对量加权的阳阴线量差正且收盘高于五分钟典型价加权均价。短强在L用五日涨且收于五均之上，Q用三日尾小时均收益正且超过首小时。不可用的新增条件按未满足。
方案  H持有并留存红利现金。F固定减约30%。V按0至4票减50%、30%、20%、10%、0%。X按V并在计划减仓比例乘卖后累计涨幅达到2%时次开补齐，C仅对半仓使用这一追补。门槛不保证净值损失上限。L前缀使用日线票，Q前缀使用分钟票。所有账户从头独立运行，数字年份至年末。等值股为总权益除末收，含现金无取整，不代表实有股数。同一终点等值股与收益完全同向。
口径  首触为卖出开盘起20个收盘先触±3%，回调是相对卖出开盘的最大收盘跌幅，达标指至少3%，极端为达标前曾涨10%。分钟首触用五分钟收盘。P25至P75为回调分位数。锁日只准在原型实际卖出日卖出。单删与双删均移除卖单，保留原影子信号序列。逐笔沿用基准卖前股数现金，各笔互不接续。检验以配对日收益差计基点，60日循环块5000次，双侧中心化p，六项Holm调整，区间为未调整95%区间。
复现  按 requirements.txt 安装，OPENBLAS_NUM_THREADS=1 python run14.py，再 python export14.py。plan14.txt 记录运行前方案，hash14 校验。锁日、逐笔、单删、双删为事后诊断。历史已多轮使用，全为开发回放。数据沿用存档，未逐笔独立核对交易所行情。无实盘接入。原型等值股数、日线和五分钟区间需分别比较。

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

### plan14.txt

````text
第十四轮，单股反复开发，无独立盲样本。不优化阈值。承接第13轮L、AM、Q及账户假设。
1 主升代理为收盘高于20均且20均高于60均、20均高于5日前，另计20日涨幅超2ATR。2 近10日出现20日收盘新高且当日量比≥1.5、收在振幅上1/3且至今未跌破该次突破前高（只取最近一次新高）。分钟版强收再要求尾一小时量差正且收盘高于日内近似VWAP。独立统计所有突破后5收盘守住前高和20收盘先触方向。3 第四票日线用5日涨且收于5日线上，分钟用近3天尾盘收益均值正且跑赢首小时。分组统计卖出开盘后20个收盘低接3%概率与深度，先触±3%，触及前上涨10%。4 按四项票数0至4分别卖50/30/20/10/0%，V，其余沿用3%接回。F固定30%对照。5 X在V上加空缺比例（计划卖出比例）乘卖后涨幅≥2%时次开全补，C单用此保护，均执行20日上限。6 40万股数、现金等值股、净值、最大回撤、两倍佣滑、逐年重启、排除2025-08-01减仓。主检验十年LV/L、LX/L，完整分钟QV/Q、QX/Q、QX/AM、QX/L，配对日收益差60日循环块5000次双侧Holm 5%。晋级须同时增实股和净值、回撤不恶化、显著优于原型，分期不可依赖单笔。7月末与2026年仅作已知案例。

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

### export14.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R14.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份   /   14     动态减仓与追补',nav)
line(1,'十年动态减仓多 7,103 股，同时删除两笔影响最大的卖出后少 3,466 股。')
line(2,'分钟窗口 QV 比 Q 少 140 股，QX 少 580 股。六项检验均未通过，保留 Q 作为研究对照。')
a=pd.read_csv('账户.csv')
for k,sc in enumerate(['十年','分钟','主期','今年','七月底']):
 j=4+k*12;line(j,sc+'    /    初始 40 万元    ·    基础成本',teal)
 cols='方案 期末 收益 回撤 实股 现金 等值股 卖出 未完 等待涨十'.split();s.write_row(j+1,0,cols,teal)
 u=a[(a.成本==1)&(a.区间==sc)&a.方案.isin(['L','AM','Q','H','QF','QV','QC','QX'] if k else ['L','H','LF','LV','LC','LX'])]
 for i,row in enumerate(u[cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in (2,3) else num if x in (1,5,6) else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('方法');sh.set_column(0,0,125)
for i,t in enumerate(open('README14.txt').read().splitlines()):
 sh.set_row(i,145 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '账户 分组 逐笔 单删 双删 锁日 检验 突破 成交 往返 信号'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 五日收益 P25 P50 P75 计划减仓 均仓 相对增益 最大上涨 回调 低接前最大上涨 分钟收盘深度 分钟最低深度 到期涨价比例 次开平均涨幅 真实率 预测率 概率 训练基率'.split() else num if a[c].dtype.kind=='f' and name not in ['检验','评分','卖点预测'] else None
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

### run14.py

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
def plan(i,k,size=.5):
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
  elif k in ['L','AM','X']:
   frac=float(r0<=1-(atrpct[i-1] if k=='AM' else .03))
   if k=='X' and (r0-1)*size>=.02:frac=1.;why='敞口'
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
def execute(i,k,q,cash,m,z,log=None,size=.5):
 p=op[i];eq=cash+q*p;goal=int(eq*(1-size)/(100*p))*100;qty=max(0,(q-goal)//100)*100
 if not qty or p<=round(ref[i]*.9,2):return None
 h=q;hc=cash;fee=fees(i,p,-qty,m);pot=qty*p-fee;cash+=pot;q-=qty
 if log is not None:log.append([D[i],'开盘','卖',p,-qty,q,cash,fee,k])
 fills=plan(i,k,size);a=0;spent=0.;firstbuy=None;hi=0;filled=False;why='未完'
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
assert hashlib.sha256(open('plan14.txt','rb').read()).hexdigest()==open('hash14').read().split()[0]
prior=C.shift().rolling(20).max()
bo=C>prior
u=(C>M)&(M>slow)&(M>M.shift(5))
push=(C-C.shift(20)>2*atr)
closehi=(C-L)*3>=(H-L)*2
power=(vol>=1.5)&closehi
micro=(f.尾盘量差>0)&(C>vw.reindex(D)*d.factor)
def votes(shorter):
 ok=power&micro if shorter else power
 held=np.zeros(n,bool);lastb=-100
 for i in range(n):
  if bo.iloc[i]:lastb=i
  if i-lastb<10 and ok.iloc[lastb] and cp[lastb:i+1].min()>=prior.iloc[lastb]:held[i]=True
 return pd.DataFrame(dict(主升=u,加速=push,突破=held,短强=flags['尾强信号'] if shorter else (C>C.shift(5))&(C>ma5))).astype(int)
vs={'L':votes(False),'Q':votes(True)}
scores={k:v.sum(axis=1).values for k,v in vs.items()}
sizes=[.5,.3,.2,.1,0.]
brs=[];diagn=[]
for src,st,en in [('L',long,last),('Q',short,end)]:
 for t in range(D.get_loc(st),D.get_loc(en)-20):
  x=df.loc[t]
  if bo.iloc[t]:
   group='普通量' if vol.iloc[t]<1.5 else '放量弱收' if not closehi.iloc[t] else '强收未确认' if src=='Q' and not micro.iloc[t] else '放量强收'
   brs.append([src,D[t],group,vol.iloc[t],min(cp[t+1:t+6])>=prior.iloc[t],x.首触,x.回调,x.极端,cp[t+5]/O[t+1]-1])
  diagn.append([src,D[t],D[t+1],*vs[src].iloc[t],scores[src][t],sizes[scores[src][t]],x.首触,x.回调,x.极端,x.分钟首触])
class Book(list):
 def __init__(self):self.path=[]
scens=[('十年',long,last),('分钟',short,end),('主期','2023-01-03','2025-12-31'),('近四年','2023-01-03',end),('今年',D[D.searchsorted('2026')],end),('七月底',jul,end)]+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]
raw={};paired=[]
def sim(sc,nm,a,z,ss,m):
 book=Book();q=0;cash=400000.;t=a;cycles=[];src=nm[0];mode=nm[1:] or 'L'
 if nm=='AM':mode='AM'
 while t<=z:
  if t>a:cash+=q*div[t];q=round(q*split[t])
  if t==a:
   x=lots(t,op[t],m,cash);fee=fees(t,op[t],x,m);cash-=x*op[t]+fee;q+=x;book.append([D[t],'开盘','起始',op[t],x,q,cash,fee,''])
  elif t in ss:
   size=sizes[scores[src][t-1]] if mode in ['V','X'] else .3 if mode=='F' else .5
   k='AM' if nm=='AM' else 'X' if mode in ['C','X'] else 'L'
   v0=execute(t,k,q,cash,m,z,book,size) if size else None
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
scens+=[('剔除十年',long,last),('剔除分钟',short,end)]
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en);has=st>=short and en<=end
 sh,tr=replay(st,en,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
 if sc.startswith('剔除'):cand.discard(D.get_loc('2025-08-01'))
 sim(sc,'H',a,z,set(),1)
 for src in (['L','AM','Q'] if has else ['L']):
  ss={i for i in cand if not (src=='AM' and fastfix.iloc[i-1] or src=='Q' and strong.iloc[i-1])}
  for suf in ([''] if src=='AM' else ['','F','V','C','X']):
   for m in ([1] if sc.isdigit() else [1,2]):sim(sc,src+suf,a,z,ss,m)
acc=frame(summary,'区间 方案 成本 期末 收益 回撤 均仓 实股 现金 等值股 卖出 未完 成熟 误卖 亏损 净增合计 负贡献 等待涨十')
tx=frame(trades,'区间 方案 成本 日期 时刻 动作 价格 变动 持仓 现金 费用 规则')
rr=frame(rounds,'区间 方案 成本 卖日 规则 卖股 首接 末日 原因 等待 最大上涨 增益 净增股 等值增股 相对增益')
for sc,k,am in [('十年','L',4328642.84788),('分钟','L',367107.83722),('分钟','AM',382460.26206),('分钟','Q',405067.88524),('七月底','Q',468671.8802)]:assert abs(hist[sc,k].权益.iloc[-1]-am)<.01,(sc,k,hist[sc,k].权益.iloc[-1])
for sc,k,vv in [('十年','LV','L'),('十年','LX','L'),('分钟','QV','Q'),('分钟','QX','Q'),('分钟','QX','AM'),('分钟','QX','L')]:
 def ret(key):
  w=np.r_[400000,hist[sc,key].权益];return w[1:]/w[:-1]-1
 test(sc+k+'-'+vv,ret(k)-ret(vv))
checks=frame(checks,'比较 日数 日差bp 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*np.arange(6,0,-1)).cummax().clip(upper=1)
events14=frame(diagn,'原型 信号日 卖日 主升 加速 突破 短强 票数 计划减仓 首触 回调 极端 分钟首触')
breaks=frame(brs,'原型 日期 分类 量比 守住 首触 回调 极端 五日收益')
events14['卖点']=False
stats=[]
for src,sc in [('L','十年'),('Q','分钟')]:
 chosen=rr.query('区间==@sc and 方案==@src and 成本==1').卖日
 events14.loc[(events14.原型==src)&events14.卖日.isin(chosen),'卖点']=True
 h=events14.query('原型==@src')
 for nm,sub in [('所有',h),('卖点',h[h.卖点])]:
  for col in ['主升','票数','突破']:
   for k,grp in sub.groupby(col):
    stats.append([sc,nm,col,k,len(grp),sum(grp.首触=='先涨'),sum(grp.回调>=.03),grp.极端.sum(),*grp.回调.quantile([.25,.5,.75])])
stat=frame(stats,'区间 范围 特征 值 样本 先涨 达标 极端 P25 P50 P75')
for (sc,nm),pp in hist.items():
 assert (pp.现金>=-.01).all() and np.allclose(pp.权益,pp.股数*d.close.loc[pp.index]+pp.现金)
assert (tx.变动%100==0).all()
for name,obj in zip('账户 往返 成交 检验 分组 突破 信号 持仓'.split(),[acc,rr,tx,checks,stat,breaks,events14,pd.concat(hist,names=['区间','方案']).reset_index()]):obj.to_csv(name+'.csv',index=False)
print(checks)
print(acc.query("区间 in ['十年','分钟','七月底'] and 成本==1").round(4).to_string(index=False))
# Post hoc path audit, no rule selection
aud=[];solo=[];cases=[]
for sc,src,a,z in [('十年','L',D.get_loc(long),D.get_loc(last)),('分钟','Q',D.get_loc(short),D.get_loc(end))]:
 tr=replay(D[a],D[z],'B')[1]
 ss={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日'] if src=='L' or not strong.iloc[D.get_loc(t)-1]}
 mask=tx.区间.eq(sc)&tx.成本.eq(1)&tx.方案.eq(src)&tx.动作.eq('卖')
 entries=set(D.get_indexer(tx[mask].日期))
 for i in sorted(entries):
  out=[]
  for key in [src,src+'V']:
   sim('单删',key,a,z,ss-{i},1)
   out.extend([summary[-1][3],summary[-1][7]])
  aud.append([sc,D[i],*out,out[2]-out[0],out[3]-out[1]])
  r1=tx[mask & tx.日期.eq(D[i])].iloc[0]
  cash=r1.现金+r1.费用+r1.变动*op[i];q=r1.持仓-r1.变动
  comp=[]
  for mode in ['', 'V','X']:
   size=sizes[scores[src][i-1]] if mode else .5
   out=execute(i,'X' if mode=='X' else 'L',q,cash,1,z,None,size)[-1]
   comp.extend([out[4],out[5],out[8],out[9]])
  solo.append([sc,D[i],scores[src][i-1],*comp])
 for k in [src,src+'V',src+'X',src+'C']:
  sim('锁日',k,a,z,entries,1)
  cases.append([sc,k,summary[-1][3],summary[-1][7],hist[sc,k].权益.iloc[-1],hist[sc,k].股数.iloc[-1]])
frame(aud,'区间 删除日 原型市值 原型股数 动态市值 动态股数 差额 股差').to_csv('单删.csv',index=False)
solo=frame(solo,'区间 卖日 票数 原补日 原因 原增益 原增股 V补日 V原因 V增益 V增股 X补日 X原因 X增益 X增股')
solo.to_csv('逐笔.csv',index=False)
frame(cases,'区间 方案 锁日权益 锁日实股 自由权益 自由实股').to_csv('锁日.csv',index=False)
for i in range(di[0],di[-1]-21,23):
 for size in sizes[:-1]:
  full=plan(i,'X',size);origN=n
  for inc in [1,4,15]:
   n=i+inc;plan.cache_clear();assert plan(i,'X',size)==[row for row in full if row[0]<n]
  n=origN;plan.cache_clear()
# Joint omission of two most influential daily entries, after inspection
omit=frame(aud,'区间 删除日 原型市值 原型股数 动态市值 动态股数 差额 股差').query("区间=='十年'").nsmallest(2,'差额').删除日.tolist()
tr=replay(long,last,'B')[1];ss=set(D.get_indexer(tr.loc[tr.变动<0,'成交日']))-set(D.get_indexer(omit))
for k in ['L','LV']:sim('双删',k,D.get_loc(long),D.get_loc(last),ss,1)
pd.DataFrame(summary[-2:],columns=acc.columns).assign(删除日=','.join(omit)).to_csv('双删.csv',index=False)

````
