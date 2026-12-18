# R33 · 严重踏空与换股期望

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

直接预测卖后持续上涨、严重踏空和净换股率。检查高风险分组的真实发生率与保留的正常机会。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001) · [evidence.tar.xz.002](evidence.tar.xz.002)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 9行 × 2列

```text

R33    /    卖出后持续上涨、严重踏空与换股收益     ·     研究回放

决策 | 保留冻结基准，暂不加入ET。牧原主期ET收益33.96%，完整分钟期−23.92%，落后GX的−8.51%。

损益不对称 | 分钟期ET的25笔闭合交易中19笔可增股，但有3笔严重踏空。2021年两次损失均超过卖出部分的22%。

跨股风险 | 主期20股高风险组131例中8例严重，其余405例中40例严重。风险排序失效，不能用概率直接设仓位。

模型 | H持有；R卖一半等跌3%或20日；G上行效率过滤；X下行冲击过滤；GX同时允许才卖；V卖后纠错。

新增规则 | D用日线和G、X，E增加分钟因子，预期换股率正才卖。T仅排除训练期预测风险最高两成对应分数以上的预警，ET同时要求E与T。

预测与账户 | 候选只计训练完成且满20日的信号，允许重叠。实际账户等待接回时不能再次卖出。换股率按卖出部分计算，统一扣0.15%摩擦。

区间 | 主期2023-01-03至2025-08-29，后段从2025-09-01，分钟从2020-09-01。牧原止于2026-12-10，20股分钟止于2026-08-06。

统计 | 40项均未通过Holm。所有时间段均属历史复用。十年窗口缺少分钟或训练历史时新模型回退R。完整口径见复现包README.md。

```

### 案例及尾损 · 12行 × 11列

```text

牧原严重事件与已知案例，假定独立卖出；20日未满则持续上涨留空。

预警 | 卖出日 | 预计换股 | 实际换股 | 预计严重率 | 风险阈值 | 预计持续涨 | 持续涨标签 | ET | GX允许 | R接回

2021-01-29 | 2021-02-01 | 0.1064708239387315 | -0.2301660594764042 | 0.0581325771312862 | 0.2427034733730755 | 0.0370913739438481 | 1 | 卖出 | 0 | 2021-03-08

2021-09-02 | 2021-09-03 | 0.0291036032522194 | -0.2266163636363636 | 0.0583766444218729 | 0.2427034733730755 | 0.0601013956677977 | 1 | 卖出 | 0 | 2021-10-12

2022-06-01 | 2022-06-02 | -0.0365102964548543 | -0.106975071184135 | 0.2142959018550197 | 0.2182994567510585 | 0.2607276307904859 | 1 | 跳过 | 0 | 2022-07-01

2024-03-04 | 2024-03-05 | -0.0029104468003366 | -0.1585674157303369 | 0.1119306024685196 | 0.1414967796703513 | 0.1495326236032585 | 1 | 跳过 | 0 | 2024-04-02

2024-03-13 | 2024-03-14 | -0.0155516574239032 | -0.0715283874045801 | 0.1388202769395852 | 0.1414967796703513 | 0.1769352552902876 | 1 | 跳过 | 0 | 2024-04-15

2026-06-30 | 2026-07-01 | 0.0051087287425138 | -0.1107506361323154 | 0.1097925118273433 | 0.1410437552905565 | 0.1570118411655902 | 1 | 卖出 | 0 | 2026-07-29

```

### 牧原逐次 · 76行 × 17列

```text

上下空间从卖价量到对应最高或最低点，均为正幅度。

预警 | 卖出日 | 预计换股 | 实际换股 | 预计严重率 | 风险阈值 | 预计持续涨 | 持续涨标签 | ET | GX允许 | R接回 | 上5 | 上10 | 上20 | 下5 | 下10 | 下20

2026-11-19 | 2026-11-20 | 0.0011327590130707 | 0.0397116745283019 | 0.1166435324984257 | 0.1410437552905565 | 0.1541596895202301 |  | 卖出 | 1 | 2026-12-01 | 0.039184597961495 | 0.039184597961495 |  | 0.0237825594563985 | 0.0509626274065684

2026-10-28 | 2026-10-29 | -0.0030956436967522 | -0.0862074116305586 | 0.1125388358780715 | 0.1410437552905565 | 0.1446802857453264 | 1 | 跳过 | 0 | 2026-11-26 | 0.0839770745078496 | 0.1226015449788187 | 0.1609768253177173 | 0.0027410914527783 | 0.0027410914527783 | 0.0027410914527783

2026-09-10 | 2026-09-11 | -0.0027136468876953 | 0.038805968301139 | 0.1192744574016364 | 0.1410437552905565 | 0.1582540354236011 | 0 | 跳过 | 1 | 2026-09-28 | 0.0318971673411094 | 0.0318971673411094 | 0.0318971673411094 | 0.0326112830278506 | 0.0378481313972863 | 0.0883123065936682

2026-08-14 | 2026-08-17 | -0.0059903074909479 | -0.0630189573459715 | 0.1387884578374816 | 0.1410437552905565 | 0.182863864602625 | 0 | 跳过 | 0 | 2026-09-14 | 0.0146464646464645 | 0.0568181818181816 | 0.1209595959595959 | 0.0209595959595959 | 0.0353535353535352 | 0.0353535353535352

2026-07-17 | 2026-07-20 | 0.0030363191718819 | 0.0420053134962805 | 0.118028911863403 | 0.1410437552905565 | 0.1479023473898964 | 0 | 卖出 | 0 | 2026-08-05 | 0.040478615071283 | 0.040478615071283 | 0.040478615071283 | 0.0218940936863542 | 0.0218940936863542 | 0.0420061099796332

2026-07-08 | 2026-07-09 | -0.0010976987396774 | -0.0392037760416665 | 0.1138726943613681 | 0.1410437552905565 | 0.1447316021226608 | 0 | 跳过 | 0 | 2026-08-06 | 0.0852503382949931 | 0.1244925575101487 | 0.1244925575101487 | 0.0254397834912043 | 0.0254397834912043 | 0.0254397834912043

```

### 账户 · 82行 × 16列

```text

各窗口独立40万元，期末不强平。

窗口 | 佣滑倍数 | 模型 | 起始 | 截止 | 卖出 | 跳过 | 受限 | 费用 | 平均仓位 | 股数 | 现金 | 资产 | 等值股 | 收益 | 回撤

主期 | 1 | H | 2023-01-03 | 2025-08-29 | 0 | 0 | 0 | 178.0056 | 0.9682556123913236 | 8200 | 21861.36404000002 | 472533.36404 | 8597.76863245997 | 0.1813334101000001 | -0.360215115377803

```

### 成交损益 · 55行 × 7列

```text

牧原实际模拟闭合交易，独立换股率不含整手余款，不可加总为账户收益。

窗口 | 模型 | 已闭合 | 增股次数 | 严重次数 | 最差换股 | 平均换股

主期 | D | 8 | 7 | 0 | -0.0501762378764675 | 0.0232289974110039

```

### 牧原流水 · 2512行 × 10列

```text

每个窗口独立连续计算。

窗口 | 模型 | 预警 | 成交日 | 操作 | 价格 | 股数变化 | 费用 | 股数 | 现金

主期 | H |  | 2023-01-03 | 初买 | 48.24 | 8200 | 178.0056 | 8200 | 4253.994400000025

```

### 机会代价 · 50行 × 16列

```text

每个候选按R假定回补，末三列分母均为全部候选数。V只改回补，不参与卖前比较。

样本 | 窗口 | 规则 | 候选 | 允许 | 严重 | 避开严重 | 持续上涨 | 避开持续涨 | 可增股 | 保留增股 | 挡下亏损 | 允许组均值 | 净改善 | 避损 | 放弃增益

牧原 | 主期 | R | 30 | 30 | 1 | 0 | 3 | 0 | 18 | 18 | 0 | -0.0040839574255866 | 0 | 0 | 0

```

### 概率校验 · 26行 × 12列

```text

按T和E分别分组。超损为换股损失超出10%的部分，无超损计零。

样本 | 窗口 | 分组 | 例数 | 预计严重 | 实际严重 | 预计持续涨 | 实际持续涨 | 预计换股 | 实际换股 | 预计超损 | 实际超损

牧原 | 主期 | 高风险 | 10 | 0.1831880725607854 | 0 | 0.2243598109226152 | 0 | -0.0198125887956996 | -0.0056023871173627 | 0.0106871821920684 | 0

```

### 因子及目标 · 140行 × 14列

```text

F1至F6对应P01至06。rate换股、tail严重、trend持续涨、first先涨、excess超损、up和dn为上下空间。

样本 | 窗口 | 目标 | 模型 | 参照 | 例数 | 实际均值 | 预测均值 | 参照误差 | 模型误差 | 改善 | 参照AUC | 模型AUC | 改善股数

牧原 | 主期 | rate | F1 | D | 30 | -0.0040839574255866 | -0.0050145457348211 | 0.0030314159697428 | 0.0029201390454667 | 0.0367079032989231 |  |  | 1

```

### 冲击期限 · 74行 × 6列

```text

keep上涨保留，rec下跌恢复，后缀为交易分钟。秩相关以R实际换股率为目标。

样本 | 窗口 | 指标 | 严重组均值 | 增股组均值 | 秩相关

牧原 | 主期 | keep15 | -0.864796365914781 | 0.3124630081551507 | -0.300111234705228

```

### 行业与年份 · 51行 × 11列

```text

后三列为换股平方误差降幅。去严重最多月是事后敏感性分析。

样本 | 窗口 | 子集 | 例数 | 严重 | 高风险组 | 其余组 | 风险AUC | F5改善 | F6改善 | E改善

牧原 | 主期 | 全期 | 30 | 1 | 0 | 0.05 | 0.2068965517241379 | 0.0010136806914138 | 0.0330910381902478 | 0.0334263774198503

```

### 同量过滤 · 62行 × 9列

```text

随机期望按同股同年等量跳过的超几何期望求和。

样本 | 窗口 | 模型 | 目标 | 候选 | 跳过 | 事件数 | 实际避开 | 随机期望

牧原 | 主期 | G | tail | 30 | 19 | 1 | 1 | 0.6666666666666666

```

### 跨股 · 86行 × 9列

```text

20只周期股，差值为正表示改善。

窗口 | 模型 | 参照 | 平均收益差 | 中位收益差 | 平均回撤差 | 增收只数 | 回撤改善 | 同时改善

主期 | E | G | -0.0579229788979921 | -0.0272606489404745 | -0.0006067582466714 | 9 | 8 | 5

```

### 逐股 · 1682行 × 8列

```text

按可分割复权份额模拟。

窗口 | 代码 | 名称 | 行业 | 模型 | 参照 | 收益差 | 回撤差

主期 | 000630 | 铜陵有色 | 金属 | E | G | 0.0861059394285626 | -0.0382354890541771

```

### 置换 · 65行 × 12列

```text

同股同年置换ET过滤，2000次。区间为置换分布中间95%。

窗口 | 代码 | 名称 | 行业 | 全候选 | 总过滤 | ET收益 | 置换中位 | 胜出比例 | 持平比例 | 下界 | 上界

主期 | 000630 | 铜陵有色 | 金属 | 29 | 13 | 0.5114872451198236 | 0.4678910263878544 | 0.644 | 0 | 0.2840032825278519 | 0.7198199565647518

```

### 检验 · 42行 × 8列

```text

账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。

样本 | 对比 | 样本数 | 改善 | 下界 | 上界 | 原始p | 校正p

牧原 | F6_rate | 30 | 0.0330910381902478 | 0.0138543019706681 | 0.0547169952278256 | 0.0023995200959808 | 0.0959808038392321

```

## 来源与复核

原研究包 `Muyuan_R33.zip` SHA256 `0495ad77e67e04de36f88fef7bd712f2f784c4ab21586611bcc94ee09393bc40`

原表 `Muyuan_R33.xlsx` SHA256 `577d817677dece26577674924bc314425042367fbdcd4acf80a3c10a470115c9`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.md

````text
# R33｜交易机会与严重踏空

结论为研究回放，不接入实盘。主期ET的牧原收益为33.96%，日线和旧过滤D已达到30.82%，且T叠加E没有改变牧原的交易。完整分钟区间ET亏损23.92%，落后GX。20股主期ET挡下21次严重事件，固定同股同年跳过次数的随机期望为23.16次。拒绝用ET替换旧基准。

## 可复现操作
安装requirements.txt中的分析依赖，在解压目录依次执行命令。

    sha256sum -c lock33
    OPENBLAS_NUM_THREADS=1 python fit.py
    python account.py
    python evaluate.py
    python placebo.py
    python audit.py
    python book.py

model.py为继承模块，只导入不运行。冻结pred31.csv保留R30信号、回补日、旧标签和G，features.csv含R32同量匹配与X。ref32.csv是对照账本。source.txt与data_notes.md为继承来源，复现使用包内冻结行情和候选，无需上游原始文件。六次已知预警做分钟截断重算，两项旧特征直接按R32冻结版本读取。H、R、G、V、X、GX各窗账户和两档成本均与上轮核对一致。历史行情未重新逐笔向交易所核验。早期分钟极值与日线有差异，分钟仅使用开收及量，极值目标用日线。
## 数据与时间
牧原40万账户十年从2016-12-09至2026-12-10。分钟期2020-09-01开始，主期2023-01-03至2025-08-29，后段2025-09-01开始，延长从主期起连续到底，近期2026-07-31开始。20股除十年外最晚2026-08-06。每窗独立起投。预测统计只取有滚动预测且满卖后20日的预警，未决仅从先涨任务剔除。11月19日已能结算R交易，但截至快照未满20日，不填持续上涨标签。D和E均在同一完整特征样本训练，以隔离新增因子价值。未出预测时新账户退回R，GX没有X数据时按G。主期与后段均曾反复研究，不是独立盲测。
## 12项定义
1. F1首24根内相对量最大阳线，15、30、60、120交易分钟后收价相对这根开价的变化除以实体，截到±5，再近5日平均（至少3日）及期限等权。相对量除以前20日同槽成交量中位数，分母至少1。保留率可为负或大于1。
2. F2阴线恢复率为后收减冲击收价再除以阴线实体绝对值，其余同上。非主动买卖订单，不能据此识别机构。
3. F3每日最大相对量根沿其方向至第1、3日收盘的收益除以冲击日20日波动，使用截至当日已满3日的最近5组，避免前视。十字根方向记0。
4. F4沿用K05，按相对量0.5、1、2、4分层，阳阴实体差，较少方向根数加权。
5. F5沿用K06，阴线实体按5、10、20、40、80基点分层，最近五日末两日与首两日平均相对量对数差，按两组较少根数加权。
6. F6将训练集标准化后的上行保留与卖压衰减相乘。衰减为首两日单位阴量冲击减末两日。F6相对含两个主效应的Pair，其他相对D。F6只在年度模型内生成，不拿全期标准化。
7. up5、10、20为卖出开盘价到对应期限复权日内最高价的最大正收益。
8. dn同理取最低价下行空间的正幅度。上下空间用含卖日的交易日计算。
9. first为含卖日的10个收盘先到+3%或−3%，未决不参与二分类。trend表示20个收盘均未跌至卖价97%，第20收盘至少涨8%。盘中触及不算收盘确认。
10. tail为R卖出部分换股率不高于−10%，excess为超过10%的损失部分，其余计0。T跳过当年训练风险分数80分位及以上信号，实际跳过比例可变。
11. rate为0.9985×复权卖价/复权接回价−1。D含5/20日收益、波动、相对成交额、回落幅度、G与X，E增加F1至F5、衰减与交互。D和E预期换股率正才卖，ET还要求通过T。概率未做二次校准，不能直接看作确定概率。净换股率标签统一扣0.15%近似，账户费用另按历史模拟。独立候选允许重叠，不能以其总和充当账户收益。
12. 原R选择R30冻结的波段顶部回落2%预警，次开减半，收盘低于或等于复权卖价97%次开补，最迟卖后第20次开盘补，期间不重复卖。G要求上涨推动效率减弱，X要求单位下跌冲击未减弱，GX同时满足。V在卖日到第3天收盘高于卖价、昨收、成交重心且跑赢同行时次开补回。H持有。牧原原价100股整手、送转四舍五入、现金分红除权日入账，未扣红利税和现金利息。参考价上下10%模拟开盘封板，涨停不买顺延、跌停不卖跳过。佣金万2.5最低5元、滑点万2、卖出印花税2023-08-28前千1后万5，压力组仅翻倍佣滑。20股使用复权可分割份额和比例费用，不含涨跌停与最低佣金。账户closed.csv只含已闭合交易。
## 防过拟合与局限
按年向前滚动，目标行业与牧原全部排除，15只其他行业股票，20日退出在当年之前且至少60条，训练集标准化后限幅5，岭回归及L2逻辑回归惩罚0.1N。主期两组各20项，日历同步循环块长60、5000次单侧居中检验，40项Holm，未校正百分位区间。其余分组、期限和压力测试仅描述。审计表去严重最多月按排序删除首个最高月份（主期20股有并列），不能据此做参数选择。matched为按同股同年跳过相同数量的理论随机期望。placebo另对ET做2000次真实路径置换，固定可预测候选年内过滤数量，实际成交次数可能变化。行业与标的固定，样本少、事件重叠、跨股同步风险和历史重复使用都会限制外推。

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

### protocol33.txt

````text
R33。事前固定。十年、分钟、主期2023-01-03至2025-08-29、后段2025-09-01以后、近期及延长均同R32。R/G/V/X/GX/H账户须一致。已知6例不选参，主期历史复用，不作独立盲测。
P01/P02 最近5日各日首24根中最大相对量阳/阴线，相隔3/6/12/24根收盘的上冲保留率/下冲恢复率，实体作分母，裁剪±5，四期限等权。P03 最新5个已满3日的全日最大相对量根，沿冲击方向至第1、3日收盘的变化，以过去20日日收益波动归一。P04/P05沿用K05、K06。P06上行保留×卖压衰减（训练标准化后乘积，与含两主效应比较）。相对量按同槽过去20个交易日。仅收盘可见。
标签卖价为次开。P07、08未来5/10/20日复权最高上行、最大下行（含当日），P09十收盘先到±3%，未决单列。持续上涨=前20个收盘始终高于卖价97%且第20收盘至少高8%。P10严重=R卖出部分净换股率≤−10%，另报超过该阈值的期望额外损失。P11直接预测R净换股率，正为增股，统一0.9985×卖价/回补价−1。模型D为日线及既有过滤（r5,r20,vol,amt,pull,G,X），E加P01至05和交互；P03取1、3日均值。均为按年度剔除牧原和目标行业的15股训练，20日退出早于当年，至少60样本，分类至少两类。连续标签岭、二分类逻辑回归，训练标准化限幅5，惩罚0.1N。
P12 D/E预测净换股率>0才卖，T只过滤E严重概率达到当年训练集80分位的预警，ET两者均通过才卖。缺预测回退R。交易引擎不变。检验主期D→E六组单因子及整体对换股及严重的误差降幅，E对D持续上涨误差降幅，账户E-R/E-D/T-R/ET-GX/ET-R日净差，共每样本20项，两样本40项Holm，5000次同步60日循环块。报告错过增股和避免尾损、条件频率、同年等数量随机过滤2000次。其余为描述。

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
events=read('pred33.csv')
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
   for h in 'H R G V X GX D E T ET'.split():
    frac=.25 if h in ['S','A'] else .5
    algo={'S':'M','A':'R','G':'R','B':'R','F':'R','X':'R','GX':'R','E':'R','D':'R','T':'R','ET':'R'}.get(h,h)
    q=0;cash=400000;wait=None;sig='';prev=400000;nav=[];ex=[];sold=skipped=blocked=0;fees=0
    for i in range(lo,hi):
     day=d[i];p=O[i]
     if real:cash+=q*div[i];q=round(q*split[i])
     def fee(val,sell):return (max(5 if real else 0,val*.00025)+val*.0002)*cost+val*(.001 if day<'2023-08-28' else .0005)*sell
     evnt=ev.get(i) if i>lo and h!='H' else None
     if evnt and h=='G' and not evnt.G:evnt=None
     if evnt and h=='X' and evnt.P02>0:evnt=None
     if evnt and h=='GX' and (not evnt.G or evnt.P02>0):evnt=None
     if evnt and h in ['D','E','T','ET'] and not getattr(evnt,'ok'+h):evnt=None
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

### audit.py

````python
from model import *
from sklearn.metrics import roc_auc_score
e=read('pred33.csv')
assert (e.okET==(e.okE&e.okT)).all()
out=[];dates=[];horizon=[];rand=[]
for real,tag in [(True,'牧原'),(False,'20股')]:
 for w,lo,hi in [('主期','2023-01-03','2025-08-29'),('后段','2025-09-01','2026-12-10' if real else '2026-08-06'),('分钟','2020-09-01','2026-12-10' if real else '2026-08-06')]:
  x=e[((e.code==T)==real)&(e.signal>=lo)&(e.end20<=hi)&e.E_rate.notna()].copy()
  x['month']=x.signal.str[:7];x['year']=x.signal.str[:4]
  if real and w=='分钟':print(x[x['tail']==1][['signal','E_tail','cut','E_rate','rate','trend','okET','GX']].round(4).to_string(index=False))
  for h in ['keep15','keep30','keep60','keep120','rec15','rec30','rec60','rec120','day1','day3','F4','F5']:
   horizon.append([tag,w,h,x.loc[x['tail']==1,h].mean(),x.loc[x.rate>0,h].mean(),x[h].corr(x.rate,method='spearman')])
  for model,sel in [('G',x.G==0),('X',x.X==0),('GX',x.GX==0),('T',~x.okT),('ET',~x.okET)]:
   q=x.assign(skip=sel.astype(int))
   for t in ['tail','trend']:
    expected=sum(v.skip.mean()*v[t].sum() for _,v in q.groupby(['code','year']))
    rand.append([tag,w,model,t,len(x),sel.sum(),x[t].sum(),q.loc[sel,t].sum(),expected])
  m=x.groupby('month')['tail'].sum().sort_values(ascending=False)
  for month,n in m.items():
   if n:
    y=x[x.month==month];dates.append([tag,w,month,len(y),n,y.loc[~y.okT,'tail'].sum(),y.loc[~y.okET,'tail'].sum(),y.E_tail.mean()])
  for k,z in [('全期',x),('去严重最多月',x[x.month!=m.index[0]]),*x.groupby('group'),*x.groupby('year')]:
   lt=z[~z.okT];rt=z[z.okT]
   def gain(p,r):return 1-((z[p+'_rate']-z.rate)**2).sum()/((z[r+'_rate']-z.rate)**2).sum()
   out.append([tag,w,k,len(z),z['tail'].sum(),lt['tail'].mean(),rt['tail'].mean(),roc_auc_score(z['tail'],z.E_tail) if z['tail'].nunique()>1 else np.nan,gain('F5','D'),gain('F6','Pair'),gain('E','D')])
for fname,cols,data in [('strata','sample window subset n severe high low auc f5 f6 E',out),('months','sample window month n tail T ET predicted',dates),('horizon','sample window measure severeMean positiveMean rankIC',horizon),('matched','sample window model target n skipped count saved expected',rand)]:
 pd.DataFrame(data,columns=cols.split()).to_csv(fname+'.csv',index=False)
print(read('strata.csv').query('sample=="20股" and window=="主期"').round(4).to_string(index=False))
l=read('ledger.csv');l=l[l.cost==1]
closed=l[l.act=='卖出'].merge(l[l.act=='接回'],on=['window','rule','signal','code'],suffixes=('Sell','Buy'),validate='1:1')
closed['rate']=[.9985*a[k].at[b,'O']/a[k].at[c,'O']-1 for k,b,c in zip(closed.code,closed.dateSell,closed.dateBuy)]
closed['severe']=(closed.rate<=-.1).astype(int);closed['positive']=(closed.rate>0).astype(int)
closed.to_csv('closed.csv',index=False)
p=closed[closed.code==T].groupby(['window','rule']).agg(n=('rate','size'),gain=('positive','sum'),severe=('severe','sum'),worst=('rate','min'),avg=('rate','mean')).reset_index()
p.to_csv('realized.csv',index=False)
print(p[p.window=='分钟'].round(4))

````

### book.py

````python
import pandas as pd,xlsxwriter
def read(f):return pd.read_csv(f+'.csv',dtype={'code':str})
w=xlsxwriter.Workbook('Muyuan_R33.xlsx')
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
s=w.add_worksheet('结论');s.hide_gridlines(2);s.set_column(0,0,22);s.set_column(1,1,99);s.merge_range('A1:B1','R33    /    卖出后持续上涨、严重踏空与换股收益     ·     研究回放',hd);s.set_row(0,35)
for i,(k,v) in enumerate([
('决策','保留冻结基准，暂不加入ET。牧原主期ET收益33.96%，完整分钟期−23.92%，落后GX的−8.51%。'),
('损益不对称','分钟期ET的25笔闭合交易中19笔可增股，但有3笔严重踏空。2021年两次损失均超过卖出部分的22%。'),
('跨股风险','主期20股高风险组131例中8例严重，其余405例中40例严重。风险排序失效，不能用概率直接设仓位。'),
('模型','H持有；R卖一半等跌3%或20日；G上行效率过滤；X下行冲击过滤；GX同时允许才卖；V卖后纠错。'),
('新增规则','D用日线和G、X，E增加分钟因子，预期换股率正才卖。T仅排除训练期预测风险最高两成对应分数以上的预警，ET同时要求E与T。'),
('预测与账户','候选只计训练完成且满20日的信号，允许重叠。实际账户等待接回时不能再次卖出。换股率按卖出部分计算，统一扣0.15%摩擦。'),
('区间','主期2023-01-03至2025-08-29，后段从2025-09-01，分钟从2020-09-01。牧原止于2026-12-10，20股分钟止于2026-08-06。'),
('统计','40项均未通过Holm。所有时间段均属历史复用。十年窗口缺少分钟或训练历史时新模型回退R。完整口径见复现包README.md。')],1):
 s.write(i,0,k,hh);s.write(i,1,v,style(text_wrap=True,bg_color='#F1F5FA' if i%2 else '#FFFFFF'));s.set_row(i,42)
t='002714';e=read('pred33').query('code==@t and E_rate==E_rate').copy()
e['许可']=e.okET.map({True:'卖出',False:'跳过'})
cols='signal sale E_rate rate E_tail cut E_trend trend 许可 GX Rdate'.split()
tab('案例及尾损',e[(e['tail']==1)|e.signal.isin(['2024-03-13','2026-08-14','2026-09-10','2026-10-28','2026-11-19'])][cols],'预警 卖出日 预计换股 实际换股 预计严重率 风险阈值 预计持续涨 持续涨标签 ET GX允许 R接回','牧原严重事件与已知案例，假定独立卖出；20日未满则持续上涨留空。','E_rate rate E_tail cut E_trend')
tab('牧原逐次',e[cols+['up5','up10','up20','dn5','dn10','dn20']].iloc[::-1],'预警 卖出日 预计换股 实际换股 预计严重率 风险阈值 预计持续涨 持续涨标签 ET GX允许 R接回 上5 上10 上20 下5 下10 下20','上下空间从卖价量到对应最高或最低点，均为正幅度。','E_rate rate E_tail cut E_trend up5 up10 up20 dn5 dn10 dn20')
tab('账户',read('accounts').query('code==@t').drop(columns=['name','code','sector']),'窗口 佣滑倍数 模型 起始 截止 卖出 跳过 受限 费用 平均仓位 股数 现金 资产 等值股 收益 回撤','各窗口独立40万元，期末不强平。','exposure ret dd')
tab('成交损益',read('realized'),'窗口 模型 已闭合 增股次数 严重次数 最差换股 平均换股','牧原实际模拟闭合交易，独立换股率不含整手余款，不可加总为账户收益。','worst avg')
tab('牧原流水',read('ledger').query('code==@t and cost==1').drop(columns=['code','cost']),'窗口 模型 预警 成交日 操作 价格 股数变化 费用 股数 现金','每个窗口独立连续计算。')
tab('机会代价',read('sides'),'样本 窗口 规则 候选 允许 严重 避开严重 持续上涨 避开持续涨 可增股 保留增股 挡下亏损 允许组均值 净改善 避损 放弃增益','每个候选按R假定回补，末三列分母均为全部候选数。V只改回补，不参与卖前比较。','mean gain savedAmount missedAmount')
tab('概率校验',read('cal'),'样本 窗口 分组 例数 预计严重 实际严重 预计持续涨 实际持续涨 预计换股 实际换股 预计超损 实际超损','按T和E分别分组。超损为换股损失超出10%的部分，无超损计零。','pTail tail pTrend trend pRate rate pExcess excess')
tab('因子及目标',read('effects'),'样本 窗口 目标 模型 参照 例数 实际均值 预测均值 参照误差 模型误差 改善 参照AUC 模型AUC 改善股数','F1至F6对应P01至06。rate换股、tail严重、trend持续涨、first先涨、excess超损、up和dn为上下空间。','actual predicted gain')
tab('冲击期限',read('horizon'),'样本 窗口 指标 严重组均值 增股组均值 秩相关','keep上涨保留，rec下跌恢复，后缀为交易分钟。秩相关以R实际换股率为目标。')
tab('行业与年份',read('strata'),'样本 窗口 子集 例数 严重 高风险组 其余组 风险AUC F5改善 F6改善 E改善','后三列为换股平方误差降幅。去严重最多月是事后敏感性分析。','high low f5 f6 E')
tab('同量过滤',read('matched'),'样本 窗口 模型 目标 候选 跳过 事件数 实际避开 随机期望','随机期望按同股同年等量跳过的超几何期望求和。')
tab('跨股',read('cross'),'窗口 模型 参照 平均收益差 中位收益差 平均回撤差 增收只数 回撤改善 同时改善','20只周期股，差值为正表示改善。','avgRet medRet avgDD')
tab('逐股',read('detail'),'窗口 代码 名称 行业 模型 参照 收益差 回撤差','按可分割复权份额模拟。','retDiff ddDiff')
tab('置换',read('placebo'),'窗口 代码 名称 行业 全候选 总过滤 ET收益 置换中位 胜出比例 持平比例 下界 上界','同股同年置换ET过滤，2000次。区间为置换分布中间95%。','actual median beat tie low high')
tab('检验',read('stats'),'样本 对比 样本数 改善 下界 上界 原始p 校正p','账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。','gain low high p holm')
w.close()

````

### evaluate.py

````python
from fit import *
from sklearn.metrics import roc_auc_score
e=read('pred33.csv');acct=read('accounts.csv');paths=read('paths.csv.gz').query("window=='主期'")
def base(z):return z[z.rule.isin(['R','G','V','H','X','GX'])].set_index(['window','code','cost','rule']).sort_index()
pd.testing.assert_frame_equal(base(acct),base(read('ref32.csv')))
d=sorted(paths.date.unique());n=len(d);ids=np.random.default_rng(33).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
out=[];res=[];sides=[];cross=[];detail=[];per=[]
def test(title,delta,scale,count):
 v=delta.reindex(d,fill_value=0).values
 cs=np.r_[0,np.cumsum(np.r_[v,v[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1);obs=v.sum()
 out.append([tag,title,count,obs/scale,*np.percentile(bt/scale,[2.5,97.5]),(1+sum(bt>=2*obs))/5001])
for real,tag in [(True,'牧原'),(False,'20股')]:
 z=paths[(paths.code==T)==real].pivot(index='date',columns=['rule','code'],values='ret').fillna(0)
 metrics=[] if real else metrics
 for h,ref in [('E','R'),('E','D'),('T','R'),('ET','GX'),('ET','R')]:test(h+'-'+ref,(z[h]-z[ref]).mean(axis=1),n,n)
 for w in ['主期','后段','分钟','十年']:
  lo,hi=acct.query("window==@w and code==@T").iloc[0][['start','end']]
  if not real and w!='十年':hi=min(hi,'2026-08-06')
  x=e[((e.code==T)==real)&(e.signal>=lo)&(e.end20<=hi)&e.E_rate.notna()].copy()
  if w!='十年':
   for t in targets:
    q=x[x[t].notna()]
    for h in (factors+['E'] if t in ['tail','rate'] else ['E']):
     ref='Pair' if h=='F6' else 'D';p=q[h+'_'+t];b=q[ref+'_'+t];s0=(b-q[t])**2;err=(p-q[t])**2
     if w=='主期' and t in ['rate','tail','trend']:test(h+'_'+t,(s0-err).groupby(q.signal).sum(),s0.sum(),len(q))
     auc=lambda y:roc_auc_score(q[t],y) if t in ['tail','trend','first'] and q[t].nunique()==2 else np.nan
     res.append([tag,w,t,h,ref,len(q),q[t].mean(),p.mean(),s0.mean(),err.mean(),1-err.sum()/s0.sum(),auc(b),auc(p),sum((s0-err).groupby(q.code).sum()>0)])
   for h in ['R','G','X','GX','D','E','T','ET']:
    flag=(x[h]==1 if h in ['G','X','GX'] else x.okE|True if h=='R' else x['ok'+h])
    f=x[flag];skip=x[~flag]
    sides.append([tag,w,h,len(x),len(f),sum(x["tail"]),sum(skip['tail']),sum(x.trend),sum(skip.trend),sum(x.rate>0),sum(f.rate>0),sum(skip.rate<0),f.rate.mean(),-skip.rate.sum()/len(x),sum(skip.rate.clip(upper=0))/-len(x),sum(skip.rate.clip(lower=0))/len(x)])
   for j,flag in [('高风险',~x.okT),('其余',x.okT),('预期增股',x.okE),('预期减股',~x.okE)]:
    f=x[flag];metrics.append([tag,w,j,len(f),f.E_tail.mean(),f['tail'].mean(),f.E_trend.mean(),f.trend.mean(),f.E_rate.mean(),f.rate.mean(),f.E_excess.mean(),f.excess.mean()])
   for k,y in x.groupby('code'):
    per.append([w,k,names[k],g[k],len(y),y['tail'].sum(),y.loc[~y.okET,'tail'].sum(),sum(y.rate>0),sum(y.okET&(y.rate>0)),y.loc[~y.okET,'rate'].sum()/-len(y)])
  if real:continue
  u=acct[(acct.window==w)&(acct.cost==1)&(acct.code!=T)].set_index(['code','rule'])
  for h in ['E','T','ET']:
   for ref in ['G','X','R','V','H','GX','D']:
    f=u.xs(h,level=1);r=u.xs(ref,level=1);dr=f.ret-r.ret;dd=f.dd-r.dd
    cross.append([w,h,ref,dr.mean(),dr.median(),dd.mean(),sum(dr>0),sum(dd>0),sum((dr>0)&(dd>0))])
    for k in dr.index:detail.append([w,k,names[k],g[k],h,ref,dr[k],dd[k]])
def save(data,file,cols):
 z=pd.DataFrame(data,columns=cols.split());z.to_csv(file+'.csv',index=False);return z
t=pd.DataFrame(out,columns='sample test n gain low high p'.split()).sort_values('p')
assert len(t)==40
t['holm']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1)
t.to_csv('stats.csv',index=False)
save(res,'effects','sample window target model ref n actual predicted baseMSE mse gain baseAUC auc wins')
save(metrics,'cal','sample window bucket n pTail tail pTrend trend pRate rate pExcess excess')
save(per,'per','window code name sector n tail avoided good kept gain')
save(sides,'sides','sample window rule n allow severe saved trend blocked good kept lossAvoid mean gain savedAmount missedAmount')
save(cross,'cross','window model ref avgRet medRet avgDD win safer both')
save(detail,'detail','window code name group model ref retDiff ddDiff')
print(t.head(5))

````

### fit.py

````python
from model import *
from sklearn.linear_model import LogisticRegression,Ridge
factors=['F1','F2','F3','F4','F5','F6']
targets=['rate','tail','trend','excess','first']+[s+str(h) for s in ['up','dn'] for h in (5,10,20)]
def make(k,cut=None):
 z=np.load(k+'.npz');d=z['dt'].astype(str);mask=d<=cut if cut else np.ones(len(d),bool)
 o,c,v=[z[h][mask].astype(float) for h in 'ocv'];d=d[mask];idx=a[k].index
 u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 r=c/o-1;ii=np.arange(len(d));m=pd.DataFrame(index=idx)
 for s,p in [(1,'keep'),(-1,'rec')]:
  j=np.where(s*r[:,:24]>0,u[:,:24],-1).argmax(1)
  base=o[ii,j];size=(c[ii,j]-base)*s
  for h in [3,6,12,24]:
   val=(c[ii,j+h]-base)*s/np.where((size>0)&np.isfinite(u[ii,j]),size,np.nan)
   m[p+str(h*5)]=pd.Series(np.clip(val if s==1 else 1-val,-5,5),index=d).reindex(idx).rolling(5,min_periods=3).mean()
 j=u.argmax(1);price=pd.Series(o[ii,j],index=d).reindex(idx);side=pd.Series(np.sign(r[ii,j]),index=d).reindex(idx)
 end=pd.Series(c[:,-1],index=d).reindex(idx);vol=end.pct_change(fill_method=None).rolling(20).std()
 for h in [1,3]:
  m['day'+str(h)]=((end/price.shift(h)-1)*side.shift(h)/vol.shift(h)).shift(3-h).rolling(5).mean()
 m['F1']=m.filter(regex='^keep').mean(axis=1);m['F2']=m.filter(regex='^rec').mean(axis=1);m['F3']=(m.day1+m.day3)/2
 return m.replace([np.inf,-np.inf],np.nan)
def lab(k,q):
 x=a[k];rows=[]
 for t in q.itertuples():
  i=t.i;o=x.O.iloc[i];r=x.C.values[i:i+20]/o-1;row={}
  for n in (5,10,20):
   if len(r)>=n:
    row['up'+str(n)]=max(0,(x.h.values[i:i+n]/x.c.values[i:i+n]*(r[:n]+1)-1).max())
    row['dn'+str(n)]=max(0,(1-x.l.values[i:i+n]/x.c.values[i:i+n]*(r[:n]+1)).max())
  if len(r)==20:row.update(trend=int(r.min()>-.03 and r[-1]>=.08),endret=r[-1])
  rows.append(row)
 return pd.DataFrame(rows,index=q.index)
def fit():
 e=read('pred31.csv');f=read('features.csv')[['code','signal','X','GX','K05','K06']]
 e=e.merge(f,on=['code','signal'],validate='1:1');parts=[]
 for k,q in e.groupby('code'):
  m=make(k)
  if k==T:
   for t in ['2022-06-01','2024-03-13','2026-08-14','2026-09-10','2026-10-28','2026-11-19']:
    pd.testing.assert_series_equal(m.loc[t],make(k,t).loc[t])
  y=m.loc[q.signal].set_axis(q.index);parts.append(y.join(lab(k,q)))
 e=e.join(pd.concat(parts));e['F4']=e.K05;e['F5']=e.K06;e['absorb']=e.P02
 e['rate']=e.Rrate;e['tail']=(e.rate<=-.1).astype(float).where(e.rate.notna());e['excess']=(-e.rate-.1).clip(lower=0);e['first']=e.y
 base='r5 r20 vol amt pull G X'.split();allcols=base+factors[:5]+['absorb']
 valid=e[allcols].notna().all(axis=1);store={}
 for year in range(2021,2027):
  for group in sorted(set(g.values())):
   tr=e[valid&(e.code!=T)&(e.group!=group)&(e.end20<str(year))];te=e[valid&(e.group==group)&e.signal.str.startswith(str(year))]
   if len(tr)<60 or not len(te):continue
   assert tr.code.nunique()==15 and not set(te.code)&set(tr.code)
   e.loc[te.index,'N']=len(tr);e.loc[te.index,'last']=tr.end20.max()
   def norm(a,x):return ((a-x.mean())/x.std().replace(0,1)).clip(-5,5)
   A=norm(tr[allcols],tr[allcols]);B=norm(te[allcols],tr[allcols])
   A['F6']=A.F1*A.absorb;B['F6']=B.F1*B.absorb
   for nm,cols in [('D',base),('E',allcols+['F6']),('Pair',base+['F1','absorb'])]+[(p,base+([p] if p!='F6' else ['F1','absorb','F6'])) for p in factors]:
    for label in (targets if nm in ['D','E'] else ['rate','tail']):
     y=tr[label].dropna();X=A.loc[y.index,cols].values;Z=B[cols].values
     if label in ['first','tail','trend']:
      if y.nunique()<2:continue
      clf=LogisticRegression(C=10/len(y),max_iter=500,tol=1e-9).fit(X,y)
      pr=clf.predict_proba(Z)[:,1]
      if label=='tail' and nm=='E':
       e.loc[te.index,'cut']=np.quantile(clf.predict_proba(X)[:,1],.8)
     else:
      pr=Ridge(alpha=.1*len(y)).fit(X,y).predict(Z)
      if label not in ['rate']:pr=np.maximum(0,pr)
     name=nm+'_'+label
     if name not in store:store[name]=pd.Series(np.nan,index=e.index)
     store[name].loc[te.index]=pr
 e=pd.concat([e,pd.DataFrame(store)],axis=1).copy()
 for h in ['D','E']:e['ok'+h]=~(e[h+'_rate']<=0)
 e['okT']=~(e.E_tail>=e.cut);e['okET']=e.okE&e.okT
 assert (e.dropna(subset=['E_tail'])['last']<e.dropna(subset=['E_tail']).signal).all()
 e.to_csv('pred33.csv',index=False)
if __name__=='__main__':fit()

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
e=read('pred33.csv');ac=read('accounts.csv')
rng=np.random.default_rng(330);N=2000;out=[]
for w in ['主期','分钟','后段']:
 for k,x in a.items():
  ref=ac[(ac.window==w)&(ac.code==k)&(ac.cost==1)&(ac.rule=='ET')].iloc[0]
  dates=x.index;lo=dates.get_loc(ref.start);last=dates.get_loc(ref.end)
  t=e[(e.code==k)&(e.i>lo)&(e.i<=last)].copy().reset_index(drop=True)
  mask=np.tile(t.okET.values,(N+1,1))
  for _,sub in t[t.E_rate.notna()].groupby(t.signal.str[:4]):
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
