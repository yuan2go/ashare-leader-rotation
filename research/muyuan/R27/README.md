# R27 · 反弹与回调结束

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

区分弱趋势反弹结束和强趋势回调结束，核对更新信号能否重复计数。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 导读 · 15行 × 1列

```text

牧原股份   /   R27   /   反弹结束与回调结束                                    2026年12月18日

判断    14个主检验均未通过Holm。缩量和回撤深度无法单独区分见顶与洗盘。破前低后反弹在对照股出现收益差，去重并扣除同组行情后明显变弱。

阅读    先看图和波段，再看更新提示。波段页的极值要等价格反向收盘变化达到5%才确认。首次提示若早于最终极值，表示此后又走出新极值，不能当成提前命中。

时间    信号收盘产生，次日开盘至第10日收盘评价。2016-12-09至2025-08-29为历史，要求结果已成熟。之后为已知案例，截至2026-12-10，缺失结果留空。

主检验    过去10日收盘极值至今走出至少2个昨日ATR20，且5日同向。同侧至少隔10日。60日均线相对10天前划分背景。触及顺序用收盘偏离次开1.5个ATR。

方向    下探看反弹，上冲看回落。上冲以负的股价收益近似减仓价值，没有模拟做空。等待仅在前5日内从追踪极值逆向走出0.75个ATR才行动，否则为零。

分组    F1逆背景，F2两日相对同行逆向，F3收盘在反向半区，F4两日平均额低于前三日，F5两日反向五分钟成交量占优，F6同向单位量推动减弱。

统计    组1有、组0无。等待行同批配对。每股每侧两组至少各5条再等权。60日同步循环块重采样5000次，均值差影响函数近似，区间未校正。分场景按事件等权。

探索    5%波段内从收盘极值回撤或反弹满2%发提示。波段页每波只提示一次。更新提示页严格创新高低后允许再提示。平价极值在波段页取最后一次，更新页保留首次。

量价    额比为极值日之后至提示日平均成交额除以前一拐点之后到极值日均额。broken为极值突破上一同类极值，thin为额比小于1，seq分组成立指非首次提示。

验证    失效为随后10日收盘再破提示对应极值。破低检查比较破前低再回升2%与未破前低回升2%。相对差扣其余样本同期次开到第10收盘等权收益。去重逐股跳过已覆盖窗口。

边界    探索项未纳入主检验，案例与历史均反复研究，固定同行存在选择偏差。事件可重叠。扣费列按单次0.15%估计。波段价格为当日原收盘，变化按复权。未模拟整仓。

复算    安装requirements.txt后运行python wave.py、python follow.py、python validate.py、python book.py。前两项会调用run.py。已附图，重画可运行python chart.py，建议安装Noto CJK字体。

数据    沿用R25。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。五分钟从2020-09开始使用，牧原见data_notes.md。

对照    固定20股，行业按universe.csv，港口并入航运。其余股票分钟来自neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。

```

### 波段 · 21行 × 13列

```text

代码 | 方向 | 起点 | 极值日 | 极值价 | 波段涨跌 | 首次提示 | 相差天数 | 确认日 | 确认间隔 | 首次对应极值 | 次开日 | 首次后10日

002714 | 顶 | 2025-08-01 | 2025-09-15 | 58.77 | 0.2829076620825148 | 2025-09-03 | -8 | 2025-09-18 | 3 | 2025-08-26 | 2025-09-04 | 0.0434540389972142

002714 | 底 | 2025-09-15 | 2025-10-22 | 48.7 | -0.1567830515660118 | 2025-10-14 | -6 | 2025-11-03 | 8 | 2025-09-26 | 2025-10-15 | -0.0429754232318781

002714 | 顶 | 2025-10-22 | 2025-11-10 | 51.67 | 0.0609856262833676 | 2025-11-04 | -4 | 2025-11-17 | 5 | 2025-11-03 | 2025-11-05 | -0.0091743119266054

002714 | 底 | 2025-11-10 | 2025-11-21 | 47.89 | -0.073156570543836 | 2025-11-24 | 1 | 2025-11-28 | 5 | 2025-11-21 | 2025-11-25 | -0.0168664905507011

002714 | 顶 | 2025-11-21 | 2025-11-28 | 50.75 | 0.0597201921069117 | 2025-12-01 | 1 | 2025-12-09 | 7 | 2025-11-28 | 2025-12-02 | -0.0060544904137234

002714 | 底 | 2025-11-28 | 2025-12-11 | 47.34 | -0.0671921182266008 | 2025-12-12 | 1 | 2025-12-29 | 12 | 2025-12-11 | 2025-12-15 | -0.0164102564102563

002714 | 顶 | 2025-12-11 | 2026-01-06 | 51.38 | 0.0853400929446557 | 2026-01-08 | 2 | 2026-01-13 | 5 | 2026-01-06 | 2026-01-09 | -0.0894211576846307

```

### 更新提示 · 38行 × 20列

```text

代码 | 名称 | 行业 | 信号日 | 方向 | 起点 | 跟踪极值日 | 前同类极值 | 第几次 | 确认间隔 | 原收盘 | 波段涨跌 | 反向变动 | 额比 | 破前极值 | 缩量 | 结束日 | 随后10日 | 反转收益 | 再破极值

002714 | 牧原股份 | 养殖 | 2025-09-03 | 顶 | 2025-08-01 | 2025-08-26 | 2025-07-23 | 1 | 6 | 53.84 | 0.201920977952412 | -0.0221576462041408 | 1.268813695545833 | 1 | 0 | 2025-09-17 | 0.0434540389972142 | -0.0434540389972142 | 1

002714 | 牧原股份 | 养殖 | 2025-09-10 | 顶 | 2025-08-01 | 2025-09-08 | 2025-07-23 | 2 | 2 | 54.4 | 0.2148002619515387 | -0.0224618149146451 | 0.938444577588553 | 1 | 1 | 2025-09-24 | -0.0180163785259327 | 0.0180163785259327 | 1

002714 | 牧原股份 | 养殖 | 2025-09-16 | 顶 | 2025-08-01 | 2025-09-15 | 2025-07-23 | 3 | 1 | 57.35 | 0.2829076620825148 | -0.0241619874085418 | 1.453341612145644 | 1 | 0 | 2025-09-30 | -0.0760111576011157 | 0.0760111576011157 | 0

002714 | 牧原股份 | 养殖 | 2025-10-14 | 底 | 2025-09-15 | 2025-09-26 | 2025-08-01 | 1 | 6 | 53.7 | -0.107197549770291 | 0.0234419668381933 | 1.133326174428027 | 0 | 0 | 2025-10-28 | -0.0429754232318781 | -0.0429754232318781 | 1

002714 | 牧原股份 | 养殖 | 2025-10-27 | 底 | 2025-09-15 | 2025-10-22 | 2025-08-01 | 2 | 3 | 50.25 | -0.1567830515660118 | 0.0318275154004106 | 0.6710321746401261 | 0 | 1 | 2025-11-10 | 0.0284633757961785 | 0.0284633757961785 | 0

002714 | 牧原股份 | 养殖 | 2025-11-04 | 顶 | 2025-10-22 | 2025-11-03 | 2025-09-15 | 1 | 1 | 49.5 | 0.0511293634496918 | -0.033014260597773 | 1.246975858970522 | 0 | 0 | 2025-11-18 | -0.0091743119266054 | 0.0091743119266054 | 1

002714 | 牧原股份 | 养殖 | 2025-11-11 | 顶 | 2025-10-22 | 2025-11-10 | 2025-09-15 | 2 | 1 | 50.58 | 0.0609856262833676 | -0.0210954131991485 | 1.100167761123835 | 0 | 0 | 2025-11-25 | -0.0115056536401506 | 0.0115056536401506 | 0

```

### 主检验 · 15行 × 10列

```text

样本 | 项目 | 单元 | 组1 | 组0 | 差额 | 下界 | 上界 | p | Holm

对照 | F5 | 16 | 105 | 773 | 0.0100608318228253 | -0.0010992888438217 | 0.0221558825149888 | 0.0503899220155968 | 0.7054589082183563

牧原 | F4 | 2 | 74 | 112 | 0.0249115648896019 | -0.0062029342106172 | 0.0549965293278479 | 0.051989602079584 | 0.7054589082183563

```

### 分场景 · 14行 × 12列

```text

样本 | 背景 | 方向 | 次数 | 反转 | 延续 | 未决 | 确认 | 立即 | 等待 | 立即扣费 | 等待扣费

牧原历史 | 上行 | 上冲 | 57 | 21 | 23 | 13 | 36 | -0.0230732954222369 | -0.0162202092471135 | -0.0245732954222369 | -0.0171675776681662

牧原历史 | 上行 | 下探 | 50 | 14 | 15 | 21 | 26 | 0.012743388966178 | 0.0061713662424811 | 0.011243388966178 | 0.0053913662424811

```

### 案例 · 27行 × 25列

```text

代码 | 名称 | 行业 | 信号日 | 方向 | 背景 | 原收盘 | ATR倍数 | F1 | F2 | F3 | F4 | F5 | F6 | 确认日 | 确认间隔 | 次开日 | 结束日 | 结果 | 立即 | 等待 | 差额 | 已确认 | 立即扣费 | 等待扣费

002714 | 牧原股份 | 养殖 | 2025-09-08 | 上冲 | 上行 | 55.65 | 2.589448150394176 | 0 | 0 | 0 | 1 | 0 | 1 | 2025-09-10 | 2 | 2025-09-11 | 2025-09-22 | 延续 | 0.0373831775700934 | 0.0252957233848953 | -0.012087454185198 | 1 | 0.0358831775700934 | 0.0237957233848953

002714 | 牧原股份 | 养殖 | 2025-09-19 | 下探 | 上行 | 54.38 | 2.075159536752543 | 1 | 0 | 1 | 1 | 0 | 0 |  |  |  | 2025-10-13 | 未决 | -0.0137444279346211 | 0 | 0.0137444279346211 | 0 | -0.0152444279346211 | 0

```

### 分股 · 270行 × 11列

```text

样本 | 项目 | 代码 | 股票 | 行业 | 方向 | 组1 | 组0 | 均值1 | 均值0 | 差额

牧原 | F1 | 002714 | 牧原股份 | 养殖 | 上冲 | 42 | 57 | -0.027408362049614 | -0.0230732954222369 | -0.004335066627377

牧原 | F1 | 002714 | 牧原股份 | 养殖 | 下探 | 50 | 37 | 0.012743388966178 | 0.0195812050502191 | -0.0068378160840411

```

### 转折表现 · 7行 × 8列

```text

区间 | 方向 | 次数 | 破极值率 | 方向正确率 | 股价均值 | 股价中位 | 扣费反转

牧原 | 底 | 92 | 0.4130434782608695 | 0.5760869565217391 | 0.0233554424960429 | 0.0126505099889471 | 0.0218554424960429

牧原 | 顶 | 91 | 0.5604395604395604 | 0.4725274725274725 | 0.0185145713706147 | 0.0101644797634448 | -0.0200145713706147

```

### 更新分组 · 25行 × 9列

```text

样本 | 条件 | 类型 | 成立 | 次数 | 失效 | 比较收益 | 中位数 | 方向正确

牧原 | broken | 底 | 0 | 76 | 0.4473684210526316 | 0.0174808381966829 | 0.0022715723668267 | 0.5131578947368421

牧原 | broken | 底 | 1 | 53 | 0.3773584905660377 | 0.0262996030573261 | 0.0171370967741935 | 0.6226415094339622

```

### 破低检查 · 169行 × 14列

```text

组 | 时段 | 代码 | 股票 | 行业 | 过滤 | 破低数 | 未破数 | 破低收益 | 未破收益 | 收益差 | 相对差 | 破低失败 | 未破失败

牧原 | 历史 | 002714 | 牧原股份 | 养殖 | 全部 | 53 | 76 | 0.0262996030573261 | 0.0174808381966829 | 0.0088187648606431 | -0.0017710977834915 | 0.3773584905660377 | 0.4473684210526316

牧原 | 历史 | 002714 | 牧原股份 | 养殖 | 去重 | 38 | 55 | 0.0176678803318685 | 0.0275787249024905 | -0.009910844570622 | -0.0121135806236749 | 0.4210526315789473 | 0.4545454545454545

```

### 涨幅检查 · 9行 × 8列

```text

样本 | 期间 | 涨满一成 | 次数 | 平均收益 | 收益中位 | 再创新高 | 下跌比例

牧原 | 历史 | 0 | 62 | 0.0123123585163077 | 0.0124922296137538 | 0.532258064516129 | 0.4677419354838709

牧原 | 历史 | 1 | 84 | 0.0172755863677759 | 0.0155699097145666 | 0.5595238095238095 | 0.4285714285714285

```

## 来源与复核

原研究包 `Muyuan_R27.zip` SHA256 `d7d4bf2f7873ef5aefdd6687dcdf62cd3e8214498721dc26db57af11905e4215`

原表 `Muyuan_R27.xlsx` SHA256 `498bff803582f7fb36b9a96292ae415405c7509a69901826f35e8ecd84a1a875`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README27.txt

````text
牧原股份   /   R27   /   反弹结束与回调结束                                    2026年12月18日
判断    14个主检验均未通过Holm。缩量和回撤深度无法单独区分见顶与洗盘。破前低后反弹在对照股出现收益差，去重并扣除同组行情后明显变弱。
阅读    先看图和波段，再看更新提示。波段页的极值要等价格反向收盘变化达到5%才确认。首次提示若早于最终极值，表示此后又走出新极值，不能当成提前命中。
时间    信号收盘产生，次日开盘至第10日收盘评价。2016-12-09至2025-08-29为历史，要求结果已成熟。之后为已知案例，截至2026-12-10，缺失结果留空。
主检验    过去10日收盘极值至今走出至少2个昨日ATR20，且5日同向。同侧至少隔10日。60日均线相对10天前划分背景。触及顺序用收盘偏离次开1.5个ATR。
方向    下探看反弹，上冲看回落。上冲以负的股价收益近似减仓价值，没有模拟做空。等待仅在前5日内从追踪极值逆向走出0.75个ATR才行动，否则为零。
分组    F1逆背景，F2两日相对同行逆向，F3收盘在反向半区，F4两日平均额低于前三日，F5两日反向五分钟成交量占优，F6同向单位量推动减弱。
统计    组1有、组0无。等待行同批配对。每股每侧两组至少各5条再等权。60日同步循环块重采样5000次，均值差影响函数近似，区间未校正。分场景按事件等权。
探索    5%波段内从收盘极值回撤或反弹满2%发提示。波段页每波只提示一次。更新提示页严格创新高低后允许再提示。平价极值在波段页取最后一次，更新页保留首次。
量价    额比为极值日之后至提示日平均成交额除以前一拐点之后到极值日均额。broken为极值突破上一同类极值，thin为额比小于1，seq分组成立指非首次提示。
验证    失效为随后10日收盘再破提示对应极值。破低检查比较破前低再回升2%与未破前低回升2%。相对差扣其余样本同期次开到第10收盘等权收益。去重逐股跳过已覆盖窗口。
边界    探索项未纳入主检验，案例与历史均反复研究，固定同行存在选择偏差。事件可重叠。扣费列按单次0.15%估计。波段价格为当日原收盘，变化按复权。未模拟整仓。
复算    安装requirements.txt后运行python wave.py、python follow.py、python validate.py、python book.py。前两项会调用run.py。已附图，重画可运行python chart.py，建议安装Noto CJK字体。
数据    沿用R25。日线CryUshio/ashare-market-base aca15d635487af438d73de9f90e82666900d7399。五分钟从2020-09开始使用，牧原见data_notes.md。
对照    固定20股，行业按universe.csv，港口并入航运。其余股票分钟来自neigezhu/china-a-share-1min-ohlcv ba589a11534825044fe5a6b84838f50ba8d8d188。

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
R27 目标是局部波动反转。牧原历史2016-12-09起，20只固定周期股同规则。历史评价终点2025-08-29。此后牧原为已知案例，截至共同日线2026-12-10。分钟自2020-09-01统一启用。仅价格成交量。无训练和阈值搜索。
每个收盘用此前10日最低收盘到今天涨满2个昨日ATR20且5日涨为上冲，反向为下探。同向间隔至少10个交易日，反向可以重叠。60日均线较10日前方向界定背景。两类重点为下降背景上冲、上升背景下探。其余同向也保留。用次开至第10日收盘反原方向的简单收益评价，正为反转获益，顶侧为回避下跌，非做空。另列先反向或顺向达到1.5个昨日ATR的收盘，未碰为未决。
只在上冲或下探触发日看六个先行分组。F1逆大趋势，F2最近2日相对同行走向与波段相反，F3收盘落在日内振幅反向半区，F4最近2日均额低于此前3日，F5近2日五分钟反向量大于同向量，F6最近2日同向单位量价格推动弱于此前3日。比较有无条件的反转收益差，各股和上下方向分开再等权，单元两侧均至少5次。牧原与20股分别检验。分钟只用有效日。60交易日同步循环块重采样5000次，使用均值差影响函数。合并校正。
另测跟踪确认。在起始收盘及后5日追踪同向最佳收盘，首次反向偏移达到起始前ATR的0.75倍才在下一开盘行动。到相同第10日收盘，未确认贡献零。比较立即与等待，按全部触发计，分牧原与20股。共14项单侧Holm。诊断另扣每次实际行动0.15%往返摩擦，另画5%收盘折线拐点，后者必须事后确认不参与信号。所有历史均有重复研究和选样风险。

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

### book.py

````python
import pandas as pd,xlsxwriter as xl
b=xl.Workbook('Muyuan_R27.xlsx');h=b.add_format(dict(bg_color='#153A51',font_color='white',bold=True,valign='vcenter'))
pct=b.add_format({'num_format':'0.00%;[Red]-0.00%;0.00%'});num=b.add_format({'num_format':'0.0000'})
s=b.add_worksheet('导读');s.set_column(0,0,126);s.hide_gridlines(2)
for i,line in enumerate(open('README27.txt')):
 s.set_row(i,36);s.write(i,0,line.strip(),h if not i else b.add_format(dict(text_wrap=True,valign='vcenter',bg_color=['#EBF6F6','#F6FAFD'][i%2])))
s.insert_image(17,0,'Muyuan_R27.png',{'x_scale':.66,'y_scale':.66})
cn=dict(code='代码',name='名称',sector='行业',date='信号日',side='方向',trend='背景',close='原收盘',stretch='ATR倍数',confirm='确认日',delay='确认间隔',action='次开日',end='结束日',result='结果',now='立即',wait='等待',diff='差额',trigger='已确认',netnow='立即扣费',netwait='等待扣费',start='起点',turn='极值日',price='极值价',swing='波段涨跌',signal='首次提示',lag='相差天数',best='首次对应极值',return10='首次后10日',origin='起点',ext='跟踪极值日',prior='前同类极值',seq='第几次',retrace='反向变动',ratio='额比',broken='破前极值',thin='缩量',ret='随后10日',benefit='反转收益',fail='再破极值')
for name in '波段 更新提示 主检验 分场景 案例 分股 转折表现 更新分组 破低检查 涨幅检查'.split():
 d=pd.read_csv(name+'.csv',dtype={'代码':str,'code':str}).rename(columns=cn)
 s=b.add_worksheet(name);s.freeze_panes(1,2);s.autofilter(0,0,len(d),len(d.columns)-1);s.set_row(0,26);s.hide_gridlines(2)
 for j,k in enumerate(d):
  s.write(0,j,k,h);s.set_column(j,j,16);fmt=None
  if d[k].dtype.kind=='f':fmt=num if k in '原收盘 极值价 ATR倍数 额比 p Holm 确认间隔 F5 F6 再破极值 已确认 确认'.split() else pct
  s.write_column(1,j,d[k].astype(object).where(d[k].notna(),None).tolist(),fmt)
b.close()

````

### chart.py

````python
import os,matplotlib.pyplot as plt,matplotlib.font_manager as fm,pandas as pd,numpy as np
if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False})
d=pd.read_csv('assets.csv.gz',dtype={'code':str});d=d[d.code=='002714'].set_index('dt');d['adj']=d.c*d.f/d.f.iloc[-1]
w=pd.read_csv('波段.csv')
fig=plt.figure(figsize=(14,9),facecolor='white');ink='#163149';gray='#527083';teal='#07897E';red='#BD4935'
fig.text(.055,.935,'牧原股份   |   同样回落约 4%，后面走出了两种方向',fontsize=22,color=ink,weight='bold')
fig.text(.055,.887,'上图按 5% 反向收盘变动划分波段，圆点为事后极值。下图将三次信号后的下一交易日开盘设为 100。',fontsize=12,color=gray)
ax=fig.add_axes([.065,.534,.89,.292]);g=d.loc['2025-09-01':];ax.plot(np.arange(len(g)),g.adj,color='#8195a6',lw=1.45);x=g.index.get_indexer(w.turn);y=g.adj.loc[w.turn]
ax.plot(x,y,color=ink,alpha=.7,lw=1,ls='--')
for xx,yy,k,dt in zip(x,y,w.side,w.turn):
 color=red if k=='顶' else teal;ax.scatter(xx,yy,c=color,s=28,zorder=5)
 if dt in ['2025-11-10','2025-11-21','2025-11-28','2026-04-27']:continue
 ax.annotate(dt[5:].replace('-','/'),(xx,yy),xytext=(0,9 if k=='顶' else -17),textcoords='offset points',ha='center',color=color,fontsize=9)
ax.set_ylim(27,62);ax.set_xlim(-3,len(g)+2);ax.set_title('复权收盘价（元）',loc='left',fontsize=11,color=ink)
ticks=[i for i,t in enumerate(g.index) if not i or t[5:7]!=g.index[i-1][5:7]];ax.set_xticks(ticks,[g.index[i][:7] if g.index[i][5:7]=='01' or not i else g.index[i][5:7]+'月' for i in ticks])
ax2=fig.add_axes([.065,.126,.89,.282]);ax2.axhline(100,color='#96a3ad',lw=1,ls='--')
for dt,c in zip(['2026-09-10','2026-10-28','2026-11-19'],['#D07822',teal,'#6558AD']):
 k=d.index.get_loc(dt);vals=np.r_[100,d.adj.iloc[k+1:k+11]/(d.o.iloc[k+1]*d.f.iloc[k+1]/d.f.iloc[-1])*100]
 ax2.plot(vals,color=c,lw=2.3,marker='o',ms=4);ax2.text(10.15,vals[-1]+({'2026-09-10':0.55,'2026-11-19':-0.6}.get(dt,0)),dt[5:].replace('-','/')+'    '+format(vals[-1]-100,'+.2f')+'%',color=c,va='center',fontsize=11)
ax2.set_xlim(-.1,11.8);ax2.set_ylim(92,114);ax2.set_xticks(range(11),['次开']+['第%d日'%i for i in range(1,11)]);ax2.set_title('首次回落达到 2% 时发出提示，创新高后可再次提示   ·   右侧标注为信号日期和后续 10 日股价变化',loc='left',color=ink,fontsize=11)
for a in [ax,ax2]:
 a.spines[:].set_visible(False);a.set_axisbelow(True);a.grid(axis='y',color='#e0e8ee');a.tick_params(colors=gray,length=0,labelsize=9)
fig.text(.055,.04,'数据截至 2026-12-10   |   高低点按收盘定义，与盘中极值不同。三例用于复盘，未计费用，不是账户收益。',fontsize=10,color=gray)
fig.savefig('Muyuan_R27.png',dpi=145);fig.savefig('preview.png',dpi=65)

````

### follow.py

````python
from run import *
def again(k,limit=None):
 d=D[k].iloc[:limit];c=(d.c*d.f).to_numpy();o=(d.o*d.f).to_numpy();t=d.index;am=d.amount.to_numpy()
 hi=lo=0;side=0;alarm=None;last={};seq=0;res=[]
 for i,p in enumerate(c):
  if not side:
   if p>=c[hi]:hi=i
   if p<=c[lo]:lo=i
   if p/c[lo]>=1.05:side=1;anchor=lo;ext=i
   elif p/c[hi]<=.95:side=-1;anchor=hi;ext=i
   continue
  if side*(p-c[ext])>0:ext=i;alarm=None
  pull=side*(1-p/c[ext])
  if pull>=.02 and alarm is None:
   seq+=1;alarm=i
   if side in last:
    prev=last[side];vol=am[ext+1:i+1].mean()/am[anchor+1:ext+1].mean()
    new=side*(c[ext]/c[prev]-1)>0
    row=dict(code=k,name=u.loc[k,1],sector=u.loc[k,2],date=t[i],side='顶' if side==1 else '底',origin=t[anchor],ext=t[ext],prior=t[prev],seq=seq,delay=i-ext,close=d.c.iat[i],swing=c[ext]/c[anchor]-1,retrace=p/c[ext]-1,ratio=vol,broken=int(new),thin=int(vol<1))
    if i+10<len(t):
     fut=c[i+1:i+11];row.update(end=t[i+10],ret=fut[-1]/o[i+1]-1,benefit=-side*(fut[-1]/o[i+1]-1),fail=int((side*(fut-c[ext])>0).any()))
    res.append(row)
  if pull>=.05:
   last[side]=ext;anchor=ext;ext=i;side=-side;alarm=None;seq=0
 return pd.DataFrame(res)
pan=pd.concat([again(k) for k in D],ignore_index=True);pan.to_csv('rearm.csv',index=False)
for pos in [500,1200,2200,2750,len(D[T])-1]:
 v=again(T,pos);pd.testing.assert_frame_equal(v.iloc[:,:16],pan[pan.code==T].reset_index(drop=True).iloc[:len(v),:16])
w=pan[(pan.date>='2016-12-09')&pan.end.le(cut)]
q=pan[(pan.date>cut)&(pan.code==T)];q.to_csv('更新提示.csv',index=False)
print(q[['date','side','ext','seq','broken','ratio','ret','fail']].round(3).to_string(index=False))
rows=[]
for nm,g in [('牧原',w[w.code==T]),('20股',w[w.code!=T])]:
 for col in ['broken','thin','seq']:
  for (b,flag),h in g.groupby(['side',g[col]>int(col=='seq')]):
   rows.append([nm,col,b,int(flag),len(h),h.fail.mean(),h.ret.mean(),h.ret.median(),(h.benefit>0).mean()])
s=pd.DataFrame(rows,columns='样本 条件 类型 成立 次数 失效 比较收益 中位数 方向正确'.split());s.to_csv('更新分组.csv',index=False);print(s.round(4).to_string(index=False))

````

### run.py

````python
import numpy as np,pandas as pd,hashlib
for line in open('lock'):
 h,k=line.split();assert hashlib.sha256(open(k,'rb').read()).hexdigest()==h
T='002714';cut='2025-08-29'
u=pd.read_csv('universe.csv',header=None,dtype=str).set_index(0);u[2]=u[2].replace('港口','航运');u.loc[T]=['牧原股份','养殖']
D={k:w.set_index('dt').sort_index() for k,w in pd.read_csv('assets.csv.gz',dtype={'code':str}).groupby('code')}
rr=pd.DataFrame({k:(w.c*w.f).pct_change() for k,w in D.items()})
rows=[]
for k,d in D.items():
 c=d.c*d.f;h=d.h*d.f;l=d.l*d.f;o=d.o*d.f;t=d.index
 atr=(np.maximum(h,c.shift())-np.minimum(l,c.shift())).rolling(20).mean().shift()
 ma=c.rolling(60).mean();trend=np.sign(ma.diff(10))
 peers=[i for i in u.index if u.loc[i,2]==u.loc[k,2] and i not in [k,T]]
 rel=(rr[k]-rr[peers].mean(1)).reindex(t).rolling(2).sum()
 thin=d.amount.rolling(2).mean()<d.amount.shift(2).rolling(3).mean()
 z=np.load(k+'.npz');C=z['c'];O=z['o'];V=z['v'];dt=z['dt'];R=C/np.c_[O[:,0],C[:,:-1]]-1
 assert np.all(np.diff(t.get_indexer(dt))==1)
 S=lambda a:pd.Series(a,index=dt).reindex(t)
 signvol=S((V*np.sign(R)).sum(1)).rolling(2).sum()
 for b in [1,-1]:
  dev=b*c-(b*c).shift().rolling(10).min()
  flag=(dev>=2*atr)&(c.diff(5)*b>0)&(t>='2016-12-09')&trend.notna()
  impact=S(np.maximum(b*R,0).sum(1))/S((V*(b*R>0)).sum(1)).replace(0,np.nan)
  decay=impact.rolling(2).mean()-impact.shift(2).rolling(3).mean()
  prev=-100
  for i in np.flatnonzero(flag):
   if i-prev<10:continue
   prev=i;A=atr.iat[i];m=i;trig=None
   for j in range(i+1,min(i+6,len(t))):
    if b*(c.iat[j]-c.iat[m])>0:m=j
    if b*(c.iat[m]-c.iat[j])>=.75*A:trig=j;break
   active=t[i]>='2020-09-01'
   row=dict(code=k,name=u.loc[k,1],sector=u.loc[k,2],date=t[i],side='上冲' if b==1 else '下探',trend='上行' if trend.iat[i]>0 else '下行' if trend.iat[i]<0 else '横走',close=d.c.iat[i],stretch=dev.iat[i]/A,F1=int(trend.iat[i]*b<0),F2=int(rel.iat[i]*b<0) if np.isfinite(rel.iat[i]) else np.nan,F3=int(b*(2*c.iat[i]-h.iat[i]-l.iat[i])<0),F4=int(thin.iat[i]),F5=int(signvol.iat[i]*b<0) if active and np.isfinite(signvol.iat[i]) else np.nan,F6=int(decay.iat[i]<0) if active and np.isfinite(decay.iat[i]) else np.nan,confirm=t[trig] if trig else ('未满' if i+5>=len(t) else ''),delay=trig-i if trig else np.nan,action=t[trig+1] if trig and trig+1<len(t) else '')
   if i+10<len(t):
    move=-b*(c.iloc[i+1:i+11].values-o.iat[i+1]);first=np.flatnonzero(abs(move)>=1.5*A)
    now=-b*(c.iat[i+10]/o.iat[i+1]-1);wait=-b*(c.iat[i+10]/o.iat[trig+1]-1) if trig else 0.
    row.update(end=t[i+10],result='未决' if not len(first) else '反转' if move[first[0]]>0 else '延续',now=now,wait=wait,diff=wait-now,trigger=int(bool(trig)),netnow=now-.0015,netwait=wait-.0015*bool(trig))
   rows.append(row)
a=pd.DataFrame(rows).sort_values(['date','code']);a.to_csv('events.csv',index=False)
w=a[a.end.le(cut)].copy();calendar=rr.loc['2016-12-09':cut].index
def boot(g):
 n=len(g);cum=np.r_[0,np.cumsum(np.r_[g,g[:60]])];idx=np.random.default_rng(27).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-np.arange(idx.shape[1])*60)
 return (cum[idx+lens]-cum[idx]).sum(1)
out=[];detail=[];blocks=[]
for title,group in [('牧原',w[w.code==T]),('对照',w[w.code!=T])]:
 for f in ['F1','F2','F3','F4','F5','F6','等待']:
  vals=[];pieces=[];n0=n1=0
  for (k,b),g in group.groupby(['code','side']):
   if f=='等待':
    delta=g['diff'].mean();effect=g['diff']-delta;v1=g.wait;v0=g.now
   else:
    v1=g[g[f]==1].now;v0=g[g[f]==0].now
    if min(len(v1),len(v0))<5:continue
    delta=v1.mean()-v0.mean()
    effect=(v1-v1.mean()).div(len(v1)).sub((v0-v0.mean()).div(len(v0)),fill_value=0)
   if f=='等待':effect=effect/len(g)
   n0+=len(v0);n1+=len(v1)
   detail.append([title,f,k,u.loc[k,1],u.loc[k,2],b,len(v1),len(v0),v1.mean(),v0.mean(),delta])
   pieces.append(pd.Series(effect.values,index=g.loc[effect.index,'date']));vals.append(delta)
  if not vals:continue
  z=pd.concat(pieces).groupby(level=0).sum().reindex(calendar,fill_value=0)/len(vals);v=np.mean(vals);bt=boot(z.values)
  out.append([title,f,len(vals),n1,n0,v,*np.quantile(v+bt,[.025,.975]),(1+(bt>=v).sum())/5001])
q=pd.DataFrame(out,columns='样本 项目 单元 组1 组0 差额 下界 上界 p'.split()).sort_values('p');assert len(q)==14
q['Holm']=(q.p*np.arange(14,0,-1)).cummax().clip(upper=1);q.to_csv('主检验.csv',index=False);print(q.round(4).to_string(index=False))
pd.DataFrame(detail,columns='样本 项目 代码 股票 行业 方向 组1 组0 均值1 均值0 差额'.split()).to_csv('分股.csv',index=False)
for title,g in [('牧原历史',w[w.code==T]),('对照历史',w[w.code!=T]),('已知案例',a[(a.code==T)&(a.date>cut)&a.end.notna()])]:
 for (trend,side),y in g.groupby(['trend','side']):
  blocks.append([title,trend,side,len(y),(y.result=='反转').sum(),(y.result=='延续').sum(),(y.result=='未决').sum(),y.trigger.sum(),y.now.mean(),y.wait.mean(),y.netnow.mean(),y.netwait.mean()])
p=pd.DataFrame(blocks,columns='样本 背景 方向 次数 反转 延续 未决 确认 立即 等待 立即扣费 等待扣费'.split());p.to_csv('分场景.csv',index=False);print(p.round(4).to_string(index=False))
case=a[(a.code==T)&(a.date>cut)];case.to_csv('案例.csv',index=False)
print(case[['date','side','trend','close','confirm','now','wait','result']].round(3).to_string(index=False))

````

### validate.py

````python
import pandas as pd,numpy as np
T='002714';a=pd.read_csv('rearm.csv',dtype={'code':str});a=a[(a.side=='底')&(a.date>='2016-12-09')&a.end.notna()].sort_values('date')
d=pd.read_csv('assets.csv.gz',dtype={'code':str});r=d.set_index(['code','dt']);c=(r.c*r.f).unstack(0);o=(r.o*r.f).unstack(0)
a['market']=[(c.loc[en]/o.iloc[c.index.get_loc(t)+1]-1).drop(k).mean() for t,k,en in zip(a.date,a.code,a.end)]
a['excess']=a.ret-a.market
res=[]
for tag,g in [('牧原',a[a.code==T]),('其他',a[a.code!=T])]:
 for period,sub in [('历史',g[g.end<='2025-08-29']),('前段',g[g.end<'2022']),('后段',g[(g.date>='2022')&(g.end<='2025-08-29')]),('案例期',g[g.date>='2025-09-01'])]:
  for name,b in sub.groupby('code'):
   end='';ix=[]
   for i,w in b.iterrows():
    if w.date>end:ix.append(i);end=w.end
   for st,x in [('全部',b),('去重',b.loc[ix])]:
    h=x[x.broken==1];l=x[x.broken==0]
    res.append([tag,period,name,b.name.iloc[0],b.sector.iloc[0],st,len(h),len(l),h.ret.mean(),l.ret.mean(),h.ret.mean()-l.ret.mean(),h.excess.mean()-l.excess.mean(),h.fail.mean(),l.fail.mean()])
s=pd.DataFrame(res,columns='组 时段 代码 股票 行业 过滤 破低数 未破数 破低收益 未破收益 收益差 相对差 破低失败 未破失败'.split())
print(s[s.组=='牧原'].round(4).to_string(index=False))
print(s[s.组=='其他'].groupby(['时段','过滤']).agg({'收益差':['mean',lambda x:(x>0).sum()],'相对差':['mean',lambda x:(x>0).sum()]}))
print(s[(s.组=='其他')&(s.时段=='历史')&(s.过滤=='全部')].groupby('行业').收益差.mean())
s.to_csv('破低检查.csv',index=False)
g=pd.read_csv('rearm.csv',dtype={'code':str});g=g[(g.side=='顶')&(g.date>='2016-12-09')&g.end.notna()]
b=[]
for name,j in [('牧原',g[g.code==T]),('其他',g[g.code!=T])]:
 for period,q in [('历史',j[j.end<='2025-08-29']),('案例',j[j.date>='2025-09-01'])]:
  for flag,l in q.groupby(q.swing>=.1):
   b.append([name,period,int(flag),len(l),l.ret.mean(),l.ret.median(),l.fail.mean(),(l.ret<0).mean()])
df=pd.DataFrame(b,columns='样本 期间 涨满一成 次数 平均收益 收益中位 再创新高 下跌比例'.split());df.to_csv('涨幅检查.csv',index=False);print(df.round(4))

````

### wave.py

````python
from run import *
def waves(k):
 d=D[k];c=(d.c*d.f).to_numpy();o=(d.o*d.f).to_numpy();t=d.index
 hi=lo=0;side=0;alarm=None;out=[];alerts=[]
 for i,p in enumerate(c):
  if not side:
   if p>=c[hi]:hi=i
   if p<=c[lo]:lo=i
   if p/c[lo]>=1.05:side=1;anchor=lo;ext=i
   elif p/c[hi]<=.95:side=-1;anchor=hi;ext=i
   continue
  if side*(p-c[ext])>=0:ext=i
  pull=side*(1-p/c[ext])
  if pull>=.02 and alarm is None:
   alarm=i;early=ext
   alerts.append(dict(code=k,date=t[i],side='顶' if side>0 else '底',origin=t[anchor],candidate=t[ext],extent=c[ext]/c[anchor]-1,depth=p/c[ext]-1,close=d.c.iat[i],trade=t[i+1] if i+1<len(t) else None,open=d.o.iat[i+1] if i+1<len(t) else np.nan))
   if i+10<len(t):
    fut=c[i+1:i+11]
    alerts[-1].update(end=t[i+10],return10=fut[-1]/o[i+1]-1,benefit=-side*(fut[-1]/o[i+1]-1),failed=int((side*(fut-c[early])>0).any()))
  if pull>=.05:
   out.append(dict(code=k,side='顶' if side>0 else '底',start=t[anchor],turn=t[ext],price=d.c.iat[ext],swing=c[ext]/c[anchor]-1,signal=t[alarm],lag=alarm-ext,confirm=t[i],delay=i-ext,best=t[early],action=alerts[-1]['trade'],return10=alerts[-1].get('return10',np.nan)))
   anchor=ext;ext=i;side=-side;alarm=None
 return out,alerts
res=[waves(k) for k in D]
turns=pd.DataFrame(sum([v[0] for v in res],[]));alarms=pd.DataFrame(sum([v[1] for v in res],[]))
p=turns[(turns.code==T)&(turns.turn>cut)].copy();print(p.round(4).to_string(index=False))
p.to_csv('波段.csv',index=False);alarms.to_csv('alerts.csv',index=False)
r=alarms[(alarms.date>='2016-12-09')&alarms.end.le(cut)].copy()
rows=[]
for tag,g in [('牧原',r[r.code==T]),('20股',r[r.code!=T]),('案例',alarms[(alarms.code==T)&(alarms.date>cut)&alarms.end.notna()])]:
 for b,w in g.groupby('side'):
  rows.append([tag,b,len(w),w.failed.mean(),(w.benefit>0).mean(),w.return10.mean(),w.return10.median(),w.benefit.mean()-.0015])
s=pd.DataFrame(rows,columns='区间 方向 次数 破极值率 方向正确率 股价均值 股价中位 扣费反转'.split());print(s.round(4));s.to_csv('转折表现.csv',index=False)
print(alarms[(alarms.code==T)&(alarms.date>cut)][['date','side','candidate','close','return10','failed']].round(4))
print(pd.read_csv('分股.csv').query("样本=='牧原'").round(3).to_string(index=False))

````
