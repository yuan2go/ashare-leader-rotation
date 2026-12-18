# R29 · 冲击与反向确认

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

以价格冲击与反向2%确认对照三次已知预警。G的个案吻合需要进行跨股检验。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 导读 · 16行 × 1列

```text

牧原股份  /  R29   价格冲击与 2% 反向预警                                   2026年12月18日

结论    G效率下降保留9月10日、11月19日，拦截10月28日。这个条件在R28已看过三例。I和F均未做到。30项主检验均未过Holm 5%。不启用自动交易。

代价    牧原日线已回补的131次独立模拟中，G放行49次。31次增股平均多177股，14次减股平均少450股，4次持平。计入现金与分红后的差率和实股变化需分开。

时间    2016-12-09至2026-12-10。日线历史截至2025-08-29成熟。主期从2023年起，同一成熟上限。此后案例单列。模型每年重训，已知案例不算独立验证。

样本    牧原五分钟从2020-09-01，有1521日共73008根。20股统一从2020-09开始使用，最迟2026-08-06。均需20日同时段基准及5日特征。固定股票有幸存偏差。

预警    收盘逆向5%确认并切换波段。未切换时逆向2%提示，严格创新极值后可再提示，段内冷却5整日。直接跳过5%的那天先转段。保留未完成段内已知信号。

字典    all全部保留。G本段至极值的单位相对成交额推动效率低于前一同向波段。I要求30分钟及次日保持均不为正且均有观测。GI取交集。B日线基准，F完整模型。

训练    每次用其他三个行业15股，排除牧原。训练十日结果严格在测试年前成熟。B含方向、趋势、回吐、波动、5及20日方向收益、相对额、推动效率与衰减。

判定    B、F预测扣费有利概率大于50%即放行。顶侧为次开至第10日收盘股价收益取负，底侧取正，再扣0.15%。正为有效。该标签不等于识别极值或一定能接回。

过滤    挡错为拦截无效，漏对为拦截有效。放行均值仅计放行，每次净值按全部原预警平均，未行动记0。最大有利、不利为10日内日线理论极值，非可保证成交空间。

检验    概率列比较Brier均方误差，改善为1减新误差除原误差。过滤改善为每原预警净差额。60交易日循环块同步5000次，单侧，30项共同Holm。区间未校正。

诊断    同数量页在每股、年、方向内随机保留同样数量5000次，随机不差比例未校正。排除复核去三例，按保留或拦截分组。诊断不用于反转信号或重选阈值。

股数    每次独立模拟次开卖5000股，净卖款买整手。复权收盘跌3%次开买回，最迟卖后第20个交易日开盘，限价顺延。逐次接回含已提前成熟的尾部信号，非连续资金曲线。

费用    股数回放按佣金万2.5最低5元、滑点万2、卖税2023-08-28前千一此后万五模拟。送转和税前分红在不卖对照端计入。未计过户、股息税、冲击排队。

跨股    跨股检查按复权开盘、0.15%费用和连续份额，必须有完整20日观察，牧原因此仅130例。去重为逐股按原预警先后跳过持有窗口内事件，非生产账户。

复算    Python安装requirements.txt，执行bash run.sh。R28输入及规则沿用。数据版本与拼接见data_notes.md和source.txt。未改ALR或AQL。所有历史均被多轮研究。

```

### 三例对照 · 4行 × 15列

```text

预警日 | 执行日 | 回落 | 效率变化 | 五分钟保持 | 半小时保持 | 次日保持 | 恢复根数 | G | I | F概率 | F | 后10日股价 | 最大有利 | 最大不利

2026-09-10 | 2026-09-11 | 0.0397998635433249 | -0.3399372605375799 | 0.0024703327169035 | 0.0021384685088844 | -0.0081838843491004 | 4 | 1 | 0 | 0.4745494627352525 | 0 | -0.0364199000238039 | 0.0378481313972862 | 0.0318971673411094

2026-10-28 | 2026-10-29 | 0.039504997620181 | 0.4428245682012681 | 0.0017888359008258 | -0.0029284173039308 | -0.0114075997569482 | 5.8 | 0 | 1 | 0.4146902177547332 | 0 | 0.0991776725641664 | 0.0027410914527785 | 0.1226015449788187

2026-11-19 | 2026-11-20 | 0.0399568034557233 | -0.1707710725714654 | 0.0012316571791901 | 0.0027989007759877 | 0.0083058176567523 | 3 | 1 | 0 | 0.405518211820883 | 0 | -0.0437146092865231 | 0.0509626274065685 | 0.0391845979614948

```

### 接回 · 4行 × 11列

```text

提示 | 卖日 | 卖价 | 触发日 | 买日 | 买价 | 相隔 | 买回股 | 增股 | 余款 | 相对不卖元

2026-09-10 | 2026-09-11 | 42.01 | 2026-09-24 | 2026-09-28 | 40.38 | 10 | 5100 | 100 | 3819.78039999996 | 7857.78039999996

2026-10-28 | 2026-10-29 | 40.13 | 2026-11-25 | 2026-11-26 | 43.85 | 20 | 4500 | -500 | 3045.586249999993 | -18879.41375000001

2026-11-19 | 2026-11-20 | 44.15 | 2026-11-30 | 2026-12-01 | 42.4 | 7 | 5100 | 100 | 4202.979499999987 | 8442.979499999987

```

### 因子定义 · 14行 × 3列

```text

编号 | 名称 | 定义

P01 | 5分钟保持 | 近5日每天前42根中选相对量最大同向根且至少1.5倍，原根开盘至下一根收盘的方向收益均值

P02 | 30分钟保持 | 同一冲击根开盘到再过6根收盘，午休按交易时间跳过

P03 | 次日保持 | 最近5个已成熟日的冲击根开盘到下一个交易日收盘，使用复权价

P04 | 冲击不对称 | 近5日同向与反向单位相对成交量的绝对收益差均值

P05 | 推动效率变化 | 同向收益合计除以同向相对量合计，近2日均值减之前3日均值

P06 | 创新高用量 | 超过此前6根最高收盘的五分钟平均相对量，近2日减之前3日，无突破记0

P07 | 创新低用量 | 低于此前6根最低收盘的五分钟平均相对量，近2日减之前3日，无突破记0

P08 | 恢复时间 | 每天前42根中最大逆向根恢复半幅所需根数均值，6根未恢复记7，无逆向记0

P09 | 二次冲高失败 | 12根高点后6根回落，再6根收复至少一半但未触前高且尾收弱于中点，24根滑窗发生率的5日均值

P10 | 二次下探失败 | 对价格取负后使用P09的对称条件

P11 | 效率与市场交互 | 前同向效率减本段效率，乘沪深300二十日收益和方向符号

P12 | 组合决策 | 基准与P01至11共同进入固定正则逻辑回归，按训练样本标准化截正负5，L2惩罚0.1N

备注 | 方向和缺失 | 上行波段为正，下行为负。前3项无合格冲击记零。相对量除以前20天同时段中位，冲击含原根。表中J对应P

```

### 过滤 · 85行 × 20列

```text

时段 | 样本 | 方向 | 方法 | 原数 | 放行 | 命中 | 误报 | 挡错 | 漏对 | 放行胜率 | 放行均值 | 每次净值 | 增量 | 五日净值 | 最大有利 | 最大不利 | 先有利 | 避免损失 | 漏掉收益

日线历史 | 20股 | 全部 | all | 3766 | 3766 | 1845 | 1921 | 0 | 0 | 0.4899097185342538 | -0.0016179485156222 | -0.0016179485156222 | 0 | -0.0018122581130408 | 0.0587436736487428 | 0.060590371409067 | 0.4328199681359532 | 0 | 0

日线历史 | 20股 | 底 | all | 1847 | 1847 | 928 | 919 | 0 | 0 | 0.5024363833243097 | 0.0066802398108164 | 0.0066802398108164 | 0 | 0.0033324014304594 | 0.065165419425678 | 0.0506086936704848 | 0.4461288576069301 | 0 | 0

```

### 股数 · 15行 × 12列

```text

时段 | 规则 | 原数 | 放行 | 增股次数 | 持平次数 | 减股次数 | 平均增股 | 平均差率 | 中位差率 | 每原信号贡献 | 平均等待

十年 | 全部 | 131 | 131 | 75 | 11 | 45 | -96.9465648854962 | -0.0081909570714754 | 0.0303255294117646 | -0.0081909570714754 | 11.43511450381679

十年 | G | 131 | 49 | 31 | 4 | 14 | -16.3265306122449 | 0.0092546657232839 | 0.0354811734715462 | 0.0034616688583275 | 11.20408163265306

```

### 检验 · 31行 × 12列

```text

样本 | 因子 | 项目 | 条数 | 对照 | 新值 | 改善股 | 改善 | 下界 | 上界 | p | Holm

牧原 | I | 过滤 | 49 | -0.0069986099217213 | 0.002295191189774 | 1 | 0.0092938011114953 | -0.0021173642895467 | 0.0201489231206752 | 0.0483903219356128 | 1

20股 | J04 | 概率 | 1048 | 0.2536960136910401 | 0.2532995017884353 | 14 | 0.0015629410050079 | -0.0003065175033074 | 0.0035953934539833 | 0.0595880823835233 | 1

```

### 逐股 · 295行 × 11列

```text

时段 | 代码 | 股票 | 行业 | 方法 | 原数 | 放行 | 原均值 | 每次净值 | 增量 | 放行胜率

日线历史 | 000630 | 铜陵有色 | 金属 | all | 165 | 165 | 0.0064679265434571 | 0.0064679265434571 | 0 | 0.5333333333333333

日线历史 | 000876 | 新希望 | 养殖 | all | 163 | 163 | -0.0072833130869094 | -0.0072833130869094 | 0 | 0.5460122699386503

```

### 同数量 · 23行 × 10列

```text

样本 | 方向 | 方法 | 次数 | 保留均值 | 随机均值 | 差额 | 下界 | 上界 | 随机不差比例

牧原 | 全部 | B | 22 | -0.0034893876476976 | -0.0061633922185619 | 0.0026740045708642 | -0.0148238398629658 | 0.0030819993569468 | 0.2795440911817636

牧原 | 全部 | G | 20 | -0.0072983725787595 | -0.0042587057655123 | -0.0030396668132471 | -0.0188641850472349 | 0.0101410005541183 | 0.6640671865626875

```

### 案例顶 · 18行 × 17列

```text

预警日 | 执行日 | 到期日 | 后5日股价 | 后10日股价 | 净反转 | 最大有利 | 最大不利 | 效率变化 | 五分钟保持 | 半小时保持 | 次日保持 | 恢复根数 | F概率 | G | I | F

2025-09-03 | 2025-09-04 | 2025-09-17 | 0.0102135561745588 | 0.0434540389972142 | -0.0449540389972142 | 0.033983286908078 | 0.1082636954503248 | 0.3419404455624686 | 0.0029606223154794 | 0.0011390206518343 | -0.0075933641288365 | 4.2 | 0.4857047444630121 | 0 | 0 | 0

2025-09-16 | 2025-09-17 | 2025-09-30 | -0.0721757322175731 | -0.0760111576011157 | 0.0745111576011157 | 0.1096582984658297 | 0.0038354253835426 | 0.0488637268914484 | 0.0115665786939714 | 0.0135743042928993 | 0.022276732503222 | 4.8 | 0.4697417730425978 | 0 | 0 | 0

```

### 排除复核 · 56行 × 11列

```text

时段 | 样本 | 方向 | 方法 | 保留 | 数量 | 正确率 | 十日净值 | 五日净值 | 最大有利 | 最大不利

日线全部 | 牧原 | 顶 | G | 0 | 82 | 0.4268292682926829 | -0.0212339623233883 | -0.009255130875249 | 0.0570599401127306 | 0.082689249517829

日线全部 | 牧原 | 顶 | G | 1 | 49 | 0.4285714285714285 | -0.0077023028434272 | -0.0034193040073961 | 0.0508633772006139 | 0.0652718081349026

```

### 训练 · 17行 × 7列

```text

年 | 留出行业 | 训练数 | 股票数 | 末次退出 | 预测数 | 历史正例

2023 | 养殖 | 896 | 15 | 2022-12-30 | 99 | 0.5122767857142857

2023 | 煤炭 | 855 | 15 | 2022-12-30 | 95 | 0.519298245614035

```

### 逐次接回 · 132行 × 17列

```text

信号 | 卖日 | 卖价 | 买日 | 买价 | 等待 | 买回 | 不卖股 | 增股 | 余款 | 分红差 | 相对元 | 差率 | G | I | F | 全部

2017-02-03 | 2017-02-06 | 23.6 | 2017-03-06 | 25.71 | 20 | 4500 | 5000 | -500 | 2081.837249999994 | 0 | -10773.16275000001 | -0.0838052333722287 | 1 |  |  | 1

2017-02-27 | 2017-02-28 | 26.02 | 2017-03-28 | 27.92 | 20 | 4600 | 5000 | -400 | 1421.560599999981 | 0 | -9746.43940000002 | -0.0698169011461319 | 1 |  |  | 1

```

### 跨股检查 · 85行 × 12列

```text

时段 | 口径 | 代码 | 名称 | 行业 | 保留 | 拦截 | 全量均值 | 保留均值 | 拦截均值 | 分组差 | 过滤增量

十年 | 全量 | 000630 | 铜陵有色 | 金属 | 53 | 43 | -0.0025899705024707 | -0.0133933885980187 | 0.0107258704059953 | -0.0241192590040141 | -0.004804296119352

十年 | 全量 | 000876 | 新希望 | 养殖 | 39 | 51 | -0.0019059596953968 | -0.003946028633041 | -0.0003459069783747 | -0.0036001216546663 | 0.0001960139544123

```

### 分布 · 50行 × 3列

```text

信号 | 增股 | 相对元

2020-05-27 | -1000 | -74184.22125

2017-12-18 | -800 | -47989.03060000001

```

## 来源与复核

原研究包 `Muyuan_R29.zip` SHA256 `c7cd2a3b3bcd9b03e8285e794e5fc782d28e8cdb12b343e60b6a1fd39dbb3879`

原表 `Muyuan_R29.xlsx` SHA256 `19452ba5c14f98d52eae598673ea2bad434b4fa13ac978c6833f91aa15519951`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README29.txt

````text
牧原股份  /  R29   价格冲击与 2% 反向预警                                   2026年12月18日
结论    G效率下降保留9月10日、11月19日，拦截10月28日。这个条件在R28已看过三例。I和F均未做到。30项主检验均未过Holm 5%。不启用自动交易。
代价    牧原日线已回补的131次独立模拟中，G放行49次。31次增股平均多177股，14次减股平均少450股，4次持平。计入现金与分红后的差率和实股变化需分开。
时间    2016-12-09至2026-12-10。日线历史截至2025-08-29成熟。主期从2023年起，同一成熟上限。此后案例单列。模型每年重训，已知案例不算独立验证。
样本    牧原五分钟从2020-09-01，有1521日共73008根。20股统一从2020-09开始使用，最迟2026-08-06。均需20日同时段基准及5日特征。固定股票有幸存偏差。
预警    收盘逆向5%确认并切换波段。未切换时逆向2%提示，严格创新极值后可再提示，段内冷却5整日。直接跳过5%的那天先转段。保留未完成段内已知信号。
字典    all全部保留。G本段至极值的单位相对成交额推动效率低于前一同向波段。I要求30分钟及次日保持均不为正且均有观测。GI取交集。B日线基准，F完整模型。
训练    每次用其他三个行业15股，排除牧原。训练十日结果严格在测试年前成熟。B含方向、趋势、回吐、波动、5及20日方向收益、相对额、推动效率与衰减。
判定    B、F预测扣费有利概率大于50%即放行。顶侧为次开至第10日收盘股价收益取负，底侧取正，再扣0.15%。正为有效。该标签不等于识别极值或一定能接回。
过滤    挡错为拦截无效，漏对为拦截有效。放行均值仅计放行，每次净值按全部原预警平均，未行动记0。最大有利、不利为10日内日线理论极值，非可保证成交空间。
检验    概率列比较Brier均方误差，改善为1减新误差除原误差。过滤改善为每原预警净差额。60交易日循环块同步5000次，单侧，30项共同Holm。区间未校正。
诊断    同数量页在每股、年、方向内随机保留同样数量5000次，随机不差比例未校正。排除复核去三例，按保留或拦截分组。诊断不用于反转信号或重选阈值。
股数    每次独立模拟次开卖5000股，净卖款买整手。复权收盘跌3%次开买回，最迟卖后第20个交易日开盘，限价顺延。逐次接回含已提前成熟的尾部信号，非连续资金曲线。
费用    股数回放按佣金万2.5最低5元、滑点万2、卖税2023-08-28前千一此后万五模拟。送转和税前分红在不卖对照端计入。未计过户、股息税、冲击排队。
跨股    跨股检查按复权开盘、0.15%费用和连续份额，必须有完整20日观察，牧原因此仅130例。去重为逐股按原预警先后跳过持有窗口内事件，非生产账户。
复算    Python安装requirements.txt，执行bash run.sh。R28输入及规则沿用。数据版本与拼接见data_notes.md和source.txt。未改ALR或AQL。所有历史均被多轮研究。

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

### protocol29.txt

````text
R29 价格冲击与2%预警。冻结R28逐日面板的rule，5%收盘转段优先，同段预警后冷却5个完整交易日；不筛未来已确认段。历史2016-12-09至2025-08-29，按结果成熟截断。统一分钟从2020-09-01，取20日同时段中位量预热后可用信号。2023年起每年滚动，严格按退出日早于年初，用其他三行业15股训练，牧原不入训练；已知2025-09起案例单列，2026模型仍按年更新。次开到第10日收盘为主，5日辅助。顶侧用负收益模拟减仓回避，底侧用正收益模拟接回，扣0.15%双边摩擦。正为有效，非正为错误，忽略资金重叠。另列先涨跌3%收盘、最大有利和不利。过滤收益按原始事件数，跳过记0。
量价沿波段方向定向。5分钟相对量为本根量/前20天同一时刻中位量。近5日找每天原方向相对量最大的五分钟冲击，仅在前42根选，最小1.5倍。P01、02、03为冲击后5、30分钟及次日收盘保持（含冲击、相对原根开盘、次日只用已完成），无合格记0。P04近5日正负冲击不对称，P05同向单位相对量效率最近2日对前3日变化，P06、07突破此前6根收盘高低所需相对量最近2日相对前3日变化，P08日内最强逆向冲击后半幅恢复耗时，P09、10首次触顶或触底后再次挑战失败，P11上一轮同向效率差与沪深300二十日方向收益交互。P12为完整分类器。
基准B含方向、趋势、相对回吐、日线波动、同向5/20日涨跌、相对额、波段效率和效率差。逐项加11因子与完整F对B，训练标准化截5，logit惩罚0.1N。阈值固定为扣费正概率>0.5。预设规则G=当前效率低于前一同向波段（已看三案例，仅反证），独立I=30分钟和次日平均保持均不大于0且两项都有事件。G与I交集作诊断。F、G、I各与全留比较单次净增益，均在同分钟测试窗；12项Brier+3项净增益，分牧原与20股共30项Holm。60日同步循环块5000次单侧。样本稀少不作交易依据。不调参。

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

### audit.py

````python
from make import *
x=pd.read_csv('pred.csv',dtype={'code':str});hist=x[x.end10.le(cut)]
targets=['2026-09-10','2026-10-28','2026-11-19']
s=pd.read_csv('signals.csv',dtype={'code':str})
z=x[(x.code==T)&(x.side==1)&(x.date>cut)&x.end10.notna()].copy()
z['delta']=z.eff/(z.eff+z.decay)-1
print(z[['date','ret10','G','I','F','delta']].round(4))
z[['date','entry','end10','ret5','ret10','net10','space','risk','delta','J01','J02','J03','J08','pF','G','I','F']].to_csv('案例顶.csv',index=False)
# Additional test of signal quality compared with same-size random selection within stock, year and side.
rows=[]
for sample,w in [('牧原',hist[hist.code==T]),('20股',hist[hist.code!=T]),('牧原案例外',z[~z.date.isin(targets)])]:
 for side,v in [('全部',w),('顶',w[w.side==1])]:
  for k in ['B','G','I','F']:
   rng=np.random.default_rng(29);total=np.zeros(5000);n=0
   for _,g in v.groupby(['code',v.date.str[:4],'side']):
    m=int(g[k].sum());n+=m
    if m:total+=g.net10.values[rng.random((5000,len(g))).argsort(1)[:,:m]].sum(1)
   if not n:continue
   obs=(v.net10*v[k]).sum()/n;null=total/n
   rows.append([sample,side,k,n,obs,null.mean(),obs-null.mean(),*np.quantile(null,[.025,.975]),(1+(null>=obs).sum())/5001])
r=pd.DataFrame(rows,columns='样本 方向 方法 次数 保留均值 随机均值 差额 下界 上界 随机不差比例'.split());print(r.round(4));r.to_csv('同数量.csv',index=False)
rows=[]
for period,w in [('日线全部',s[s.end10.notna()]),('主期',hist),('案例不含三日',x[x.date.gt(cut)&x.end10.notna()&~x.date.isin(targets)])]:
 for sample,v in [('牧原',w[w.code==T]),('20股',w[w.code!=T])]:
  for side,g in [('顶',v[v.side==1]),('底',v[v.side==-1])]:
   for k in ['G'] if period=='日线全部' else ['G','F','I']:
    for val,h in g.groupby(k):
     rows.append([period,sample,side,k,int(val),len(h),h.win.mean(),h.net10.mean(),h.net5.mean(),h.space.mean(),h.risk.mean()])
r=pd.DataFrame(rows,columns='时段 样本 方向 方法 保留 数量 正确率 十日净值 五日净值 最大有利 最大不利'.split());r.to_csv('排除复核.csv',index=False);print(r[r.样本=='牧原'].round(4).tail(12))
# Additional 3% close then next open, force after 20, separate 5000-share parcels
d=pd.read_csv('daily.csv',index_col=0);out=[]
for day in targets:
 i=d.index.get_loc(day)+1;price=d.open.iat[i];budget=price*5000*(1-.00095)
 for j in range(i,min(i+20,len(d)-1)):
  if d.close.iat[j]*d.factor.iat[j]<=.97*price*d.factor.iat[i] or j==i+19:
   u=j+1;p=d.open.iat[u];lots=int(budget/(p*1.00045*100))*100;rest=budget-lots*p*1.00045
   assert d['div'].iloc[i:u+1].sum()==0 and price>round(.9*d.ref.iat[i],2) and p<round(1.1*d.ref.iat[u],2)
   out.append([day,d.index[i],price,d.index[j],d.index[u],p,u-i,lots,lots-5000,rest,(lots-5000)*p+rest]);break
r=pd.DataFrame(out,columns='提示 卖日 卖价 触发日 买日 买价 相隔 买回股 增股 余款 相对不卖元'.split());print(r.to_string(index=False));r.to_csv('接回.csv',index=False)

````

### book.py

````python
import pandas as pd,numpy as np,xlsxwriter as xl
b=xl.Workbook('Muyuan_R29.xlsx');h=b.add_format(dict(bg_color='#153A51',font_color='white',bold=True,valign='vcenter'))
pct=b.add_format({'num_format':'0.000%;[Red]-0.000%;0.000%'});num=b.add_format({'num_format':'0.00000'});amt=b.add_format({'num_format':'#,##0.00'})
s=b.add_worksheet('导读');s.set_column(0,0,126);s.hide_gridlines(2)
for i,line in enumerate(open('README29.txt')):
 s.set_row(i,36);s.write(i,0,line.strip(),h if not i else b.add_format(dict(text_wrap=True,valign='vcenter',bg_color=['#EBF6F6','#F6FAFD'][i%2])))
d=pd.read_csv('逐次接回.csv');d=d[d.G==1].sort_values('增股');d[['信号','增股','相对元']].to_csv('分布.csv',index=False)
n=pd.read_csv('三例.csv');n['效率变化']=n.eff/(n.eff+n.decay)-1
n[['date','entry','pull','效率变化','J01','J02','J03','J08','G','I','pF','F','ret10','space','risk']].to_csv('三例对照.csv',index=False)
cn=dict(date='预警日',entry='执行日',end10='到期日',pull='回落',J01='五分钟保持',J02='半小时保持',J03='次日保持',J08='恢复根数',pF='F概率',ret10='后10日股价',space='最大有利',risk='最大不利',delta='效率变化',ret5='后5日股价',net10='净反转')
for name in '三例对照 接回 dictionary 过滤 股数 检验 逐股 同数量 案例顶 排除复核 训练 逐次接回 跨股检查 分布'.split():
 d=pd.read_csv(name+'.csv',dtype={'代码':str}).rename(columns=cn);s=b.add_worksheet('因子定义' if name=='dictionary' else name);s.freeze_panes(1,2);s.autofilter(0,0,len(d),len(d.columns)-1);s.set_row(0,26);s.hide_gridlines(2)
 for j,k in enumerate(d):
  s.write(0,j,k,h);s.set_column(j,j,[10,23,107][j] if name=='dictionary' else 16)
  fmt=None
  if d[k].dtype.kind=='f':
   fmt=num if k in '恢复根数 p Holm I F 平均等待 平均增股 对照 新值'.split() else amt if k in '卖价 买价 余款 相对不卖元 相对元 分红差'.split() else pct
  s.write_column(1,j,d[k].astype(object).where(d[k].notna(),None).tolist(),fmt)
 if name=='分布':
  c=b.add_chart({'type':'column'});c.add_series({'values':[name,1,1,len(d),1],'fill':{'color':'#16887A'},'invert_if_negative':True,'invert_if_negative_color':'#BD5442','gap':22})
  c.set_title({'name':'牧原  |  效率规则放行的49次独立回补，按增股数排序'});c.set_y_axis({'name':'相对不卖的股数变化'});c.set_x_axis({'label_position':'none'});c.set_legend({'none':True});c.set_size({'width':830,'height':330});b.get_worksheet_by_name('导读').insert_chart(17,0,c)
b.close()

````

### evaluate.py

````python
from make import *
from sklearn.metrics import roc_auc_score
pred=pd.read_csv('pred.csv',dtype={'code':str});raw=pd.read_csv('signals.csv',dtype={'code':str})
for v in [pred,raw]:v['all']=1;v['sample']=np.where(v.code==T,'牧原','20股');v['type']=np.where(v.side==1,'顶','底')
v=pred[(pred.code==T)&pred.date.isin(['2026-09-10','2026-10-28','2026-11-19'])].copy()
print(v.T.to_string());assert len(v)==3
v.to_csv('三例.csv',index=False)
def boot(g,d):
 y=pd.Series(d,index=g.index).groupby(g.date).sum().reindex(M.loc['2023-01-03':cut].index,fill_value=0).values
 n=len(y);cum=np.r_[0,np.cumsum(np.r_[y,y[:60]])];ids=np.random.default_rng(29).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-np.arange(ids.shape[1])*60)
 bt=(cum[ids+lens]-cum[ids]).sum(1);obs=y.sum()
 return [obs,*np.quantile(bt,[.025,.975]),(1+sum(bt-obs>=obs))/5001]
tests=[];summary=[];stocks=[];cases=[]
for period,w in [('日线历史',raw[raw.end10.le(cut)]),('主期',pred[pred.end10.le(cut)]),('案例',pred[pred.date.gt(cut)&pred.end10.notna()])]:
 for title,g in w.groupby('sample'):
  if period=='主期':
   err=(g.pB-g.win)**2
   for name in P+['F']:
    loss=(g['p'+name]-g.win)**2
    by=(err-loss).groupby(g.code).mean()
    tests.append([title,name,'概率',len(g),err.mean(),loss.mean(),(by>0).sum(),*boot(g,(err-loss)/err.sum())])
   for name in ['G','I','F']:
    delta=(g[name]-1)*g.net10
    tests.append([title,name,'过滤',len(g),g.net10.mean(),(g[name]*g.net10).mean(),(delta.groupby(g.code).mean()>0).sum(),*boot(g,delta/len(g))])
   print(title,'auc',roc_auc_score(g.win,g.pB),roc_auc_score(g.win,g.pF),'naive',(g.win-g.N).pow(2).mean())
  for name in (['all','G'] if period=='日线历史' else ['all','G','I','GI','B','F']):
   for view,q in [('全部',g)]+list(g.groupby('type')):
    a=q[q[name]==1];b=q[q[name]==0]
    summary.append([period,title,view,name,len(q),len(a),int(a.win.sum()),int((1-a.win).sum()),int((1-b.win).sum()),int(b.win.sum()),a.win.mean(),a.net10.mean(),(q.net10*q[name]).mean(),(-b.net10.sum())/len(q),a.net5.mean(),a.space.mean(),a.risk.mean(),(a['first']==1).mean(),-b[b.win==0].net10.sum()/len(q),b[b.win==1].net10.sum()/len(q)])
   for k,q in g.groupby('code'):
    a=q[q[name]==1];stocks.append([period,k,U.loc[k,1],U.loc[k,2],name,len(q),len(a),q.net10.mean(),(q[name]*q.net10).mean(),((q[name]-1)*q.net10).mean(),a.win.mean()])
s=pd.DataFrame(summary,columns='时段 样本 方向 方法 原数 放行 命中 误报 挡错 漏对 放行胜率 放行均值 每次净值 增量 五日净值 最大有利 最大不利 先有利 避免损失 漏掉收益'.split());s.to_csv('过滤.csv',index=False)
print(s[(s.方向=='全部')|((s.时段=='主期')&(s.样本=='牧原')&(s.方法.isin(['all','G','I','F'])))].iloc[:,:14].round(4).to_string(index=False))
q=pd.DataFrame(tests,columns='样本 因子 项目 条数 对照 新值 改善股 改善 下界 上界 p'.split()).sort_values('p')
assert len(q)==30
q['Holm']=(q.p*np.arange(len(q),0,-1)).cummax().clip(upper=1)
q.to_csv('检验.csv',index=False);print(q.round(5).to_string(index=False))
pd.DataFrame(stocks,columns='时段 代码 股票 行业 方法 原数 放行 原均值 每次净值 增量 放行胜率'.split()).to_csv('逐股.csv',index=False)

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
from make import *
from sklearn.linear_model import LogisticRegression
x=pd.read_csv('signals.csv',dtype={'code':str});v=x[x.date.ge('2020-09-01')].dropna(subset=B+P)
out=[];ledger=[]
for year in range(2023,2027):
 for group,test in v[v.date.str.startswith(str(year))].groupby('sector'):
  tr=v[(v.sector!=group)&(v.code!=T)&(v.end10<str(year))]
  assert tr.code.nunique()==15 and tr.end10.max()<test.date.min() and not set(tr.code)&set(test.code)
  ledger.append([year,group,len(tr),tr.code.nunique(),tr.end10.max(),len(test),tr.win.mean()])
  test=test.copy()
  for key,cols in [('B',B)]+[(k,B+[k]) for k in P]+[('F',B+P)]:
   mu=tr[cols].mean();sd=tr[cols].std().replace(0,1)
   z=lambda q:((q[cols]-mu)/sd).clip(-5,5).values
   model=LogisticRegression(C=10/len(tr),tol=1e-8,max_iter=400).fit(z(tr),tr.win)
   test['p'+key]=model.predict_proba(z(test))[:,1]
  test['F']=(test.pF>.5).astype(int);test['B']=(test.pB>.5).astype(int);test['N']=tr.win.mean()
  out.append(test)
a=pd.concat(out).sort_values(['date','code']);a.to_csv('pred.csv',index=False)
pd.DataFrame(ledger,columns='年 留出行业 训练数 股票数 末次退出 预测数 历史正例'.split()).to_csv('训练.csv',index=False)

````

### make.py

````python
from features import *
for line in open('lock29'):
 h,k=line.split();assert hashlib.sha256(open(k,'rb').read()).hexdigest()==h
P=['J%02d'%i for i in range(1,12)]
B=['side','trend','pull','vol','r5','r20','amount','eff','decay']
def micro(k,b,stop=None):
 z=np.load(k+'.npz');dt=z['dt'][:stop];o,c,v=[z[i][:stop] for i in ['o','c','v']]
 rv=v/pd.DataFrame(v).shift().rolling(20).median().values
 n=len(dt);ix=np.arange(n);r=c/o-1;w=r*b
 S=lambda a:pd.Series(a,index=dt)
 def avg(y):return S(y).rolling(5).mean()
 def change(y):return S(y).rolling(2).mean()-S(y).shift(2).rolling(3).mean()
 j=np.where(w[:,:42]>0,rv[:,:42],-np.inf).argmax(1)
 good=(rv[ix,j]>=1.5)&(w[ix,j]>0)
 def post(p):return S(np.where(good,b*(p/o[ix,j]-1),np.nan))
 out=pd.DataFrame(index=dt)
 for f,p in [('J01',c[ix,j+1]),('J02',c[ix,j+6]),('J03',np.roll(c[:,-1],-1))]:
  a=post(p)
  if f=='J03':a=a.shift()
  out[f]=a.rolling(5,min_periods=1).mean().fillna(0)
  out['n'+f]=a.rolling(5,min_periods=1).count()
 def imp(y):return np.nansum(np.maximum(y,0),1)/np.maximum(np.sum(np.where(y>0,rv,0),1),1e-8)
 out['J04']=avg(imp(w)-imp(-w));out['J05']=change(imp(w))
 for s,f,f2 in [(1,'J06','J09'),(-1,'J07','J10')]:
  v7=sliding_window_view(c*s,7,axis=1)
  br=v7[:,:,-1]>v7[:,:,:6].max(2)
  price=np.sum(rv[:,6:]*br,axis=1)/np.maximum(1,br.sum(1))
  out[f]=change(price)
  # First 12-bar high, 6-bar retreat, 6-bar rechallenge and a final weak close.
  y=sliding_window_view(c*s,24,axis=1)
  h=y[:,:,:12].max(2);pull=y[:,:,12:18].min(2);again=y[:,:,18:].max(2)
  fail=(pull<h)&(again>=(h+pull)/2)&(again<h)&(y[:,:,-1]<(h+pull)/2)
  out[f2]=avg(fail.mean(1))
 j=w[:,:42].argmin(1);mid=(o[ix,j]+c[ix,j])/2
 ok=b*(c[ix[:,None],j[:,None]+np.arange(1,7)]-mid[:,None])>=0
 out['J08']=avg(np.where(w[ix,j]<0,np.where(ok.any(1),ok.argmax(1)+1,7),0))
 out.loc[dt[:24],:]=np.nan
 return out
def generate():
 x=pd.read_csv('panel.csv.gz',dtype={'code':str}).sort_values(['code','date'])
 orig=pd.read_csv('alerts.csv',dtype={'代码':str})
 rec=[]
 for k,d in D.items():
  q=x[(x.code==k)&(x.rule==1)]
  last={}
  mm={b:micro(k,b) for b in [1,-1]}
  if k==T:
   for b in mm:
    for t in ['2023-04-12','2026-09-10','2026-10-28','2026-11-19']:
     a=mm[b].loc[:t];pd.testing.assert_frame_equal(a,micro(k,b,len(a)))
  c=(d.c*d.f).values;o=(d.o*d.f).values;h=(d.h*d.f).values;l=(d.l*d.f).values
  for r in q.itertuples():
   i=r.i;b=r.side
   if i-last.get(r.born,-999)<=5:continue
   last[r.born]=i
   z=dict(code=k,name=r.name,sector=r.sector,date=r.date,side=b,trend=r.trend,pull=r.pull,vol=r.vol,r5=r.r5,r20=r.r20,amount=r.amount,eff=r.P01,decay=r.P02+r.P03,ext=r.ext,born=r.born,entry=r.next)
   z['G']=int(z['decay']>0);z['J11']=z['decay']*b*M.pct_change(20).at[r.date]
   if r.date in mm[b].index:z.update(mm[b].loc[r.date].to_dict())
   if np.isfinite(z.get('J01',np.nan)):
    z['I']=int(z['J02']<=0 and z['J03']<=0 and min(z['nJ02'],z['nJ03'])>0)
    z['GI']=z['G']*z['I']
   for j in [5,10]:
    if i+j>=len(c):continue
    entry=o[i+1];ret=c[i+j]/entry-1
    z['end'+str(j)]=d.index[i+j];z['net'+str(j)]=-b*ret-.0015;z['ret'+str(j)]=ret
    if j==10:
     z['win']=int(z['net10']>0);sl=slice(i+1,i+11)
     seq=-b*(c[sl]/entry-1);ids=np.flatnonzero(abs(seq)>=.03)
     z['first']=int(np.sign(seq[ids[0]])) if len(ids) else 0
     H=h[sl].max()/entry-1;L=l[sl].min()/entry-1
     z['space']=-L if b==1 else H;z['risk']=H if b==1 else -L
   rec.append(z)
 a=pd.DataFrame(rec)
 # Full-history cooldown versus R28 complete legs
 old=orig[(orig.口径=='分钟')&(orig.模型=='规则')];pairs=set(zip(a.code,a.date))
 assert set(zip(old.代码,old.日期))<=pairs
 a.to_csv('signals.csv',index=False)
 print('raw',len(a),len(old),len(a[a.code==T]))
if __name__=='__main__':generate()

````

### run.sh

````text
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for f in make fit evaluate audit shares book;do python "$f.py";done
sha256sum -c verify

````

### shares.py

````python
from make import *
d=pd.read_csv('daily.csv',index_col=0).loc[:'2026-12-10']
s=pd.read_csv('signals.csv',dtype={'code':str});p=pd.read_csv('pred.csv',dtype={'code':str})
p=p[p.code==T].set_index('date')
def fee(q,v,day,sell=False):
 a=q*v
 return max(5,.00025*a)+a*.0002+(a*(.001 if day<'2023-08-28' else .0005) if sell else 0)
rows=[]
for z in s[(s.code==T)&(s.side==1)].itertuples():
 if pd.isna(z.entry):continue
 i=d.index.get_loc(z.entry);price=d.open.iat[i]
 if price<=round(0.9*d.ref.iat[i],2):continue
 budget=price*5000-fee(5000,price,z.entry,True);old=5000;div=0;due=False
 for j in range(i+1,len(d)):
  div+=old*d['div'].iat[j];old=round(old*d.split.iat[j])
  due=due or (d.close.iat[j-1]*d.factor.iat[j-1]<=.97*price*d.factor.iat[i]) or j-i>=20
  if not due:continue
  v=d.open.iat[j];day=d.index[j]
  if v>=round(d.ref.iat[j]*1.1,2):continue
  n=100*int(budget/(v*100))
  while n*v+fee(n,v,day)>budget:n-=100
  rest=budget-v*n-fee(n,v,day)
  value=(n-old)*v+rest-div
  rows.append([z.date,z.entry,price,day,v,j-i,n,old,n-old,rest,div,value,value/(old*v+div),z.G,z.I,p.F.get(z.date,np.nan)])
  break
x=pd.DataFrame(rows,columns='信号 卖日 卖价 买日 买价 等待 买回 不卖股 增股 余款 分红差 相对元 差率 G I F'.split())
x['全部']=1;x.to_csv('逐次接回.csv',index=False);print(x.tail(5).to_string(index=False))
rows=[]
for title,w in [('十年',x),('早期',x[x.买日<=cut]),('主期',x[(x.买日<=cut)&x.F.notna()]),('案例',x[x.信号>cut]),('去三例',x[~x.信号.isin(['2026-09-10','2026-10-28','2026-11-19'])])]:
 for k in (['全部','G','I','F'] if title in ['主期','案例'] else ['全部','G']):
  v=w[w[k]==1];rows.append([title,k,len(w),len(v),(v.增股>0).sum(),(v.增股==0).sum(),(v.增股<0).sum(),v.增股.mean(),v.差率.mean(),v.差率.median(),v.差率.sum()/len(w),v.等待.mean()])
r=pd.DataFrame(rows,columns='时段 规则 原数 放行 增股次数 持平次数 减股次数 平均增股 平均差率 中位差率 每原信号贡献 平均等待'.split());r.to_csv('股数.csv',index=False);print(r.round(4).to_string(index=False))
print(x[x.G==1].nsmallest(5,'增股').to_string(index=False))
pairs=[]
for k,w in s[s.side==1].groupby('code'):
 d=D[k];c=(d.c*d.f).values;o=(d.o*d.f).values
 last=-1
 for z in w.itertuples():
  if pd.isna(z.entry):continue
  i=d.index.get_loc(z.entry)
  if i+20>=len(c):continue
  js=np.flatnonzero(c[i:i+20]<=o[i]*.97)
  j=i+(js[0]+1 if len(js) else 20)
  pairs.append([k,z.name,z.sector,z.date,d.index[j],z.G,.9985*o[i]/o[j]-1,i>last])
  if i>last:last=j
a=pd.DataFrame(pairs,columns='代码 名称 行业 日期 回补 G 等值变化 去重'.split());a.to_csv('跨股回补.csv',index=False)
rows=[]
for period,b in [('十年',a),('早期',a[a.回补<=cut])]:
 for typ,g in [('全量',b),('去重',b[b.去重])]:
  for k,w in g.groupby('代码'):
   yes=w[w.G==1];no=w[w.G==0]
   rows.append([period,typ,k,U.loc[k,1],U.loc[k,2],len(yes),len(no),w.等值变化.mean(),yes.等值变化.mean(),no.等值变化.mean(),yes.等值变化.mean()-no.等值变化.mean(),-no.等值变化.sum()/len(w)])
a=pd.DataFrame(rows,columns='时段 口径 代码 名称 行业 保留 拦截 全量均值 保留均值 拦截均值 分组差 过滤增量'.split());a.to_csv('跨股检查.csv',index=False)
print(a[a.代码==T].to_string(index=False));print(a[a.代码!=T].groupby(['时段','口径']).agg({'保留均值':['mean',lambda z:sum(z>0)],'分组差':['mean',lambda z:sum(z>0)],'过滤增量':['mean',lambda z:sum(z>0)]}).to_string())

````
