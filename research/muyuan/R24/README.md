# R24 · 纯量价下探预测

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

纯量价研究比较单项与组合、分年和错位实验，检查预警是否只在特定行情有用。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 15行 × 1列

```text

牧原股份  /  R24  /  纯量价检验                                    2026年12月18日

筛选结论    12项单因子与全组合各预测3个目标。39项中仅P05对下探的预测通过本轮Holm检验，保留观察。未验证买卖点或实盘收益。

强度判断    P05使下探均方误差降低1.54%，但相对滚动60日均值仅降低0.18%，60日块重采样区间约 -13.30% 至 +15.08%。后者为追加诊断。

反例    4个案例的近5日均额均超过之前20日，P05均为零。P05取零仍会因标准化和系数重估改变预测。首小时缩量与整周缩量要分开。

窗口    日线取2016-12-09至2026-12-10。牧原分钟从2020-09-01开始，1521天。20股分钟2020-07起含预热，截止2026-08-06。

预测    全模式从分钟因子齐备起训练，日线模式另用较长历史。每年只用上年末前已退出的标签扩展训练。2023起滚动测试，至2026-06-24前后以退出不晚于当日为限。

标签    次开为起点，收益到第11个开盘。上探和下探用第1至10日最高和最低相对次开变化，下探越负风险越大。没有成交、账户或成本模拟。

统计    改善为1减新均方误差与基准均方误差之比。误差列为均方根。区间为损失差除原基准均方误差的未校正区间。零误差列为预测恒为零的误差。

稳健性    主检验单侧循环块Bootstrap，60日块5000次，Holm只涵盖本轮39项。十组错位每隔10行抽样。历史反复研究，828条重叠预测不能视作独立试验。

迁移    固定20股按自身历史重训。养殖、煤炭、航运含港口、金属各5只，行业列为改善均值。非留一行业训练。存在幸存偏差和行业内相关。

用法    先看因子总览、主检验，再看拆分与分组。案例和盘中为已知日期复盘。上涨日为收涨日事后筛选的Spearman相关。案例、错位、分组及多期限均只作探索。

分组    近5日均额小于之前20日为缩量，跑赢指5日个股与同行日收益之差求和为正。跌超5包含恰好跌5%。首末小时量比用成交股数除前20日同时段中位数。

复算    安装requirements.txt，依次运行study.py、audit.py、book.py。lock保存方案及输入校验。五分钟npz含复权开收、股数与日期，日线统一用assets.csv.gz。

来源    R22及R23快照。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。早期成交额含估算。分钟详见data_notes.md。

质检    对照股分钟来自neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。中远海特3天开收差1分。本轮分钟只用日内相对变化。

```

### 因子总览 · 14行 × 5列

```text

因子 | 说明 | 上探 | 下探 | 收益

P01 | 单位成交额涨幅 | 0.00026341283326 | -0.0001752027112233 | -0.0008542714578026

P02 | 五日效率斜率 | -0.000211413150218 | 0.0005305614814667 | -0.0001163859268325

P03 | 下跌价格冲击 | -0.0288825477885648 | 0.0140798494015698 | -0.0226213351827694

P04 | 下跌后修复 | 0.0042214532616616 | -0.0113293083916036 | 0.002773980232578

P05 | 缩量相对强度 | 0.0009536395864994 | 0.0153872453207969 | 0.0013739766598428

P06 | 同行成交份额 | -0.0218607588007187 | -0.0322131525415751 | -0.0247474412586775

P07 | 同行广度 | 0.0020481937534131 | -0.0080886058636089 | -0.0044757306788996

```

### 主检验 · 40行 × 21列

```text

代码 | 行业 | 模式 | 期限 | 目标 | 因子 | 样本 | 改善 | 下界 | 上界 | p | 基准误差 | 新误差 | 零误差 | Holm | 正向家数 | 中位改善 | 养殖 | 煤炭 | 航运 | 金属

002714 | 牧原 | 全 | 10 | 下探 | P05 | 828 | 0.0153872453207969 | 0.0072075776543903 | 0.0237663111781876 | 0.0001999600079984 | 0.0380622445868026 | 0.037768272801373 | 0.056558945553303 | 0.0077984403119376 | 6 | -0.0016556168465717 | -0.0007122293315865 | -0.0024477205993622 | -0.001787321372438 | -0.0009509267874767

002714 | 牧原 | 全 | 10 | 下探 | P03 | 828 | 0.0140798494015698 | -0.0067200319530642 | 0.0355014157004687 | 0.0929814037192561 | 0.0380622445868026 | 0.0377933393592559 | 0.056558945553303 | 1 | 10 | -0.0021212678942592 | -0.0043943040494323 | -0.0043543076229582 | -0.0004341235425324 | -0.0162429990503922

002714 | 牧原 | 全 | 10 | 收益 | P05 | 828 | 0.0013739766598428 | -0.0012588534619105 | 0.0039401050239851 | 0.1411717656468706 | 0.0604384388145114 | 0.0603969040405106 | 0.0590388588384326 | 1 | 3 | -0.0016072729925474 | -0.0013736735149554 | -0.0022971803406022 | -0.0022060332010111 | -0.0064199595087347

002714 | 牧原 | 全 | 10 | 下探 | P02 | 828 | 0.0005305614814667 | -0.0005869908341272 | 0.0017781739622849 | 0.1879624075184963 | 0.0380622445868026 | 0.0380521460667155 | 0.056558945553303 | 1 | 10 | 4.543093761130462e-05 | 0.0005734407064744 | -0.0006830956465883 | -0.0005941205368081 | -7.003515227388502e-05

002714 | 牧原 | 全 | 10 | 上探 | P07 | 828 | 0.0020481937534131 | -0.0037078342223283 | 0.0086525201770824 | 0.2399520095980803 | 0.0507997977169136 | 0.0507477471366548 | 0.0675805379393119 | 1 | 4 | -0.0082738766136815 | 0.0017185240489273 | -0.0067328182388759 | -0.0178359663065108 | -0.011622696812156

002714 | 牧原 | 全 | 10 | 下探 | P11 | 828 | 0.0004685933212108 | -0.0018446190511032 | 0.0029397287631355 | 0.3349330133973205 | 0.0380622445868026 | 0.0380533256850439 | 0.056558945553303 | 1 | 7 | -0.000534118632461 | -0.0025688591527085 | -0.0014625779830481 | -0.0012216544190048 | -0.0011412664330551

002714 | 牧原 | 全 | 10 | 上探 | P04 | 828 | 0.0042214532616616 | -0.0200019224370926 | 0.0278890598436089 | 0.3685262947410518 | 0.0507997977169136 | 0.0506924598307593 | 0.0675805379393119 | 1 | 4 | -0.0038914341883042 | -0.0023538137311539 | -0.0093196418758366 | -0.006674414536578 | -0.009509769345393

```

### 年度 · 157行 × 5列

```text

目标 | 因子 | 年份 | 样本 | 改善

收益 | P01 | 2023 | 242 | -0.0032223706309101

收益 | P01 | 2024 | 242 | 0.0004328314319686

```

### 分组 · 4行 × 7列

```text

分组 | 天数 | 平均下探 | 跌超5占比 | 平均上探 | 平均收益 | 预测下探

未缩量 | 349 | -0.048152180738678 | 0.3982808022922636 | 0.0444480116135503 | -0.0091814533937469 | -0.0540734159848823

缩量跑赢 | 238 | -0.0442050462861299 | 0.3109243697478991 | 0.0452200353347087 | 0.0001415887797653 | -0.0539647720576179

```

### 拆分 · 9行 × 3列

```text

模型 | 均方根误差 | 相对基准改善

基准 | 0.0380622445868026 | 0

加相对 | 0.0380635745682665 | -6.988577340383273e-05

```

### 错位 · 11行 × 3列

```text

起点 | 样本 | 改善

0 | 83 | 0.0082522681772394

1 | 83 | 0.0278277135271195

```

### 案例 · 5行 × 15列

```text

日期 | 收盘 | 额比 | 相对 | P05 | 下探10 | 上探10 | 收益10 | 基准 | 加相对 | 加缩量 | 加额比 | 主模型 | 分量 | 分量加交互

2026-09-04 | 43.97 | 1.055499790684636 | 0.0012437141672543 | 0 | -0.072992700729927 | 0.0047901459854013 | -0.0561131386861313 | -0.0491900843083025 | -0.04920265622996 | -0.0493022579585964 | -0.0490395957665578 | -0.0496308018354344 | -0.0493186027359539 | -0.0499826627246486

2026-10-29 | 41.15 | 1.229922393037567 | -0.0145330022834386 | 0 | -0.0195982361587456 | 0.1036256736893679 | 0.0926016658500736 | -0.0484840424606427 | -0.048491687830179 | -0.0488015794838987 | -0.0486502817846287 | -0.0492301684227865 | -0.048812270469989 | -0.0493503199521095

```

### 盘中 · 5行 × 8列

```text

日期 | 首时涨幅 | 余下涨幅 | 尾时涨幅 | 收盘距五分钟最高 | 首时量比 | 末时量比 | 下跌量占比

2026-09-04 | 0.0251781472684085 | 0.0187673772011121 | -0.0036256514842512 | -0.0074492099322799 | 1.297181156238917 | 1.577221941633881 | 0.3710403805622236

2026-10-29 | 0.0052329927734862 | 0.0200793257312839 | 0.0066046966731896 | -0.0004857906242411 | 0.766306720186228 | 1.392063187199609 | 0.3666429043292538

```

### 上涨日 · 22行 × 4列

```text

指标 | 目标 | 天数 | 秩相关

首时涨幅 | 下探10 | 374 | -0.1260173705019459

首时涨幅 | 收益10 | 374 | -0.0882168014394528

```

### 全比较 · 928行 × 11列

```text

代码 | 行业 | 模式 | 期限 | 目标 | 因子 | 样本 | 改善 | 基准误差 | 新误差 | 零误差

002714 | 牧原 | 全 | 5 | 收益 | P01 | 833 | -0.000319042092577 | 0.0451808173080999 | 0.0451880240245834 | 0.0446965304791288

002714 | 牧原 | 全 | 5 | 收益 | P02 | 833 | -0.0005256312137318 | 0.0451808173080999 | 0.0451926899720637 | 0.0446965304791288

```

### 审计 · 829行 × 20列

```text

日期 | 收盘 | 额比 | 相对 | P05 | 下探10 | 上探10 | 收益10 | 基准 | 加相对 | 加缩量 | 加额比 | 主模型 | 分量 | 分量加交互 | 分组 | 跌超5 | 滚动 | 主模型平方误差 | 基准平方误差

2023-01-03 | 47.44 | 0.7264479009463445 | -0.043597935309574 | -0.0119263067183394 | -0.0116033755274261 | 0.0603375527426159 | 0.0426160337552743 | -0.0583682560077065 | -0.0583252668899931 | -0.0613089859340383 | -0.0603411652590829 | -0.051123469391564 | -0.0612642780793477 | -0.0543553236311778 | 缩量跑输 | False | -0.06399642300295 | 0.0015618378190302 | 0.0021869540463349

2023-01-04 | 47.46 | 0.6843758954232786 | -0.0260474688797719 | -0.008221209041668 | -0.0178010471204188 | 0.0525654450261778 | 0.0167539267015706 | -0.0552138565017527 | -0.055191562507764 | -0.057220722516905 | -0.0557473738903907 | -0.0499084779369101 | -0.0571976696507958 | -0.0520475621677553 | 缩量跑输 | False | -0.0625644890849938 | 0.0010308871136357 | 0.001399718305804

```

### 下探预测 · 944行 × 15列

```text

日期 | 收盘 | 额比 | 相对 | P05 | 下探10 | 上探10 | 收益10 | 基准 | 加相对 | 加缩量 | 加额比 | 主模型 | 分量 | 分量加交互

2023-01-03 | 47.44 | 0.7264479009463445 | -0.043597935309574 | -0.0119263067183394 | -0.0116033755274261 | 0.0603375527426159 | 0.0426160337552743 | -0.0583682560077065 | -0.0583252668899931 | -0.0613089859340383 | -0.0603411652590829 | -0.051123469391564 | -0.0612642780793477 | -0.0543553236311778

2023-01-04 | 47.46 | 0.6843758954232786 | -0.0260474688797719 | -0.008221209041668 | -0.0178010471204188 | 0.0525654450261778 | 0.0167539267015706 | -0.0552138565017527 | -0.055191562507764 | -0.057220722516905 | -0.0557473738903907 | -0.0499084779369101 | -0.0571976696507958 | -0.0520475621677553

```

### 质检 · 22行 × 4列

```text

代码 | 交易日 | 开收偏差天数 | 最大偏差元

002714 | 1521 | 0 | 1.4210854715202e-14

300498 | 1481 | 0 | 3.552713678800501e-15

```

## 来源与复核

原研究包 `Muyuan_R24.zip` SHA256 `e29b1fa3c361ab4f9546bebdf62f1df8429c234c90e782cf0e40dc7b55cb6d35`

原表 `Muyuan_R24.xlsx` SHA256 `9606ed33713f1681d53d995bdb8b59cb6d624a7e1db469bdc501e54434f1f3ce`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README24.txt

````text
牧原股份  /  R24  /  纯量价检验                                    2026年12月18日
筛选结论    12项单因子与全组合各预测3个目标。39项中仅P05对下探的预测通过本轮Holm检验，保留观察。未验证买卖点或实盘收益。
强度判断    P05使下探均方误差降低1.54%，但相对滚动60日均值仅降低0.18%，60日块重采样区间约 -13.30% 至 +15.08%。后者为追加诊断。
反例    4个案例的近5日均额均超过之前20日，P05均为零。P05取零仍会因标准化和系数重估改变预测。首小时缩量与整周缩量要分开。
窗口    日线取2016-12-09至2026-12-10。牧原分钟从2020-09-01开始，1521天。20股分钟2020-07起含预热，截止2026-08-06。
预测    全模式从分钟因子齐备起训练，日线模式另用较长历史。每年只用上年末前已退出的标签扩展训练。2023起滚动测试，至2026-06-24前后以退出不晚于当日为限。
标签    次开为起点，收益到第11个开盘。上探和下探用第1至10日最高和最低相对次开变化，下探越负风险越大。没有成交、账户或成本模拟。
统计    改善为1减新均方误差与基准均方误差之比。误差列为均方根。区间为损失差除原基准均方误差的未校正区间。零误差列为预测恒为零的误差。
稳健性    主检验单侧循环块Bootstrap，60日块5000次，Holm只涵盖本轮39项。十组错位每隔10行抽样。历史反复研究，828条重叠预测不能视作独立试验。
迁移    固定20股按自身历史重训。养殖、煤炭、航运含港口、金属各5只，行业列为改善均值。非留一行业训练。存在幸存偏差和行业内相关。
用法    先看因子总览、主检验，再看拆分与分组。案例和盘中为已知日期复盘。上涨日为收涨日事后筛选的Spearman相关。案例、错位、分组及多期限均只作探索。
分组    近5日均额小于之前20日为缩量，跑赢指5日个股与同行日收益之差求和为正。跌超5包含恰好跌5%。首末小时量比用成交股数除前20日同时段中位数。
复算    安装requirements.txt，依次运行study.py、audit.py、book.py。lock保存方案及输入校验。五分钟npz含复权开收、股数与日期，日线统一用assets.csv.gz。
来源    R22及R23快照。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。早期成交额含估算。分钟详见data_notes.md。
质检    对照股分钟来自neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。中远海特3天开收差1分。本轮分钟只用日内相对变化。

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

### protocol.txt

````text
R24 纯量价。重复历史的时间外检验，非全新盲测。牧原与20只对照各自扩展训练，2016-12-09开始日线，分钟从2020-09起。按年从2023至2026-06-24测试，退出日须早于训练截止年界且测试标签不跨6月24日。其后仅案例。固定同行剔除自身，港口并入航运，20股同行不纳入牧原。
P01日涨幅除相对前20日成交额，P02五日推动效率斜率，P03五日平均负向五分钟累计跌幅除下跌成交量相对前20日日量，P04日内前36根最差负收益后15/30/60分钟修复比例均值再取5日均，P05近5日相对同行强度乘缩量幅度，P06同行成交额市场份额5日均比之前20日均，P07同行上涨、站20线、20日新高、放量涨占比5日均的平均，P08个股相对同行最近5日超额减前5日，P09收盘相对近20日最高的距离用20日范围缩放，P10五分钟正收益份额平方和5日均，P11近5日成交放大乘20日位置乘价格重心滞后于收盘涨幅，P12五日日内减隔夜对数收益。
基准日收益1/5/20/60、20日波动、当日相对额、行业5日收益。固定标准化岭回归惩罚0.1倍样本量，同训练测试行逐项增加，另检验全部。次开至第11开收益和期间最高涨幅、最低跌幅，39项共同Holm，60日循环块5000次单侧损失改善检验。额外5/20日及20股方向、年度拆解仅诊断。不根据结果翻转信号或重选参数。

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

### audit.py

````python
import pandas as pd,numpy as np
x=pd.read_csv('面板.csv',index_col=0)
d=pd.read_csv('assets.csv.gz');d=d[d.code==2714].set_index('dt')
x['额比']=d.amount.rolling(5).mean()/d.amount.shift(5).rolling(20).mean()
x['相对']=x.r1.rolling(5).sum()-x.peer
x['缩量']=(1-x.额比).clip(lower=0)
x['收盘']=d.c
a=pd.read_csv('预测.csv.gz');a=a[(a.目标=='下探')&(a.期限==10)].set_index('日期')
assert np.allclose(x.loc[a.index,'P05'],(x.缩量*x.相对).loc[a.index])
base=x.columns[:7].tolist()
z=x.dropna(subset=x.columns[:19].tolist()+['end10'])
def pred(t,q,cols):
 mu=t[cols].mean();sd=t[cols].std()
 A=((t[cols]-mu)/sd).clip(-5,5).values;B=((q[cols]-mu)/sd).clip(-5,5).values
 B-=A.mean(0);A-=A.mean(0);y=t.下探10.values
 coef=np.linalg.solve(A.T@A+np.eye(len(cols))*.1*len(y),A.T@(y-y.mean()))
 return B@coef+y.mean(),coef[-1]
rows=[]
for year in range(2023,2027):
 t=z[z.end10<str(year)];q=z[z.index.str.startswith(str(year))].copy()
 row=q[['收盘','额比','相对','P05','下探10','上探10','收益10']].copy()
 for name,cols in [('基准',[]),('加相对',['相对']),('加缩量',['缩量']),('加额比',['额比']),('主模型',['P05']),('分量',['相对','缩量']),('分量加交互',['相对','缩量','P05'])]:
  row[name],coef=pred(t,q,base+cols)
  if name=='主模型':print(year,len(t),coef)
 rows.append(row)
r=pd.concat(rows);w=r.loc[a.index].copy();assert np.allclose(w.主模型,a.P05)
l=w.iloc[:,7:].sub(w.下探10,axis=0)**2
loss=l.mean();res=pd.DataFrame({'均方根误差':loss**.5,'相对基准改善':1-loss/loss.基准});print(res);res.to_csv('拆分.csv')
print(1-loss.分量加交互/loss.分量)
print('offsets',[round(1-l.主模型.iloc[i::10].mean()/l.基准.iloc[i::10].mean(),4) for i in range(10)])
w['分组']=np.where(w.缩量 if '缩量' in w else w.额比>=1,'未缩量',np.where(w.相对>0,'缩量跑赢','缩量跑输'))
w['跌超5']=w.下探10<=-.05
tab=w.groupby('分组').agg(天数=('相对','size'),平均下探=('下探10','mean'),跌超5占比=('跌超5','mean'),平均上探=('上探10','mean'),平均收益=('收益10','mean'),预测下探=('主模型','mean'))
print(tab);tab.to_csv('分组.csv')
case=r.loc[['2026-09-04','2026-10-29','2026-11-03','2026-11-16']];print(case.round(4).T);case.to_csv('案例.csv');r.to_csv('下探预测.csv')
naive=x.下探10.shift(11).rolling(60).mean().loc[w.index]
print('naive',np.sqrt(((naive-w.下探10)**2).mean()))
m=np.load('002714.npz');c=m['c'];o=m['o'];v=m['v']
t=pd.DataFrame(index=m['dt'])
t['首时涨幅']=c[:,11]/o[:,0]-1;t['余下涨幅']=c[:,-1]/o[:,12]-1;t['尾时涨幅']=c[:,-1]/o[:,36]-1
t['收盘距五分钟最高']=c[:,-1]/c.max(1)-1
t['首时量比']=pd.Series(v[:,:12].sum(1),index=t.index).pipe(lambda s:s/s.shift().rolling(20).median())
t['末时量比']=pd.Series(v[:,-12:].sum(1),index=t.index).pipe(lambda s:s/s.shift().rolling(20).median())
t['下跌量占比']=(v*(c<o)).sum(1)/v.sum(1)
print(t.loc[case.index].round(4).T);t.loc[case.index].to_csv('盘中.csv')
s=w.copy();s['滚动']=naive;s['主模型平方误差']=l.主模型;s['基准平方误差']=l.基准;s.to_csv('审计.csv')
for n in [20,60,120]:
 delta=(l.基准-l.主模型).values
 b=pd.Series(delta).rolling(n).sum().max()
 print(n,'worst exclude', (delta.sum()-b)/l.基准.sum())
dlt=((naive-w.下探10)**2-l.主模型).values
N=len(dlt);idx=(np.random.default_rng(24).integers(N,size=(5000,14,1))+np.arange(60)).reshape(5000,-1)[:,:N]%N
print('vs rolling',dlt.mean()/((naive-w.下探10)**2).mean(),np.quantile(dlt[idx].mean(1)/((naive-w.下探10)**2).mean(),[.025,.975]))
from scipy.stats import spearmanr
sub=t.loc[w.index].join(x[['r1','下探10','收益10','上探10']]);sub=sub[sub.r1>0]
out=[]
for name in t:
 for col in ['下探10','收益10','上探10']:
  out.append([name,col,len(sub),spearmanr(sub[name],sub[col]).statistic])
pd.DataFrame(out,columns=['指标','目标','天数','秩相关']).to_csv('上涨日.csv',index=False)
metrics=[]
for j in range(10):
 f=l.iloc[j::10];metrics.append([j,len(f),1-f.主模型.mean()/f.基准.mean()])
pd.DataFrame(metrics,columns=['起点','样本','改善']).to_csv('错位.csv',index=False)
res.loc['滚动60']=[np.sqrt(((naive-w.下探10)**2).mean()),1-((naive-w.下探10)**2).mean()/loss.基准]
res.to_csv('拆分.csv')
assert len(a)==828 and len(pd.read_csv('主检验.csv'))==39

````

### book.py

````python
import pandas as pd,xlsxwriter as xl
r=pd.read_csv('主检验.csv')
n='单位成交额涨幅 五日效率斜率 下跌价格冲击 下跌后修复 缩量相对强度 同行成交份额 同行广度 相对强度变化 区间收盘位置 上涨集中度 高位放量背离 日内隔夜差 全组合'.split()
p=r.pivot(index='因子',columns='目标',values='改善').sort_index()
p.insert(0,'说明',n);p.to_csv('因子总览.csv')
b=xl.Workbook('Muyuan_R24.xlsx');hdr=b.add_format(dict(bg_color='#123552',font_color='white',bold=True,valign='vcenter'))
pct=b.add_format({'num_format':'0.000%;[Red]-0.000%;0.000%'});num=b.add_format({'num_format':'0.0000'})
s=b.add_worksheet('结论');s.set_column(0,0,125);s.hide_gridlines(2)
for i,line in enumerate(open('README24.txt')):
 s.set_row(i,37);s.write(i,0,line.strip(),hdr if not i else b.add_format(dict(text_wrap=True,valign='vcenter',bg_color=['#EBF6F6','#F6FAFD'][i%2])))
for name in '因子总览 主检验 年度 分组 拆分 错位 案例 盘中 上涨日 全比较 审计 下探预测 质检'.split():
 d=pd.read_csv(name+'.csv',dtype={'代码':str}).rename(columns={'Unnamed: 0':'模型','dt':'日期'})
 s=b.add_worksheet(name);s.freeze_panes(1,2);s.autofilter(0,0,len(d),len(d.columns)-1);s.set_row(0,26);s.hide_gridlines(2)
 for j,k in enumerate(d):
  s.write(0,j,k,hdr);s.set_column(j,j,23 if k=='说明' else 17)
  fmt=None
  if d[k].dtype.kind=='f':fmt=num if k in ['额比','收盘','p','Holm','首时量比','末时量比','秩相关','最大偏差元','主模型平方误差','基准平方误差'] else pct
  s.write_column(1,j,d[k].astype(object).where(d[k].notna(),None).tolist(),fmt)
  if k in ['改善','相对基准改善','中位改善'] or (name=='因子总览' and j>1):
   s.conditional_format(1,j,len(d),j,{'type':'3_color_scale','min_color':'#F4B9AE','mid_color':'#FFFFFF','mid_type':'num','mid_value':0,'max_color':'#6DCEBB'})
b.close()

````

### study.py

````python
import numpy as np,pandas as pd,hashlib
for row in open('lock'):
 h,p=row.split(); assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
A=pd.read_csv('assets.csv.gz',dtype={'code':str})
M=pd.read_csv('shsz.csv',index_col=0).amt*1e8
U=pd.read_csv('universe.csv',header=None,dtype=str).set_index(0)[2].replace('港口','航运')
T='002714'
D={k:v.set_index('dt').sort_index() for k,v in A.groupby('code')}
def market(d):
 c=d.c*d.f;r=c.pct_change();amt=d.amount
 return pd.DataFrame(dict(ret=r,amt=amt,width=((r>0).astype(float)+(c>c.rolling(20).mean())+(c>c.shift().rolling(20).max())+((r>0)&(amt>amt.shift().rolling(20).mean())))/4))
B={k:market(d) for k,d in D.items()}
def panel(k):
 d=D[k];c=d.c*d.f;o=d.o*d.f;h=d.h*d.f;l=d.l*d.f
 group=U.get(k,'养殖');peers=[B[i] for i in U[U==group].index if i!=k]
 b=pd.concat(peers).groupby(level=0);pr=b.ret.mean();m=(b.amt.sum()/M)
 a=d.amount/d.amount.shift().rolling(20).mean();r=c.pct_change()
 x=pd.DataFrame({'r'+str(i):c.pct_change(i) for i in (1,5,20,60)})
 x['vol']=r.rolling(20).std();x['a']=a;x['peer']=pr.rolling(5).sum()
 x['P01']=r/a;x['P02']=sum((2-i)*x.P01.shift(i) for i in range(5))/10
 z=np.load(k+'.npz');cc=z['c'];v=z['v'];t=z['dt'];rr=cc/np.column_stack([z['o'][:,0],cc[:,:-1]])-1
 assert cc.shape==(len(t),48) and np.all(np.diff(np.searchsorted(d.index,t))==1)
 S=lambda y:pd.Series(y,index=t)
 neg=S((v*(rr<0)).sum(1))/S(v.sum(1)).shift().rolling(20).mean()
 x['P03']=(S(-np.minimum(rr,0).sum(1))/neg.replace(0,np.nan)).rolling(5).mean()
 i=np.arange(len(t));j=rr[:,:36].argmin(1);loss=-rr[i,j]
 rec=sum((cc[i,j+n]/cc[i,j]-1) for n in (3,6,12))/3
 x['P04']=S(np.clip(rec/np.maximum(loss,.00001),-2,2)*(loss>0)).rolling(5).mean()
 e=(r-pr.reindex(r.index)).rolling(5).sum()
 rel=d.amount.rolling(5).mean()/d.amount.shift(5).rolling(20).mean()
 x['P05']=e*(1-rel).clip(lower=0);x['P06']=m.rolling(5).mean()/m.shift(5).rolling(20).mean()
 x['P07']=b.width.mean().rolling(5).mean();x['P08']=e-e.shift(5)
 lo=l.rolling(20).min();x['P09']=(c-lo)/(h.rolling(20).max()-lo)
 pos=np.maximum(rr,0);x['P10']=S((pos**2).sum(1)/np.maximum(pos.sum(1)**2,1e-14)).rolling(5).mean()
 center=(h+l+c+o)/4
 x['P11']=(rel-1).clip(lower=0)*x.P09*(c.pct_change(5)-center.pct_change(5))
 x['P12']=(np.log(c/o)-np.log(o/c.shift())).rolling(5).sum()
 for n in (5,10,20):
  x['收益'+str(n)]=o.shift(-1-n)/o.shift(-1)-1
  x['上探'+str(n)]=h.rolling(n).max().shift(-n)/o.shift(-1)-1
  x['下探'+str(n)]=l.rolling(n).min().shift(-n)/o.shift(-1)-1
  x['end'+str(n)]=x.index.to_series().shift(-1-n)
 return x.loc['2016-12-09':].replace([np.inf,-np.inf],np.nan)
F=['P%02d'%i for i in range(1,13)];K=['收益','上探','下探'];results=[];annual=[];traces=[]
def test(k,x,n,cols,tag):
 ycols=[a+str(n) for a in K];end='end'+str(n)
 w=x.dropna(subset=cols+ycols+[end]);w=w[w[end]<='2026-06-24']
 pred=[];lab=[];dates=[];base=list(range(7));names=['基准']+cols[7:]+['组合']
 for year in range(2023,2027):
  train=w[w[end]<str(year)];test=w[w.index.str.startswith(str(year))]
  assert train[end].max()<test.index.min()
  mu=train[cols].mean();sd=train[cols].std().replace(0,1)
  f=lambda q:((q[cols]-mu)/sd).clip(-5,5).values
  a=f(train);b=f(test);b=b-a.mean(0);a=a-a.mean(0);y=train[ycols].values
  pp=[]
  for sel in [base]+[base+[i] for i in range(7,len(cols))]+[list(range(len(cols)))]:
   z=a[:,sel];pp.append(y.mean(0)+b[:,sel]@np.linalg.solve(z.T@z+np.eye(len(sel))*.1*len(z),z.T@(y-y.mean(0))))
  pred.append(np.stack(pp,1));lab.append(test[ycols].values);dates.extend(test.index)
 p=np.concatenate(pred);y=np.concatenate(lab);loss=(p-y[:,None,:])**2
 for j,target in enumerate(K):
  if k==T and tag=='全':
   tr=pd.DataFrame(p[:,:,j],columns=names);tr['日期']=dates;tr['实际']=y[:,j];tr['目标']=target;tr['期限']=n;traces.append(tr)
  for ii,name in enumerate(names[1:],1):
   baseerr=loss[:,0,j];delta=baseerr-loss[:,ii,j];gain=delta.mean()/baseerr.mean()
   pv=1.;low=high=np.nan
   if k==T and n==10 and tag=='全':
    N=len(delta);cum=np.r_[0,np.cumsum(np.r_[delta,delta[:60]])];ids=np.random.default_rng(24).integers(N,size=(5000,(N+59)//60));lens=np.minimum(60,N-np.arange(ids.shape[1])*60)
    bt=(cum[ids+lens]-cum[ids]).sum(1)/N
    low,high=np.quantile(bt/baseerr.mean(),[.025,.975]);pv=(1+(bt-delta.mean()>=delta.mean()).sum())/5001
    for yr in sorted(set(t[:4] for t in dates)):
     idx=np.array([t.startswith(yr) for t in dates]);annual.append([target,name,yr,idx.sum(),delta[idx].sum()/baseerr[idx].sum()])
   results.append([k,U.get(k,'牧原'),tag,n,target,name,len(y),gain,low,high,pv,np.sqrt(baseerr.mean()),np.sqrt(loss[:,ii,j].mean()),np.sqrt((y[:,j]**2).mean())])
for k in [T]+list(U.index):
 x=panel(k);cols=list(x.columns[:19])
 if k==T:
  x.to_csv('面板.csv');assert cols[7:]==F
  for n in [5,20]:test(k,x,n,cols,'全')
  test(k,x,10,[a for a in cols if a not in ['P03','P04','P10']],'日线')
 test(k,x,10,cols,'全')
r=pd.DataFrame(results,columns='代码 行业 模式 期限 目标 因子 样本 改善 下界 上界 p 基准误差 新误差 零误差'.split())
q=r[(r.代码==T)&(r.期限==10)&(r.模式=='全')].sort_values('p').copy();assert len(q)==39
q['Holm']=(q.p*np.arange(39,0,-1)).cummax().clip(upper=1)
v=r[r.代码!=T];typ=v.groupby(['目标','因子','行业']).改善.mean().unstack()
q=q.join(v.groupby(['目标','因子']).改善.agg(正向家数=lambda s:(s>0).sum(),中位改善='median'),on=['目标','因子']).join(typ,on=['目标','因子'])
q.to_csv('主检验.csv',index=False);r.drop(columns=['p','下界','上界']).to_csv('全比较.csv',index=False)
pd.DataFrame(annual,columns='目标 因子 年份 样本 改善'.split()).to_csv('年度.csv',index=False)
pd.concat(traces).to_csv('预测.csv.gz',index=False)
print(q[['目标','因子','样本','改善','p','Holm','正向家数','中位改善']].round(4).to_string(index=False))

````
