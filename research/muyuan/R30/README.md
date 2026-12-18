# R30 · 卖后纠错

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

加入卖后1至3日修复确认。信号期与检验期分离，核算提前接回的追价损失。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001) · [evidence.tar.xz.002](evidence.tar.xz.002)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究结论 · 11行 × 2列

```text

30  /  牧原股份     卖出后3日内接回的代价     ·     40万元连续账户

结论 | 减少极端踏空有证据。区分趋势反转、稳定增收降回撤的证据不足。28项检验均未通过Holm校正。

主期 2023.01—2025.08 | V比R多700股、收益高9.29个百分点、回撤收窄2.70个百分点。持有收益18.13%，仍高于V的13.37%。

20股主期 | V改善19只的配对尾部损失，只有3只同时改善收益和回撤。四个行业固定样本，非全市场。

三例 | V在10月30日接回，但9月和11月都接早。三例页按独立机会计算，近期流水展示真实模拟持仓约束。

H / R / G | 持有 / 卖一半等跌3%或20日 / 只卖上行效率衰减的信号。G为历史案例已知的对照。

C / C2 / V | 收盘超过卖价和昨收 / 延后一天开始 / C另要求站上日内均价且跑赢同行。卖出当天算第一天，次开成交。

D / M / A / S | 日线岭回归 / 加分钟特征 / 卖25%等回调 / 卖25%用M。无分钟时V、D、M沿用R，S沿用A。

时间窗口 | 每窗单独起投。十年始于2016-12-09，分钟始于2020-09-01，近期始于2026-07-31。牧原止于2026-12-10。

账户与尾损 | 股数不含现金，等值股含现金。最差一成按卖出部分换股率计算，严重为损失至少10%。回撤以负值表示。

数据与验证 | 案例曾被观察。分钟数据仅覆盖部分年份。20股分钟止于2026-08-06。统计定义、12项公式及局限见压缩包README.md。

```

### 牧原账户 · 82行 × 16列

```text

每窗40万元连续回放   |   成本倍数仅作用于佣金和滑点

窗口 | 成本倍数 | 规则 | 起始 | 截止 | 卖出次数 | 跳过次数 | 受限次数 | 费用元 | 平均仓位 | 期末股数 | 现金元 | 资产元 | 等值股 | 收益 | 最大回撤

主期 | 1 | H | 2023-01-03 | 2025-08-29 | 0 | 0 | 0 | 178.0056 | 0.9682556123913236 | 8200 | 21861.36404000002 | 472533.36404 | 8597.76863245997 | 0.1813334101000001 | -0.360215115377803

主期 | 1 | R | 2023-01-03 | 2025-08-29 | 18 | 12 | 0 | 4908.361750000001 | 0.8063947096804898 | 7500 | 4132.594330000022 | 416332.59433 | 7575.19276437409 | 0.040831485825 | -0.3756576157450415

主期 | 1 | G | 2023-01-03 | 2025-08-29 | 8 | 3 | 0 | 2652.05875 | 0.9126992281616084 | 8800 | 3901.753480000072 | 487549.7534800001 | 8870.992603347891 | 0.2188743837000002 | -0.33758733414961

主期 | 1 | C | 2023-01-03 | 2025-08-29 | 27 | 3 | 0 | 7341.985049999997 | 0.904016270083617 | 8300 | 4342.519800000009 | 460510.5198 | 8379.012368995633 | 0.1512762995000001 | -0.3583444706052902

主期 | 1 | C2 | 2023-01-03 | 2025-08-29 | 29 | 1 | 0 | 8037.598699999999 | 0.9030490730993768 | 8500 | 1660.057059999963 | 468820.05706 | 8530.204822780202 | 0.1720501426499998 | -0.3624843961353959

主期 | 1 | V | 2023-01-03 | 2025-08-29 | 27 | 3 | 0 | 7345.926050000002 | 0.871208641590831 | 8200 | 2815.334080000146 | 453487.3340800002 | 8251.225147016015 | 0.1337183352000004 | -0.3486825920733772

```

### 三例 · 5行 × 11列

```text

同一卖点假设可执行   |   扣统一0.15%摩擦，未计整手

预警 | 卖出 | G允许卖 | R接回 | R换股率 | C接回 | C换股率 | V接回 | V换股率 | M接回 | M换股率

2026-09-10 | 2026-09-11 | 1 | 2026-09-28 | 0.038805968301139 | 2026-09-15 | -0.0144035479323308 | 2026-09-15 | -0.0144035479323308 | 2026-09-14 | -0.0059956161137441

2026-10-28 | 2026-10-29 | 0 | 2026-11-26 | -0.0862074116305586 | 2026-10-30 | -0.0183781234688877 | 2026-10-30 | -0.0183781234688877 | 2026-10-30 | -0.0183781234688877

2026-11-19 | 2026-11-20 | 1 | 2026-12-01 | 0.0397116745283019 | 2026-11-23 | -0.009798405211141 | 2026-11-23 | -0.009798405211141 | 2026-11-23 | -0.009798405211141

```

### 近期流水 · 70行 × 9列

```text

原价成交   |   分红送转反映在余额中

规则 | 信号 | 日期 | 操作 | 价格 | 股数变化 | 费用 | 持股 | 现金

H |  | 2026-07-31 | 初买 | 39 | 10200 | 179.01 | 10200 | 2020.989999999991

```

### 十年流水 · 1782行 × 9列

```text

原价成交   |   分红送转反映在余额中

规则 | 信号 | 日期 | 操作 | 价格 | 股数变化 | 费用 | 持股 | 现金

H |  | 2016-12-09 | 初买 | 25.2 | 15800 | 179.1720000000001 | 15800 | 1660.82799999998

```

### 主期流水 · 446行 × 9列

```text

原价成交   |   分红送转反映在余额中

规则 | 信号 | 日期 | 操作 | 价格 | 股数变化 | 费用 | 持股 | 现金

H |  | 2023-01-03 | 初买 | 48.24 | 8200 | 178.0056 | 8200 | 4253.994400000025

```

### 账户闭合交易 · 56行 × 6列

```text

卖出部分换股率   |   合计差异不可当作账户收益

窗口 | 规则 | 笔数 | 均值 | 最差一成 | 严重次数

主期 | R | 18 | -0.0147410569157121 | -0.1270764398239313 | 1

```

### 配对候选 · 38行 × 11列

```text

卖出部分换股率   |   合计差异不可当作账户收益

窗口 | 规则 | 笔数 | 均值 | 最差一成 | 严重次数 | 提前次数 | 改善次数 | 恶化次数 | 正差合计 | 负差合计

主期 | R | 30 | -0.0040839574255866 | -0.1085604223508142 | 1 | 0 | 0 | 0 | 0 | 0

```

### 跨股汇总 · 47行 × 11列

```text

20只股票各自模拟   |   差值为正表示改善，尾损按同一候选

窗口 | 规则 | 参照 | 平均收益差 | 中位收益差 | 增收只数 | 平均回撤差 | 改善回撤 | 同时改善 | 平均尾部差 | 改善尾部

主期 | A | R | 0.0115718645756788 | -0.0028258860231785 | 9 | -0.0196568634790529 | 2 | 2

```

### 逐股 · 902行 × 10列

```text

20股复权份额模拟   |   回撤差为正表示回撤收窄

窗口 | 代码 | 股票 | 行业 | 规则 | 参照 | 收益差 | 回撤差 | 等值股增幅 | 尾部差

主期 | 000630 | 铜陵有色 | 金属 | H | R | 0.105694606021306 | -0.0372966992243765 | 0.0729673812502833

```

### 窗口外验证 · 50行 × 12列

```text

起算点重置后10日先到±3%   |   均值和中位数按第10日收盘收益

样本 | 窗口 | 规则 | 起算点 | 触发 | 样本数 | 先涨 | 先跌 | 未决 | 均值 | 中位数 | 换股率差

牧原 | 主期 | C | 第四日 | 1 | 18 | 10 | 6 | 2 | 0.0067188153828092 | 0.0055114350523089 | 0.0067583167755976

```

### 单因子 · 34行 × 6列

```text

预警日原值排序   |   0.50为随机水平，不按结果翻转方向

样本 | 窗口 | 因子 | 先涨 | 先跌 | 原方向AUC

牧原 | 主期 | P01 | 13 | 12 | 0.5256410256410257

```

### 统计 · 30行 × 8列

```text

账户为日收益差，因子为平方误差降幅   |   区间未经多重校正

样本 | 检验 | 行数 | 改善 | 下界 | 上界 | 原始p | Holm校正p

牧原 | P02-B | 79 | 0.0272531827080236 | 0.0028254731604284 | 0.0524717491782109 | 0.0183963207358528 | 0.5150969806038792

```

### 覆盖 · 23行 × 10列

```text

分钟天数按每个交易日48根计算

代码 | 股票 | 行业 | 日线起 | 日线止 | 日线天数 | 分钟起 | 分钟止 | 分钟天数 | 完整因子日

000630 | 铜陵有色 | 金属 | 2015-01-05 | 2026-12-10 | 2737 | 2020-07-01 | 2026-08-06 | 1471 | 1452

```

## 来源与复核

原研究包 `Muyuan_R30.zip` SHA256 `7e35437156305d2309ffd89c31e74d349ef0ef5e2a726dc04230a1fd8753509e`

原表 `Muyuan_R30.xlsx` SHA256 `5d6202844750e8e30f259fe1b144c1af140a402dfd3570604be4b770944ffd5b`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.md

````text
# 第30轮｜卖错后能否及时接回

40万元单股研究账户，数据截止2026-12-10。结论为历史模拟。V降低特大踏空频次，尚不能识别资金意图或稳定增加收益。保持研究状态。未修改ALR、AQL交易逻辑。

## 怎样读结果

- 先看工作簿主期、后段和对照。各窗口各投40万元，窗口内持续持有和结算，不重置每笔本金。主期为2023-01-03至2025-08-29。后段从2025-09-01起，延长从主期起点连续算到末日，近期从2026-07-31起。十年从2016-12-09起，分钟从2020-09-01起。牧原止于12月10日，非十年的其他股票最晚到2026-08-06。主期和后段均有前轮研究接触，不能当全新盲测。固定20股含幸存者和行业选择偏差。
- H买入持有，R顶部预警次开卖一半，按复权卖出价回落3%收盘确认后次开买，最迟卖出后第20个交易日开盘买。持有现金等待时不再卖，接回当天收盘可再发卖出指令。上一轮5%波段与2%回落确认、同段5日冷却的信号固定在signals.csv，只读顶部标记、日期、身份和G，不使用其中任何未来表现。G仅当本轮上行效率低于上一同向波段才卖，其余同R。G为已看过案例的事后参照，十年收益高但主期20股收益跑赢仅9只，不能据此选优。
- C在卖出当天到第3个交易日收盘高于卖价和昨收，次开接回。C2改为第2到4日。V再要求收盘高于五分钟开收中点按量加权均价、复权涨幅强于同行等权。D和M在预计提前接回的股数增益为正时次开接回，不要求价格先突破。A与S首卖25%，分别用R和M，余下持股不再卖第二档。R的3%触发优先。无分钟时V、D、M回退R，S回退A。D和M同窗比较。主动接回动用全部可用现金。
- 牧原逐日原价、100股取整、现金分红按档案除权日入账和送转四舍五入，不扣红利税，不计现金利息。持有组分红留现金。佣金万2.5最低5元，单边滑点万2按费用，卖出印花税假定2023-08-28前千1、以后万5。压力组只翻倍佣滑。昨参考价上下10%限制，开盘封涨不买顺延、封跌不卖跳过。未仿真排队、流动性和分红到账时差。20股按复权可分割份额、比例佣滑税费、无最低佣金和涨跌停模拟，供迁移判断，不能把复权份额当实际手数。日收益缺日按0计。期末不强平，等值股包含现金。
- 最差一成取向上取整笔数。统一卖出部分换股率为0.9985×复权卖价/复权接回价−1，严重为不高于−10%。账户影响按半仓约为该比例一半。该诊断统一摩擦，与实际流水费用分开。realized及pairs取账户真实发生且闭合的模拟交易，tails取每个满20日的同一候选，允许重叠。前者受交易机会变化影响，后者可配对。10月一例未达到严重阈值。
- 主期牧原V比R多700股，收益提高9.29个百分点，回撤收窄2.70个百分点，仍落后持有。后段V收益−20.32%，R为−21.97%，但V最大回撤39.49%，R为36.29%。全分钟76个候选中V提前37次，17次增益、20次损失，提前组平均较等待少0.26个百分点。主期20股19只最差一成改善，收益与回撤同时改善3只。少数大亏被压缩，经常以较差价格重买，持续暴露于下行。不能把纠错次数当预测成功次数。

## 12项及数据时点

P01至P07基于5分钟开收收益及成交量，按同一时段过去20日成交量中位数归一，至少10日。斜率为近5个交易日等距最小二乘斜率。均为代理量，不能识别机构或真实主动买卖。

1. P01 每日正收益之和除以上涨根相对量总和，再取斜率。
2. P02 最近2日对前3日上涨相对量均值比减成交重心均值比。以量代额，跨日金额变化未单独识别。
3. P03 最大相对量阳线开至日收的变化除以该根实体，截断±5取5日均值，只代表收盘保留。
4. P04 上述阳线后首次跌破其收价到重新站回的根数，未恢复截到收盘，未跌破记0，取斜率。尾盘可观察时间短。
5. P05 阴线量占比斜率，下降对应卖压减弱假说。
6. P06 日内成交量前四分之一的根按量加权收盘价取对数斜率。
7. P07 日内最低收盘后第一串连续阳线正收益和除相对量和，无反弹记0，取5日均值。
8. P08 三日复权收益减同行等权收益，剔除自身与牧原，上港归航运。
9. P09 对比C、C2的失效确认时间。checks的step=1为卖出日，4仅供C2。
10. P10 V增加成本重心与同行强度。三例比较用同一候选；若账户尚未接回，就不能执行该卖点。
11. P11 B输入检查序号、卖价偏离、日收益、开收收益、20日波动和成交额相对过去20日均值。D加P08，M再加前7项。标签为按R买入开盘价除以下一开盘价减1，均复权。年度逐行业剔除目标行业与牧原，仅其余15股，退出早于当年，至少30检查行，标准化限幅5，岭惩罚0.1倍行数。每次只执行首个满足条件的动作。D与M共用完整特征样本。
12. P12 A、S检验缩小卖量与纠错，分别核算极端损失和账户收益。没有按三个案例搜索参数。

## 统计与复现

主期检查行允许重叠，误差改善为相对基准的平方误差降幅。五项账户检验以日净收益差为对象，20股用同日等权差。60日循环块同步抽取5000次，单侧居中检验，区间为未校正百分位；28项Holm后均未过0.05。既往轮次多重探索未被本次校正消除。尾部、分行业、AUC及后段仅描述。class从卖价起10收盘看先到±3%，与触发期重叠。forward的第四日统一从第4天开盘重新计算10日，行动日按实际触发下次开盘，未触发取第四日。触发组与未触发组均为条件统计，非随机因果比较。AUC直接用预警日原始值区分先涨与先跌，忽略未决，不翻转方向。涨跌标签不代表长趋势或操盘意图。

在解压目录安装requirements.txt，依次执行 sha256sum -c lock、python model.py、python account.py、python stats.py、python audit30.py、python forward.py、python book30.py。lock记录方案与行情哈希。source.txt及data_notes.md为继承的来源说明，原说明中上游重建文件未重复打包，本包直接从冻结日线、分钟数组和信号复现。分钟早期部分极值有差异，本轮仅用开收及量。已校验数据摘要、交易交替、股份与送转、现金非负和训练标的数。未另行向交易所逐笔复核。固定规则在事件表先算首个可执行日，账户仅到达该日才执行，未来收益不参与决策。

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
events=read('events.csv')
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
   for h in 'H R G C C2 V D M A S'.split():
    frac=.25 if h in ['S','A'] else .5
    algo={'S':'M','A':'R','G':'R'}.get(h,h)
    q=0;cash=400000;wait=None;sig='';prev=400000;nav=[];ex=[];sold=skipped=blocked=0;fees=0
    for i in range(lo,hi):
     day=d[i];p=O[i]
     if real:cash+=q*div[i];q=round(q*split[i])
     def fee(val,sell):return (max(5 if real else 0,val*.00025)+val*.0002)*cost+val*(.001 if day<'2023-08-28' else .0005)*sell
     evnt=ev.get(i) if i>lo and h!='H' else None
     if evnt and h=='G' and not evnt.G:evnt=None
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

### audit30.py

````python
from model import *
z=read('accounts.csv');t=read('tails.csv');l=read('ledger.csv');e=read('events.csv');b=read('checks.csv')
assert not l.duplicated(['window','code','rule','cost','date']).any()
assert (b.stocks.dropna()==15).all() and (b.loc[b.step==4,'pM'].isna()).all()
assert (z.value>0).all() and z.cash.min()>-.001
out=[];hist=[];pairs=[]
for w in z.window.unique():
 for k in a:
  if w=='近期' and k!=T:continue
  x=z[(z.code==k)&(z.window==w)&(z.cost==1)].set_index('rule');y=t[(t.code==k)&(t.window==w)].set_index('rule')
  for h in x.index:
   u=l[(l.window==w)&(l.code==k)&(l.cost==1)&(l.rule==h)]
   mult=raw.split.cumprod().loc[u.date].values if k==T else 1.
   assert np.allclose((u.delta/mult).cumsum()*mult,u.shares,atol=2)
   assert u.act.tolist()==(['初买']+['卖出','接回']*len(u))[:len(u)]
   v=u[u.act=='卖出'].merge(u[u.act=='接回'],on='signal')
   O=a[k].O
   r=.9985*O.loc[v.date_x].values/O.loc[v.date_y].values-1
   if len(v):
    for sig,ds,db,r0 in zip(v.signal,v.date_x,v.date_y,r):pairs.append([w,k,h,sig,ds,db,r0])
    hist.append([w,k,h,len(r),r.mean(),np.sort(r)[:int(np.ceil(len(r)*.1))].mean(),sum(r<=-.1)])
   if k==T or h=='R':continue
   ref='A' if h=='S' else 'R';u=x.loc[h];v0=x.loc[ref]
   out.append([w,k,names[k],g[k],h,ref,u.ret-v0.ret,u.dd-v0.dd,u.value/v0.value-1,y.at[h,'worst']-y.at['R','worst'] if h in y.index else np.nan])
def save(rows,f,n):
 x=pd.DataFrame(rows,columns=n.split());x.to_csv(f+'.csv',index=False);return x
cross=save(out,'cross','window code name sector rule ref retDiff ddDiff eqDiff tailDiff')
hist=save(hist,'realized','window code rule n mean worst severe')
save(pairs,'pairs','window code rule signal sell buy rate')
summary=[]
for (w,h),q in cross.groupby(['window','rule']):
 summary.append([w,h,q.ref.iloc[0],q.retDiff.mean(),q.retDiff.median(),sum(q.retDiff>0),q.ddDiff.mean(),sum(q.ddDiff>0),sum((q.ddDiff>0)&(q.retDiff>0)),q.tailDiff.mean(),sum(q.tailDiff>0) if q.tailDiff.count() else np.nan])
sm=save(summary,'summary','window rule ref avgRet medianRet win avgDD safer both avgTail tailWins')
print(sm.query('window in ["主期","分钟"] and rule in ["G","V","C","M","S"]').round(4).to_string(index=False))
print(hist.query("code==@T and window in ['分钟','十年'] and rule in ['R','C','G','M','V']").round(4).to_string(index=False))
rows=[]
for real in [True,False]:
 for w in ['主期','分钟']:
  low,hi=('2023-01-03','2025-08-29') if w=='主期' else ('2020-09-01','2026-12-10' if real else '2026-08-06')
  q=e[((e.code==T)==real)&(e.signal>=low)&(e.end20<=hi)]
  for h in ['G','C','V','M']:
   flag=q.G==0 if h=='G' else q[h]<q.j
   for val in [True,False]:
    f=q[flag==val]
    rows.append(['牧原' if real else '20股',w,h,int(val),len(f),sum(f.label==1),sum(f.label==-1),sum(f.label==0),f.Rrate.mean(),(f[h+'rate']-f.Rrate).mean() if h!='G' else -f.Rrate.mean()])
c=save(rows,'class','sample window rule cancel n up down undecided waitGain change')
print(c.query('window=="分钟"').round(4).to_string(index=False))
print(z.query('code==@T and cost==2 and window=="主期" and rule in ["R","M","V"]').ret)

````

### book30.py

````python
import pandas as pd,numpy as np,xlsxwriter
T='002714'
def r(s):return pd.read_csv(s+'.csv',dtype={'code':str})
w=xlsxwriter.Workbook('Muyuan_R30.xlsx')
def fmt(**kw):return w.add_format(dict(font_name='Microsoft YaHei',font_size=10,valign='vcenter',**kw))
head=fmt(bg_color='#12334A',font_color='white',bold=True)
sub=fmt(bg_color='#D4EFEB',font_color='#124C51',bold=True)
def sheet(name,df,cols,pct='',note=''):
 s=w.add_worksheet(name);s.hide_gridlines(2);s.freeze_panes(2,2);s.set_tab_color('#15877D')
 labels=cols.split();assert len(labels)==len(df.columns),name
 s.merge_range(0,0,0,len(labels)-1,note,head);s.set_row(0,30);s.write_row(1,0,labels,sub);s.set_row(1,24)
 for j,l in enumerate(labels):s.set_column(j,j,max(14,len(l)*2+4))
 s.autofilter(1,0,len(df)+1,len(labels)-1)
 for i,row in enumerate(df.itertuples(index=False,name=None),2):
  for j,v in enumerate(row):
   if pd.isna(v):continue
   typ='0.00%' if df.columns[j] in pct.split() else '#,##0.00' if isinstance(v,float) and not v.is_integer() else '#,##0'
   s.write(i,j,v,styles[i%2,typ])
 s.set_default_row(19)
styles={(i,t):fmt(bg_color=['#F0F6FA','#FFFFFF'][i],num_format=t) for i in range(2) for t in ['0.00%','#,##0.00','#,##0']}
s=w.add_worksheet('研究结论');s.hide_gridlines(2);s.set_column(0,0,21);s.set_column(1,1,100);s.set_row(0,38);s.merge_range('A1:B1','30  /  牧原股份     卖出后3日内接回的代价     ·     40万元连续账户',head)
for i,(k,v) in enumerate([
('结论','减少极端踏空有证据。区分趋势反转、稳定增收降回撤的证据不足。28项检验均未通过Holm校正。'),
('主期 2023.01—2025.08','V比R多700股、收益高9.29个百分点、回撤收窄2.70个百分点。持有收益18.13%，仍高于V的13.37%。'),
('20股主期','V改善19只的配对尾部损失，只有3只同时改善收益和回撤。四个行业固定样本，非全市场。'),
('三例','V在10月30日接回，但9月和11月都接早。三例页按独立机会计算，近期流水展示真实模拟持仓约束。'),
('H / R / G','持有 / 卖一半等跌3%或20日 / 只卖上行效率衰减的信号。G为历史案例已知的对照。'),
('C / C2 / V','收盘超过卖价和昨收 / 延后一天开始 / C另要求站上日内均价且跑赢同行。卖出当天算第一天，次开成交。'),
('D / M / A / S','日线岭回归 / 加分钟特征 / 卖25%等回调 / 卖25%用M。无分钟时V、D、M沿用R，S沿用A。'),
('时间窗口','每窗单独起投。十年始于2016-12-09，分钟始于2020-09-01，近期始于2026-07-31。牧原止于2026-12-10。'),
('账户与尾损','股数不含现金，等值股含现金。最差一成按卖出部分换股率计算，严重为损失至少10%。回撤以负值表示。'),
('数据与验证','案例曾被观察。分钟数据仅覆盖部分年份。20股分钟止于2026-08-06。统计定义、12项公式及局限见压缩包README.md。')],1):
 s.set_row(i,42);s.write(i,0,k,sub);s.write(i,1,v,fmt(text_wrap=True,bg_color='#F1F6F9' if i%2 else '#FFFFFF'))
a=r('accounts').query('code==@T').drop(columns=['code','name','sector'])
sheet('牧原账户',a,'窗口 成本倍数 规则 起始 截止 卖出次数 跳过次数 受限次数 费用元 平均仓位 期末股数 现金元 资产元 等值股 收益 最大回撤','exposure ret dd','每窗40万元连续回放   |   成本倍数仅作用于佣金和滑点')
e=r('events').query('code==@T and signal>="2026-09-10"')
sheet('三例',e['signal sale G Rdate Rrate Cdate Crate Vdate Vrate Mdate Mrate'.split()],'预警 卖出 G允许卖 R接回 R换股率 C接回 C换股率 V接回 V换股率 M接回 M换股率','Rrate Crate Vrate Mrate','同一卖点假设可执行   |   扣统一0.15%摩擦，未计整手')
l=r('ledger').query('code==@T and cost==1').drop(columns=['code','cost'])
for tag in ['近期','十年','主期']:
 sheet(tag+'流水',l[l.window==tag].drop(columns='window'),'规则 信号 日期 操作 价格 股数变化 费用 持股 现金','','原价成交   |   分红送转反映在余额中')
for f,title in [('realized','账户闭合交易'),('tails','配对候选')]:
 q=r(f).query('code==@T').drop(columns=['code','name','sector'],errors='ignore')
 sheet(title,q,'窗口 规则 笔数 均值 最差一成 严重次数'+(' 提前次数 改善次数 恶化次数 正差合计 负差合计' if f=='tails' else ''),'mean worst saved lost','卖出部分换股率   |   合计差异不可当作账户收益')
sheet('跨股汇总',r('summary'),'窗口 规则 参照 平均收益差 中位收益差 增收只数 平均回撤差 改善回撤 同时改善 平均尾部差 改善尾部','avgRet medianRet avgDD avgTail','20只股票各自模拟   |   差值为正表示改善，尾损按同一候选')
sheet('逐股',r('cross'),'窗口 代码 股票 行业 规则 参照 收益差 回撤差 等值股增幅 尾部差','retDiff ddDiff eqDiff tailDiff','20股复权份额模拟   |   回撤差为正表示回撤收窄')
sheet('窗口外验证',r('forward'),'样本 窗口 规则 起算点 触发 样本数 先涨 先跌 未决 均值 中位数 换股率差','mean median change','起算点重置后10日先到±3%   |   均值和中位数按第10日收盘收益')
sheet('单因子',r('auc'),'样本 窗口 因子 先涨 先跌 原方向AUC','','预警日原值排序   |   0.50为随机水平，不按结果翻转方向')
sheet('统计',r('stats'),'样本 检验 行数 改善 下界 上界 原始p Holm校正p','gain low high p holm','账户为日收益差，因子为平方误差降幅   |   区间未经多重校正')
sheet('覆盖',r('coverage'),'代码 股票 行业 日线起 日线止 日线天数 分钟起 分钟止 分钟天数 完整因子日','','分钟天数按每个交易日48根计算')
w.close()

````

### forward.py

````python
from model import *
from scipy.stats import mannwhitneyu
e=read('events.csv')
rows=[];auc=[]
for real in [True,False]:
 for w in ['主期','分钟']:
  low,hi=('2023-01-03','2025-08-29') if w=='主期' else ('2020-09-01','2026-12-10' if real else '2026-08-06')
  q=e[((e.code==T)==real)&(e.signal>=low)&(e.end20<=hi)].copy()
  tag='牧原' if real else '20股'
  for p in P:
   u=q.loc[q.label==1,p].dropna();v=q.loc[q.label==-1,p].dropna()
   auc.append([tag,w,p,len(u),len(v),mannwhitneyu(u,v).statistic/len(u)/len(v)])
  for h in ['C','V','M']:
   for flag in [1,0]:
    y=q[(q[h]<q.j)==flag]
    for mode in ['第四日','行动日']:
     labels=[];rr=[];gains=[]
     for t in y.itertuples():
      x=a[t.code];i=t.i+3 if mode=='第四日' or not flag else getattr(t,h)
      z=x.C.values[i:i+10]/x.O.values[i]-1
      labels.append(next((np.sign(j) for j in z if abs(j)>=.03),0));rr.append(z[-1]);gains.append(getattr(t,h+'rate')-t.Rrate)
     rows.append([tag,w,h,mode,flag,len(y),labels.count(1),labels.count(-1),labels.count(0),np.mean(rr),np.median(rr),np.mean(gains)])
x=pd.DataFrame(rows,columns='sample window rule anchor trigger n up down undecided mean median change'.split());x.to_csv('forward.csv',index=False)
pd.DataFrame(auc,columns='sample window factor up down auc'.split()).to_csv('auc.csv',index=False)
print(x.query('rule=="V"').round(4).to_string(index=False))
print(pd.read_csv('auc.csv').pivot(index='factor',columns=['sample','window'],values='auc').round(3))
print(e.query("code==@T and signal>='2026-09-10'")[['signal','Rrate','Vrate','Vdate','Mdate']])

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

### stats.py

````python
from model import *
b=read('checks.csv');e=read('events.csv');paths=read('paths.csv.gz').query("window=='主期'")
d=sorted(paths.date.unique());n=len(d);ids=np.random.default_rng(30).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
out=[]
def test(title,delta,scale,count):
 v=delta.reindex(d,fill_value=0).values
 cs=np.r_[0,np.cumsum(np.r_[v,v[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1);obs=v.sum()
 out.append([tag,title,count,obs/scale,*np.percentile(bt/scale,[2.5,97.5]),(1+sum(bt>=2*obs))/5001])
for real,tag in [(True,'牧原'),(False,'20股')]:
 z=paths[(paths.code==T)==real].pivot(index='date',columns=['rule','code'],values='ret').fillna(0)
 for h in ['C','V','D','M','S']:
  ref='A' if h=='S' else 'R'
  test(h+'-'+ref,(z[h]-z[ref]).mean(axis=1),n,len(z))
 q=b[((b.code==T)==real)&(b.step<=3)&(b.signal>=d[0])&(b.exit<=d[-1])&b.pM.notna()].copy()
 for h in P+['M']:
  ref='D' if h=='M' else 'B'
  s0=(q.target-q['p'+ref])**2
  test(h+'-'+ref,(s0-(q.target-q['p'+h])**2).groupby(q.day).sum(),s0.sum(),len(q))
t=pd.DataFrame(out,columns='sample test n gain low high p'.split()).sort_values('p')
t['holm']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1)
t.to_csv('stats.csv',index=False)

````
