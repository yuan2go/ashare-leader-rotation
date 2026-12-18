# R04 · 动态持有和利润保护

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

检查7月底建仓后连续持有是否能接住多波行情。分段重置会绕开前一笔造成的持仓冲突。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 七月末 · 33行 × 8列

```text

场景 | 模型 | 期末 | 收益 | 最大回撤 | 平均仓位 | 交易 | 余股

2026-07-31 | H | 456634.99 | 0.1415874749999999 | -0.0955439906672139 | 0.995287453049598 | 1 | 10200

2026-07-31 | F | 447998.5667 | 0.11999641675 | -0.1226004389998209 | 0.8277005768046016 | 5 | 10000

2026-07-31 | B | 452301.72445 | 0.130754311125 | -0.108797085863891 | 0.909437619314725 | 5 | 10100

2026-07-31 | D | 400928.2896499999 | 0.0023207241249998 | -0.1037564816485909 | 0.7678030838692288 | 16 | 4500

2026-07-31 | F5 | 437993.7065999999 | 0.0949842664999998 | -0.1006747611783348 | 0.9853358520416072 | 3 | 9800

2026-07-31 | B5 | 447314.3483 | 0.1182858707499998 | -0.0945147983661028 | 0.990422371458219 | 3 | 10000

2026-07-31 | D5 | 384966.2316 | -0.037584421 | -0.1093317668783374 | 0.8125679840836001 | 18 | 4400

```

### 走势 · 90行 × 8列

```text

日期 | H | B | F | D | B5 | F5 | D5

2026-07-31 | 402472.99 | 402472.99 | 402472.99 | 402472.99 | 402472.99 | 402472.99 | 402472.99

2026-08-03 | 399106.99 | 399106.99 | 399106.99 | 399106.99 | 399106.99 | 399106.99 | 399106.99

2026-08-04 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001 | 389824.9900000001

2026-08-05 | 393292.99 | 393292.99 | 393292.99 | 389438.6242 | 393292.99 | 393292.99 | 389438.6242

2026-08-06 | 393394.99 | 393394.99 | 393394.99 | 389489.6242 | 393394.99 | 393394.99 | 389489.6242

2026-08-07 | 394414.99 | 394414.99 | 394414.99 | 389999.6242 | 394414.99 | 394414.99 | 389999.6242

2026-08-10 | 412468.99 | 412468.99 | 412468.99 | 399026.6242 | 412468.99 | 412468.99 | 399026.6242

```

### 三涨两跌 · 36行 × 10列

```text

场景 | 模型 | 开始 | 结束 | 股价 | 账户 | 捕获 | 平均仓位 | 起股 | 末股

2026-07-31 | H | 08-04 | 09-04 | 0.1564965807469751 | 0.1556852473721603 | 0.9948156479142088 | 0.9950655386614832 | 10200 | 10200

2026-07-31 | H | 09-04 | 10-15 | -0.0959745280873322 | -0.0955439906672139 | 0.9955140449377728 | 0.99530145881323 | 10200 | 10200

2026-07-31 | H | 10-15 | 11-16 | 0.1647798742138362 | 0.1639625927725554 | 0.9950401622456624 | 0.995341160648059 | 10200 | 10200

2026-07-31 | H | 11-16 | 11-30 | -0.0881209503239739 | -0.0877454523319604 | 0.995738834061219 | 0.995593875977975 | 10200 | 10200

2026-07-31 | H | 11-30 | 12-10 | 0.055660824253908 | 0.0554008310217104 | 0.9953289726538797 | 0.99540114101914 | 10200 | 10200

2026-07-31 | F | 08-04 | 09-04 | 0.1564965807469751 | 0.1556852473721603 | 0.9948156479142088 | 0.9950655386614832 | 10200 | 10200

2026-07-31 | F | 09-04 | 10-15 | -0.0959745280873322 | -0.1226004389998209 | 1.277426849009984 | 0.6059567826919354 | 10200 | 9900

```

### 底仓交易 · 9行 × 10列

```text

成交日 | 触发 | 开盘 | 变动 | 股数 | 现金 | 费用 | 目标 | 场景 | 模型

2026-07-31 | 起始 | 39 | 10200 | 10200 | 2020.989999999991 | 179.01 | 1 | 2026-07-31 | B

2026-09-17 | 利润保护 | 41 | -5100 | 5100 | 210922.345 | 198.645 | 0.5 | 2026-07-31 | B

```

### 接回统计 · 82行 × 6列

```text

场景 | 模型 | 加仓方式 | 次数 | 高价次数 | 中位溢价

2026-07-27 | B | 回调接回 | 1 | 0 | -0.012629161882893

2026-07-27 | B | 突破接回 | 1 | 1 | 0.0295121951219514

```

### 方法 · 15行 × 1列

```text

回放口径与复现

牧原股份 002714 ｜ 40万元独立模拟 ｜ 历史探索，不作为实盘信号

复现时在解压目录安装 requirements.txt，先运行 python replay.py，再运行 python report.py。前者输出九份CSV，后者生成工作簿。feature.py 从第三轮裁出，保留协议和数据哈希验证。独立于 ALR 和 AQL。

H 全程持股；F 在满仓和空仓之间切换；B 全仓起步，触发后以当时权益50%为目标，底仓随后自然漂移；D 为0/50/100%动态。5表示增加五分钟条件，成交仍为次开。停牌日跳过。先按条件判断持有或保护，再择机接回。

十年为2016-12-19至2026-12-17，日线2428个有效交易日；同期为2020-09-01至2026-12-10的1521日。7月底各场景独立至12月10日，延长为7月31日至12月17日仅日线。连续带仓按7月31日收盘起算，十年及同期各自止于原终点，不重置。

日线取 MuyuanReplay.zip 中 data.csv。最后5日来自 https://cn.investing.com/equities/muyuan-foodstuff-a-historical-data 。分钟取 Muyuan5m.zip，来源及早期高低价差异见 input/data_notes.md。未用日线极值回填分钟。无机构账户标识。

分钟版用5分钟开收方向及相对同槽前20日中位量，截于0.1至10。上涨后回吐、下跌后修复为同一连续竞价时段内随后15分钟反向收益的相对量加权均值。仅收盘后使用，最近5日与此前5日比较。按复权价计算信号，逐日保护线除以当日因子展示。

次日开盘交易，40万元现金起步，买入按100股，零股清仓，单侧滑点2bp，佣金2.5bp最低5元，卖印花税2023-08-28起5bp此前10bp。双费只倍增佣金和滑点。同向估算开盘10%限价拒单后顺延，未建模排队及额外冲击。现金不计息，税前股息除权日入账，不扣过户费与股息税。净值按收盘盯市，不扣期末平仓费。

分段为首尾收盘，平均仓位取首日到末日前一日收盘。下跌段捕获大于100%表示账户跌得更多。成交表含状态切换，交易次数只计股数变化。减后加仓只匹配其后第一次增加股数，未加回剔除，买回溢价按复权开盘计算，不含费用。动态多次减仓可匹配同一笔加仓。

统计检验只到2025年底，固定日收益差的时间块重抽，非独立样本外。去掉保护保留长期趋势退出。对照均不用于选参。已知截图只作诊断。均属新持仓规则实验，不是上一轮Ridge入场的收益延伸。

牧原股份｜持续持有与接回｜第四轮｜历史探索，已看过案例。首算前写定，不寻优。

共同起点40万元满仓，持有基准H不变。收盘决定，次日开盘成交。日线2016-12-19起至2026-12-17。五分钟和日线同期自2020-09-01起至2026-12-10，预热期无分钟确认。2026-07-27至31五个开盘各自重启，主展示31日。分钟截止后不填数据。另报连续带仓。

收盘价相对复权入场价上涨2倍ATR20后激活保护，按持仓最高收盘减2.5倍ATR20，止盈线只升不降。ATR为20日平均真实波幅。无固定天数。另有趋势破坏：收盘低于MA60且MA20低于MA60。触发则保护；分钟版另在已激活且收盘跌破MA5、5日上涨后回吐大于0且上涨量份额较前5日降低时保护。

保护时全进全出F清仓、底仓B留50%、动态D趋势破坏时清仓否则留50%，保护期若趋势破坏D再清。仓位按切换时资金定，底仓随市值漂移。接回：突破此前10日最高收盘，或曾较保护卖价跌至少1ATR后站上MA5且日涨。分钟版另允许同样回落后当日上涨且5日下跌后修复为正、下跌冲击较前5日减弱。趋势破坏期禁接回。D接回仅至50%或在收盘高于MA20且MA20上行时至100%。已持有且无保护时D仅在跌破MA20且MA20下行减半，相反补足。重接后重置保护。

固定对照：关利润保护、只用突破接回、关趋势与保护只持有H；另报2与3倍ATR及双倍佣金滑点，不据此选参。三种日线相对H及分钟相对同模式日线，2025年底前每日净收益差，60日循环块5000次，双侧Holm六项。截图区间只诊断，按8/4至9/4、9/4至10/15、10/15至11/16、11/16至11/30、11/30至12/10收盘切段。上涨收益捕获率=账户段收益/标的段收益，另报平均隔夜股票权重。每段至少80%上涨收益作为接住的描述线。

```

### 总览 · 51行 × 8列

```text

场景 | 模型 | 期末 | 收益 | 最大回撤 | 平均仓位 | 交易 | 余股

十年 | H | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 1 | 69401

十年 | F | 1735353.11055 | 3.338382776375001 | -0.5412320535741022 | 0.5056290899776289 | 135 | 40100

```

### 分段 · 176行 × 10列

```text

场景 | 模型 | 开始 | 结束 | 股价 | 账户 | 捕获 | 平均仓位 | 起股 | 末股

2026-07-27 | H | 08-04 | 09-04 | 0.1564965807469751 | 0.1558915887137317 | 0.9961341517472416 | 0.9963207196063693 | 10300 | 10300

2026-07-27 | H | 09-04 | 10-15 | -0.0959745280873322 | -0.0956535438658546 | 0.9966555269624724 | 0.996496842449588 | 10300 | 10300

```

### 成交 · 1329行 × 10列

```text

成交日 | 触发 | 开盘 | 变动 | 股数 | 现金 | 费用 | 目标 | 场景 | 模型

2016-12-19 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611 | 1 | 十年 | H

2016-12-19 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611 | 1 | 十年 | F

```

### 减后加仓 · 640行 × 9列

```text

场景 | 模型 | 减仓日 | 原因 | 卖价 | 加仓日 | 加仓方式 | 买价 | 买回溢价

十年 | F | 2016-12-20 | 趋势破坏 | 24.5 | 2017-02-14 | 突破接回 | 24.45 | -0.0020408163265306

十年 | F | 2017-02-16 | 趋势破坏 | 24.01 | 2017-02-21 | 突破接回 | 25.22 | 0.0503956684714701

```

### 连续带仓 · 12行 × 7列

```text

场景 | 模型 | 期末 | 收益 | 最大回撤 | 平均仓位 | 初始仓位

十年 | H | 3372811.6349845 | 0.0884680427810844 | -0.0854962482675241 | 0.8861806320056894 | 0.87930515432541

十年 | F | 1735353.11055 | 0.0796470841453591 | -0.1230474997126642 | 0.8398405783005938 | 0.9990047676600016

```

### 拆分压力 · 91行 × 7列

```text

场景 | 模型 | 情形 | 期末 | 收益 | 最大回撤 | 平均仓位

十年 | F | 标准 | 1735353.11055 | 3.338382776375001 | -0.5412320535741022 | 0.5056290899776289

十年 | F | 关保护 | 1989851.580920001 | 3.974628952300003 | -0.5036922220036092 | 0.6119138500711652

```

### 检验 · 7行 × 9列

```text

场景 | 模型 | 对照 | 天数 | 日差bp | 下界bp | 上界bp | p | Holm

十年 | D | H | 2196 | -4.101339392661855 | -9.126074822393974 | 1.3851627779651 | 0.1255748850229954 | 0.7534493101379725

十年 | F | H | 2196 | -4.142460714208243 | -9.68287576885829 | 1.874115645694128 | 0.1551689662067586 | 0.7758448310337933

```

### 逐年 · 94行 × 7列

```text

场景 | 模型 | 年份 | 期末 | 收益 | 最大回撤 | 平均仓位

十年 | H | 2016 | 378598.7389 | -0.05350315275 | -0.07375315275 | 0.9961954169039368

十年 | H | 2017 | 868988.9389 | 1.295276897711822 | -0.1899111111760284 | 0.9886715989616932

```

### 逐日 · 23921行 × 11列

```text

日期 | 权益 | 股数 | 现金 | 仓位 | 保护线 | 动作 | 收盘信号 | 保护中 | 场景 | 模型

2016-12-19 | 398362.7389 | 16200 | 1462.738899999997 | 0.9963281231973676 |  | 起始 |  | False | 十年 | H

2016-12-20 | 388642.7389 | 16200 | 1462.738899999997 | 0.9962362891324302 |  |  |  | False | 十年 | H

```

## 来源与复核

原研究包 `Muyuan_Waves.zip` SHA256 `bd05855d981fa044979bc57b87102254535e8024eb9eac974fde399aa9c23ba4`

原表 `Muyuan_Waves.xlsx` SHA256 `8be792e7ac4d665ab15d721051e4697bc21b1712a733430e9752fb1380de9df3`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.txt

````text
牧原股份 002714 ｜ 40万元独立模拟 ｜ 历史探索，不作为实盘信号
复现时在解压目录安装 requirements.txt，先运行 python replay.py，再运行 python report.py。前者输出九份CSV，后者生成工作簿。feature.py 从第三轮裁出，保留协议和数据哈希验证。独立于 ALR 和 AQL。
H 全程持股；F 在满仓和空仓之间切换；B 全仓起步，触发后以当时权益50%为目标，底仓随后自然漂移；D 为0/50/100%动态。5表示增加五分钟条件，成交仍为次开。停牌日跳过。先按条件判断持有或保护，再择机接回。
十年为2016-12-19至2026-12-17，日线2428个有效交易日；同期为2020-09-01至2026-12-10的1521日。7月底各场景独立至12月10日，延长为7月31日至12月17日仅日线。连续带仓按7月31日收盘起算，十年及同期各自止于原终点，不重置。
日线取 MuyuanReplay.zip 中 data.csv。最后5日来自 https://cn.investing.com/equities/muyuan-foodstuff-a-historical-data 。分钟取 Muyuan5m.zip，来源及早期高低价差异见 input/data_notes.md。未用日线极值回填分钟。无机构账户标识。
分钟版用5分钟开收方向及相对同槽前20日中位量，截于0.1至10。上涨后回吐、下跌后修复为同一连续竞价时段内随后15分钟反向收益的相对量加权均值。仅收盘后使用，最近5日与此前5日比较。按复权价计算信号，逐日保护线除以当日因子展示。
次日开盘交易，40万元现金起步，买入按100股，零股清仓，单侧滑点2bp，佣金2.5bp最低5元，卖印花税2023-08-28起5bp此前10bp。双费只倍增佣金和滑点。同向估算开盘10%限价拒单后顺延，未建模排队及额外冲击。现金不计息，税前股息除权日入账，不扣过户费与股息税。净值按收盘盯市，不扣期末平仓费。
分段为首尾收盘，平均仓位取首日到末日前一日收盘。下跌段捕获大于100%表示账户跌得更多。成交表含状态切换，交易次数只计股数变化。减后加仓只匹配其后第一次增加股数，未加回剔除，买回溢价按复权开盘计算，不含费用。动态多次减仓可匹配同一笔加仓。
统计检验只到2025年底，固定日收益差的时间块重抽，非独立样本外。去掉保护保留长期趋势退出。对照均不用于选参。已知截图只作诊断。均属新持仓规则实验，不是上一轮Ridge入场的收益延伸。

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

## 完整计算式与实现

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

### replay.py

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
cases=[('十年',long,last),('同期',short,end)]+[(day,day,end) for day in D[(D>='2026-07-27')&(D<=jul)]]+[('延长',jul,last)]
stats=[];hist={};orders=[];waves=[];annual=[];stress=[];ret={};months=[]
legs=['08-04','09-04','10-15','11-16','11-30','12-10']
for case,start,stop in cases:
 for model in ['H','F','B','D']+([] if case in ['十年','延长'] else ['F5','B5','D5']):
  m=model[0];mi=len(model)>1
  p,tr=replay(start,stop,m,mi)
  stats.append([case,model,*perf(p),tr.变动.ne(0).sum(),p.股数.iloc[-1]])
  hist[case,model]=p;orders.append(tr.assign(场景=case,模型=model))
  if case in ['十年','同期']:
   r=p.权益/p.权益.shift().fillna(400000)-1;ret[case,model]=r.loc[:'2025-12-31'].values
   for yr,sub in p.groupby(p.index.str[:4]):
    pos=p.index.get_loc(sub.index[0]);annual.append([case,model,yr,*perf(sub,p.权益.iloc[pos-1] if pos else 400000)])
   sub=p.loc[jul:];months.append([case,model,*perf(sub,sub.权益.iloc[0]),sub.仓位.iloc[0]])
  if case in ['十年','同期',jul] and m!='H':
   for nm,args in [('标准',{}),('关保护',dict(protect=False)),('只突破',dict(dip=False)),('2ATR',dict(k=2)),('3ATR',dict(k=3)),('双费',dict(cost=2))]:
    u,_=replay(start,stop,m,mi,**args);stress.append([case,model,nm,*perf(u)])
  if start.startswith('2026') and case!='延长':
   for a,b1 in zip(legs,legs[1:]):
    s='2026-'+a;e='2026-'+b1;part=p.loc[s:e];stock=C[e]/C[s]-1;acc=part.权益.iloc[-1]/part.权益.iloc[0]-1
    waves.append([case,model,a,b1,stock,acc,acc/stock,part.仓位.iloc[:-1].mean(),part.股数.iloc[0],part.股数.iloc[-1]])
stats=frame(stats,'场景 模型 期末 收益 最大回撤 平均仓位 交易 余股')
wave=frame(waves,'场景 模型 开始 结束 股价 账户 捕获 平均仓位 起股 末股')
stress=frame(stress,'场景 模型 情形 期末 收益 最大回撤 平均仓位')
carry=frame(months,'场景 模型 期末 收益 最大回撤 平均仓位 初始仓位')
orders=pd.concat(orders,ignore_index=True)
print(stats[stats.场景.isin(['十年','同期',jul,'延长'])].round(4).to_string(index=False))
print(wave.query('场景==@jul').pivot(index='模型',columns='开始',values='捕获').round(3))
print(orders.query('场景==@jul and 模型 in ["F5","D5","B5"]').to_string(index=False))
print(carry.round(4))
rng=np.random.default_rng(718);tests=[]
for case,models in [('十年',['F','B','D']),('同期',['F5','B5','D5'])]:
 n=len(ret[case,'H']);a=((rng.integers(n,size=(5000,int(np.ceil(n/60)),1))+np.arange(60))%n).reshape(5000,-1)[:,:n]
 for m in models:
  ctrl='H' if case=='十年' else m[0]
  z=10000*(ret[case,m]-ret[case,ctrl]);bs=z[a].mean(axis=1)
  tests.append([case,m,ctrl,n,z.mean(),*np.quantile(bs,[.025,.975]),(1+(abs(bs-z.mean())>=abs(z.mean())).sum())/5001])
tests=frame(tests,'场景 模型 对照 天数 日差bp 下界bp 上界bp p').sort_values('p')
tests['Holm']=(tests.p*np.arange(6,0,-1)).cummax().clip(upper=1)
print(tests.round(4))
print(stats[stats.场景.str.startswith('2026')].pivot(index='场景',columns='模型',values='收益').round(4))
print(orders.query('场景==@jul and 模型=="B"').to_string(index=False))
print(stress.pivot(index=['场景','模型'],columns='情形',values='收益').round(4))
print(wave.query('场景==@jul and 模型=="B"').round(4))
print(wave.query('股价>0').groupby(['场景','模型']).捕获.min().unstack().round(3))
audit=[]
for (case,m),u in hist.items():
 if m=='H':continue
 tr=orders[(orders.场景==case)&(orders.模型==m)&(orders.变动!=0)]
 for i,v in tr.iterrows():
  if v.变动>=0:continue
  nxt=tr[(tr.成交日>v.成交日)&(tr.变动>0)]
  if len(nxt)==0:continue
  w=nxt.iloc[0]
  audit.append([case,m,v.成交日,v.触发,v.开盘,w.成交日,w.触发,w.开盘,O[D.get_loc(w.成交日)]/O[D.get_loc(v.成交日)]-1])
pairs=frame(audit,'场景 模型 减仓日 原因 卖价 加仓日 加仓方式 买价 买回溢价')
print(pairs.query("场景=='同期'").groupby('模型').买回溢价.agg(['count','median',lambda x:(x>0).mean()]))
daily=pd.concat([u.reset_index().assign(场景=a,模型=b) for (a,b),u in hist.items()],ignore_index=True)
tables={'总览':stats,'分段':wave,'减后加仓':pairs,'成交':orders,'连续带仓':carry,'拆分压力':stress,'检验':tests,'逐年':frame(annual,'场景 模型 年份 期末 收益 最大回撤 平均仓位'),'逐日':daily}
assert abs(hist['十年','H'].权益.iloc[-1]-3372811.635)<.01
assert abs(hist[jul,'H'].权益.iloc[-1]-456634.99)<.01
for (sc,nm),u in hist.items():
 assert np.allclose(u.股数*d.close.loc[u.index]+u.现金,u.权益)
 if sc==jul and len(nm)==1:assert u.equals(hist['延长',nm].loc[:end])
for tab,t in tables.items():t.to_csv(tab+'.csv',index=False)

````

### report.py

````python
import pandas as pd
t={k:pd.read_csv(k+'.csv') for k in '总览 分段 成交 减后加仓 连续带仓 拆分压力 检验 逐年 逐日'.split()}
day='2026-07-31';v=t['逐日'];case=v[v.场景==day];book=t['总览'];pair=t['减后加仓']
p=case.pivot(index='日期',columns='模型',values='权益')[['H','B','F','D','B5','F5','D5']].reset_index()
g=pair.groupby(['场景','模型','加仓方式']).买回溢价.agg(次数='size',高价次数=lambda s:(s>0).sum(),中位溢价='median').reset_index()
t={'七月末':book[book.场景==day],'走势':p,'三涨两跌':t['分段'].query('场景==@day'),'底仓交易':t['成交'].query('场景==@day and 模型 in ["B","B5"]'),'接回统计':g,'方法':pd.DataFrame({'回放口径与复现':open('README.txt').read().splitlines()+open('plan.txt').read().splitlines()}),**t}
with pd.ExcelWriter('Muyuan_Waves.xlsx',engine='xlsxwriter') as w:
 book=w.book;head=book.add_format({'bg_color':'#153651','font_color':'white','bold':True});pct=book.add_format({'num_format':'0.00%;[Red]-0.00%'});cash=book.add_format({'num_format':'#,##0.00'});wrap=book.add_format({'text_wrap':True,'valign':'vcenter'})
 for name,v in t.items():
  v.to_excel(w,sheet_name=name,index=False);ws=w.sheets[name];ws.freeze_panes(1,int(name!='方法'));ws.set_zoom(85);ws.set_default_row(68 if name=='方法' else 19);ws.write_row(0,0,list(v),head);ws.set_row(0,26)
  if name=='方法':ws.set_column(0,0,125,wrap);continue
  ws.autofilter(0,0,len(v),len(v.columns)-1)
  for i,c in enumerate(v):
   ws.set_column(i,i,17,pct if c in '收益 最大回撤 平均仓位 仓位 初始仓位 股价 账户 捕获 买回溢价 目标 中位溢价'.split() else cash if c in '期末 现金 权益 保护线 费用'.split() or name=='走势' else None)
 chart=book.add_chart({'type':'line'})
 for col,label,color in [(1,'持有','#526278'),(2,'50%底仓','#00856D'),(3,'全进全出','#D18920'),(4,'动态','#995080')]:
  chart.add_series({'name':label,'categories':['走势',1,0,len(p),0],'values':['走势',1,col,len(p),col],'line':{'color':color,'width':2}})
 chart.set_x_axis({'interval_unit':12});chart.set_y_axis({'num_format':'#,##0','min':350000});chart.set_title({'name':'日线账户权益（元）  ·  2026年7月31日至12月10日'});ws=w.sheets['七月末'];ws.insert_chart('A11',chart,{'x_scale':2.12,'y_scale':1.28});ws.write('A33','H 持有    F 全进全出    B 50%底仓    D 动态仓位    后缀5为加入五分钟条件。详见「方法」。')

````
