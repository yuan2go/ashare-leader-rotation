# R25 · 先触方向与缩量

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

以未来路径先触及哪一侧为标签，同时记录未决和迁移误差。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 15行 × 1列

```text

牧原股份    /    第25轮    /    未来10日先涨还是先跌                                     2026年12月18日

结论    暂不采用自动买卖。P8比日线B改善0.55%，仍落后均分。缩量跑输时先跌较少，跨行业控制趋势及波动后只有11只保持方向。

主检验    牧原自2023年按年扩展训练至2026年6月24日前成熟的829个窗口。10日收益取次日开盘至第10日收盘。与R24第11开盘不同。

标签    次开起算，十日内先跌5%为0，未决为1，先涨5%为2。首次同日双触先看开盘，仍不明记未决。牧原主样本无此歧义。hit为首次触及日序，0为未碰。

评分    Brier为三类预测概率与真实独热值之差平方和的平均，越低越好。改善等于1减模型分数除参照分数，非收益。区间为60日循环块5000次损失差除原参照分数。

对照    A为训练频率，B为日线量价加同行。P1至P8是单组增强，P9按20段小时量价匹配最近似的30条历史，价格版忽略量。P10全部八组加B。

因子    P1涨跌冲击差，P2上涨效率变化，P3下跌冲击变化，P4盘中新高后失守及量占比，P5下跌后修复变化，P6尾盘量与位置，P7成交密集区移动，P8缩量相对强弱。

预警    只取当日及20日收益均正的202个窗口。先跌概率高于先涨即预警。等量事后取相同数量最高分，仅比较排序。方向页1偏涨、-1偏跌、0相等，与标签编码不同。

缩量    近5日均额低于之前20日均额。-1为缩量跑输，1为缩量跑赢，0为P8零值。强弱按五日逐日收益差求和。同行固定剔除自身，牧原用5只养殖同行。

迁移    模型按行业留出，20只分四组，港口并入航运。只训练其他15只，牧原另用非养殖15只。主检验行业列为组内评分改善。迁移页只分析原始分组。

分层    缩量跑输减未缩量，年内按20日波动分五组，再按20日收益正负分组，以缩量跑输样本量加权。仅事后解释。稳健页0至9为每10行抽样起点。

边界    Holm只覆盖11个主比较。均分、滚动60、分层、方向等为追加诊断。重复查看历史，标签重叠，固定股票有幸存偏差。已知事件不参与拟合。无真实撮合。

复现    解压安装requirements.txt后依次运行model.py、evaluate.py、checks.py、robustness.py、book.py。lock校验输入与协议。pred.csv.gz为逐条预测，features.csv为牧原特征。

来源    R24快照。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。牧原分钟2020-09-01至2026-12-10，73,008根。

分钟    20股分钟含2020年7月预热，截止2026-08-06。neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。牧原另见data_notes.md。

```

### 对照 · 11行 × 3列

```text

模型 | Brier | 相对均分

均分 | 0.6666666666666666 | 0

滚动60 | 0.7096139927623643 | -0.0644209891435465

A | 0.7244892039075838 | -0.0867338058613758

长日线B | 0.710911170874578 | -0.066366756311867

跨行业B | 0.671778249086738 | -0.0076673736301071

B | 0.6994523314745305 | -0.0491784972117956

P8 | 0.6955807783188472 | -0.0433711674782708

```

### 主检验 · 12行 × 14列

```text

模型 | 参照 | Brier | 改善 | 下界 | 上界 | p | 改善股数 | 中位改善 | 养殖 | 煤炭 | 航运 | 金属 | Holm

P8 | B | 0.6955807783188472 | 0.0055351208101938 | 0.0019065899601065 | 0.0091409158461769 | 0.001999600079984 | 10 | -8.281917866503896e-06 | -0.0004149731266025 | 0.0002037427762969 | -0.000529261586101 | 6.107061379467815e-05 | 0.021995600879824

P10 | B | 0.6979625222251188 | 0.0021299653777276 | -0.0062612286426607 | 0.0109558802662667 | 0.3089382123575285 | 12 | 0.0019145288288856 | 0.0032742228882113 | -0.0086739641280229 | 0.0135762879195281 | 0.0079389747791329 | 1

P2 | B | 0.6994029935553098 | 7.053792946354331e-05 | -0.00086163167829 | 0.0009873303328433 | 0.4221155768846231 | 9 | -3.932650039417673e-05 | 0.0003378918888188 | -5.314585804727656e-05 | -0.0001304596985787 | -0.0003070764382488 | 1

P1 | B | 0.6992287580845686 | 0.0003196406386843 | -0.0034607732398408 | 0.004098558551034 | 0.4309138172365527 | 7 | -0.0002563233305934 | -6.513509406191886e-05 | 5.831044477355718e-05 | -0.0010727599673068 | -0.0004670347946202 | 1

P3 | B | 0.6994138154200009 | 5.506601779181608e-05 | -0.0008960896069575 | 0.0010856189964767 | 0.4393121375724855 | 10 | -4.839417072205476e-05 | 0.0002815416807248 | -0.0001445962213084 | -0.0004047194543117 | -0.0001138164965268 | 1

P6 | B | 0.69964745092684 | -0.0002789603287163 | -0.0030307467586808 | 0.0028559123018462 | 0.5502899420115976 | 9 | -0.0001273736307342 | 0.0003263516863487 | -0.0004413568697858 | 0.0001301521680073 | -0.0001006620154311 | 1

P7 | B | 0.699664354636707 | -0.0003031273935845 | -0.0011529548002074 | 0.000580524370453 | 0.7504499100179964 | 11 | 2.56640261674379e-05 | 8.154416825922883e-05 | 0.0001275405318026 | -0.0002388489694336 | 0.0001880437667874 | 1

```

### 缩量 · 4行 × 7列

```text

缩量强弱 | 样本 | 先跌 | 先涨 | 预测跌 | 预测涨 | 平均收益

-1 | 242 | 0.1818181818181818 | 0.4338842975206611 | 0.3841192484693587 | 0.3770777073421353 | 0.0080189165869512

0 | 349 | 0.3868194842406877 | 0.3151862464183381 | 0.4069018735711656 | 0.3746360660085301 | -0.0087081146779696

```

### 预警 · 26行 × 10列

```text

方式 | 模型 | 样本 | 预警 | 命中下跌 | 误报先涨 | 未决预警 | 漏跌 | 保留先涨 | Brier

实际 | A | 202 | 189 | 47 | 77 | 65 | 8 | 3 | 0.7256475488005593

实际 | B | 202 | 165 | 39 | 74 | 52 | 16 | 6 | 0.7166033400368054

```

### 事件 · 21行 × 15列

```text

事件 | 偏移 | 日期 | 收盘 | 实际标签 | 触及日序 | 十日收益 | B跌 | B涨 | P9跌 | P9涨 | P10跌 | P10涨 | P8跌 | P8涨

2026-09-04 | -2 | 2026-09-02 | 42.03 | 2 | 2 | -0.0214387803716056 | 0.3439471847908997 | 0.3661376151991514 | 0.2 | 0.4 | 0.3493952513589352 | 0.3523007329225484 | 0.350502706841892 | 0.3602883496996705

2026-09-04 | -1 | 2026-09-03 | 42.08 | 2 | 1 | -0.0194774346793349 | 0.3424364265325835 | 0.3712598694792169 | 0.2333333333333333 | 0.2333333333333333 | 0.3464551071943453 | 0.341931390740654 | 0.3588041444382002 | 0.3577979839204111

```

### 方向 · 21行 × 8列

```text

事件 | 偏移 | 日期 | 实际标签 | B | P8 | P9 | P10

2026-09-04 | -2 | 2026-09-02 | 2 | 1 | 1 | 1 | 1

2026-09-04 | -1 | 2026-09-03 | 2 | 1 | -1 | 0 | -1

```

### 偏差 · 5行 × 8列

```text

年 | 训练数 | 测试数 | 训练未决 | 实际未决 | 预测未决 | P8 | B

2023 | 533 | 242 | 0.0919324577861163 | 0.371900826446281 | 0.1373331919146353 | 0.7576971397062692 | 0.7572728391181324

2024 | 775 | 242 | 0.1909677419354838 | 0.2933884297520661 | 0.2379149675575383 | 0.6624640251463545 | 0.6681807379055339

```

### 分年 · 116行 × 17列

```text

方式 | 代码 | 年份 | 样本 | A | B | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | 价格

牧原 | 002714 | 合计 | 829 | 0.7244892039075838 | 0.6994523314745305 | 0.6992287580845686 | 0.6994029935553098 | 0.6994138154200009 | 0.7015584097875066 | 0.6997936651846781 | 0.69964745092684 | 0.699664354636707 | 0.6955807783188472 | 0.7320010722423269 | 0.6979625222251188 | 0.7252459455837018

牧原 | 002714 | 2023 | 242 | 0.7878728726875225 | 0.7572728391181324 | 0.754544277139947 | 0.7579901039973131 | 0.7576243409685999 | 0.7656304015493471 | 0.7571062453994468 | 0.7564364695008233 | 0.7570674920106034 | 0.7576971397062692 | 0.7808539944903581 | 0.7612779725475394 | 0.7550229568411386

```

### 迁移 · 22行 × 13列

```text

代码 | 行业 | 缩量弱天 | 未缩天 | 弱先跌 | 未缩先跌 | 弱先涨 | 未缩先涨 | 弱收益 | 未缩收益 | 跌差 | 涨差 | 收益差

000630 | 金属 | 279 | 379 | 0.2437275985663082 | 0.3403693931398417 | 0.4121863799283154 | 0.4696569920844327 | 0.0132565217463249 | 0.0161286587694509 | -0.0966417945735334 | -0.0574706121561173 | -0.002872137023126

000876 | 养殖 | 299 | 308 | 0.2508361204013378 | 0.3603896103896103 | 0.1939799331103679 | 0.2694805194805195 | -0.0029207385921207 | -0.0111097135944978 | -0.1095534899882725 | -0.0755005863701515 | 0.0081889750023771

```

### 稳健 · 15行 × 6列

```text

年度或错位 | 缩量弱天 | 未缩天 | 跌差 | 涨差 | 收益差

2023 | 63 | 88 | -0.1096681096681096 | 0.183080808080808 | 0.0012898155115364

2024 | 75 | 92 | -0.2905797101449275 | -0.0021739130434782 | 0.0099669269213247

```

### 分层 · 43行 × 6列

```text

代码 | 控制 | 匹配日 | 跌差 | 涨差 | 收益差

000630 | 年与波动 | 279 | -0.0872297508806858 | -0.0470545568086952 | 0.0039617350708267

000630 | 加趋势 | 254 | -0.0270057320950129 | -0.0882099367265766 | -0.0027483325413231

```

### 质检 · 22行 × 4列

```text

代码 | 交易日 | 开收偏差天数 | 最大偏差元

002714 | 1521 | 0 | 1.4210854715202e-14

300498 | 1481 | 0 | 3.552713678800501e-15

```

## 来源与复核

原研究包 `Muyuan_R25.zip` SHA256 `f3b3d94f25eb42180c849be1d223db1d589f00b7ee439d56f4dab7ed294b7b35`

原表 `Muyuan_R25.xlsx` SHA256 `ae21d9e6e1178436191c813cafe086ebc6d22b21757ae6c78a86eaca06fd1271`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README25.txt

````text
牧原股份    /    第25轮    /    未来10日先涨还是先跌                                     2026年12月18日
结论    暂不采用自动买卖。P8比日线B改善0.55%，仍落后均分。缩量跑输时先跌较少，跨行业控制趋势及波动后只有11只保持方向。
主检验    牧原自2023年按年扩展训练至2026年6月24日前成熟的829个窗口。10日收益取次日开盘至第10日收盘。与R24第11开盘不同。
标签    次开起算，十日内先跌5%为0，未决为1，先涨5%为2。首次同日双触先看开盘，仍不明记未决。牧原主样本无此歧义。hit为首次触及日序，0为未碰。
评分    Brier为三类预测概率与真实独热值之差平方和的平均，越低越好。改善等于1减模型分数除参照分数，非收益。区间为60日循环块5000次损失差除原参照分数。
对照    A为训练频率，B为日线量价加同行。P1至P8是单组增强，P9按20段小时量价匹配最近似的30条历史，价格版忽略量。P10全部八组加B。
因子    P1涨跌冲击差，P2上涨效率变化，P3下跌冲击变化，P4盘中新高后失守及量占比，P5下跌后修复变化，P6尾盘量与位置，P7成交密集区移动，P8缩量相对强弱。
预警    只取当日及20日收益均正的202个窗口。先跌概率高于先涨即预警。等量事后取相同数量最高分，仅比较排序。方向页1偏涨、-1偏跌、0相等，与标签编码不同。
缩量    近5日均额低于之前20日均额。-1为缩量跑输，1为缩量跑赢，0为P8零值。强弱按五日逐日收益差求和。同行固定剔除自身，牧原用5只养殖同行。
迁移    模型按行业留出，20只分四组，港口并入航运。只训练其他15只，牧原另用非养殖15只。主检验行业列为组内评分改善。迁移页只分析原始分组。
分层    缩量跑输减未缩量，年内按20日波动分五组，再按20日收益正负分组，以缩量跑输样本量加权。仅事后解释。稳健页0至9为每10行抽样起点。
边界    Holm只覆盖11个主比较。均分、滚动60、分层、方向等为追加诊断。重复查看历史，标签重叠，固定股票有幸存偏差。已知事件不参与拟合。无真实撮合。
复现    解压安装requirements.txt后依次运行model.py、evaluate.py、checks.py、robustness.py、book.py。lock校验输入与协议。pred.csv.gz为逐条预测，features.csv为牧原特征。
来源    R24快照。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。牧原分钟2020-09-01至2026-12-10，73,008根。
分钟    20股分钟含2020年7月预热，截止2026-08-06。neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。牧原另见data_notes.md。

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
R25 冻结历史研究。使用R24日线及21股五分钟。连续五个交易日240根。收盘发信号，从次开起10日按复权高低先碰+5%或-5%，同日首次双触且开盘在界内记未决，未碰亦未决。评价三分类Brier。仅限结果截至2026-06-24；2023起按年扩展训练，训练结束日严格早于测试年。随后牧原为案例。日线单独以2016-12-09开始训练，主比较同分钟覆盖训练。
基准A为训练频率，B为1/5/20/60日收益、20日波动、相对额、同行5日收益的多项logit。标准化限幅5，L2惩罚0.1倍样本量。P1至8逐项加入B。P1正负收益单位量冲击差，P2正冲击斜率，P3负冲击斜率，P4日内突破后30分钟失败率与成交占比，P5最差跌幅后30分钟修复斜率，P6尾小时相对量与20日位置交互，P7成交量最大价格区间重心迁移，P8复验缩量相对强度。P9相似度用五日20小时收益及同时段相对量，标准距离最近30条取频率。P10全部8组+B三分类。另比P9只用价格。主检验牧原10项对B和P9对价格共11项，60日循环块5000次单侧均值改善Holm。无调参。
诊断按涨日且近20日涨模拟风险提示，先跌概率大于先涨概率即提示，先涨记误报，漏先跌记漏报，另比同等预警数排序。固定20股4行业各5只留一行业训练，不用牧原。牧原另看剔除养殖训练。均不代表实际成交。案例观察前后两日。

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

### book.py

````python
import pandas as pd,xlsxwriter as xl
b=xl.Workbook('Muyuan_R25.xlsx');h=b.add_format(dict(bg_color='#153A51',font_color='white',bold=True,valign='vcenter'))
pct=b.add_format({'num_format':'0.00%;[Red]-0.00%;0.00%'});num=b.add_format({'num_format':'0.0000'})
s=b.add_worksheet('结论');s.set_column(0,0,127);s.hide_gridlines(2)
for i,line in enumerate(open('README25.txt')):
 s.set_row(i,37);s.write(i,0,line.strip(),h if not i else b.add_format(dict(text_wrap=True,valign='vcenter',bg_color=['#EBF6F6','#F6FAFD'][i%2])))
for name in '对照 主检验 缩量 预警 事件 方向 偏差 分年 迁移 稳健 分层 质检'.split():
 d=pd.read_csv(name+'.csv',dtype={'代码':str}).rename(columns={'Unnamed: 0':'模型','date':'日期','close':'收盘','hit':'触及日序','ret':'十日收益','y':'实际标签'})
 s=b.add_worksheet(name);s.freeze_panes(1,2);s.autofilter(0,0,len(d),len(d.columns)-1);s.set_row(0,26);s.hide_gridlines(2)
 for j,k in enumerate(d):
  s.write(0,j,k,h);s.set_column(j,j,17)
  fmt=None
  if d[k].dtype.kind=='f':fmt=num if name=='分年' or k in ['Brier','收盘','p','Holm','最大偏差元','B','P8'] else pct
  s.write_column(1,j,d[k].astype(object).where(d[k].notna(),None).tolist(),fmt)
  if k in ['改善','相对均分','中位改善']:
   s.conditional_format(1,j,len(d),j,{'type':'3_color_scale','min_color':'#F4B9AE','mid_color':'#FFFFFF','mid_type':'num','mid_value':0,'max_color':'#6DCEBB'})
b.close()

````

### checks.py

````python
import pandas as pd,numpy as np
from model import T,cut,d
a=pd.read_csv('pred.csv.gz',dtype={'code':str})
z=a[a['mode']=='牧原'].sort_values('date').set_index('date')
x=z[z.end<=cut].copy()
f=pd.read_csv('features.csv',index_col='date')
q=d[T]
for date,row in z.iterrows():
 fut=q.loc[date:].iloc[1:11];assert len(fut)==10 and fut.index[-1]==row.end
 p=fut.iloc[0];price=p.o*p.f
 y=1
 for bar in fut.itertuples():
  b=np.array([bar.o,bar.h,bar.l])*bar.f/price
  if b[0]>=1.05:y=2;break
  if b[0]<=.95:y=0;break
  if b[1]>=1.05 and b[2]<=.95:break
  if b[1]>=1.05:y=2;break
  if b[2]<=.95:y=0;break
 assert row.y==y
x['均分']=2/3
hist=pd.get_dummies(f.y).astype(float).shift(11).rolling(60).mean().loc[x.index]
x['滚动60']=((hist.values-np.eye(3)[x.y])**2).sum(1)
x['跨行业B']=a[(a['mode']=='跨行业')&(a.code==T)].set_index('date').B
x['长日线B']=a[(a['mode']=='长日线')&(a.code==T)].set_index('date').B
t=x[['均分','滚动60','A','长日线B','跨行业B','B','P8','P9','P10','价格']].mean().rename('Brier').to_frame()
t['相对均分']=1-t.Brier/(2/3)
print(t);t.to_csv('对照.csv')
x['缩量强弱']=np.sign(f.P8)
g=x.groupby('缩量强弱')
b=g.agg(样本=('y','size'),先跌=('y',lambda s:s.eq(0).mean()),先涨=('y',lambda s:s.eq(2).mean()),预测跌=('P8跌','mean'),预测涨=('P8涨','mean'),平均收益=('ret','mean'))
print(b);b.to_csv('缩量.csv')
e=pd.read_csv('事件.csv');o=e[['事件','偏移','date','y']].copy()
for n in ['B','P8','P9','P10']:o[n]=np.sign(e[n+'涨']-e[n+'跌']).astype(int)
print(o.to_string(index=False));o.to_csv('方向.csv',index=False)
r=[]
for yr,g in x.groupby(x.index.str[:4]):
 tr=f.loc['2020-09-01':].dropna(subset=['P'+str(j) for j in range(1,9)]+['f39','tail','failvol'])
 tr=tr[tr.end<yr]
 r.append([yr,len(tr),len(g),(tr.y==1).mean(),(g.y==1).mean(),g.P8平.mean(),g.P8.mean(),g.B.mean()])
s=pd.DataFrame(r,columns='年 训练数 测试数 训练未决 实际未决 预测未决 P8 B'.split());print(s);s.to_csv('偏差.csv',index=False)
print(x.P8平.mean(),x.P8跌.mean(),x.P8涨.mean())

````

### evaluate.py

````python
import pandas as pd,numpy as np
from model import T,cut
a=pd.read_csv('pred.csv.gz',dtype={'code':str});a=a.sort_values(['code','date'])
m=a[(a['mode']=='牧原')];x=m[m.end<=cut];z=a[(a['mode']=='跨行业')&(a.end<=cut)&(a.code!=T)]
names=['A','B']+['P'+str(i) for i in range(1,11)]+['价格']
print(len(x),x.y.value_counts(),x.both.sum(),z.code.nunique())
assert len(z.code.unique())==20
def gain(d,n,b='B'):return 1-d[n].mean()/d[b].mean()
def ci(d,b,n):
 diff=(d[b]-d[n]).values;N=len(diff)
 idx=(np.random.default_rng(25).integers(0,N,size=(5000,(N+59)//60,1))+np.arange(60)).reshape(5000,-1)[:,:N]%N
 bt=diff[idx].mean(1)
 return [*np.quantile(bt/d[b].mean(),[.025,.975]),(1+np.sum(bt-diff.mean()>=diff.mean()))/5001]
rows=[]
for n,b in [(p,'B') for p in names[2:-1]]+[('P9','价格')]:
 gains=z.groupby('code')[[n,b]].mean();g=1-gains[n]/gains[b]
 rows.append([n,b,x[n].mean(),gain(x,n,b),*ci(x,b,n),sum(g>0),g.median(),*[gain(sub,n,b) for _,sub in z.groupby('group')]])
r=pd.DataFrame(rows,columns=['模型','参照','Brier','改善','下界','上界','p','改善股数','中位改善']+sorted(z.group.unique())).sort_values('p')
r['Holm']=(r.p*np.arange(11,0,-1)).cummax().clip(upper=1);r.to_csv('主检验.csv',index=False);print(r.round(4).to_string(index=False))
sub=x[(x.r1>0)&(x.r20>0)].copy();cnt=(sub.B跌>sub.B涨).sum()
print(len(sub),sub.y.value_counts())
rows=[]
for q in ['实际','等量']:
 for n in names:
  if q=='等量' and n=='A':continue
  diff=sub[n+'跌']-sub[n+'涨'];hit=diff>0 if q=='实际' else diff.rank(ascending=False,method='first')<=cnt
  rows.append([q,n,len(sub),hit.sum(),sum(hit&(sub.y==0)),sum(hit&(sub.y==2)),sum(hit&(sub.y==1)),sum(~hit&(sub.y==0)),sum(~hit&(sub.y==2)),sub[n].mean()])
s=pd.DataFrame(rows,columns='方式 模型 样本 预警 命中下跌 误报先涨 未决预警 漏跌 保留先涨 Brier'.split());s.to_csv('预警.csv',index=False);print(s.round(3).to_string(index=False))
out=[]
for (mode,k),d in a[a.end<=cut].groupby(['mode','code']):
 for yr,f in [('合计',d)]+list(d.groupby(d.date.str[:4])):
  out.append([mode,k,yr,len(f),*f[names].mean()])
v=pd.DataFrame(out,columns=['方式','代码','年份','样本']+names);v.to_csv('分年.csv',index=False);print(v[v.代码==T].round(4).to_string(index=False))
ca=[]
for day in ['2026-09-04','2026-10-29','2026-11-03','2026-11-16']:
 i=m.index.get_loc(m.index[m.date==day][0]);q=m.iloc[i-2:i+3].copy();q['事件']=day;q['偏移']=range(-2,3);ca.append(q)
c=pd.concat(ca);cols=['事件','偏移','date','close','y','hit','ret']+[n+s for n in ['B','P9','P10','P8'] for s in '跌涨']
c[cols].to_csv('事件.csv',index=False);print(c[c.偏移==0][cols].round(4).to_string(index=False))

````

### model.py

````python
import numpy as np,pandas as pd,hashlib
from scipy.spatial.distance import cdist
from sklearn.linear_model import LogisticRegression
for line in open('lock'):
 h,p=line.split();assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
T='002714';cut='2026-06-24'
u=pd.read_csv('universe.csv',header=None,dtype=str).set_index(0)[2].replace('港口','航运')
d={k:a.set_index('dt').sort_index() for k,a in pd.read_csv('assets.csv.gz',dtype={'code':str}).groupby('code')}
rets=pd.DataFrame({k:(a.c*a.f).pct_change() for k,a in d.items()})
base=['r1','r5','r20','r60','vol','amt','peer']
ps=['P'+str(i) for i in range(1,9)]
path=['f'+str(i) for i in range(40)]
def panel(k):
 a=d[k];o,c,h,l=[a[i]*a.f for i in 'ochl'];r=c.pct_change();grp=u.get(k,'养殖')
 peer=rets[[j for j in u[u==grp].index if j!=k]].mean(axis=1).reindex(c.index)
 x=pd.DataFrame({'r'+str(i):c.pct_change(i) for i in [1,5,20,60]})
 x['vol']=r.rolling(20).std();x['amt']=a.amount/a.amount.shift().rolling(20).mean();x['peer']=peer.rolling(5).sum()
 x['date']=x.index;x['code']=k;x['group']=grp;x['end']=x.date.shift(-10);x['close']=a.c
 entry=o.shift(-1);y=pd.Series(1,index=x.index);both=pd.Series(False,index=x.index);hit=pd.Series(0,index=x.index)
 for j in range(1,11):
  up=h.shift(-j)>=entry*1.05;dn=l.shift(-j)<=entry*.95
  free=(hit==0)&(up|dn);hit[free]=j
  y[free&up&(~dn|(o.shift(-j)>=entry*1.05))]=2
  y[free&dn&(~up|(o.shift(-j)<=entry*.95))]=0
  both[free&up&dn&(y==1)]=True
 x['y']=y;x['both']=both;x['hit']=hit;x['ret']=c.shift(-10)/entry-1
 z=np.load(k+'.npz');t=z['dt'];v=z['v'].astype(float);C=z['c'];O=z['o'];n=len(t)
 assert C.shape==(n,48) and (np.diff(a.index.get_indexer(t))==1).all()
 S=lambda a:pd.Series(a,index=t)
 R=C/np.c_[O[:,0],C[:,:-1]]-1
 def slope(s):return sum((2-i)*s.shift(i) for i in range(5))/10
 def impact(sign):
  g=R*sign;return S(g.clip(0).sum(1))*S(v.sum(1)).shift().rolling(20).mean()/S((v*(g>0)).sum(1)).clip(lower=1)
 pos,neg=impact(1),impact(-1)
 x['P1']=(pos-neg).rolling(5).mean();x['P2']=slope(pos);x['P3']=slope(neg)
 prev=np.maximum.accumulate(np.c_[O[:,0],C[:,:-1]],axis=1)[:,:42]
 br=C[:,:42]>prev;bad=br&(C[:,6:]<prev)
 x['P4']=S(bad.sum(1)).rolling(5).sum()/S(br.sum(1)).rolling(5).sum().clip(lower=1)
 x['failvol']=S((bad*v[:,:42]).sum(1)/v.sum(1)).rolling(5).mean()
 i=np.arange(n);j=R[:,:42].argmin(1)
 x['P5']=slope(S(np.where(R[i,j]<0,(C[i,j+6]/C[i,j]-1)/np.maximum(-R[i,j],1e-6),0).clip(-2,2)))
 lo=l.rolling(20).min();tv=S(v[:,-12:].sum(1));x['tail']=tv/tv.shift().rolling(20).median()
 x['P6']=(x['tail']-1)*((c-lo)/(h.rolling(20).max()-lo)-.5)
 mid=(C+O)/2;bins=np.floor(np.log(mid)/np.log(1.01)).astype(int)
 def poc(b,w):
  a,cnt=np.unique(b,return_inverse=True);return a[np.bincount(cnt,weights=w).argmax()]
 x['P7']=S(np.array([poc(b,w) for b,w in zip(bins,v)])).diff(4)*np.log(1.01)
 x['P8']=(r-peer).rolling(5).sum()*(1-a.amount.rolling(5).mean()/a.amount.shift(5).rolling(20).mean()).clip(lower=0)
 hour=pd.DataFrame(v.reshape(n,4,12).sum(2),index=t);vol=np.log(hour/hour.shift().rolling(20).median())
 price=pd.DataFrame(C[:,11::12]/O[:,::12]-1,index=t)
 for idx,b in enumerate([price,vol]):
  for j in range(5):x[path[idx*20+j*4:idx*20+j*4+4]]=b.shift(4-j)
 return x.loc['2016-12-09':].replace([np.inf,-np.inf],np.nan).dropna(subset=base+['end'])
def forecast(tr,te,mode):
 assert tr.end.max()<te.date.min()
 q=te[['date','code','group','end','y','both','hit','ret','close','r1','r20']].copy()
 small=mode=='长日线'
 cols=base if small else base+ps+['tail','failvol']+path
 mu=tr[cols].mean();sd=tr[cols].std().replace(0,1)
 X=((tr[cols]-mu)/sd).clip(-5,5);Z=((te[cols]-mu)/sd).clip(-5,5)
 y=tr.y.values;lab=np.eye(3)[y]
 def save(n,p):
  assert np.allclose(p.sum(1),1)
  for j,s in enumerate(['跌','平','涨']):q[n+s]=p[:,j]
  q[n]=((p-np.eye(3)[te.y])**2).sum(1)
 def lr(n,cc):
  f=LogisticRegression(C=10/len(y),max_iter=500,tol=1e-8).fit(X[cc],y);save(n,f.predict_proba(Z[cc]))
 save('A',np.tile(lab.mean(0),(len(te),1)));lr('B',base)
 if not small:
  for p in ps:lr(p,base+[p]+({'P4':['failvol'],'P6':['tail']}.get(p,[])))
  lr('P10',base+ps+['tail','failvol'])
  for nm,cc in [('价格',path[:20]),('P9',path)]:
   forstart=[]
   for j in range(0,len(te),128):
    dist=cdist(Z[cc].iloc[j:j+128],X[cc],'sqeuclidean')
    ix=np.argpartition(dist,29,axis=1)[:,:30];forstart.append(lab[ix].mean(1))
   save(nm,np.vstack(forstart))
 q['mode']=mode
 return q
def run():
 panels={k:panel(k) for k in [T]+list(u.index)}
 wide=pd.concat(panels.values(),ignore_index=True);wide[wide.code==T].to_csv('features.csv',index=False)
 m=wide.dropna(subset=ps+['tail','failvol']+path);m=m[m.date>='2020-09-01']
 out=[]
 for yr in range(2023,2027):
  for mode,w in [('长日线',wide[wide.code==T]),('牧原',m[m.code==T]),('跨行业',m)]:
   tr=w[w.end<str(yr)];te=w[w.date.str.startswith(str(yr))&((w.end<=cut)|(w.code==T))]
   if mode!='跨行业':out.append(forecast(tr,te,mode))
   else:
    for g,test in te.groupby('group'):
     train=tr[(tr.group!=g)&(tr.code!=T)];assert train.code.nunique()==15
     out.append(forecast(train,test,mode))
 pd.concat(out,ignore_index=True).to_csv('pred.csv.gz',index=False)
if __name__=='__main__':run()

````

### robustness.py

````python
from model import *
a=pd.read_csv('pred.csv.gz',dtype={'code':str});a=a[(a['mode']=='跨行业')&(a.end<=cut)]
rows=[]
for k,g in a.groupby('code'):
 p=panel(k);g=g.sort_values('date').set_index('date');h=g[p.P8.reindex(g.index)<0];b=g[p.P8.reindex(g.index)==0]
 rows.append([k,u.get(k,'牧原'),len(h),len(b),(h.y==0).mean(),(b.y==0).mean(),(h.y==2).mean(),(b.y==2).mean(),h.ret.mean(),b.ret.mean()])
r=pd.DataFrame(rows,columns='代码 行业 缩量弱天 未缩天 弱先跌 未缩先跌 弱先涨 未缩先涨 弱收益 未缩收益'.split())
r['跌差']=r.弱先跌-r.未缩先跌;r['涨差']=r.弱先涨-r.未缩先涨;r['收益差']=r.弱收益-r.未缩收益
r.to_csv('迁移.csv',index=False);s=r[r.代码!=T];print(s.groupby('行业')[['跌差','涨差','收益差']].mean(),(s.跌差<0).sum(),(s.涨差>0).sum(),(s.收益差>0).sum())
f=pd.read_csv('features.csv');w=f[(f.date>='2023')&(f.end<=cut)]
y=[]
for k,g in list(w.groupby(w.date.str[:4]))+[(str(i),w.iloc[i::10]) for i in range(10)]:
 h=g[g.P8<0];b=g[g.P8==0];y.append([k,len(h),len(b),(h.y==0).mean()-(b.y==0).mean(),(h.y==2).mean()-(b.y==2).mean(),h.ret.mean()-b.ret.mean()])
z=pd.DataFrame(y,columns='年度或错位 缩量弱天 未缩天 跌差 涨差 收益差'.split());print(z.round(4));z.to_csv('稳健.csv',index=False)
# Control for year and past volatility, then also recent trend.
out=[]
for k,g in a.groupby('code'):
 p=panel(k).loc[g.date].copy();p['year']=p.date.str[:4];p['state']=p.P8<0
 p['bucket']=p.groupby('year').vol.transform(lambda v:pd.qcut(v,5,labels=False,duplicates='drop'))
 p['trend']=p.r20>0;p['fall']=p.y==0;p['rise']=p.y==2
 for title,cols in [('年与波动',['year','bucket']),('加趋势',['year','bucket','trend'])]:
  s=p[p.P8<=0].groupby(cols+['state'])[['fall','rise','ret']].mean().unstack().dropna()
  weights=p[p.state].groupby(cols).size().reindex(s.index)
  out.append([k,title,weights.sum(),*[np.average(s[b][True]-s[b][False],weights=weights) for b in ['fall','rise','ret']]])
v=pd.DataFrame(out,columns='代码 控制 匹配日 跌差 涨差 收益差'.split());v.to_csv('分层.csv',index=False);print(v[v.代码==T]);print(v[v.代码!=T].groupby('控制').跌差.agg(['mean',lambda x:(x<0).sum()]))

````
