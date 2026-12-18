# R06 · 高点预警及踏空尾部

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

检查日高、预警与踏空尾部，避免只优化平均收益而忽略错过少数主升浪的损伤。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 十年结果 · 34行 × 12列

```text

场景 | 模式 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 轮次 | 未完 | 实股 | 现金 | 等值股

十年 | H | 1 | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 0 | 0 | 69401 | 373994.4249845 | 78056.27482028466

十年 | H+ | 1 | 3477720.911768 | 7.69430227942 | -0.6371714788101484 | 0.9992199293445216 | 0 | 0 | 80484 | 7.271767999987787 | 80484.16828900717

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 52 | 0 | 100100 | 3321.847879999317 | 100176.876831289

十年 | P | 1 | 3798836.2312325 | 8.497090578081249 | -0.6082077338907261 | 0.9143077249303152 | 63 | 0 | 87885 | 1325.381232499611 | 87915.67302088636

十年 | S | 1 | 3818458.815996999 | 8.546147039992498 | -0.6027315812587537 | 0.9403443024028586 | 52 | 0 | 88326 | 1892.355996999191 | 88369.79439937513

十年 | A | 1 | 3576660.505078001 | 7.941651262695002 | -0.5621714425606084 | 0.864588595336158 | 52 | 0 | 82704 | 3020.665078000864 | 82773.90662064339

十年 | T | 1 | 4858964.276569 | 11.1474106914225 | -0.5758876996111034 | 0.9224387876302016 | 48 | 0 | 112362 | 3802.256568998564 | 112449.994829183

```

### 方法 · 17行 × 1列

```text

实验说明

牧原股份 002714｜第六轮：认出波段顶 与 在卖出日选时

在解压目录安装 requirements.txt，依次 python run.py、python intraday.py、python export.py。输入复用第五轮数据，原始来源见 input/data_notes.md；日线最后五日来自 https://cn.investing.com/equities/muyuan-foodstuff-a-historical-data 。未接券商，未改 ALR/AQL。

主实验见 rules.txt。十年为2016-12-19至2026-12-17；六年从2020-09-01起，分钟从2023-01-03起，均止于2026-12-10。后者为重新从40万元启动的共同窗口。7月底五次重启截至12月17日，分钟预测在12月10日后停发，已持仓按既定规则处理。

H直接持有；H+税前分红再投；L第五轮基准。P突破追回；S两次25%；A在卖出前收盘计算ATR占比固定为触发距离；T按趋势控制减仓；J四者联合。分批方案若尚未二卖就到半接价，补回已减目标的一半。单25、双20为额外仓位对照。价、量、分为独立卖点账户，直接用未来1至5日模型代替B影子卖点。

成交规则：收盘信号次日开盘，100股整数买卖，送转零股保留。估算开盘10%同向限价，减仓不能成交取消，接回不能成交顺延。卖后当日可生成次日买回指令。股息除权日税前入账，现金不计息。单侧2bp滑点、佣金2.5bp最低5元、卖印花税2023-08-28前10bp此后5bp；成本2翻倍佣金和滑点。忽略其他费用、盘口深度与排队。权益收盘计，股息税及过户费未计。

标签定义：复权收盘从运行高点回撤7%确认顶部。提前、当日、远期分别预测未来1至5日、当天、未来5至20日出现且60日内确认的顶部。滚动隔离60日，最后60天不评分。已确认事件清单可另看不成熟案例。成交为下一交易日开盘报价，未必有仓或获成交。连续合并列只对连续预警首日计数。

价为价格特征，量加日成交量，分再加五分钟，长为更长日线训练价格对照。盘中任务在14:30预测随后时段下跌至少0.5%，量含量价，价已含波动。14:35标签是14:30结束后的下一根五分钟线，按其开盘代理成交，非14:35收盘。

日高、日内、分时是事后追加独立诊断。每个交易日从10:00、10:30、11:00、13:30、14:00、14:30、14:50中按序选首个预测卖价距离全天最高价1%以内概率达到70%的时点。取下一根开盘，未触发按收盘。年扩展逻辑回归，训练隔离60天。只比毛报价，不计费、不用作账户收益，不假定能精准成交。原卖日是分钟窗口L实际20个减仓日。

往返的组合净差=(接回后资产-同一初始股数不卖的资产)/减仓前资产，含费用、分红和送转；不是账户本身的涨跌。保护表独立固定5000股重放52个卖点，价差分母为卖出部分市值。主统计中提前及盘中为AUC差，其余为相对L日净收益差（基点）。所有研究为已观察单股探索，非新盲测。

核对：最初误将送转后的总股数取整，修正为新增订单按手取整。校验十年、7月31日起点均复现第五轮期末净值。上轮持仓信号与研究摘要由本包脚本本地重算。

牧原 06｜探索性历史研究；第五轮已经看过全段，先固定方案，后测算。不声称盲测。

40万。复用上一轮独立B影子账户生成卖点，L等3%或20次开盘，次开成交，等待期不重叠。H持有、H+分红再投。四主方案及联合：

P 防踏空，较卖价涨3%且收盘突破此前10日高点时次开接回。S 先减至75%，若初次后5日内跌破卖价1%再减至50%；跌1.5%先补回一半空缺，跌3%或20日补齐。若同日多信号，先补。另做25%单次及20+20%对照。A 回调距离改用卖前ATR20一倍。T 强趋势（卖前MA20>MA60且MA20比5日前高且收在MA20上方）跳过减仓，弱势（MA20<MA60且收于MA60下）减至50%，其余减至75%。J 组合P、S、A、T，T决定最大减仓幅度，分两次各半，S的1%及1.5%线改用目标距离三分一及一半。20日从第一次减仓算。对照持有，实股和权益除收盘价分列。

高点问题独立模型。按复权收盘7%反转提取波段顶部。预测未来1至5日内出现顶部且预测日起60日内确认，末60日不评分。另做当天收盘是否顶部、提前5至20日辅助。标准化逻辑回归C0.1，逐年训练，年初前60日隔离。2023年起同样本比较价格（5/10/20收益、20日收盘位置、ATR比、距20日高）、加日成交量（5/20量比、5日量价交互）、加分钟（同槽量价及量幅相关、涨后回吐、上下冲击差比、尾盘30分钟涨幅、上影、日内实现波动率、尾盘相对量，最近5日均值）。各自训练分数90分位触发；计算精度、事件覆盖、连续提醒合并、次开可兑现性、2026截图。另用价格版十年日线长历史作参照。

独立实盘式试验：从2023年起用上述提前1至5日预测独立替换L卖点，其他照旧，不筛选最优参数。另做盘中辅助：每个交易日14:30截面，用当时可见价格特征及量价波动预测14:35开盘至收盘跌幅至少0.5%，并比较实际卖价距全天最高的距离；仅诊断，不纳入账户。

日线十年、五分钟2020-09起及2023年起、7月底5日重启。主检验至2025年，2026单报。P S A T J对L配对日收益、分钟对日量的顶部AUC及盘中量价对价格AUC，60日循环块2000次双侧Holm七项。原成本及双倍摩擦。独立锁定L的卖点做防踏空配对，区分追回避免损失和提前追回的代价。

```

### 踏空尾部 · 9行 × 5列

```text

模式 | 笔数 | 最差 | 最差五笔平均 | 落后超5次数

A | 52 | -0.1209808390419768 | -0.09883804452070004 | 8

J | 59 | -0.0426317213623116 | -0.0274282322606182 | 0

L | 52 | -0.11579021320124 | -0.08347276364244119 | 6

P | 63 | -0.0613419565620421 | -0.04936919281655946 | 2

S | 52 | -0.0908724672123776 | -0.05064568961599312 | 2

T | 48 | -0.0579190754417522 | -0.03998523587966714 | 2

单25 | 52 | -0.0580014966059139 | -0.04120657129780728 | 1

```

### 回撤路径 · 2429行 × 5列

```text

日期 | L | T | P | J

2016-12-19 | -0.004093152749999995 | -0.004093152749999995 | -0.004093152749999995 | -0.004093152749999995

2016-12-20 | -0.01696253400000003 | -0.01696253400000003 | -0.01696253400000003 | -0.02260728400000012

```

### 回放 · 197行 × 12列

```text

场景 | 模式 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 轮次 | 未完 | 实股 | 现金 | 等值股

十年 | H | 1 | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 0 | 0 | 69401 | 373994.4249845 | 78056.27482028466

十年 | H | 2 | 3372632.3738845 | 7.431580934711249 | -0.6244586190001027 | 0.9592247174763372 | 0 | 0 | 69401 | 373815.1638845 | 78052.12621810923

```

### 预警 · 85行 × 13列

```text

任务 | 特征 | 阶段 | 日数 | 基率 | AUC | 警报 | 命中 | 精度 | 连续合并 | 首日命中 | 卖价对收盘 | 距最高中位

提前 | 价 | 主期 | 727 | 0.0742778541953232 | 0.7153156127896099 | 12 | 2 | 0.1666666666666666 | 3 | 2

提前 | 价 | 全期 | 899 | 0.0834260289210233 | 0.7422977346278318 | 23 | 4 | 0.1739130434782608 | 6 | 4

```

### 逐顶 · 193行 × 10列

```text

任务 | 特征 | 高点 | 确认 | 高收 | 警报 | 首警 | 成交 | 距高收 | 成熟

提前 | 价 | 2023-02-22 | 2023-03-10 | 50.9 | 0 |  |  |  | True

提前 | 价 | 2023-04-04 | 2023-05-04 | 50.66 | 0 |  |  |  | True

```

### 日高 · 21行 × 8列

```text

时期 | 方案 | 日数 | 日内触发 | 距顶1% | 平均距高 | 相对开盘 | 相对收盘

主期 | 开盘 | 727 |  | 0.5447042640990372 | -0.0126267623161433 | 0 | -1.829549709637161e-08

主期 | 收盘 | 727 |  | 0.484181568088033 | -0.0125046466223197 | 0.0002849360544685 | 0

```

### 日内 · 955行 × 11列

```text

date | 最高 | 开盘 | 收盘 | 纯价 | 纯价时 | 加波动 | 加波动时 | 量价 | 量价时 | 原卖日

2023-01-03 | 48.35 | 48.24 | 47.44 | 47.44 | 收盘 | 47.44 | 收盘 | 47.44 | 收盘 | False

2023-01-04 | 47.64 | 47.4 | 47.46 | 47.45 | 14:00 | 47.45 | 14:00 | 47.45 | 14:00 | True

```

### 分时 · 6679行 × 7列

```text

dt | time | px | gap | 纯价 | 加波动 | 量价

2023-01-03 | 10:00 | 46.9 | -0.0299896587383661 | 0.0002799204546564 | 0.0003005359991726 | 0.0002451210478582

2023-01-03 | 10:30 | 47.34 | -0.020889348500517 | 0.0028294417587849 | 0.003142303604824 | 0.003225539558898

```

### 检验 · 8行 × 6列

```text

比较 | 差 | 下界 | 上界 | p | Holm

提前 | -0.039596059655495 | -0.0818376224182352 | 0.0068974831090496 | 0.0784607696151924 | 0.5492253873063468

盘中 | 0.032855093256815 | -0.029683266577568 | 0.0799169942389727 | 0.2098950524737631 | 1

```

### 保护 · 53行 × 6列

```text

卖日 | 原接回 | 保护接回 | 原价差 | 新价差 | 改善

2016-12-20 | 2016-12-27 | 2016-12-27 | 0.0340345306122448 | 0.0340345306122448 | 0

2017-02-16 | 2017-03-16 | 2017-02-21 | -0.112737026239067 | -0.052318346522282 | 0.0604186797167849

```

### 年度 · 163行 × 7列

```text

场景 | 模式 | 年 | 期末 | 收益 | 回撤 | 均仓

十年 | H | 2016 | 378598.7389 | -0.05350315275 | -0.07375315275 | 0.9961954169039368

十年 | H | 2017 | 868988.9389 | 1.295276897711822 | -0.1899111111760284 | 0.9886715989616932

```

### 往返 · 1887行 × 12列

```text

场景 | 模式 | 成本 | 卖日 | 卖价 | 接回日 | 末价 | 等待 | 原因 | 增益 | 组合净差 | 等值增股

十年 | L | 1 | 2016-12-20 | 24.5 | 2016-12-27 | 23.62 | 5 | 回落 | 6750.963900000002 | 0.0169467754907034 | 285.8155757832346

十年 | L | 1 | 2017-02-16 | 24.01 | 2017-03-16 | 26.67 | 20 | 到期 | -22456.97160000002 | -0.0565250039623934 | -842.0311811023629

```

### 记录 · 4510行 × 10列

```text

场景 | 模式 | 成本 | 日期 | 动作 | 价格 | 变动 | 实股 | 现金 | 费用

十年 | H | 1 | 2016-12-19 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | H | 2 | 2016-12-19 | 起始 | 24.59 | 16200 | 16200 | 1283.477799999993 | 358.5222

```

### 阈值 · 69行 × 6列

```text

任务 | 特征 | 年 | 训练日 | 最迟训练 | 门槛

提前 | 价 | 2023 | 483 | 2022-09-30 | 0.3033783852470487

提前 | 价 | 2024 | 725 | 2023-09-28 | 0.2833473672868017

```

### 分数 · 1932行 × 36列

```text

date | 提前标签 | 提前价 | 提前价警 | 提前量 | 提前量警 | 提前分 | 提前分警 | 提前长 | 提前长警 | 当日标签 | 当日价 | 当日价警 | 当日量 | 当日量警 | 当日分 | 当日分警 | 当日长 | 当日长警 | 远期标签 | 远期价 | 远期价警 | 远期量 | 远期量警 | 远期分 | 远期分警 | 远期长 | 远期长警 | 盘中标签 | 盘中价 | 盘中价警 | 盘中量 | 盘中量警 | 盘中卖价 | 对收盘 | 距全天高点

2019-01-02 | 0 |  | False |  | False |  | False | 0.1407004548008983 | False | 0 |  | False |  | False |  | False | 0.0282279081249874 | False | 0 |  | False |  | False |  | False | 0.4797791238354115 | False |  |  | False |  | False

2019-01-03 | 0 |  | False |  | False |  | False | 0.1205287119302746 | False | 0 |  | False |  | False |  | False | 0.0214930546367383 | False | 0 |  | False |  | False |  | False | 0.4488157355000904 | False |  |  | False |  | False

```

### 账户 · 58133行 × 9列

```text

日期 | 权益 | 股数 | 现金 | 仓位 | 动作 | 待执行 | 场景 | 模式

2016-12-19 | 398362.7389 | 16200 | 1462.738899999997 | 0.9963281231973676 | 起始 |  | 十年 | H

2016-12-20 | 388642.7389 | 16200 | 1462.738899999997 | 0.9962362891324302 |  |  | 十年 | H

```

## 来源与复核

原研究包 `Muyuan_Peaks.zip` SHA256 `48d80c0ef133dd57f3aea7d5080684323bbabcb6ad6e180c0723418ed50573cb`

原表 `Muyuan_Peaks.xlsx` SHA256 `835df520dc9f18fa9df5c2f3760784a1870205d7e0311e3881c9408922a0cd9f`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.txt

````text
牧原股份 002714｜第六轮：认出波段顶 与 在卖出日选时
在解压目录安装 requirements.txt，依次 python run.py、python intraday.py、python export.py。输入复用第五轮数据，原始来源见 input/data_notes.md；日线最后五日来自 https://cn.investing.com/equities/muyuan-foodstuff-a-historical-data 。未接券商，未改 ALR/AQL。
主实验见 rules.txt。十年为2016-12-19至2026-12-17；六年从2020-09-01起，分钟从2023-01-03起，均止于2026-12-10。后者为重新从40万元启动的共同窗口。7月底五次重启截至12月17日，分钟预测在12月10日后停发，已持仓按既定规则处理。
H直接持有；H+税前分红再投；L第五轮基准。P突破追回；S两次25%；A在卖出前收盘计算ATR占比固定为触发距离；T按趋势控制减仓；J四者联合。分批方案若尚未二卖就到半接价，补回已减目标的一半。单25、双20为额外仓位对照。价、量、分为独立卖点账户，直接用未来1至5日模型代替B影子卖点。
成交规则：收盘信号次日开盘，100股整数买卖，送转零股保留。估算开盘10%同向限价，减仓不能成交取消，接回不能成交顺延。卖后当日可生成次日买回指令。股息除权日税前入账，现金不计息。单侧2bp滑点、佣金2.5bp最低5元、卖印花税2023-08-28前10bp此后5bp；成本2翻倍佣金和滑点。忽略其他费用、盘口深度与排队。权益收盘计，股息税及过户费未计。
标签定义：复权收盘从运行高点回撤7%确认顶部。提前、当日、远期分别预测未来1至5日、当天、未来5至20日出现且60日内确认的顶部。滚动隔离60日，最后60天不评分。已确认事件清单可另看不成熟案例。成交为下一交易日开盘报价，未必有仓或获成交。连续合并列只对连续预警首日计数。
价为价格特征，量加日成交量，分再加五分钟，长为更长日线训练价格对照。盘中任务在14:30预测随后时段下跌至少0.5%，量含量价，价已含波动。14:35标签是14:30结束后的下一根五分钟线，按其开盘代理成交，非14:35收盘。
日高、日内、分时是事后追加独立诊断。每个交易日从10:00、10:30、11:00、13:30、14:00、14:30、14:50中按序选首个预测卖价距离全天最高价1%以内概率达到70%的时点。取下一根开盘，未触发按收盘。年扩展逻辑回归，训练隔离60天。只比毛报价，不计费、不用作账户收益，不假定能精准成交。原卖日是分钟窗口L实际20个减仓日。
往返的组合净差=(接回后资产-同一初始股数不卖的资产)/减仓前资产，含费用、分红和送转；不是账户本身的涨跌。保护表独立固定5000股重放52个卖点，价差分母为卖出部分市值。主统计中提前及盘中为AUC差，其余为相对L日净收益差（基点）。所有研究为已观察单股探索，非新盲测。
核对：最初误将送转后的总股数取整，修正为新增订单按手取整。校验十年、7月31日起点均复现第五轮期末净值。上轮持仓信号与研究摘要由本包脚本本地重算。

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

### rules.txt

````text
牧原 06｜探索性历史研究；第五轮已经看过全段，先固定方案，后测算。不声称盲测。
40万。复用上一轮独立B影子账户生成卖点，L等3%或20次开盘，次开成交，等待期不重叠。H持有、H+分红再投。四主方案及联合：
P 防踏空，较卖价涨3%且收盘突破此前10日高点时次开接回。S 先减至75%，若初次后5日内跌破卖价1%再减至50%；跌1.5%先补回一半空缺，跌3%或20日补齐。若同日多信号，先补。另做25%单次及20+20%对照。A 回调距离改用卖前ATR20一倍。T 强趋势（卖前MA20>MA60且MA20比5日前高且收在MA20上方）跳过减仓，弱势（MA20<MA60且收于MA60下）减至50%，其余减至75%。J 组合P、S、A、T，T决定最大减仓幅度，分两次各半，S的1%及1.5%线改用目标距离三分一及一半。20日从第一次减仓算。对照持有，实股和权益除收盘价分列。
高点问题独立模型。按复权收盘7%反转提取波段顶部。预测未来1至5日内出现顶部且预测日起60日内确认，末60日不评分。另做当天收盘是否顶部、提前5至20日辅助。标准化逻辑回归C0.1，逐年训练，年初前60日隔离。2023年起同样本比较价格（5/10/20收益、20日收盘位置、ATR比、距20日高）、加日成交量（5/20量比、5日量价交互）、加分钟（同槽量价及量幅相关、涨后回吐、上下冲击差比、尾盘30分钟涨幅、上影、日内实现波动率、尾盘相对量，最近5日均值）。各自训练分数90分位触发；计算精度、事件覆盖、连续提醒合并、次开可兑现性、2026截图。另用价格版十年日线长历史作参照。
独立实盘式试验：从2023年起用上述提前1至5日预测独立替换L卖点，其他照旧，不筛选最优参数。另做盘中辅助：每个交易日14:30截面，用当时可见价格特征及量价波动预测14:35开盘至收盘跌幅至少0.5%，并比较实际卖价距全天最高的距离；仅诊断，不纳入账户。
日线十年、五分钟2020-09起及2023年起、7月底5日重启。主检验至2025年，2026单报。P S A T J对L配对日收益、分钟对日量的顶部AUC及盘中量价对价格AUC，60日循环块2000次双侧Holm七项。原成本及双倍摩擦。独立锁定L的卖点做防踏空配对，区分追回避免损失和提前追回的代价。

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
import pandas as pd,numpy as np
tables={k:pd.read_csv(k+'.csv') for k in '回放 预警 逐顶 日高 日内 分时 检验 保护 年度 往返 记录 阈值 分数 账户'.split()}
a=tables['往返'].query("场景=='十年' and 成本==1")
tail=a.groupby('模式').组合净差.agg(笔数='size',最差='min',最差五笔平均=lambda s:s.nsmallest(5).mean(),落后超5次数=lambda s:sum(s<-.05)).reset_index()
u=tables['账户'].query("场景=='十年'").pivot(index='日期',columns='模式',values='权益')[['L','T','P','J']]
dd=(u/u.cummax().clip(lower=400000)-1).reset_index()
assert tables['记录'].变动.mod(100).eq(0).all()
assert np.allclose(tables['账户'].权益,tables['账户'].现金+tables['账户'].股数*tables['账户'].日期.map(pd.read_csv('data.csv',index_col=0).close))
tables={'十年结果':tables['回放'].query("场景=='十年' and 成本==1"),'方法':pd.DataFrame({'实验说明':open('README.txt').read().splitlines()+open('rules.txt').read().splitlines()}),'踏空尾部':tail,'回撤路径':dd,**tables}
with pd.ExcelWriter('Muyuan_Peaks.xlsx',engine='xlsxwriter') as w:
 b=w.book;head=b.add_format({'bg_color':'#10334B','font_color':'white','bold':True});pct=b.add_format({'num_format':'0.00%;[Red]-0.00%'});cash=b.add_format({'num_format':'#,##0.00'});num=b.add_format({'num_format':'0.0000'});wrap=b.add_format({'text_wrap':True,'valign':'vcenter'})
 for name,v in tables.items():
  v.to_excel(w,sheet_name=name,index=False);ws=w.sheets[name];ws.freeze_panes(1,int(name!='方法'));ws.set_zoom(85);ws.set_default_row(85 if name=='方法' else 19);ws.write_row(0,0,list(v),head);ws.set_row(0,26)
  if name=='方法':ws.set_column(0,0,130,wrap);continue
  ws.autofilter(0,0,len(v),len(v.columns)-1)
  for i,c in enumerate(v):
   ws.set_column(i,i,15,pct if c in '收益 回撤 均仓 仓位 最差 最差五笔平均 组合净差 基率 精度 距高收 卖价对收盘 距最高中位 原价差 新价差 改善 距顶1% 平均距高 相对开盘 相对收盘'.split() or name=='回撤路径' else cash if c in '期末 现金 权益 增益 等值股 等值增股 费用'.split() else num if v[c].dtype==float else None)
 chart=b.add_chart({'type':'line'})
 for i,k,color in [(1,'基准','#506575'),(2,'趋势减仓','#00816B'),(3,'突破追回','#D08420'),(4,'联合','#935091')]:
  chart.add_series({'name':k,'categories':['回撤路径',1,0,len(dd),0],'values':['回撤路径',1,i,len(dd),i],'line':{'color':color,'width':1.2}})
 chart.set_x_axis({'interval_unit':242,'label_position':'low'});chart.set_y_axis({'num_format':'0%'});chart.set_title({'name':'从历史最高净值回落的幅度'});ws=w.sheets['十年结果'];ws.insert_chart('A14',chart,{'x_scale':2.2,'y_scale':1.25});ws.write('A34','L 基准  P 突破追回  S 分批  A 波动目标  T 趋势减仓  J 联合。高点分析见预警、逐顶和日高页。')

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

### high.py

````python
from base import *
from scipy.stats import rankdata
for line in open('lock6'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
n=len(D);ii=np.arange(n);Z=pd.DataFrame(index=D);Z['r5']=C.pct_change(5);Z['r10']=C.pct_change(10);Z['r20']=C.pct_change(20)
Z['位置']=(C-C.rolling(20).min())/(C.rolling(20).max()-C.rolling(20).min());Z['波幅']=atr/C;Z['距高']=C/H.rolling(20).max()-1
pc=list(Z)
for k in ['量比5','量比20','量价交互']:Z[k]=X[k]
dc=list(Z)
def bars(cut):
 t=b[b.slot<=cut];g=t.groupby('dt');u=pd.DataFrame(index=g.size().index)
 u['趋势']=g.close.last()/g.open.first()-1;u['尾涨']=g.close.last()/t.groupby('dt').tail(6).groupby('dt').open.first()-1
 u['上影']=(g.high.max()-np.maximum(g.open.first(),g.close.last()))/g.open.first()
 u['实现波动']=np.sqrt((t.r**2).groupby(t.dt).sum())
 u['尾量']=t.groupby('dt').tail(6).groupby('dt').rel.mean()
 u['相对量']=g.rel.mean()
 for k,v in [('方向',t.r),('幅度',abs(t.r))]:
  l=np.log(t.rel);u[k]=((l*v).groupby(t.dt).mean()-l.groupby(t.dt).mean()*v.groupby(t.dt).mean())/(l.groupby(t.dt).std(ddof=0)*v.groupby(t.dt).std(ddof=0))
 return u
raw['差比']=(raw.涨冲击-raw.跌冲击)/(raw.涨冲击+raw.跌冲击)
for k in ['量价相关','量幅相关','涨后反向','差比']:Z[k]=raw[k].rolling(5).mean()
for k,v in bars('15:00:00')[['尾涨','上影','实现波动','尾量']].items():Z[k]=v.rolling(5).mean()
mc=list(Z)
p=bars('14:30:00');p['昨5']=Z.r5.shift();p['昨距']=Z.距高.shift()
assert b[b.slot=='14:35:00'].shape[0]==1521
sell=b[b.slot=='14:35:00'].set_index('dt').open.reindex(D)
gap=sell/b.groupby('dt').high.max().reindex(D)-1;adv=sell/d.close-1
p=p.reindex(D);p.loc[p.index<b.dt.unique()[20]]=np.nan
p1=['趋势','尾涨','上影','实现波动','昨5','昨距']
tops=[];a=l=0;s=0
for i,x in enumerate(cp):
 if x>cp[a]:a=i
 if x<cp[l]:l=i
 if s>=0 and x<=cp[a]*.93:tops.append((a,i));s=-1;l=i
 elif s<=0 and x>=cp[l]*1.07:s=1;a=i
pred=pd.DataFrame(index=D);stats=[];orders=[];events=[];checks=[];fits=[]
rng=np.random.default_rng(611)
def blocks(n):return ((rng.integers(n,size=(2000,int(np.ceil(n/60)),1))+np.arange(60))%n).reshape(2000,-1)[:,:n]
def compare(y,v,w,tag):
 idx=blocks(len(y));q=y[idx];ct=q.sum(axis=1)
 def ba(x):return (rankdata(x[idx],axis=1)*q).sum(axis=1)
 t=auc(y,v)-auc(y,w);bs=(ba(v)-ba(w))/(ct*(len(y)-ct));bs=bs[np.isfinite(bs)]
 checks.append([tag,t,*np.quantile(bs,[.025,.975]),(1+sum(abs(bs-t)>=abs(t)))/(len(bs)+1)])
for task,left,right in [('提前',1,5),('当日',0,0),('远期',5,20),('盘中',0,0)]:
 intr=task=='盘中';y=np.zeros(n,int)
 if intr:y=(d.close/sell-1<=-.005).astype(int).values
 else:
  for i,j in tops:
   if i>=right:y[max(i-right,j-60):i-left+1]=1
 valid=(sell.notna().values if intr else ii<n-60)
 pred[task+'标签']=np.where(valid,y,np.nan)
 for name,cols in ([('价',p1),('量',list(p))] if intr else [('价',pc),('量',dc),('分',mc),('长',pc)]):
  data=p if intr else Z;ok=data[(list(p) if intr else pc if name=='长' else mc)].notna().all(axis=1).values
  score=np.full(n,np.nan);alert=np.zeros(n,bool)
  for yr in range(2019 if name=='长' else 2023,2027):
   tr=ok&(ii<D.searchsorted(str(yr))-60);te=ok&D.str.startswith(str(yr))
   m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(data.loc[tr,cols],y[tr])
   cut=np.quantile(m.predict_proba(data.loc[tr,cols])[:,1],.9);score[te]=m.predict_proba(data.loc[te,cols])[:,1];alert[te]=score[te]>=cut
   fits.append([task,name,yr,tr.sum(),D[ii[tr].max()],cut])
  pred[task+name]=score;pred[task+name+'警']=alert
  for title,mask in [('主期',(D>='2023')&(D<'2026')),('全期',D>='2023')]+[(str(k),D.str.startswith(str(k))) for k in range(2023,2027)]:
   u=mask&valid&np.isfinite(score);al=u&alert;first=al&~np.r_[False,al[:-1]]
   stats.append([task,name,title,u.sum(),y[u].mean(),auc(y[u],score[u]) if len(np.unique(y[u]))==2 else None,al.sum(),y[al].sum(),y[al].mean() if al.any() else None,first.sum(),y[first].sum(),adv[al].mean() if intr else None,gap[al].median() if intr else None])
  if not intr:
   for i,j in tops:
    if D[i]<'2023':continue
    v=ii[(ii>=i-right)&(ii<=i-left)&alert]
    events.append([task,name,D[i],D[j],cl[i],len(v),D[v[0]] if len(v) else None,D[v[0]+1] if len(v) else None,O[v[0]+1]/cp[i]-1 if len(v) else None,i<=n-61])
 if task in ['盘中','提前']:
  u=valid&(D>='2023')&(D<'2026')
  compare(y[u],pred[task+('量' if intr else '分')].values[u],pred[task+('价' if intr else '量')].values[u],task)
stats=frame(stats,'任务 特征 阶段 日数 基率 AUC 警报 命中 精度 连续合并 首日命中 卖价对收盘 距最高中位')
events=frame(events,'任务 特征 高点 确认 高收 警报 首警 成交 距高收 成熟')
pred['盘中卖价']=sell;pred['对收盘']=adv;pred['距全天高点']=gap
print(stats.query("阶段=='主期'").round(4).to_string(index=False))
print(events.query("高点>='2026-06-01' and 任务=='提前'").round(4).to_string(index=False))
print('intraday',adv.loc['2023':'2025'].mean(),gap.loc['2023':'2025'].median())

````

### intraday.py

````python
from base import *
# Additional diagnostic, separate from family above. First probability >=70%, else close.
clock=['10:00','10:30','11:00','13:30','14:00','14:30','14:50']
arr=[]
for tm in clock:
 t=b[b.slot<=tm+':00'];g=t.groupby('dt');v=pd.DataFrame(index=g.size().index)
 v['time']=tm;v['ret']=g.close.last()/g.open.first()-1;v['range']=g.high.max()/g.low.min()-1;v['tohigh']=g.close.last()/g.high.max()-1
 tail=t.groupby('dt').tail(3).groupby('dt')
 v['last']=g.close.last()/tail.open.first()-1;v['rv']=np.sqrt((t.r**2).groupby(t.dt).sum());v['vol']=g.rel.mean();v['tailvol']=tail.rel.mean()
 v['imb']=(np.sign(t.r)*t.rel).groupby(t.dt).sum()/g.rel.sum()
 v['px']=b[b.slot>tm+':00'].groupby('dt').open.first()
 v['gap']=v.px/b.groupby('dt').high.max()-1
 v['target']=(v.gap>=-.01).astype(int);v['dt']=v.index;arr.append(v)
df=pd.concat(arr,ignore_index=True).dropna().sort_values(['dt','time']);cats=pd.get_dummies(df.time,dtype=float);df=pd.concat([df,cats],axis=1)
days=D[(D>='2023')&(D<=end)]
res=pd.DataFrame(index=days);res['最高']=b.groupby('dt').high.max();res['开盘']=d.open;res['收盘']=d.close
for nm,cols in [('纯价',['ret','range','tohigh','last']),('加波动',['ret','range','tohigh','last','rv']),('量价',['ret','range','tohigh','last','rv','vol','tailvol','imb'])]:
 cols=cols+clock
 for yr in range(2023,2027):
  tr=df.dt<D[D.searchsorted(str(yr))-60];te=df.dt.str.startswith(str(yr))
  m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(df.loc[tr,cols],df.loc[tr,'target'])
  df.loc[te,nm]=m.predict_proba(df.loc[te,cols])[:,1]
 w=df[df[nm]>=.7].groupby('dt').first()
 res[nm]=w.px.reindex(days).fillna(res.收盘);res[nm+'时']=w.time.reindex(days).fillna('收盘')
sales=pd.read_csv('记录.csv');sel=sales.query("场景=='分钟' and 模式=='L' and 成本==1 and 动作=='减仓'").日期
res['原卖日']=res.index.isin(sel);rows=[]
for sc,sub in [('主期',res.loc[:'2025-12-31']),('2026',res.loc['2026':]),('全期',res),('原卖日',res[res.原卖日])]:
 for nm in ['开盘','收盘','纯价','加波动','量价']:
  v=sub[nm]/sub.最高-1
  rows.append([sc,nm,len(sub),sum(sub[nm+'时']!='收盘') if nm+'时' in sub else None,(v>=-.01).mean(),v.mean(),(sub[nm]/sub.开盘-1).mean(),(sub[nm]/sub.收盘-1).mean()])
r=frame(rows,'时期 方案 日数 日内触发 距顶1% 平均距高 相对开盘 相对收盘')
print(r.round(5).to_string(index=False));print(res.loc[['2026-07-16','2026-09-04','2026-11-16']])
r.to_csv('日高.csv',index=False);res.to_csv('日内.csv');df.loc[df.dt>='2023',['dt','time','px','gap','纯价','加波动','量价']].to_csv('分时.csv',index=False)

````

### run.py

````python
from high import *
def fee(i,q,m):
 return ((max(5,abs(q)*op[i]*.00025)+abs(q)*op[i]*.0002)*m+max(-q,0)*op[i]*(.001 if D[i]<'2023-08-28' else .0005)) if q else 0
def sellok(i):return op[i]>round(ref[i]*.9,2)
def buyok(i):return op[i]<round(ref[i]*1.1,2)
def protect(i,t):return cp[t]>=1.03*O[i] and br[t]
strong=((M>slow)&(M>M.shift(5))&(C>M)).values
out=[];tx=[];pairs=[];history={};audits=[];yrdata=[]
def sim(sc,a,z,cand,mode,cost):
 q=0;cash=400000.;wait=False;pending=None;rows=[];count=0
 staged=mode in ['S','J','双20']
 for t in range(a,z+1):
  price=op[t];eq0=cash+q*div[t];cash=eq0;q=round(q*split[t]);what='';target=None
  if t==a:what='起始';target=1
  elif wait:
   if pending:
    tag,target=pending
    if (tag=='续减' and not sellok(t)) or (tag!='续减' and not buyok(t)):target=None
    else:what=tag;pending=None
  elif mode=='H+':
   if cash>=price*100 and buyok(t):what='再投';target=1
  elif mode!='H' and t in cand and sellok(t):
   if mode not in ('T','J') or not strong[t-1]:
    size=.25 if mode=='单25' or (mode in ['T','J'] and not weak[t-1]) else .40 if mode=='双20' else .5
    target=1-size/(2 if staged else 1);what='减仓'
  if target is not None:
   equity=cash+q*price;goal=int(equity*target/(price*100))*100
   if target==1:goal=q+int(cash/(100*price))*100
   while goal>q and (goal-q)*price+fee(t,goal-q,cost)>cash:goal-=100
   delta=goal-q
   if delta<0:delta=-((-delta)//100*100)
   else:delta=delta//100*100
   if what=="半接":delta=max(delta,0)
   assert delta%100==0
   if what=='减仓' and delta<0:
    i=t;before=cash;baseq=q;holdcash=cash;norm=equity;wait=True;added=half=False;count+=1
    dist=av[t-1]/cp[t-1] if mode in ['A','J'] else .03
   if what=='续减':added=True
   if what=='半接':half=True
   cash-=delta*price+fee(t,delta,cost);q+=delta
   if delta:tx.append([sc,mode,cost,D[t],what,price,delta,q,cash,fee(t,delta,cost)])
   if target==1 and wait:
    profit=(q-baseq)*price+cash-holdcash
    pairs.append([sc,mode,cost,D[i],op[i],D[t],price,t-i,what,profit,profit/norm,profit/price])
    wait=False
  if wait:
   if not pending:
    draw=1-cp[t]/O[i]
    if draw>=dist:pending=('回落',1)
    elif mode in ['J','P'] and protect(i,t):pending=('追回',1)
    elif t-i>=19:pending=('到期',1)
    elif staged and not half and draw>=dist/2:pending=("半接",1-size/(2 if added else 4))
    elif staged and not half and not added and t-i<5 and draw>=dist/3:pending=('续减',1-size)
   if t<z:holdcash+=baseq*div[t+1];baseq=round(baseq*split[t+1])
  equity=cash+q*cl[t];assert q>=0 and cash>=-.01
  rows.append([D[t],equity,q,cash,q*cl[t]/equity,what,pending[0] if pending else ''])
 p=frame(rows,'日期 权益 股数 现金 仓位 动作 待执行').set_index('日期')
 if cost==1:
  history[sc,mode]=p
  if sc in ['十年','分钟']:
   for year,u in p.groupby(p.index.str[:4]):
    v=p.index.get_loc(u.index[0]);yrdata.append([sc,mode,year,*perf(u,p.权益.iloc[v-1] if v else 400000)])
 out.append([sc,mode,cost,*perf(p),count,int(wait),q,cash,equity/cl[z]])
def isolated(i,z,use):
 for t in range(i,min(i+20,z)):
  if cp[t]<=.97*O[i] or use and protect(i,t) or t==i+19:
   j=t+1
   while j<=z and not buyok(j):j+=1
   if j>z:return None,None
   h=5000;bonus=0
   for k in range(i+1,j+1):bonus+=h*div[k];h=round(h*split[k])
   return D[j],1-(fee(i,-5000,1)+h*op[j]+fee(j,h,1)+bonus)/(5000*op[i])
 return None,None
for sc,start,stop in [('十年',long,last),('六年',short,end),('分钟','2023-01-03',end)]+[(k,k,last) for k in D[(D>='2026-07-27')&(D<=jul)]]:
 a,z=D.get_loc(start),D.get_loc(stop)
 base,tr=replay(start,stop,'B');cand=set(D.get_loc(v) for v in tr.loc[tr.变动<0,'成交日'])
 for mode in ['H','H+','L','P','S','A','T','J','单25','双20']+(['价','量','分'] if sc=='分钟' or sc.startswith('2026') else []):
  lows=cand if mode not in ['价','量','分'] else set(ii[pred['提前'+mode+'警']]+1)
  for cost in [1,2]:sim(sc,a,z,lows,mode,cost)
 if sc=='十年':
  for row in pairs:
   if row[1]=='L' and row[2]==1:
    i=D.get_loc(row[3]);j,v=isolated(i,z,False);k,w=isolated(i,z,True)
    assert j==row[5];audits.append([D[i],j,k,v,w,w-v])
summary=frame(out,'场景 模式 成本 期末 收益 回撤 均仓 轮次 未完 实股 现金 等值股')
trades=frame(tx,'场景 模式 成本 日期 动作 价格 变动 实股 现金 费用')
pairs=frame(pairs,'场景 模式 成本 卖日 卖价 接回日 末价 等待 原因 增益 组合净差 等值增股')
audit=frame(audits,'卖日 原接回 保护接回 原价差 新价差 改善')
print(summary.query("成本==1 and 场景 in ['十年','分钟',@jul]").round(4).to_string(index=False))
print(audit.query('改善!=0').round(4).to_string(index=False))
assert abs(history['十年','L'].权益.iloc[-1]-4328642.8479)<.01 and abs(history[jul,'L'].权益.iloc[-1]-454391.8802)<.01
u=history['十年','L'].loc[:'2025-12-31']
def rets(k):
 v=history['十年',k].权益.loc[:'2025-12-31'];return (v/v.shift().fillna(400000)-1).values
ar=blocks(len(u))
for k in 'PSATJ':
 z=(rets(k)-rets('L'))*1e4;bs=z[ar].mean(axis=1);t=z.mean();checks.append([k,t,*np.quantile(bs,[.025,.975]),(1+sum(abs(bs-t)>=abs(t)))/2001])
tests=frame(checks,'比较 差 下界 上界 p').sort_values('p');tests['Holm']=(tests.p*np.arange(7,0,-1)).cummax().clip(upper=1)
print(tests.round(4))
daily=pd.concat([p.reset_index().assign(场景=k,模式=m) for (k,m),p in history.items()],ignore_index=True)
for name,v in {'回放':summary,'预警':stats,'逐顶':events,'记录':trades,'往返':pairs,'保护':audit,'检验':tests,'年度':frame(yrdata,'场景 模式 年 期末 收益 回撤 均仓'),'分数':pred.loc['2019':].reset_index(),'阈值':frame(fits,'任务 特征 年 训练日 最迟训练 门槛'),'账户':daily}.items():v.to_csv(name+'.csv',index=False)

````
