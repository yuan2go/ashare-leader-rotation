# R07 · 上涨动能衰竭

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

在上涨仍延续时检验六种衰竭信号。指定双峰漏报，因此下一轮允许延后几日确认。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究摘要 · 39行 × 10列

```text

牧原股份   /   07     上涨过程中能否预警波段顶部？

两次高点均漏报。主期严格提前覆盖 1 / 10。建议保留原基准，六因子只做观察。

40 万元共同起点     2023.01.03 — 2026.12.10     含税费及模拟滑点

模型 | 期末 | 收益 | 回撤 | 均仓 | 卖出 | 正贡献 | 实股 | 现金 | 等值股

H | 398442.4387 | -0.00389390325 | -0.4078304339703416 | 0.9532825582367568 | 0 | 0 | 8200 | 32968.43870000002 | 8939.70021763518

H+ | 401171.75972 | 0.0029293993000001 | -0.4325264929868906 | 0.9956306810482825 | 0 | 0 | 9000 | 41.7597200000223 | 9000.936946825219

L | 367604.62372 | -0.0809884406999998 | -0.4122278328185256 | 0.8444434769223739 | 20 | 12 | 8200 | 2130.623720000032 | 8247.803987435494

P | 397671.6392500001 | -0.0058209018749998 | -0.4116173391698486 | 0.9546816124569008 | 4 | 3 | 8900 | 998.6392500000655 | 8922.406085932244

Q | 412982.2769000001 | 0.0324556922500001 | -0.4248509247889304 | 0.9593524066824208 | 4 | 3 | 9200 | 2938.276900000026 | 9265.924992147186

R0 | 369312.82354 | -0.0767179411499999 | -0.416136201879382 | 0.9470769941762446 | 3 | 1 | 8200 | 3838.823540000041 | 8286.130211801661

R | 362693.12343 | -0.0932671914249999 | -0.4179583593482074 | 0.9538226347618528 | 4 | 2 | 8100 | 1676.123430000007 | 8137.606538703164

LQ | 381311.3286599999 | -0.0467216783500002 | -0.4131842953897046 | 0.8382887757241573 | 22 | 14 | 8500 | 2466.328659999883 | 8555.336070450974

H 持有    H+ 分红再投    L 原版    P 价格    Q 价格＋量价    R0 / R 预测低接    LQ 原版叠加 Q

下图为补测，加入午后第一小时。价格读左轴，Q 评分和门槛读右轴。横轴为五分钟结束时刻。

9 月 4 日   13:20 线见 44.39，前一根收盘时 Q 为 0.260。放量后仍有承接。

11 月 16 日   13:40 线见 46.59，前一根收盘时 Q 为 0.313。放量滞涨，单位量上涨冲击仍强。

主期 2023—25 价格 AUC 0.6831，加入六因子为 0.6811。六项检验均未通过 Holm 5% 门槛。

7 月 31 日重启后 Q 未卖，原版两次低接。主账户 Q 仅 4 次往返，最大回撤比原版扩大 1.27 个百分点。

分钟数据从 2020 年 9 月开始。十年只做日线参考。已知高点仅作复盘，所有成交为模拟。

```

### 含午后 · 67行 × 13列

```text

日期 | 观测 | 现价 | 近30分 | P | Q | 边际效率 | 冲击衰减 | 背离持续 | 二冲减弱 | VWAP回归 | 放量后承接弱 | 门槛

2026-09-04 | 10:30 | 43.16 | -0.0062169007598434 | 0.2736188994953571 | 0.2756452367423244 | -8.386676508837931 | 28.0971899177911 | 3 | 23.65058170668014 | 85.24950661040532 | 18.45140481631549 | 0.5620509098861111

2026-09-04 | 10:35 | 43.14 | -0.0036951501154733 | 0.2687088499548294 | 0.2713513155208427 | -5.451084115230452 | 18.4239222272697 | 3 | 23.65058170668014 | 50.05108092820176 | 18.45140481631549 | 0.5620509098861111

2026-09-04 | 10:40 | 43.13 | -0.0011579434923575 | 0.2643684488850067 | 0.2733062708445383 | -1.819613354543823 | 20.29138819871507 | 3 | 23.65058170668014 | 21.89445750436558 | 21.70477161000094 | 0.5620509098861111

2026-09-04 | 10:45 | 43.28 | 0.0009250693802034 | 0.269486046826225 | 0.2804718246155893 | 1.286542929718268 | 12.09529988473813 | 3 | 23.65058170668014 | -2.160577210328363 | 21.70477161000094 | 0.5620509098861111

2026-09-04 | 10:50 | 43.22 | -0.0023084025854108 | 0.2722374175878159 | 0.268282799514252 | -3.305442057235624 | 3.502658556958632 | 3 | 23.65058170668014 | 31.13715884956569 | 34.64802811514618 | 0.5620509098861111

2026-09-04 | 10:55 | 43.24 | -0.0006933210076265 | 0.2710737014815533 | 0.2715191876139177 | -1.240124782819566 | 1.614236249464422 | 3 | 23.65058170668014 | 13.23130937911587 | 25.41928207106212 | 0.5620509098861111

2026-09-04 | 11:00 | 43.25 | 0.0020852641334569 | 0.2673863521387781 | 0.2774095392740651 | 3.799215302425476 | 1.614236249464422 | 3 | 23.65058170668014 | -17.01357128303549 | 12.34479304822087 | 0.5620509098861111

```

### 接回 · 749行 × 15列

```text

场景 | 模型 | 成本 | 间隔 | 来源 | 卖日 | 成交时 | 卖价 | 接回日 | 买价 | 等待 | 原因 | 增益 | 相对不卖 | 等值增股

主账户 | L | 1 | 2 | L | 2023-01-04 | 开盘 | 47.4 | 2023-02-08 | 49.65 | 20 | 到期 | -9593.928749999992 | -0.0244161332099801 | -193.2311933534742

主账户 | L | 1 | 2 | L | 2023-03-24 | 开盘 | 47.55 | 2023-04-24 | 47.77 | 20 | 到期 | -1241.776000000013 | -0.0032254754363686 | -25.99489219175241

主账户 | L | 1 | 2 | L | 2023-07-19 | 开盘 | 42.34 | 2023-08-16 | 41.5 | 20 | 到期 | 2959.999799999987 | 0.0085063890273099 | 71.32529638554185

主账户 | L | 1 | 2 | L | 2023-08-31 | 开盘 | 40.8 | 2023-09-22 | 39.5 | 16 | 低接 | 5094.651500000007 | 0.0150518378870452 | 128.9785189873419

主账户 | L | 1 | 2 | L | 2024-01-10 | 开盘 | 38.63 | 2024-01-11 | 36.49 | 1 | 低接 | 8761.616099999985 | 0.0269091099967396 | 240.1100602904901

主账户 | L | 1 | 2 | L | 2024-01-24 | 开盘 | 36.23 | 2024-02-29 | 38.24 | 20 | 到期 | -8861.552350000013 | -0.0282080306122645 | -231.7351555962346

主账户 | L | 1 | 2 | L | 2024-04-15 | 开盘 | 41.92 | 2024-05-16 | 47 | 20 | 到期 | -21581.5158 | -0.0610533075706508 | -459.1811872340424

```

### 逐顶 · 65行 × 9列

```text

模型 | 高点 | 确认 | 高收 | 提前日数 | 首次 | 提前报价 | 当日 | 成熟

P | 2023-02-22 | 2023-03-10 | 50.9 | 0 |  |  | False | True

Q | 2023-02-22 | 2023-03-10 | 50.9 | 0 |  |  | False | True

```

### 补测 · 17行 × 9列

```text

时段 | 窗口 | 近半小时仍涨 | 模型 | 日数 | AUC | 预警 | 含当日命中 | 严格提前

固定 | 主期 | 0 | P | 303 | 0.6831110396914671 | 7 | 3 | 2

固定 | 主期 | 0 | Q | 303 | 0.6811023622047244 | 6 | 3 | 1

```

### 识别 · 97行 × 8列

```text

模型 | 区间 | 日数 | 基率 | AUC | 预警日 | 命中日 | 精度

P | 主期 | 303 | 0.1617161716171617 | 0.6831110396914671 | 7 | 3 | 0.4285714285714285

P | 全部 | 362 | 0.1878453038674033 | 0.6726190476190476 | 11 | 5 | 0.4545454545454545

```

### 检验 · 7行 × 6列

```text

检验 | 增量 | 下界 | 上界 | p | Holm

Q-P bp | 1.283633565274904 | 0.0060547011453832 | 3.338996718542898 | 0.111944027986007 | 0.671664167916042

LQ-L bp | 0.720721555741636 | -0.1761615013014235 | 2.03373418855293 | 0.1914042978510744 | 0.9570214892553724

```

### 年度 · 33行 × 6列

```text

模型 | 年 | 期末 | 收益 | 回撤 | 均仓

H | 2023 | 347983.0564600001 | -0.1300423588499999 | -0.360215115377803 | 0.9793944656926074

H | 2024 | 332360.35906 | -0.044894994483146 | -0.2711089643358255 | 0.9705174357165872

```

### 账户汇总 · 178行 × 14列

```text

场景 | 模型 | 成本 | 间隔 | 期末 | 收益 | 回撤 | 均仓 | 卖出 | 正贡献 | 未完 | 实股 | 现金 | 等值股

主账户 | H | 1 | 2 | 398442.4387 | -0.00389390325 | -0.4078304339703416 | 0.9532825582367568 | 0 | 0 | 0 | 8200 | 32968.43870000002 | 8939.70021763518

主账户 | H | 2 | 2 | 398264.4331 | -0.0043389172500001 | -0.4079745890177827 | 0.9537468435132892 | 0 | 0 | 0 | 8200 | 32790.43309999999 | 8935.706374242764

```

### 交易 · 1749行 × 14列

```text

场景 | 模型 | 成本 | 间隔 | 日期 | 信号 | 成交时 | 来源 | 操作 | 价格 | 变动 | 股数 | 现金 | 费用

主账户 | H | 1 | 2 | 2023-01-03 |  | 开盘 |  | 起始 | 48.24 | 8200 | 8200 | 4253.994400000025 | 178.0056

主账户 | H | 2 | 2 | 2023-01-03 |  | 开盘 |  | 起始 | 48.24 | 8200 | 8200 | 4075.988799999992 | 356.0112

```

### 训练 · 65行 × 5列

```text

模型 | 年 | 训练日 | 截止 | 门槛

P | 2023 | 172 | 2022-09-19 | 0.612190531498824

P | 2024 | 256 | 2023-09-15 | 0.5988990570497295

```

### 两日 · 45行 × 32列

```text

边际效率 | 冲击衰减 | 背离持续 | 二冲减弱 | VWAP回归 | 放量后承接弱 | 昨5 | 昨20 | 昨距高 | 昨波动 | 当日涨 | 近30分 | 距高 | 时序 | 日期 | 观测 | i | k | 现价 | 成交 | 可选 | 顶部 | 提前 | 低接 | P | Q | R0 | R | P警 | Q警 | R0警 | R警

-8.386676508837931 | 28.0971899177911 | 3 | 23.65058170668014 | 85.24950661040532 | 18.45140481631549 | 0.0313725490196079 | 0.0966901224915299 | -0.0163627863487612 | 0.0242989543726235 | 0.0256653992395436 | -0.0062169007598434 | -0.0094101445949048 | 11 | 2026-09-04 | 10:30 | 2812 | 11 | 43.16 | 43.14 | True | 1 | 0 | 1 | 0.2736188994953571 | 0.2756452367423244 | 0.4639795563805833 | 0.4621184897769816 | False | False | False | False

-5.451084115230452 | 18.4239222272697 | 3 | 23.65058170668014 | 50.05108092820176 | 18.45140481631549 | 0.0313725490196079 | 0.0966901224915299 | -0.0163627863487612 | 0.0242989543726235 | 0.0251901140684411 | -0.0036951501154733 | -0.0098691760385586 | 12 | 2026-09-04 | 10:35 | 2812 | 12 | 43.14 | 43.13 | True | 1 | 0 | 1 | 0.2687088499548294 | 0.2713513155208427 | 0.474268294725575 | 0.4745142176156474 | False | False | False | False

```

### 净值 · 30725行 × 9列

```text

日期 | 权益 | 股数 | 现金 | 仓位 | 动作 | 待执行 | 场景 | 模型

2023-01-03 | 393261.9944 | 8200 | 4253.994400000025 | 0.9891827980822548 | 起始 | False | 主账户 | H

2023-01-04 | 393425.9944 | 8200 | 4253.994400000025 | 0.9891873072431636 |  | False | 主账户 | H

```

## 来源与复核

原研究包 `Muyuan_R7.zip` SHA256 `ed66edbe48cfa10544e2c26447e7c4ad5f1e29d4e45e126fcfb515bfbc4bf27e`

原表 `Muyuan_R7.xlsx` SHA256 `eb6480a154fbd95f9777433ee35b34bb0d28521ec0242870d0edb576d1dda4b7`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.txt

````text
牧原股份 002714  |  第七轮  |  上涨中的动能衰竭
解压后安装 requirements.txt。在该目录按顺序执行 python account.py、python lunch.py、python export.py。建议 OPENBLAS_NUM_THREADS=1。原始行情快照说明见 input/data_notes.md，日线沿用前轮，末五日来自 https://cn.investing.com/equities/muyuan-foodstuff-a-historical-data 。input/prepare_history.py 仅供追溯。锁文件校验输入、前轮基线与本轮方案，非外部时间戳或盲测。未修改项目或接入券商。

主结论
2023—25 的 303 个候选日中，Q 预警 6 日，其中 3 日落在顶部当日或之前 5 日内。去重后仅覆盖 2 个顶，严格提前只有 2024-09-30 一个。2026 年两次目标高点均未预警，补看 13:05—13:55 也未改变结果。补测允许采用跨午休的交易时间窗口，剔除跨午休的放量事件后续收益，沿用主模型和门槛，仅作事后诊断。图中横轴按观测顺序排列。
9月4日13:15 相比半小时前对累计均价的正偏离扩大约80基点，前面放量近高事件随后15分钟平均对数涨幅约44基点。11月16日13:35 出现连续5根相对放量未破前三根高价，但后半小时单位相对量上涨冲击仍高于前半小时，放量事件随后表现仍为正。两者没有一致的提前衰竭证据。五分钟线不能识别资金身份。
主账户 Q 比 L 增加 1000 股，比 H+ 仅多 200 股。Q 的四次接回相对每笔不卖，增益合计约 11500 元，未做复利连接。P 在 2025-08-21 过早卖出，到期高接一次损失约23542元。少数交易左右结果。7月31日独立起始时 Q 未卖，L 在9月17日及11月27日卖后低接，组合没有额外贡献。保留原基准，Q 仅观察。

口径
H 持有，H+ 用可用现金分红再投。L 按前轮B影子账户的趋势破坏或利润保护减仓日卖至半仓。P 为价格模型，Q 加六因子，R0 和 R 分别用相应特征预测低接。LQ 优先L再看Q。模型各自替换卖点，接回统一。十年参考2016-12-19至2026-12-17只有H、H+、L。连续账户自2020-09-01起，2023年前择时策略用L。主账户2023-01-03起，7月底各起点单独重置，均至2026-12-10。每次起始40万，收盘权益回撤，现金不计息。成本1为单边滑点2基点、佣金2.5基点最低5元、卖出税费按2023-08-28前10基点此后5基点。成本2翻倍滑点和佣金。按100股取整，模拟10%限价，未建模盘口排队、分红税、过户费。间隔2用信号后第二根开盘，3再延一根。接回增益只比较本笔卖出至接回与原样持有的差额。等值股含现金折算，实股为期末持股。
识别表中加号代表仅加该项，减号代表从Q去掉该项。R0/R按当日首个候选点评价低接，账户按首警。成交列是延迟模拟报价，实际订单以交易表为准。逐顶的提前日数是预警日计数，首次是最早预警日。顶部标签按复权收盘，盘中极值单独复盘。检验为2023—25配对60日块自助抽样，区间为百分位，p按中心化双侧计算，Holm按六项校正。已知案例、单股、重复历史研究、早期数据极值差异均限制推广性。详见 protocol7.txt。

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

### protocol7.txt

````text
第七轮｜牧原股份 · 预先固定的历史探索方案；目标日期已知，不视为盲测。
使用2020-09至2026-12-10归档五分钟数据。2023年起逐年扩展，年初前60个交易日隔离。2023—25为主，2026单报。日线只作上下文和L基准，不补造缺失分钟。两日复盘不选参。
每天10:30至11:20、14:00至14:50每5分钟，必须盘中价高于昨日复权收盘及5交易日前复权收盘。另标记最近30分钟仍涨的严格子组。信号确认后跳过一根完整5分钟K，用再下一根开盘代理成交。每模型取当日首次达标，不许倒选当天最佳时刻。
六因子只用已完成序列。最近6根净对数涨幅基点/同槽相对量和；前6根上涨冲击减后6根上涨冲击；最近12根放量但未突破此前3根最高的最长连续根数；先出现局部高点、至少两根后再试前高0.5%范围，第二次冲击效率相对第一次减弱量，未重试记0；6根前相对当日累计典型价VWAP偏离减当前偏离；最近12根靠近前高且放量的事件后3根累计表现，负号代表承接差，仅取已成熟的同半日事件。量按过去20日同槽中位数归一化。VWAP为近似。
标签：主任务为当日至未来5日出现按7%收盘反转定义的波段顶，预测日起60日内确认；另报严格提前1至5日事件覆盖和当天命中。辅助任务为模拟卖价后20个收盘先跌3%且次开有正净价差，先涨3%或到期不算。未来数据只用于训练及评价。对照P为截至上日趋势、波动、距高及当下涨幅、近30分钟涨幅、距日内高、时段；Q再加六项；R用Q特征做辅助任务。标准化+逻辑回归C0.1，各日合计权重1。训练期各候选日最高评分的90分位为门槛。各因子单独加入P及去一项只作诊断。主评价按候选日最高分，按首警执行。
连续账户：沿用第五轮40万元，半仓卖出、收盘比卖价跌3%时次开接回，最迟第20次开盘。持有H、分红再投H+、L原版、P/Q/R各自独立替换卖点，组合LQ保留L优先并允许Q提前卖，等待中不重复卖。初始和买回当日不再交易。共同起点2023和7月底5次独立起始；另记2020年9月连续账户，未训练阶段L。成本翻倍、成交延后一根、个别年份、踏空损失。主期六项检验：Q-P主AUC、R对同特征价格基线的辅助AUC（价格基线按P特征训练辅助标签）、Q-P、Q-L、R-L、LQ-L日净收益差，配对60日循环块2000次，双侧Holm。禁止回看后改阈值。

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

### account.py

````python
from signals import *
from scipy.stats import rankdata
models=['H','H+','L','P','Q','R0','R','LQ']
hist={};trades=[];rounds=[];summary=[];annual=[]
def fees(i,p,q,m):
 return (max(5.,abs(q)*p*.00025)+abs(q)*p*.0002)*m+max(-q,0)*p*(.001 if D[i]<'2023-08-28' else .0005) if q else 0
def sim(sc,nm,a,z,signals,m,lag):
 cash=400000.;q=0;wait=pending=False;rows=[];sales=0;hits=0
 for t in range(a,z+1):
  dt=D[t];cash+=q*div[t];q=round(q*split[t]);p=op[t];reason='';stamp='开盘';delta=0;origin='';tag=''
  if wait:
   hcash+=hq*div[t];hq=round(hq*split[t])
  if t==a or pending or (nm=='H+' and cash>=100*p):
   if p<round(ref[t]*1.1,2):
    delta=int(cash/(100*p))*100
    while delta and delta*p+fees(t,p,delta,m)>cash:delta-=100
    if wait:reason=pending;pending=False
    else:reason='起始' if t==a else '再投'
  elif not wait and nm not in ['H','H+']:
   if t in signals and (nm in ['L','LQ'] or dt<'2023'):origin='L'
   elif dt>='2023' and nm!='L':
    name='Q' if nm=='LQ' else nm
    if t in preds[name]:
     k=preds[name][t];p=opens[t-di[0],k+lag];stamp=slot[k+lag-1][:5];origin=name;tag=slot[k][:5]
   if origin and p>round(ref[t]*.9,2):
    eq=cash+q*p;goal=int(eq*.5/(100*p))*100;delta=-max(0,(q-goal)//100)*100
    if delta:
     reason='卖';sales+=1;hq=q;hcash=cash;wait=True;i=t;sv=p;refp=p*factor0[i];org=origin;time=stamp
  if delta:
   f=fees(t,p,delta,m);cash-=p*delta+f;q+=delta
   trades.append([sc,nm,m,lag,dt,tag,stamp,origin,reason,p,delta,q,cash,f])
   if delta>0 and wait:
    extra=(q-hq)*p+cash-hcash;hits+=extra>0
    rounds.append([sc,nm,m,lag,org,D[i],time,sv,dt,p,t-i,reason,extra,extra/eq,extra/p])
    wait=False
  if wait and not pending:
   if cp[t]<=refp*.97:pending='低接'
   elif t>=i+19:pending='到期'
  assert cash>=-.01 and q>=0 and delta%100==0
  val=cash+q*cl[t];rows.append([dt,val,q,cash,q*cl[t]/val,reason,pending])
 u=frame(rows,'日期 权益 股数 现金 仓位 动作 待执行').set_index('日期')
 summary.append([sc,nm,m,lag,*perf(u),sales,hits,int(wait),q,cash,val/cl[z]])
 if m==1 and lag==2:
  hist[sc,nm]=u
  if sc=='主账户':
   for year,v in u.groupby(u.index.str[:4]):
    j=u.index.get_loc(v.index[0]);annual.append([nm,year,*perf(v,400000 if not j else u.权益.iloc[j-1])])
factor0=d.factor.values
assert np.all(np.diff(di)==1)
for sc,start,stop in [('主账户','2023-01-03',end),('连续',short,end),('十年参考',long,last)]+[(t,t,end) for t in D[(D>='2026-07-27')&(D<=jul)]]:
 a,z=D.get_loc(start),D.get_loc(stop)
 shadow,tr=replay(start,stop,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
 for nm in models:
  if sc=='十年参考' and nm not in ['L','H','H+']:continue
  for m,lag in [(1,2),(2,2),(1,3)]:sim(sc,nm,a,z,cand,m,lag)
assert abs(hist['十年参考','L'].权益.iloc[-1]-4328642.84788)<.01
assert abs(hist['主账户','L'].权益.iloc[-1]-367604.6237)<.01
summary=frame(summary,'场景 模型 成本 间隔 期末 收益 回撤 均仓 卖出 正贡献 未完 实股 现金 等值股')
trades=frame(trades,'场景 模型 成本 间隔 日期 信号 成交时 来源 操作 价格 变动 股数 现金 费用')
rounds=frame(rounds,'场景 模型 成本 间隔 来源 卖日 成交时 卖价 接回日 买价 等待 原因 增益 相对不卖 等值增股')
print(summary.query("场景 in ['主账户',@jul,'连续'] and 成本==1 and 间隔==2").round(4).to_string(index=False))
print(rounds.query("场景=='主账户' and 成本==1 and 间隔==2 and 模型=='Q'").round(4))
checks=[]
rng=np.random.default_rng(772)
timeline=hist['主账户','L'].loc[:'2025-12-31'].index;size=len(timeline)
Bidx=((rng.integers(size,size=(2000,13,1))+np.arange(60))%size).reshape(2000,-1)[:,:size]
def ret(k):
 a=hist['主账户',k].权益.loc[timeline];return (a/a.shift().fillna(400000)-1).values
def test(k,t,w):
 w=w[np.isfinite(w)];checks.append([k,t,*np.quantile(w,[.025,.975]),(1+sum(abs(w-t)>=abs(t)))/(len(w)+1)])
for k,h in [('Q','P'),('R','R0')]:
 a=daily[k].reindex(timeline);q=daily[h].reindex(timeline);ok=a.标签.notna().values
 assert a.标签.equals(q.标签)
 y=a.标签.values;u=a.score.values;v=q.score.values
 def dif(b):
  r=b[ok[b]];n1=y[r].sum()
  if not 0<n1<len(r):return np.nan
  return (rankdata(u[r])-rankdata(v[r]))@y[r]/n1/(len(r)-n1)
 test(k+'-'+h+' AUC',dif(np.arange(size)),np.array([dif(row) for row in Bidx]))
for k,h in [('Q','P'),('Q','L'),('R','L'),('LQ','L')]:
 diff=1e4*(ret(k)-ret(h));test(k+'-'+h+' bp',diff.mean(),diff[Bidx].mean(axis=1))
tests=frame(checks,'检验 增量 下界 上界 p').sort_values('p');tests['Holm']=(tests.p*np.arange(6,0,-1)).cummax().clip(upper=1)
print(tests.round(4))
ev=[]
for i,j in tops:
 if '2023'<=D[i]<=end:
  for nm in preds:
   vs=[k for k in range(i-5,i) if k in preds[nm]]
   ev.append([nm,D[i],D[j],cl[i],len(vs),D[vs[0]] if vs else None,opens[vs[0]-di[0],preds[nm][vs[0]]+2] if vs else None,i in preds[nm],i<n-60])
events=frame(ev,'模型 高点 确认 高收 提前日数 首次 提前报价 当日 成熟')
print(events.query("模型=='Q'").to_string(index=False))
target=detail[detail.日期.isin(['2026-09-04','2026-11-16'])]
print(target.loc[target.groupby('日期').Q.idxmax(),['日期','观测','现价','成交','近30分','P','Q']+fac].round(4).to_string(index=False))
print(df[(df.日期>='2023')&df.Q警][['日期','观测','现价','近30分','Q','顶部','提前']].groupby('日期').first().round(4))
accounts=pd.concat([u.reset_index().assign(场景=k,模型=v) for (k,v),u in hist.items()],ignore_index=True)
assert np.allclose(accounts.权益,accounts.现金+accounts.股数*accounts.日期.map(d.close))
for name,t in {'账户汇总':summary,'交易':trades,'接回':rounds,'年度':frame(annual,'模型 年 期末 收益 回撤 均仓'),'净值':accounts,'识别':stats,'检验':tests,'逐顶':events,'两日':target,'逐时':detail,'训练':frame(threshold,'模型 年 训练日 截止 门槛')}.items():t.to_csv(name+'.csv',index=False)

````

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
import pandas as pd, xlsxwriter as xl
from pathlib import Path
w=xl.Workbook('Muyuan_R7.xlsx',{'strings_to_formulas':False})
def fmt(bg,fg='#FFFFFF',size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color=fg,font_size=size,valign='vcenter'))
nav=fmt('#183450',size=14);teal=fmt('#067C78');pale=fmt('#E4F4F1','#154459')
pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'});score=w.add_format({'num_format':'0.0000'})
s=w.add_worksheet('研究摘要');s.hide_gridlines(2);s.set_column(0,9,13)
def line(i,x,f=pale):
 s.set_row(i,26);s.merge_range(i,0,i,9,x,f)
line(0,'牧原股份   /   07     上涨过程中能否预警波段顶部？',nav)
line(1,'两次高点均漏报。主期严格提前覆盖 1 / 10。建议保留原基准，六因子只做观察。')
line(3,'40 万元共同起点     2023.01.03 — 2026.12.10     含税费及模拟滑点',teal)
d=pd.read_csv('账户汇总.csv');a=d.query("场景=='主账户' and 成本==1 and 间隔==2")
s.write_row(4,0,'模型 期末 收益 回撤 均仓 卖出 正贡献 实股 现金 等值股'.split(),pale)
for i,row in enumerate(a['模型 期末 收益 回撤 均仓 卖出 正贡献 实股 现金 等值股'.split()].values,5):
 for j,v in enumerate(row):s.write(i,j,v,pct if j in [2,3,4] else num if j in [1,8,9] else None)
line(14,'H 持有    H+ 分红再投    L 原版    P 价格    Q 价格＋量价    R0 / R 预测低接    LQ 原版叠加 Q')
line(15,'下图为补测，加入午后第一小时。价格读左轴，Q 评分和门槛读右轴。横轴为五分钟结束时刻。',teal)
for i,t in enumerate(['9 月 4 日   13:20 线见 44.39，前一根收盘时 Q 为 0.260。放量后仍有承接。','11 月 16 日   13:40 线见 46.59，前一根收盘时 Q 为 0.313。放量滞涨，单位量上涨冲击仍强。','主期 2023—25 价格 AUC 0.6831，加入六因子为 0.6811。六项检验均未通过 Holm 5% 门槛。','7 月 31 日重启后 Q 未卖，原版两次低接。主账户 Q 仅 4 次往返，最大回撤比原版扩大 1.27 个百分点。','分钟数据从 2020 年 9 月开始。十年只做日线参考。已知高点仅作复盘，所有成交为模拟。']):line(34+i,t)
for name in '含午后 接回 逐顶 补测 识别 检验 年度 账户汇总 交易 训练 两日 净值'.split():
 a=pd.read_csv(name+'.csv')
 if name=='含午后':
  a=a[['日期','观测','现价','近30分','P','Q']+list(a.columns[:6])];a['门槛']=0.5620509098861111
 sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,24);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '仓位 收益 回撤 均仓 相对不卖 近30分 当日涨 距高 昨5 昨20 昨距高 昨波动 基率 精度'.split() else (num if c in '期末 权益 现金 增益 费用 等值股 等值增股'.split() else score if a[c].dtype.kind=='f' else None)
  sh.set_column(j,j,19 if j<2 or len(c)>5 else 15,form)
  sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
 if name=='含午后':
  for k,(dt,g) in enumerate(a.groupby('日期')):
   ch=w.add_chart({'type':'line'});x,y=g.index.min()+1,g.index.max()+1
   for j,color in [(2,'#007C78'),(5,'#DE742A'),(12,'#8B96A6')]:
    ch.add_series({'name':a.columns[j],'categories':[name,x,1,y,1],'values':[name,x,j,y,j],'y2_axis':j!=2,'line':{'color':color,'width':2,'dash_type':'dash' if j==12 else 'solid'}})
   ch.set_title({'name':dt});ch.set_y_axis({'min':int(g.现价.min()),'max':int(g.现价.max())+1});ch.set_y2_axis({'min':0,'max':.65});ch.set_x_axis({'interval_unit':6});ch.set_size({'width':452,'height':336});ch.set_legend({'position':'bottom'});s.insert_chart(16,5*k,ch)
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

### lunch.py

````python
# Supplemental only. Same fitted models and thresholds. Last 12 trading bars may cross lunch.
from signals import *
def f(k,o,h,l,c,v,w):
 # only the prefix to and including k
 c=c[:,:k+1];h=h[:,:k+1];o=o[:,:k+1];l=l[:,:k+1];v=v[:,:k+1];w=w[:,:k+1]
 r=np.log(c/o)*10000;mx=np.maximum.accumulate(h,axis=1);vw=np.cumsum(v*(h+l+c)/3,axis=1)/np.cumsum(v,axis=1)
 def imp(j):
  q=r[:,j];return ratio(np.maximum(q,0).sum(1),np.where(q>0,w[:,j],0).sum(1))
 eff=ratio(np.log(c[:,k]/o[:,k-5])*1e4,w[:,-6:].sum(1))
 decay=imp(slice(-12,-6))-imp(slice(-6,None))
 prev=np.zeros(len(c));st=prev.copy();test=prev.copy();total=prev.copy();ct=prev.copy()
 for j in range(k-11,k+1):
  if j<3:continue
  prev=(prev+1)*((w[:,j]>1)&(h[:,j]<=h[:,j-3:j].max(1)))
  st=np.maximum(st,prev)
  if j+3<=k and not (21<=j<=23):
   cond=(w[:,j]>1)&(h[:,j]>=.995*mx[:,j-1])
   total+=np.where(cond,-1e4*np.log(c[:,j+3]/c[:,j]),0);ct+=cond
 # earliest completed local maximum followed by first qualifying retest in 12 bars
 a=np.full(len(c),-1,int);done=np.zeros(len(c),bool);u=np.arange(len(c))
 for j in range(max(k-11,2),k+1):
  if j>=3:
   new=(a<0)&(h[:,j-1]>h[:,j-2])&(h[:,j-1]>=h[:,j])
   a[new]=j-1
  idx=np.maximum(a,2)
  ok=(a>=2)&(j>=a+2)&(h[:,j]>=.995*h[u,idx])&~done
  first=ratio(np.log(h[u,idx]/o[u,idx-2])*1e4,w[u,idx]+w[u,idx-1]+w[u,idx-2])
  second=ratio(np.log(h[:,j]/o[:,j-2])*1e4,w[:,j-2:j+1].sum(1))
  test[ok]=(first-second)[ok];done|=ok
 dev=1e4*(c[:,k-6]/vw[:,k-6]-c[:,k]/vw[:,k])
 return np.column_stack([eff,decay,st,test,dev,ratio(total,ct)])
DAYS=['2026-09-04','2026-11-16']
base=df.copy()
for k in range(24,35):
 ff=f(k,opens,highs,lows,cs,vs,rv)
 cur=cs[:,k]*factor;fill=opens[:,k+2];t=pd.DataFrame(ff,columns=fac)
 t[price]=np.column_stack([prev/cp[di-6]-1,prev/cp[di-21]-1,prev/H.rolling(20).max().values[di-1]-1,av[di-1]/prev,cur/prev-1,cs[:,k]/opens[:,k-5]-1,cs[:,k]/highs[:,:k+1].max(1)-1,np.full(len(di),k)])
 t['日期']=dates;t['观测']=slot[k][:5];t['i']=di;t['k']=k;t['现价']=cs[:,k];t['成交']=fill;t['可选']=(cur>prev)&(cur>cp[di-5])&(di>=di[20])
 t['顶部']=np.where(di<n-60,y[di],np.nan);t['提前']=np.where(di<n-60,y1[di],np.nan);arr.append(t)
full=pd.concat(arr,ignore_index=True).sort_values(['日期','k'])
full=full[(full.日期>='2023')&full.可选].copy()
th=frame(threshold,'模型 年 训练日 截止 门槛')
for yr in range(2023,2027):
 cut=D.searchsorted(str(yr));tr=base[base.i<cut-60];te=full[full.日期.str.startswith(str(yr))]
 w=1/tr.groupby('日期').i.transform('size').values
 for nm,cols in [('P',price),('Q',price+fac)]:
  m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(tr[cols],tr.顶部,standardscaler__sample_weight=w,logisticregression__sample_weight=w)
  score=m.predict_proba(te[cols])[:,1];full.loc[te.index,nm]=score
  full.loc[te.index,nm+'警']=score>=th[(th.模型==nm)&(th.年==yr)].门槛.iloc[0]
assert np.allclose(full[full.k.isin(ks)].Q.values,base[base.日期>='2023'].Q.values)
for dt in DAYS:
 a=full[full.日期==dt];j=np.argmax(highs[list(dates).index(dt)])
 print(dt,slot[j]);print(a[(a.k.isin([j-2,j-1,j]))|(a.Q==a.Q.max())|(a.k==21)].round(4).to_string(index=False))
s=[]
for name,data in [('固定',full[full.k.isin(ks)]),('加午后',full)]:
 for yr in ['主期','2026']:
  for strict in [0,1]:
   z=data[(data.日期.str.startswith('2026')==(yr=='2026'))&data.顶部.notna()]
   if strict:z=z[z.近30分>0]
   for model in ['P','Q']:
    u=z.groupby('日期')[model].max();label=z.groupby('日期').顶部.first()
    a=z[z[model+'警']==True].groupby('日期').first()
    s.append([name,yr,strict,model,len(u),auc(label,u),len(a),a.顶部.sum(),a.提前.sum()])
result=frame(s,'时段 窗口 近半小时仍涨 模型 日数 AUC 预警 含当日命中 严格提前')
print(result.to_string(index=False));result.to_csv('补测.csv',index=False)
full[full.日期.isin(DAYS)].to_csv('含午后.csv',index=False)

````

### signals.py

````python
from base import *
from scipy.stats import rankdata
for line in open('lock7'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
n=len(D);ix=np.arange(n);dates=b.dt.unique();di=D.get_indexer(dates);assert min(di)>20 and (np.diff(di)==1).all()
def ar(k):return b[k].values.reshape(-1,48)
opens,highs,lows,cs,vs,rv=[ar(k) for k in ['open','high','low','close','volume','rel']]
def ratio(x,y):return np.divide(x,y,out=np.zeros_like(x,dtype=float),where=y>0)
def f(k,o,h,l,c,v,w):
 # only the prefix to and including k
 c=c[:,:k+1];h=h[:,:k+1];o=o[:,:k+1];l=l[:,:k+1];v=v[:,:k+1];w=w[:,:k+1]
 r=np.log(c/o)*10000;mx=np.maximum.accumulate(h,axis=1);vw=np.cumsum(v*(h+l+c)/3,axis=1)/np.cumsum(v,axis=1)
 def imp(j):
  q=r[:,j];return ratio(np.maximum(q,0).sum(1),np.where(q>0,w[:,j],0).sum(1))
 eff=ratio(np.log(c[:,k]/o[:,k-5])*1e4,w[:,-6:].sum(1))
 decay=imp(slice(-12,-6))-imp(slice(-6,None))
 prev=np.zeros(len(c));st=prev.copy();test=prev.copy();total=prev.copy();ct=prev.copy()
 for j in range(k-11,k+1):
  if j<3:continue
  prev=(prev+1)*((w[:,j]>1)&(h[:,j]<=h[:,j-3:j].max(1)))
  st=np.maximum(st,prev)
  if j+3<=k:
   cond=(w[:,j]>1)&(h[:,j]>=.995*mx[:,j-1])
   total+=np.where(cond,-1e4*np.log(c[:,j+3]/c[:,j]),0);ct+=cond
 # earliest completed local maximum followed by first qualifying retest in 12 bars
 a=np.full(len(c),-1,int);done=np.zeros(len(c),bool);u=np.arange(len(c))
 for j in range(max(k-11,2),k+1):
  if j>=3:
   new=(a<0)&(h[:,j-1]>h[:,j-2])&(h[:,j-1]>=h[:,j])
   a[new]=j-1
  idx=np.maximum(a,2)
  ok=(a>=2)&(j>=a+2)&(h[:,j]>=.995*h[u,idx])&~done
  first=ratio(np.log(h[u,idx]/o[u,idx-2])*1e4,w[u,idx]+w[u,idx-1]+w[u,idx-2])
  second=ratio(np.log(h[:,j]/o[:,j-2])*1e4,w[:,j-2:j+1].sum(1))
  test[ok]=(first-second)[ok];done|=ok
 dev=1e4*(c[:,k-6]/vw[:,k-6]-c[:,k]/vw[:,k])
 return np.column_stack([eff,decay,st,test,dev,ratio(total,ct)])
ks=list(range(11,22))+list(range(35,46));slot=ar('slot')[0];assert slot[11]=='10:30:00' and slot[45]=='14:50:00'
fac=['边际效率','冲击衰减','背离持续','二冲减弱','VWAP回归','放量后承接弱']
price=['昨5','昨20','昨距高','昨波动','当日涨','近30分','距高','时序']
tops=[];a=l=0;s=0
for i,x in enumerate(cp):
 if x>cp[a]:a=i
 if x<cp[l]:l=i
 if s>=0 and x<=cp[a]*.93:tops.append((a,i));s=-1;l=i
 elif s<=0 and x>=cp[l]*1.07:s=1;a=i
y=np.zeros(n);y1=y.copy()
for i,j in tops:
 y[max(0,i-5,j-60):i+1]=1;y1[max(0,i-5,j-60):i]=1
prev=cp[di-1];factor=d.factor.values[di]
def fee(i,q,m=1):
 return ((max(5,abs(q)*op[i]*.00025)+abs(q)*op[i]*.0002)*m+max(-q,0)*op[i]*(.001 if D[i]<'2023-08-28' else .0005)) if q else 0
arr=[]
for k in ks:
 ff=f(k,opens,highs,lows,cs,vs,rv)
 if k in (11,21,35,45):
  assert np.allclose(ff,f(k,*[x[:,:k+1] for x in (opens,highs,lows,cs,vs,rv)]),equal_nan=True)
 cur=cs[:,k]*factor;fill=opens[:,k+2];price1=fill*factor
 path=cp[np.minimum(n-1,di[:,None]+np.arange(20))]/price1[:,None]-1
 cross=(abs(path)>=.03);hit=cross.argmax(1);exitday=di+np.where(cross.any(1),hit+1,20)
 edge=price1/O[exitday.clip(max=n-1)]-1-.0009-np.where(dates<'2023-08-28',.001,.0005)
 ok=(cross.any(1)&(path[np.arange(len(di)),hit]<0)&(edge>0))
 t=pd.DataFrame(ff,columns=fac)
 t[price]=np.column_stack([prev/cp[di-6]-1,prev/cp[di-21]-1,prev/H.rolling(20).max().values[di-1]-1,av[di-1]/prev,cur/prev-1,cs[:,k]/opens[:,k-5]-1,cs[:,k]/highs[:,:k+1].max(1)-1,np.full(len(di),k)])
 t['日期']=dates;t['观测']=slot[k][:5];t['i']=di;t['k']=k;t['现价']=cs[:,k];t['成交']=fill;t['可选']=(cur>prev)&(cur>cp[di-5])&(di>=di[20])
 t['顶部']=np.where(di<n-60,y[di],np.nan);t['提前']=np.where(di<n-60,y1[di],np.nan);t['低接']=np.where(di<n-20,ok.astype(int),np.nan)
 arr.append(t)
allrows=pd.concat(arr,ignore_index=True).sort_values(['日期','k']);df=allrows[allrows.可选].copy()
assert np.isfinite(df[price+fac]).all().all()
results=[];threshold=[];preds={};daily={};stats=[];windows=[('主期','2023','2026'),('全部','2023','2027')]+[(str(y),str(y),str(y+1)) for y in range(2023,2027)]
for nm,label,cols in [('P','顶部',price),('Q','顶部',price+fac),('R0','低接',price),('R','低接',price+fac)]+[(sign+fc,'顶部',price+([fc] if sign=='+' else [z for z in fac if z!=fc])) for fc in fac for sign in ['+','-']]:
 pred=pd.Series(np.nan,index=df.index);alarm=pd.Series(False,index=df.index)
 for yr in range(2023,2027):
  cut=D.searchsorted(str(yr));tr=df[df.i<cut-60];te=df[df.日期.str.startswith(str(yr))]
  w=1/tr.groupby('日期').i.transform('size').values
  model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000))
  model.fit(tr[cols],tr[label],standardscaler__sample_weight=w,logisticregression__sample_weight=w)
  train=pd.Series(model.predict_proba(tr[cols])[:,1],index=tr.index).groupby(tr.日期).max()
  threshold.append([nm,yr,len(train),tr.日期.max(),train.quantile(.9)])
  pred.loc[te.index]=model.predict_proba(te[cols])[:,1];alarm.loc[te.index]=pred.loc[te.index]>=train.quantile(.9)
 if nm in ['P','Q','R0','R']:
  df[nm]=pred;df[nm+'警']=alarm
  preds[nm]=df[alarm].groupby('i').k.first().to_dict()
 g=pred.groupby(df.日期).max().to_frame('score');g['警']=alarm.groupby(df.日期).max();g['标签']=df.groupby('日期')[label].first() if label=='顶部' else df.loc[pred.dropna().groupby(df.日期).idxmax()].set_index('日期')[label]
 if label=='低接':
  # use identical first eligible bar for AUC, first actual warning for execution
  g['score']=pred.groupby(df.日期).first();g['标签']=df.groupby('日期')[label].first()
 g['命中']=df[alarm].groupby('日期')[label].first()
 g=g.dropna(subset=['score','标签']);daily[nm]=g
 for title,st,en in windows:
  u=g[(g.index>=st)&(g.index<en)]
  stats.append([nm,title,len(u),u.标签.mean(),auc(u.标签,u.score) if u.标签.nunique()>1 else None,u.警.sum(),u.命中.sum(),u.命中.mean()])
stats=frame(stats,'模型 区间 日数 基率 AUC 预警日 命中日 精度')
print(stats[stats.区间=='主期'].round(4).to_string(index=False))
detail=allrows.loc[(allrows.日期>='2023')].copy();detail=detail.join(df[['P','Q','R0','R','P警','Q警','R0警','R警']])
print(detail[detail.日期.isin(['2026-09-04','2026-11-16'])].groupby('日期')[['P','Q','R','P警','Q警','R警']].max())
print(frame(threshold,'模型 年 训练日 截止 阈值').query("年==2026").head(4))

````
