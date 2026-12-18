# R05 · 底仓与卖后接回

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

将错误卖出转成少买回多少股，考察底仓比例及回调等待成本，区分现金与实际股数。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 七月案例 · 32行 × 13列

```text

场景 | 成本 | 模型 | 期末 | 收益 | 最大回撤 | 平均仓位 | 卖出 | 完成 | 净增轮次 | 实股 | 现金 | 等值股

2026-07-31 | 1 | H | 442762.99 | 0.106907475 | -0.0955439906672139 | 0.9952987388492832 | 0 | 0 | 0 | 10200 | 2020.989999999991 | 10246.77134922472

2026-07-31 | 1 | H+ | 442762.99 | 0.106907475 | -0.0955439906672139 | 0.9952987388492832 | 0 | 0 | 0 | 10200 | 2020.989999999991 | 10246.77134922472

2026-07-31 | 1 | B | 438565.72445 | 0.0964143111249999 | -0.108797085863891 | 0.9139982971526094 | 2 | 2 | 1 | 10100 | 2144.724450000009 | 10149.63490974311

2026-07-31 | 1 | U | 441608.1493500001 | 0.1040203733750002 | -0.1090147125848131 | 0.9671758021141088 | 2 | 2 | 1 | 10200 | 866.1493500000506 | 10220.04511339968

2026-07-31 | 1 | L | 454391.8802 | 0.1359797005 | -0.0818344468404925 | 0.9048360973733334 | 2 | 2 | 2 | 10500 | 686.880199999985 | 10515.89632492479

2026-07-31 | 1 | K | 437495.36535 | 0.0937384133750001 | -0.1090147125848131 | 0.8976196095498485 | 2 | 1 | 0 | 5000 | 221445.36535 | 10124.86381277482

2026-07-31 | 1 | G | 436002.22785 | 0.0900055696250001 | -0.1090147125848131 | 0.9768679494877108 | 1 | 1 | 0 | 10000 | 3902.227850000025 | 10090.3084436473

```

### 口径 · 16行 × 1列

```text

说明

牧原股份 002714  |  第五轮  |  卖出后能否增加股数

解压后按 requirements.txt 准备环境，运行 python study.py 再运行 python export.py。使用第四轮归档数据，日线至2026年12月17日，五分钟至12月10日。原始说明见 input/data_notes.md，上一轮规则见plan.txt，首算前设计见design.txt。

H不卖，H+用分红再投，B第四轮底仓，U跌3%或涨3%先到先买，L只等跌3%，K只等涨3%。三者最晚第20次开盘接回。G日线筛选，M五分钟增强筛选，放行后均执行U。涨跌按卖出开盘至当日及后续收盘的复权变化。次日成交存在跳空。

十年从2016-12-19起，日线从2019-01-02起，止于12月17日。六年从2020-09-01起，分钟从2023-01-03起，止于12月10日。G在2019年前、M在2023年前仅持有。7月五个重启日期止于12月17日，12月10日后无新增候选卖出，M后续不填数据。主期检验只至2025年底。

统一使用第四轮B的减仓日期，可见前一收盘决策。影子账户按自身状态变化。买入后最长等待新信号时间不设限，处于等待时不重复卖出。20日规则按股票可交易日；模拟10%开盘限价，非真实排队。T+1、100股买、手续费单侧万2.5最低5元、单侧滑点万2、卖印花税2023-08-28前千1其后万5，成本2只翻倍佣金滑点。税前分红除权日入账，不计过户费和利息。

期末等值股=净值/收盘价，非实际可买整手。配对净差元为卖出净额减去重购等量送转后股份的费用及价款，再扣未持有期间放弃的股息。等值增股为净差元除以接回价。账户包含闲置现金与整手影响，不能直接累加每笔等值增股。

同日比较使用5000股独立事件，允许事件重叠，不等于账户。B未设20日上限。训练价差使用复权开盘对数价差减近似税费。分数表右侧为事后标签。Brier越低越好，常数为各年训练集频率。模型无额外概率校准。

随机为事后诊断。十年B日期在各年份按同样数量无放回随机重抽1万次，逐笔模拟L，允许持仓时间重叠，剔除未满20日。原日均价差为原日期单笔净差率算术均值。非正式检验，不能解释为组合显著性。多次研究同股且已知截图，全部结论仅供研究。

使用归档价与第三轮基础特征，不连接券商，未改动项目。原始行情数据来源另见上一轮Muyuan_Waves.zip与MuyuanReplay.zip。

第五轮｜卖出资格与接回｜首算前写定。过往已多次查看本股，不宣称独立盲测。

同一账户40万，不追加。复用第四轮B日线半仓规则作为影子账户，独立连续运行，所有候选卖出日期均由其当时信号确定。过滤未通过则维持原股，等下次影子卖出；等待中不叠加卖单。用真实成交开盘为参照，日间变动用复权价。

预测时点为候选卖出前一天收盘。以次开为卖出价，随后的20次开盘机会由卖出日到第19日收盘决策。收盘先跌3%、先涨3%、到期三分类；最早下一开盘接回，不假设阈值成交。另估计实际最大低接与上涨空间（接下来20个开盘最佳与最坏，仅作标签），以及双边策略接回对数价差减估计摩擦。完整20日才评分。跌停卖出取消，涨停接回延后。

年扩展，训练隔离60日。2015预热，日线2019年起评价，分钟2023年起，同期配对；十年及2020年起另报训练前持有的结果。特征：5/10/20日涨幅与量比、ATR/价、偏离MA20、MA20/60差、20日高点距离。分钟增添同槽量价相关、量幅相关、冲击差比、下跌修复与上涨回吐。标准化、逻辑回归C=0.1、Ridge100，不调参。G卖出条件：先跌概率大于先涨，且预期净价差大于零。M为五分钟增强同规则。

H原持有，B原规则，U无门槛双边，L只等低价或到期，K只等上涨或到期，G、M同双边。单事件比较另锁同批卖出日，包括原B实际接回及所有超时，不把未完成当成赚钱。逐笔用放弃持有的分红送股和卖出所得现金计算独立净增股数；账户同时报实股、现金、等值股数和净值。现金不计息，H+另测分红再投。

主比较2019至2025的G对U、G对B、G对H、L对U，2023至2025的M对G。日收益差循环60日块5000次双侧Holm，另报双成本。2026及已看过的7月底5日起点仅诊断。对所有策略不据结果调档。

```

### 案例走势 · 95行 × 6列

```text

日期 | H | B | L | U | G

2026-07-31 | 402472.99 | 402472.99 | 402472.99 | 402472.99 | 402472.99

2026-08-03 | 399106.99 | 399106.99 | 399106.99 | 399106.99 | 399106.99

2026-08-04 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001

2026-08-05 | 393292.99 | 393292.99 | 393292.99 | 393292.99 | 393292.99

2026-08-06 | 393394.99 | 393394.99 | 393394.99 | 393394.99 | 393394.99

2026-08-07 | 394414.99 | 394414.99 | 394414.99 | 394414.99 | 394414.99

2026-08-10 | 412468.99 | 412468.99 | 412468.99 | 412468.99 | 412468.99

```

### 汇总 · 141行 × 13列

```text

场景 | 成本 | 模型 | 期末 | 收益 | 最大回撤 | 平均仓位 | 卖出 | 完成 | 净增轮次 | 实股 | 现金 | 等值股

十年 | 1 | H | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 0 | 0 | 0 | 69401 | 373994.4249845 | 78056.27482028466

十年 | 1 | H+ | 3477720.911768 | 7.69430227942 | -0.6371714788101484 | 0.9992199293445216 | 0 | 0 | 0 | 80484 | 7.271767999987787 | 80484.16828900717

```

### 逐年 · 89行 × 7列

```text

场景 | 模型 | 年 | 期末 | 收益 | 最大回撤 | 平均仓位

日线 | H | 2019 | 1235627.41895 | 2.089068547375 | -0.2414428571907302 | 0.9987947705567404

日线 | H | 2020 | 1830964.41895 | 0.4818094766025018 | -0.2965139108881764 | 0.99675181239761

```

### 检验 · 6行 × 9列

```text

场景 | 模型 | 对照 | 日数 | 增量bp | 低bp | 高bp | p | Holm

日线 | G | H | 1699 | 0.4182712556622908 | -0.2734266549447323 | 1.070216023723975 | 0.2181563687262547 | 1

日线 | G | B | 1699 | 2.010417892188844 | -1.822391671164196 | 5.457563153234499 | 0.2691461707658468 | 1

```

### 机会预测 · 9行 × 13列

```text

模型 | 观察 | 期限 | 样本 | 先跌率 | AUC | Brier | 常数Brier | 放行数 | 放行先跌 | 拒绝先跌 | 低接秩相关 | 踏空秩相关

G | 全部 | 主期 | 1695 | 0.4967551622418879 | 0.5042117662128633 | 0.2525630508715574 | 0.2515949547602356 | 673 | 0.4725111441307578 | 0.512720156555773 | 0.0807393696572292 | 0.170175956571304

G | 全部 | 含26 | 1909 | 0.4997380827658459 | 0.5062618679135522 | 0.2521883096363618 | 0.2515144041444386 | 751 | 0.4806924101198402 | 0.5120898100172712 | 0.0634125264421471 | 0.174253455083864

```

### 接回代价 · 14行 × 7列

```text

场景 | 原因 | 笔数 | 净增 | 平均价差 | 最差 | 平均等待

2026-07-27 | 低接 | 2 | 2 | 0.0255958451667552 | 0.0250183122847301 | 8.5

2026-07-28 | 低接 | 2 | 2 | 0.0255958451667553 | 0.0250183122847301 | 8.5

```

### 三涨两跌 · 26行 × 7列

```text

模型 | 起点 | 终点 | 股价收益 | 账户收益 | 起股 | 末股

H | 08-04 | 09-04 | 0.1564965807469751 | 0.1556852473721603 | 10200 | 10200

H | 09-04 | 10-15 | -0.0959745280873322 | -0.0955439906672139 | 10200 | 10200

```

### 同日比较 · 197行 × 21列

```text

场景 | 信号 | 卖日 | 卖价 | 低接概率 | 追回概率 | 预期净差 | G放行 | M放行 | U日 | U因 | U净 | L日 | L因 | L净 | K日 | K因 | K净 | B日 | B因 | B净

十年 | 2016-12-19 | 2016-12-20 | 24.5 |  |  |  | False |  | 2016-12-27 | 低接 | 0.0340345306122448 | 2016-12-27 | 低接 | 0.0340345306122448 | 2017-01-18 | 到期 | 0.0593520408163265 | 2017-02-14 | 原规则 | 0.0001417346938775

十年 | 2017-02-15 | 2017-02-16 | 24.01 |  |  |  | False |  | 2017-02-21 | 追回 | -0.0523183465222822 | 2017-03-16 | 到期 | -0.1127370262390668 | 2017-02-21 | 追回 | -0.0523183465222822 | 2017-02-21 | 原规则 | -0.0523183465222822

```

### 配对 · 1559行 × 12列

```text

场景 | 成本 | 模型 | 卖日 | 卖价 | 接回日 | 买价 | 等待 | 原因 | 净差元 | 等值增股 | 净差率

十年 | 1 | B | 2016-12-20 | 24.5 | 2017-02-14 | 24.45 | 34 | 突破接回 | 28.12724999999768 | 1.15039877300604 | 0.0001417346938775

十年 | 1 | B | 2017-02-16 | 24.01 | 2017-02-21 | 25.22 | 3 | 突破接回 | -10174.92435 | -403.4466435368753 | -0.0523183465222823

```

### 成交 · 3343行 × 10列

```text

场景 | 成本 | 模型 | 日期 | 原因 | 开盘 | 变动 | 实股 | 现金 | 费用

十年 | 1 | H | 2016-12-19 | 初始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | 1 | H+ | 2016-12-19 | 初始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

```

### 持仓 · 54154行 × 9列

```text

日期 | 权益 | 股数 | 现金 | 仓位 | 动作 | 待接回 | 场景 | 模型

2016-12-19 | 398362.7389 | 16200 | 1462.738899999997 | 0.9963281231973676 | 初始 |  | 十年 | H

2016-12-20 | 388642.7389 | 16200 | 1462.738899999997 | 0.9962362891324302 |  |  | 十年 | H

```

### 分数 · 1932行 × 27列

```text

date | G低接 | G低接基率 | G到期 | G到期基率 | G追回 | G追回基率 | G低接空间 | G踏空空间 | G净差 | G放行 | M低接 | M低接基率 | M追回 | M追回基率 | M低接空间 | M踏空空间 | M净差 | M到期 | M到期基率 | M放行 | 卖日 | 买日 | 结果 | 低接空间 | 踏空空间 | 净差

2019-01-02 | 0.4402893933190548 | 0.4547647768395657 | 0.0184326810318695 | 0.0337756332931242 | 0.5412779256490756 | 0.51145958986731 | 0.0833291230278678 | 0.1016503994401471 | -0.0050312609591105 | False |  |  |  |  |  |  |  |  |  | False | 2019-01-03 | 2019-01-08 | 追回 | 0.0300034094783497 | 0.1421752471871804 | -0.0575988501229979

2019-01-03 | 0.4521661389535241 | 0.4547647768395657 | 0.0195119860957803 | 0.0337756332931242 | 0.5283218749506956 | 0.51145958986731 | 0.0774306549616187 | 0.1063577547376559 | -0.005071259959446 | False |  |  |  |  |  |  |  |  |  | False | 2019-01-04 | 2019-01-07 | 追回 | -0.0463971880492093 | 0.2151142355008788 | -0.047924606152851

```

### 训练 · 13行 × 5列

```text

模型 | 年 | 样本 | 最迟特征 | 最迟结果

G | 2019 | 829 | 2018-09-28 | 2018-10-22

G | 2020 | 1073 | 2019-10-08 | 2019-10-11

```

### 随机 · 4行 × 7列

```text

时段 | 事件数 | 原日均价差 | 随机中位 | 随机低 | 随机高 | 不低比例

十年 | 66 | 0.0079685977949379 | -0.0126931578296352 | -0.0387760685824553 | 0.0093611304677267 | 0.0340965903409659

主期 | 48 | 0.011025049861158 | -0.0126782018251458 | -0.0441348615566013 | 0.0133179669235443 | 0.0391960803919608

```

## 来源与复核

原研究包 `Muyuan_Buyback.zip` SHA256 `8c2ce80764aee75d703d488eb3cf031d7a02ae5947710c89aca9b86b01fe6e09`

原表 `Muyuan_Buyback.xlsx` SHA256 `bec32e708c4897b6cd025762f1ec12764d34dfe3befc9226adf04cc3417a55b3`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.txt

````text
牧原股份 002714  |  第五轮  |  卖出后能否增加股数
解压后按 requirements.txt 准备环境，运行 python study.py 再运行 python export.py。使用第四轮归档数据，日线至2026年12月17日，五分钟至12月10日。原始说明见 input/data_notes.md，上一轮规则见plan.txt，首算前设计见design.txt。
H不卖，H+用分红再投，B第四轮底仓，U跌3%或涨3%先到先买，L只等跌3%，K只等涨3%。三者最晚第20次开盘接回。G日线筛选，M五分钟增强筛选，放行后均执行U。涨跌按卖出开盘至当日及后续收盘的复权变化。次日成交存在跳空。
十年从2016-12-19起，日线从2019-01-02起，止于12月17日。六年从2020-09-01起，分钟从2023-01-03起，止于12月10日。G在2019年前、M在2023年前仅持有。7月五个重启日期止于12月17日，12月10日后无新增候选卖出，M后续不填数据。主期检验只至2025年底。
统一使用第四轮B的减仓日期，可见前一收盘决策。影子账户按自身状态变化。买入后最长等待新信号时间不设限，处于等待时不重复卖出。20日规则按股票可交易日；模拟10%开盘限价，非真实排队。T+1、100股买、手续费单侧万2.5最低5元、单侧滑点万2、卖印花税2023-08-28前千1其后万5，成本2只翻倍佣金滑点。税前分红除权日入账，不计过户费和利息。
期末等值股=净值/收盘价，非实际可买整手。配对净差元为卖出净额减去重购等量送转后股份的费用及价款，再扣未持有期间放弃的股息。等值增股为净差元除以接回价。账户包含闲置现金与整手影响，不能直接累加每笔等值增股。
同日比较使用5000股独立事件，允许事件重叠，不等于账户。B未设20日上限。训练价差使用复权开盘对数价差减近似税费。分数表右侧为事后标签。Brier越低越好，常数为各年训练集频率。模型无额外概率校准。
随机为事后诊断。十年B日期在各年份按同样数量无放回随机重抽1万次，逐笔模拟L，允许持仓时间重叠，剔除未满20日。原日均价差为原日期单笔净差率算术均值。非正式检验，不能解释为组合显著性。多次研究同股且已知截图，全部结论仅供研究。
使用归档价与第三轮基础特征，不连接券商，未改动项目。原始行情数据来源另见上一轮Muyuan_Waves.zip与MuyuanReplay.zip。

````

### design.txt

````text
第五轮｜卖出资格与接回｜首算前写定。过往已多次查看本股，不宣称独立盲测。
同一账户40万，不追加。复用第四轮B日线半仓规则作为影子账户，独立连续运行，所有候选卖出日期均由其当时信号确定。过滤未通过则维持原股，等下次影子卖出；等待中不叠加卖单。用真实成交开盘为参照，日间变动用复权价。
预测时点为候选卖出前一天收盘。以次开为卖出价，随后的20次开盘机会由卖出日到第19日收盘决策。收盘先跌3%、先涨3%、到期三分类；最早下一开盘接回，不假设阈值成交。另估计实际最大低接与上涨空间（接下来20个开盘最佳与最坏，仅作标签），以及双边策略接回对数价差减估计摩擦。完整20日才评分。跌停卖出取消，涨停接回延后。 
年扩展，训练隔离60日。2015预热，日线2019年起评价，分钟2023年起，同期配对；十年及2020年起另报训练前持有的结果。特征：5/10/20日涨幅与量比、ATR/价、偏离MA20、MA20/60差、20日高点距离。分钟增添同槽量价相关、量幅相关、冲击差比、下跌修复与上涨回吐。标准化、逻辑回归C=0.1、Ridge100，不调参。G卖出条件：先跌概率大于先涨，且预期净价差大于零。M为五分钟增强同规则。
H原持有，B原规则，U无门槛双边，L只等低价或到期，K只等上涨或到期，G、M同双边。单事件比较另锁同批卖出日，包括原B实际接回及所有超时，不把未完成当成赚钱。逐笔用放弃持有的分红送股和卖出所得现金计算独立净增股数；账户同时报实股、现金、等值股数和净值。现金不计息，H+另测分红再投。
主比较2019至2025的G对U、G对B、G对H、L对U，2023至2025的M对G。日收益差循环60日块5000次双侧Holm，另报双成本。2026及已看过的7月底5日起点仅诊断。对所有策略不据结果调档。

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

### export.py

````python
import pandas as pd
t={k:pd.read_csv(k+'.csv') for k in '汇总 逐年 检验 机会预测 接回代价 三涨两跌 同日比较 配对 成交 持仓 分数 训练 随机'.split()}
p=t['持仓'];u=p[p.场景=='2026-07-31'].pivot(index='日期',columns='模型',values='权益')[['H','B','L','U','G']].reset_index()
t={'七月案例':t['汇总'].query("场景=='2026-07-31' and 成本==1"),'口径':pd.DataFrame({'说明':open('README.txt').read().splitlines()+open('design.txt').read().splitlines()}),'案例走势':u,**t}
with pd.ExcelWriter('Muyuan_Buyback.xlsx',engine='xlsxwriter') as w:
 b=w.book;head=b.add_format({'bg_color':'#10334B','font_color':'white','bold':True});pct=b.add_format({'num_format':'0.00%;[Red]-0.00%'});cash=b.add_format({'num_format':'#,##0.00'});num=b.add_format({'num_format':'0.0000'});wrap=b.add_format({'text_wrap':True,'valign':'vcenter'})
 for name,v in t.items():
  v.to_excel(w,sheet_name=name,index=False);ws=w.sheets[name];ws.freeze_panes(1,int(name!='口径'));ws.set_zoom(85);ws.set_default_row(68 if name=='口径' else 19);ws.write_row(0,0,list(v),head);ws.set_row(0,26)
  if name=='口径':ws.set_column(0,0,132,wrap);continue
  ws.autofilter(0,0,len(v),len(v.columns)-1)
  for i,c in enumerate(v):
   ws.set_column(i,i,15,pct if c in '收益 最大回撤 平均仓位 仓位 股价收益 账户收益 低接概率 追回概率 预期净差 U净 L净 K净 B净 净差率 平均价差 最差 先跌率 放行先跌 拒绝先跌 原日均价差 随机中位 随机低 随机高 不低比例'.split() else cash if c in '期末 现金 权益 净差元 等值股 等值增股 费用'.split() or name=='案例走势' else num if v[c].dtype==float else None)
 chart=b.add_chart({'type':'line'})
 for i,k,color in [(1,'持有','#506575'),(2,'原底仓','#C58823'),(3,'只等回落','#00816B'),(5,'模型筛选','#9F4777')]:
  chart.add_series({'name':k,'categories':['案例走势',1,0,len(u),0],'values':['案例走势',1,i,len(u),i],'line':{'color':color,'width':2}})
 chart.set_x_axis({'interval_unit':12});chart.set_y_axis({'num_format':'#,##0','min':375000});chart.set_title({'name':'牧原股份 · 7月31日入场账户权益（元）'});ws=w.sheets['七月案例'];ws.insert_chart('A12',chart,{'x_scale':2.2,'y_scale':1.25});ws.write('A32','H 持有   H+ 分红再投   B 原底仓   U 双边   L 等回落   K 等上涨   G 日线筛选   M 五分钟筛选。详见口径页。')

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

### study.py

````python
from base import *
for line in open('lock'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
N=len(D);ix=np.arange(N)
Z=X[A[::3]+A[1::3]].reindex(D).copy()
Z['波幅']=atr/C;Z['偏离']=C/M-1;Z['趋势']=M/slow-1;Z['距高']=C/H.rolling(20).max()-1
G=list(Z)
for k in ['量价相关','量幅相关','跌后反向','涨后反向']:Z[k]=X[k]
Z['冲击差比']=(X.涨冲击-X.跌冲击)/(X.涨冲击+X.跌冲击)
S=pd.DataFrame(index=D)
def tax(i):return .001 if D[i]<'2023-08-28' else .0005
def fee(i,q,cost=1):
 return (max(5,abs(q)*op[i]*.00025)+abs(q)*op[i]*.0002)*cost+max(-q,0)*op[i]*tax(i) if q else 0
def feasible(i):return op[i]<round(ref[i]*1.1,2)
def sellok(i):return op[i]>round(ref[i]*.9,2)
def action(i,t,mode):
 if cp[t]<=.97*O[i] and mode!='K':return '低接'
 if cp[t]>=1.03*O[i] and mode!='L':return '追回'
 if t>=i+19:return '到期'
 return ''
def when(i,mode,n):
 for t in range(i,min(i+20,n)):
  tag=action(i,t,mode)
  if tag:
   j=t+1
   while j<n and not feasible(j):j+=1
   return j,tag
 return n,'未完'
labels=[]
for i in range(1,N-20):
 if not sellok(i):continue
 j,tag=when(i,'U',N)
 if j>=N:continue
 o=[O[u] for u in range(i+1,i+21) if feasible(u)]
 if not o:continue
 labels.append([D[i-1],D[i],D[j],tag,1-min(o)/O[i],max(o)/O[i]-1,np.log(O[i]/O[j])-.0009-tax(i)])
lab=frame(labels,'信号 卖日 买日 结果 低接空间 踏空空间 净差').set_index('信号').reindex(D)
fits=[]
for nm,cols,begin in [('G',G,2019),('M',list(Z),2023)]:
 ok=Z[cols].notna().all(axis=1).values
 for yr in range(begin,2027):
  a=D.searchsorted(str(yr));tr=ok&(ix<a-60)&lab.结果.notna().values&(lab.买日.fillna('9999')<D[a]);te=ok&D.str.startswith(str(yr))
  train=Z.loc[tr,cols];test=Z.loc[te,cols]
  m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(train,lab.结果[tr])
  for c,v in zip(m.classes_,m.predict_proba(test).T):
   S.loc[te,nm+c]=v;S.loc[te,nm+c+'基率']=(lab.结果[tr]==c).mean()
  for k in ['低接空间','踏空空间','净差']:
   r=make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(train,lab[k][tr]);S.loc[te,nm+k]=r.predict(test)
  fits.append([nm,yr,len(train),train.index[-1],lab.买日[tr].max()])
 S[nm+'放行']=(S[nm+'低接']>S[nm+'追回'])&(S[nm+'净差']>0)
assert S.loc['2023':end,'M低接'].notna().all()
summary=[];history={};trades=[];rounds=[];ev=[];scores=[];annual=[]
def detail(i,j,amount,cost):
 n=amount;bonus=0
 for u in range(i+1,j+1):bonus+=n*div[u];n=round(n*split[u])
 proceeds=op[i]*amount-fee(i,-amount,cost)
 diff=proceeds-op[j]*n-fee(j,n,cost)-bonus
 return diff,diff/op[j],diff/(op[i]*amount)
def simulate(a,z,cand,mode,cost,sc):
 cash=400000;q=0;waiting=False;path=[];count=success=0;events=0;reason=''
 for t in range(a,z+1):
  p=op[t];cash+=q*div[t];q=round(q*split[t]);change=0;what='';f=0
  if t==a or (waiting and reason) or (mode=='H+' and cash>100*p):
   if feasible(t):
    change=int(cash/(100*p))*100
    while change and change*p+fee(t,change,cost)>cash:change-=100
    if t==a:what='初始'
    elif mode=='H+':what='再投'
    else:
     what=reason;waiting=False;count+=1;gain,shares,pct=detail(i,t,amount,cost);success+=gain>0
     rounds.append([sc,cost,mode,D[i],op[i],D[t],p,t-i,reason,gain,shares,pct]);reason=''
  elif not waiting and t in cand and mode not in ['H','H+'] and sellok(t):
   if mode not in ['G','M'] or S[mode+'放行'].iloc[t-1]:
    goal=int((cash+q*p)/2/(100*p))*100;amount=max(0,(q-goal)//100*100)
    if amount:
     change=-amount;what='卖半仓';waiting=True;i=t;events+=1
  if change:
   f=fee(t,change,cost);cash-=change*p+f;q+=change
   trades.append([sc,cost,mode,D[t],what,p,change,q,cash,f])
  if waiting and not reason:reason=action(i,t,mode)
  assert q>=0 and cash>=-.01
  path.append([D[t],cash+p*0+q*cl[t],q,cash,q*cl[t]/(cash+q*cl[t]),what,reason])
 return frame(path,'日期 权益 股数 现金 仓位 动作 待接回').set_index('日期'),events,count,success
windows=[('十年',long,last),('日线','2019-01-02',last),('分钟','2023-01-03',end),('六年',short,end)]+[(v,v,last) for v in D[(D>='2026-07-27')&(D<=jul)]]
for sc,start,stop in windows:
 a,z=D.get_loc(start),D.get_loc(stop);b0,tr=replay(start,stop,'B')
 cand={D.get_loc(v) for v in tr.loc[tr.变动<0,'成交日']}
 assert all(b0.收盘信号.iloc[i-a-1] in ['利润保护','趋势破坏'] for i in cand)
 for i in sorted(cand):
  row=[sc,D[i-1],D[i],op[i],S.G低接.iloc[i-1],S.G追回.iloc[i-1],S.G净差.iloc[i-1],S.G放行.iloc[i-1],S.M放行.iloc[i-1] if np.isfinite(S.M低接.iloc[i-1]) else None]
  for nm in ['U','L','K','B']:
   if nm=='B':
    nxt=tr[(tr.成交日>D[i])&(tr.变动>0)];j=z+1 if nxt.empty else D.get_loc(nxt.成交日.iloc[0]);tag='原规则'
   else:j,tag=when(i,nm,z+1)
   row.extend([D[j],tag,detail(i,j,5000,1)[2]] if j<=z else [None,'未完',None])
  ev.append(row)
 for cost in [1,2]:
  for mode in ['H','H+','B','U','L','K','G']+(['M'] if sc not in ['十年','日线'] else []):
   if mode=='B':
    p,tx=replay(start,stop,'B',cost=cost);p=p[['权益','股数','现金','仓位','动作','收盘信号']].rename(columns={'收盘信号':'待接回'})
    events=count=success=0
    for _,v in tx.iterrows():
     if not v.变动:continue
     trades.append([sc,cost,mode,v.成交日,v.触发,v.开盘,v.变动,v.股数,v.现金,v.费用])
     if v.变动<0:i=D.get_loc(v.成交日);amount=-v.变动;events+=1
     elif v.触发!='起始':
      j=D.get_loc(v.成交日);gain,shares,pct=detail(i,j,amount,cost);success+=int(gain>0);count+=1
      rounds.append([sc,cost,mode,D[i],op[i],D[j],op[j],j-i,v.触发,gain,shares,pct])
   else:p,events,count,success=simulate(a,z,cand,mode,cost,sc)
   if cost==1:history[sc,mode]=p
   lastrow=p.iloc[-1]
   summary.append([sc,cost,mode,*perf(p),events,count,success,lastrow.股数,lastrow.现金,lastrow.权益/cl[z]])
   if cost==1 and sc in ['日线','分钟']:
    for yr,v in p.groupby(p.index.str[:4]):
     j=p.index.get_loc(v.index[0]);annual.append([sc,mode,yr,*perf(v,400000 if not j else p.权益.iloc[j-1])])
summary=frame(summary,'场景 成本 模型 期末 收益 最大回撤 平均仓位 卖出 完成 净增轮次 实股 现金 等值股')
ev=frame(ev,'场景 信号 卖日 卖价 低接概率 追回概率 预期净差 G放行 M放行 U日 U因 U净 L日 L因 L净 K日 K因 K净 B日 B因 B净')
trades=frame(trades,'场景 成本 模型 日期 原因 开盘 变动 实股 现金 费用')
rounds=frame(rounds,'场景 成本 模型 卖日 卖价 接回日 买价 等待 原因 净差元 等值增股 净差率')
print(summary.query("成本==1 and 场景 in ['十年','日线','分钟','六年',@jul]").round(4).to_string(index=False))
print(ev.query('场景==@jul').round(4).to_string(index=False))
rng=np.random.default_rng(1729);tests=[]
for sc,strategie in [('日线',[('G','U'),('G','B'),('G','H'),('L','U')]),('分钟',[('M','G')])]:
 def ret(n):
  p=history[sc,n].权益.loc[:'2025-12-31'];return (p/p.shift().fillna(400000)-1).values
 n=len(ret('G'));idx=((rng.integers(n,size=(5000,int(np.ceil(n/60)),1))+np.arange(60))%n).reshape(5000,-1)[:,:n]
 for a,b1 in strategie:
  diff=1e4*(ret(a)-ret(b1));bs=diff[idx].mean(axis=1);mu=diff.mean()
  tests.append([sc,a,b1,n,mu,*np.quantile(bs,[.025,.975]),(1+sum(abs(bs-mu)>=abs(mu)))/5001])
tests=frame(tests,'场景 模型 对照 日数 增量bp 低bp 高bp p').sort_values('p');tests['Holm']=(tests.p*np.arange(5,0,-1)).cummax().clip(upper=1)
print(tests.round(4))
for mode,sc in [('G','日线'),('M','分钟')]:
 for scope,dates in [('全部',D),('候选',ev[ev.场景==sc].信号.values)]:
  for period,lim in [('主期','2025-12-31'),('含26',end if mode=='M' else last)]:
   w=lab.index.isin(dates)&(D<=lim)&S[mode+'低接'].notna()&lab.结果.notna()&(lab.买日.fillna('9999')<=lim)
   u=lab.结果[w]=='低接';pr=S[mode+'低接'][w];f=S[mode+'放行'][w]
   scores.append([mode,scope,period,len(u),u.mean(),auc(u,pr),((pr-u.astype(int))**2).mean(),((S[mode+'低接基率'][w]-u.astype(int))**2).mean(),f.sum(),u[f].mean(),u[~f].mean(),spearmanr(S[mode+'低接空间'][w],lab.低接空间[w]).statistic,spearmanr(S[mode+'踏空空间'][w],lab.踏空空间[w]).statistic])
scores=frame(scores,'模型 观察 期限 样本 先跌率 AUC Brier 常数Brier 放行数 放行先跌 拒绝先跌 低接秩相关 踏空秩相关')
print(scores.round(4).to_string(index=False))
annual=frame(annual,'场景 模型 年 期末 收益 最大回撤 平均仓位')
print(annual.query("场景=='日线'").pivot(index='年',columns='模型',values='收益').round(3))
print(trades.query('场景==@jul and 成本==1 and 模型=="L"'))
a=rounds.query('成本==1 and 模型=="L"')
by=a.groupby(['场景','原因']).agg(笔数=('原因','size'),净增=('净差率',lambda v:sum(v>0)),平均价差=('净差率','mean'),最差=('净差率','min'),平均等待=('等待','mean')).reset_index()
print(by.tail(8).round(4))
print(a.nsmallest(3,'净差率').to_string(index=False))
print(summary.query("成本==1 and 场景.str.startswith('2026')",engine='python').pivot(index='场景',columns='模型',values='收益').round(4))
print(summary.query("成本==2 and 模型=='L'")[['场景','收益']])
p=ev[ev.场景=='十年'];print('paired',p[['U净','L净','K净','B净']].agg(['mean','count']))
print('holdout',annual.query("年=='2025'").round(4))
assert abs(history['十年','B'].权益.iloc[-1]-2600707.6122)<.02
assert abs(history[jul,'B'].权益.iloc[-1]-438565.7244)<.01
for (sc,m),u in history.items():
 assert np.allclose(u.现金+u.股数*d.close[u.index],u.权益)
daily=pd.concat([v.reset_index().assign(场景=sc,模型=nm) for (sc,nm),v in history.items()],ignore_index=True)
waves=[]
for nm in ['H','B','U','L','G']:
 for dt1,dt2 in [('08-04','09-04'),('09-04','10-15'),('10-15','11-16'),('11-16','11-30'),('11-30','12-10')]:
  v=history[jul,nm].loc['2026-'+dt1:'2026-'+dt2];waves.append([nm,dt1,dt2,C[v.index[-1]]/C[v.index[0]]-1,v.权益.iloc[-1]/v.权益.iloc[0]-1,v.股数.iloc[0],v.股数.iloc[-1]])
waves=frame(waves,'模型 起点 终点 股价收益 账户收益 起股 末股');print(waves.query('模型=="L"'))
for tab,v in {'汇总':summary,'逐年':annual,'检验':tests,'机会预测':scores,'接回代价':by,'三涨两跌':waves,'同日比较':ev,'配对':rounds,'成交':trades,'持仓':daily,'分数':S.join(lab).loc['2019':].reset_index(),'训练':frame(fits,'模型 年 样本 最迟特征 最迟结果')}.items():v.to_csv(tab+'.csv',index=False)
# Additional diagnostic after seeing results. Same year counts, fixed 5000-share event only.
events=[]
for i in range(D.get_loc(long),N-20):
 if not sellok(i):continue
 j,tag=when(i,'L',N)
 if j<=i+20:events.append([D[i],D[j],detail(i,j,5000,1)[2]])
pool=frame(events,'卖日 结束 净差率').set_index('卖日');rng=np.random.default_rng(5926)
diag=[]
for label,first,final in [('十年',long,last),('主期','2019-01-02','2025-12-31'),('近年','2023-01-03',end)]:
 u=pool[(pool.index>=first)&(pool.index<=D[D.get_loc(final)-20])];sel=u.loc[u.index.isin(ev.loc[ev.场景=='十年','卖日'])]
 sim=0
 for yr,gp in sel.groupby(sel.index.str[:4]):
  group=u.loc[yr+'-01':yr+'-12-31'].净差率.values
  sim+=group[np.argpartition(rng.random((10000,len(group))),len(gp),axis=1)[:,:len(gp)]].sum(axis=1)
 sim/=len(sel)
 diag.append([label,len(sel),sel.净差率.mean(),np.median(sim),*np.quantile(sim,[.025,.975]),(1+sum(sim>=sel.净差率.mean()))/10001])
diag=frame(diag,'时段 事件数 原日均价差 随机中位 随机低 随机高 不低比例')
print(diag);diag.to_csv('随机.csv',index=False)

````
