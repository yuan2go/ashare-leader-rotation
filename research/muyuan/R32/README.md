# R32 · 买卖效率联合过滤

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

联合G和X，恢复被过滤的高影响候选。四例判断与G一致，不能归功于新增因子。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究摘要 · 9行 × 2列

```text

R32    /    牧原股份    买卖推动效率与联合卖点   ·   历史模拟

四次预警 | G与GX都避开8月14日、10月28日，保留9月10日及11月19日。两次往返各增加200股。

独立增量 | 牧原分钟期X挡下13个G候选，10个单独执行可增股。若恢复两次最有影响的卖点，GX落后G。

主期迁移 | 20股中GX相对G仅7只增收、1只回撤收窄。32项检验均未通过Holm校正。

时间 | 主期2023-01-03至2025-08-29。牧原分钟2020-09-01至2026-12-10。20股分钟止于2026-08-06。

账户 | H持有，R半仓等3%回调，G上行动能过滤，V卖后纠错，X下行冲击过滤，GX两者均允许才卖。

因子 | K01至K10对应本轮P01至P10。Joint为G基础加X及交集，All加十因子。1为允许卖，0为过滤。

敏感性 | 两次同时恢复指2022-06-01和2024-03-13。事后选取，仅用于排查结果对极端行情的依赖。

边界 | 每窗40万元连续账户。X缺分钟沿用R，GX缺分钟沿用G。更多定义、假设和审计说明见复现包README.md。

```

### 四例 · 6行 × 12列

```text

单位相对量推动基点数。独立候选不考虑占仓，实际执行见近期流水。

预警 | 次开日 | G | X | GX | 状态 | 初买效率 | 末买效率 | 初卖效率 | 末卖效率 | 比率变化 | R换股率

2026-08-14 | 2026-08-17 | 0 | 1 | 0 | 买强卖强 | 15.43627483112267 | 20.5446814160601 | 13.2790747845047 | 20.83636562512903 | -0.1646284882078607 | -0.0630189573459715

2026-09-10 | 2026-09-11 | 1 | 1 | 1 | 买强卖强 | 11.88383981531396 | 13.28646930126638 | 8.30931137733269 | 12.80274263957499 | -0.3207159848810277 | 0.038805968301139

2026-10-28 | 2026-10-29 | 0 | 0 | 0 | 买强卖弱 | 12.2575027279296 | 14.47029846736196 | 16.26738586351046 | 12.23997333048205 | 0.4504150879020868 | -0.0862074116305586

2026-11-19 | 2026-11-20 | 1 | 1 | 1 | 买强卖强 | 14.05541263497767 | 20.75024146178302 | 11.43247897690769 | 16.87573255257707 | 0.0001320121246896 | 0.0397116745283019

```

### 牧原因子 · 79行 × 15列

```text

K01至K10按顺序排列，均截至当日收盘。

预警 | G | X | GX | 状态 | 买方变化 | 卖方变化 | 效率差 | 比率变化 | 同量价差 | 同跌量差 | 冲击保留 | 连阴韧性 | 恢复成本 | 波段差

2026-11-19 | 1 | 1 | 1 | 买强卖强 | 6.694828826805351 | 5.443253575669376 | 2.251617600637807 | 0.0001320121246896 | 4.696435125079002 | -0.414222343212745 | 25.35051503648767 | 3.176525716822154 | 4.009174575300998 | -4.523524711748642

2026-10-28 | 0 | 0 | 0 | 买强卖弱 | 2.212795739432362 | -4.027412533028414 | 0.0335577874369139 | 0.4504150879020868 | 0.1221203632948081 | -0.0307330370648287 | -37.87722640975755 | 11.91479721215331 | 4.967608305502986 | -0.9357695309039809

2026-09-10 | 1 | 1 | 1 | 买强卖强 | 1.402629485952421 | 4.493431262242304 | 1.630863314194086 | -0.3207159848810277 | 3.881282118916215 | -0.4373451194563466 | 0.583478001284108 | 2.598481297147325 | 4.481897685774994 | 2.360922657365002

2026-08-14 | 0 | 1 | 0 | 买强卖强 | 5.108406584937429 | 7.557290840624331 | 1.431591096208969 | -0.1646284882078607 | 2.958662918463999 | -0.2678647158944611 | 14.76408839601784 | 6.874923982174409 | 4.617112675330282 | -5.396864690949471

2026-07-17 | 1 | 0 | 0 | 买强卖弱 | 1.021208745377685 | -2.358212246692691 | -0.3778466515295484 | 0.1402993877923033 | -0.2000980788139412 | 0.2410463145225217 | 46.04399344433686 | 20.29361454308765 | 3.072887114298045 | -8.690489813672688

2026-07-08 | 1 | 0 | 0 | 买弱卖弱 | -5.359648105989594 | -0.2071084844767909 | 0.5288103649662048 | -0.2995248329397715 | 1.912513080041994 | -0.1717975767313774 | -14.706747228038 | 6.460814426685985 | 4.677721208049556 | -1.519020135275134

```

### 因子增量 · 80行 × 10列

```text

改善正数为好。主期预警次开起算，目标为10个收盘先到±3%。

样本 | 窗口 | 模型 | 已决 | 先涨 | 原值AUC | 模型AUC | 平方误差 | 相对改善 | 改善股数

牧原 | 主期 | Base | 25 | 13 |  | 0.4871794871794871 | 0.2492420846781473 | 0 | 0

```

### 四象限 · 50行 × 12列

```text

满20日独立候选。G1X0为G允许但X过滤的预警。

样本 | 窗口 | 状态 | 候选 | 先涨 | 先跌 | 未决 | 已决先涨率 | 平均换股率 | 增股 | 减股 | 严重

牧原 | 主期 | 买弱卖弱 | 11 | 5 | 5 | 1 | 0.5 | -0.0198506808606231 | 6 | 5 | 1

```

### 牧原账户 · 50行 × 16列

```text

各窗口独立40万元，期末不强平。

窗口 | 佣滑倍数 | 模型 | 起始 | 截止 | 卖出 | 跳过 | 受限 | 费用 | 平均仓位 | 股数 | 现金 | 资产 | 等值股 | 收益 | 回撤

主期 | 1 | H | 2023-01-03 | 2025-08-29 | 0 | 0 | 0 | 178.0056 | 0.9682556123913236 | 8200 | 21861.36404000002 | 472533.36404 | 8597.76863245997 | 0.1813334101000001 | -0.360215115377803

```

### 近期流水 · 30行 × 9列

```text

2026年7月31日起，整手交易。

模型 | 预警 | 成交日 | 操作 | 价格 | 股数变化 | 费用 | 股数 | 现金

H |  | 2026-07-31 | 初买 | 39 | 10200 | 179.01 | 10200 | 2020.989999999991

```

### 恢复卖点 · 37行 × 8列

```text

恢复一笔或指定两笔，重新计算连续账户。影响不可相加。

窗口 | 预警 | 独立换股率 | G收益 | GX收益 | 恢复后收益 | 过滤贡献 | 恢复后相对G

主期 | 2023-02-08 | 0.0183459627329192 | 0.2188743837000002 | 0.2366384127250003 | 0.2366384127250003 | 0 | 0.0177640290250001

```

### 跨股 · 22行 × 8列

```text

GX对20只周期股各自参照，差值为正表示改善。

窗口 | 参照 | 平均收益差 | 中位收益差 | 平均回撤差 | 增收只数 | 回撤改善 | 同时改善

主期 | G | -0.0328117738044065 | -0.0341794155503208 | -0.0126004837736935 | 7 | 1 | 1

```

### 逐股 · 402行 × 7列

```text

GX相对参照。各股独立，按可分割复权份额模拟。

窗口 | 代码 | 名称 | 行业 | 参照 | 收益差 | 回撤差

主期 | 000630 | 铜陵有色 | 金属 | G | 0.15854031309811 | -0.0382354890541768

```

### 行业 · 158行 × 5列

```text

按年度留出整个目标行业。

窗口 | 行业 | 模型 | 已决 | 误差改善

主期 | 养殖 | Base | 89 | 0

```

### 置换 · 65行 × 12列

```text

仅在G允许的分钟候选内置换X，2000次。区间为置换分布中间95%。

窗口 | 代码 | 名称 | 行业 | 全候选 | 总过滤 | GX收益 | 置换中位 | 胜出比例 | 持平比例 | 下界 | 上界

主期 | 000630 | 铜陵有色 | 金属 | 29 | 23 | 0.5839216187893708 | 0.4328396961949092 | 0.81 | 0.0195 | 0.2958246640970026 | 0.6176850554986688

```

### 检验 · 34行 × 8列

```text

账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。

样本 | 对比 | 样本数 | 改善 | 下界 | 上界 | 原始p | 校正p

20股 | K05-Base | 435 | 0.00175419386135 | 0.0001286408012865 | 0.003468574988478 | 0.0227954409118176 | 0.7294541091781643

```

## 来源与复核

原研究包 `Muyuan_R32.zip` SHA256 `4fcd224e3ccbef6e68a33ada7b4f24cda101e4c0f534703baec1042d6275d387`

原表 `Muyuan_R32.xlsx` SHA256 `fc9b2482e261a0feaebfef6c4c7ce21f5fe8756b103f13c5a9e70f4f11576c1f`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.md

````text
# R32｜买卖推动效率与联合卖点

结论：GX在四个案例与G同判，X无独立纠错贡献。牧原分钟阶段GX优于G，但恢复两笔交易后反转。20股主期GX仅1只同时提高收益并收窄回撤。仅保留研究，未改动交易系统。
## 运行
安装requirements.txt后在本目录运行 sha256sum -c lock32，然后依次 python factors.py、python account.py、python eval32.py、python placebo.py、python restore.py、python book.py。model.py只作为冻结数据模块导入。pred31.csv冻结R31预警、G、X、V及标签。原始信号从5%波段的2%顶部回落确认生成，同波段冷却5日，G检验上行推动效率衰减，X在过去5日首两日单位下行冲击大于末两日时不卖。GX仅两者均允许才卖，无分钟按G。V只调整回补，卖日及随后两日收盘高于卖价、昨收及日内成交重心且跑赢同行才次开接回。继承数据来源说明见source与data_notes，覆盖见coverage。上游原始重建文件不必运行。未独立向交易所复核，牧原早期部分日内极值与日线有差异，仅用根内开收量。跨股固定样本有幸存偏差。
## 12项研究
K01至K10对应本轮P01至P10，区别于旧轮P02。使用5分钟开收收益基点及过去20日同一时段成交量中位数归一的相对量。阴阳线只近似方向，非真实主动订单。
1. K01 阳线收益和/相对阳量的变化，最近5日末两日减首两日。
2. K02 阴线绝对跌幅和/相对阴量同法，正值表示跌价更容易。旧X用相反号。
3. K03 五日上行效率减下行效率。
4. K04 末两日买卖效率对数比减首两日。四象限以两边效率各自是否升高划分。
5. K05 相对量按0.5、1、2、4分层，每层平均阳线涨幅减平均阴线跌幅，按两方向较少的根数加权。分层近似匹配。
6. K06 跌幅按5、10、20、40、80基点分层，末两日对首两日所需阴量的平均对数差，权重同上。
7. K07 每日前36根相对量最大根开价到12根后收价的有符号基点变化，五日均值。temp为原冲击减其保留量。60交易分钟仅为持续性代理。
8. K08 连续至少三根阴线首根单位冲击减末根，五日均值，无串记0。午休按连续交易时间。
9. K09 上午最高收价跌破后首次收复的根数与相对量和加1取对数，未恢复截到收盘另加48再取对数，未跌破计0，五日均值。
10. K10 已知上行波段确认日至高点日阳线效率减高点次日至信号日阴线效率，以日界分段。
11. Joint在日线Base含G基础上加入X、GX。All加十项连续因子。每年用其余三个行业15股，始终排除牧原，至少60个已成熟样本。Base含5/20日收益、20日波动、相对额、回落及G。标准化只在训练集估计，限幅5，L2逻辑回归惩罚0.1N。次开起10个收盘先触±3%，未决不入回归。额外要求20日成熟，11月19日仅案例和账户，四个案例已知不作前瞻证据。Brier相对改善=1−模型误差平方和/基准误差平方和，正为优。主期共32项，60日循环块同步5000次，单侧居中检验，Holm校正。日收益差按日等权，缺日记0。校正未涵盖更早轮次。
12. 四例截断到预警日重算与全样本当日值一致，验证K02符号、年度训练边界，H/R/G/V/X全部账户对照frozen.csv。已知案例按近期流水核对。
## 账户与敏感性
每窗单独投入40万，按日连续回放。主期2023-01-03至2025-08-29，后段始于2025-09-01，近期2026-07-31，延长始于主期起点，分钟2020-09-01，十年2016-12-09。牧原到2026-12-10，20股除十年外到2026-08-06。H持有，R次开卖约一半，复权收盘低于或等于卖价97%次开接回，最迟第20个后续开盘，等待期间忽略卖点。牧原100股取整，分红除权入账、送转取整，不计红利税与现金利息，按昨参考价±10%开盘涨停不买顺延、跌停不卖。佣金万2.5最低5元、滑点万2、卖出印花税2023-08-28前千1后万5。成本2仅倍增佣滑。其他20股复权份额、无最低佣金及涨跌停，供迁移比较。期末不平仓。独立换股率按卖出部分0.9985×复权卖价/接回价−1，严重为不高于−10%，不可加总为账户收益。
placebo在每股每年G允许的分钟候选内置换X，严格跑赢比例与平局单列。候选数固定，执行次数可变。restore逐一恢复X挡下的G信号后重跑，若账户已在等待则可能无影响。两次同时恢复指2022-06-01及2024-03-13，两笔事后按影响选择，仅检验集中度，不可将单笔差相加。主期只作回顾验证，未形成独立盲测。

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

### protocol32.txt

````text
R32 冻结。只看R30顶部候选，沿用R31四基准及H。GX=G允许且X允许才卖，缺分钟按G。触发和等待同R，不加V。先核对四个已知案例，绝不按案例定阈值。
5分钟开收基点r、同槽前20天相对量u。最近5日首两日与末两日对照。B=阳线涨幅合计/相对阳量，S=阴线跌幅合计/相对阴量。P01末B-初B，P02末S-初S（为旧X因子相反数），P03五日B-S，P04末log(B/S)-初log(B/S)，P05相对量分层匹配后阳阴实体差，P06等跌幅分层所需相对阴量的前后对数变化，P07前36根相对量最大根的价格冲击拆分至60分钟的保留与回吐，取保留为主，P08连续3阴及以上末根单位卖压冲击相对首根减弱程度，P09当日首次上午最高收价之后回落再恢复所需的时间和量，未恢复按截尾加罚，P10本波段确认至高点的上行效率对比高点之后到预警日的回调下行效率。P11检验GX交集较G、X的增量，P12四例信号与账户逐笔核对。
同R31年滚动留一行业L2 logistic(0.1N)，剔除牧原，成熟满20日早于当年，最少60行，训练标准化限幅5。目标次开起10收盘先涨或先跌3%，未决单列。B0同R31日线含G；10项单因子增量、B0+X允许与GX交集对B0、全10项对B0，共12项Brier相对改善。GX账户对G、X、R、V四组日净收益差。牧原及20股共32项，主期2023-01-03至2025-08-29，60日循环块5000次单侧Holm。每股每年在G允许内置换X过滤2000次，辅助检验。后段及全分钟仅描述。所有窗口沿用R31。报告四象限的方向与卖出换股结果，不从中择参。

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

### account.py

````python
from model import *
events=read('pred31.csv')
windows={'主期':('2023-01-03','2025-08-29'),'十年':('2016-12-09','2026-12-10'),'分钟':('2020-09-01','2026-12-10'),'近期':('2026-07-31','2026-12-10'),'延长':('2023-01-03','2026-12-10'),'后段':('2025-09-01','2026-12-10')}
ledger=[];summ=[];paths=[];tails=[]
for k,x in a.items():
 real=k==T;d=x.index;ev={r.i:r for r in events[events.code==k].itertuples()}
 if real:O,C,ref,div,split=raw[['open','close','ref','div','split']].values.T
 else:O,C=x.O.values,x.C.values
 for w,(start,end) in windows.items():
  if not real:
   if w=='近期':continue
   if w!='十年':end=min(end,'2026-08-06')
  lo=d.searchsorted(start);hi=d.searchsorted(end,'right')
  z=events[(events.code==k)&(events.signal>=start)&(events.end20<=end)]
  for h in ['R','C','C2','V','D','M']:
   r=z[h+'rate'];diff=r-z.Rrate
   tails.append([w,k,names[k],g[k],h,len(z),r.mean(),r.nsmallest(int(np.ceil(len(z)*.1))).mean(),(r<=-.1).sum(),(z[h]<z.j).sum(),(diff>0).sum(),(diff<0).sum(),diff.clip(lower=0).sum(),diff.clip(upper=0).sum()])
  for cost in ([1,2] if w in ['主期','十年'] else [1]):
   for h in 'H R G V X GX'.split():
    frac=.25 if h in ['S','A'] else .5
    algo={'S':'M','A':'R','G':'R','B':'R','F':'R','X':'R','GX':'R'}.get(h,h)
    q=0;cash=400000;wait=None;sig='';prev=400000;nav=[];ex=[];sold=skipped=blocked=0;fees=0
    for i in range(lo,hi):
     day=d[i];p=O[i]
     if real:cash+=q*div[i];q=round(q*split[i])
     def fee(val,sell):return (max(5 if real else 0,val*.00025)+val*.0002)*cost+val*(.001 if day<'2023-08-28' else .0005)*sell
     evnt=ev.get(i) if i>lo and h!='H' else None
     if evnt and h=='G' and not evnt.G:evnt=None
     if evnt and h=='X' and evnt.P02>0:evnt=None
     if evnt and h=='GX' and (not evnt.G or evnt.P02>0):evnt=None
     if evnt and h in ['B','F'] and getattr(evnt,'p'+h)>=.5:evnt=None
     if evnt and wait is not None:skipped+=1
     dq=0;act=''
     if i==lo or (wait is not None and i>=wait):
      if real and p>=round(ref[i]*1.1+1e-8,2):blocked+=1
      else:
       dq=cash/(p*(1+cost*.00045))
       if real:
        dq=int(dq//100)*100
        while dq>0 and dq*p+fee(dq*p,False)>cash:dq-=100
       act='初买' if i==lo else '接回';wait=None
     elif evnt and wait is None:
      if real and p<=round(ref[i]*.9+1e-8,2):blocked+=1
      else:
       dq=-int(q*frac//100)*100 if real else -q*frac
       if dq:sig=evnt.signal;wait=getattr(evnt,algo);sold+=1;act='卖出'
     if dq:
      f=fee(abs(dq)*p,dq<0);cash-=dq*p+f;fees+=f;q+=dq
      assert cash>-.001 and q>=0
      ledger.append([w,k,cost,h,sig,day,act,p,dq,f,q,cash])
     v=cash+q*C[i];nav.append(v);ex.append(1-cash/v)
     if cost==1 and (real or w=='主期'):paths.append([w,k,h,day,v,v/prev-1,q,cash])
     prev=v
    dd=min(np.array(nav)/np.maximum.accumulate([400000]+nav)[1:]-1)
    summ.append([w,k,names[k],g[k],cost,h,d[lo],d[hi-1],sold,skipped,blocked,fees,np.mean(ex),q if real else np.nan,cash,v,v/C[i] if real else np.nan,v/400000-1,dd])
for data,f,cols in [(ledger,'ledger','window code cost rule signal date act price delta fee shares cash'),(summ,'accounts','window code name sector cost rule start end sales skipped blocked fees exposure shares cash value equivalent ret dd'),(paths,'paths','window code rule date value ret shares cash'),(tails,'tails','window code name sector rule n mean worst severe early better worse saved lost')]:
 pd.DataFrame(data,columns=cols.split()).to_csv(f+'.csv'+('.gz' if f=='paths' else ''),index=False)

````

### book.py

````python
import pandas as pd,xlsxwriter
def read(f):return pd.read_csv(f+'.csv',dtype={'code':str})
w=xlsxwriter.Workbook('Muyuan_R32.xlsx')
def style(**kw):return w.add_format(dict(font_name='Microsoft YaHei',font_size=10,valign='vcenter',**kw))
hd=style(bg_color='#11314A',font_color='white',bold=True);hh=style(bg_color='#CFEBE7',font_color='#08544D',bold=True)
formats={(i,s):style(bg_color=['#F1F5FA','#FFFFFF'][i],num_format=s) for i in [0,1] for s in ['0.000%','#,##0.0000','#,##0']}
def tab(title,x,labels,caption,pct=''):
 t=w.add_worksheet(title);t.freeze_panes(2,2);t.hide_gridlines(2);t.set_tab_color('#14786D');t.set_default_row(20)
 names=labels.split();assert len(names)==x.shape[1],title
 t.merge_range(0,0,0,len(names)-1,caption,hd);t.set_row(0,31);t.write_row(1,0,names,hh);t.autofilter(1,0,len(x)+1,len(names)-1)
 for j,l in enumerate(names):t.set_column(j,j,max(15,2*len(l)+4))
 for i,row in enumerate(x.itertuples(index=False,name=None),2):
  for j,v in enumerate(row):
   if pd.isna(v):continue
   s='0.000%' if x.columns[j] in pct.split() else '#,##0.0000' if isinstance(v,float) and not v.is_integer() else '#,##0'
   t.write(i,j,v,formats[i%2,s])
s=w.add_worksheet('研究摘要');s.hide_gridlines(2);s.set_column(0,0,21);s.set_column(1,1,100);s.merge_range('A1:B1','R32    /    牧原股份    买卖推动效率与联合卖点   ·   历史模拟',hd);s.set_row(0,34)
for i,(k,v) in enumerate([
('四次预警','G与GX都避开8月14日、10月28日，保留9月10日及11月19日。两次往返各增加200股。'),
('独立增量','牧原分钟期X挡下13个G候选，10个单独执行可增股。若恢复两次最有影响的卖点，GX落后G。'),
('主期迁移','20股中GX相对G仅7只增收、1只回撤收窄。32项检验均未通过Holm校正。'),
('时间','主期2023-01-03至2025-08-29。牧原分钟2020-09-01至2026-12-10。20股分钟止于2026-08-06。'),
('账户','H持有，R半仓等3%回调，G上行动能过滤，V卖后纠错，X下行冲击过滤，GX两者均允许才卖。'),
('因子','K01至K10对应本轮P01至P10。Joint为G基础加X及交集，All加十因子。1为允许卖，0为过滤。'),
('敏感性','两次同时恢复指2022-06-01和2024-03-13。事后选取，仅用于排查结果对极端行情的依赖。'),
('边界','每窗40万元连续账户。X缺分钟沿用R，GX缺分钟沿用G。更多定义、假设和审计说明见复现包README.md。')],1):
 s.write(i,0,k,hh);s.write(i,1,v,style(text_wrap=True,bg_color='#F1F5FA' if i%2 else '#FFFFFF'));s.set_row(i,39)
t='002714';e=read('features').query('code==@t')
tab('四例',e[e.signal>='2026-08-14']['signal sale G X GX state B0 B1 S0 S1 K04 Rrate'.split()],'预警 次开日 G X GX 状态 初买效率 末买效率 初卖效率 末卖效率 比率变化 R换股率','单位相对量推动基点数。独立候选不考虑占仓，实际执行见近期流水。','Rrate')
tab('牧原因子',e[e.K01.notna()].iloc[::-1][['signal','G','X','GX','state']+['K%02d'%i for i in range(1,11)]],'预警 G X GX 状态 买方变化 卖方变化 效率差 比率变化 同量价差 同跌量差 冲击保留 连阴韧性 恢复成本 波段差','K01至K10按顺序排列，均截至当日收盘。')
tab('因子增量',read('effects'),'样本 窗口 模型 已决 先涨 原值AUC 模型AUC 平方误差 相对改善 改善股数','改善正数为好。主期预警次开起算，目标为10个收盘先到±3%。','gain')
tab('四象限',read('sides'),'样本 窗口 状态 候选 先涨 先跌 未决 已决先涨率 平均换股率 增股 减股 严重','满20日独立候选。G1X0为G允许但X过滤的预警。','upProb waitRate')
tab('牧原账户',read('accounts').query('code==@t').drop(columns=['name','code','sector']),'窗口 佣滑倍数 模型 起始 截止 卖出 跳过 受限 费用 平均仓位 股数 现金 资产 等值股 收益 回撤','各窗口独立40万元，期末不强平。','exposure ret dd')
tab('近期流水',read('ledger').query('code==@t and window=="近期"').iloc[:,3:],'模型 预警 成交日 操作 价格 股数变化 费用 股数 现金','2026年7月31日起，整手交易。')
tab('恢复卖点',read('restore'),'窗口 预警 独立换股率 G收益 GX收益 恢复后收益 过滤贡献 恢复后相对G','恢复一笔或指定两笔，重新计算连续账户。影响不可相加。','isolated G GX restore effect vsG')
tab('跨股',read('cross'),'窗口 参照 平均收益差 中位收益差 平均回撤差 增收只数 回撤改善 同时改善','GX对20只周期股各自参照，差值为正表示改善。','avgRet medRet avgDD')
tab('逐股',read('detail'),'窗口 代码 名称 行业 参照 收益差 回撤差','GX相对参照。各股独立，按可分割复权份额模拟。','retDiff ddDiff')
tab('行业',read('sector'),'窗口 行业 模型 已决 误差改善','按年度留出整个目标行业。','gain')
tab('置换',read('placebo'),'窗口 代码 名称 行业 全候选 总过滤 GX收益 置换中位 胜出比例 持平比例 下界 上界','仅在G允许的分钟候选内置换X，2000次。区间为置换分布中间95%。','actual median beat tie low high')
tab('检验',read('stats'),'样本 对比 样本数 改善 下界 上界 原始p 校正p','账户按日净收益差，因子按平方误差相对降幅。区间未经多重校正。','gain low high p holm')
w.close()

````

### eval32.py

````python
from factors import *
from sklearn.metrics import roc_auc_score
e=read('features.csv');acct=read('accounts.csv');paths=read('paths.csv.gz').query("window=='主期'")
def base(z):return z[z.rule.isin(['R','G','V','H','X'])].set_index(['window','code','cost','rule']).sort_index()
pd.testing.assert_frame_equal(base(acct),base(read('frozen.csv')))
assert (e.dropna(subset=['pAll']).maxTrain<e.dropna(subset=['pAll']).signal).all()
d=sorted(paths.date.unique());n=len(d);ids=np.random.default_rng(32).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
out=[];res=[];sides=[];cross=[];detail=[];per=[]
def test(title,delta,scale,count):
 v=delta.reindex(d,fill_value=0).values
 cs=np.r_[0,np.cumsum(np.r_[v,v[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1);obs=v.sum()
 out.append([tag,title,count,obs/scale,*np.percentile(bt/scale,[2.5,97.5]),(1+sum(bt>=2*obs))/5001])
for real,tag in [(True,'牧原'),(False,'20股')]:
 z=paths[(paths.code==T)==real].pivot(index='date',columns=['rule','code'],values='ret').fillna(0)
 for ref in ['G','X','R','V']:test('GX-'+ref,(z['GX']-z[ref]).mean(axis=1),n,n)
 for w in ['主期','后段','分钟','十年']:
  lo,hi=acct.query("window==@w and code==@T").iloc[0][['start','end']]
  if not real and w!='十年':hi=min(hi,'2026-08-06')
  x=e[((e.code==T)==real)&(e.signal>=lo)&(e.end20<=hi)&e.K02.notna()].copy()
  if w!='十年':
   q=x[x.pAll.notna()&x.y.notna()]
   for h in ['Base']+fac+['Joint','All']:
    score=q['p'+h];err=(score-q.y)**2;s0=(q.pBase-q.y)**2
    if w=='主期' and h!='Base':test(h+'-Base',(s0-err).groupby(q.signal).sum(),s0.sum(),len(q))
    auc=roc_auc_score(q.y,q[h]) if h in fac else np.nan
    res.append([tag,w,h,len(q),q.y.sum(),auc,roc_auc_score(q.y,score),err.mean(),1-err.sum()/s0.sum(),((s0-err).groupby(q.code).sum()>0).sum()])
    if not real:
     for sector,v in q.groupby('group'):
      per.append([w,sector,h,len(v),1-err[v.index].sum()/s0[v.index].sum()])
   x['which']='G'+x.G.astype(str)+'X'+x.X.astype(str)
   for col in ['state','which']:
    for h,v in x.groupby(col):
     sides.append([tag,w,h,len(v),sum(v.label==1),sum(v.label==-1),sum(v.label==0),v.y.mean(),v.Rrate.mean(),sum(v.Rrate>0),sum(v.Rrate<0),sum(v.Rrate<=-.10)])
  if real:continue
  u=acct[(acct.window==w)&(acct.cost==1)&(acct.code!=T)].set_index(['code','rule'])
  for ref in ['G','X','R','V','H']:
   f=u.xs('GX',level=1);r=u.xs(ref,level=1);dr=f.ret-r.ret;dd=f.dd-r.dd
   cross.append([w,ref,dr.mean(),dr.median(),dd.mean(),sum(dr>0),sum(dd>0),sum((dr>0)&(dd>0))])
   for k in dr.index:detail.append([w,k,names[k],g[k],ref,dr[k],dd[k]])
def save(data,file,cols):
 z=pd.DataFrame(data,columns=cols.split());z.to_csv(file+'.csv',index=False);return z
t=pd.DataFrame(out,columns='sample test n gain low high p'.split()).sort_values('p')
assert len(t)==32
t['holm']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1)
t.to_csv('stats.csv',index=False)
save(res,'effects','sample window model n up rawAUC modelAUC brier gain wins')
save(per,'sector','window sector model n gain')
save(sides,'sides','sample window group n up down unresolved upProb waitRate positive negative severe')
save(cross,'cross','window ref avgRet medRet avgDD win safer both')
save(detail,'detail','window code name group ref retDiff ddDiff')
print(t.head(4))
print(e.query('code==@T and signal>="2026-08"')[['signal','G','X','GX','state','B0','B1','S0','S1','K04','Rrate']].round(3).to_string(index=False))
print(read('effects.csv').pivot(index='model',columns=['sample','window'],values='gain').round(4))

````

### factors.py

````python
from model import *
from sklearn.linear_model import LogisticRegression
fac=['K%02d'%i for i in range(1,11)]
def match(var,metric,left,right,edges):
 bins=np.searchsorted(edges,var)
 total=weight=0.
 for b in range(len(edges)+1):
  x=metric[left&(bins==b)];y=metric[right&(bins==b)]
  z=min(len(x),len(y))
  if z:total+=z*(x.mean()-y.mean());weight+=z
 return total/weight if weight else np.nan
def calc(r,u,c,o,peak):
 if len(r)!=5 or not np.isfinite(u).all():return {}
 def impact(y,v):
  return np.maximum(y,0).sum()/v[y>0].sum() if v[y>0].sum()>0 else np.nan
 B0=impact(r[:2],u[:2]);B1=impact(r[-2:],u[-2:]);S0=impact(-r[:2],u[:2]);S1=impact(-r[-2:],u[-2:])
 D=impact(r,u)-impact(-r,u)
 pair=match(u,abs(r),r>0,r<0,[.5,1,2,4])
 late=np.arange(5)[:,None];need=match(abs(r),np.log(np.maximum(.001,u)),(late>=3)&(r<0),(late<=1)&(r<0),[5,10,20,40,80])
 daily=np.arange(5);b=u[:,:36].argmax(1);orig=r[daily,b].mean();retain=((c[daily,b+12]/o[daily,b]-1)*1e4).mean()
 runs=[];cost=[];miss=[]
 for y,v,p in zip(r,u,c):
  starts=np.flatnonzero((y<0)&np.r_[True,y[:-1]>=0]);ends=np.flatnonzero((y<0)&np.r_[y[1:]>=0,True])
  for l,h in zip(starts,ends):
   if h-l>=2 and v[l]*v[h]>0:runs.append(-y[l]/v[l]+y[h]/v[h])
  H=p[:24].argmax();below=np.where(p[H+1:]<p[H])[0]
  if not len(below):cost.append(0.);miss.append(0);continue
  L=H+1+below[0];hit=np.where(p[L:]>=p[H])[0];end=L+hit[0]+1 if len(hit) else 48
  cost.append(np.log1p(end-L+v[L:end].sum()+(48 if not len(hit) else 0)));miss.append(int(not len(hit)))
 return dict(B0=B0,B1=B1,S0=S0,S1=S1,temp=orig-retain,miss=np.mean(miss),runs=float(len(runs)),**dict(zip(fac,[B1-B0,S1-S0,D,np.log(B1/S1)-np.log(B0/S0),pair,need,retain,np.mean(runs) if runs else 0,np.mean(cost),peak])))
def build(k,ev,until=None):
 z=np.load(k+'.npz');idx=a[k].index;dates=z['dt'].astype(str);mask=dates<=until if until else np.ones(len(dates),bool)
 o,c,v=[z[h][mask] for h in 'ocv'];r=1e4*(c/o-1);u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 ix=idx.get_indexer(dates[mask]);assert min(ix)>=0
 pos=np.full(len(idx),-1);pos[ix]=np.arange(len(ix))
 out=[]
 for t in ev.itertuples():
  i=t.i-1;ids=pos[i-4:i+1]
  if min(ids)<0:out.append({});continue
  l,h=idx.get_loc(t.born),idx.get_loc(t.ext);assert l<=h<i
  wave=pos[l:i+1];peak=np.nan
  if min(wave)>=0:
   plus=wave[:h-l+1];minus=wave[h-l+1:]
   def imp(ids,sign):
    p=r[ids]*sign;w=u[ids][p>0].sum()
    return np.maximum(p,0).sum()/w if w>0 else np.nan
   peak=imp(plus,1)-imp(minus,-1)
  out.append(calc(r[ids],u[ids],c[ids],o[ids],peak))
 return pd.DataFrame(out,index=ev.index)
if __name__=='__main__':
 e=read('pred31.csv')['code name group signal sale i G P02 label end20 Rrate Vrate Rdate Vdate r5 r20 vol amt pull y'.split()].merge(s[['code','date','born','ext']].rename(columns={'date':'signal'}),validate='1:1')
 e['X']=(~(e.P02>0)).astype(int);e['GX']=e.X*e.G
 parts=[]
 for k,q in e.groupby('code'):
  m=build(k,q);parts.append(m)
  if k==T:
   for t in ['2026-08-14','2026-09-10','2026-10-28','2026-11-19']:
    f=q[q.signal==t];pd.testing.assert_frame_equal(m.loc[f.index],build(k,f,t))
 e=e.join(pd.concat(parts));assert (e.K02+e.P02).abs().max()<1e-7
 base='r5 r20 vol amt pull G'.split();valid=e[fac+base].notna().all(1)
 e['state']=np.where(e.K01>0,'买强','买弱')+pd.Series(np.where(e.K02>0,'卖强','卖弱'),index=e.index)
 e.loc[e.K01.isna()|e.K02.isna(),'state']=None
 for year in range(2021,2027):
  for h in set(g.values()):
   tr=e[valid&(e.group!=h)&(e.code!=T)&(e.end20<str(year))&e.y.notna()]
   te=e[valid&(e.group==h)&e.signal.str.startswith(str(year))]
   if len(tr)<60 or te.empty:continue
   assert tr.code.nunique()==15
   e.loc[te.index,'nTrain']=len(tr);e.loc[te.index,'maxTrain']=tr.end20.max()
   for nm,cols in [('Base',base),('All',base+fac),('Joint',base+['X','GX'])]+[(p,base+[p]) for p in fac]:
    x=tr[cols];mu=x.mean();sd=x.std().replace(0,1)
    fit=LogisticRegression(C=10/len(tr),tol=1e-9,max_iter=500).fit(((x-mu)/sd).clip(-5,5),tr.y)
    e.loc[te.index,'p'+nm]=fit.predict_proba(((te[cols]-mu)/sd).clip(-5,5))[:,1]
 e.to_csv('features.csv',index=False)

````

### model.py

````python
import numpy as np,pandas as pd
T='002714'
def read(f):return pd.read_csv(f,dtype={'code':str})
s=read('signals.csv').query('side==1')
g=s.set_index('code').sector.replace('港口','航运').to_dict()
names=s.set_index('code').name.to_dict()
a={k:x.set_index('dt').sort_index().loc[:'2026-12-10'].copy() for k,x in read('assets.csv.gz').groupby('code')}
raw=read('daily.csv').set_index('date').loc[:'2026-12-10']
assert raw.index.equals(a[T].index)
P=['P0'+str(i) for i in range(1,9)]
for k,x in a.items():
 x['O']=x.o*x.f;x['C']=x.c*x.f
 if k==T:x['O']=raw.open*raw.factor;x['C']=raw.close*raw.factor
 for n in [1,3]:x['r'+str(n)]=x.C.pct_change(n)
for k,x in a.items():
 for n in ['r1','r3']:x['rel'+n]=x[n]-pd.concat([y[n] for h,y in a.items() if h!=T and h!=k and g[h]==g[k]],axis=1).mean(axis=1)
def minute(k,x):
 z=np.load(k+'.npz');o,c,v=[z[t].astype(float) for t in 'ocv'];d=z['dt'].astype(str)
 assert len(set(d))==len(d) and np.all(d[1:]>d[:-1]) and o.shape==(len(d),48)
 w=pd.DataFrame(v).rolling(20,min_periods=10).median().shift().to_numpy()
 u=v/np.maximum(1,w);r=c/o-1;up=r>0;I=np.arange(len(c));b=np.argmax(np.where(up,u,-1),axis=1)
 def div(p,q):return p/np.where(q>0,q,np.nan)
 def avg(p,q):return div((p*q).sum(1),q.sum(1))
 m=pd.DataFrame(index=d)
 m['eff']=div(np.maximum(r,0).sum(1),(u*up).sum(1))
 m['upvol']=(u*up).sum(1)
 m['vw']=avg((c+o)/2,v);m['above']=c[:,-1]/m.vw-1
 m['keep']=np.clip(div(c[:,-1]-o[I,b],c[I,b]-o[I,b]),-5,5)
 m['sell']=avg(r<0,v)
 m['dense']=avg(c,v*(v>=np.quantile(v,.75,axis=1)[:,None]))
 rec=[];reb=[]
 for j,h in enumerate(b):
  p=c[j];below=np.where(p[h+1:]<p[h])[0]
  l=h+1+below[0] if len(below) else 48
  hit=np.where(p[l:]>=p[h])[0]
  rec.append((hit[0] if len(hit) else 48-l) if up[j,h] else np.nan)
  f=p.argmin()+1
  while f<48 and not up[j,f]:f+=1
  e=f
  while e<48 and up[j,e]:e+=1
  reb.append(r[j,f:e].sum()/u[j,f:e].sum() if e>f and u[j,f:e].sum()>0 else 0.)
 m['rec']=rec;m['reb']=reb
 m=m.reindex(x.index);sl=lambda t:sum((2-i)*t.shift(i) for i in range(5))/10
 m[P[0]]=sl(m.eff);m[P[1]]=m.upvol.rolling(2).mean()/m.upvol.shift(2).rolling(3).mean()-m.vw.rolling(2).mean()/m.vw.shift(2).rolling(3).mean()
 m[P[2]]=m.keep.rolling(5).mean();m[P[3]]=sl(m.rec);m[P[4]]=sl(m.sell);m[P[5]]=sl(np.log(m.dense));m[P[6]]=m.reb.rolling(5).mean();m[P[7]]=x.relr3
 return m.replace([np.inf,-np.inf],np.nan)
def run():
 E=[];B=[];cov=[]
 for k,x in a.items():
  m=minute(k,x);d=x.index;O=x.O.values;C=x.C.values;N=len(d)
  cov.append([k,names[k],g[k],d[0],d[-1],N,m.vw.first_valid_index(),m.vw.last_valid_index(),m.vw.count(),m[P].dropna().shape[0]])
  vol=x.r1.rolling(20).std();amt=x.amount/x.amount.shift().rolling(20).mean()
  for t in s[s.code==k].itertuples():
   i=d.get_loc(t.date)+1
   if i>=N:continue
   assert d[i]==t.entry
   j=next((l+1 for l in range(i,min(i+19,N)) if C[l]<=.97*O[i]),i+20)
   key=dict(code=k,name=t.name,group=g[k],signal=t.date,sale=d[i],i=i,j=j,exit=d[j] if j<N else None)
   label=next((np.sign(C[l]-O[i]) for l in range(i,min(i+10,N)) if abs(C[l]/O[i]-1)>=.03),0) if i+10<=N else np.nan
   E.append(dict(**key,G=t.G,label=label,**m[P].iloc[i-1].to_dict()))
   for l in range(i,min(i+4,N,j)):
    if C[l]<=.97*O[i]:break
    flag=C[l]>max(O[i],C[l-1])
    B.append(dict(**key,day=d[l],step=l-i+1,gap=C[l]/O[i]-1,ret=x.r1.iloc[l],oc=C[l]/O[l]-1,vol=vol.iloc[l],amt=amt.iloc[l],C=int(flag),V=int(flag and m.above.iloc[l]>0 and x.relr1.iloc[l]>0),above=m.above.iloc[l],relative=x.relr1.iloc[l],target=O[j]/O[l+1]-1 if j<N else np.nan,**m[P].iloc[l].to_dict()))
 pd.DataFrame(cov,columns='code name sector start end days first last minutes valid'.split()).to_csv('coverage.csv',index=False)
 e=pd.DataFrame(E);b=pd.DataFrame(B);base='step gap ret oc vol amt'.split()
 models=dict(B=base,D=base+[P[-1]],M=base+P,**{p:base+[p] for p in P})
 good=(b.step<=3)&b[base+P].notna().all(axis=1)
 for y in range(2021,2027):
  for h in set(g.values()):
   tr=b[good&(b.group!=h)&(b.code!=T)&(b.exit<str(y))];te=b[good&(b.group==h)&b.day.str.startswith(str(y))]
   if len(tr)<30 or te.empty:continue
   assert tr.code.nunique()<=15
   for name,cols in models.items():
    X=tr[cols];mu=X.mean();sd=X.std().replace(0,1);Z=((X-mu)/sd).clip(-5,5).values
    Y=tr.target.values;coef=np.linalg.solve(Z.T@Z+len(X)*.1*np.eye(len(cols)),Z.T@(Y-Y.mean()))
    b.loc[te.index,'p'+name]=Y.mean()+((te[cols]-mu)/sd).clip(-5,5).values@coef
   b.loc[te.index,'stocks']=tr.code.nunique();b.loc[te.index,'n']=len(tr)
 b.to_csv('checks.csv',index=False)
 for name,flag in [('C',b.C==1),('C2',b.C==1),('V',b.V==1),('D',b.pD>0),('M',b.pM>0)]:
  f=b[flag&(b.step.between(2,4) if name=='C2' else b.step<=3)].groupby(['code','signal']).step.min()
  e[name]=[min(t.j,t.i+f.get((t.code,t.signal),20)) for t in e.itertuples()]
 e['R']=e.j
 for h in ['R','C','C2','V','D','M']:
  e[h+'date']=[a[t.code].index[l] if l<len(a[t.code]) else None for t,l in zip(e.itertuples(),e[h])]
  e[h+'rate']=[.9985*a[t.code].O.iloc[t.i]/a[t.code].O.iloc[l]-1 if l<len(a[t.code]) else np.nan for t,l in zip(e.itertuples(),e[h])]
 e['end20']=[a[t.code].index[t.i+20] if t.i+20<len(a[t.code]) else None for t in e.itertuples()]
 e.to_csv('events.csv',index=False)
if __name__=='__main__':run()

````

### placebo.py

````python
from model import *
e=read('pred31.csv');ac=read('accounts.csv')
rng=np.random.default_rng(320);N=2000;out=[]
for w in ['主期','分钟','后段']:
 for k,x in a.items():
  ref=ac[(ac.window==w)&(ac.code==k)&(ac.cost==1)&(ac.rule=='GX')].iloc[0]
  dates=x.index;lo=dates.get_loc(ref.start);last=dates.get_loc(ref.end)
  t=e[(e.code==k)&(e.i>lo)&(e.i<=last)].copy().reset_index(drop=True)
  mask=np.tile((t.G.values==1)&~(t.P02.values>0),(N+1,1))
  for _,sub in t[t.P02.notna()&(t.G==1)].groupby(t.signal.str[:4]):
   idx=sub.index.to_numpy()
   mask[1:,idx]=rng.permuted(mask[1:,idx],axis=1)
  real=k==T;O=raw.open.values if real else x.O.values;C=raw.close.values if real else x.C.values
  wait=np.full(N+1,-1);cash=np.full(N+1,400000.);q=np.zeros(N+1)
  def buy(sel,p):
   amount=cash[sel]/(p*1.00045)
   if real:amount=100*(amount//100)
   val=amount*p
   cash[sel]-=val*1.0002+np.maximum(5 if real else 0,val*.00025)
   q[sel]+=amount;wait[sel]=-1
  buy(wait<0,O[lo])
  ev={r.i:r for r in t.itertuples()}
  days=set(ev)|{r.j for r in t.itertuples() if r.j<=last}
  if real:days.update(np.where((raw['div'].values!=0)|(raw.split.values!=1))[0])
  for i in sorted(days):
   if i<=lo or i>last:continue
   p=O[i];r=ev.get(i)
   if real:
    cash+=q*raw['div'].iat[i];q=np.rint(q*raw.split.iat[i])
   if r is not None and not(real and p<=round(raw.ref.iat[i]*.9+1e-8,2)):
    sel=mask[:,r.Index]&(wait<0);amount=q[sel]*.5
    if real:amount=100*(amount//100)
    val=amount*p;cash[sel]+=val*(1-.0002-(.001 if dates[i]<'2023-08-28' else .0005))-np.maximum(5 if real else 0,val*.00025)
    q[sel]-=amount;wait[sel]=r.j
   if real and p>=round(raw.ref.iat[i]*1.1+1e-8,2):
    # retry on the next tradable day
    if (wait==i).any():raise RuntimeError('limit')
   else:buy(wait==i,p)
  v=(cash+q*C[last])/400000-1
  assert np.isclose(ref.ret,v[0]),(w,k,v[0],ref.ret)
  out.append([w,k,names[k],g[k],len(t),sum(~mask[0]),v[0],np.median(v[1:]),np.mean(v[1:]<v[0]-1e-9),np.mean(abs(v[1:]-v[0])<=1e-9),*np.quantile(v[1:],[.025,.975])])
p=pd.DataFrame(out,columns='window code name group n skipped actual median beat tie low high'.split());p.to_csv('placebo.csv',index=False)
print(p[p.code==T].round(4).to_string(index=False))
print(p[p.code!=T].groupby('window').beat.median())

````

### restore.py

````python
from model import *
e=read('pred31.csv');ac=read('accounts.csv')
rng=np.random.default_rng(320);N=2000;out=[]
for w in ['主期','分钟','十年','后段']:
 for k,x in a.items():
  if k!=T:continue
  ref=ac[(ac.window==w)&(ac.code==k)&(ac.cost==1)&(ac.rule=='GX')].iloc[0]
  dates=x.index;lo=dates.get_loc(ref.start);last=dates.get_loc(ref.end)
  t=e[(e.code==k)&(e.i>lo)&(e.i<=last)].copy().reset_index(drop=True)
  idx=t.index[(t.G==1)&(t.P02>0)]
  N=len(idx)
  mask=np.tile((t.G.values==1)&~(t.P02.values>0),(N+1,1))
  mask[np.arange(N)+1,idx]=True
  mask=np.vstack([mask,mask[0]|t.signal.isin(['2022-06-01','2024-03-13']).values]);N+=1
  real=k==T;O=raw.open.values if real else x.O.values;C=raw.close.values if real else x.C.values
  wait=np.full(N+1,-1);cash=np.full(N+1,400000.);q=np.zeros(N+1)
  def buy(sel,p):
   amount=cash[sel]/(p*1.00045)
   if real:amount=100*(amount//100)
   val=amount*p
   cash[sel]-=val*1.0002+np.maximum(5 if real else 0,val*.00025)
   q[sel]+=amount;wait[sel]=-1
  buy(wait<0,O[lo])
  ev={r.i:r for r in t.itertuples()}
  days=set(ev)|{r.j for r in t.itertuples() if r.j<=last}
  if real:days.update(np.where((raw['div'].values!=0)|(raw.split.values!=1))[0])
  for i in sorted(days):
   if i<=lo or i>last:continue
   p=O[i];r=ev.get(i)
   if real:
    cash+=q*raw['div'].iat[i];q=np.rint(q*raw.split.iat[i])
   if r is not None and not(real and p<=round(raw.ref.iat[i]*.9+1e-8,2)):
    sel=mask[:,r.Index]&(wait<0);amount=q[sel]*.5
    if real:amount=100*(amount//100)
    val=amount*p;cash[sel]+=val*(1-.0002-(.001 if dates[i]<'2023-08-28' else .0005))-np.maximum(5 if real else 0,val*.00025)
    q[sel]-=amount;wait[sel]=r.j
   if real and p>=round(raw.ref.iat[i]*1.1+1e-8,2):
    # retry on the next tradable day
    if (wait==i).any():raise RuntimeError('limit')
   else:buy(wait==i,p)
  v=(cash+q*C[last])/400000-1
  assert np.isclose(ref.ret,v[0]),(w,k,v[0],ref.ret)
  gret=ac[(ac.window==w)&(ac.code==k)&(ac.cost==1)&(ac.rule=='G')].iloc[0].ret
  if w in ['十年','分钟']:out.append([w,'两次同时恢复',np.nan,gret,v[0],v[-1],v[0]-v[-1],v[-1]-gret])
  for j,l in enumerate(idx):
   out.append([w,t.signal.iloc[l],t.Rrate.iloc[l],gret,v[0],v[j+1],v[0]-v[j+1],v[j+1]-gret])
p=pd.DataFrame(out,columns='window signal isolated G GX restore effect vsG'.split());p.to_csv('restore.csv',index=False)
print(p[p.window=='分钟'].round(4).to_string(index=False))

````
