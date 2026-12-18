# R31 · 卖压吸收

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

对比单位卖压、恢复成本和连续吸收。X为看过案例后的探索项，必须与等次数过滤对照。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 9行 × 2列

```text

R31    /    牧原股份     卖压吸收与卖点判断      ·      研究状态，未通过交易准入

三次预警 | 10月28日相对阴量上升23.5%，阴线累计跌幅收窄7.1%。9月10日和11月19日方向相反。

成交约束 | X在信号层区分三例，但8月17日已卖、9月14日才接回，错过9月10日。G在近期账户保留两次有效卖出。

预测能力 | 主期牧原25个已决、20股435个已决。28项均未通过校正。先涨3%不等于实际卖错，另看等候换股率。

H / R / G / V | 持有 / 半仓等回调3%或20日 / 上涨推动效率过滤 / 卖出后3日内量价纠错。

B / F / J | 日线概率 / 日线加10项量价因子 / V再要求冲击与恢复成本双降。B、F先涨概率达50%则不卖。

X 探索 | 首两日单位冲击减末两日单位冲击为正便跳过卖出。查看三例后追加，未进正式统计。

时间范围 | 主期2023-01-03至2025-08-29，后段从2025-09-01。牧原分钟2020-09-01至2026-12-10，其他20股最晚2026-08-06。

口径 | 十年缺分钟时回退R。每窗40万独立连续账户，成交量近似卖压。详细定义、数据与脚本见复现包。

```

### 三例 · 5行 × 15列

```text

独立卖出机会，未考虑上笔等待。概率为已决条件下先涨3%的模型估计。

预警 | 卖出日 | G允许卖 | 单位冲击 | 冲击减弱 | 残留比例 | 恢复成本 | 日线估计 | 综合估计 | R接回 | V接回 | J接回 | R换股率 | V换股率 | J换股率

2026-09-10 | 2026-09-11 | 1 | 10.65652045088128 | -4.493431262242312 | 1.843844797178201 | 22.17713356550126 | 0.5776848428892385 | 0.585945266789962 | 2026-09-28 | 2026-09-15 | 2026-09-28 | 0.038805968301139 | -0.0144035479323308 | 0.038805968301139

2026-10-28 | 2026-10-29 | 0 | 14.11205211284685 | 4.027412533028425 | 0.9094241417497406 | 12.48093955863436 | 0.539818451319053 | 0.5427440667202067 | 2026-11-26 | 2026-10-30 | 2026-11-26 | -0.0862074116305586 | -0.0183781234688877 | -0.0862074116305586

2026-11-19 | 2026-11-20 | 1 | 15.40349508808391 | -5.443253575669377 | -1.371963330786869 | 1.094146992918117 | 0.5789730129444806 | 0.5618187216348289 | 2026-12-01 | 2026-11-23 | 2026-12-01 | 0.0397116745283019 | -0.009798405211141 | 0.0397116745283019

```

### 冲击拆解 · 79行 × 18列

```text

跌幅为阴线实体累计基点，量为同一时段相对量之和。方向1先涨，-1先跌，0未决。

代码 | 名称 | 预警 | 满20日 | 方向 | 初段量 | 末段量 | 初段跌幅 | 末段跌幅 | 初段冲击 | 末段冲击 | P02 | 阴量变化 | 跌幅变化 | R换股率 | P03 | P05 | G

002714 | 牧原股份 | 2026-11-19 |  | -1 | 65.19306678820645 | 62.46773347269746 | 745.3183654963098 | 1054.188763250909 | 11.4324789769077 | 16.87573255257708 | -5.443253575669377 | -0.0418040360697068 | 0.4144140437877466 | 0.0397116745283019 | -1.371963330786869 | 1.094146992918117 | 1

002714 | 牧原股份 | 2026-10-28 | 2026-11-26 | 1 | 63.85049574812547 | 78.85565609956774 | 1038.680651911192 | 965.1911276163734 | 16.26738586351048 | 12.23997333048205 | 4.027412533028425 | 0.235004602166817 | -0.0707527613608633 | -0.0862074116305586 | 0.9094241417497406 | 12.48093955863436 | 0

002714 | 牧原股份 | 2026-09-10 | 2026-10-19 | -1 | 71.93166965838203 | 53.79377509334641 | 597.7026410829305 | 688.7078581312938 | 8.30931137733269 | 12.802742639575 | -4.493431262242312 | -0.2521545051182063 | 0.1522583485384607 | 0.038805968301139 | 1.843844797178201 | 22.17713356550126 | 1

002714 | 牧原股份 | 2026-08-14 | 2026-09-14 | 1 | 49.01568569245679 | 43.20230990164443 | 650.882955923911 | 900.1791249607966 | 13.27907478450471 | 20.83636562512905 | -7.557290840624349 | -0.1186023557293007 | 0.3830122862612315 | -0.0630189573459715 | -0.9717216117216756 | 10.57695813611782 | 0

002714 | 牧原股份 | 2026-07-17 | 2026-08-17 | 1 | 41.75493383164839 | 64.50841982140997 | 1099.909717060457 | 1547.158180563318 | 26.34202993819078 | 23.98381769149808 | 2.358212246692702 | 0.5449292790524183 | 0.4066228860111778 | 0.0420053134962805 | -0.1311039426523819 | 11.72180365780059 | 1

002714 | 牧原股份 | 2026-07-08 | 2026-08-06 | 1 | 82.29009485050341 | 74.4751096594106 | 1498.773792816744 | 1341.012733144532 | 18.21329523971954 | 18.00618675524276 | 0.2071084844767803 | -0.094968722606169 | -0.1052600868979176 | -0.0392037760416665 | 0.1869993412384629 | 6.797034922249398 | 1

```

### 因子增量 · 74行 × 11列

```text

P01至P10分别加入B，F整体加入。误差改善正数为好。

样本 | 窗口 | 模型 | 满期 | 已决 | 先涨 | 原值AUC | 模型AUC | 平方误差 | 相对改善 | 改善股数

牧原 | 主期 | B | 30 | 25 | 13 |  | 0.4871794871794871 | 0.2490583004380272 | 0 | 0

```

### 分组 · 38行 × 10列

```text

探索性分组，满20日且有P02，未要求模型具备训练历史。

样本 | 窗口 | 条件 | 满足 | 样本 | 先涨 | 先跌 | 未决 | R换股率 | 严重次数

牧原 | 主期 | 冲击减弱 | 1 | 13 | 6 | 6 | 1 | -0.0118173268793069 | 1

```

### 牧原账户 · 66行 × 16列

```text

各窗口独立40万元，期末不强平。

窗口 | 佣滑倍数 | 模型 | 起始 | 截止 | 卖出 | 跳过 | 受限 | 费用 | 平均仓位 | 股数 | 现金 | 资产 | 等值股 | 收益 | 回撤

主期 | 1 | H | 2023-01-03 | 2025-08-29 | 0 | 0 | 0 | 178.0056 | 0.9682556123913236 | 8200 | 21861.36404000002 | 472533.36404 | 8597.76863245997 | 0.1813334101000001 | -0.360215115377803

```

### 近期流水 · 32行 × 9列

```text

2026年7月31日起，整手交易。

模型 | 预警 | 成交日 | 操作 | 价格 | 股数变化 | 费用 | 股数 | 现金

H |  | 2026-07-31 | 初买 | 39 | 10200 | 179.01 | 10200 | 2020.989999999991

```

### 跨股 · 46行 × 9列

```text

20只周期股，差值为正表示改善。

窗口 | 模型 | 参照 | 平均收益差 | 中位收益差 | 平均回撤差 | 增收只数 | 回撤改善 | 同时改善

主期 | X | R | 0.0004921911356138 | 0.0001499870702653 | -0.012581654927156 | 10 | 3 | 3

```

### 逐股 · 882行 × 8列

```text

各股独立，按可分割复权份额模拟。

窗口 | 代码 | 名称 | 行业 | 模型 | 参照 | 收益差 | 回撤差

主期 | 000630 | 铜陵有色 | 金属 | X | R | 0.0712498982129235 | -0.0372966992243763

```

### 置换 · 65行 × 12列

```text

每年保持候选跳过数，2000次。区间为置换分布中间95%。

窗口 | 代码 | 名称 | 行业 | 候选 | 跳过 | X收益 | 置换中位 | 胜出比例 | 持平比例 | 下界 | 上界

主期 | 000630 | 铜陵有色 | 金属 | 29 | 15 | 0.5197684582906947 | 0.4758503510636093 | 0.627 | 0 | 0.2700000284945897 | 0.7499240684753538

```

### 检验 · 30行 × 8列

```text

账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。

样本 | 对比 | 样本数 | 改善 | 下界 | 上界 | 原始p | 校正p

牧原 | P03-B | 25 | 0.0112981899789925 | -0.0023081215761624 | 0.0255545367697479 | 0.0595880823835233 | 1

```

## 来源与复核

原研究包 `Muyuan_R31.zip` SHA256 `471e34a33ac08559cfb901778da0a834c04eae5e2e8b4e819b6ab83aeb4e684c`

原表 `Muyuan_R31.xlsx` SHA256 `ce15c389089c6fde52e9f811d12efc410c2c313478745c8470ea3eacd1b86046`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.md

````text
# R31｜卖压吸收与卖点识别

结论：保留P02为探索假说，不接实盘。主期两组共28项均未通过Holm。X为看过三例后追加的方向性验证，未参与这28项。后段和所有历史期已用于前轮研究，不能冒充自然前瞻。

## 复现
在压缩包目录安装requirements.txt，依次运行 sha256sum -c lock、sha256sum -c lock31、python research.py、python account.py、python evaluate.py、python decompose.py、python placebo.py、python book.py。model.py仅导入数据函数，不运行旧轮主程序。冻结信号和V、G来自R30。账户H/R/G/V在所有窗口逐项与frozen.csv比对。另检查4个截断日特征、训练截止、P02分解和置换账户原路径。source与data_notes为继承说明，包内从冻结行情复算，不需原始下载流程。牧原及20股共21组npz。2026-08-06后五只养殖同行的同步收益来自前轮peer_returns.csv.gz，用各自日内累计收益比值还原5分钟连续收盘收益，仅作牧原同行因子，未延长跨股交易期。其余用根内开收收益，分钟边界有差异。未独立重新向交易所核验。
## 检验
只使用R30预警日收盘及更早数据。沿用5%波段、由峰回落至少2%的顶部信号及同波段冷却。10收盘从次开价先触及±3%，未决不进二分类。先涨只是短线误卖代理，并不保证20日会上涨或实际少股。为同窗比较要求样本满20日，所以11月19日仅入案例和账户，未入成熟事件统计。同行等权，行业固定，上港归航运。主期2023-01-03至2025-08-29，后段从2025-09-01，十年从2016-12-09，分钟从2020-09-01，近期从2026-07-31，延长自主期起。牧原止2026-12-10，跨股分钟止2026-08-06。effects与sides要求有训练完成的F概率，strata只要求P02与满20日，因此分母不同。
P01与P02单位为每单位归一阴量的基点数。P02为五日内首两日减末两日，中间日隔开。阴线总跌幅为各根开收负收益绝对值求和，不能当日线净跌幅。P03按可观测最大量阴线开价到未来6、12、24根收价的跌幅除以原阴线实体，截断±5，按交易分钟，含午间跨越。P04用正负根各自单位冲击对数比。P05收复上午最大相对量阴线开价前的相对量含恢复根，除以冲击相对量，未恢复额外加剩余根数后再除，含时间惩罚。P06低点与首次再测各自最近3根的相对阴量加1取对数差，无测试记中性，五日按出现日平均。P07成交量份额平方和乘最大量根收价至尾盘收益。P08最大绝对量根后6根漂移。P09近5日反弹再破低日数加1除以反弹日数加2。P10个股阴线期间同行收益减个股收益之和除相对阴量。均非逐笔主动卖单。P11合并十因子用年度留一行业模型F，P12对应J，详见protocol.txt。
日线B含G，模型按行业和年份滚动，训练只用其他三行业15股且剔除牧原，最晚20日退出早于当年。训练样本内标准化，概率未另校准。Brier改善=1−模型平方误差和/基准误差和。主期每组11个概率检验及3个日收益差检验，60日循环块同步5000次，居中单侧，区间未经校正。跨股日收益按等权，缺日0。相关事件、固定幸存样本、历史重复研究都限制外推。
## 账户
40万元独立起投，窗口内连续计盈亏。H持有。R次开卖一半，复权收盘比卖价低3%次开补回或卖后20日开盘强补，等待期间跳过卖点。G上行推动效率衰减才卖。V在R基础上卖出当天及随后两天收盘高于卖价、昨收及成交重心并跑赢同行，次开接回。J要求V触发且P01与P05均比预警日低。B和F先涨概率不低于50%跳过卖出。X仅当P02正值时跳过，其余同R。缺数据均按R。每日收盘计净值，期末不强平。牧原开盘按参考价±10%限制，涨停不买顺延、跌停不卖，100股取整，送转四舍五入，现金分红除权日入账不扣红利税。现金无息，佣金万2.5最低5元、滑点万2，卖出印花税2023-08-28前千1后万5。成本2只翻倍佣滑。跨股用复权可分割份额、无最低佣金及涨跌停限制。换股率诊断按卖出部分0.9985×卖价/接回价−1，独立于账户实际费用。
## 探索性检查
X与放量跌幅收窄分组为看过案例后追加。placebo在每股每年可用候选内置换X的跳过标记2000次，固定候选跳过数量，不固定真实成交次数。打乱可能破坏时间依赖，百分位仅描述。牧原X主期胜过91.45%置换路径，仍落在中间95%区间内。20股主期胜出占比中位38.10%。历史样本不足以据此确认可交易。最有用的下一步是冻结方向做新增数据记录，同步观察真实卖量代理可靠性和误卖后的机会成本。

````

### data_notes.md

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

### plan30.txt

````text
R30 在R29未过滤的2%顶部预警上单独改变接回，G仍为事后对照。复用既有信号不查未来标签。基准R次开卖现有股约一半，复权收盘跌至卖价97%次开补或卖后第20次开盘强制补。等待期不再卖，接回当日收盘可发新指令。H买入持有。日线2016-12-09起，分钟2020-09-01预热，主期2023-01-03至2025-08-29，延长至2026-12-10单列。20股分钟最晚2026-08-06。各起点重新投入40万。按各自日期真实连续持仓。D、M均无足够历史时沿用R。成本按R26，倍增佣滑另测。
P01近5日上行收益/相对量斜率，P02最近2日相对前3日平均量增幅减分钟成交重心涨幅，P03最大相对量上行根至收盘保留，P04上冲后恢复该高点耗时，P05下行量比例斜率，P06量密集区重心漂移，P07低点后首次连续反弹效率，P08个股相对同行3日收益。先在预警日判断，卖后前3日每日更新。P09 C当收盘>复权卖价且>昨收，次开全接。第1日为卖出日，第3日为卖后第二天，另报告当日不动延后1日检查的敏感性。P10 V在C上要求站上当日量加权均价且跑赢同行当日。P11 M用岭回归预测提前接比等原规则多出的份额比例（原接回复权价/检查后次开价减1），正才接回；D同法只用日线。P12 S首卖25%且用M，A首卖25%只用原回调。仅第一次正值行动。提前触发3%仍按原规则。
基准特征为检查序号、卖价偏离、当日收益、开收变化、20日波动、相对成交额、P08。M加P01至07。按年度用其他3行业15股训练，排除牧原，训练退出早于当年，固定岭0.1N，训练标准化限幅5。训练数据同窗。P01至08逐个检验对扣P08的日线基准的增量，另对比M和D。辅助标签，未来10个收盘先涨或跌3%，未决单列。
主期五个纠错账户C/V/D/M/S分别对R/R/R/R/A做日净收益差，牧原与20股日均差分别检验。另9个误差检验两组同做，共28项Holm，60交易日同步循环块5000次单侧，日历共用。尾损为同一候选卖点至各自回补时，卖出部分相对持有的复权换股率扣0.15%最差10%均值，按半仓标准化，不混入缩减仓位影响。账户另计实际持股、期末、等值股、回撤。已知三例仅验证，不择参。

````

### protocol.txt

````text
R31 | 先冻结，后看三例。复用R30顶部候选及R/G/V。分钟阴线量是卖压代理，分时相对量=该根量/过去20日相同时段中位量。滚动最近5个有效交易日，缺失不补历史。P01 阴线基点跌幅和/阴线相对量和（低有利）；P02 前两日冲击减后两日冲击；P03 每日各期限最大相对量阴线30/60/120分钟后残留跌幅比例等权（限定有足够后续根）；P04 阳线单位冲击/阴线单位冲击取对数；P05 每日上午最大相对量阴线至首次收复其开价的累计相对量/冲击相对量，未恢复加剩余窗口长度罚项；P06 上午最低收价后先反弹0.5%再回到低点上方0.25%以内时第二次下探阴量对比；P07 每日量HHI与最大量根后收盘支撑相乘；P08 前42根最大量根后30分钟收益；P09 上午低点反弹0.5%后至收盘再次破低的历史平滑频率；P10 负收益根扣同行同步收益的冲击；P11 十因子+日线预测误卖概率；P12 V触发时同时P01、05均低于预警日才买，首个满足日次开。P01/02/05为重点，全部报告。
目标为卖出开盘起10收盘先涨3%或先跌3%，未决单列不进分类。辅看20日收盘收益与R换股。以预警日收盘为特征截止，年度训练只用以前年度已满20日的其他三行业15股，排除牧原，至少60行。日线B=近5、20日收益/20日波动/成交额相对前20日/回落幅度/G。固定L2 logistic，训练标准化限幅5，惩罚0.1N；单因子加B及合并模型F。F预测>=50%不卖，否则R。J为P12只改接回。F缺历史退回R，J缺数据等待R。对照B同门槛。十年与分钟窗口同R30。主期2023-01-03至2025-08-29，后段2025-09-01起。观察过的日期不用于选择。主期牧原和20股各11项Brier误差改善及F-R、J-V、F-B三组账户日收益差，合计28项Holm，5000次60交易日同步循环块。因子优先，后段描述不作新盲测。

````

### requirements.txt

````text
numpy==2.3.5
pandas==2.2.3
scikit-learn==1.8.0
scipy==1.17.0
xlsxwriter==3.3.5
matplotlib

````

### source.txt

````text
R28 panel.csv.gz, signals from R28 rule flags; features.py and lock retain the earlier reproducibility checks. daily.csv is the archived R19 raw quote and actions file, truncated by code at 2026-12-10. Daily assets CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399, market index from Sina. Minute sources: see data_notes.md, other stocks neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188. NPZ fields dt, o, c, v are trading date, adjusted opens, adjusted closes and volume for 48 five-minute bars.

````

## 完整计算式与实现

### account.py

````python
from model import *
events=read('pred.csv')
windows={'主期':('2023-01-03','2025-08-29'),'十年':('2016-12-09','2026-12-10'),'分钟':('2020-09-01','2026-12-10'),'近期':('2026-07-31','2026-12-10'),'延长':('2023-01-03','2026-12-10'),'后段':('2025-09-01','2026-12-10')}
ledger=[];summ=[];paths=[];tails=[]
for k,x in a.items():
 real=k==T;d=x.index;ev={r.i:r for r in events[events.code==k].itertuples()}
 if real:O,C,ref,div,split=raw[['open','close','ref','div','split']].values.T
 else:O,C=x.O.values,x.C.values
 for w,(start,end) in windows.items():
  if not real:
   if w=='近期':continue
   if w!='十年':end=min(end,'2026-08-06')
  lo=d.searchsorted(start);hi=d.searchsorted(end,'right')
  z=events[(events.code==k)&(events.signal>=start)&(events.end20<=end)]
  for h in ['R','C','C2','V','D','M']:
   r=z[h+'rate'];diff=r-z.Rrate
   tails.append([w,k,names[k],g[k],h,len(z),r.mean(),r.nsmallest(int(np.ceil(len(z)*.1))).mean(),(r<=-.1).sum(),(z[h]<z.j).sum(),(diff>0).sum(),(diff<0).sum(),diff.clip(lower=0).sum(),diff.clip(upper=0).sum()])
  for cost in ([1,2] if w in ['主期','十年'] else [1]):
   for h in 'H R G V B F J X'.split():
    frac=.25 if h in ['S','A'] else .5
    algo={'S':'M','A':'R','G':'R','B':'R','F':'R','X':'R'}.get(h,h)
    q=0;cash=400000;wait=None;sig='';prev=400000;nav=[];ex=[];sold=skipped=blocked=0;fees=0
    for i in range(lo,hi):
     day=d[i];p=O[i]
     if real:cash+=q*div[i];q=round(q*split[i])
     def fee(val,sell):return (max(5 if real else 0,val*.00025)+val*.0002)*cost+val*(.001 if day<'2023-08-28' else .0005)*sell
     evnt=ev.get(i) if i>lo and h!='H' else None
     if evnt and h=='G' and not evnt.G:evnt=None
     if evnt and h=='X' and evnt.P02>0:evnt=None
     if evnt and h in ['B','F'] and getattr(evnt,'p'+h)>=.5:evnt=None
     if evnt and wait is not None:skipped+=1
     dq=0;act=''
     if i==lo or (wait is not None and i>=wait):
      if real and p>=round(ref[i]*1.1+1e-8,2):blocked+=1
      else:
       dq=cash/(p*(1+cost*.00045))
       if real:
        dq=int(dq//100)*100
        while dq>0 and dq*p+fee(dq*p,False)>cash:dq-=100
       act='初买' if i==lo else '接回';wait=None
     elif evnt and wait is None:
      if real and p<=round(ref[i]*.9+1e-8,2):blocked+=1
      else:
       dq=-int(q*frac//100)*100 if real else -q*frac
       if dq:sig=evnt.signal;wait=getattr(evnt,algo);sold+=1;act='卖出'
     if dq:
      f=fee(abs(dq)*p,dq<0);cash-=dq*p+f;fees+=f;q+=dq
      assert cash>-.001 and q>=0
      ledger.append([w,k,cost,h,sig,day,act,p,dq,f,q,cash])
     v=cash+q*C[i];nav.append(v);ex.append(1-cash/v)
     if cost==1 and (real or w=='主期'):paths.append([w,k,h,day,v,v/prev-1,q,cash])
     prev=v
    dd=min(np.array(nav)/np.maximum.accumulate([400000]+nav)[1:]-1)
    summ.append([w,k,names[k],g[k],cost,h,d[lo],d[hi-1],sold,skipped,blocked,fees,np.mean(ex),q if real else np.nan,cash,v,v/C[i] if real else np.nan,v/400000-1,dd])
for data,f,cols in [(ledger,'ledger','window code cost rule signal date act price delta fee shares cash'),(summ,'accounts','window code name sector cost rule start end sales skipped blocked fees exposure shares cash value equivalent ret dd'),(paths,'paths','window code rule date value ret shares cash'),(tails,'tails','window code name sector rule n mean worst severe early better worse saved lost')]:
 pd.DataFrame(data,columns=cols.split()).to_csv(f+'.csv'+('.gz' if f=='paths' else ''),index=False)

````

### book.py

````python
import pandas as pd,xlsxwriter
def read(f):return pd.read_csv(f+'.csv',dtype={'code':str})
w=xlsxwriter.Workbook('Muyuan_R31.xlsx')
def style(**kw):return w.add_format(dict(font_name='Microsoft YaHei',font_size=10,valign='vcenter',**kw))
hd=style(bg_color='#11314A',font_color='white',bold=True);hh=style(bg_color='#CFEBE7',font_color='#08544D',bold=True)
formats={(i,s):style(bg_color=['#F1F5FA','#FFFFFF'][i],num_format=s) for i in [0,1] for s in ['0.000%','#,##0.0000','#,##0']}
def tab(title,x,labels,caption,pct=''):
 t=w.add_worksheet(title);t.freeze_panes(2,2);t.hide_gridlines(2);t.set_tab_color('#14786D');t.set_default_row(20)
 names=labels.split();assert len(names)==x.shape[1],title
 t.merge_range(0,0,0,len(names)-1,caption,hd);t.set_row(0,31);t.write_row(1,0,names,hh);t.autofilter(1,0,len(x)+1,len(names)-1)
 for j,l in enumerate(names):t.set_column(j,j,max(15,2*len(l)+4))
 for i,row in enumerate(x.itertuples(index=False,name=None),2):
  for j,v in enumerate(row):
   if pd.isna(v):continue
   s='0.000%' if x.columns[j] in pct.split() else '#,##0.0000' if isinstance(v,float) and not v.is_integer() else '#,##0'
   t.write(i,j,v,formats[i%2,s])
s=w.add_worksheet('结论');s.hide_gridlines(2);s.set_column(0,0,22);s.set_column(1,1,100);s.merge_range('A1:B1','R31    /    牧原股份     卖压吸收与卖点判断      ·      研究状态，未通过交易准入',hd);s.set_row(0,35)
for i,(k,v) in enumerate([
('三次预警','10月28日相对阴量上升23.5%，阴线累计跌幅收窄7.1%。9月10日和11月19日方向相反。'),
('成交约束','X在信号层区分三例，但8月17日已卖、9月14日才接回，错过9月10日。G在近期账户保留两次有效卖出。'),
('预测能力','主期牧原25个已决、20股435个已决。28项均未通过校正。先涨3%不等于实际卖错，另看等候换股率。'),
('H / R / G / V','持有 / 半仓等回调3%或20日 / 上涨推动效率过滤 / 卖出后3日内量价纠错。'),
('B / F / J','日线概率 / 日线加10项量价因子 / V再要求冲击与恢复成本双降。B、F先涨概率达50%则不卖。'),
('X 探索','首两日单位冲击减末两日单位冲击为正便跳过卖出。查看三例后追加，未进正式统计。'),
('时间范围','主期2023-01-03至2025-08-29，后段从2025-09-01。牧原分钟2020-09-01至2026-12-10，其他20股最晚2026-08-06。'),
('口径','十年缺分钟时回退R。每窗40万独立连续账户，成交量近似卖压。详细定义、数据与脚本见复现包。')],1):
 s.write(i,0,k,hh);s.write(i,1,v,style(text_wrap=True,bg_color='#F1F5FA' if i%2 else '#FFFFFF'));s.set_row(i,40)
t='002714';e=read('pred').query('code==@t')
tab('三例',e[e.signal>='2026-09-10']['signal sale G P01 P02 P03 P05 pB pF Rdate Vdate Jdate Rrate Vrate Jrate'.split()],'预警 卖出日 G允许卖 单位冲击 冲击减弱 残留比例 恢复成本 日线估计 综合估计 R接回 V接回 J接回 R换股率 V换股率 J换股率','独立卖出机会，未考虑上笔等待。概率为已决条件下先涨3%的模型估计。','pB pF Rrate Vrate Jrate')
tab('冲击拆解',read('decomp').query('code==@t').iloc[::-1],'代码 名称 预警 满20日 方向 初段量 末段量 初段跌幅 末段跌幅 初段冲击 末段冲击 P02 阴量变化 跌幅变化 R换股率 P03 P05 G','跌幅为阴线实体累计基点，量为同一时段相对量之和。方向1先涨，-1先跌，0未决。','vchange dchange Rrate')
tab('因子增量',read('effects'),'样本 窗口 模型 满期 已决 先涨 原值AUC 模型AUC 平方误差 相对改善 改善股数','P01至P10分别加入B，F整体加入。误差改善正数为好。','gain')
tab('分组',read('strata'),'样本 窗口 条件 满足 样本 先涨 先跌 未决 R换股率 严重次数','探索性分组，满20日且有P02，未要求模型具备训练历史。','mean')
tab('牧原账户',read('accounts').query('code==@t').drop(columns=['name','code','sector']),'窗口 佣滑倍数 模型 起始 截止 卖出 跳过 受限 费用 平均仓位 股数 现金 资产 等值股 收益 回撤','各窗口独立40万元，期末不强平。','exposure ret dd')
tab('近期流水',read('ledger').query('code==@t and window=="近期"').iloc[:,3:],'模型 预警 成交日 操作 价格 股数变化 费用 股数 现金','2026年7月31日起，整手交易。')
tab('跨股',read('cross'),'窗口 模型 参照 平均收益差 中位收益差 平均回撤差 增收只数 回撤改善 同时改善','20只周期股，差值为正表示改善。','avgRet medRet avgDD')
tab('逐股',read('detail'),'窗口 代码 名称 行业 模型 参照 收益差 回撤差','各股独立，按可分割复权份额模拟。','retDiff ddDiff')
tab('置换',read('placebo'),'窗口 代码 名称 行业 候选 跳过 X收益 置换中位 胜出比例 持平比例 下界 上界','每年保持候选跳过数，2000次。区间为置换分布中间95%。','actual median beat tie low high')
tab('检验',read('stats'),'样本 对比 样本数 改善 下界 上界 原始p 校正p','账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。','gain low high')
w.close()

````

### decompose.py

````python
from model import *
e=read('pred.csv')
z=[]
for k,x in a.items():
 f=np.load(k+'.npz');d=f['dt'].astype(str);r=(f['c']/f['o']-1)*10000
 v=f['v'];u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 m=pd.DataFrame({'V':(u*(r<0)).sum(1),'D':-np.minimum(r,0).sum(1)},index=d).reindex(x.index).rolling(2).sum()
 for t in e[(e.code==k)&e.P02.notna()].itertuples():
  b=m.iloc[t.i-4];c=m.iloc[t.i-1]
  assert np.isclose(b.D/b.V-c.D/c.V,t.P02)
  z.append([k,t.name,t.signal,t.end20,t.label,b.V,c.V,b.D,c.D,b.D/b.V,c.D/c.V,t.P02,c.V/b.V-1,c.D/b.D-1,t.Rrate,t.P03,t.P05,t.G])
q=pd.DataFrame(z,columns='code name signal end20 label v0 v1 d0 d1 i0 i1 diff vchange dchange Rrate P03 P05 G'.split());q.to_csv('decomp.csv',index=False)
print(q.query("code==@T and signal>='2026-09'").round(3).to_string(index=False))
out=[]
for sample,sub in [('牧原',q[q.code==T]),('20股',q[q.code!=T])]:
 for w,l,h in [('主期','2023-01-03','2025-08-29'),('后段','2025-09-01','2026-12-10' if sample=='牧原' else '2026-08-06'),('分钟','2020-09-01','2026-12-10' if sample=='牧原' else '2026-08-06')]:
  t=sub[(sub.signal>=l)&(sub.end20<=h)]
  for name,flag in [('冲击减弱',t['diff']>0),('放量跌幅收窄',(t.vchange>0)&(t.dchange<0)),('冲击减弱且G可卖',(t['diff']>0)&(t.G==1))]:
   for j in [1,0]:
    f=t[flag==j];out.append([sample,w,name,j,len(f),sum(f.label==1),sum(f.label==-1),sum(f.label==0),f.Rrate.mean(),(f.Rrate<=-.10).sum()])
p=pd.DataFrame(out,columns='sample window group flag n up down undecided mean severe'.split());p.to_csv('strata.csv',index=False)
print(p.query("flag==1 and window=='分钟'"))

````

### evaluate.py

````python
from research import *
from sklearn.metrics import roc_auc_score
e=read('pred.csv');acct=read('accounts.csv');paths=read('paths.csv.gz').query("window=='主期'")
key=['window','code','cost','rule']
def common(z):return z[z.rule.isin(list('HRGV'))].set_index(key).sort_index()
pd.testing.assert_frame_equal(common(acct),common(read('frozen.csv')))
assert (e.dropna(subset=['pF']).lastTrain<e.dropna(subset=['pF']).signal).all()
d=sorted(paths.date.unique());n=len(d);ids=np.random.default_rng(31).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
out=[];res=[];sides=[];cross=[];detail=[];per=[]
def test(title,delta,scale,count):
 v=delta.reindex(d,fill_value=0).values
 cs=np.r_[0,np.cumsum(np.r_[v,v[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1);obs=v.sum()
 out.append([tag,title,count,obs/scale,*np.percentile(bt/scale,[2.5,97.5]),(1+sum(bt>=2*obs))/5001])
for real,tag in [(True,'牧原'),(False,'20股')]:
 z=paths[(paths.code==T)==real].pivot(index='date',columns=['rule','code'],values='ret').fillna(0)
 for h,ref in [('F','R'),('J','V'),('F','B')]:
  test(h+'-'+ref,(z[h]-z[ref]).mean(axis=1),n,n)
 for w in ['主期','后段','分钟','十年']:
  lo,hi=acct.query("window==@w and code==@T").iloc[0][['start','end']]
  if not real and w!='十年':hi=min(hi,'2026-08-06')
  x=e[((e.code==T)==real)&(e.signal>=lo)&(e.end20<=hi)&e.pF.notna()]
  q=x[x.y.notna()]
  if w!='十年':
   for h in ['B']+fac+['F']:
    score=q['p'+h];err=(score-q.y)**2;s0=(q.pB-q.y)**2
    if w=='主期' and h!='B':test(h+'-B',(s0-err).groupby(q.signal).sum(),s0.sum(),len(q))
    auc=roc_auc_score(q.y,q[h]) if h in fac else np.nan
    res.append([tag,w,h,len(x),len(q),q.y.sum(),auc,roc_auc_score(q.y,score),err.mean(),1-err.sum()/s0.sum(),((s0-err).groupby(q.code).sum()>0).sum()])
   for k,y in x.groupby('code'):
    for h in ['P01','P02','P05']:
     v=y.dropna(subset='y')
     if v.y.nunique()==2:per.append([w,k,names[k],g[k],h,len(v),roc_auc_score(v.y,v[h]),1-((v.y-v['p'+h])**2).sum()/((v.y-v.pB)**2).sum()])
   for h,mask in [('P02',x.P02>0),('G',x.G==0),('F',x.pF>=.5),('B',x.pB>=.5)]:
    for sign in [1,0]:
     v=x[mask==sign]
     sides.append([tag,w,h,sign,len(v),sum(v.label==1),sum(v.label==-1),sum(v.label==0),v.y.mean(),v.forward20.mean(),v.Rrate.mean(),sum(v.Rrate<=-.1)])
  if real:continue
  u=acct[(acct.window==w)&(acct.cost==1)&(acct.code!=T)].set_index(['code','rule'])
  for h,ref in [('X','R'),('X','G'),('X','V'),('F','R'),('F','B'),('F','G'),('F','V'),('J','V'),('J','R'),('G','R'),('V','R')]:
   f=u.xs(h,level=1);r=u.xs(ref,level=1);dr=f.ret-r.ret;dd=f.dd-r.dd
   cross.append([w,h,ref,dr.mean(),dr.median(),dd.mean(),sum(dr>0),sum(dd>0),sum((dr>0)&(dd>0))])
   for k in dr.index:detail.append([w,k,names[k],g[k],h,ref,dr[k],dd[k]])
def save(data,file,cols):
 z=pd.DataFrame(data,columns=cols.split());z.to_csv(file+'.csv',index=False);return z
t=pd.DataFrame(out,columns='sample test n gain low high p'.split()).sort_values('p')
t['holm']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1)
t.to_csv('stats.csv',index=False)
save(res,'effects','sample window model complete n up rawAUC modelAUC brier gain wins')
save(per,'per','window code name group factor n auc gain')
save(sides,'sides','sample window model veto n up down unresolved upProb fwd20 waitRate severe')
save(cross,'cross','window model ref avgRet medRet avgDD win safer both')
save(detail,'detail','window code name group model ref retDiff ddDiff')
print(t.head(4))

````

### model.py

````python
import numpy as np,pandas as pd
T='002714'
def read(f):return pd.read_csv(f,dtype={'code':str})
s=read('signals.csv').query('side==1')
g=s.set_index('code').sector.replace('港口','航运').to_dict()
names=s.set_index('code').name.to_dict()
a={k:x.set_index('dt').sort_index().loc[:'2026-12-10'].copy() for k,x in read('assets.csv.gz').groupby('code')}
raw=read('daily.csv').set_index('date').loc[:'2026-12-10']
assert raw.index.equals(a[T].index)
P=['P0'+str(i) for i in range(1,9)]
for k,x in a.items():
 x['O']=x.o*x.f;x['C']=x.c*x.f
 if k==T:x['O']=raw.open*raw.factor;x['C']=raw.close*raw.factor
 for n in [1,3]:x['r'+str(n)]=x.C.pct_change(n)
for k,x in a.items():
 for n in ['r1','r3']:x['rel'+n]=x[n]-pd.concat([y[n] for h,y in a.items() if h!=T and h!=k and g[h]==g[k]],axis=1).mean(axis=1)
def minute(k,x):
 z=np.load(k+'.npz');o,c,v=[z[t].astype(float) for t in 'ocv'];d=z['dt'].astype(str)
 assert len(set(d))==len(d) and np.all(d[1:]>d[:-1]) and o.shape==(len(d),48)
 w=pd.DataFrame(v).rolling(20,min_periods=10).median().shift().to_numpy()
 u=v/np.maximum(1,w);r=c/o-1;up=r>0;I=np.arange(len(c));b=np.argmax(np.where(up,u,-1),axis=1)
 def div(p,q):return p/np.where(q>0,q,np.nan)
 def avg(p,q):return div((p*q).sum(1),q.sum(1))
 m=pd.DataFrame(index=d)
 m['eff']=div(np.maximum(r,0).sum(1),(u*up).sum(1))
 m['upvol']=(u*up).sum(1)
 m['vw']=avg((c+o)/2,v);m['above']=c[:,-1]/m.vw-1
 m['keep']=np.clip(div(c[:,-1]-o[I,b],c[I,b]-o[I,b]),-5,5)
 m['sell']=avg(r<0,v)
 m['dense']=avg(c,v*(v>=np.quantile(v,.75,axis=1)[:,None]))
 rec=[];reb=[]
 for j,h in enumerate(b):
  p=c[j];below=np.where(p[h+1:]<p[h])[0]
  l=h+1+below[0] if len(below) else 48
  hit=np.where(p[l:]>=p[h])[0]
  rec.append((hit[0] if len(hit) else 48-l) if up[j,h] else np.nan)
  f=p.argmin()+1
  while f<48 and not up[j,f]:f+=1
  e=f
  while e<48 and up[j,e]:e+=1
  reb.append(r[j,f:e].sum()/u[j,f:e].sum() if e>f and u[j,f:e].sum()>0 else 0.)
 m['rec']=rec;m['reb']=reb
 m=m.reindex(x.index);sl=lambda t:sum((2-i)*t.shift(i) for i in range(5))/10
 m[P[0]]=sl(m.eff);m[P[1]]=m.upvol.rolling(2).mean()/m.upvol.shift(2).rolling(3).mean()-m.vw.rolling(2).mean()/m.vw.shift(2).rolling(3).mean()
 m[P[2]]=m.keep.rolling(5).mean();m[P[3]]=sl(m.rec);m[P[4]]=sl(m.sell);m[P[5]]=sl(np.log(m.dense));m[P[6]]=m.reb.rolling(5).mean();m[P[7]]=x.relr3
 return m.replace([np.inf,-np.inf],np.nan)
def run():
 E=[];B=[];cov=[]
 for k,x in a.items():
  m=minute(k,x);d=x.index;O=x.O.values;C=x.C.values;N=len(d)
  cov.append([k,names[k],g[k],d[0],d[-1],N,m.vw.first_valid_index(),m.vw.last_valid_index(),m.vw.count(),m[P].dropna().shape[0]])
  vol=x.r1.rolling(20).std();amt=x.amount/x.amount.shift().rolling(20).mean()
  for t in s[s.code==k].itertuples():
   i=d.get_loc(t.date)+1
   if i>=N:continue
   assert d[i]==t.entry
   j=next((l+1 for l in range(i,min(i+19,N)) if C[l]<=.97*O[i]),i+20)
   key=dict(code=k,name=t.name,group=g[k],signal=t.date,sale=d[i],i=i,j=j,exit=d[j] if j<N else None)
   label=next((np.sign(C[l]-O[i]) for l in range(i,min(i+10,N)) if abs(C[l]/O[i]-1)>=.03),0) if i+10<=N else np.nan
   E.append(dict(**key,G=t.G,label=label,**m[P].iloc[i-1].to_dict()))
   for l in range(i,min(i+4,N,j)):
    if C[l]<=.97*O[i]:break
    flag=C[l]>max(O[i],C[l-1])
    B.append(dict(**key,day=d[l],step=l-i+1,gap=C[l]/O[i]-1,ret=x.r1.iloc[l],oc=C[l]/O[l]-1,vol=vol.iloc[l],amt=amt.iloc[l],C=int(flag),V=int(flag and m.above.iloc[l]>0 and x.relr1.iloc[l]>0),above=m.above.iloc[l],relative=x.relr1.iloc[l],target=O[j]/O[l+1]-1 if j<N else np.nan,**m[P].iloc[l].to_dict()))
 pd.DataFrame(cov,columns='code name sector start end days first last minutes valid'.split()).to_csv('coverage.csv',index=False)
 e=pd.DataFrame(E);b=pd.DataFrame(B);base='step gap ret oc vol amt'.split()
 models=dict(B=base,D=base+[P[-1]],M=base+P,**{p:base+[p] for p in P})
 good=(b.step<=3)&b[base+P].notna().all(axis=1)
 for y in range(2021,2027):
  for h in set(g.values()):
   tr=b[good&(b.group!=h)&(b.code!=T)&(b.exit<str(y))];te=b[good&(b.group==h)&b.day.str.startswith(str(y))]
   if len(tr)<30 or te.empty:continue
   assert tr.code.nunique()<=15
   for name,cols in models.items():
    X=tr[cols];mu=X.mean();sd=X.std().replace(0,1);Z=((X-mu)/sd).clip(-5,5).values
    Y=tr.target.values;coef=np.linalg.solve(Z.T@Z+len(X)*.1*np.eye(len(cols)),Z.T@(Y-Y.mean()))
    b.loc[te.index,'p'+name]=Y.mean()+((te[cols]-mu)/sd).clip(-5,5).values@coef
   b.loc[te.index,'stocks']=tr.code.nunique();b.loc[te.index,'n']=len(tr)
 b.to_csv('checks.csv',index=False)
 for name,flag in [('C',b.C==1),('C2',b.C==1),('V',b.V==1),('D',b.pD>0),('M',b.pM>0)]:
  f=b[flag&(b.step.between(2,4) if name=='C2' else b.step<=3)].groupby(['code','signal']).step.min()
  e[name]=[min(t.j,t.i+f.get((t.code,t.signal),20)) for t in e.itertuples()]
 e['R']=e.j
 for h in ['R','C','C2','V','D','M']:
  e[h+'date']=[a[t.code].index[l] if l<len(a[t.code]) else None for t,l in zip(e.itertuples(),e[h])]
  e[h+'rate']=[.9985*a[t.code].O.iloc[t.i]/a[t.code].O.iloc[l]-1 if l<len(a[t.code]) else np.nan for t,l in zip(e.itertuples(),e[h])]
 e['end20']=[a[t.code].index[t.i+20] if t.i+20<len(a[t.code]) else None for t in e.itertuples()]
 e.to_csv('events.csv',index=False)
if __name__=='__main__':run()

````

### placebo.py

````python
from model import *
e=read('pred.csv');ac=read('accounts.csv')
rng=np.random.default_rng(310);N=2000;out=[]
for w in ['主期','分钟','后段']:
 for k,x in a.items():
  ref=ac[(ac.window==w)&(ac.code==k)&(ac.cost==1)&(ac.rule=='X')].iloc[0]
  dates=x.index;lo=dates.get_loc(ref.start);last=dates.get_loc(ref.end)
  t=e[(e.code==k)&(e.i>lo)&(e.i<=last)].copy().reset_index(drop=True)
  mask=np.tile(~(t.P02.values>0),(N+1,1))
  for _,sub in t[t.P02.notna()].groupby(t.signal.str[:4]):
   idx=sub.index.to_numpy()
   mask[1:,idx]=rng.permuted(mask[1:,idx],axis=1)
  real=k==T;O=raw.open.values if real else x.O.values;C=raw.close.values if real else x.C.values
  wait=np.full(N+1,-1);cash=np.full(N+1,400000.);q=np.zeros(N+1)
  def buy(sel,p):
   amount=cash[sel]/(p*1.00045)
   if real:amount=100*(amount//100)
   val=amount*p
   cash[sel]-=val*1.0002+np.maximum(5 if real else 0,val*.00025)
   q[sel]+=amount;wait[sel]=-1
  buy(wait<0,O[lo])
  ev={r.i:r for r in t.itertuples()}
  days=set(ev)|{r.j for r in t.itertuples() if r.j<=last}
  if real:days.update(np.where((raw['div'].values!=0)|(raw.split.values!=1))[0])
  for i in sorted(days):
   if i<=lo or i>last:continue
   p=O[i];r=ev.get(i)
   if real:
    cash+=q*raw['div'].iat[i];q=np.rint(q*raw.split.iat[i])
   if r is not None and not(real and p<=round(raw.ref.iat[i]*.9+1e-8,2)):
    sel=mask[:,r.Index]&(wait<0);amount=q[sel]*.5
    if real:amount=100*(amount//100)
    val=amount*p;cash[sel]+=val*(1-.0002-(.001 if dates[i]<'2023-08-28' else .0005))-np.maximum(5 if real else 0,val*.00025)
    q[sel]-=amount;wait[sel]=r.j
   if real and p>=round(raw.ref.iat[i]*1.1+1e-8,2):
    # retry on the next tradable day
    if (wait==i).any():raise RuntimeError('limit')
   else:buy(wait==i,p)
  v=(cash+q*C[last])/400000-1
  assert np.isclose(ref.ret,v[0]),(w,k,v[0],ref.ret)
  out.append([w,k,names[k],g[k],len(t),sum(~mask[0]),v[0],np.median(v[1:]),np.mean(v[1:]<v[0]-1e-9),np.mean(abs(v[1:]-v[0])<=1e-9),*np.quantile(v[1:],[.025,.975])])
p=pd.DataFrame(out,columns='window code name group n skipped actual median beat tie low high'.split());p.to_csv('placebo.csv',index=False)
print(p[p.code==T].round(4).to_string(index=False))
print(p[p.code!=T].groupby('window').beat.median())

````

### research.py

````python
from model import *
from sklearn.linear_model import LogisticRegression
fac=['P%02d'%i for i in range(1,11)]
def bars(k):
 z=np.load(k+'.npz')
 return pd.DataFrame(1e4*(z['c']/z['o']-1),index=z['dt'].astype(str))
rs={k:bars(k) for k in a}
p0=pd.read_csv('peer_returns.csv.gz',index_col=0)
for h in p0:
 wealth=1+p0[h].values.reshape(-1,48)
 delta=1e4*(wealth/np.column_stack([np.ones(len(wealth)),wealth[:,:47]])-1)
 extra=pd.DataFrame(delta,index=p0.index[::48].str[:10])
 rs[h]=pd.concat([rs[h],extra.loc[extra.index>rs[h].index.max()]])
def build(k,cut=None):
 x=a[k];z=np.load(k+'.npz');o,c,v=[z[f][:cut].astype(float) for f in 'ocv'];d=z['dt'][:cut].astype(str)
 assert o.shape==(len(d),48) and np.all(np.diff(pd.to_datetime(d).asi8)>0)
 r=rs[k].loc[d].values;u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 peers=np.stack([rs[h].reindex(d).values for h in a if g[h]==g[k] and h!=T and h!=k])
 peer=np.nansum(peers,0)/np.maximum(1,np.isfinite(peers).sum(0))
 dn=r<0;up=r>0;ix=np.arange(len(d))
 m=pd.DataFrame(index=d)
 for col,ar in dict(neg=(-r*dn),pos=r*up,bear=u*dn,bull=u*up,adj=(peer-r)*dn).items():m[col]=ar.sum(1)
 def biggest(n):
  return np.where(dn[:,:n],u[:,:n],-1).argmax(1)
 for h in [6,12,24]:
  b=biggest(48-h);peak=o[ix,b];loss=peak-c[ix,b]
  m[str(h)]=np.clip((peak-c[ix,b+h])/np.where(loss>0,loss,np.nan),-5,5)
 b=biggest(24);path=np.arange(48)[None,:]>b[:,None]
 hit=path&(c>=o[ix,b,None]);end=np.where(hit.any(1),hit.argmax(1),47)
 cost=((u*path*(np.arange(48)[None,:]<=end[:,None])).sum(1)+(47-b)*(~hit.any(1)))/np.maximum(.01,u[ix,b])
 m['cost']=np.where(dn[ix,b],cost,np.nan);m['miss']=~hit.any(1)
 l=c[:,:24].argmin(1);low=c[ix,l]
 def first(f):return np.where(f.any(1),f.argmax(1),48)
 N=np.arange(48)[None,:];bounce=first((N>l[:,None])&(c>=low[:,None]*1.005))
 retest=first((N>bounce[:,None])&(c<=low[:,None]*1.0025))
 m['bounce']=(bounce<48).astype(float);m['fail']=((N>bounce[:,None])&(c<low[:,None])).any(1).astype(float)
 def sell(idx):return (u*dn*(N<=idx[:,None])*(N>idx[:,None]-3)).sum(1)
 m['second']=np.where(retest<48,np.log((1+sell(l))/(1+sell(retest))),0.)
 m['test']=(retest<48).astype(float)
 b=v.argmax(1);m['hhi']=((v/v.sum(1)[:,None])**2).sum(1)*(c[:,-1]/c[ix,b]-1)*1e4
 b=v[:,:42].argmax(1);m['drift']=(c[ix,b+6]/c[ix,b]-1)*1e4
 m=m.reindex(x.index).astype(float)
 y=m.rolling(5).sum();w=m.rolling(2).sum();short=w.neg/w.bear
 out=pd.DataFrame(index=x.index)
 out['P01']=y.neg/y.bear;out['P02']=short.shift(3)-short
 out['P03']=y[['6','12','24']].mean(axis=1)/5
 out['P04']=np.log((y.pos/y.bull)/out.P01)
 out['P05']=y.cost/5;out['P06']=y.second/y.test.clip(lower=1)
 out['P07']=y.hhi/5;out['P08']=y.drift/5
 out['P09']=(y.fail+1)/(y.bounce+2);out['P10']=y.adj/y.bear
 for f in ['6','12','24','miss','test','bounce']:out['aux'+f]=y[f]/5
 out.loc[y.bear.isna(),:]=np.nan
 out.loc[pd.Series(np.isfinite(peers).any(0).all(1),index=d).reindex(x.index).rolling(5).sum()!=5,"P10"]=np.nan
 return out.replace([np.inf,-np.inf],np.nan)
def run():
 E=read('events.csv').drop(columns=P)
 E=E.merge(s[['code','date','pull']].rename(columns={'date':'signal'}),on=['code','signal'],validate='1:1')
 allx=[];ck=read('checks.csv').query('step<=3').copy()
 for k,x in a.items():
  z=build(k)
  if k==T:
   for t in ['2023-02-15','2026-09-10','2026-10-28','2026-11-19']:
    f=build(k,rs[k].index.get_loc(t)+1);pd.testing.assert_frame_equal(z.loc[:t],f.loc[:t])
  z['r5']=x.C.pct_change(5);z['r20']=x.C.pct_change(20);z['vol']=x.r1.rolling(20).std();z['amt']=x.amount/x.amount.shift().rolling(20).mean()
  z['code']=k;z['signal']=x.index;allx.append(z)
 A=pd.concat(allx,ignore_index=True)
 E=E.merge(A,on=['code','signal'],validate='1:1')
 E['forward20']=[a[t.code].C.iloc[t.i+19]/a[t.code].O.iloc[t.i]-1 if pd.notna(t.end20) else np.nan for t in E.itertuples()]
 base='r5 r20 vol amt pull G'.split();ok=E[base+fac].notna().all(1)
 E['y']=E.label.map({1:1,-1:0})
 for y in range(2021,2027):
  for h in sorted(set(g.values())):
   tr=E[ok&(E.group!=h)&(E.code!=T)&(E.end20<str(y))&E.y.notna()]
   te=E[ok&(E.group==h)&E.signal.str.startswith(str(y))]
   if len(tr)<60 or te.empty:continue
   assert tr.code.nunique()==15 and not set(tr.code)&set(te.code)
   E.loc[te.index,'trainN']=len(tr);E.loc[te.index,'lastTrain']=tr.end20.max()
   for nm,cols in [('B',base),('F',base+fac)]+[(p,base+[p]) for p in fac]:
    X=tr[cols];mu=X.mean();sd=X.std().replace(0,1)
    clf=LogisticRegression(C=10/len(tr),max_iter=500,tol=1e-9).fit(((X-mu)/sd).clip(-5,5),tr.y)
    E.loc[te.index,'p'+nm]=clf.predict_proba(((te[cols]-mu)/sd).clip(-5,5))[:,1]
 ck=ck[['code','signal','day','step','V']].merge(A[['code','signal','P01','P05']].rename(columns={'signal':'day'}),on=['code','day']).merge(E[['code','signal','P01','P05']],on=['code','signal'],suffixes=('','old'))
 ck['act']=(ck.V==1)&(ck.P01<ck.P01old)&(ck.P05<ck.P05old)
 steps=ck[ck.act].groupby(['code','signal']).step.min()
 E['J']=[min(t.j,t.i+steps.get((t.code,t.signal),20)) for t in E.itertuples()]
 assert (E.J>=E.V).all()
 E['Jdate']=[a[t.code].index[t.J] if t.J<len(a[t.code]) else None for t in E.itertuples()]
 E['Jrate']=[.9985*a[t.code].O.iloc[t.i]/a[t.code].O.iloc[t.J]-1 if t.J<len(a[t.code]) else np.nan for t in E.itertuples()]
 E.to_csv('pred.csv',index=False);ck.to_csv('decision.csv',index=False)
if __name__=='__main__':run()

````
