# R03 · 预警与交易口径修复

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

统一同买点退出、阈值、费用及风险口径。保留未通过校正的五项，防止按样例替换基准。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 16行 × 1列

```text

牧原 P0 研究说明

牧原股份 002714   /   第三轮 P0 回放    2023年至2026年12月10日

结论：保留R研究基线。新增五项均未通过Holm。T的优势集中在早期，E的同买点结果更差。

R 量价基线；I 冲击差比；N 位置交互；T 浅层树；J 联合；E 同买点动态卖；再入为R自由再入；合并为J自由再入。

主比较为2023—2025年。全期包含看过的2026年。区间逐年连续带仓，期末为账户实际金额，回撤按区间起点及后续日收盘计算。

摩擦1按单侧滑点2bp、佣金2.5bp最低5元，卖印花税2023-08-28前10bp其后5bp。摩擦2只将佣金和滑点翻倍。

开盘估算10%涨跌停同向拒单，100股整数买入。除权日税前现金分红，未计过户费、税后差额、排队和额外冲击。无现金利息。

去最佳平仓按总净值因子除以最高已平仓收益因子计算，不重新分配整手。E在原始买点照买，风险退出不重置买入日。

拐点表提前5指5至20日，提前1指1至5日，两者含第5日，执行数按次日成交。收益信号不等于底部确认，风险信号也不代表账户持仓。

预测表：买入模型看10日收益秩相关。破位、新高、风险用AUC，两种空间用秩相关。退出类触发均按综合风险筛选。新高对照为事后追加诊断。

信号表未来字段只用于评估。风险为标准分，不是概率。5日空间基于预测日收盘，非入场后收益。统计表是固定策略的抽样差异，未涵盖反复研究的选择偏差。

牧原 P0 03 | 已看过历史及截图，以下先固定后运行；非独立盲测

数据沿用02，交易期2023至2026-12-10。每年扩展重估，年初前60日隔离。2023至2025主比较，2026单报。沿用共同完整训练日、Ridge100、次开至第11开、训练90分位买、持10日，持仓及平仓当日忽略新开。无杠杆40万元。按原版成本。

R 复现；I 加5日冲击差比及其5日变化；N 用R加20日区间位置与对数量比及量价相关的交互，T 随机森林同N特征200棵深2叶至少40；J 为I和N合并线性。均不改门槛或选参。

E 只改R的退出。逻辑回归C0.1及Ridge100用J和涨跌量份额变化、15分钟修复/回吐预测未来5日相对当前收盘的最低价跌4%、突破近20日最高价概率及高低空间。风险分为跌破概率、负突破概率、预期下行空间减上行空间三个训练标准分的均值。超过训练80分位在次开卖，否则按原到期。主比较复用R实际买入日，空出的时间不另买。另报允许提前再入和J加退出，不用于择优。

主检验为 I N T J E 分别对R日净收益差，2023-25配对循环60日块5000次双侧中心化检验、Holm 5%；复合收益与回撤另列。双倍滑点佣金、剔除最高收益交易、逐年、连续及同买点归因。截图仅诊断，延续前5至20日及1至5日，不用作调参。

```

### 总览 · 10行 × 11列

```text

摩擦 | 模型 | 区间 | 买入 | 平仓 | 盈利 | 在场 | 期末 | 收益 | 回撤 | 去最佳平仓

1 | R | 全期 | 25 | 24 | 14 | 243 | 582685.9846800009 | 0.4567149617000024 | -0.2056553714776294 | 0.3051469635059099

1 | I | 全期 | 24 | 23 | 12 | 232 | 457796.334080001 | 0.1444908352000025 | -0.1953979892001928 | 0.04496078277439297

1 | N | 全期 | 26 | 25 | 13 | 252 | 475284.5510200011 | 0.1882113775500027 | -0.2247769045498847 | 0.0935686204604651

1 | T | 全期 | 14 | 14 | 8 | 140 | 532039.0252500005 | 0.3300975631250014 | -0.239285772690174 | 0.08934151745327235

1 | J | 全期 | 23 | 23 | 12 | 230 | 414238.6185500008 | 0.03559654637500187 | -0.2239702470286891 | -0.05439825197426762

1 | E | 全期 | 25 | 24 | 12 | 224 | 509384.6250400011 | 0.2734615626000028 | -0.2279576456120896 | 0.1412695869256664

1 | 再入 | 全期 | 25 | 24 | 12 | 226 | 572449.0816400012 | 0.431122704100003 | -0.228468385296431 | 0.2159066921614285

```

### 账户 · 109行 × 11列

```text

摩擦 | 模型 | 区间 | 买入 | 平仓 | 盈利 | 在场 | 期末 | 收益 | 回撤 | 去最佳平仓

1 | R | 23-25 | 19 | 19 | 11 | 190 | 459402.8634800006 | 0.1485071587000015 | -0.2056553714776294 | 0.06240777802523056

1 | R | 全期 | 25 | 24 | 14 | 243 | 582685.9846800009 | 0.4567149617000024 | -0.2056553714776294 | 0.3051469635059099

1 | R | 2023 | 11 | 11 | 6 | 110 | 391389.1742300002 | -0.02152706442499941 | -0.2056553714776294

1 | R | 2024 | 3 | 3 | 2 | 30 | 410847.2667800004 | 0.04971545926961585 | -0.06326577680325296

1 | R | 2025 | 5 | 5 | 3 | 50 | 459402.8634800006 | 0.1181840567677446 | -0.09422963648432814

1 | R | 2026 | 6 | 5 | 3 | 53 | 582685.9846800009 | 0.2683551431659006 | -0.0770024565291777

1 | I | 23-25 | 19 | 19 | 10 | 190 | 425318.6610300007 | 0.06329665257500183 | -0.1953979892001928 | -0.02917238983220194

```

### 统计 · 6行 × 6列

```text

模型 | 日差bp | 低bp | 高bp | p | Holm

E | -1.626520292127973 | -5.00672757412425 | 0.4235167986222795 | 0.2941411717656469 | 1

T | 2.876633492366456 | -3.05195633763993 | 9.40672248856214 | 0.357128574285143 | 1

```

### 拐点 · 37行 × 6列

```text

日期 | 转向 | 提前 | 信号 | 触发日 | 执行数

06-25 | 底 | 5 | R买 | — | 0

06-25 | 底 | 5 | I买 | — | 0

```

### 同买点退出 · 26行 × 12列

```text

买日 | 摩擦 | 模型 | 买价 | 结束 | 末价 | 持有 | 原因 | 收益 | 结束原 | 收益原 | 差

2023-02-06 | 1 | E | 49.6 | 2023-02-14 | 49.49 | 6 | 风险 | -0.004081609999999958 | 2023-02-20 | -0.03024361999999992 | 0.02616200999999996

2023-02-21 | 1 | E | 48.7 | 2023-03-07 | 49.49 | 10 | 到期 | 0.01415836002887749 | 2023-03-07 | 0.01418130280823737 | -2.294277935988021e-05

```

### 预测 · 31行 × 7列

```text

样本 | 模型 | 样本数 | 秩相关或AUC | MAE | 触发数 | 触发后均值

23-25 | R | 727 | 0.01848588033115273 | 0.04602427017133906 | 97 | 0.02199313101053518

23-25 | I | 727 | 0.0142494003509502 | 0.04633948341893163 | 84 | 0.01745055856954337

```

### 逐笔 · 375行 × 9列

```text

摩擦 | 模型 | 买日 | 买价 | 结束 | 末价 | 持有 | 原因 | 收益

1 | R | 2023-02-06 | 49.6 | 2023-02-20 | 48.18 | 10 | 到期 | -0.03024361999999992

1 | R | 2023-02-21 | 48.7 | 2023-03-07 | 49.49 | 10 | 到期 | 0.01418130280823737

```

### 净值 · 955行 × 10列

```text

日期 | R | I | N | T | J | E | 再入 | 合并 | 持有

2023-01-03 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 393261.9944

2023-01-04 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 400000 | 393425.9944

```

### 信号 · 955行 × 22列

```text

date | R | R买 | I | I买 | N | N买 | T | T买 | J | J买 | 破位 | 新高 | 下行 | 上行 | 风险 | 退出 | 未来收益 | 未来破位 | 未来新高 | 未来下行 | 未来上行

2023-01-03 | -0.005374828848310257 | 0 | -0.004889336183347187 | 0 | -0.004782286185751746 | 0 | 0.003568364171670559 | 0 | -0.004099462176101574 | 0 | 0.4941122333499774 | 0.09539630686411671 | 0.04471806101928208 | 0.0458700610088378 | 0.3173619894322757 | 0 | 0.04261603375527434 | 0 | 0 | 0.01243676222596946 | 0.03478077571669491

2023-01-04 | -0.003004941524770918 | 0 | -0.000615174751179429 | 0 | -0.005410775373123566 | 0 | 0.004851338680952935 | 0 | -0.002867510828577178 | 0 | 0.463873974126194 | 0.1363543162062605 | 0.04124708083322726 | 0.04670229103200191 | 0.06668546013511481 | 0 | 0.01675392670157061 | 0 | 0 | 0.01179941002949858 | 0.03434471133586192

```

### 阈值 · 25行 × 5列

```text

年度 | 模型 | 最末训练日 | 行数 | 门槛

2023 | R | 2022-09-30 | 478 | 0.04183726960803994

2023 | I | 2022-09-30 | 478 | 0.04260744621586847

```

### 因子 · 1493行 × 30列

```text

date | 涨跌5 | 量比5 | 位置5 | 涨跌10 | 量比10 | 位置10 | 涨跌20 | 量比20 | 位置20 | 量价相关 | 量幅相关 | 量价交互 | 跌量占比 | 跌量占比变化 | 跌冲击 | 跌冲击变化 | 跌后反向 | 跌后反向变化 | 涨量占比 | 涨量占比变化 | 涨冲击 | 涨冲击变化 | 涨后反向 | 涨后反向变化 | 冲击差比 | 差比变化 | 区间位置 | 位置乘量 | 位置乘相关

2020-10-20 | -0.07928703134603565 | 0.8426173780886134 | 0.3419801045651568 | 0.05985566718551016 | 1.034170034831756 | 0.5030466568934541 | -0.04134135415333406 | 1.029926361731172 | 0.4735925296385436 | -0.2195428554518987 | 0.2906371273462834 | -0.0009350397666378615 | 0.5724408751006212 | 0.1246422503603595 | 19.09872912012084 | 1.725701936608125 | -1.65129361125898 | -12.54495921164384 | 0.405213995360045 | -0.130950586101852 | 19.65631204678882 | 2.741762527382352 | 12.80438094417283 | 32.15492235415643 | 0.01438736509830001 | 0.02775890395269847 | -0.2284710017574695 | 0.03912390103206171 | 0.05015917611379062

2020-10-21 | -0.06358974358974345 | 0.6847998442844432 | 0.3476038264465472 | -0.01297297297297295 | 0.9920512656771547 | 0.4206156590165966 | -0.07203659001397522 | 1.060449221997238 | 0.4327042512502654 | -0.1395349007955249 | 0.2016983854053283 | 0.003688568501707246 | 0.5828625636192646 | 0.1124977174133884 | 19.22325215201129 | 3.066756398416821 | -0.2208757430331295 | -3.519869840035462 | 0.3894800230355243 | -0.124118336960758 | 19.73980503915053 | 5.50550126410992 | 12.92329236957684 | 24.88657175695333 | 0.01325750401476239 | 0.07650664547754985 | -0.5553602811950793 | 0.2102753310502438 | 0.07749214174233023

```

### 风险核对 · 4行 × 5列

```text

阶段 | 距高点AUC | 模型AUC | 破位率 | 退出日破位率

23-25 | 0.8724173095681476 | 0.83796665779906 | 0.2334710743801653 | 0.2888888888888889

2026 | 0.8877724614566719 | 0.820520999468368 | 0.3783783783783784 | 0.5757575757575758

```

## 来源与复核

原研究包 `Muyuan_P0.zip` SHA256 `5815f00c8623d73e845e849128e3da6ac7ac780ce18cd0a1ab0ecdfbae72c32e`

原表 `Muyuan_P0.xlsx` SHA256 `0f793c7579042cc4b88769fee901e66dfdf2d06323c4b1332d99d475729846b2`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### P0.txt

````text
牧原 P0 03 | 已看过历史及截图，以下先固定后运行；非独立盲测
数据沿用02，交易期2023至2026-12-10。每年扩展重估，年初前60日隔离。2023至2025主比较，2026单报。沿用共同完整训练日、Ridge100、次开至第11开、训练90分位买、持10日，持仓及平仓当日忽略新开。无杠杆40万元。按原版成本。 
R 复现；I 加5日冲击差比及其5日变化；N 用R加20日区间位置与对数量比及量价相关的交互，T 随机森林同N特征200棵深2叶至少40；J 为I和N合并线性。均不改门槛或选参。
E 只改R的退出。逻辑回归C0.1及Ridge100用J和涨跌量份额变化、15分钟修复/回吐预测未来5日相对当前收盘的最低价跌4%、突破近20日最高价概率及高低空间。风险分为跌破概率、负突破概率、预期下行空间减上行空间三个训练标准分的均值。超过训练80分位在次开卖，否则按原到期。主比较复用R实际买入日，空出的时间不另买。另报允许提前再入和J加退出，不用于择优。
主检验为 I N T J E 分别对R日净收益差，2023-25配对循环60日块5000次双侧中心化检验、Holm 5%；复合收益与回撤另列。双倍滑点佣金、剔除最高收益交易、逐年、连续及同买点归因。截图仅诊断，延续前5至20日及1至5日，不用作调参。

````

### README.txt

````text
在解压目录先 python backtest.py 再 python export.py。result.bin 仅使用自行复算的缓存。数据来源为上一轮 Muyuan5m.zip。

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

### backtest.py

````python
from feature import *
from sklearn.ensemble import RandomForestRegressor
for line in open('lock3'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
hi=d.high*d.factor;lo=d.low*d.factor;op=d.open*d.factor
Y=op.shift(-11)/op.shift(-1)-1
H=hi.rolling(20).max();L=lo.rolling(20).min()
X['冲击差比']=(X.涨冲击-X.跌冲击)/(X.涨冲击+X.跌冲击)
X['差比变化']=X.冲击差比.diff(5)
X['区间位置']=2*(C-L)/(H-L)-1
X['位置乘量']=X.区间位置*np.log(X.量比5)
X['位置乘相关']=X.区间位置*X.量价相关
r=A[::3]+A[1::3]+B[9:];im=['冲击差比','差比变化'];non=['区间位置','位置乘量','位置乘相关']
models={'R':r,'I':r+im,'N':r+non,'T':r+non,'J':r+im+non}
e=models['J']+['涨量占比变化','跌量占比变化','涨后反向','跌后反向']
down=(1-lo.rolling(5).min().shift(-5)/C).clip(lower=0);up=(hi.rolling(5).max().shift(-5)/C-1).clip(lower=0)
loss=(down>=.04).astype(float).where(down.notna());new=(hi.rolling(5).max().shift(-5)>H).astype(float).where(up.notna())
S=pd.DataFrame(index=D);cuts=[];valid=ok&X[e].notna().all(axis=1).values
for yr in range(2023,2027):
 t=D.searchsorted(str(yr));te=D.str.startswith(str(yr));tr=(ids<t-60)&valid
 assert (te<=valid).all() and ids[tr].max()+11<t
 for nm,cols in models.items():
  m=RandomForestRegressor(n_estimators=200,max_depth=2,min_samples_leaf=40,random_state=31415) if nm=='T' else make_pipeline(StandardScaler(),Ridge(alpha=100))
  m.fit(X.loc[tr,cols],Y[tr]);a=m.predict(X.loc[te,cols]);cut=np.quantile(m.predict(X.loc[tr,cols]),.9)
  S.loc[te,nm]=a;S.loc[te,nm+'买']=(a>=cut)*1
  cuts.append([yr,nm,D[ids[tr].max()],tr.sum(),cut])
 z={}
 for k,y in [('破位',loss),('新高',new),('下行',down),('上行',up)]:
  binary=k in ('破位','新高')
  m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000) if binary else Ridge(alpha=100)).fit(X.loc[tr,e],y[tr])
  u=X[e].loc[tr|te];z[k]=pd.Series(m.predict_proba(u)[:,1] if binary else m.predict(u),index=u.index);S.loc[te,k]=z[k].loc[D[te]]
 a=pd.concat([z['破位'],-z['新高'],z['下行']-z['上行']],axis=1);train=a.loc[D[tr]]
 risk=((a-train.mean())/train.std()).mean(axis=1);cut=risk.loc[D[tr]].quantile(.8)
 S.loc[te,'风险']=risk.loc[D[te]];S.loc[te,'退出']=(risk.loc[D[te]]>=cut)*1
 cuts.append([yr,'退出',D[ids[tr].max()],tr.sum(),cut])
def frame(rows,h):return pd.DataFrame(rows,columns=h.split())
start=D.searchsorted('2023');idx=D[start:];nav={};orders=[];stats=[];books={};runs=list(models)+['E','再入','合并','持有']
for cost in [1,2]:
 for name in runs:
  cash=400000;qty=0;curve=[];buys=[];closed=[];held=[];bn='J' if name=='合并' else name if name in models else 'R'
  for i in range(start,N):
   day=D[i];o=d.open.iloc[i];ref=d.ref.iloc[i];cash+=qty*d['div'].iloc[i];assert d.split.iloc[i]==1
   buy=(i in books[cost,'R']) if name=='E' else name=='持有' or S[bn+'买'].iloc[i-1]==1
   risk=name in ('E','再入','合并') and S.退出.iloc[i-1]==1
   if qty and name!='持有' and (i-entry>=10 or risk) and o>round(ref*.9,2):
    amt=qty*o;cash+=amt*(1-cost*.0002-(.001 if day<'2023-08-28' else .0005))-cost*max(5,amt*.00025)
    ret=cash/base-1;closed.append((i,ret));orders.append([cost,name,D[entry],d.open.iloc[entry],day,o,i-entry,'到期' if i-entry>=10 else '风险',ret]);qty=0
   elif not qty and buy and o<round(ref*1.1,2):
    base=cash;entry=i;buys.append(i);qty=int(cash/(100*o*(1+cost*.0005)))*100;amt=o*qty;cash-=amt*(1+cost*.0002)+cost*max(5,amt*.00025)
   assert cash>=0
   curve.append(cash+qty*d.close.iloc[i]);held.append(int(qty>0))
  if qty:orders.append([cost,name,D[entry],d.open.iloc[entry],D[-1],d.close.iloc[-1],N-1-entry,'盯市',curve[-1]/base-1])
  if name=='E':assert buys==books[cost,'R']
  books[cost,name]=buys;v=np.array([400000]+curve)
  if cost==1:nav[name]=v[1:]
  for title,mask in [('23-25',idx<'2026'),('全期',idx>='2023')]+[(str(y),idx.str.startswith(str(y))) for y in range(2023,2027)]:
   ix=np.where(mask)[0];sub=v[ix[0]:ix[-1]+2];cl=[ret for j,ret in closed if j-start in ix];total=sub[-1]/sub[0]-1
   stats.append([cost,name,title,sum(j-start in ix for j in buys),len(cl),sum(t>0 for t in cl),sum(np.array(held)[ix]),sub[-1],total,(sub/np.maximum.accumulate(sub)-1).min(), (1+total)/(1+max(cl))-1 if cl and title in ['全期','23-25'] else None])
stats=frame(stats,'摩擦 模型 区间 买入 平仓 盈利 在场 期末 收益 回撤 去最佳平仓')
tx=frame(orders,'摩擦 模型 买日 买价 结束 末价 持有 原因 收益')
assert abs(nav['R'][-1]-582685.9847)<.01
print(stats.query("摩擦==1 and 区间 in ['23-25','全期']").round(4).to_string(index=False))
ref=tx.query("摩擦==1 and 模型=='R'").set_index('买日');pairs=tx.query("摩擦==1 and 模型=='E'").set_index('买日').join(ref[['结束','收益']],rsuffix='原');pairs['差']=pairs.收益-pairs.收益原
print(pairs.query("原因=='风险'").round(4).to_string())
nav=pd.DataFrame(nav,index=idx);ret=nav/nav.shift().fillna(400000)-1
rng=np.random.default_rng(3103);x=ret.loc[:'2025-12-31'];n=len(x);a=((rng.integers(n,size=(5000,13,1))+np.arange(60))%n).reshape(5000,-1)[:,:n]
tests=[]
for nm in ['I','N','T','J','E']:
 q=(x[nm]-x.R).values*10000;mean=q.mean();boot=q[a].mean(axis=1)
 tests.append([nm,mean,*np.quantile(boot,[.025,.975]),(1+(abs(boot-mean)>=abs(mean)).sum())/5001])
tests=frame(tests,'模型 日差bp 低bp 高bp p').sort_values('p');tests['Holm']=(tests.p*np.arange(5,0,-1)).cummax().clip(upper=1);print(tests.round(4))
diag=[];events=[]
for title,mask in [('23-25',D<'2026'),('2026',D>='2026'),('全期',ids>=0)]:
 u=mask&(ids>=start);a=u&Y.notna();c=u&loss.notna()
 for nm in models:
  v=a&S[nm+'买'].eq(1);diag.append([title,nm,a.sum(),spearmanr(S.loc[a,nm],Y[a]).statistic,abs(S.loc[a,nm]-Y[a]).mean(),v.sum(),Y[v].mean()])
 v=c&S.退出.eq(1);print(title,'风险 AUC',auc(loss[c],S.破位[c]),'新高',auc(new[c],S.新高[c]),'综合',auc(loss[c],S.风险[c]),'日数',v.sum(),'破位基率',loss[c].mean(),'退出时',loss[v].mean())
 for nm,y in [('破位',loss),('新高',new),('下行',down),('上行',up),('风险',loss)]:
  diag.append([title,nm,c.sum(),auc(y[c],S.loc[c,nm]) if nm in ['破位','新高','风险'] else spearmanr(y[c],S.loc[c,nm]).statistic,abs(S.loc[c,nm]-y[c]).mean() if nm!='风险' else None,v.sum(),y[v].mean()])
for day,side in [('06-25','底'),('07-16','顶'),('08-04','底'),('09-04','顶'),('10-15','底'),('11-16','顶')]:
 i=D.get_loc('2026-'+day)
 for x,y in [(5,20),(1,5)]:
  u=(ids>=i-y)&(ids<=i-x)
  sigs=[nm+'买' for nm in models] if side=='底' else ['退出']
  for nm in sigs:
   hits=D[u&S[nm].eq(1)]
   actions=tx[(tx.摩擦==1)&(tx.模型==nm[0])] if side=='底' else tx.query("摩擦==1 and 模型=='E' and 原因=='风险'")
   trades=actions['买日' if side=='底' else '结束'].isin(D[ids[u]+1])
   events.append([day,side,x,nm,' '.join(hits.str[5:]) or '—',trades.sum()])
events=frame(events,'日期 转向 提前 信号 触发日 执行数')
print(events.to_string(index=False));print(stats.query("摩擦==2 and 区间=='全期'").round(4))
diag=frame(diag,'样本 模型 样本数 秩相关或AUC MAE 触发数 触发后均值');print(diag.round(4))
print(tx.query("摩擦==1 and 模型=='T'").round(4))
print(stats.query("摩擦==1 and 模型 in ['R','T'] and 区间=='2026'").round(4))
S['未来收益']=Y;S['未来破位']=loss;S['未来新高']=new;S['未来下行']=down;S['未来上行']=up
import pickle
tables={'账户':stats,'统计':tests,'拐点':events,'同买点退出':pairs.reset_index(),'预测':diag,'逐笔':tx,'净值':nav.rename_axis('日期').reset_index(),'信号':S.loc[idx].reset_index(),'阈值':frame(cuts,'年度 模型 最末训练日 行数 门槛'),'因子':X.loc[valid].reset_index()}
with open('result.bin','wb') as f:pickle.dump(tables,f)

````

### export.py

````python
import pandas as pd
from sklearn.metrics import roc_auc_score
t=pd.read_pickle('result.bin')
s=t['信号'].set_index('date');d=pd.read_csv('data.csv',index_col=0)
a=d.close*d.factor/(d.high*d.factor).rolling(20).max()
rows=[]
for name,u in [('23-25',s.loc[:'2025']),('2026',s.loc['2026':]),('全期',s)]:
 y=u.未来新高.dropna();z=u.未来破位.dropna();rows.append([name,roc_auc_score(y,a[y.index]),roc_auc_score(y,u.新高[y.index]),z.mean(),z[u.退出[z.index]==1].mean()])
t['风险核对']=pd.DataFrame(rows,columns=['阶段','距高点AUC','模型AUC','破位率','退出日破位率'])
notes=['牧原股份 002714   /   第三轮 P0 回放    2023年至2026年12月10日','结论：保留R研究基线。新增五项均未通过Holm。T的优势集中在早期，E的同买点结果更差。','R 量价基线；I 冲击差比；N 位置交互；T 浅层树；J 联合；E 同买点动态卖；再入为R自由再入；合并为J自由再入。','主比较为2023—2025年。全期包含看过的2026年。区间逐年连续带仓，期末为账户实际金额，回撤按区间起点及后续日收盘计算。','摩擦1按单侧滑点2bp、佣金2.5bp最低5元，卖印花税2023-08-28前10bp其后5bp。摩擦2只将佣金和滑点翻倍。','开盘估算10%涨跌停同向拒单，100股整数买入。除权日税前现金分红，未计过户费、税后差额、排队和额外冲击。无现金利息。','去最佳平仓按总净值因子除以最高已平仓收益因子计算，不重新分配整手。E在原始买点照买，风险退出不重置买入日。','拐点表提前5指5至20日，提前1指1至5日，两者含第5日，执行数按次日成交。收益信号不等于底部确认，风险信号也不代表账户持仓。','预测表：买入模型看10日收益秩相关。破位、新高、风险用AUC，两种空间用秩相关。退出类触发均按综合风险筛选。新高对照为事后追加诊断。','信号表未来字段只用于评估。风险为标准分，不是概率。5日空间基于预测日收盘，非入场后收益。统计表是固定策略的抽样差异，未涵盖反复研究的选择偏差。']+open('P0.txt').read().splitlines()
full=t['账户'].query("摩擦==1 and 区间=='全期'");t={'结论':pd.DataFrame({'牧原 P0 研究说明':notes}),'总览':full,**t}
with pd.ExcelWriter('Muyuan_P0.xlsx',engine='xlsxwriter') as w:
 book=w.book;head=book.add_format({'bg_color':'#123354','font_color':'white','bold':True});num=book.add_format({'num_format':'0.0000'});pct=book.add_format({'num_format':'0.00%'});cash=book.add_format({'num_format':'#,##0.00'});wrap=book.add_format({'text_wrap':True,'valign':'vcenter'})
 for name,v in t.items():
  v.to_excel(w,sheet_name=name,index=False);ws=w.sheets[name];ws.freeze_panes(1,int(name!='结论'));ws.set_zoom(85);ws.set_default_row(50 if name=='结论' else 20);ws.write_row(0,0,list(v),head)
  if name=='结论':ws.set_column(0,0,120,wrap);continue
  ws.autofilter(0,0,len(v),len(v.columns)-1)
  for i,c in enumerate(v):
   ws.set_column(i,i,76 if c=='触发日' else 15,cash if c=='期末' or name=='净值' else pct if c in ['收益','回撤','去最佳平仓','差','收益原','破位率','退出日破位率'] else num if v[c].dtype==float else None)
 chart=book.add_chart({'type':'line'})
 for col,color in [(1,'#087C76'),(4,'#C57527'),(6,'#99549A'),(9,'#96A3B4')]:
  chart.add_series({'name':['净值',0,col],'categories':['净值',1,0,len(t['净值']),0],'values':['净值',1,col,len(t['净值']),col],'line':{'color':color,'width':1.4}})
 chart.set_x_axis({'interval_unit':121});chart.set_y_axis({'num_format':'#,##0'});chart.set_title({'name':'连续账户权益（元）'});w.sheets['总览'].insert_chart('A13',chart,{'x_scale':2.1,'y_scale':1.35})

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
