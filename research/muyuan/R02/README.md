# R02 · 五分钟卖压及动能

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

用五分钟量价判断冲击、承接和衰竭。分型的确认日和极值日可能不同，必须对照预警时间。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 口径 · 20行 × 1列

```text

实验说明

牧原股份 002714  |  五分钟回放 02   ·   2026-12-10 截止

复算：在解压目录运行 python research.py，依赖 numpy pandas scipy scikit-learn xlsxwriter。输入来源为上一轮 MuyuanReplay.zip 的 data.csv 和 Muyuan_Strategy.zip 中的 input/bars.csv.gz。见 input/data_notes.md 及锁定摘要。代码独立运行，未修改 ALR/AQL。

先读 protocol.txt。A/B/C/D 使用相同有效样本，最早2020-10-20，旧为上轮日线长样本。提前5代表5至20个交易日，提前1代表1至5日，均含端点。预警日不独立；等预算精度取评价期最高10%供比较，不能实时执行。

预测评分从2023年开始。23-25按预测时间分组，标签可在次年成熟，训练始终隔离60日。末60日未入评分，最后可评分日2026-09-09。已知截图极值另做事件诊断，不可用于选参。

分型用多项逻辑回归单独估计两种形态与无信号，再相加。类别1是前一日MA20低于MA60，类别2相反。每个极值不一定对应独立的预警，形态分数包含趋势信息，单类AUC不等于交易成功率。

五分钟相对量为按时槽除以前20日中位数，截于0.1至10。相关系数用对数相对量和五分钟开收对数收益或其绝对值。量价交互用日收益乘以当日量对过去20日均量的对数比。

按五分钟涨跌分类统计相对量份额、同方向累计振幅基点/同向相对量，以及按相对量加权的随后15分钟反向收益基点。后者不跨午休和收盘。均取5日均值，变化是相对前5日均值的差。分位为同期末252日含当日排名。只用五分钟数据无法确认机构。

收盘信号次日开盘。初始40万元，100股买入，估算10%涨跌停同向拒单；佣金单边2.5bp最低5元，滑点2bp，卖印花税2023-08-28前10bp其后5bp。股息税前除权日入账，期末盯市。未计个税、过户费、现金利息、额外冲击和排队，回撤按日收盘。持期0为只按顶警退出，20为另加20日上限。

收益回归与拐点模型相互独立。回归使用10日复权开盘收益，按年预测；加量加入三窗口量比及B新增三项。信号日样本可重叠，事后另补实际账户固定持10日，持仓内和退出当日忽略新单。收益列以小数表示。

显著性为固定预测的循环60日配对分块自助法，未模拟再训练误差。全期含已知截图。过去曾反复研究此股；本轮均为历史探索。

错位诊断为事后检查。把加量账户实际持仓按交易年分别循环平移1万次（含零位移），保留各年在场天数和年内环状次序，比较累计复权开盘毛收益，期末收盘估值。忽略费用，只是时点敏感度，非正式检验。

牧原五分钟第二轮 · 看过旧结果后的探索协议，首算前定稿，不宣称独立盲测

截至2026-12-10，沿用前轮日线和五分钟快照。2023/24/25/26每年重拟合；训练排除年初前60个交易日。2026只诊断，不参与初步证据判定。

主任务：7%收盘反转极值在未来5至20个交易日且在预测后60日内确认。辅助1至5日同口径。评分剔除末60日。仅对已确认事件另做截图核对，含末尾不成熟日。

底顶各分两类，按极值前一日MA20>=MA60分为上行回调底/上行冲高顶，否则下行反转底/下行反弹顶，只在训练标签使用此分类，推理累加两类预测。重叠用最近极值。

A日线为原九特征；B加成交量与价格变化关系（同槽相对量与方向收益、绝对收益相关，日涨跌×异常量）；C在B上加五分钟下跌/上涨量份额、单位相对量价格冲击、同日后续15分钟修复或回吐、动能变化；D同C分型。共同完整行年扩展，标准化后L2逻辑回归C=0.1，训练分数90分位预警。另重建上轮长历史量价作为参照。

D对A为主比较，B对A量价增量。底顶合计4检验，2023-25配对60日块Bootstrap 2000次，双侧中心化p，Holm 5%。辅报分年、等预警预算、漏报及误报。无参优选。

交易按各段40万空仓独立启动，主任务底警买顶警卖，冲突卖优先，最多持有20个交易日，次日开盘，旧费用。另报不限定持期便于对比。上涨下跌同一规则，不增设止损。末日盯市。

另做10日收益Ridge(alpha=100)预测，过去5/10/20日价格收益对照增加成交量、量价交互。标签T+1开至T+11开。比较样本外秩相关、误差、训练最高十分位门槛触发后的收益。仅诊断。

```

### 四组对照 · 121行 × 11列

```text

区间 | 提前 | 方向 | 模型 | 日数 | 基率 | AUC | 预警日 | 命中日 | 精度 | 等预算精度

23-25 | 5 | 底 | A | 727 | 0.2159559834938102 | 0.5664655268745111 | 76 | 22 | 0.2894736842105263 | 0.2465753424657534

全期 | 5 | 底 | A | 894 | 0.2483221476510067 | 0.549066924066924 | 102 | 39 | 0.3823529411764706 | 0.2444444444444444

2023 | 5 | 底 | A | 242 | 0.1983471074380165 | 0.5669029209621993 | 6 | 2 | 0.3333333333333333 | 0.36

2024 | 5 | 底 | A | 242 | 0.3099173553719008 | 0.6547704590818364 | 26 | 9 | 0.3461538461538461 | 0.36

2025 | 5 | 底 | A | 243 | 0.139917695473251 | 0.5111173656065297 | 44 | 11 | 0.25 | 0.12

2026 | 5 | 底 | A | 167 | 0.3892215568862276 | 0.6352941176470589 | 26 | 17 | 0.6538461538461539 | 0.5294117647058824

23-25 | 5 | 底 | B | 727 | 0.2159559834938102 | 0.5212314225053079 | 53 | 14 | 0.2641509433962264 | 0.2465753424657534

```

### 配对检验 · 5行 × 7列

```text

方向 | 对A | 增量 | 下限 | 上限 | p | Holm

底 | B | -0.04523410436920328 | -0.1243255000234428 | 0.02526447937625763 | 0.2458770614692654 | 0.9835082458770614

顶 | B | -0.0160142715723478 | -0.07529773546177311 | 0.04876704571942566 | 0.6296851574212894 | 1

顶 | D | 0.01537493812902169 | -0.07834862924175671 | 0.124439868041563 | 0.751624187906047 | 1

底 | D | 0.02672924349089278 | -0.1540972508976829 | 0.1777555863647775 | 0.7681159420289855 | 1

```

### 拐点与预警 · 63行 × 10列

```text

极值 | 形态 | 收盘 | 确认 | 提前 | A | B | C | D | 旧

2023-02-22 | 上行冲高顶 | 50.9 | 2023-03-10 | 5 | — | 02-06 | 02-03 02-06 | 02-06 | 01-18 01-31 02-01 02-02 02-03

2023-02-22 | 上行冲高顶 | 50.9 | 2023-03-10 | 1 | — | — | — | — | —

```

### 分型 · 9行 × 5列

```text

提前 | 方向 | 类别 | 阳性日 | AUC

5 | 底 | 1 | 125 | 0.6927176079734219

5 | 底 | 2 | 32 | 0.2890287769784173

```

### 衰减与承接 · 125行 × 16列

```text

极值 | 形态 | 提前 | 观测 | 跌量占比变化分位 | 跌冲击变化分位 | 跌后反向分位 | 涨量占比变化分位 | 涨冲击变化分位 | 涨后反向分位 | 跌量占比变化 | 跌冲击变化 | 跌后反向 | 涨量占比变化 | 涨冲击变化 | 涨后反向

2023-02-22 | 上行冲高顶 | 20 | 2023-01-18 | 0.9642857142857143 | 0.2380952380952381 | 0.5317460317460317 | 0.01587301587301587 | 0.5595238095238095 | 0.7023809523809523 | 0.1209510363533006 | -3.750972790283752 | 3.188427196158517 | -0.1421090226991449 | 0.4626659070520116 | 8.668182478657048

2023-02-22 | 上行冲高顶 | 10 | 2023-02-08 | 0.753968253968254 | 0.8333333333333334 | 0.2738095238095238 | 0.4880952380952381 | 0.8412698412698413 | 0.5634920634920635 | 0.04896655200337907 | 3.81138957709509 | -1.041701983882882 | -0.008517975241560949 | 4.670741207092833 | 5.823592267964848

```

### 账户对照 · 37行 × 11列

```text

起始 | 末日 | 持期 | 模型 | 买入 | 卖出 | 盈利 | 在场 | 期末元 | 收益 | 回撤

2023-01-01 | 2025-12-31 | 20 | A | 9 | 8 | 4 | 90 | 421306.8530500005 | 0.05326713262500116 | -0.1339065986283007

2023-01-01 | 2026-12-10 | 20 | A | 14 | 14 | 5 | 142 | 356132.7056400006 | -0.1096682358999985 | -0.291822868427588

```

### 逐笔 · 233行 × 8列

```text

起始 | 持期 | 模型 | 信号日 | 成交日 | 动作 | 开盘 | 往返收益

2023-01-01 | 20 | A | 2023-10-18 | 2023-10-19 | 买 | 35.08

2023-01-01 | 20 | A | 2023-10-19 | 2023-10-20 | 顶警卖 | 32 | -0.08831475450000015

```

### 量价预测 · 13行 × 8列

```text

时期 | 模型 | 日数 | 秩相关 | 平均绝对误差 | 日均样本收益 | 信号数 | 信号后均收益

23-25 | 价格 | 727 | -0.08590428806964891 | 0.04218828508318579 | 0.002824084780475981 | 29 | 0.01477293747862896

全期 | 价格 | 943 | -0.05674764509280631 | 0.04432079563019496 | 0.001285663887777421 | 59 | -0.006079212909497643

```

### 量价账户 · 9行 × 8列

```text

模型 | 截止 | 累计买入 | 盈利平仓 | 持仓 | 期末 | 累计收益 | 累计回撤

价格 | 2023-12-29 | 3 | 1 | 0 | 388173.1204000001 | -0.02956719899999971 | -0.1457834549999998

价格 | 2024-12-31 | 7 | 3 | 0 | 380570.0825500002 | -0.04857479362499939 | -0.1457834549999998

```

### 量价成交 · 74行 × 6列

```text

模型 | 日期 | 动作 | 开盘 | 往返收益 | 期末

价格 | 2023-05-26 | 买 | 42.95 |  | 398611.25425

价格 | 2023-06-09 | 卖 | 40.69 | -0.0543661259999999 | 378253.5496

```

### 错位诊断 · 5行 × 5列

```text

截至年 | 当年在场 | 累计毛收益 | 随机中位 | 随机不低于实际比例

2023 | 110 | -0.002622716009006376 | -0.0754075471944248 | 0.3223677632236776

2024 | 30 | 0.05150881345364958 | -0.0725304824336763 | 0.2308769123087691

```

### 每日回归 · 955行 × 6列

```text

date | 价格 | 价格信号 | 加量 | 加量信号 | 实际

2023-01-03 | 0.007191629229263974 | False | -0.005374828848310257 | False | 0.04261603375527434

2023-01-04 | 0.004874971831802369 | False | -0.003004941524770918 | False | 0.01675392670157061

```

### 预警阈值 · 81行 × 6列

```text

提前 | 方向 | 模型 | 年 | 训练日 | 阈值

5 | 底 | A | 2023 | 478 | 0.6832592623796478

5 | 底 | A | 2024 | 720 | 0.5943297397189358

```

### 每日评分 · 955行 × 53列

```text

date | 5底A | 5底A警 | 5底B | 5底B警 | 5底C | 5底C警 | 5底D | 5底D警 | 5底旧 | 5底旧警 | 5顶A | 5顶A警 | 5顶B | 5顶B警 | 5顶C | 5顶C警 | 5顶D | 5顶D警 | 5顶旧 | 5顶旧警 | 1底A | 1底A警 | 1底B | 1底B警 | 1底C | 1底C警 | 1底D | 1底D警 | 1底旧 | 1底旧警 | 1顶A | 1顶A警 | 1顶B | 1顶B警 | 1顶C | 1顶C警 | 1顶D | 1顶D警 | 1顶旧 | 1顶旧警 | (5, '底')标签 | (5, '顶')标签 | (1, '底')标签 | (1, '顶')标签 | (5, '底', 1) | (5, '底', 2) | (5, '顶', 1) | (5, '顶', 2) | (1, '底', 1) | (1, '底', 2) | (1, '顶', 1) | (1, '顶', 2)

2023-01-03 | 0.5848366045099547 | False | 0.5817055185852105 | False | 0.2569030995961674 | False | 0.2365704503059505 | False | 0.5087083493165608 | False | 0.563745884660074 | False | 0.5580618355201152 | False | 0.5227604498315487 | False | 0.5724851719512185 | False | 0.4514376635419575 | False | 0.2095889574629418 | False | 0.1967681394283157 | False | 0.1695779775602998 | False | 0.1778687594447508 | False | 0.2111990733007323 | False | 0.1402766378076867 | False | 0.1361756766791398 | False | 0.1710838203513108 | False | 0.3032107015786473 | False | 0.114844245697419 | False | 0 | 0 | 0 | 0 | 0.172386969672717 | 0.06418348063323359 | 0.5171650794075112 | 0.05532009254370725 | 0.1406319081139298 | 0.0372368513308211 | 0.2921146205100297 | 0.01109608106861763

2023-01-04 | 0.6083185212773274 | False | 0.6091614286565158 | False | 0.268755286884423 | False | 0.2377470009478689 | False | 0.4807190185190683 | False | 0.5965771498146486 | False | 0.6378417262604409 | False | 0.6791207796032825 | False | 0.7202431018562789 | False | 0.4761535089982717 | False | 0.282617767660257 | False | 0.2750624895022811 | False | 0.2353369307724725 | False | 0.2609344424128721 | False | 0.2217505223733754 | False | 0.1518303396689283 | False | 0.1549628023321323 | False | 0.1902742351095063 | False | 0.3257711672431605 | False | 0.1088735057831028 | False | 0 | 0 | 0 | 0 | 0.16661999020021 | 0.07112701074765888 | 0.6299042042929219 | 0.09033889756335696 | 0.1995733415290334 | 0.06136110088383886 | 0.3078304870386138 | 0.01794068020454674

```

### 因子 · 1493行 × 25列

```text

date | 涨跌5 | 量比5 | 位置5 | 涨跌10 | 量比10 | 位置10 | 涨跌20 | 量比20 | 位置20 | 量价相关 | 量幅相关 | 量价交互 | 跌量占比 | 跌量占比变化 | 跌冲击 | 跌冲击变化 | 跌后反向 | 跌后反向变化 | 涨量占比 | 涨量占比变化 | 涨冲击 | 涨冲击变化 | 涨后反向 | 涨后反向变化

2020-10-20 | -0.07928703134603565 | 0.8426173780886134 | 0.3419801045651568 | 0.05985566718551016 | 1.034170034831756 | 0.5030466568934541 | -0.04134135415333406 | 1.029926361731172 | 0.4735925296385436 | -0.2195428554518987 | 0.2906371273462834 | -0.0009350397666378615 | 0.5724408751006212 | 0.1246422503603595 | 19.09872912012084 | 1.725701936608125 | -1.65129361125898 | -12.54495921164384 | 0.405213995360045 | -0.130950586101852 | 19.65631204678882 | 2.741762527382352 | 12.80438094417283 | 32.15492235415643

2020-10-21 | -0.06358974358974345 | 0.6847998442844432 | 0.3476038264465472 | -0.01297297297297295 | 0.9920512656771547 | 0.4206156590165966 | -0.07203659001397522 | 1.060449221997238 | 0.4327042512502654 | -0.1395349007955249 | 0.2016983854053283 | 0.003688568501707246 | 0.5828625636192646 | 0.1124977174133884 | 19.22325215201129 | 3.066756398416821 | -0.2208757430331295 | -3.519869840035462 | 0.3894800230355243 | -0.124118336960758 | 19.73980503915053 | 5.50550126410992 | 12.92329236957684 | 24.88657175695333

```

### 账户路径 · 14173行 × 7列

```text

起始 | 持期 | 模型 | 日期 | 现金 | 股数 | 权益

2023-01-01 | 20 | A | 2023-01-03 | 400000 | 0 | 400000

2023-01-01 | 20 | A | 2023-01-04 | 400000 | 0 | 400000

```

## 来源与复核

原研究包 `Muyuan5m.zip` SHA256 `6eba6b3aad902b27ebbf26d24acbf1e033d020eb39963b5f12e982f74dcfb2e3`

原表 `Muyuan5m.xlsx` SHA256 `f2faba7aec48e735bfcdb06c56052929bb742f6a20018df056537b9da32b042c`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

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

### readme.txt

````text
牧原股份 002714  |  五分钟回放 02   ·   2026-12-10 截止
复算：在解压目录运行 python research.py，依赖 numpy pandas scipy scikit-learn xlsxwriter。输入来源为上一轮 MuyuanReplay.zip 的 data.csv 和 Muyuan_Strategy.zip 中的 input/bars.csv.gz。见 input/data_notes.md 及锁定摘要。代码独立运行，未修改 ALR/AQL。
先读 protocol.txt。A/B/C/D 使用相同有效样本，最早2020-10-20，旧为上轮日线长样本。提前5代表5至20个交易日，提前1代表1至5日，均含端点。预警日不独立；等预算精度取评价期最高10%供比较，不能实时执行。
预测评分从2023年开始。23-25按预测时间分组，标签可在次年成熟，训练始终隔离60日。末60日未入评分，最后可评分日2026-09-09。已知截图极值另做事件诊断，不可用于选参。
分型用多项逻辑回归单独估计两种形态与无信号，再相加。类别1是前一日MA20低于MA60，类别2相反。每个极值不一定对应独立的预警，形态分数包含趋势信息，单类AUC不等于交易成功率。
五分钟相对量为按时槽除以前20日中位数，截于0.1至10。相关系数用对数相对量和五分钟开收对数收益或其绝对值。量价交互用日收益乘以当日量对过去20日均量的对数比。
按五分钟涨跌分类统计相对量份额、同方向累计振幅基点/同向相对量，以及按相对量加权的随后15分钟反向收益基点。后者不跨午休和收盘。均取5日均值，变化是相对前5日均值的差。分位为同期末252日含当日排名。只用五分钟数据无法确认机构。
收盘信号次日开盘。初始40万元，100股买入，估算10%涨跌停同向拒单；佣金单边2.5bp最低5元，滑点2bp，卖印花税2023-08-28前10bp其后5bp。股息税前除权日入账，期末盯市。未计个税、过户费、现金利息、额外冲击和排队，回撤按日收盘。持期0为只按顶警退出，20为另加20日上限。
收益回归与拐点模型相互独立。回归使用10日复权开盘收益，按年预测；加量加入三窗口量比及B新增三项。信号日样本可重叠，事后另补实际账户固定持10日，持仓内和退出当日忽略新单。收益列以小数表示。
显著性为固定预测的循环60日配对分块自助法，未模拟再训练误差。全期含已知截图。过去曾反复研究此股；本轮均为历史探索。
错位诊断为事后检查。把加量账户实际持仓按交易年分别循环平移1万次（含零位移），保留各年在场天数和年内环状次序，比较累计复权开盘毛收益，期末收盘估值。忽略费用，只是时点敏感度，非正式检验。

````

## 完整计算式与实现

### research.py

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
P=[];a=l=0;s=0;trend=C.rolling(20).mean()>=C.rolling(60).mean()
for i,x in enumerate(C):
 if x>C.iloc[a]:a=i
 if x<C.iloc[l]:l=i
 if s>=0 and x<=C.iloc[a]*.93:P.append((a,i,'顶'));s=-1;l=i
 elif s<=0 and x>=C.iloc[l]*1.07:P.append((l,i,'底'));s=1;a=i
def kind(i,k):return ('上行回调底' if k=='底' else '上行冲高顶') if trend.iloc[i-1] else ('下行反转底' if k=='底' else '下行反弹顶')
def span(yr):return D.str.startswith(str(yr))
years=range(2023,2027);early=(D>='2023')&(D<'2026');mature=ids<N-60
score={};warn={};Y={};subs=[];limits=[];subscores={}
for left,right in [(5,20),(1,5)]:
 for k in ['底','顶']:
  y=np.zeros(N,int)
  for i,j,side in reversed(P):
   if side==k and i>right:y[max(0,i-right,j-60):i-left+1]=1+int(trend.iloc[i-1])
  Y[left,k]=(y>0)*1
  for name,cols in [('A',A),('B',B),('C',F),('D',F),('旧',A)]:
   key=(left,k,name);z=score[key]=np.full(N,np.nan);w=warn[key]=np.zeros(N,bool)
   fitok=ok if name!='旧' else ((D>='2016-12-18')&X[A].notna().all(axis=1).values)
   for yr in years:
    tr=fitok&(ids<D.searchsorted(str(yr))-60);te=span(yr)&fitok
    yy=y if name=='D' else Y[left,k]
    model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(X.loc[tr,cols],yy[tr])
    cut=np.quantile(1-model.predict_proba(X.loc[tr,cols])[:,0],.9)
    proba=model.predict_proba(X.loc[te,cols]);z[te]=1-proba[:,0];w[te]=z[te]>=cut
    if name=='D':
     assert proba.shape[1]==3
     for c in [1,2]:subscores.setdefault((left,k,c),np.full(N,np.nan))[te]=proba[:,c]
    limits.append([left,k,name,yr,tr.sum(),cut])
   assert np.isfinite(z[D>='2023']).all()
  for c in [1,2]:
   mask=early&mature;subs.append([left,k,c,(y[mask]==c).sum(),auc(y[mask]==c,subscores[left,k,c][mask])])
names=['A','B','C','D','旧'];metrics=[];cases=[];groups=[('23-25',early),('全期',D>='2023')]+[(str(y),span(y)) for y in years]
for (left,k,nm),z in score.items():
 for title,mask in groups:
  test=mask&mature;u=Y[left,k][test];v=z[test];a=warn[left,k,nm][test]
  metrics.append([title,left,k,nm,len(u),u.mean(),auc(u,v) if len(set(u))>1 else np.nan,a.sum(),u[a].sum(),u[a].mean() if a.any() else np.nan,u[v>=np.quantile(v,.9)].mean()])
for i,j,k in P:
 if D[i]<'2023':continue
 for left,right in [(5,20),(1,5)]:
  row=[D[i],kind(i,k),d.close.iloc[i],D[j],left]
  for name in names:
   hit=ids[(ids>=i-right)&(ids<=i-left)&warn[left,k,name]]
   row.append(' '.join(D[hit].str[5:]) or '—')
  cases.append(row)
def df(rows,head):return pd.DataFrame(rows,columns=head.split())
metrics=df(metrics,'区间 提前 方向 模型 日数 基率 AUC 预警日 命中日 精度 等预算精度')
cases=df(cases,'极值 形态 收盘 确认 提前 A B C D 旧')
print(metrics.query("区间=='23-25'").round(3).to_string(index=False));print(cases.tail(12).to_string(index=False))
print('sub',subs)
from scipy.stats import rankdata
rng=np.random.default_rng(31415);tests=[]
for k in ['底','顶']:
 y=Y[5,k][early];L=len(y)
 idx=((rng.integers(L,size=(2000,13,1))+np.arange(60))%L).reshape(2000,-1)[:,:L]
 Yb=y[idx];p=Yb.sum(axis=1)
 def boot(v):
  ranks=rankdata(v[idx],axis=1)
  return ((Yb*ranks).sum(axis=1)-p*(p+1)/2)/(p*(L-p))
 a=score[5,k,'A'][early];ba=boot(a)
 for n in ['D','B']:
  z=score[5,k,n][early];delta=auc(y,z)-auc(y,a);v=boot(z)-ba
  tests.append([k,n,delta,*np.nanquantile(v,[.025,.975]),(1+np.sum(abs(v-delta)>=abs(delta)))/2001])
tests=df(tests,'方向 对A 增量 下限 上限 p').sort_values('p');tests['Holm']=(tests.p*np.arange(4,0,-1)).cummax().clip(upper=1)
print(tests.round(4))
R=(d.open*d.factor).shift(-11)/(d.open*d.factor).shift(-1)-1
R=R.values;rr=[];reg=pd.DataFrame(index=D)
for tag,cols in [('价格',A[::3]),('加量',A[::3]+A[1::3]+B[9:])]:
 z=np.full(N,np.nan);w=np.zeros(N,bool)
 for yr in years:
  tr=ok&(ids<D.searchsorted(str(yr))-60);te=ok&span(yr)
  m=make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(X.loc[tr,cols],R[tr])
  z[te]=m.predict(X.loc[te,cols]);w[te]=z[te]>=np.quantile(m.predict(X.loc[tr,cols]),.9)
 reg[tag]=z;reg[tag+'信号']=w
 for title,mask in groups:
  t=mask&np.isfinite(R);u=t&w
  rr.append([title,tag,t.sum(),spearmanr(z[t],R[t]).statistic,abs(R[t]-z[t]).mean(),R[t].mean(),u.sum(),R[u].mean() if u.any() else None])
reg['实际']=R
rr=df(rr,'时期 模型 日数 秩相关 平均绝对误差 日均样本收益 信号数 信号后均收益');print(rr.round(4).to_string(index=False))
tr=[];rpt=[];eqs=[]
for date in ['2023-01-01','2026-01-01']:
 for limit in [20,0]:
  for nm in names+['持有']:
   start=D.searchsorted(date);cash=400000;q=0;entry=0;eq=[cash];wins=buys=exits=held=0
   for i in range(start,N):
    if date=='2023-01-01' and D[i][:4]=='2026' and nm!='持有':pass
    x=d.iloc[i];op=x.open;cash+=q*x['div'];act='';ret=None
    assert x.split==1
    B0=nm=='持有' or warn[5,'底',nm][i-1];S0=nm!='持有' and warn[5,'顶',nm][i-1]
    if not q and B0 and not S0 and op<round(x.ref*1.1,2):
     before=cash;q=int(cash/(100*op*1.0005))*100;amt=q*op;cash-=amt*1.0002+max(5,amt*.00025);act='买';entry=i;buys+=1
    elif q and nm!='持有' and (S0 or (limit and i-entry>=limit)) and op>round(x.ref*.9,2):
     amt=q*op;cash+=amt*(1-.0002-(.001 if D[i]<'2023-08-28' else .0005))-max(5,amt*.00025);q=0;act='顶警卖' if S0 else '到期卖';ret=cash/before-1;wins+=int(ret>0);exits+=1
    if act:tr.append([date,limit,nm,D[i-1] if nm!='持有' else '期初',D[i],act,op,ret])
    eq.append(cash+q*x.close);held+=int(q>0);eqs.append([date,limit,nm,D[i],cash,q,eq[-1]])
    if i==N-1 or D[i+1][:4]=='2026' and D[i][:4]=='2025':
     rpt.append([date,D[i],limit,nm,buys,exits,wins,held,eq[-1],eq[-1]/400000-1,(np.array(eq)/np.maximum.accumulate(eq)-1).min()])
tx=df(tr,'起始 持期 模型 信号日 成交日 动作 开盘 往返收益')
rep=df(rpt,'起始 末日 持期 模型 买入 卖出 盈利 在场 期末元 收益 回撤')
print(rep.query("起始=='2023-01-01'").round(4).to_string(index=False))
print(tx.query("起始=='2023-01-01' and 持期==20 and 模型=='D'").round(4).to_string(index=False))
print(metrics.query("提前==5 and 模型=='D'"))
# Extra diagnostics only. Forward 10-session trading, overlapping signals ignored.
extra=[];fills=[]
for tag in ['价格','加量']:
 cash=400000;q=0;eq=[cash];nb=nw=0
 for i in range(D.searchsorted('2023'),N):
  x=d.iloc[i];op=x.open;cash+=x['div']*q;act='';ret=None
  if q and i-entry>=10 and op>round(x.ref*.9,2):
   amt=q*op;cash+=amt*(1-.0002-(.001 if D[i]<'2023-08-28' else .0005))-max(5,amt*.00025);q=0;act='卖';ret=cash/before-1;nw+=int(ret>0)
  elif not q and reg[tag+'信号'].iloc[i-1] and op<round(x.ref*1.1,2):
   before=cash;entry=i;q=int(cash/(100*op*1.0005))*100;amt=q*op;cash-=amt*1.0002+max(5,amt*.00025);act='买';nb+=1
  eq.append(cash+q*x.close)
  if act:fills.append([tag,D[i],act,op,ret,eq[-1]])
  if i==N-1 or D[i][:4]!=D[i+1][:4]:extra.append([tag,D[i],nb,nw,q,eq[-1],eq[-1]/400000-1,(np.array(eq)/np.maximum.accumulate(eq)-1).min()])
extra=df(extra,'模型 截止 累计买入 盈利平仓 持仓 期末 累计收益 累计回撤')
fills=df(fills,'模型 日期 动作 开盘 往返收益 期末')
print(extra.round(4).to_string(index=False));print(fills.query("模型=='加量' and 日期>='2026'").round(4).to_string(index=False))
cols=['跌量占比变化','跌冲击变化','跌后反向','涨量占比变化','涨冲击变化','涨后反向']
hist=X[cols].rolling(252,min_periods=120).rank(pct=True)
obs=[]
for i,j,k in P:
 if D[i]<'2023':continue
 for lag in [20,10,5,1]:
  obs.append([D[i],kind(i,k),lag,D[i-lag],*hist.iloc[i-lag],*X[cols].iloc[i-lag]])
obs=df(obs,'极值 形态 提前 观测 '+' '.join([c+'分位' for c in cols]+cols))
print(obs.query('提前==1').tail(6).round(2).to_string(index=False))
print(obs.query("极值<'2026' and 提前==1").groupby('形态').agg({'极值':'count',**{c+'分位':'median' for c in cols}}).round(2))
print(tx.query("模型=='C' and 持期==20 and 起始<'2026'"))
print('涨跌首尾检查',D[ok][0],D[mature][-1]);print('R',reg.loc['2026-06-01':].query('加量信号').index)
# Post-run timing diagnostic: circularly rotate the actual position by trading year.
heldmask=np.zeros(N)
for _,v in fills.query("模型=='加量'").iterrows():
 heldmask[D.searchsorted(v.日期):]=int(v.动作=='买')
oo=np.log((d.open*d.factor).shift(-1)/(d.open*d.factor));oo.iloc[-1]=np.log(d.close.iloc[-1]/d.open.iloc[-1])
sim=np.zeros(10000);real=0;diag=[]
for yr in years:
 t=span(yr);m=heldmask[t];r=oo.values[t];real+=m@r
 z=np.array([np.roll(m,i)@r for i in range(len(m))]);sim+=rng.choice(z,len(sim))
 diag.append([yr,int(m.sum()),np.expm1(real),np.expm1(np.median(sim)),(1+(sim>=real).sum())/10001])
diag=df(diag,'截至年 当年在场 累计毛收益 随机中位 随机不低于实际比例');print(diag)
daily=pd.DataFrame(index=D)
for key,z in score.items():
 nm=''.join(map(str,key));daily[nm]=z;daily[nm+'警']=warn[key]
for key,z in Y.items():daily[str(key)+'标签']=np.where(mature,z,np.nan)
for key,z in subscores.items():daily[str(key)]=z
print('micro',obs.query("极值>='2026-08' and 提前==1").iloc[:,:10].round(4).to_string(index=False))
print(fills.query("模型=='加量'").往返收益.nlargest(4))
notes=open('readme.txt').read().splitlines()+open('protocol.txt').read().splitlines()
tables={'口径':pd.DataFrame({'实验说明':notes}),'四组对照':metrics,'配对检验':tests,'拐点与预警':cases,'分型':df(subs,'提前 方向 类别 阳性日 AUC'),'衰减与承接':obs,'账户对照':rep,'逐笔':tx,'量价预测':rr,'量价账户':extra,'量价成交':fills,'错位诊断':diag,'每日回归':reg.loc['2023':].reset_index(),'预警阈值':df(limits,'提前 方向 模型 年 训练日 阈值'),'每日评分':daily.loc['2023':].reset_index(),'因子':X.loc[ok].reset_index(),'账户路径':df(eqs,'起始 持期 模型 日期 现金 股数 权益')}
with pd.ExcelWriter('Muyuan5m.xlsx',engine='xlsxwriter') as wr:
 book=wr.book;header=book.add_format({'bg_color':'#103552','font_color':'white','bold':True});fmt=book.add_format({'num_format':'0.0000'});pct=book.add_format({'num_format':'0.00%'});wrap=book.add_format({'text_wrap':True,'valign':'vcenter'})
 for tab,data in tables.items():
  data.to_excel(wr,sheet_name=tab,index=False);ws=wr.sheets[tab];ws.freeze_panes(1,1 if tab!='口径' else 0);ws.set_zoom(85);ws.set_default_row(20);ws.set_row(0,29);ws.write_row(0,0,list(data),header)
  if tab=='口径':ws.set_column(0,0,122,wrap);ws.set_default_row(54);continue
  ws.autofilter(0,0,len(data),len(data.columns)-1)
  for i,c in enumerate(data.columns):
   ws.set_column(i,i,43 if tab=='拐点与预警' and i>=5 else 18,pct if c in '收益 回撤 累计收益 累计回撤 往返收益 基率 精度 等预算精度 信号后均收益 平均绝对误差 日均样本收益 累计毛收益 随机中位 随机不低于实际比例'.split() else fmt if data[c].dtype==float else None)

````
