# R28 · 相邻波段量价

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

对比相邻波段结构，统计顶底识别及效率贡献，并检查少数波段的集中度。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001) · [evidence.tar.xz.002](evidence.tar.xz.002)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 导读 · 18行 × 1列

```text

牧原股份   /   第28轮   /   相邻波段的量价变化                                      2026年12月18日

结论    30项主比较均未通过Holm 5%。分钟全模型能标出个别拐点，漏报较多。2%规则覆盖较高，但多数为滞后提示。两者均不支持自动交易。

案例    2025年9月起20个已确认极值，全模型9次提示中命中5个。2%规则32次提示命中17个，若每段只看首次则命中9个。图含8月起的前置信号。

重点    按实际区间划分，9月高点到6月底之间六个反弹顶，F中1个，规则中5个。6月底之后三个回调底，F中0个，规则中3个。案例不是盲测。

场景    识别表按波段起点的60日均线斜率锁定背景，非事后行情划段。拐点在趋势转换处会错分。例如9月4日的波段起点8月4日，均线仍向下。

时点    复权收盘从跟踪极值反向5%才确认前段，并转入下一段。标签是该段最终极值前后各3个交易日内且仍在该段。特征不用最终极值，信号收盘后可知。

匹配    一段只计一次，最早落在窗口内的警报为命中，窗外均记误报。覆盖为命中除以极值数，精度为命中除以提示数。最近信号仅事后诊断。

日期    案例页B、D、F和规则列是命中偏移，负为提前，0为当天，空白为未中。信号日等末列只对应F。所有信号含错误提示在案例提示页。下一开盘指交易日。

模型    B为方向、背景、方向化1/5/20日收益、20日波动、回吐、离极值天数、当日相对额。D加10项日线。F再加两项5分钟失败率。规则跟踪极值逆向2%预警。

阈值    每年仅用其他三个行业15股历年已确认波段训练，完全排除牧原。模型按训练同方向80分位发报。规则创新极值后重启。每段提示后5日不再提示。

时间    行情2016-12-09至2026-12-10。日线测试从2019年起。分钟统一从2020-09-01起，测试从2023年起。历史要求不晚于2025-08-29已确认。边界跨段另剔除。

计分    每日是否靠近极值用Brier均方误差。改善为1减新误差除以对照误差。单因子逐项加到B。20股先按日期内个股等权再跨日平均。正向家数按各股独立计算。

检验    60日循环块5000次，单侧改善，30项共同Holm。区间为未校正的日损失差除以原误差。识别表按完整波段，分数表按可用逐日预测，二者样本数不同。

反转收益    次开到第5收盘的股价变化，顶侧取负，底侧取正。负值意味着方向不利。只用于事件研究，窗口可能重叠，无成本、整手或资金占用模拟。

补测    集中度、实际年月划段、效率复核、十日复核和三次回调均为事后诊断。效率复核取每次2%提示含重新触发，未额外做5日冷却。三次回调的收益为次开到第10日收盘。

数据    固定20只股票有幸存和选样偏差。代码600018并入航运。沿用R25日线和分钟及R23指数。日线CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399。

分钟    牧原见data_notes.md。对照股neigezhu/china-a-share-1min-ohlcv版本ba589a11534825044fe5a6b84838f50ba8d8d188，至2026-08-06。指数取新浪。日线早期成交额含估算。

复算    安装requirements.txt，运行bash run.sh。已附图，重画用python chart.py，需Noto CJK字体。lock为方案和输入校验。check用于核对输出。未改ALR/AQL。

```

### 案例 · 21行 × 14列

```text

极值日 | 类型 | 场景 | 原收盘 | 确认日 | B | D | F | 规则 | 次数 | 信号日 | 下一开盘 | 最近信号 | 最近偏移

2025-09-15 | 顶 | 顺势顶 | 58.77 | 2025-09-18 | -1 | -1 | -1 | 1 | 2 | 2025-09-12 | 2025-09-15 | 2025-09-12 | -1

2025-10-22 | 底 | 上行回调底 | 48.7 | 2025-11-03 |  |  |  | 3 | 1 |  |  | 2025-09-19 | -17

2025-11-10 | 顶 | 顺势顶 | 51.67 | 2025-11-17 |  |  |  |  | 0

2025-11-21 | 底 | 上行回调底 | 47.89 | 2025-11-28 |  |  |  | 1 | 0

2025-11-28 | 顶 | 顺势顶 | 50.75 | 2025-12-09 |  |  |  | 1 | 0

2025-12-11 | 底 | 顺势底 | 47.34 | 2025-12-29 |  |  |  | 1 | 0

2026-01-06 | 顶 | 下行反弹顶 | 51.38 | 2026-01-13 |  |  |  | 2 | 0

```

### 案例提示 · 54行 × 19列

```text

口径 | 样本 | 时期 | 代码 | 名称 | 场景 | 类型 | 起点 | 可观察日 | 极值日 | 原收盘 | 确认日 | 模型 | 日期 | 偏移 | 下一开盘 | 归类 | 股价收益 | 反转收益

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | B | 2025-08-26 | -14 | 2025-08-27 | 窗外 | 0.0009140767824495 | -0.0009140767824495

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | B | 2025-09-12 | -1 | 2025-09-15 | 命中 | -0.0542608695652173 | 0.0542608695652173

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | D | 2025-08-26 | -14 | 2025-08-27 | 窗外 | 0.0009140767824495 | -0.0009140767824495

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | D | 2025-09-12 | -1 | 2025-09-15 | 命中 | -0.0542608695652173 | 0.0542608695652173

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | F | 2025-08-21 | -17 | 2025-08-22 | 窗外 | 0.0796354992076069 | -0.0796354992076069

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | F | 2025-09-12 | -1 | 2025-09-15 | 命中 | -0.0542608695652173 | 0.0542608695652173

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | 规则 | 2025-09-03 | -8 | 2025-09-04 | 窗外 | 0.0102135561745588 | -0.0102135561745588

```

### 三次回调 · 4行 × 19列

```text

信号日 | 波段起点 | 极值日 | 回落 | P01 | 前涨段效率 | 效率变化 | 后10日 | P02 | P03 | P04 | P05 | P06 | P07 | P08 | P09 | P10 | P11 | P12

2026-09-10 | 2026-08-04 | 2026-09-04 | 0.0397998635433249 | 0.0076112475694657 | 0.0115310971433785 | -0.3399372605375799 | -0.0364199000238039 | 0.0039198495739128 | 0 | 2.2224688029692 | 1.066618370785616 | 1.769230769230769 | 0.032273838630807 | 0 | 0.0648148148148147 | 0.1203703703703705 | 0 | 0.1218876050644257

2026-10-28 | 2026-10-15 | 2026-10-21 | 0.039504997620181 | 0.0109816949878873 | 0.0076112475694657 | 0.4428245682012681 | 0.0991776725641664 | -0.0033704474184216 | 0 | 0.5950216101821234 | 1.557977240814895 | 0.1739130434782608 | 0 | 0 | 0.0925925925925925 | 0.2037037037037038 | 0 | 0.035063089912687

```

### 单因子 · 13行 × 5列

```text

模型 | 因子 | 20股 | 牧原 | 改善股数

P01 | 相对成交额推动效率 | 0.001619973008678 | 0.0001597691825449 | 14

P02 | 上涨效率衰减 | -0.0007435122000664 | -0.0046782039588334 | 7

```

### 因子定义 · 13行 × 3列

```text

项目 | 计算方法 | 解释

P01 | 本段起点至当前极值绝对涨跌幅除以该区间每日相对成交额之和 | 相对额为当日成交额除以前20日均额

P02 | 前一个上涨段P01减当前上涨段P01 | 越大代表上涨推动减弱，非上涨段置零

P03 | 前一个下跌段P01减当前下跌段P01 | 越大代表下跌推动减弱，非下跌段置零

P04 | 本段到极值的幅度除以前段幅度 | 下行段可衡量对前期上涨的回吐

P05 | 本段到极值的相对额日均值除以前段日均相对额 | 已按各日近期基准缩放

P06 | 本段到极值交易日数除以前段交易日数 | 极值后等待日不计入本段时长

P07 | 上破前顶后当日收盘除以前顶再减1 | 未上破或方向不符为零

P08 | 跌破前底后当日收盘除以前底再减1 | 未下破或方向不符为零

P09 | 五分钟收盘超过此前6根最高收盘后6根中至少一次跌回原线下 | 最近3日均值，每日以36个可评价位置为分母

P10 | 五分钟收盘低于此前6根最低收盘后6根中至少一次重新站上原线 | 最近3日均值，不跨交易日，午休可跨

P11 | 当前段至今日与上一段成交量最大价格格的对数差乘方向 | OHLC均价归入1%对数格，日线近似成交密集区

P12 | 段起点至当日个股涨跌幅减沪深300涨跌幅再乘方向 | 上涨为正方向下跌为负方向

```

### 识别 · 197行 × 19列

```text

口径 | 样本 | 时期 | 模型 | 分组 | 拐点 | 提示 | 命中 | 提前 | 当日 | 滞后 | 重复 | 未中 | 窗外 | 覆盖 | 精度 | 反转收益 | 有效回报数 | 方向正确

分钟 | 20股 | 历史 | B | 全部 | 762 | 238 | 150 | 70 | 41 | 39 | 1 | 612 | 87 | 0.1968503937007874 | 0.6302521008403361 | 0.0144573724409161 | 238 | 0.6260504201680672

分钟 | 20股 | 历史 | D | 全部 | 762 | 260 | 160 | 68 | 50 | 42 | 2 | 602 | 98 | 0.2099737532808399 | 0.6153846153846154 | 0.0163366461647099 | 260 | 0.6269230769230769

```

### 检验 · 31行 × 14列

```text

口径 | 样本 | 模型 | 对照 | 行日数 | 日期数 | 原误差 | 新误差 | 改善 | 正向家数 | 下界 | 上界 | p | Holm

分钟 | 20股 | P01 | B | 12545 | 644 | 0.2021190641269603 | 0.2017916366985354 | 0.001619973008678 | 14 | 0.0001954514265317 | 0.002986766935169 | 0.0095980803839232 | 0.2879424115176964

分钟 | 牧原 | P06 | B | 638 | 638 | 0.1921845800228669 | 0.1917523869640945 | 0.0022488435790266 | 1 | -0.0002552657892252 | 0.0048398313613213 | 0.0445910817836432 | 1

```

### 集中度 · 9行 × 8列

```text

模型 | 分组 | 提示 | 独立日期 | 精度 | 反转收益 | 日期等权 | 方向正确

B | 全部 | 58 | 39 | 0.6379310344827587 | 0.0322688992007139 | 0.0092972413559163 | 0.6896551724137931

B | 去2024年9月 | 40 | 35 | 0.525 | 0.0137079471090984 | 0.0110841188374223 | 0.625

```

### 效率复核 · 13行 × 7列

```text

样本 | 背景 | 效率 | 次数 | 股价收益 | 下跌比例 | 股票等权

20股 | 全部 | 未衰减 | 1020 | 0.0036904275898311 | 0.4970588235294118 | 0.0035437275183088

20股 | 全部 | 衰减 | 1118 | 0.0060965346262212 | 0.4946332737030411 | 0.0062534403343304

```

### 十日复核 · 5行 × 5列

```text

样本 | 衰减 | 次数 | 均值 | 下跌率

20股 | False | 1015 | 0.0054954392069957 | 0.4955665024630541

20股 | True | 1118 | 0.0074576250587414 | 0.4910554561717352

```

### 逐股 · 316行 × 8列

```text

样本 | 代码 | 名称 | 行业 | 口径 | 模型 | 对照 | 改善

20股 | 000630 | 铜陵有色 | 金属 | 分钟 | P01 | B | -0.0012084293442051

20股 | 000876 | 新希望 | 养殖 | 分钟 | P01 | B | 0.0035258424090958

```

### 案例明细 · 81行 × 22列

```text

口径 | 样本 | 时期 | 代码 | 名称 | 场景 | 类型 | 起点 | 可观察日 | 极值日 | 原收盘 | 确认日 | 模型 | 次数 | 重复 | 命中 | 信号日 | 偏移 | 下一开盘 | 最近信号 | 最近偏移 | 区间

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | 规则 | 2 | 0 | 1 | 2025-09-16 | 1 | 2025-09-17 | 2025-09-16 | 1 | 其他

分钟 | 牧原 | 案例 | 002714 | 牧原股份 | 顺势顶 | 顶 | 2025-08-01 | 2025-08-21 | 2025-09-15 | 58.77 | 2025-09-18 | B | 2 | 0 | 1 | 2025-09-12 | -1 | 2025-09-15 | 2025-09-12 | -1 | 其他

```

## 来源与复核

原研究包 `Muyuan_R28.zip` SHA256 `9a7669c6f00abf6cfa04026d1e68c24e5068b56a005c8df8fae72f4faa6dba12`

原表 `Muyuan_R28.xlsx` SHA256 `95a560d5439556e6db547d383fe318bdde5ffe79ea9ae097ca348cb032c19b26`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README28.txt

````text
牧原股份   /   第28轮   /   相邻波段的量价变化                                      2026年12月18日
结论    30项主比较均未通过Holm 5%。分钟全模型能标出个别拐点，漏报较多。2%规则覆盖较高，但多数为滞后提示。两者均不支持自动交易。
案例    2025年9月起20个已确认极值，全模型9次提示中命中5个。2%规则32次提示命中17个，若每段只看首次则命中9个。图含8月起的前置信号。
重点    按实际区间划分，9月高点到6月底之间六个反弹顶，F中1个，规则中5个。6月底之后三个回调底，F中0个，规则中3个。案例不是盲测。
场景    识别表按波段起点的60日均线斜率锁定背景，非事后行情划段。拐点在趋势转换处会错分。例如9月4日的波段起点8月4日，均线仍向下。
时点    复权收盘从跟踪极值反向5%才确认前段，并转入下一段。标签是该段最终极值前后各3个交易日内且仍在该段。特征不用最终极值，信号收盘后可知。
匹配    一段只计一次，最早落在窗口内的警报为命中，窗外均记误报。覆盖为命中除以极值数，精度为命中除以提示数。最近信号仅事后诊断。
日期    案例页B、D、F和规则列是命中偏移，负为提前，0为当天，空白为未中。信号日等末列只对应F。所有信号含错误提示在案例提示页。下一开盘指交易日。
模型    B为方向、背景、方向化1/5/20日收益、20日波动、回吐、离极值天数、当日相对额。D加10项日线。F再加两项5分钟失败率。规则跟踪极值逆向2%预警。
阈值    每年仅用其他三个行业15股历年已确认波段训练，完全排除牧原。模型按训练同方向80分位发报。规则创新极值后重启。每段提示后5日不再提示。
时间    行情2016-12-09至2026-12-10。日线测试从2019年起。分钟统一从2020-09-01起，测试从2023年起。历史要求不晚于2025-08-29已确认。边界跨段另剔除。
计分    每日是否靠近极值用Brier均方误差。改善为1减新误差除以对照误差。单因子逐项加到B。20股先按日期内个股等权再跨日平均。正向家数按各股独立计算。
检验    60日循环块5000次，单侧改善，30项共同Holm。区间为未校正的日损失差除以原误差。识别表按完整波段，分数表按可用逐日预测，二者样本数不同。
反转收益    次开到第5收盘的股价变化，顶侧取负，底侧取正。负值意味着方向不利。只用于事件研究，窗口可能重叠，无成本、整手或资金占用模拟。
补测    集中度、实际年月划段、效率复核、十日复核和三次回调均为事后诊断。效率复核取每次2%提示含重新触发，未额外做5日冷却。三次回调的收益为次开到第10日收盘。
数据    固定20只股票有幸存和选样偏差。代码600018并入航运。沿用R25日线和分钟及R23指数。日线CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399。
分钟    牧原见data_notes.md。对照股neigezhu/china-a-share-1min-ohlcv版本ba589a11534825044fe5a6b84838f50ba8d8d188，至2026-08-06。指数取新浪。日线早期成交额含估算。
复算    安装requirements.txt，运行bash run.sh。已附图，重画用python chart.py，需Noto CJK字体。lock为方案和输入校验。check用于核对输出。未改ALR/AQL。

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

### plan.txt

````text
R28 只用量价。沿用R27以收盘反向5%确认波段，等价取最后极值日。确认当日转入新段，以此前极值为锚点，只用当时可知信息。背景锁定在锚点60日均线相对10日前方向。主场景为均线下降时向上波段找顶，均线上升时向下波段找底。所有波段均评价。未来真实极值E只作标签，E之前3日到之后3日且仍在该段为1，其他为0。只在段末已确认后可训练。
基础logit B含方向、背景、方向化1/5/20日收益、20日波动率、当前极值回吐、离极值天数、相对成交额。P01极值涨跌幅/累计相对额；P02与上次上行效率差仅上行；P03与上次下行效率差仅下行；P04本段到极值幅度/前段幅度；P05本段到极值日均相对额/前段；P06到极值时长/前段时长；P07突破前顶后收盘相对前顶位置；P08击穿前底后收盘相对前底位置；P09/P10最近3天5分钟冲过此前6根收盘高/低后6根内失守次数占可评估位置比，日内计算；P11本段至今与前段成交最密1%对数价格格方向化差，日线均价代理；P12段内个股相对沪深300方向化涨幅。未突破/未破底记0。
日线自2016-12-09，2019起滚动检验10因子组合。5分钟2020-09-01起，2023起主检验。每年初留一行业，20股四组每次用其余15只训练，完全排除牧原，牧原用非养殖15只。截止2025-08-29前完成的波段为历史，此后牧原已知案例。标准化限5，L2惩罚0.1N，固定无搜索。主检验分钟每个单项加B和全部加B，另日线组合及分钟全对同窗日线，共15项各做牧原、20股共30项。Brier损失改善，20股先按日期内股票等权，60交易日循环块5000次单侧，Holm全30项。
告警阈值为训练集各方向预测80分位，每次在同段冷却5个交易日。按完整段一对一匹配最早合格告警，重复单列不加命中。评价提前、当日、滞后、未中、误报。对照为跟踪极值回撤2%或反弹2%，严格创新后重启并同冷却。辅助看次开至第5收盘反向收益，顶部取负，不做空。信号非成交。禁止根据四个日期调参。自动检验截断不变。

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

## 完整计算式与实现

### audit.py

````python
from features import *
a=pd.read_csv('alerts.csv',dtype={'代码':str})
w=a.query("时期=='历史' and 口径=='分钟' and 样本=='20股' and 场景=='下行反弹顶'")
lst=[]
for key,v in w.groupby('模型'):
 for tag,q in [('全部',v),('去2024年9月',v[~v.日期.str.startswith('2024-09')])]:
  lst.append([key,tag,len(q),q.日期.nunique(),q.归类.eq('命中').mean(),q.反转收益.mean(),q.groupby('日期').反转收益.mean().mean(),q.反转收益.gt(0).mean()])
r=pd.DataFrame(lst,columns='模型 分组 提示 独立日期 精度 反转收益 日期等权 方向正确'.split());print(r.round(4));r.to_csv('集中度.csv',index=False)
x=pd.read_csv('panel.csv.gz',dtype={'code':str});x['sample']=np.where(x.code==T,'牧原','20股')
d=x[(x.code==T)&x.date.isin(['2026-09-10','2026-10-28','2026-11-19'])].copy()
d['priorEff']=d.P01+d.P02;d['chg']=d.P01/d.priorEff-1
d['ret10']=[(D[T].c*D[T].f).iat[i+10]/(D[T].o*D[T].f).iat[i+1]-1 for i in d.i]
print(d[['date','pull','P01','priorEff','chg','ret10']])
d[['date','origin','ext','pull','P01','priorEff','chg','ret10']+P[1:]].to_csv('三次回调.csv',index=False)
g=x[(x.rule==1)&x.end5.le(cut)&(x.side==1)].copy()
r=[]
for nm,v in g.groupby('sample'):
 for zone,z in [('全部',v),('逆势',v[v.trend<0]),('顺势',v[v.trend>0])]:
  for label,b in z.groupby(z.P02>0):
   r.append([nm,zone,'衰减' if label else '未衰减',len(b),b.ret5.mean(),(b.ret5<0).mean(),b.groupby('code').ret5.mean().mean()])
p=pd.DataFrame(r,columns='样本 背景 效率 次数 股价收益 下跌比例 股票等权'.split());print(p.round(4));p.to_csv('效率复核.csv',index=False)
# Case periods by realised trend dates independent of MA state
v=pd.read_csv('legs.csv',dtype={'代码':str})
v=v[(v.口径=='分钟')&(v.样本=='牧原')&(v.时期=='案例')]
v['区间']=np.select([(v.极值日>'2025-09-15')&(v.极值日<'2026-06-25')&(v.类型=='顶'),(v.极值日>'2026-06-25')&(v.类型=='底')],['下降中六个反弹顶','上升后三个回调底'],'其他')
v.to_csv('案例明细.csv',index=False)
print(v.groupby(['区间','模型']).agg({'命中':['sum','size'],'次数':'sum'}))
# historical prior and realised change overview
check=pd.read_csv('检验.csv')
n=['相对成交额推动效率','上涨效率衰减','下跌效率衰减','相邻幅度比','相邻日均相对额比','相邻持续天数比','破前顶后保持幅度','破前低后恢复幅度','五分钟冲高失败','五分钟下探失败','密集价区迁移','相对沪深300变化']
s=check[check.模型.isin(P)].pivot(index='模型',columns='样本',values='改善').sort_index()
s.insert(0,'因子',n);s['改善股数']=check[check.样本=='20股'].set_index('模型').loc[P,'正向家数'].values
s.to_csv('单因子.csv')
z=[]
for k,b in g.groupby('code'):
 prices=D[k];end=prices.index.get_loc(cut) if cut in prices.index else prices.index.searchsorted(cut)-1
 for row in b.itertuples():
  i=row.i
  if i+10>end:continue
  ret=(prices.c.iat[i+10]*prices.f.iat[i+10])/(prices.o.iat[i+1]*prices.f.iat[i+1])-1
  z.append([k,row.sample,row.P02>0,ret])
z=pd.DataFrame(z,columns=['代码','样本','衰减','收益'])
dx=z.groupby(['样本','衰减']).agg(次数=('收益','size'),均值=('收益','mean'),下跌率=('收益',lambda q:(q<0).mean()))
print(dx);dx.to_csv('十日复核.csv')
print(z.groupby(['代码','衰减']).收益.mean().unstack().diff(axis=1).iloc[:,-1].lt(0).sum())
sco=pd.read_csv('scores.csv.gz',dtype={'code':str})
# matched-control test main adverse timing by false closest alert; count windows on strict first signal
aa=pd.read_csv('alerts.csv',dtype={'代码':str});first=aa.sort_values('日期').drop_duplicates(['口径','代码','可观察日','模型'])
print(first.query("口径=='分钟' and 样本=='牧原' and 时期=='案例'").groupby('模型').归类.value_counts())
v=aa.query("口径=='分钟' and 样本=='牧原' and 时期=='案例'").sort_values(['极值日','模型','日期'])
v.to_csv('案例提示.csv',index=False)

````

### book.py

````python
import pandas as pd,xlsxwriter as xl
b=xl.Workbook('Muyuan_R28.xlsx');h=b.add_format(dict(bg_color='#153A51',font_color='white',bold=True,valign='vcenter'))
pct=b.add_format({'num_format':'0.000%;[Red]-0.000%;0.000%'});num=b.add_format({'num_format':'0.00000'});integer=b.add_format({'num_format':'0'})
s=b.add_worksheet('导读');s.set_column(0,0,129);s.hide_gridlines(2)
for i,line in enumerate(open('README28.txt')):
 s.set_row(i,36);s.write(i,0,line.strip(),h if not i else b.add_format(dict(text_wrap=True,valign='vcenter',bg_color=['#EBF6F6','#F6FAFD'][i%2])))
s.insert_image(19,0,'Muyuan_R28.png',{'x_scale':.67,'y_scale':.67})
for name in '案例 案例提示 三次回调 单因子 dict 识别 检验 集中度 效率复核 十日复核 逐股 案例明细'.split():
 d=pd.read_csv(name+'.csv',dtype={'代码':str}).rename(columns={'date':'信号日','origin':'波段起点','ext':'极值日','pull':'回落','priorEff':'前涨段效率','chg':'效率变化','ret10':'后10日'})
 if '代码' in d:d['代码']=d.代码.str.zfill(6)
 s=b.add_worksheet('因子定义' if name=='dict' else name);s.freeze_panes(1,2);s.autofilter(0,0,len(d),len(d.columns)-1);s.set_row(0,26);s.hide_gridlines(2)
 for j,k in enumerate(d):
  s.write(0,j,k,h);s.set_column(j,j,[12,79,55][j] if name=='dict' else 16)
  fmt=None
  if d[k].dtype.kind=='f':
   fmt=num if k in '原收盘 p Holm 新误差 原误差 P04 P05 P06'.split() else integer if k in 'B D F 规则 最近偏移 偏移'.split() else pct
  s.write_column(1,j,d[k].astype(object).where(d[k].notna(),None).tolist(),fmt)
  if k in ['改善','20股','牧原','效率变化']:
   s.conditional_format(1,j,len(d),j,{'type':'3_color_scale','min_color':'#F4B9AE','mid_color':'#FFFFFF','mid_type':'num','mid_value':0,'max_color':'#6DCEBB'})
b.close()

````

### chart.py

````python
import pandas as pd,numpy as np,matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
a=pd.read_csv('案例提示.csv');j=pd.read_csv('案例.csv')
d=pd.read_csv('assets.csv.gz',dtype={'code':str});d=d[d.code=='002714'].set_index('dt');d['c']=d.c*d.f/d.f.iloc[-1]
fig=plt.figure(figsize=(14,9),facecolor='white')
ink='#163149';gray='#48667A';teal='#008573';red='#BF4834';gold='#D28A22'
fig.text(.055,.937,'牧原股份    /    哪些波段能在拐点附近识别？',fontsize=22,color=ink,weight='bold')
fig.text(.055,.887,'灰点为事后确认的收盘极值。三角形按信号日期标在曲线上下，最早下一交易日开盘可行动。',fontsize=12,color=gray)
for z,(s,e,title) in enumerate([('2025-08-20','2026-06-25','下降阶段   ·   含 2025 年 8 月的前置信号'),('2026-06-25','2026-12-10','反弹与回调   ·   2026 年 6 月至 12 月')]):
 ax=fig.add_axes([.06,.55-.395*z,.9,.265]);g=d.loc[s:e];ax.plot(range(len(g)),g.c,color='#365570',lw=1.6)
 ticks=[i for i,k in enumerate(g.index) if i==0 or k[:7]!=g.index[i-1][:7]]
 ticks=ticks[1:]
 ax.set_xticks(ticks,[g.index[i][:7] for i in ticks]);ax.set_xlim(-3,len(g)+2)
 ax.set_ylim(g.c.min()-4.1,g.c.max()+6.7)
 for _,w in j[j.极值日.between(s,e)].iterrows():
  xx=g.index.get_loc(w.极值日);yy=g.c.iloc[xx];b=w.类型=='顶'
  ax.scatter(xx,yy,s=28,c='#758291',zorder=4)
  if w.极值日 not in ['2025-11-21','2025-12-11','2026-04-27']:
   ax.annotate(w.极值日[5:].replace('-','/'),(xx,yy),xytext=(0,24 if b else -26),textcoords='offset points',ha='center',color=ink,fontsize=9)
 for model,dy in [('规则',.65),('F',1.85)]:
  for _,w in a[(a.模型==model)&a.日期.between(s,e)].iterrows():
   xx=g.index.get_loc(w.日期);b=w.类型=='顶'
   ax.scatter(xx,g.c.iloc[xx]+(1 if b else -1)*dy*(1.55 if not z else 1),marker='v' if b else '^',s=42 if model=='规则' else 75,color=(teal if w.归类=='命中' else red) if model=='F' else gold,zorder=5)
 ax.set_title(title,loc='left',color=ink,fontsize=12)
 ax.spines[:].set_visible(False);ax.grid(axis='y',color='#e0e8ee');ax.tick_params(colors=gray,length=0,labelsize=9)
for x,col,label in [(.06,gold,'2% 反向提示'),(.26,teal,'完整模型 · 前后 3 日内'),(.51,red,'完整模型 · 窗外')]:
 fig.text(x,.068,'▲',color=col,fontsize=13);fig.text(x+.024,.068,label,fontsize=11,color=gray)
fig.text(.72,.068,'向下为顶，向上为底    /    复权价（元）',fontsize=10,color=gray)
fig.savefig('Muyuan_R28.png',dpi=150);fig.savefig('preview.png',dpi=70)

````

### evaluate.py

````python
from features import *
x=pd.read_csv('scores.csv.gz',dtype={'code':str}).sort_values(['freq','code','date'])
assert len(x)==len(x.drop_duplicates(['freq','code','date']))
tests=[];stock=[]
def boot(delta):
 n=len(delta);c=np.r_[0,np.cumsum(np.r_[delta,delta[:60]])]
 idx=np.random.default_rng(28).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-np.arange(idx.shape[1])*60)
 return (c[idx+lens]-c[idx]).sum(1)/n
labels={T:'牧原'}
x['sample']=np.where(x.code==T,'牧原','20股')
x['scene']=np.where(x.side==1,np.where(x.trend<0,'下行反弹顶','顺势顶'),np.where(x.trend>0,'上行回调底','顺势底'))
x['period']=np.select([x.confirm.le(cut),x.turn.gt(cut)&x.confirm.notna()],['历史','案例'],'跨界或未决')
for (freq,samp),v in x[x.period=='历史'].groupby(['freq','sample']):
 for m,r in ([('D','B')] if freq=='日线' else [(k,'B') for k in P+['F']]+[('F','D')]):
  loss=pd.DataFrame({'ref':(v[r]-v.y)**2,'new':(v[m]-v.y)**2,'date':v.date,'code':v.code})
  ss=loss.groupby('code')[['ref','new']].mean()
  for k,z in ss.iterrows():stock.append([samp,k,U.loc[k,1],U.loc[k,2],freq,m,r,1-z.new/z.ref])
  g=loss.groupby('date')[['ref','new']].mean()
  delta=(g.ref-g.new).values/g.ref.mean();b=boot(delta);a=delta.mean()
  tests.append([freq,samp,m,r,len(v),len(g),g.ref.mean(),g.new.mean(),a,(ss.new<ss.ref).sum(),*np.quantile(b,[.025,.975]),(1+sum(b-a>=a))/5001])
s=pd.DataFrame(tests,columns='口径 样本 模型 对照 行日数 日期数 原误差 新误差 改善 正向家数 下界 上界 p'.split()).sort_values('p')
assert len(s)==30
s['Holm']=(s.p*np.arange(30,0,-1)).cummax().clip(upper=1);s.to_csv('检验.csv',index=False)
print(s.round(5).to_string(index=False));pd.DataFrame(stock,columns='样本 代码 名称 行业 口径 模型 对照 改善'.split()).to_csv('逐股.csv',index=False)
legs=[];al=[]
for (freq,code,born),w in x.groupby(['freq','code','born']):
 v=w.iloc[0]
 if v.period=='跨界或未决' or born!=v.date:continue
 for m in ['规则','B','D']+(['F'] if freq=='分钟' else []):
  hit=w[w.rule==1] if m=='规则' else w[w[m]>=w[m+'_q']]
  prefix=[freq,v['sample'],v.period,code,v['name'],v.scene,'顶' if v.side==1 else '底',v.origin,born,v.turn,v.turnpx,v.confirm,m]
  last=-999;flag=None;count=0;extra=0;near=[]
  for row in hit.itertuples():
   if row.i-last<=5:continue
   last=row.i;count+=1
   if row.y==1 and flag is None:
    flag=row;typ='命中'
   elif row.y==1:typ='重复';extra+=1
   else:typ='窗外'
   ret=row.ret5 if row.end5 and (row.period=='案例' or str(row.end5)<=cut) else np.nan
   al.append(prefix+[row.date,row.lag,row.next,typ,ret,-row.side*ret])
   near.append(row)
  closest=min(near,key=lambda e:abs(e.lag)) if near else None
  legs.append(prefix+[count,extra,int(flag is not None),flag.date if flag else '',flag.lag if flag else np.nan,flag.next if flag else '',closest.date if closest else '',closest.lag if closest else np.nan])
cols='口径 样本 时期 代码 名称 场景 类型 起点 可观察日 极值日 原收盘 确认日 模型 '
l=pd.DataFrame(legs,columns=(cols+'次数 重复 命中 信号日 偏移 下一开盘 最近信号 最近偏移').split())
a=pd.DataFrame(al,columns=(cols+'日期 偏移 下一开盘 归类 股价收益 反转收益').split())
l.to_csv('legs.csv',index=False);a.to_csv('alerts.csv',index=False)
sheets=[]
for by in ['合计','类型','场景']:
 fields=['口径','样本','时期','模型',by]
 l['合计']=a['合计']='全部'
 y=l.groupby(fields).agg(拐点=('次数','size'),提示=('次数','sum'),命中=('命中','sum'),提前=('偏移',lambda q:(q<0).sum()),当日=('偏移',lambda q:(q==0).sum()),滞后=('偏移',lambda q:(q>0).sum()),重复=('重复','sum'))
 b=a.groupby(fields).agg(反转收益=('反转收益','mean'),有效回报数=('反转收益','count'),方向正确=('反转收益',lambda q:q.dropna().gt(0).mean()))
 y['未中']=y.拐点-y.命中;y['窗外']=y.提示-y.命中-y.重复;y['覆盖']=y.命中/y.拐点;y['精度']=y.命中/y.提示
 sheets.append(y.join(b).reset_index().rename(columns={by:'分组'}))
t=pd.concat(sheets);t.to_csv('识别.csv',index=False)
print(t[(t.分组.isin(['全部','下行反弹顶','上行回调底']))&(t.口径=='分钟')&((t.样本=='牧原')|(t.时期=='历史'))].round(4).to_string(index=False))
v=l[(l.样本=='牧原')&(l.时期=='案例')&(l.口径=='分钟')]
j=v.pivot(index=['极值日','类型','场景','原收盘','确认日'],columns='模型',values='偏移').reset_index()
j=j.merge(v[v.模型=='F'][['极值日','次数','信号日','下一开盘','最近信号','最近偏移']],on='极值日')
print(j.to_string(index=False));j.to_csv('案例.csv',index=False)

````

### features.py

````python
import numpy as np,pandas as pd,hashlib
from numpy.lib.stride_tricks import sliding_window_view
for line in open('lock'):
 h,k=line.strip().split();assert hashlib.sha256(open(k,'rb').read()).hexdigest()==h
T='002714';cut='2025-08-29';U=pd.read_csv('universe.csv',header=None,dtype=str).set_index(0);U[2]=U[2].replace('港口','航运');U.loc[T]=['牧原股份','养殖']
M=pd.read_csv('shsz.csv',index_col=0).sh000300
D={k:w.set_index('dt').sort_index() for k,w in pd.read_csv('assets.csv.gz',dtype={'code':str}).groupby('code')}
B='side trend r1 r5 r20 vol pull age amount'.split()
P=['P%02d'%j for j in range(1,13)];L=[x for x in P if x not in ['P09','P10']]
def panel(k,stop='2026-12-10'):
 d=D[k].loc[:stop];t=d.index;c=(d.c*d.f).values;o=(d.o*d.f).values;px=d.c.values;n=len(t)
 market=M.reindex(t).values;am=d.amount.values;rel=(d.amount/d.amount.shift().rolling(20).mean()).fillna(1).values
 trend=np.sign((d.c*d.f).rolling(60).mean().diff(10)).values
 vol=(d.c*d.f).pct_change().rolling(20).std().values
 unit=np.log(1.01);bins=np.floor(np.log(((d.h+d.l+d.c+d.o)*d.f/4).values)/unit).astype(int)
 z=np.load(k+'.npz');sel=z['dt']<=stop;cc=z['c'][sel]
 assert cc.shape[1]==48 and (np.diff(t.get_indexer(z['dt'][sel]))==1).all()
 def fail(b):
  win=sliding_window_view(cc*b,13,axis=1);ref=win[:,:,:6].max(2)
  y=((win[:,:,6]>ref)&(win[:,:,7:].min(2)<ref)).mean(1)
  return pd.Series(y,index=z['dt'][sel]).rolling(3).mean().reindex(t).values
 up,dn=fail(1),fail(-1)
 def poc(i,j):
  r=bins[i+1:j+1];return np.bincount(r-r.min(),weights=am[i+1:j+1]).argmax()+r.min()
 hi=lo=0;b=0;last={};done=[];leg=[];out=[]
 for i,x in enumerate(c):
  if b==0:
   if x>=c[hi]:hi=i
   if x<=c[lo]:lo=i
   if x/c[lo]>=1.05:b=1;a=lo
   elif x/c[hi]<=.95:b=-1;a=hi
   else:continue
   e=i;born=i;armed=True
  if b*(x-c[e])>0:armed=True
  if b*(x-c[e])>=0:e=i
  if b*(1-x/c[e])>=.05:
   for row in leg:row.update(turn=t[e],turnpx=px[e],confirm=t[i],lag=row['i']-e,y=int(abs(row['i']-e)<=3))
   out.extend(leg);leg=[];last[b]=e;done.append((a,e))
   b=-b;a=e;e=i;born=i;armed=True
  pull=b*(1-x/c[e]);flag=armed and pull>=.02
  if flag:armed=False
  if len(done)<2 or not np.isfinite(trend[a]) or t[i]<'2016-12-09':continue
  j,h=done[-1];j2,h2=done[-2];assert a==h and j==h2 and a<e<=i
  span=e-a;size=abs(c[e]/c[a]-1);v=rel[a+1:e+1];eff=size/v.sum()
  oldeff=abs(c[h2]/c[j2]-1)/rel[j2+1:h2+1].sum()
  X=[eff,oldeff-eff if b==1 else 0,oldeff-eff if b==-1 else 0,size/abs(c[h]/c[j]-1),v.mean()/rel[j+1:h+1].mean(),span/(h-j),x/c[j]-1 if b==1 and c[e]>c[j] else 0,x/c[j]-1 if b==-1 and c[e]<c[j] else 0,up[i],dn[i],b*(poc(a,i)-poc(j,h))*unit,b*(x/c[a]-market[i]/market[a])]
  data=dict(code=k,name=U.loc[k,1],sector=U.loc[k,2],date=t[i],i=i,born=t[born],origin=t[a],ext=t[e],close=px[i],side=b,trend=trend[a],r1=b*(x/c[i-1]-1),r5=b*(x/c[i-5]-1),r20=b*(x/c[i-20]-1),vol=vol[i],pull=pull,age=i-e,amount=rel[i],rule=int(flag))
  data.update(dict(zip(P,X)))
  data.update(next=t[i+1] if i+1<n else None,ret5=c[i+5]/o[i+1]-1 if i+5<n else np.nan,end5=t[i+5] if i+5<n else None)
  leg.append(data)
 return pd.DataFrame(out+leg)
if __name__=='__main__':
 frames=[]
 for k in D:
  p=panel(k);frames.append(p)
  if k==T:
   for t in ['2021-01-11','2025-09-12','2026-09-04','2026-10-28','2026-11-16']:
    v=panel(k,t);keys=['date','born','ext','rule']+B+P
    pd.testing.assert_frame_equal(v[keys],p.loc[:len(v)-1,keys])
 allrows=pd.concat(frames,ignore_index=True)
 print(allrows.groupby('code').size());allrows.to_csv('panel.csv.gz',index=False)

````

### fit.py

````python
from features import *
from sklearn.linear_model import LogisticRegression
x=pd.read_csv('panel.csv.gz',dtype={'code':str});out=[]
for freq,since,first,features in [('日线','2016-12-09',2019,L),('分钟','2020-09-01',2023,P)]:
 w=x[x.date>=since].dropna(subset=B+features)
 for yr in range(first,2027):
  train=w[(w.code!=T)&(w.confirm<str(yr))]
  for sector,test in w[w.date.str.startswith(str(yr))].groupby('sector'):
   tr=train[train.sector!=sector]
   assert tr.code.nunique()==15 and tr.confirm.max()<test.date.min() and not set(test.code)&set(tr.code)
   cols=B+features;mu=tr[cols].mean();sd=tr[cols].std().replace(0,1)
   norm=lambda f:((f[cols]-mu)/sd).clip(-5,5).values
   A=norm(tr);Z=norm(test);y=tr.y.values
   v=test[['date','i','code','name','sector','side','trend','born','origin','ext','close','turn','turnpx','confirm','lag','y','rule','next','end5','ret5']].copy();v['freq']=freq
   groups={'B':B,'D':B+L}
   if freq=='分钟':groups.update({p:B+[p] for p in P});groups['F']=B+P
   for name,sel in groups.items():
    jj=[cols.index(p) for p in sel];a=A[:,jj]
    model=LogisticRegression(C=10/len(y),tol=1e-8,max_iter=300).fit(a,y)
    v[name]=model.predict_proba(Z[:,jj])[:,1]
    if name in ['B','D','F']:
     prob=model.predict_proba(a)[:,1]
     v[name+'_q']=test.side.map({b:np.quantile(prob[tr.side.values==b],.8) for b in [-1,1]})
   out.append(v)
 print(freq,flush=True)
pd.concat(out,ignore_index=True).to_csv('scores.csv.gz',index=False)

````

### run.sh

````text
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for task in features fit evaluate audit book; do python "$task.py"; done
sha256sum -c check

````
