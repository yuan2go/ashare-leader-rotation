# R08 · 提前预警和延后确认

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

比较顶底前后覆盖与确认延迟。高覆盖可能只是预警更频繁，需核对误报与可执行性。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 25行 × 10列

```text

牧原股份     08    /    提前预警与延后确认

十年各 68 个收盘顶底。2% 反转规则在顶部后第 2 日、底部后第 1 日最常触发。

正负 5 日覆盖均为 92.6%，但顶信号仅 49.2% 匹配，底信号仅 52.5% 匹配。

七月底重启后，10 月 29 日的过早减仓使账户错过 11 月的上涨。原版收益 17.17%，双向确认 8.77%。

日线 B   /   信号相对收盘极值日的偏移，单位为交易日。每个偏移独立统计。

偏移 | 顶部 | 底部

-5 | 2 | 1

-4 | 2 | 2

-3 | 7 | 5

-2 | 2 | 2

-1 | 3 | 1

0 | 0 | 0

1 | 18 | 29

2 | 24 | 18

3 | 6 | 5

4 | 3 | 2

5 | 2 | 1

十年日线为2016-12-19至2026-12-17，分钟为2020-09-01至2026-12-10，主期为2023—25，案例为2026年至12月10日，主账户从2023-01-03到2026-12-10，七月底从2026-07-31起。各账户起点重置40万元。输入来自第七轮归档，见input/data_notes.md。安装 requirements.txt 后顺序运行 python study.py 和 python report.py。lock8 记录主方案哈希，分时差和盘中极值为追加诊断。

A 收盘距10日极值1%内，顶部收低于当日近似VWAP且阴线成交量超过阳线，底部相反。阴阳按五分钟开收计算，无法区分投资者。B 从最近一次10日新高或低收盘首次反转2%，要求间隔1至5日。C 在B触发日再要求A的分钟条件。B15、B25改用1.5%和2.5%。各规则同侧冷却5日，独立计数。预警可落在极值之后，转弱也可能出现在最终极值之前。

逐顶底及识别表按7%反转事后定义收盘顶底，截止仍未确认的波段不算。偏移指信号日相对极值日的交易日数。各区间内按日期顺序一对一匹配，识别表按正负窗口，逐顶底为正负5日。准确率为匹配数除以信号数，覆盖率为匹配数除以极值数。分时差表各行独立匹配且要求次开在区间内，同一极值可能同时有提前和延后信号，不能相加。次开损失指相对复权收盘极值卖低或买高的比例，未扣费。盘中极值在前一个相反收盘拐点至当次确认日之间按复权最高或最低价搜索，展示未复权报价与附近信号，仅作事后定位。区间边缘存在截断，2026年末可能有未确认事件。2%和7%共用反转路径，高覆盖部分由定义造成。

H+ 分红再投，L 原版影子卖点，A/B/C 按各自顶部减至半仓，均收盘跌3%次开接回，BB 使用B顶和B底，LB 原卖点配B底，后两者不用3%低接。统一最晚第20次开盘回补，等待中不卖。信号收盘可见，次开代理成交，买入日不卖。按整手、模拟10%限价、税前分红送转、佣金万2.5最低5元、单边滑点万2、卖出税费2023-08-28前千1后万5。未计排队、过户费、分红税。等值股含现金，实股不含。未完为还有仓位尚待买回。回撤按收盘权益。单股重复历史探索，未经独立前瞻验证。

```

### 逐顶底 · 934行 × 11列

```text

区间 | 类型 | 模型 | 极值日 | 收盘 | 事后确认日 | 信号日 | 偏移 | 次开日 | 次开价 | 次开损失

主期 | 顶 | A | 2023-02-22 | 50.9 | 2023-03-10

主期 | 顶 | A | 2023-04-04 | 50.66 | 2023-05-04 | 2023-03-31 | -2 | 2023-04-03 | 48.71 | 0.0384919068298459

主期 | 顶 | A | 2023-07-31 | 44.45 | 2023-08-16 | 2023-07-24 | -5 | 2023-07-25 | 43 | 0.0326209223847019

主期 | 顶 | A | 2024-01-02 | 41.5 | 2024-01-10 | 2023-12-28 | -2 | 2023-12-29 | 40.8 | 0.0168674698795181

主期 | 顶 | A | 2024-05-20 | 49.35 | 2024-06-13

主期 | 顶 | A | 2024-07-19 | 45.88 | 2024-07-29

主期 | 顶 | A | 2024-09-30 | 46.31 | 2024-10-09 | 2024-09-25 | -3 | 2024-09-26 | 38.49 | 0.1688620168430145

```

### 盘中极值 · 285行 × 7列

```text

类型 | 模型 | 收盘极值日 | 盘中极值日 | 盘中极值 | 信号日 | 偏移

顶 | B | 2017-03-22 | 2017-03-23 | 28.97 | 2017-03-23 | 0

顶 | B | 2017-04-27 | 2017-04-26 | 28.59 | 2017-04-24 | -2

顶 | B | 2017-07-13 | 2017-07-10 | 31 | 2017-07-17 | 5

顶 | B | 2017-09-01 | 2017-09-01 | 42.99 | 2017-08-29 | -3

顶 | B | 2017-11-20 | 2017-11-21 | 56.09 | 2017-11-22 | 1

顶 | B | 2017-11-29 | 2017-11-29 | 53.2 | 2017-11-22 | -5

顶 | B | 2018-01-23 | 2018-01-23 | 62.88 | 2018-01-29 | 4

```

### 识别 · 109行 × 14列

```text

区间 | 类型 | 模型 | 窗口 | 极值 | 信号 | 命中 | 提前 | 当天 | 延后 | 未匹配 | 覆盖率 | 准确率 | 次开损失中位数

主期 | 顶 | A | 1 | 10 | 21 | 0 | 0 | 0 | 0 | 21 | 0 | 0

主期 | 顶 | A | 3 | 10 | 21 | 3 | 3 | 0 | 0 | 18 | 0.3 | 0.1428571428571428 | 0.0384919068298459

```

### 分时差 · 183行 × 9列

```text

区间 | 类型 | 模型 | 起偏移 | 止偏移 | 极值 | 信号 | 匹配 | 次开损失中位数

十年 | 顶 | B | -5 | -1 | 68 | 128 | 16 | 0.0655863788168681

十年 | 顶 | B | 0 | 0 | 68 | 128 | 0

```

### 账户 · 44行 × 12列

```text

场景 | 模型 | 期末 | 收益 | 回撤 | 均仓 | 卖出 | 正贡献 | 未完 | 实股 | 现金 | 等值股

主账户 | H+ | 401171.75972 | 0.0029293993000001 | -0.4325264929868906 | 0.9956306810482825 | 0 | 0 | 0 | 9000 | 41.7597200000223 | 9000.936946825219

主账户 | L | 367604.62372 | -0.0809884406999998 | -0.4122278328185256 | 0.8444434769223739 | 20 | 12 | 0 | 8200 | 2130.623720000032 | 8247.803987435494

```

### 接回 · 1191行 × 13列

```text

场景 | 模型 | 来源 | 卖日 | 成交时 | 卖价 | 接回日 | 买价 | 等待 | 原因 | 增益 | 相对不卖 | 等值增股

主账户 | L | L | 2023-01-04 | 开盘 | 47.4 | 2023-02-08 | 49.65 | 20 | 到期 | -9593.928749999992 | -0.0244161332099801 | -193.2311933534742

主账户 | L | L | 2023-03-24 | 开盘 | 47.55 | 2023-04-24 | 47.77 | 20 | 到期 | -1241.776000000013 | -0.0032254754363686 | -25.99489219175241

```

### 交易 · 2467行 × 12列

```text

场景 | 模型 | 日期 | 信号 | 成交时 | 来源 | 操作 | 价格 | 变动 | 股数 | 现金 | 费用

主账户 | H+ | 2023-01-03 |  | 开盘 |  | 起始 | 48.24 | 8200 | 8200 | 4253.994400000025 | 178.0056

主账户 | H+ | 2023-05-19 |  | 开盘 |  | 再投 | 42.46 | 100 | 8300 | 2.145200000025397 | 5.8492

```

### 信号 · 958行 × 8列

```text

类型 | 模型 | 信号日 | 收盘 | 近似VWAP | 涨跌量差占比 | 次开日 | 次开价

顶 | A | 2020-11-17 | 72.35 | 72.51265443545107 | -0.1998843709530675 | 2020-11-18 | 72.5

顶 | A | 2020-11-30 | 77 | 77.86259717596892 | -0.3033624969555322 | 2020-12-01 | 77

```

### 净值 · 46616行 × 9列

```text

场景 | 模型 | 日期 | 权益 | 股数 | 现金 | 仓位 | 动作 | 待执行

主账户 | H+ | 2023-01-03 | 393261.9944 | 8200 | 4253.994400000025 | 0.9891827980822548 | 起始 | False

主账户 | H+ | 2023-01-04 | 393425.9944 | 8200 | 4253.994400000025 | 0.9891873072431636 |  | False

```

## 来源与复核

原研究包 `Muyuan_R8.zip` SHA256 `5f1b87f0fda0131da080ea002e8fe7b63a2fe0e819ae666dba6f5fa7066561c8`

原表 `Muyuan_R8.xlsx` SHA256 `64172bc3d4189c8cb1d63475ff95b8cca00508c00943b33dd5619899060dbe2e`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.txt

````text
牧原股份 002714 • 第八轮 | 双向拐点的时差与交易代价
十年日线为2016-12-19至2026-12-17，分钟为2020-09-01至2026-12-10，主期为2023—25，案例为2026年至12月10日，主账户从2023-01-03到2026-12-10，七月底从2026-07-31起。各账户起点重置40万元。输入来自第七轮归档，见input/data_notes.md。安装 requirements.txt 后顺序运行 python study.py 和 python report.py。lock8 记录主方案哈希，分时差和盘中极值为追加诊断。
A 收盘距10日极值1%内，顶部收低于当日近似VWAP且阴线成交量超过阳线，底部相反。阴阳按五分钟开收计算，无法区分投资者。B 从最近一次10日新高或低收盘首次反转2%，要求间隔1至5日。C 在B触发日再要求A的分钟条件。B15、B25改用1.5%和2.5%。各规则同侧冷却5日，独立计数。预警可落在极值之后，转弱也可能出现在最终极值之前。
逐顶底及识别表按7%反转事后定义收盘顶底，截止仍未确认的波段不算。偏移指信号日相对极值日的交易日数。各区间内按日期顺序一对一匹配，识别表按正负窗口，逐顶底为正负5日。准确率为匹配数除以信号数，覆盖率为匹配数除以极值数。分时差表各行独立匹配且要求次开在区间内，同一极值可能同时有提前和延后信号，不能相加。次开损失指相对复权收盘极值卖低或买高的比例，未扣费。盘中极值在前一个相反收盘拐点至当次确认日之间按复权最高或最低价搜索，展示未复权报价与附近信号，仅作事后定位。区间边缘存在截断，2026年末可能有未确认事件。2%和7%共用反转路径，高覆盖部分由定义造成。
H+ 分红再投，L 原版影子卖点，A/B/C 按各自顶部减至半仓，均收盘跌3%次开接回，BB 使用B顶和B底，LB 原卖点配B底，后两者不用3%低接。统一最晚第20次开盘回补，等待中不卖。信号收盘可见，次开代理成交，买入日不卖。按整手、模拟10%限价、税前分红送转、佣金万2.5最低5元、单边滑点万2、卖出税费2023-08-28前千1后万5。未计排队、过户费、分红税。等值股含现金，实股不含。未完为还有仓位尚待买回。回撤按收盘权益。单股重复历史探索，未经独立前瞻验证。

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

### report.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R8.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#163551',14);teal=fmt('#067C78');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份     08    /    提前预警与延后确认',nav)
line(1,'十年各 68 个收盘顶底。2% 反转规则在顶部后第 2 日、底部后第 1 日最常触发。')
line(2,'正负 5 日覆盖均为 92.6%，但顶信号仅 49.2% 匹配，底信号仅 52.5% 匹配。')
line(3,'七月底重启后，10 月 29 日的过早减仓使账户错过 11 月的上涨。原版收益 17.17%，双向确认 8.77%。')
line(5,'日线 B   /   信号相对收盘极值日的偏移，单位为交易日。每个偏移独立统计。',teal)
a=pd.read_csv('分时差.csv');a=a[(a.区间=='十年')&(a.起偏移==a.止偏移)].pivot(index='起偏移',columns='类型',values='匹配').sort_index()
s.write_row(6,0,['偏移','顶部','底部'],teal)
for i,(k,r) in enumerate(a.iterrows(),7):s.write_row(i,0,[str(k),r['顶'],r['底']])
ch=w.add_chart({'type':'column'})
for j,color in [(1,'#D07641'),(2,'#067C78')]:ch.add_series({'name':['摘要',6,j],'categories':['摘要',7,0,17,0],'values':['摘要',7,j,17,j],'fill':{'color':color}})
ch.set_size({'width':605,'height':260});ch.set_legend({'position':'bottom'});s.insert_chart('E7',ch)
for j,t in enumerate(open('README.txt').read().splitlines()[1:],21):
 s.set_row(j,115);s.merge_range(j,0,j,9,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if j%2 else '#F6F8FB'}))
for name in '逐顶底 盘中极值 识别 分时差 账户 接回 交易 信号 净值'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '仓位 收益 回撤 均仓 相对不卖 次开损失 次开损失中位数 涨跌量差占比 覆盖率 准确率'.split() else num if a[c].dtype.kind=='f' else None
  sh.set_column(j,j,26 if c=='信号日' else 18,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
w.close()

````

### study.py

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
rules={};detail=[];stat=[];log=[]
for side,z in [('顶',1),('底',-1)]:
 for model,de in [('A',.02),('B',.02),('C',.02),('B15',.015),('B25',.025)]:
  aa=rules[side,model]=get(cp,z,model[0],de)
  for dt in ['2025-12-31','2026-09-04','2026-11-16']:
   cut=D.get_loc(dt)+1;assert get(cp[:cut],z,model[0],de)==[u for u in aa if u<cut]
  for t in aa:
   if D[t]>=long:log.append([side,model,D[t],cl[t],vw.get(D[t]),imb.get(D[t]),D[t+1] if t+1<n else None,op[t+1] if t+1<n else None])
  for period,st,en in [('主期','2023','2026'),('案例','2026','2026-12-11'),('分钟',short,'2026-12-11'),('十年',long,'2027')]:
   if period=='十年' and model in ['A','C']:continue
   lo=D.searchsorted(st);hi=D.searchsorted(en)
   es=[u for u in events[side] if lo<=u<hi];sig=[u for u in aa if lo<=u<hi]
   for w in [1,3,5]:
    pool=sig.copy();offset=[];cost=[]
    for u in es:
     t=next((i for i in pool if abs(i-u)<=w),None);gap=None
     if t!=None:
      pool.remove(t);offset.append(t-u)
      if t+1<hi:gap=z*(1-O[t+1]/cp[u]);cost.append(gap)
     if w==5:detail.append([period,side,model,D[u],cl[u],D[events[side][u]],D[t] if t else '',t-u if t else None,D[t+1] if t and t+1<hi else '',op[t+1] if t and t+1<hi else None,gap])
    arr=np.array(offset)
    stat.append([period,side,model,w,len(es),len(sig),len(arr),sum(arr<0),sum(arr==0),sum(arr>0),len(pool),len(arr)/len(es) if es else None,len(arr)/len(sig) if sig else None,np.median(cost) if cost else None])
tab=frame(stat,'区间 类型 模型 窗口 极值 信号 命中 提前 当天 延后 未匹配 覆盖率 准确率 次开损失中位数')
ev=frame(detail,'区间 类型 模型 极值日 收盘 事后确认日 信号日 偏移 次开日 次开价 次开损失')
lg=frame(log,'类型 模型 信号日 收盘 近似VWAP 涨跌量差占比 次开日 次开价')
print(tab.query("区间=='主期' and 窗口==5 or 区间=='十年' and 模型=='B'").round(4).to_string(index=False))
print(ev.query("区间=='案例' and 极值日>='2026-07' and 模型 in ['A','B','C']").to_string(index=False))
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
   if nm in ['BB','LB'] and t in rules['底','B']:pending='底部'
   elif nm not in ['BB','LB'] and cp[t]<=refp*.97:pending='低接'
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
for sc,start,stop in [('主账户','2023-01-03',end),('主期','2023-01-03','2025-12-31'),('七月底',jul,end),('分钟',short,end),('十年',long,last)]:
 a,z=D.get_loc(start),D.get_loc(stop)
 shadow,tr=replay(start,stop,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
 for nm in ['H+','L','A','B','C','BB','LB','B15','B25']:
  if sc=='十年' and nm in ['A','C']:continue
  ss=cand if nm in ['H+','L','LB'] else {t+1 for t in rules['顶','B' if nm=='BB' else nm]}
  sim(sc,nm,a,z,ss,1,2)
assert abs(hist['主账户','L'].权益.iloc[-1]-367604.6237)<.01
assert abs(hist['十年','L'].权益.iloc[-1]-4328642.84788)<.01
acc=frame(summary,'场景 模型 成本 间隔 期末 收益 回撤 均仓 卖出 正贡献 未完 实股 现金 等值股').drop(columns=['成本','间隔'])
tx=frame(trades,'场景 模型 成本 间隔 日期 信号 成交时 来源 操作 价格 变动 股数 现金 费用').drop(columns=['成本','间隔'])
rr=frame(rounds,'场景 模型 成本 间隔 来源 卖日 成交时 卖价 接回日 买价 等待 原因 增益 相对不卖 等值增股').drop(columns=['成本','间隔'])
print(acc.query("场景!='分钟' and 模型 not in ['B15','B25']").round(4).to_string(index=False))
print(rr.query("场景=='七月底' and 模型 in ['B','BB','LB']").to_string(index=False))
for nm,data in zip(['识别','逐顶底','信号','账户','交易','接回','净值'],[tab,ev,lg,acc,tx,rr,pd.concat(hist,names=['场景','模型']).reset_index()]):data.to_csv(nm+'.csv',index=False)
# secondary: exact offsets and raw intraday extremes within confirmed swing
by=[];real=[]
for side,z in [('顶',1),('底',-1)]:
 for per,st,en in [('十年',long,'2027'),('分钟',short,'2026-12-11'),('主期','2023','2026')]:
  lo=D.searchsorted(st);hi=D.searchsorted(en)
  es=[u for u in events[side] if lo<=u<hi]
  for model in (['B'] if per=='十年' else ['A','B','C']):
   sig=[t for t in rules[side,model] if lo<=t<hi]
   for left,right in [(-5,-1),(0,0),(1,5)]+[(i,i) for i in range(-5,6) if i]:
    pool=sig.copy();cost=[]
    for u in es:
     t=next((i for i in pool if left<=i-u<=right and i+1<hi),None)
     if t!=None:pool.remove(t);cost.append(z*(1-O[t+1]/cp[u]))
    by.append([per,side,model,left,right,len(es),len(sig),len(cost),np.median(cost) if cost else None])
 arr=(H if z==1 else L).to_numpy()
 for u,v in events[side].items():
  if D[u]<long:continue
  j=max(i for i in events['底' if z==1 else '顶'] if i<u)
  ix=j+np.argmax(z*arr[j:v+1])
  for model in ['A','B','C']:
   if model!='B' and not short<=D[ix]<=end:continue
   hit=[t for t in rules[side,model] if abs(t-ix)<=5]
   real.append([side,model,D[u],D[ix],arr[ix]/d.factor.iloc[ix],','.join(D[t] for t in hit),','.join(str(t-ix) for t in hit)])
by=frame(by,'区间 类型 模型 起偏移 止偏移 极值 信号 匹配 次开损失中位数')
real=frame(real,'类型 模型 收盘极值日 盘中极值日 盘中极值 信号日 偏移')
by.to_csv('分时差.csv',index=False);real.to_csv('盘中极值.csv',index=False)

````
