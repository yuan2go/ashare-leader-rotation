# R34 · 全交易日横截面

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

取消顶部预筛选，评估全日历的上下行空间和第一名持仓。剥离行业与波动暴露后再看超额。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究结论 · 9行 × 2列

```text

R34    /    从预警日到全交易日    ·    20股横截面检验

判断 | 不升级选股模型。31项正式检验均未通过Holm。主期第一名未来20日平均收益−0.85%，全池等权+0.78%。

后段收益来源 | 第一名平均收益+3.32%，但74.6%来自波动率最高的四分之一。剔除行业、波动影响后相对等权为−0.11个百分点。

候选因子 | P01上涨保留改善牧原主期空间差误差1.44%，20股仅0.22%。P07也有微弱改善。P03未复制上一轮的局部优势。

模型 | D日线，M加入8组分钟因子。1和3指排名第一和前三等权。EW为20股等权。排名使用同一模型，留行业误差另报。

指标 | 收盘后打分，下一开盘起算。空间差为期间最高上行幅度减最大下行幅度。收益为第20日收盘相对开盘。下行列用正幅度。

时间 | 早期2021至2022年，主期2023-01-03至2025-08-29，后段2025-09-01至2026-08-06，牧原延至12-10。历史已见。

口径 | 每日收益样本重叠，不可直接复利。轮换仅每20日持有一次，按20个起点分别测算，统一单轮扣0.15%，回撤按期末统计。

局限 | 固定四行业，未计涨停排队及整手。已选历史样本可能有幸存偏差。单票策略尚不适合直接部署。

```

### 选股比较 · 22行 × 10列

```text

20个交易日，每天观察，未扣费用。EW的上下幅度为成分股各自极值的均值。

窗口 | 规则 | 天数 | 平均收益 | 中位收益 | 正收益率 | 跑赢等权 | 上行幅度 | 下行幅度 | 最差十分位点

主期 | D1 | 625 | -0.0040909667614127 | 0.0013736263736263 | 0.5072 | 0.3808 | 0.076966896961489 | 0.0651016662200046 | -0.0978722152081858

主期 | D3 | 625 | -0.000181496196502 | -0.0018070070886468 | 0.4848 | 0.4112 | 0.0793728215186788 | 0.0647561542211504 | -0.0673619744625361

主期 | M1 | 625 | -0.0085082762035609 | -0.0097087378640776 | 0.448 | 0.3632 | 0.0741786387252326 | 0.0667875166751717 | -0.1058989253152035

主期 | M3 | 625 | 0.0006066677088253 | -0.0008597340581145 | 0.4976 | 0.4096 | 0.0772645514608841 | 0.0611299906363528 | -0.0722090229481175

主期 | EW | 625 | 0.0077809708456947 | 0.0075299334982321 | 0.5616 |  | 0.076244180083639 | 0.0557075214379127 | -0.0498162627702689

后段 | D1 | 205 | 0.0303863762849453 | 0.017123287671233 | 0.5609756097560976 | 0.5219512195121951 | 0.1681409793045485 | 0.095053274200454 | -0.1738961257455741

```

### 行业波动诊断 · 22行 × 7列

```text

事后敏感性。同行同波动对照为同板块中波动最接近的另一只股票。

窗口 | 方法 | 波动分位 | 收益 | 超额 | 下行 | 上行

主期 | 原模型 | 0.7572 | -0.0085082762035609 | -0.0162892470492556 | 0.0667875166751717 | 0.0741786387252326

主期 | 同行同波动对照 | 0.67328 | 0.0043950379030259 | -0.0033859329426687 | 0.0580999173575309 | 0.076691312509256

主期 | 最高波动 | 1 | -0.0125039314792244 | -0.0202849023249191 | 0.0719470329384826 | 0.0753425886628609

主期 | 行业中性 | 0.7317600000000001 | -0.0006354373764076 | -0.0084164082221023 | 0.062875781958396 | 0.0779223373587893

主期 | 行业波动中性 | 0.524 | -0.0002293319796333 | -0.008010302825328 | 0.0596566668689243 | 0.0729814838920081

合计 | 原模型 | 0.6882509505703421 | 0.0182650634654195 | 0.0030489161948014 | 0.0736255790159375 | 0.113653131084628

```

### 牧原反例 · 11行 × 11列

```text

20日未满留空。模型仅以其他三个行业15股既往成熟样本训练。

预警 | 上涨保留 | 下跌恢复 | 同跌幅量差 | 日线空间差 | 分钟空间差 | 预计上行 | 预计下行 | 实际上行 | 实际下行 | 期末收益

2021-01-29 | 2.147444448368564 | 1.220060397380894 | -0.2823766092362265 | 0.0382913832959603 | -0.0643972332165978 | 0.051777413487082 | 0.1161746467036798 | 0.4395604395604398 | 0.017142857142857 | 0.2407692307692308

```

### 留行业 · 258行 × 9列

```text

P01至P08为分别加入D，M为全部。edge为空间差，up和down为上下行幅度，ret为期末收益。

窗口 | 样本 | 目标 | 模型 | 样本数 | 误差改善 | 均方根误差 | 秩相关 | 改善股数

主期 | 牧原 | up5 | D | 625 | 0 | 0.0359767657559104 | 0.0848801757210039 | 0

```

### 收益空间 · 98行 × 9列

```text

同一20日成熟样本比较5、10、20日的实际分布。

窗口 | 样本 | 期限 | 指标 | 样本量 | 10分位 | 中位 | 90分位 | 均值

主期 | 牧原 | 5 | up | 625 | 0.0035565063747753 | 0.021774193548387 | 0.0690730481134962 | 0.0316218372655322

```

### 排名能力 · 42行 × 7列

```text

每日横截面Spearman秩相关的均值。

窗口 | 模型 | 天数 | 收益IC | 正IC比例 | 空间差IC | 下行IC

主期 | D | 625 | -0.0351484141235215 | 0.4656 | -0.0196416444911463 | 0.1258681070642057

```

### 单因子 · 70行 × 7列

```text

原值因子相关，AD和AM为同池模型输出。

窗口 | 因子 | 收益IC | 空间差IC | 上行IC | 下行IC | 波动IC

主期 | keep | 0.001900722918825 | 0.0149690338692324 | 0.0051549069721744 | -0.0305840714584447 | -0.0322718796992481

```

### 行业选择 · 18行 × 8列

```text

按M第一名所属行业拆分。

窗口 | 行业 | 第一名次数 | 日波动 | 波动分位 | 收益 | 超额 | 下行

主期 | 养殖 | 200 | 0.0226426752596445 | 0.73275 | -0.0110061722139689 | -0.0324771275189464 | 0.0694173529311316

```

### 五分组 · 22行 × 10列

```text

每组4只，1为最高分。

窗口 | 组别 | 日波动 | 波动分位 | 预测空间差 | 实际空间差 | 上行 | 下行 | 收益 | 超额

主期 | 1 | 0.020862621779607 | 0.67704 | 0.0469679350009652 | 0.0170517475544426 | 0.0769444743419523 | 0.0598927267875096 | 0.002116712591061 | -0.0056642582546336

```

### 20日起点 · 402行 × 7列

```text

初始40万元，分别模拟20种起点，不可将不同起点收益相加。

窗口 | 规则 | 起点偏移 | 轮数 | 累计净收益 | 期末回撤 | 模拟资产

主期 | EW | 0 | 32 | 0.2514664084845155 | -0.1590542886674955 | 500586.5633938062

```

### 每日历史 · 1317行 × 13列

```text

跨窗口连续回顾，仅已满20日样本。

窗口 | 日期 | 第一 | 第二 | 第三 | 第一预计空间差 | M1 | M3 | D1 | D3 | EW | 第一下行 | 第一上行

合计 | 2021-01-04 | 上港集团 | 天康生物 | 中远海能 | 0.0984293559453256 | -0.0534188034188033 | -0.0604649979649979 | -0.1184346035015447 | -0.0791098657988461 | -0.0746166898460226 | 0.0641025641025639 | 0.0897435897435898

```

### 统计检验 · 33行 × 7列

```text

IC为相关系数差，其他为误差降幅或20日收益差。未校正区间。

对比 | 日期数 | 改善 | 区间下界 | 区间上界 | 原始p | 校正p

20股_P01 | 625 | 0.002168133664352 | -0.0005399343112248 | 0.004814632186497 | 0.0563887222555488 | 1

```

### 训练审计 · 32行 × 6列

```text

pool为20股排名模型，其他模型均留出整个行业。

年份 | 排除行业 | 样本数 | 训练股数 | 标签截止 | 预测行数

2021 | pool | 1640 | 20 | 2020-12-31 | 4860

```

## 来源与复核

原研究包 `Muyuan_R34.zip` SHA256 `883adff207530b8475960ef4d0c669e5869c7b2cd6e15d702a5f46edec94969f`

原表 `Muyuan_R34.xlsx` SHA256 `f6fc34632d72f811afca3d926270dfe2c386303146e8cc603a1298656e9aaf84`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README.md

````text
# 第34轮 全交易日量价因子与周期股选择

结论及精确结果见工作簿。历史验证不支持用当前第一名替代全池。行情为上轮归档，source和data_notes是继承的上游来源说明。包内直接用assets.csv.gz和21份npz重算，不用另下上游文件。输入SHA256见lock34。没有重新逐笔向交易所核实。固定样本与历史反复使用限制外推。没有将结果写入ALR或AQL实盘。

## 运行
安装requirements.txt中的依赖，进入目录按顺序执行下列命令。中间文件panel.csv.gz及scores.csv.gz可重建。

    sha256sum -c lock34
    python build.py
    OPENBLAS_NUM_THREADS=1 python train.py
    python evaluate.py
    python check.py
    python diagnostic.py
    python book.py

## 量价定义
相对量为当前5分钟成交量除过去20日相同时段中位数（最小分母1）。阴阳实体仅近似买卖方向，不能推断交易者身份。预热24个股票交易日，余30,617条含未成熟数据。缺失因子只填训练中位数；训练全缺失填零。P05至少60个有效值。牧原四个截断日从头计算与完整样本当日结果一致。

1. 上涨保留keep。每日上午相对量最大阳线，15、30、60、120交易分钟后收价相对冲击开价的变化除实体。截尾±5后期限等权，再取近5日均值，至少3日。
2. 下跌恢复recover。阴线镜像，收复全部为1，跌破原收价为负。可超1。
3. sellCost按阴线实体幅度5、10、20、40、80基点分层，近五日末两日减首两日相对量对数均值差，各层以两段较少根数加权。
4. buyCost对阳线同算。
5. buyRank、sellRank为5日同方向实体之和除相对量和在120日中的历史分位。
6. drift1/3/5为每日最大相对量根开盘到后1、3、5日收盘变化乘根方向并除以冲击日20日波动。每个期限到期后才可计入最近5次均值。
7. center取日内量前四分之一各根收盘的量权重心5日变化，hhi为日量份额平方和的五日均值。
8. change3/5/10为各期限买卖效率比对数与同长度上一窗口之差。
9. 次开到第5/10/20个交易日，以复权最高和最低计算上下极值距离，另给到期收盘收益。所有正式期限比较用同一20日成熟行。进入日缺开盘持现金，缺收盘以前收估值。极值是事后诊断，无法同时成交。
10. 差值edge=上行减下行。每日收盘计算D和M，D含5/20/60收益、20日日波动、相对前20日均额、收盘在当日区间位置。M加入全部。按自然年扩展训练，最晚20日标签在上年或更早，同年不更新。标准化只用训练样本，截断5，岭惩罚0.1N。日期以交易日历为准。留行业L预测不使用牧原或目标同行；横截面A统一用前期20股，排除牧原。不是实时信号。
11. cases中三个已知误卖日及其他观察例不作择参。早期2021年每个行业外模型训练仅1230行，日期有限。2026年11月19日20日未满，目标留空。与上轮卖出回补率定义不同。
12. 每天要求有20只当日分数，按A预测edge20降序，前1、前3与20股等权比较。主期625个日期是重叠机会。合计窗口跨越各分段边界，不能将分段数量简单相加。20个起点每20日持有一轮，次开至第20日收盘，按复权分割份额，单轮资产乘0.9985。缺完整横截面的起点轮次持现金。回撤为轮末抽样，会漏掉期间低点。忽略涨跌停、冲击、税率变化、整手、停牌退出延迟。无模拟具体经纪商成交的含义。

## 推断边界
主期31项同时校正。60日循环块，同步5000次，居中单侧，区间未校正。秩相关为同日股票之间的Spearman相关；留行业工作表中ic为预测与实际的合并相关。诊断为事后检查，按当日四行业虚拟变量以及过去20日波动对原排名分数回归，按残差重排。非因果分解。同行对照取波动最接近的另一只。无单股方向择优、无依据后段结果调参。因子分位、诊断、各期限统计未作独立显著性声明。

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
R34 固定方案。只用归档真实行情，收盘出分，次开起计。所有可观测交易日，取消顶部筛选。主验证2023-01-03至2025-08-29，后段2025-09-01至20股2026-08-06、牧原12-10，按窗口内标签完整性评估。固定四行业20只，牧原不参与训练。每年初拟合，训练最晚20日结果早于当年。横截面排名同一模型训练20股；另按目标行业剔除5只重估，并用于牧原。日线基准D为5/20/60日收益、20日波动、当日成交额相对过去20日、收盘位置。M加八组。训练标准化截断5，岭惩罚0.1N；历史不足不向未来取数，匹配空值用训练中位数。
P01/02沿用15、30、60、120分钟保留与恢复五日均值。P03/04相同跌涨幅分层所需相对量末两日减首两日。P05单位量推动效率五日值的120日分位。P06最大量冲击后1、3、5日有符号变化，只用已成熟冲击。P07密集量价格重心五日漂移与日内集中度。P08三五十日买卖效率对数比变化。P09次开至5/10/20日极值空间及收益。P10评分为预测上行空间减下行空间。P11复核2021-01-29、09-02与2026-06-30，未满训练年只显示历史特征与结果。P12每天排名，第一、前三、全池等权与D比较，20日起点轮换，不按收益挑起点。
主期检验两组（牧原和留行业20股）各八组单独加D和全部加D的20日空间差平方误差改善，另20股共同模型九组日截面秩相关增量（目标20日收盘收益）及M第一/前三对D和全池四项收益差。共31项单侧60交易日循环块5000次Holm。未通过不升级。后段历史已见，不作自然盲测。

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

### book.py

````python
import pandas as pd,xlsxwriter
def read(f):return pd.read_csv(f+'.csv',dtype={'code':str})
w=xlsxwriter.Workbook('Muyuan_R34.xlsx')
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
s=w.add_worksheet('研究结论');s.hide_gridlines(2);s.set_column(0,0,22);s.set_column(1,1,102);s.merge_range('A1:B1','R34    /    从预警日到全交易日    ·    20股横截面检验',hd);s.set_row(0,34)
for i,(k,v) in enumerate([
('判断','不升级选股模型。31项正式检验均未通过Holm。主期第一名未来20日平均收益−0.85%，全池等权+0.78%。'),
('后段收益来源','第一名平均收益+3.32%，但74.6%来自波动率最高的四分之一。剔除行业、波动影响后相对等权为−0.11个百分点。'),
('候选因子','P01上涨保留改善牧原主期空间差误差1.44%，20股仅0.22%。P07也有微弱改善。P03未复制上一轮的局部优势。'),
('模型','D日线，M加入8组分钟因子。1和3指排名第一和前三等权。EW为20股等权。排名使用同一模型，留行业误差另报。'),
('指标','收盘后打分，下一开盘起算。空间差为期间最高上行幅度减最大下行幅度。收益为第20日收盘相对开盘。下行列用正幅度。'),
('时间','早期2021至2022年，主期2023-01-03至2025-08-29，后段2025-09-01至2026-08-06，牧原延至12-10。历史已见。'),
('口径','每日收益样本重叠，不可直接复利。轮换仅每20日持有一次，按20个起点分别测算，统一单轮扣0.15%，回撤按期末统计。'),
('局限','固定四行业，未计涨停排队及整手。已选历史样本可能有幸存偏差。单票策略尚不适合直接部署。')],1):
 s.write(i,0,k,hh);s.write(i,1,v,style(text_wrap=True,bg_color='#F1F5FA' if i%2 else '#FFFFFF'));s.set_row(i,42)
tab('选股比较',read('rank'),'窗口 规则 天数 平均收益 中位收益 正收益率 跑赢等权 上行幅度 下行幅度 最差十分位点','20个交易日，每天观察，未扣费用。EW的上下幅度为成分股各自极值的均值。','avg median pos beat up dn low')
tab('行业波动诊断',read('diagnostic'),'窗口 方法 波动分位 收益 超额 下行 上行','事后敏感性。同行同波动对照为同板块中波动最接近的另一只股票。','vrank ret excess dn up')
tab('牧原反例',read('cases'),'预警 上涨保留 下跌恢复 同跌幅量差 日线空间差 分钟空间差 预计上行 预计下行 实际上行 实际下行 期末收益','20日未满留空。模型仅以其他三个行业15股既往成熟样本训练。','LD_edge20 LM_edge20 LM_up20 LM_down20 up20 down20 ret20')
tab('留行业',read('effect'),'窗口 样本 目标 模型 样本数 误差改善 均方根误差 秩相关 改善股数','P01至P08为分别加入D，M为全部。edge为空间差，up和down为上下行幅度，ret为期末收益。','gain rmse')
tab('收益空间',read('dist'),'窗口 样本 期限 指标 样本量 10分位 中位 90分位 均值','同一20日成熟样本比较5、10、20日的实际分布。','p10 median p90 mean')
tab('排名能力',read('ic'),'窗口 模型 天数 收益IC 正IC比例 空间差IC 下行IC','每日横截面Spearman秩相关的均值。','positive')
tab('单因子',read('rawic'),'窗口 因子 收益IC 空间差IC 上行IC 下行IC 波动IC','原值因子相关，AD和AM为同池模型输出。')
tab('行业选择',read('selection'),'窗口 行业 第一名次数 日波动 波动分位 收益 超额 下行','按M第一名所属行业拆分。','vol vRank ret excess dn')
tab('五分组',read('buckets'),'窗口 组别 日波动 波动分位 预测空间差 实际空间差 上行 下行 收益 超额','每组4只，1为最高分。','vol vrank AM_edge20 edge20 up20 down20 ret20 excess')
tab('20日起点',read('phase'),'窗口 规则 起点偏移 轮数 累计净收益 期末回撤 模拟资产','初始40万元，分别模拟20种起点，不可将不同起点收益相加。','ret dd')
q=pd.read_csv('dailyRank.csv',dtype={'one':str,'two':str,'three':str})
names=pd.read_csv('universe.csv',header=None,dtype=str).set_index(0)[1]
for h in ['one','two','three']:q[h]=q[h].map(names)
tab('每日历史',q[q.window=='合计'],'窗口 日期 第一 第二 第三 第一预计空间差 M1 M3 D1 D3 EW 第一下行 第一上行','跨窗口连续回顾，仅已满20日样本。','estimated M1 M3 D1 D3 EW downside upside')
tab('统计检验',read('stats'),'对比 日期数 改善 区间下界 区间上界 原始p 校正p','IC为相关系数差，其他为误差降幅或20日收益差。未校正区间。')
tab('训练审计',read('trainlog'),'年份 排除行业 样本数 训练股数 标签截止 预测行数','pool为20股排名模型，其他模型均留出整个行业。')
w.close()

````

### build.py

````python
import numpy as np,pandas as pd
T='002714'
U=pd.read_csv('universe.csv',header=None,dtype=str).replace('港口','航运')
U.loc[20]=[T,'牧原股份','养殖'];U=U.set_index(0)
A=pd.read_csv('assets.csv.gz',dtype={'code':str})
cal=pd.Index(sorted(A.dt.unique()))
F={1:['keep'],2:['recover'],3:['sellCost'],4:['buyCost'],5:['buyRank','sellRank'],6:['drift1','drift3','drift5'],7:['center','hhi'],8:['change3','change5','change10']}
D=['r5','r20','r60','vol','amount','position']
def feat(k,cut='2026-12-10'):
 z=np.load(k+'.npz');dates=z['dt'].astype(str);ok=dates<=cut;dates=dates[ok]
 o,c,v=[z[h][ok].astype(float) for h in 'ocv'];ix=np.arange(len(o))
 x=A[(A.code==k)&(A.dt<=cut)].set_index('dt').sort_index()
 assert len(set(dates))==len(dates) and set(dates)<=set(x.index) and o.shape==(len(dates),48)
 C=x.c*x.f;O=x.o*x.f;H=x.h*x.f;L=x.l*x.f
 m=pd.DataFrame(index=dates)
 for n in [5,20,60]:m['r'+str(n)]=C.pct_change(n)
 m['vol']=C.pct_change().rolling(20).std();m['amount']=x.amount/x.amount.shift().rolling(20).mean();m['position']=((C-L)/(H-L)).fillna(.5)
 u=v/np.maximum(1,pd.DataFrame(v).rolling(20).median().shift().values)
 r=1e4*(c/o-1)
 eff={}
 for sign,title,hname in [(1,'buy','keep'),(-1,'sell','recover')]:
  b=np.where(sign*r[:,:24]>0,u[:,:24],-1).argmax(1)
  base=o[ix,b];mag=sign*(c[ix,b]-base)
  p=np.array([sign*(c[ix,b+j]-base)/np.where((mag>0)&np.isfinite(u[ix,b]),mag,np.nan) for j in [3,6,12,24]])
  m[hname]=pd.Series(np.clip(p if sign==1 else 1-p,-5,5).mean(0),index=dates).rolling(5,min_periods=3).mean()
  pos=sign*r>0;su=pd.Series((u*pos).sum(1),index=dates);sr=pd.Series(np.maximum(sign*r,0).sum(1),index=dates)
  eff[title]={n:sr.rolling(n).sum()/su.rolling(n).sum() for n in [3,5,10]}
  m[title+'Rank']=eff[title][5].rolling(120,min_periods=60).rank(pct=True)
  weights=np.zeros(len(c));total=weights.copy()
  for a,b0 in zip([0,5,10,20,40,80],[5,10,20,40,80,np.inf]):
   mask=pos&(abs(r)>=a)&(abs(r)<b0)
   count=pd.Series(mask.sum(1)).rolling(2).sum()
   mean=pd.Series((mask*np.log(np.maximum(u,.001))).sum(1)).rolling(2).sum()/count
   w=np.minimum(count,count.shift(3)).fillna(0).values
   total+=w*(mean-mean.shift(3)).fillna(0).values;weights+=w
  m[title+'Cost']=total/np.where(weights>0,weights,np.nan)
 for n in [3,5,10]:
  ratio=np.log(eff['buy'][n]/eff['sell'][n])
  m['change'+str(n)]=ratio-ratio.shift(n)
 j=u.argmax(1);base=pd.Series(o[ix,j],index=dates);side=pd.Series(np.sign(r[ix,j]),index=dates);close=pd.Series(c[:,-1],index=dates)
 for n in [1,3,5]:m['drift'+str(n)]=((close/base.shift(n)-1)*side.shift(n)/m.vol.shift(n)).rolling(5).mean()
 dense=v*(v>=np.quantile(v,.75,axis=1)[:,None])
 m['center']=pd.Series((dense*c).sum(1)/dense.sum(1),index=dates).pct_change(5)
 m['hhi']=pd.Series(((v/v.sum(1)[:,None])**2).sum(1),index=dates).rolling(5).mean()
 m['code']=k;m['name']=U.loc[k,1];m['sector']=U.loc[k,2]
 m['date']=m.index
 return m.iloc[24:].replace([np.inf,-np.inf],np.nan)
def labels(k):
 x=A[A.code==k].set_index('dt').reindex(cal)
 C=(x.c*x.f).ffill();O=(x.o*x.f).shift(-1);H=(x.h*x.f).fillna(C);L=(x.l*x.f).fillna(C)
 y=pd.DataFrame(index=cal);y['noOpen']=O.isna()
 for n in [5,10,20]:
  s=str(n);y['end'+s]=pd.Series(cal,index=cal).shift(-n)
  y['up'+s]=(H.rolling(n).max().shift(-n)/O-1).clip(lower=0)
  y['down'+s]=(1-L.rolling(n).min().shift(-n)/O).clip(lower=0)
  y['edge'+s]=y['up'+s]-y['down'+s];y['ret'+s]=C.shift(-n)/O-1
  y.loc[O.isna()&y['end'+s].notna(),['up'+s,'down'+s,'edge'+s,'ret'+s]]=0.
  y['halt'+s]=x.c.shift(-n).isna()
 return y
if __name__=='__main__':
 rows=[]
 for k in U.index:
  m=feat(k)
  if k==T:
   for day in ['2021-01-29','2021-09-02','2026-06-30','2026-10-28']:pd.testing.assert_series_equal(m.loc[day],feat(k,day).loc[day])
  rows.append(m.join(labels(k)))
 df=pd.concat(rows,ignore_index=True)
 assert not df.duplicated(['code','date']).any()
 print(len(df),df.groupby('code').size().min(),df.noOpen.sum())
 df.to_csv('panel.csv.gz',index=False)

````

### check.py

````python
from build import *
p=pd.read_csv('scores.csv.gz',dtype={'code':str})
df=p[p.code==T].copy()
cases=df[df.date.isin(['2021-01-29','2021-09-02','2022-06-01','2024-03-13','2026-06-30','2026-08-14','2026-09-10','2026-10-28','2026-11-19'])]
cases=cases['date keep recover sellCost LD_edge20 LM_edge20 LM_up20 LM_down20 up20 down20 ret20'.split()]
cases.to_csv('cases.csv',index=False);print(cases.round(4).to_string(index=False))
d=pd.read_csv('dailyRank.csv',dtype={'one':str,'two':str,'three':str})
s=p[p.code!=T].merge(d[['window','date','one']],on='date');s['picked']=s.code==s.one
s['vrank']=s.groupby(['window','date']).vol.rank(pct=True)
s['win']=s.groupby(['window','date']).ret20.transform('mean');s['excess']=s.ret20-s.win
s['bucket']=s.groupby(['window','date']).AM_edge20.rank(ascending=False,method='first').sub(1).floordiv(4)+1
y=s.groupby(['window','bucket'])[['vol','vrank','AM_edge20','edge20','up20','down20','ret20','excess']].mean()
y.to_csv('buckets.csv');print(y.loc[['主期','后段']].round(4))
rows=[];effects=[]
for w,v in s.groupby('window'):
 for h,g in v[v.picked].groupby('sector'):
  rows.append([w,h,len(g),g.vol.mean(),g.vrank.mean(),g.ret20.mean(),g.excess.mean(),g.down20.mean()])
 for col in ['keep','recover','sellCost','buyCost','buyRank','sellRank','drift1','drift3','drift5','center','hhi','change3','change5','change10','vol','AD_edge20','AM_edge20']:
  r=v.pivot(index='date',columns='code',values=col).rank(axis=1)
  def ic(t):return r.corrwith(v.pivot(index='date',columns='code',values=t).rank(axis=1),axis=1).mean()
  effects.append([w,col,ic('ret20'),ic('edge20'),ic('up20'),ic('down20'),ic('vol')])
 z=v[v.picked];print(w,len(z),z.vrank.mean(),(z.vrank>.75).mean(),z.noOpen.sum(),z.halt20.sum())
pd.DataFrame(rows,columns='window sector selected vol vRank ret excess dn'.split()).to_csv('selection.csv',index=False)
pd.DataFrame(effects,columns='window factor returnIC edgeIC upIC downIC volIC'.split()).to_csv('rawic.csv',index=False)
z=pd.read_csv('phase.csv')
g=z.groupby(['window','rule']).ret.agg(['min','median','max'])
g.to_csv('phasesummary.csv');print(g.loc[['主期','后段']].round(3))
print(pd.read_csv('effect.csv').query('target=="edge20"').pivot(index='model',columns=['window','sample'],values='gain').round(4).to_string())

````

### diagnostic.py

````python
from build import *
p=pd.read_csv('scores.csv.gz',dtype={'code':str})
p=p[p.code!=T].set_index('date')
r=pd.read_csv('dailyRank.csv',dtype={'one':str})
out=[]
for d,v in p.groupby(level=0):
 if len(v)!=20 or v.AM_edge20.isna().any() or v.ret20.isna().any():continue
 v=v.reset_index(drop=True);t=v.AM_edge20.idxmax()
 vr=v.vol.rank(pct=True)
 X=pd.get_dummies(v.sector,dtype=float).values
 score=v.AM_edge20.values
 neutral=lambda mat:score-mat@np.linalg.lstsq(mat,score,rcond=None)[0]
 picks={'原模型':t,'同行同波动对照':((v.vol-v.vol[t]).abs().where((v.sector==v.sector[t])&(v.index!=t))).idxmin(),'最高波动':v.vol.idxmax(),'行业中性':neutral(X).argmax(),'行业波动中性':neutral(np.column_stack((X,v.vol))).argmax()}
 for k,i in picks.items():out.append([d,k,v.code[i],v.sector[i],vr[i],v.ret20[i],v.ret20[i]-v.ret20.mean(),v.down20[i],v.up20[i]])
q=pd.DataFrame(out,columns='date model code sector vrank ret excess dn up'.split()).merge(r[['window','date']],on='date')
z=q.groupby(['window','model'])[['vrank','ret','excess','dn','up']].mean();z.to_csv('diagnostic.csv');print(z.round(4))

````

### evaluate.py

````python
from build import *
p=pd.read_csv('scores.csv.gz',dtype={'code':str})
periods={'主期':('2023-01-03','2025-08-29'),'后段':('2025-09-01','2026-08-06'),'早期':('2021-01-01','2022-12-31'),'合计':('2021-01-01','2026-08-06')}
mods=['D']+['P0'+str(i) for i in range(1,9)]+['M']
tests=[];report=[];dist=[];rank=[];daily=[];ic=[];phase=[];sector=[]
d=cal[(cal>=periods['主期'][0])&(cal<=periods['主期'][1])]
n=len(d);ids=np.random.default_rng(34).integers(n,size=(5000,(n+59)//60));lens=np.minimum(60,n-60*np.arange(ids.shape[1]))
def test(name,delta,scale):
 v=delta.reindex(d,fill_value=0).values;cs=np.r_[0,np.cumsum(np.r_[v,v[:60]])];bt=(cs[ids+lens]-cs[ids]).sum(1);obs=v.sum()
 tests.append([name,len(delta),obs/scale,*np.percentile(bt/scale,[2.5,97.5]),(1+sum(bt>=2*obs))/5001])
def corr(x,y):
 x=pd.DataFrame(x).rank(axis=1);y=pd.DataFrame(y).rank(axis=1)
 return x.corrwith(y,axis=1).values
for win,(lo,hi) in periods.items():
 for k,tag in [(True,'牧原'),(False,'20股')]:
  end='2026-12-10' if k and win in ['后段','合计'] else hi
  q=p[((p.code==T)==k)&(p.date>=lo)&(p.end20<=end)&p.LM_edge20.notna()]
  for h in [5,10,20]:
   for col in ['up','down','ret','edge']:
    t=col+str(h);y=q[t];base=(q['LD_'+t]-y)**2
    dist.append([win,tag,h,col,len(y),*y.quantile([.1,.5,.9]),y.mean()])
    for m in (mods if t=='edge20' else ['D','M']):
     err=(q['L'+m+'_'+t]-y)**2
     gain=1-err.sum()/base.sum()
     report.append([win,tag,t,m,len(y),gain,np.sqrt(err.mean()),q['L'+m+'_'+t].corr(y,method='spearman'),sum((base-err).groupby(q.code).sum()>0)])
     if t=='edge20' and win=='主期' and m!='D':test(tag+'_'+m,(base-err).groupby(q.date).sum(),base.sum())
     if not k and t=='edge20' and m!='D':
      for g,v in q.groupby('sector'):sector.append([win,g,m,len(v),1-err[v.index].sum()/base[v.index].sum()])
 x=p[(p.code!=T)&(p.date>=lo)&(p.end20<=hi)&p.AM_edge20.notna()].sort_values(['date','code'])
 dates=x.groupby('date').size();dates=dates[dates==20].index
 x=x[x.date.isin(dates)]
 def arr(c):return x[c].values.reshape(-1,20)
 def series(a):return pd.Series(a,index=dates)
 r=arr('ret20');u=arr('up20');b=arr('down20');codes=arr('code');ii=np.arange(len(dates))
 scores={};rr={'EW':r.mean(1)};observed={}
 for m in mods:
  sc=arr('A'+m+'_edge20');scores[m]=sc
  ci=corr(sc,r);observed[m]=ci;ic.append([win,m,len(ci),np.nanmean(ci),np.mean(ci>0),np.nanmean(corr(sc,u-b)),np.nanmean(corr(sc,b))])
  if win=='主期' and m!='D':test('IC_'+m,series(ci-observed['D']),len(ci))
  if m not in ['M','D']:continue
  order=np.argsort(-sc,axis=1,kind='stable')
  for j in [1,3]:
   key=m+str(j)
   def avg(a):return np.take_along_axis(a,order[:,:j],axis=1).mean(1)
   rr[key]=avg(r)
   rank.append([win,key,len(r),rr[key].mean(),np.median(rr[key]),(rr[key]>0).mean(),(rr[key]>rr['EW']).mean(),avg(u).mean(),avg(b).mean(),np.quantile(rr[key],.1)])
   if win=='主期' and m=='M':
    for ref in ['D'+str(j),'EW']:test(key+'-'+ref,series(rr[key]-rr[ref]),len(r))
 rank.append([win,'EW',len(r),rr['EW'].mean(),np.median(rr['EW']),np.mean(rr['EW']>0),np.nan,u.mean(),b.mean(),np.quantile(rr['EW'],.1)])
 for i,t in enumerate(dates):
  top=order[i,:3];daily.append([win,t,*codes[i,top],sc[i,top[0]],*([rr[k][i] for k in ['M1','M3','D1','D3','EW']]),b[i,top[0]],u[i,top[0]]])
 for key,v in rr.items():
  for offset in range(20):
   ix=cal.get_indexer(dates);use=(ix-cal.get_loc(dates[0]))%20==offset
   returns=v[use];nav=np.r_[1,np.cumprod((1+returns)*.9985)]
   phase.append([win,key,offset,len(returns),nav[-1]-1,min(nav/np.maximum.accumulate(nav)-1),400000*nav[-1]])
def save(x,name,labels):pd.DataFrame(x,columns=labels.split()).to_csv(name+'.csv',index=False)
save(report,'effect','window sample target model n gain rmse ic wins')
save(dist,'dist','window sample days metric n p10 median p90 mean')
save(ic,'ic','window model n rankIC positive edgeIC downsideIC')
save(rank,'rank','window rule n avg median pos beat up dn low')
save(daily,'dailyRank','window date one two three estimated M1 M3 D1 D3 EW downside upside')
save(phase,'phase','window rule offset count ret dd end')
save(sector,'industry','window sector model n gain')
z=pd.DataFrame(tests,columns='test n gain low high p'.split()).sort_values('p')
assert len(z)==31
z['holm']=(z.p*np.arange(len(z),0,-1)).cummax().clip(upper=1);z.to_csv('stats.csv',index=False);print(z.head())
print(pd.read_csv('rank.csv').iloc[:10].round(4).to_string(index=False))

````

### train.py

````python
from build import *
f=pd.read_csv('panel.csv.gz',dtype={'code':str})
f=f[(f.code==T)|(f.date<='2026-08-06')].copy()
Y=[p+str(n) for n in [5,10,20] for p in ['up','down','edge','ret']]
cols=D+sum(F.values(),[]);models={'D':D,**{'P0'+str(k):D+v for k,v in F.items()},'M':cols}
def fit():
 log=[];pred={}
 for year in range(2021,2027):
  for sector in ['pool']+sorted(set(f.sector)):
   pool=sector=='pool'
   tr=f[(f.code!=T)&(f.end20<str(year))&((f.sector!=sector)|pool)]
   te=f[f.date.str.startswith(str(year))&((f.code!=T) if pool else (f.sector==sector))]
   if len(tr)<300 or te.empty:continue
   assert tr.code.nunique()==(20 if pool else 15)
   assert pool or set(tr.code).isdisjoint(te.code)
   log.append([year,sector,len(tr),tr.code.nunique(),tr.end20.max(),len(te)])
   y=tr[Y].values;mu=y.mean(0);med=tr[cols].median().fillna(0);a=tr[cols].fillna(med);b=te[cols].fillna(med)
   sd=a.std().replace(0,1);b=((b-a.mean())/sd).clip(-5,5);a=((a-a.mean())/sd).clip(-5,5)
   for model,ss in models.items():
    z=a[ss].values;w=np.linalg.solve(z.T@z+.1*len(tr)*np.eye(len(ss)),z.T@(y-mu))
    yh=b[ss].values@w+mu
    for j,label in enumerate(Y):
     if label!='edge20' and model not in ['D','M']:continue
     key=('A' if pool else 'L')+model+'_'+label
     if key not in pred:pred[key]=pd.Series(np.nan,index=f.index)
     pred[key].loc[te.index]=yh[:,j]
 pd.DataFrame(log,columns='year sector rows stocks lastLabel testN'.split()).to_csv('trainlog.csv',index=False)
 p=pd.concat([f,pd.DataFrame(pred)],axis=1)
 p.to_csv('scores.csv.gz',index=False)
if __name__=='__main__':fit()

````
