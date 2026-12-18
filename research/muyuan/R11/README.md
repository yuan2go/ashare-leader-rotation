# R11 · 连续承接和背离

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

检验连续多日量价、放量不跌与猪价背离。按年度重启，识别是否依赖少数历史区间。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 32行 × 10列

```text

牧原股份    /    11     连续量价、反转与净增股

Q 在分钟窗口比原版多 900 股，最大回撤缩小 0.78 个百分点。2021—25 独立重启，只有两年收益更高。

AQ 在 2025 年 8 月避开一次误卖。单独恢复这一笔后，AQ 期末落后 AM 11,915 元。

分钟    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 卖出 | 成熟 | 误卖 | 亏损

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 8160 | 3416.637219999946 | 30 | 29 | 10 | 7

AM | 382460.26206 | -0.04384934485 | -0.5629768738396195 | 8500 | 3615.262059999979 | 29 | 28 | 9 | 6

Q | 405067.8852399999 | 0.0126697130999997 | -0.5642659729755625 | 9060 | 1263.685239999904 | 27 | 26 | 8 | 5

AQ | 399828.97654 | -0.0004275586500001 | -0.5629768738396195 | 8900 | 3155.976539999974 | 26 | 25 | 8 | 5

滚动    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 卖出 | 成熟 | 误卖 | 亏损

L | 367604.62372 | -0.0809884406999998 | -0.4122278328185256 | 8200 | 2130.623720000032 | 20 | 19 | 9 | 8

AM | 382231.77901 | -0.0444205524749999 | -0.3722938247772815 | 8500 | 3386.779009999998 | 20 | 19 | 8 | 7

Q | 405992.52561 | 0.0149813140250001 | -0.3905245167026333 | 9100 | 405.5256100000115 | 17 | 16 | 7 | 6

AQ | 398972.23855 | -0.002569403625 | -0.3850598061686322 | 8900 | 2299.23854999998 | 17 | 16 | 7 | 6

AX | 360871.30007 | -0.097821749825 | -0.3997405418939467 | 8000 | 4311.300069999977 | 10 | 10 | 5 | 5

七月底    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 卖出 | 成熟 | 误卖 | 亏损

L | 468671.8802 | 0.1716797005000001 | -0.0818344468404925 | 10500 | 686.880199999985 | 2 | 1 | 0 | 0

AM | 468671.8802 | 0.1716797005000001 | -0.0818344468404925 | 10500 | 686.880199999985 | 2 | 1 | 0 | 0

Q | 468671.8802 | 0.1716797005000001 | -0.0818344468404925 | 10500 | 686.880199999985 | 2 | 1 | 0 | 0

AQ | 468671.8802 | 0.1716797005000001 | -0.0818344468404925 | 10500 | 686.880199999985 | 2 | 1 | 0 | 0

AX | 456634.99 | 0.1415874749999999 | -0.0955439906672139 | 10200 | 2020.989999999991 | 0 | 0 | 0 | 0

今年    /    初始 40 万元    ·    基础成本

方案 | 期末 | 收益 | 回撤 | 实股 | 现金 | 卖出 | 成熟 | 误卖 | 亏损

L | 366113.92327 | -0.0847151918249999 | -0.3664074274756056 | 8000 | 1553.923270000058 | 3 | 3 | 1 | 1

AM | 385692.9006300001 | -0.0357677484249998 | -0.3317961495867456 | 8400 | 2904.900630000047 | 3 | 3 | 0 | 0

Q | 378971.91269 | -0.0525702182749999 | -0.3434635275080355 | 8300 | 740.9126900000265 | 2 | 2 | 0 | 0

AQ | 378971.91269 | -0.0525702182749999 | -0.3434635275080355 | 8300 | 740.9126900000265 | 2 | 2 | 0 | 0

AX | 373543.06699 | -0.0661423325249999 | -0.3434635275080355 | 8100 | 4426.066990000036 | 1 | 1 | 0 | 0

```

### 方法 · 9行 × 1列

```text

牧原股份 002714 | 第十一轮  连续量价、底部预警与实际增股

运行  安装 requirements.txt，执行 python run11.py 再执行 python export11.py。hash11校验主方案，前轮输入由继承的哈希校验。沿用第十轮真实行情，见 input/data_notes.md。周报见weekly.csv的原始链接，按信号日前已发布、观测距今≤35日的最新一期，对比4期前。前轮期货只做输入一致性检查。不是独立盲测。

区间  十年为2016-12-19至2026-12-17，仅日线。分钟为2020-09-01至2026-12-10。滚动为2023年首日至2026-12-10。共同账户为2021-02-05至2026-11-18。主期为2023—25，今年为2026年首日至11月18日，七月底从7月31日至12月10日，七月共同截至11月18日。数字年为独立重启。事件表另按可用分钟区间，行业事件自2020年9月至2026年11月18日。各区间重叠，不独立。

策略  H+分红再投。L沿用第八轮原版影子趋势破坏或ATR利润保护日降至50%，回调3%次开接回。AM过滤当天修复≤15分钟的卖单，按卖出信号日ATR20/收盘冻结回补距离，限1.5%至6%。D在L上取消回调期缩量收跌或满足放量条件的卖单，仅日线代理。Q和AQ分别在L和AM上取消四项中至少三项为真的卖单。AI在AQ加猪价背离第五票，仍只需三票。原先没有卖点时不产生新订单。AP、AX、AZ在AM上要求净增股预测为正，缺预测沿用AM。

特征  近3日与前2日比较，半恢复时间缩短、阴线绝对对数跌幅基点之和除以阴线相对量之和下降，各计一票。最近5日中至少2日成交量超过前20日中位数且收盘跌幅不超过0.25倍当日ATR计一票。近3日尾盘收益均值为正且高于开盘时段计一票。四时段按每12根划分，成交量相对过去20日同槽中位数，限0.1至10倍；量差为带方向的相对量占比。每半日取可看全后30分钟的最大阴线，首次收复其一半跌幅的时间，两半日取中位，超时记35。猪价背离要求猪价下跌、股票20日不跌、5日开收收益差之和跑赢五家固定同行。方向量仅为代理，无法确认机构身份。

事件  回调指距离近20日收盘高点下跌至少3%且5日收益非正。同期对照先按时间选择回调日，每次跳过后5日，再分组。事件与逐事件表则每种条件自行冷却，不混用。先涨与先跌从次开起看20个收盘首次触及正负5%，均收益为次开至第20收盘。提前底要求未来1至5日有波段最低收盘并在信号后60日内反弹7%确认。成熟口径独立。事件区间为追加诊断，60日循环块5000次，差值为有信号减无信号。逐笔敏感性逐个撤销过滤，重新运行整个分钟账户，有些候选处于等待期故无影响。

增股  模型以1万股持仓次开卖5000股，按AM回补，以可买整手计算与不卖且同日可再投股息相比差股。标准化Ridge100按年扩展隔离21日。AP量价及当日恢复，AX加连续路径和四时段，AZ加现货、相对强弱与背离。评分用所有成熟可用日，非限实际交易。因子表的提前底、反事实增股是未来评价字段，未用作当期输入。检验为日均净收益差基点或AP减AX的绝对误差股数，60日块5000次，双侧中心化p，Holm四项。

账户  各起点40万元，原价次开、整手、税前分红送转、模拟10%限价。最迟第20开回补，受限顺延。佣金万2.5最低5元、滑点万2，卖税2023年8月28日前千1其后万5，成本2只翻倍佣金滑点。未计排队、分红税及过户费。最大回撤按收盘，等值股含现金。误卖按实际卖出后20个收盘先涨5%，与该轮是否净亏分别统计。往返净增股扣除同期不卖持股和利用原现金及股息在接回日可买整手。各轮净增股之和未对后续送转折算，与期末实股变化不同。负贡献只加总亏损笔相对不卖的金额。

结论  Q在分钟窗口表现较好，年度不稳定。AQ对AM的增益依赖2025年8月。保留原版和AM作基准，量价规则仅供观察。行业背离和直接增股模型没有获得支持。时段对照、逐笔恢复均属于探索性分析。

```

### 账户 · 181行 × 19列

```text

区间 | 方案 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 卖出 | 正贡献 | 未完 | 实股 | 现金 | 等值股 | 成熟 | 误卖 | 亏损 | 负贡献 | 各轮净增股之和 | 增股轮数

十年 | H+ | 1 | 3477720.911768 | 7.69430227942 | -0.6371714788101484 | 0.9992199293445216 | 0 | 0 | 0 | 80484 | 7.271767999987787 | 80484.16828900717 | 0 | 0 | 0 | 0 | 0 | 0

十年 | H+ | 2 | 3475404.879858 | 7.688512199645 | -0.6372125553351968 | 0.9992799507665536 | 0 | 0 | 0 | 80384 | 2012.239858000008 | 80430.56884651701 | 0 | 0 | 0 | 0 | 0 | 0

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 52 | 40 | 0 | 100100 | 3321.847879999317 | 100176.876831289 | 51 | 23 | 12 | -1509973.11062 | 12050 | 40

十年 | L | 2 | 4226256.8402505 | 9.56564210062625 | -0.5802113451092336 | 0.8891554698556038 | 52 | 40 | 0 | 97769 | 1658.350250500487 | 97807.37885328628 | 51 | 23 | 12 | -1498452.176839999 | 10390 | 40

十年 | D | 1 | 4264607.900660998 | 9.661519751652497 | -0.5892173839278506 | 0.9249580299641064 | 31 | 24 | 0 | 98678 | 731.5206609982997 | 98694.92942978472 | 31 | 15 | 7 | -919415.71541 | 8850 | 24

十年 | D | 2 | 4216240.823109999 | 9.540602057775 | -0.5903070581502812 | 0.925039775168468 | 31 | 24 | 0 | 97560 | 673.2231099992059 | 97575.58026174497 | 31 | 15 | 7 | -923357.7451000002 | 7850 | 24

分钟 | H+ | 1 | 315045.26789 | -0.212386830275 | -0.6335841022461454 | 0.9936040308511612 | 0 | 0 | 0 | 7000 | 3055.267889999971 | 7068.54987413058 | 0 | 0 | 0 | 0 | 0 | 0

```

### 同期对照 · 23行 × 9列

```text

截止 | 条件 | 满足 | 样本 | 先涨 | 先跌 | 均收益 | 成熟 | 提前底

2026-12-10 | 修复 | True | 89 | 39 | 37 | 0.0041120469910596 | 86 | 15

2026-12-10 | 修复 | False | 73 | 32 | 31 | 0.0124350608776038 | 71 | 14

```

### 事件区间 · 4行 × 4列

```text

指标 | 差值 | 下界 | 上界

先涨 | 0.1657285803627267 | -0.0049565770720325 | 0.3326082429267239

提前底 | 0.0271621034332898 | -0.0916717518739189 | 0.1528979991300564

```

### 逐笔敏感性 · 13行 × 9列

```text

方案 | 信号 | 恢复卖日 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 超父版

AQ | 2023-04-12 | 2023-04-13 | 399828.97654 | -0.0004275586500001 | -0.5629768738396195 | 0.8952910580474317 | 8900 | 17368.71447999997

AQ | 2024-07-22 | 2024-07-23 | 406619.87038 | 0.0165496759499998 | -0.5629768738396195 | 0.8946592297270657 | 9100 | 24159.60832

```

### 往返 · 1409行 × 19列

```text

区间 | 方案 | 成本 | 来源 | 卖日 | 成交时 | 卖价 | 接回日 | 买价 | 等待 | 原因 | 增益 | 相对不卖 | 等值增股 | 卖变动 | 买变动 | 实际差股 | 不卖可买 | 净增股

十年 | L | 1 | L | 2016-12-20 | 开盘 | 24.5 | 2016-12-27 | 23.62 | 5 | 低接 | 6750.963900000002 | 0.0169467754907034 | 285.8155757832346 | -8100 | 8400 | 300 | 0 | 300

十年 | L | 1 | L | 2017-02-16 | 开盘 | 24.01 | 2017-03-16 | 26.67 | 20 | 到期 | -22456.97160000002 | -0.0565250039623934 | -842.0311811023629 | -8300 | 7500 | -800 | 0 | -800

```

### 交易 · 3082行 × 13列

```text

区间 | 方案 | 成本 | 日期 | 信号 | 时刻 | 来源 | 操作 | 价格 | 变动 | 股数 | 现金 | 费用

十年 | H+ | 1 | 2016-12-19 |  | 开盘 |  | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | H+ | 1 | 2017-07-11 |  | 开盘 |  | 再投 | 29.23 | 400 | 16600 | 957.600499999995 | 7.3384

```

### 检验 · 5行 × 7列

```text

检验 | 天数 | 差值 | 下界 | 上界 | p | Holm

误差改善股 | 706 | -10.59160732154558 | -17.77358171593289 | -3.917817892732439 | 0.0043991201759648 | 0.0175964807038592

分钟AQ-L | 1521 | 0.5915850225723348 | -0.6681374458938517 | 2.154898989224364 | 0.4191161767646471 | 1

```

### 训练 · 13行 × 6列

```text

模型 | 年 | 样本 | 末信号 | 末标签 | 预测数

AP | 2023 | 522 | 2022-12-01 | 2022-12-30 | 242

AP | 2024 | 764 | 2023-11-30 | 2023-12-29 | 242

```

### 评分 · 7行 × 8列

```text

方案 | 区间 | 样本 | 误差股 | 正负准确率 | 正基率 | 放行均股 | 总均股

AP | 主期 | 706 | 220.4894884124101 | 0.5283286118980169 | 0.5722379603399433 | -31.68316831683168 | -42.63456090651558

AP | 今年 | 190 | 231.8288632400215 | 0.3578947368421052 | 0.6631578947368421 | 12.5 | 5.263157894736842

```

### 事件 · 33行 × 9列

```text

区间 | 信号 | 样本 | 先涨 | 先跌 | 未决 | 均收益 | 成熟底窗 | 提前底

分钟 | 所有回调 | 162 | 71 | 68 | 23 | 0.0078625409028974 | 157 | 29

分钟 | 修复 | 132 | 58 | 53 | 21 | 0.0067703884819177 | 128 | 19

```

### 逐事件 · 2131行 × 6列

```text

区间 | 信号 | 日期 | 方向 | 收益 | 提前底

分钟 | 所有回调 | 2020-10-19 | 先跌 | -0.0224161073825504 | False

分钟 | 所有回调 | 2020-10-27 | 先涨 | 0.0117351215423302 | False

```

### 因子 · 2882行 × 38列

```text

日期 | 恢复分钟 | 修复加快 | 阴线冲击 | 冲击衰减 | 量比 | 开盘收益 | 开盘量 | 开盘量差 | 上午收益 | 上午量 | 上午量差 | 午后收益 | 午后量 | 午后量差 | 尾盘收益 | 尾盘量 | 尾盘量差 | 放量天数 | 尾强 | 股价20日 | 相对5日 | 发布 | 现货4期 | 修复 | 卖压 | 放量 | 尾强信号 | 背离 | 票数 | 回调 | 路径 | 行业路径 | 反事实增股 | AP | AX | AZ | 提前底

2015-01-05 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | False | False | False | False | False |  | False | False | False |  |  |  |  | False

2015-01-06 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | False | False | False | False | False |  | False | False | False |  |  |  |  | False

```

## 来源与复核

原研究包 `Muyuan_R11.zip` SHA256 `7741ca9393aba100e0176b80641aa7a0290603f18288564eed03e5ecce105eda`

原表 `Muyuan_R11.xlsx` SHA256 `265b333b8fba1dd3aabe5cd5341d1fd1cec55a0b9be3f7dbb4230d51596d6451`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README11.txt

````text
牧原股份 002714 | 第十一轮  连续量价、底部预警与实际增股
运行  安装 requirements.txt，执行 python run11.py 再执行 python export11.py。hash11校验主方案，前轮输入由继承的哈希校验。沿用第十轮真实行情，见 input/data_notes.md。周报见weekly.csv的原始链接，按信号日前已发布、观测距今≤35日的最新一期，对比4期前。前轮期货只做输入一致性检查。不是独立盲测。
区间  十年为2016-12-19至2026-12-17，仅日线。分钟为2020-09-01至2026-12-10。滚动为2023年首日至2026-12-10。共同账户为2021-02-05至2026-11-18。主期为2023—25，今年为2026年首日至11月18日，七月底从7月31日至12月10日，七月共同截至11月18日。数字年为独立重启。事件表另按可用分钟区间，行业事件自2020年9月至2026年11月18日。各区间重叠，不独立。
策略  H+分红再投。L沿用第八轮原版影子趋势破坏或ATR利润保护日降至50%，回调3%次开接回。AM过滤当天修复≤15分钟的卖单，按卖出信号日ATR20/收盘冻结回补距离，限1.5%至6%。D在L上取消回调期缩量收跌或满足放量条件的卖单，仅日线代理。Q和AQ分别在L和AM上取消四项中至少三项为真的卖单。AI在AQ加猪价背离第五票，仍只需三票。原先没有卖点时不产生新订单。AP、AX、AZ在AM上要求净增股预测为正，缺预测沿用AM。
特征  近3日与前2日比较，半恢复时间缩短、阴线绝对对数跌幅基点之和除以阴线相对量之和下降，各计一票。最近5日中至少2日成交量超过前20日中位数且收盘跌幅不超过0.25倍当日ATR计一票。近3日尾盘收益均值为正且高于开盘时段计一票。四时段按每12根划分，成交量相对过去20日同槽中位数，限0.1至10倍；量差为带方向的相对量占比。每半日取可看全后30分钟的最大阴线，首次收复其一半跌幅的时间，两半日取中位，超时记35。猪价背离要求猪价下跌、股票20日不跌、5日开收收益差之和跑赢五家固定同行。方向量仅为代理，无法确认机构身份。
事件  回调指距离近20日收盘高点下跌至少3%且5日收益非正。同期对照先按时间选择回调日，每次跳过后5日，再分组。事件与逐事件表则每种条件自行冷却，不混用。先涨与先跌从次开起看20个收盘首次触及正负5%，均收益为次开至第20收盘。提前底要求未来1至5日有波段最低收盘并在信号后60日内反弹7%确认。成熟口径独立。事件区间为追加诊断，60日循环块5000次，差值为有信号减无信号。逐笔敏感性逐个撤销过滤，重新运行整个分钟账户，有些候选处于等待期故无影响。
增股  模型以1万股持仓次开卖5000股，按AM回补，以可买整手计算与不卖且同日可再投股息相比差股。标准化Ridge100按年扩展隔离21日。AP量价及当日恢复，AX加连续路径和四时段，AZ加现货、相对强弱与背离。评分用所有成熟可用日，非限实际交易。因子表的提前底、反事实增股是未来评价字段，未用作当期输入。检验为日均净收益差基点或AP减AX的绝对误差股数，60日块5000次，双侧中心化p，Holm四项。
账户  各起点40万元，原价次开、整手、税前分红送转、模拟10%限价。最迟第20开回补，受限顺延。佣金万2.5最低5元、滑点万2，卖税2023年8月28日前千1其后万5，成本2只翻倍佣金滑点。未计排队、分红税及过户费。最大回撤按收盘，等值股含现金。误卖按实际卖出后20个收盘先涨5%，与该轮是否净亏分别统计。往返净增股扣除同期不卖持股和利用原现金及股息在接回日可买整手。各轮净增股之和未对后续送转折算，与期末实股变化不同。负贡献只加总亏损笔相对不卖的金额。
结论  Q在分钟窗口表现较好，年度不稳定。AQ对AM的增益依赖2025年8月。保留原版和AM作基准，量价规则仅供观察。行业背离和直接增股模型没有获得支持。时段对照、逐笔恢复均属于探索性分析。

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

### plan10.txt

````text
第十轮。已看过历次结果，历史开发，不能视为新盲测。原L=第八轮50%基准，B=第八轮2%反转，均跌3%次开回补/第20开到期。A=L改用信号收盘ATR20/收盘，冻结于首卖，回调距离1ATR限制1.5%至6%，0.75与1.25仅敏感性。V=B改成创10日新高当日冻结1ATR（相同限幅）回落后首次卖，5日有效、冷却5日，接回同A。所有均次开、同成本、同限制。
T=20>60>120日线且20线上行，W=收跌且量小于过去20日中位数；M=当天每半天选跌幅最大且后面至少有6根的5分钟阴线，收复开收跌幅50%的首次收盘根数，两半天取中位，6根内未修复记7，15分钟内为快。I=生猪期货固定近腿20交易日动量、全国生猪出场价较4份前周报变化、牧原近5日开收收益减同行等权开收收益之和，至少两项为正。周报按发布日严格早于当日，观测超过35天作缺失，LH及板块按收盘。缺失不保护，禁止以未来值补齐。J=趋势强或缩量、快速修复、行业强三组中两组成立。A加J为联合方案AJ；BJ和VJ另测。各模块单独加B只作诊断。
预测：2023年起每年扩展训练，用过去已成熟20日的最高最低相对次开空间（含0），标准化Ridge 100，价格+量、再加半衰时间、再加行业，同一完整样本。上行预测大于下行则取消卖出。比较空间差MAE与方向，所有预警独立于账户。误卖统计按未来20收盘相对卖出开盘先涨5%还是先跌5%，未决独列；账户另记实际接回损失、现金等值、未完仓位。固定分窗十年、分钟、共同、2023—25、2026年及7月底案例。主检验十年A-L、共同AJ-L、VJ-B、2023—25预测全量对价格量的绝对误差改善。60日循环块5000次，双侧Holm。成本倍增。仅基础规则做年度重启，禁按回测改阈值。

````

### plan11.txt

````text
牧原股份第十一轮 | 已知历史开发。日线2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10，现货截至11月13日发布，联合版止于11月18日。原L、AM复现。预设三种测试：日线低位缩量下跌或放量抗跌保护L（仅代理）；分钟路径保护L和AM；实际整手增股模型保护AM。均只取消首卖、不增加买入资金、不改原接回。分钟AM路径为主比较，模型版用2023—25，2026单列。无事后阈值搜索。
连续特征按最近3日与此前2日比较：最大阴线半恢复变快、单位相对量阴线冲击变小、五日内至少两天放量不跌（量比大于1且收不低于前收减0.25ATR）、近3日尾盘开收收益为正且强于开盘。四票至少三票判承接，五日均有历史并至少20个分钟交易日预热。猪价4期下跌而股票20日不跌且5日跑赢同业（日内等权）作第五票，仍需三票。四时段分别计算收益、量、方向。事件检验：20日距高收盘回落≥3%且前5日收益≤0时，预测未来1—5日出现7%反转收盘底（60日内确认），另看次开后20收盘先涨/跌5%，按信号后5日冷却。
每天固定10000股反事实，从次开卖出5000至触发AM接回或20开到期，标签为整手买回后实际净增股，减去同期未卖持股和分红再投可买整手；执行限制导致超期标缺失。Ridge100按年扩展隔离21交易日，2023年起，量价基础、加路径、再加猪价背离分开，预期正增股才放行。以实际账户、等值股、现金、回撤、单次净增股、误卖与亏损为准。交易成本翻倍、逐年重启。四检验为分钟路径AM对AM及L、主期模型路径对AM、主期增股模型路径相对基础预测绝对误差改善。60日块5000次Holm。不可把分钟量价推断为真实机构持仓。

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

### protocol8.txt

````text
牧原第八轮 | 已知样本上的规则探索。按第七轮复权收盘交替反向7%确认高低点。标签仅用于评价。信号在收盘生成，次开模拟，信号日减极值日为偏移。预警A为当日收盘距含当天10日最高/最低收盘不超1%且5分钟反向量价确认。转折B为过去1至5日某日创当时10日收盘新高/低，从最近一次该极值首次反向走2%（未被刷新）。C为B当天也满足分钟确认。分钟确认要求收盘在全天典型价成交均价不利侧且下跌五分钟线量超过上涨量（底部相反）。各侧各规则信号后5日冷却。固定2%，另报1.5%、2.5%敏感性。禁止按目标日选参。
评价按同侧先后匹配，每个极值和警报至多一次，分±1、±3、±5。误报含重复，主期2023—25，2026单独描述。另看十年B和分钟共同窗。模拟40万，H+和原版L，分别用A/B/C替代卖点，沿用3%低接或20日到期，另试B顶底、L加B底（底部出现提前接回，无信号保留20日到期，替代3%）。7月底独立重启。非盲测。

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

### export11.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R11.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份    /    11     连续量价、反转与净增股',nav)
line(1,'Q 在分钟窗口比原版多 900 股，最大回撤缩小 0.78 个百分点。2021—25 独立重启，只有两年收益更高。')
line(2,'AQ 在 2025 年 8 月避开一次误卖。单独恢复这一笔后，AQ 期末落后 AM 11,915 元。')
a=pd.read_csv('账户.csv')
for k,sc in enumerate(['分钟','滚动','七月底','今年']):
 j=4+k*7;line(j,sc+'    /    初始 40 万元    ·    基础成本',teal)
 cols='方案 期末 收益 回撤 实股 现金 卖出 成熟 误卖 亏损'.split();s.write_row(j+1,0,cols,teal)
 u=a[(a.成本==1)&(a.区间==sc)&a.方案.isin(['L','AM','Q','AQ','AX'])]
 for i,row in enumerate(u[cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in (2,3) else num if x in (1,5) else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('方法');sh.set_column(0,0,125)
for i,t in enumerate(open('README11.txt').read().splitlines()):
 sh.set_row(i,145 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '账户 同期对照 事件区间 逐笔敏感性 往返 交易 检验 训练 评分 事件 逐事件 因子'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 均仓 相对不卖 均收益 正负准确率 正基率 尾强 股价20日 相对5日 现货4期'.split() or c.endswith(('收益','量差')) or (name=='事件区间' and j) else num if a[c].dtype.kind=='f' and name!='检验' else None
  sh.set_column(j,j,18,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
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

### run11.py

````python
from base import *
for line in open('lock8'):
 h,file=line.split();assert hashlib.sha256(open(file,'rb').read()).hexdigest()==h
n=len(D); events={'顶':{},'底':{}}
a=l=s=0
for i,x in enumerate(cp):
 if x>cp[a]:a=i
 if x<cp[l]:l=i
 if s>=0 and x<=cp[a]*.93:events['顶'][a]=i;s=-1;l=i
 elif s<=0 and x>=cp[l]*1.07:events['底'][l]=i;s=1;a=i
v=b.volume
vw=day(v*(b.high+b.low+b.close)/3).sum()/day(v).sum()
imb=day(v*np.sign(b.close-b.open)).sum()/day(v).sum()
def get(price,z,typ,delta):
 ex=-100;out=[];last=-100
 for t in range(9,len(price)):
  x=price[t];hi=max(z*price[t-9:t+1])
  if z*x==hi:ex=t
  if t-last<=5:continue
  if typ=='A':ok=z*(x/(hi*z)-1)>=-.01
  else:ok=1<=t-ex<=5 and z*(x/price[ex]-1)<=-delta<min(z*(price[ex:t]/price[ex]-1))
  if ok and typ in ['A','C']:ok=z*imb.get(D[t],np.nan)<0 and z*(cl[t]-vw.get(D[t],np.nan))<0
  if ok:out.append(t);last=t
 return out
for line in open('hash10'):
 h,f=line.split();assert hashlib.sha256(open(f,'rb').read()).hexdigest()==h
idx=np.arange(n)
def avd(mult):return np.clip(mult*av/cp,.015,.06)
atrpct=avd(1)
def cross(x,span):
 out=[];peak=prev=-100
 for t in range(9,len(x)):
  if x[t]==max(x[t-9:t+1]):peak=t
  if t-prev>5 and 1<=t-peak<=5 and x[t]<=x[peak]*(1-span[peak])<min(x[peak:t]):out.append(t);prev=t
 return out
B=get(cp,1,'B',.02);V=cross(cp,atrpct)
half=[]
for dt,rows in b.groupby('dt'):
 o=rows.open.values;c=rows.close.values
 hits=[]
 for k in [0,24]:
  j=k+np.argmin(c[k:k+18]/o[k:k+18])
  if c[j]>=o[j]:continue
  ok=np.flatnonzero(c[j+1:j+7]>=(c[j]+o[j])/2)
  hits.append(int(ok[0])+1 if len(ok) else 7)
 half.append((dt,np.median(hits)*5 if hits else np.nan))
ht=pd.Series(dict(half)).reindex(D)
wk=pd.read_csv('weekly.csv').sort_values('observation')
assert wk.observation.is_unique and len(wk)==438
wk['change']=wk.hog.pct_change(4)
rec=[]
for dt in D:
 known=wk[wk.release<dt]
 if not len(known):rec.append([None,None,None,None]);continue
 r=known.iloc[-1];fresh=(pd.Timestamp(dt)-pd.Timestamp(r.observation)).days<=35
 rec.append([r.observation,r.release,r.hog,r.change if fresh else np.nan])
spot=frame(rec,'采集 发布 猪价 现货');spot.index=D
lh=pd.read_csv('lh.csv',index_col=0)
fut=(lh.lh_near/lh.lh_near_past-1).reindex(D)
assert np.allclose(fut,d.hog,equal_nan=True)
peer=d.vs.rolling(5).sum()
assert np.allclose(d.vs.dropna(),(g.close.last()/g.open.first()-1-g.peer.last()).values)
ext=pd.concat([fut,spot.现货,peer],axis=1);industry=(ext.gt(0).sum(axis=1)>=2)&ext.notna().all(axis=1)
trend=(M>slow)&(slow>C.rolling(120).mean())&(M>M.shift())
vol=d.volume/d.volume.shift().rolling(20).median()
thin=(C<C.shift())&(vol<1)
fastfix=ht<=15
joint=((trend|thin).astype(int)+fastfix.astype(int)+industry.astype(int))>=2
protect={k:v.values for k,v in zip('TWMIFNPJ',[trend,thin,fastfix,industry,fut>0,spot.现货>0,peer>0,joint])}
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
   if t in signals:origin=nm;tag=D[t-1]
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
   dist=avd({'A75':.75,'A125':1.25}.get(nm,1))[i-1] if nm[0] in 'AV' else .03
   if cp[t]<=refp*(1-dist):pending='低接'
   elif t>=i+19:pending='到期'
  assert cash>=-.01 and q>=0 and delta%100==0
  val=cash+q*cl[t];rows.append([dt,val,q,cash,q*cl[t]/val,reason,pending])
 u=frame(rows,'日期 权益 股数 现金 仓位 动作 待执行').set_index('日期')
 summary.append([sc,nm,m,lag,*perf(u),sales,hits,int(wait),q,cash,val/cl[z]])
 if m==1 and lag==2:
  hist[sc,nm]=u
factor0=d.factor.values
def lab(i):
 r=cp[i+1:i+21]/O[i+1]-1;q=np.flatnonzero(abs(r)>=.05)
 return ('先涨' if r[q[0]]>0 else '先跌') if len(q) else '未决'
rng=np.random.default_rng(1010);checks=[]
def test(tag,r):
 r=np.asarray(r)*10000;l=len(r);obs=r.mean()
 w=np.array([r[((rng.integers(l,size=((l+59)//60,1))+np.arange(60))%l).flatten()[:l]].mean() for _ in range(5000)])
 checks.append([tag,l,obs,*np.quantile(w,[.025,.975]),(1+sum(abs(w-obs)>=abs(obs)))/5001])
assert hashlib.sha256(open('plan11.txt','rb').read()).hexdigest()==open('hash11').read().split()[0]
def series(x):return pd.Series(x,index=g.size().index).reindex(D)
def grid(k):return b[k].values.reshape(-1,48)
rv,r,o,c=[grid(k) for k in ['rel','r','open','close']]
down=series((-np.minimum(r,0)).sum(1)/np.maximum(.01,(rv*(r<0)).sum(1)))
def rise(s):return s.rolling(3).mean()-s.shift(3).rolling(2).mean()
f=pd.DataFrame({'恢复分钟':ht,'修复加快':-rise(ht),'阴线冲击':down,'冲击衰减':-rise(down),'量比':vol})
for k,name in enumerate(['开盘','上午','午后','尾盘']):
 sl=slice(k*12,(k+1)*12)
 f[name+'收益']=series(c[:,sl][:,-1]/o[:,sl][:,0]-1)
 f[name+'量']=series(rv[:,sl].mean(1))
 f[name+'量差']=series((rv[:,sl]*np.sign(r[:,sl])).sum(1)/rv[:,sl].sum(1))
f['放量天数']=((vol>1)&(C>=C.shift()-.25*atr)).rolling(5).sum()
f['尾强']=f.尾盘收益.rolling(3).mean()-f.开盘收益.rolling(3).mean()
valid=f.冲击衰减.notna()&f.修复加快.notna()
f['股价20日']=C.pct_change(20);f['相对5日']=peer;f['发布']=spot.发布;f['现货4期']=spot.现货
diverge=(spot.现货<0)&(f.股价20日>=0)&(peer>0)
flags={'修复':f.修复加快>0,'卖压':f.冲击衰减>0,'放量':f.放量天数>=2,'尾强信号':(f.尾强>0)&(f.尾盘收益.rolling(3).mean()>0),'背离':diverge}
for name,vv in flags.items():f[name]=vv
f['票数']=f[list(flags)[:4]].sum(axis=1).where(valid)
strong=(f.票数>=3);strong5=(f.票数+diverge.astype(int)>=3)
pull=(C/C.rolling(20).max()-1<=-.03)&(C.pct_change(5)<=0)
daily=(pull&(thin|(f.放量天数>=2)))
f['回调']=pull;f['路径']=strong;f['行业路径']=strong5
def lots(t,cash):
 q=int(cash/(100*op[t]))*100
 while q and q*op[t]+fees(t,op[t],q,1)>cash:q-=100
 return q
def target(t):
 i=t+1
 if op[i]<=round(ref[i]*.9,2):return np.nan
 at=next((j+1 for j in range(i,i+20) if cp[j]<=O[i]*(1-atrpct[t])),i+20)
 while at<=i+20 and op[at]>=round(ref[at]*1.1,2):at+=1
 if at>i+20:return np.nan
 q=5000;h=10000;cash=q*op[i]-fees(i,op[i],-q,1);hc=0
 for j in range(i+1,at+1):
  cash+=q*div[j];hc+=h*div[j];q=round(q*split[j]);h=round(h*split[j])
 return q+lots(at,cash)-h-lots(at,hc)
y=np.full(n,np.nan)
for t in range(D.get_loc(short),D.get_loc(end)-20):y[t]=target(t)
f['反事实增股']=y
p=pd.DataFrame({'5日':C.pct_change(5),'20日':C.pct_change(20),'60日':C.pct_change(60),'波动':atr/C,'量比':vol,'当日':C.pct_change(),'恢复':ht})
x=pd.concat([p,f[['修复加快','冲击衰减','放量天数','尾强']+list(f.columns[5:17])].rolling(3).mean(),f[['修复加快','冲击衰减','放量天数','尾强']].add_suffix('当日')],axis=1)
xa=pd.concat([x,f[['现货4期','相对5日','背离']].astype(float)],axis=1)
audit=[];score=[]
for name,u in [('AP',p),('AX',x),('AZ',xa)]:
 pred=np.full(n,np.nan)
 ok=u.notna().all(axis=1).values&valid.values
 if name=='AZ':ok&=D<='2026-11-18'
 for yr in range(2023,2027):
  cut=D.searchsorted(str(yr));tr=ok&(idx<cut-21)&np.isfinite(y);te=ok&D.str.startswith(str(yr))
  model=make_pipeline(StandardScaler(),Ridge(alpha=100));model.fit(u.values[tr],y[tr]);pred[te]=model.predict(u.values[te])
  audit.append([name,yr,tr.sum(),D[tr][-1],D[idx[tr][-1]+21],te.sum()])
 f[name]=pred
 for key,aa,zz in [('主期','2023','2026'),('今年','2026','2026-11-19')]:
  mask=ok&(idx>=D.searchsorted(aa))&(idx<D.searchsorted(zz)-21)&np.isfinite(y)
  score.append([name,key,mask.sum(),abs(pred[mask]-y[mask]).mean(),((pred[mask]>0)==(y[mask]>0)).mean(),np.mean(y[mask]>0),np.mean(y[mask&(pred>0)]),np.mean(y[mask])])
def early(t):return any(1<=i-t<=5 and j<=t+60 for i,j in events['底'].items())
f['提前底']=[early(i) if i+60<=D.get_loc(end) else None for i in idx]
ev=[];signals=[]
for sc,st,en in [('分钟',short,end),('共同',short,'2026-11-18'),('主期','2023-01-03','2025-12-31'),('今年',D[D.searchsorted('2026')],end)]:
 a,z=D.get_loc(st),D.get_loc(en)
 for k,s in {'所有回调':pull,**flags,'路径':strong,'行业路径':strong5,'猪价跌':spot.现货<0,'猪跌股稳':(spot.现货<0)&(f.股价20日>=0)}.items():
  if k in ['行业路径','背离','猪价跌','猪跌股稳'] and sc in ['分钟','今年']:continue
  chosen=[]
  for t in np.where(s&valid&pull&(idx>=a)&(idx<=z-20))[0]:
   if chosen and t-chosen[-1]<=5:continue
   chosen.append(t);signals.append([sc,k,D[t],lab(t),cp[t+20]/O[t+1]-1,early(t) if t+60<=z else None])
  r0=[lab(t) for t in chosen];r1=[early(t) for t in chosen if t+60<=z]
  ev.append([sc,k,len(chosen),r0.count('先涨'),r0.count('先跌'),r0.count('未决'),np.mean([cp[t+20]/O[t+1]-1 for t in chosen]) if chosen else None,len(r1),sum(r1)])
for t in ['2024-12-31','2026-10-28']:
 i=D.get_loc(t)
 assert np.allclose(-rise(down.iloc[:i+1]),f.冲击衰减.iloc[:i+1],equal_nan=True)
scens=[('十年',long,last),('分钟',short,end),('共同','2021-02-05','2026-11-18'),('主期','2023-01-03','2025-12-31'),('今年',D[D.searchsorted('2026')],'2026-11-18'),('七月底',jul,end),('七月共同',jul,'2026-11-18')]+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]
scens.insert(2,('滚动','2023-01-03',end))
for sc,start,stop in scens:
 a,z=D.get_loc(start),D.get_loc(stop)
 sh,tr=replay(start,stop,'B');cand={D.get_loc(t)-1 for t in tr.loc[tr.变动<0,'成交日']}
 models=['H+','L','D']
 if start>=short and stop<=end:models+=['AM','Q','AQ']
 if start>=short and stop<='2026-11-18':models+=['AI']
 if start>='2023' and stop<=end:
  models+=['AP','AX']
  if stop<='2026-11-18':models+=['AZ']
 for nm in models:
  mask={'D':daily,'Q':strong,'AQ':strong,'AI':strong5}.get(nm,pd.Series(False,index=D))
  if nm in ['AP','AX','AZ']:mask=f[nm].notna()&(f[nm]<=0)
  if nm.startswith('A'):mask=mask|fastfix
  ss={t+1 for t in cand if t>=a and not mask.iloc[t]}
  for m in ([1,2] if not sc.isdigit() else [1]):sim(sc,nm,a,z,ss,m,2)
acc=frame(summary,'区间 方案 成本 lag 期末 收益 回撤 均仓 卖出 正贡献 未完 实股 现金 等值股').drop(columns='lag')
tx=frame(trades,'区间 方案 成本 lag 日期 信号 时刻 来源 操作 价格 变动 股数 现金 费用').drop(columns='lag')
rr=frame(rounds,'区间 方案 成本 lag 来源 卖日 成交时 卖价 接回日 买价 等待 原因 增益 相对不卖 等值增股').drop(columns='lag')
for sc,k,amount in [('十年','L',4328642.84788),('分钟','L',367107.83722),('分钟','AM',382460.26206),('七月底','AM',468671.8802),('主期','AM',399809.80388)]:assert abs(hist[sc,k].权益.iloc[-1]-amount)<.01
for sc,x1,x2 in [('分钟','AQ','AM'),('分钟','AQ','L'),('主期','AX','AM')]:
 def ret(nm):
  v=np.r_[400000,hist[sc,nm].权益];return v[1:]/v[:-1]-1
 test(sc+x1+'-'+x2,ret(x1)-ret(x2))
rerr=(abs(f.AP-y)-abs(f.AX-y)).iloc[D.searchsorted('2023'):D.searchsorted('2026')-21].dropna()
test('误差改善股',rerr/10000)
checks=frame(checks,'检验 天数 差值 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*[4,3,2,1]).cummax().clip(upper=1)
net=[]
for r0 in rr.itertuples():
 i=D.get_loc(r0.卖日);j=D.get_loc(r0.接回日)
 vals=tx[(tx.区间==r0.区间)&(tx.方案==r0.方案)&(tx.成本==r0.成本)&tx.日期.isin([r0.卖日,r0.接回日])]
 x1,x2=list(vals.itertuples());hq=x1.股数-x1.变动;hc=x1.现金+x1.变动*x1.价格+x1.费用
 for t in range(i+1,j+1):hc+=div[t]*hq;hq=round(hq*split[t])
 assert abs((x2.股数-hq)*op[j]+x2.现金-hc-r0.增益)<.01
 count=int(hc/(100*op[j]))*100
 while count and count*op[j]+fees(j,op[j],count,r0.成本)>hc:count-=100
 net.append([x1.变动,x2.变动,x2.股数-hq,count,x2.股数-hq-count])
rr[['卖变动','买变动','实际差股','不卖可买','净增股']]=net
stats=[]
for row in acc.itertuples():
 z=D.get_loc(next(e for sc,st,e in scens if sc==row.区间))
 h=rr[(rr.区间==row.区间)&(rr.方案==row.方案)&(rr.成本==row.成本)]
 j=tx[(tx.区间==row.区间)&(tx.方案==row.方案)&(tx.成本==row.成本)&(tx.操作=='卖')]
 labs=[lab(D.get_loc(t)-1) for t in j.日期 if D.get_loc(t)+19<=z]
 stats.append([len(labs),labs.count('先涨'),sum(h.增益<0),h.增益.clip(upper=0).sum(),h.净增股.sum(),sum(h.净增股>0)])
acc[['成熟','误卖','亏损','负贡献','各轮净增股之和','增股轮数']]=stats
ev=frame(ev,'区间 信号 样本 先涨 先跌 未决 均收益 成熟底窗 提前底')
score=frame(score,'方案 区间 样本 误差股 正负准确率 正基率 放行均股 总均股')
for nm,df0 in zip(['账户','事件','逐事件','往返','交易','检验','评分','训练','因子','持仓'],[acc,ev,frame(signals,'区间 信号 日期 方向 收益 提前底'),rr,tx,checks,score,frame(audit,'模型 年 样本 末信号 末标签 预测数'),f.rename_axis('日期').reset_index(),pd.concat(hist,names=['区间','方案']).reset_index()]):df0.to_csv(nm+'.csv',index=False)
print(checks);print(score)
print(acc.query("成本==1 and 区间 in ['十年','分钟','共同','主期','滚动','今年','七月底'] and 方案 not in ['H+','Q','D'] ").round(4).to_string(index=False))
# Additional diagnostics: reinstate one veto at a time and align pullback observations.
a,z=D.get_loc(short),D.get_loc(end);sh,tr=replay(short,end,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
sens=[]
for parent,k in [('AM','AQ'),('L','Q')]:
 raw={t for t in cand if parent=='L' or not fastfix.iloc[t-1]}
 new={t for t in raw if not strong.iloc[t-1]}
 for j in sorted(raw-new):
  sim('重放',k,a,z,new|{j},1,2)
  u=hist['重放',k]
  sens.append([k,D[j-1],D[j],*perf(u),u.股数.iloc[-1],u.权益.iloc[-1]-hist['分钟',parent].权益.iloc[-1]])
sens=frame(sens,'方案 信号 恢复卖日 期末 收益 回撤 均仓 实股 超父版')
sens.to_csv('逐笔敏感性.csv',index=False);print(sens)
same=[]
for start,stop in [(short,end),(short,'2026-11-18')]:
 z=D.get_loc(stop);a=D.get_loc(start);days=[]
 for t in np.where(pull&valid&(idx>=a)&(idx<=z-20))[0]:
  if not days or t-days[-1]>5:days.append(t)
 for key,cond in {**flags,'路径':strong,'猪价下跌':spot.现货<0,**{k:f[k+'收益'].rolling(3).mean()>0 for k in ['开盘','上午','午后','尾盘']}}.items():
  if (key in ['背离','猪价下跌'])!=(stop!=end):continue
  for v0 in [True,False]:
   sub=[t for t in days if cond.iloc[t]==v0 and (stop==end or pd.notna(spot.现货.iloc[t]))]
   ew=[early(t) for t in sub if t+60<=z];yy=[lab(t) for t in sub]
   same.append([stop,key,v0,len(sub),yy.count('先涨'),yy.count('先跌'),np.mean([cp[t+20]/O[t+1]-1 for t in sub]),len(ew),sum(ew)])
mat=frame(same,'截止 条件 满足 样本 先涨 先跌 均收益 成熟 提前底')
print(mat);mat.to_csv('同期对照.csv',index=False)
# Supplemental block bootstrap on identical pullback dates. Exposure is measured on signal date.
lo=D.get_loc(short);z=D.get_loc(end);days=[];rng=np.random.default_rng(1101)
for t in np.where(pull&valid&(idx>=lo)&(idx<=z-20))[0]:
 if not days or t-days[-1]>5:days.append(t)
out=[]
for met,series0 in [('先涨',[(i,int(lab(i)=='先涨')) for i in days]),('提前底',[(i,int(early(i))) for i in days if i+60<=z]),('均收益',[(i,cp[i+20]/O[i+1]-1) for i in days])]:
 u=np.zeros((z-lo+1,4))
 for i,x0 in series0:
  j=0 if strong.iloc[i] else 2;u[i-lo,j:j+2]=[x0,1]
 def gap(a):
  q=a.sum(0);return q[0]/q[1]-q[2]/q[3] if q[1]*q[3] else np.nan
 w=[gap(u[((rng.integers(len(u),size=(26,1))+np.arange(60))%len(u)).flatten()[:len(u)]]) for _ in range(5000)]
 out.append([met,gap(u),*np.nanquantile(w,[.025,.975])])
print(out);frame(out,'指标 差值 下界 上界').to_csv('事件区间.csv',index=False)

````
