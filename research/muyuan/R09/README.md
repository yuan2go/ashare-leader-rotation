# R09 · 误卖纠错与分级仓位

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

复核10月底信号对应的真实策略，区分原策略与反向确认。反弹后取消与卖后买回产生不同交易成本。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 34行 × 10列

```text

牧原股份    /   09     误卖后的恢复与分级仓位

原版 L 在 10 月 29 日没有卖出。2% 反转策略误卖，等次日恢复可取消，快速纠错可于 11 月 3 日买回。

仅分级卖出 D 十年多 41 股、900 元，最大回撤扩大 1.75 个百分点。三项主检验均未通过。

十年    /    初始 40 万元    ·    基础成本

策略 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 轮次 | 未完

L | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 0

B | 2768214.888337001 | 5.920537220842502 | -0.5458342598546669 | 0.80485506649245 | 32006 | 1385235.628337001 | 64064.2186608887 | 84 | 1

D | 4329543.234464502 | 9.823858086161255 | -0.5927397923074034 | 0.9251861179809768 | 100141 | 2450.624464501627 | 100197.7142898519 | 52 | 0

S | 3390604.744645 | 7.476511861612499 | -0.6334933650682633 | 0.9490850175594636 | 78450 | 780.2446449993877 | 78468.05703876416 | 67 | 0

BF | 2596625.1168985 | 5.491562792246251 | -0.6024187648349045 | 0.8945242444361451 | 30053 | 1298034.9868985 | 60093.15243921547 | 127 | 1

BS | 2846439.171665 | 6.116097929162501 | -0.6273844513054384 | 0.9422591421241988 | 49470 | 708840.4716650002 | 65874.54690268457 | 127 | 1

R | 3167173.8843715 | 6.917934710928749 | -0.5517738604715808 | 0.8362116022083721 | 73227 | 3035.214371499838 | 73297.24333190233 | 70 | 0

分钟    /    初始 40 万元    ·    基础成本

策略 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 轮次 | 未完

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 0.8822503949044729 | 8160 | 3416.637219999946 | 8236.657779223693 | 30 | 0

B | 308301.95014 | -0.22924512465 | -0.5429114092380216 | 0.8099804367888833 | 6880 | 1660.350140000024 | 6917.252639443571 | 50 | 0

D | 361507.3590000001 | -0.0962316024999998 | -0.5905340173459044 | 0.9210457554248008 | 8020 | 4055.959000000003 | 8111.001996858875 | 30 | 0

S | 320463.6531899999 | -0.1988408670250001 | -0.6294957492104152 | 0.939926012532506 | 7140 | 2233.853189999936 | 7190.120107471392 | 40 | 0

SM | 321272.54353 | -0.196818641175 | -0.6222388323038451 | 0.9502935671215272 | 7140 | 3042.743529999992 | 7208.268869867623 | 40 | 0

BF | 306101.75816 | -0.2347456045999999 | -0.5970414147915294 | 0.874508293106697 | 6800 | 3025.758160000027 | 6867.887775633835 | 76 | 0

BS | 290629.8979699999 | -0.2734252550750002 | -0.6263790286496105 | 0.9292008751474812 | 6480 | 1816.297969999898 | 6520.751581108366 | 76 | 0

R | 361916.83808 | -0.0952079048 | -0.5502738969373289 | 0.8314790094592712 | 8120 | 8.438079999934416 | 8120.189321965447 | 44 | 0

七月底    /    初始 40 万元    ·    基础成本

策略 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 轮次 | 未完

L | 468671.8802 | 0.1716797005000001 | -0.0818344468404925 | 0.8995735381144151 | 10500 | 686.880199999985 | 10515.41126766884 | 2 | 0

B | 429694.71985 | 0.0742367996249999 | -0.0643237383985186 | 0.750695789012951 | 9600 | 1822.719850000023 | 9640.89566636751 | 3 | 0

D | 464752.3108 | 0.1618807769999999 | -0.0852716854105121 | 0.9201034021881904 | 10400 | 1224.310799999978 | 10427.46939196769 | 2 | 0

S | 455083.31 | 0.137708275 | -0.102422293984047 | 0.9662357958510436 | 10200 | 469.3100000000122 | 10210.52972851694 | 2 | 0

SM | 455993.172 | 0.1399829299999999 | -0.102422293984047 | 0.9803418986540678 | 10200 | 1379.17200000002 | 10230.94395333184 | 2 | 0

BF | 466856.3832 | 0.167140958 | -0.0694951015284266 | 0.8033712611052146 | 10400 | 3328.383200000011 | 10474.67765761723 | 5 | 0

BS | 462931.88165 | 0.1573297041249999 | -0.0792035001718283 | 0.8822873174797752 | 10300 | 3860.881649999996 | 10386.62512115773 | 5 | 0

R | 454922.0679 | 0.13730516975 | -0.0695465739684242 | 0.8374336323479733 | 10200 | 308.0679000000528 | 10206.9120013462 | 3 | 0

```

### 说明 · 8行 × 1列

```text

牧原股份 002714  第九轮  |  反转、恢复与仓位

安装 requirements.txt，依次 python study.py、python run9.py、python export9.py。study.py 重建第八轮基准，run9.py 校验16项资产到分及核心规则哈希。输入沿用第七、八轮。分钟源、早期极值差异见 input/data_notes.md。plan9.txt 记录先定的主方案，不能证明外部盲测。后加R独立账户、底部和固定名义交易诊断，不用于选参。

区间  十年为2016-12-19至2026-12-17。分钟为2020-09-01至2026-12-10。主期为2023—25，今年为2026年首个交易日至12月10日，近四年和七月底分别从2023-01-03及2026-07-31至12月10日。数字年指每年首日重置40万元，连续年度反映十年账户跨年持仓。不同窗口有重叠。

策略  H+持有并分红再投。L原版按B影子账户趋势破坏或ATR利润保护卖出日降至50%，回调3%或第20次开盘接回。F只加快速纠错。D只分两次卖，低接时全买。S分级买卖加纠错，SM再给二卖和底部确认加分钟条件。B是第八轮局部10日高点后1至5日首次跌2%减半，冷却5日，接回同L。BB改用对称2%底部。BF和BS分别将F和S卖点换为B。R等一日，若收回半数跌幅便取消B，否则再下个开盘减半。GS用综合过滤后的B执行S，GMS再加分钟条件。

执行  复权产生信号，原价次开模拟，单日一笔，卖出受限取消，买入受限顺延，整手取整允许送转零股。现金无息，税前除息日入账。佣金万2.5最低5元、单边滑点万2，卖出税费2023年8月28日前千1其后万5，成本2只翻倍佣金滑点。未估冲击深度、分红税和过户费。权益按收盘，等值股将余额按末收折算。往返从首卖到全接，与该笔不卖对照。负贡献合计、最大单笔未复利。持仓明细只进ZIP。影子信号按原成本固定。

分类  T为20日线下且20日线下行或低于60日线，M为五分钟下行冲击更强且收盘低于近似VWAP。冲击用同向五分钟开收绝对对数变化基点之和除以同向相对量之和，相对量对过去20日同槽中位数，截断0.1至10。R看次日恢复，G=(T或破前10日低收盘)且R，GM=G且M。延迟0对于R/G/GM是事后回看，只有延迟1具备可交易时点。标签按20个收盘首先触及±门限；事件非独立，不能推出机构意图。

追加诊断  同起点每个B独立按5000股比较与不卖的差额，分母为起始5000股市值。允许现金差额，统一原第20开截止，BS首卖一半，回调3%全接，简化底部与整手限制，不是连续账户。底部表对每笔B后跌3%事件比较等确认的买入报价与随后10交易日毛收益，未等到确认按到期买，有重叠。分钟可比为共同样本。检验看日净收益差基点，60日循环块五千次，双侧中心化p，百分位区间，三项Holm。

结论  原L保持基准。10月29日误卖源自B，等待一日能取消，另一路径BS于11月3日接回。单笔改善未转化为稳定的全账户优势。分级D近四年改善，十年回撤扩大。未通过多重检验，不支持用这些历史结果替换实盘策略。

```

### 汇总 · 236行 × 15列

```text

区间 | 策略 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 轮次 | 盈利 | 未完 | 负贡献合计 | 最大单笔

十年 | H+ | 1 | 3477720.911768 | 7.69430227942 | -0.6371714788101484 | 0.9992199293445216 | 80484 | 7.271767999987787 | 80484.16828900717 | 0 | 0 | 0 | 0 | 0

十年 | H+ | 2 | 3475404.879858 | 7.688512199645 | -0.6372125553351968 | 0.9992799507665536 | 80384 | 2012.239858000008 | 80430.56884651701 | 0 | 0 | 0 | 0 | 0

十年 | L | 1 | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 0.8889182881492396 | 100100 | 3321.847879999317 | 100176.876831289 | 52 | 40 | 0 | -1509973.11062 | 170653.4009500002

十年 | L | 2 | 4226256.8402505 | 9.56564210062625 | -0.5802113451092336 | 0.8891554698556038 | 97769 | 1658.350250500487 | 97807.37885328628 | 52 | 40 | 0 | -1498452.176839999 | 166000.8261000002

十年 | B | 1 | 2768214.888337001 | 5.920537220842502 | -0.5458342598546669 | 0.80485506649245 | 32006 | 1385235.628337001 | 64064.2186608887 | 84 | 55 | 1 | -3059041.00035 | 131651.1531499999

十年 | B | 2 | 2669729.278741 | 5.674323196852501 | -0.5503035963423507 | 0.8050171125029965 | 30958 | 1332034.098741 | 61784.98677947235 | 84 | 53 | 1 | -3020660.18486 | 127890.0271000001

十年 | BB | 1 | 2738589.124282 | 5.846472810705 | -0.5663002830397664 | 0.7765954132048116 | 31716 | 1368140.764282 | 63378.59579453829 | 92 | 44 | 1 | -2939490.27144 | 213115.2936

```

### 事件 · 129行 × 13列

```text

信号日 | 收盘 | 次日 | 开盘 | 趋势 | 破低 | 上涨效率 | 下跌效率 | 分钟弱 | 次收 | 等待后保留 | 综合保留 | 方向

2017-01-12 | 23.32 | 2017-01-13 | 23.55 | True | False |  |  |  | 23.14 | True | True | 未决

2017-02-03 | 23.6 | 2017-02-06 | 23.6 | False | False |  |  |  | 23.78 | True | False | 先涨

```

### 分类 · 100行 × 11列

```text

区间 | 门限 | 过滤 | 延迟 | 候选 | 保留 | 先跌 | 先涨 | 未决 | 先跌率 | 先涨率

十年 | 0.03 | B | 0 | 126 | 126 | 60 | 66 | 0 | 0.4761904761904761 | 0.5238095238095238

十年 | 0.03 | T | 0 | 126 | 22 | 9 | 13 | 0 | 0.4090909090909091 | 0.5909090909090909

```

### 订单 · 9467行 × 10列

```text

区间 | 策略 | 成本 | 日期 | 原因 | 价格 | 变动 | 持股 | 现金 | 费用

十年 | H+ | 1 | 2016-12-19 | 起始 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | H+ | 1 | 2017-07-11 | 再投 | 29.23 | 400 | 16600 | 957.600499999995 | 7.3384

```

### 往返 · 4270行 × 11列

```text

区间 | 策略 | 成本 | 首卖日 | 首卖价 | 接回日 | 买价 | 天数 | 原因 | 增益 | 等值增股

十年 | L | 1 | 2016-12-20 | 24.5 | 2016-12-27 | 23.62 | 5 | 低接 | 6750.963900000002 | 285.8155757832346

十年 | L | 1 | 2017-02-16 | 24.01 | 2017-03-16 | 26.67 | 20 | 到期 | -22456.97160000002 | -842.0311811023629

```

### 检验 · 4行 × 7列

```text

区间 | 对照 | 均差bp | 下界 | 上界 | p | Holm

十年 | S-L | -0.7893082536723502 | -2.557893923051864 | 1.055449811919959 | 0.3917216556688662 | 1

分钟 | SM-L | -0.7145202727968891 | -2.285025751127631 | 1.137710243963631 | 0.4071185762847431 | 1

```

### 连续年度 · 122行 × 6列

```text

年度 | 策略 | 期末 | 收益 | 回撤 | 均仓

2016 | H+ | 378598.7389 | -0.05350315275 | -0.07375315275 | 0.9961954169039368

2017 | H+ | 878433.6005 | 1.320223260785933 | -0.1899111111760284 | 0.9974864079334004

```

### 同起点 · 505行 × 7列

```text

信号日 | 基准卖日 | 模式 | 终点 | 原因 | 净差 | 相对差

2017-01-12 | 2017-01-13 | B | 2017-02-17 | 到期 | -3825.345000000001 | -0.0324870063694267

2017-01-12 | 2017-01-13 | BF | 2017-01-23 | 纠错 | -1674.377500000002 | -0.0142197664543524

```

### 底部 · 208行 × 9列

```text

信号日 | 条件 | 触发日 | 买回日 | 延迟 | 到期 | 比原价贵 | 后十日收益 | 分钟可比

2017-03-23 | 低接 | 2017-04-10 | 2017-04-11 | 0 | False | 0 | -0.0127867619405791 | False

2017-03-23 | 底部 | 2017-04-10 | 2017-04-17 | 4 | False | 0.0172997367431364 | 0.0314232902033271 | False

```

## 来源与复核

原研究包 `Muyuan_R9.zip` SHA256 `2491e3dae894e6ad13e88dee7adbd81692745536f43ffc6473e4f617aea6269b`

原表 `Muyuan_R9.xlsx` SHA256 `26335d0affbd036e08151e6acd9dc5b1680de7b52fdda2df5fb7bb4aa9284014`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README9.txt

````text
牧原股份 002714  第九轮  |  反转、恢复与仓位
安装 requirements.txt，依次 python study.py、python run9.py、python export9.py。study.py 重建第八轮基准，run9.py 校验16项资产到分及核心规则哈希。输入沿用第七、八轮。分钟源、早期极值差异见 input/data_notes.md。plan9.txt 记录先定的主方案，不能证明外部盲测。后加R独立账户、底部和固定名义交易诊断，不用于选参。
区间  十年为2016-12-19至2026-12-17。分钟为2020-09-01至2026-12-10。主期为2023—25，今年为2026年首个交易日至12月10日，近四年和七月底分别从2023-01-03及2026-07-31至12月10日。数字年指每年首日重置40万元，连续年度反映十年账户跨年持仓。不同窗口有重叠。
策略  H+持有并分红再投。L原版按B影子账户趋势破坏或ATR利润保护卖出日降至50%，回调3%或第20次开盘接回。F只加快速纠错。D只分两次卖，低接时全买。S分级买卖加纠错，SM再给二卖和底部确认加分钟条件。B是第八轮局部10日高点后1至5日首次跌2%减半，冷却5日，接回同L。BB改用对称2%底部。BF和BS分别将F和S卖点换为B。R等一日，若收回半数跌幅便取消B，否则再下个开盘减半。GS用综合过滤后的B执行S，GMS再加分钟条件。
执行  复权产生信号，原价次开模拟，单日一笔，卖出受限取消，买入受限顺延，整手取整允许送转零股。现金无息，税前除息日入账。佣金万2.5最低5元、单边滑点万2，卖出税费2023年8月28日前千1其后万5，成本2只翻倍佣金滑点。未估冲击深度、分红税和过户费。权益按收盘，等值股将余额按末收折算。往返从首卖到全接，与该笔不卖对照。负贡献合计、最大单笔未复利。持仓明细只进ZIP。影子信号按原成本固定。
分类  T为20日线下且20日线下行或低于60日线，M为五分钟下行冲击更强且收盘低于近似VWAP。冲击用同向五分钟开收绝对对数变化基点之和除以同向相对量之和，相对量对过去20日同槽中位数，截断0.1至10。R看次日恢复，G=(T或破前10日低收盘)且R，GM=G且M。延迟0对于R/G/GM是事后回看，只有延迟1具备可交易时点。标签按20个收盘首先触及±门限；事件非独立，不能推出机构意图。
追加诊断  同起点每个B独立按5000股比较与不卖的差额，分母为起始5000股市值。允许现金差额，统一原第20开截止，BS首卖一半，回调3%全接，简化底部与整手限制，不是连续账户。底部表对每笔B后跌3%事件比较等确认的买入报价与随后10交易日毛收益，未等到确认按到期买，有重叠。分钟可比为共同样本。检验看日净收益差基点，60日循环块五千次，双侧中心化p，百分位区间，三项Holm。
结论  原L保持基准。10月29日误卖源自B，等待一日能取消，另一路径BS于11月3日接回。单笔改善未转化为稳定的全账户优势。分级D近四年改善，十年回撤扩大。未通过多重检验，不支持用这些历史结果替换实盘策略。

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

### plan9.txt

````text
第九轮 | 牧原股份。明确已观察第八轮、10月及11月路径，本轮是规则开发，非盲测。
主对照L为第八轮原策略。B为第八轮2%顶部+3%低接，BB用2%底部。归因用B事件，收盘后发出，次日开盘交易。未来20日收盘相对此开盘先跌5%称延续下跌，先涨5%称误卖风险，其余未决。另用3%、7%检验。事件可重叠，避免把关联当因果。5分钟与日线各自全量窗口，另报2023—25，2026单列。
过滤器T：收盘低于20日均线且20日线下行或低于60日线。M：5分钟阴线每单位同槽相对量产生的绝对对数跌幅大于阳线涨幅效率，且收盘低于近似VWAP。R：观察B后下一交易日，收盘收复信号日收盘到前收的一半以上取消（前收更低则用信号收盘），否则再下一开可卖。G：T或跌破此前10日最低收盘，且R通过。GM再要求M。延迟规则有一天观察优势，按实际成交单报。均基于已知收盘。底部用独立规则，距首次卖价下跌至少3%后，出现阳性日收益且收盘站上5日线，分钟版另要求上涨效率占优和收盘站上VWAP。
主策略S沿用L卖点先减至75%，若后续收盘跌破信号日前10日收盘低点且低于首卖价才减至50%。收盘跌3%先补一级，仍有缺口等到底部确认。收盘收复卖出信号前5日最高收盘或超首卖价3%立即次开全接，统一最晚第20开全接。SM加分钟底部确认，第二卖另要求M。F为L只加快速纠错，D为仅分级卖出保留3%一次接回。BS为B版S，GS为G版S，GMS为GM版SM。另测B只加快纠错BF。初始40万，分红送转、费用、限制沿用，第八轮基准复核，成本倍增，年度重启，按年和分段。主检验S-L十年、SM-L和SM-S分钟日净收益差，60日循环块5000次，Holm校正，另查单笔依赖。不根据收益修改参数。7月31日重启独立复盘。十年没有完整分钟，绝不回填。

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

### export9.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R9.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('结论');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份    /   09     误卖后的恢复与分级仓位',nav)
line(1,'原版 L 在 10 月 29 日没有卖出。2% 反转策略误卖，等次日恢复可取消，快速纠错可于 11 月 3 日买回。')
line(2,'仅分级卖出 D 十年多 41 股、900 元，最大回撤扩大 1.75 个百分点。三项主检验均未通过。')
a=pd.read_csv('R9汇总.csv')
for k,sc in enumerate(['十年','分钟','七月底']):
 j=4+k*10;line(j,sc+'    /    初始 40 万元    ·    基础成本',teal)
 cols='策略 期末 收益 回撤 均仓 实股 现金 等值股 轮次 未完'.split();s.write_row(j+1,0,cols,teal)
 for i,row in enumerate(a[(a.成本==1)&(a.区间==sc)&a.策略.isin(['L','D','S','SM','BS','BF','R','B'])][cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in [2,3,4] else num if x in [1,6,7] else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('说明');sh.set_column(0,0,125)
for i,t in enumerate(open('README9.txt').read().splitlines()):
 sh.set_row(i,135 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '汇总 事件 分类 订单 往返 检验 连续年度 同起点 底部'.split():
 a=pd.read_csv('R9'+name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 均仓 门限 先跌率 先涨率 相对差 比原价贵 后十日收益'.split() else num if a[c].dtype.kind=='f' and name!='检验' else None
  sh.set_column(j,j,17,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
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

### run9.py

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
def fees(i,p,q,m):
 return (max(5.,abs(q)*p*.00025)+abs(q)*p*.0002)*m+max(-q,0)*p*(.001 if D[i]<'2023-08-28' else .0005) if q else 0
assert hashlib.sha256(open('plan9.txt','rb').read()).hexdigest()==open('hash9').read().split()[0]
top=set(get(cp,1,'B',.02));bottom=set(get(cp,-1,'B',.02))
def impact(sign):
 r=b.r*sign
 return (day(r.clip(lower=0)).sum()/day(b.rel.where(r>0,0)).sum().replace(0,np.nan)).reindex(D)
up,dn=impact(1),impact(-1)
sell=((dn>up)&(d.close<vw.reindex(D))).values;buy=((dn<up)&(d.close>vw.reindex(D))).values
T=((C<M)&((M<M.shift())|(M<slow))).values
lo=C.shift().rolling(10).min().values;hi=C.shift().rolling(5).max().values
R=np.r_[cp[1:]<np.maximum(cp[:-1],(cp[:-1]+np.roll(cp,1)[:-1])/2),False]
G=(T|(cp<lo))&R
turn={'B':top,'T':{i for i in top if T[i]},'M':{i for i in top if sell[i]},'R':{i+1 for i in top if R[i]},'G':{i+1 for i in top if G[i]},'GM':{i+1 for i in top if G[i] and sell[i]}}
factor0=d.factor.values
def label(t,h):
 path=cp[t+1:t+21]/O[t+1]-1
 idx=np.flatnonzero(abs(path)>=h)
 return ('先跌' if path[idx[0]]<0 else '先涨') if len(idx) else '未决'
events=[];stats=[]
windows=[('十年',long,last),('分钟',short,end),('主期','2023-01-03','2025-12-31'),('今年',D[D.searchsorted('2026')],end),('近四年','2023-01-03',end),('七月底',jul,end)]
for i in sorted(top):
 if D[i]<long or i+1>=n:continue
 events.append([D[i],cl[i],D[i+1],op[i+1],T[i],cp[i]<lo[i],up.iloc[i],dn.iloc[i],sell[i] if short<=D[i]<=end else None,cl[i+1],R[i],G[i],label(i,.05) if i+20<n else '待定'])
for sc,st,en in windows[:4]:
 a,z=D.get_loc(st),D.get_loc(en)
 for h in [.03,.05,.07]:
  for name,x in turn.items():
   if sc=='十年' and 'M' in name:continue
   lag=int(name in ['R','G','GM'])
   base=[i for i in top if a<=i<=z-21]
   sub=[i for i in base if i+lag in x]
   for shift in range(lag+1):
    y=[label(i+shift,h) for i in sub]
    stats.append([sc,h,name,shift,len(base),len(y),y.count('先跌'),y.count('先涨'),y.count('未决'),y.count('先跌')/len(y) if y else None,y.count('先涨')/len(y) if y else None])
summ=[];tx=[];pairs=[];paths={};annual=[]
def sim(sc,name,a,z,cand,m):
 cash=400000.;q=0;state=100;pend=(100,'起始');pc=[];sold=0;wins=0;lost=0;best=0
 stage=name in ['D','S','SM','BS','GS','GMS'];quick=name in ['F','BF'] or stage and name!='D';micro=name in ['SM','GMS']
 for t in range(a,z+1):
  dt=D[t];cash+=q*div[t];q=round(q*split[t]);p=op[t];action=''
  if state<100:hc+=hq*div[t];hq=round(hq*split[t])
  if name=='H+' and not pend and cash>=100*p:pend=(100,'再投')
  if pend:
   target,reason=pend;eq=cash+p*q
   if target==100:
    delta=int(cash/(p*100))*100
    while delta and p*delta+fees(t,p,delta,m)>cash:delta-=100
   else:
    goal=int(eq*target/100/(100*p))*100
    delta=goal-q
    if target<state:delta=-max(0,(q-goal)//100)*100
    else:delta=max(0,delta//100)*100
    while delta>0 and p*delta+fees(t,p,delta,m)>cash:delta-=100
   blocked=delta>0 and p>=round(ref[t]*1.1,2) or delta<0 and p<=round(ref[t]*.9,2)
   if not blocked:
    if delta<0 and state==100:
     sold+=1;start=t;hq=q;hc=cash;anchor=O[t];line=lo[t-1];recover=hi[t-1];dip=False;added=False
    if delta:
     f=fees(t,p,delta,m);cash-=p*delta+f;q+=delta;action=reason
     tx.append([sc,name,m,dt,reason,p,delta,q,cash,f])
    if target==100 and state<100:
     gain=(q-hq)*p+cash-hc;wins+=gain>0;lost+=min(0,gain);best=max(best,gain)
     pairs.append([sc,name,m,D[start],op[start],dt,p,t-start,reason,gain,gain/p])
    if delta or target==100:state=target
    pend=None
   elif delta<0:pend=None
  if not pend and t<z:
   if state==100:
    if t+1 in cand and t+1>a:pend=(75 if stage else 50,'首卖')
   else:
    dip=dip or cp[t]<=anchor*.97
    if quick and (cp[t]>=recover or cp[t]>=anchor*1.03):pend=(100,'纠错')
    elif t>=start+19:pend=(100,'到期')
    elif name=='BB':
     if t in bottom:pend=(100,'底部')
    elif stage and name!='D' and dip and green[t] and cp[t]>fast[t] and (not micro or buy[t]):pend=(100,'底部')
    elif cp[t]<=anchor*.97 and not added:
     pend=(100 if not stage or name=='D' else state+25,'低接');added=True
    elif state==75 and not added and stage and cp[t]<line and cp[t]<anchor and (not micro or sell[t]):pend=(50,'再卖')
  assert cash>-.001 and q>=0
  val=cash+q*cl[t];pc.append([dt,val,q,cash,q*cl[t]/val,action])
 u=frame(pc,'日期 权益 股数 现金 仓位 操作').set_index('日期')
 summ.append([sc,name,m,*perf(u),q,cash,val/cl[z],sold,wins,int(state<100),lost,best])
 if m==1:
  paths[sc,name]=u
  if sc=='十年':
   for yr,seg in u.groupby(u.index.str[:4]):
    k=u.index.get_loc(seg.index[0]);annual.append([yr,name,*perf(seg,u.权益.iloc[k-1] if k else 400000)])
for sc,st,en in windows+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]:
 a,z=D.get_loc(st),D.get_loc(en)
 sh,tr=replay(st,en,'B');cand={D.get_loc(t) for t in tr.loc[tr.变动<0,'成交日']}
 for name in 'H+ L B BB F D S SM BF BS GS GMS R'.split():
  if st<short or en>end:
   if 'M' in name:continue
  x={i+1 for i in turn['R']} if name=='R' else set() if name=='H+' else {i+1 for i in turn['GM' if name=='GMS' else 'G' if name=='GS' else 'B']} if name.startswith(('G','B')) else cand
  for m in ([1,2] if sc in ['十年','分钟','近四年','七月底'] else [1]):sim(sc,name,a,z,x,m)
acc=frame(summ,'区间 策略 成本 期末 收益 回撤 均仓 实股 现金 等值股 轮次 盈利 未完 负贡献合计 最大单笔')
pair=frame(pairs,'区间 策略 成本 首卖日 首卖价 接回日 买价 天数 原因 增益 等值增股')
stat=frame(stats,'区间 门限 过滤 延迟 候选 保留 先跌 先涨 未决 先跌率 先涨率')
for old,new in [('主账户','近四年'),('十年','十年'),('七月底','七月底'),('分钟','分钟')]:
 for nm in ['L','B','BB','H+']:
  assert abs(pd.read_csv('账户.csv').query('场景==@old and 模型==@nm').期末.iloc[0]-paths[new,nm].权益.iloc[-1])<.01
print(acc.query("成本==1 and 区间 in ['十年','分钟','七月底','近四年']").round(4).to_string(index=False))
print(stat.query("门限==0.05 and 区间 in ['分钟','十年']").round(3))
print(pair.query("成本==1 and 区间=='七月底' and 首卖日>='2026-10-28'").round(2))
rng=np.random.default_rng(9009);checks=[]
for sc,n1,n2 in [('十年','S','L'),('分钟','SM','L'),('分钟','SM','S')]:
 def ret(k):
  v=np.r_[400000,paths[sc,k].权益];return (v[1:]/v[:-1]-1)*10000
 diff=ret(n1)-ret(n2);l=len(diff);obs=diff.mean()
 w=np.array([diff[((rng.integers(l,size=((l+59)//60,1))+np.arange(60))%l).flatten()[:l]].mean() for _ in range(5000)])
 checks.append([sc,n1+'-'+n2,obs,*np.quantile(w,[.025,.975]),(1+sum(abs(w-obs)>=abs(obs)))/5001])
checks=frame(checks,'区间 对照 均差bp 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*[3,2,1]).cummax().clip(upper=1)
# Fixed-entry diagnostic, 5000 shares at each B event, no reinvestment, hold net cash vs never sold for 20 opens.
diag=[]
for i in sorted(top):
 if D[i]<long or i+21>=n:continue
 for mode in ['B','BF','BS','R']:
  t=i+1;qty=5000;hold=qty;cash=0;stop=t+20;buy0=False;tag='未卖';sold=False;px=0
  for j in range(t,stop+1):
   if j>t:
    cash+=(qty-hold)*div[j];qty=round(qty*split[j]);hold=round(hold*split[j])
   delta=0;p=op[j]
   if j==t and (mode!='R' or not R[i]):
    if mode=='R':tag='取消';break
   if j==t+(mode=='R'):
    if p<=round(ref[j]*.9,2):break
    delta=-2500 if mode=='BS' else -5000;sold=True;tag='持有现金';px=O[j]
   elif sold and qty<hold:
    k=j-1
    if mode in ['BF','BS'] and (cp[k]>=hi[i] or cp[k]>=px*1.03):delta=hold-qty;tag='纠错'
    elif j==stop:delta=hold-qty;tag='到期'
    elif cp[k]<=px*.97:delta=hold-qty;tag='低接'
    elif mode=='BS' and qty>0 and cp[k]<lo[i] and cp[k]<px:delta=-qty
    if delta>0 and p>=round(ref[j]*1.1,2):delta=0;tag='受限'
    if delta<0 and p<=round(ref[j]*.9,2):delta=0
   if delta:
    cash-=delta*p+fees(j,p,delta,1);qty+=delta
    if delta>0:break
  diag.append([D[i],D[t],mode,D[j],tag,cash+(qty-hold)*op[j],(cash+(qty-hold)*op[j])/(5000*op[t])])
diag=frame(diag,'信号日 基准卖日 模式 终点 原因 净差 相对差')
print(checks);print(diag.groupby('模式').相对差.agg(['size','mean','median','min']));print(diag[diag.信号日=='2026-10-28'])
for nm,f in zip(['汇总','事件','分类','订单','往返','检验','连续年度','同起点','持仓'],[acc,frame(events,'信号日 收盘 次日 开盘 趋势 破低 上涨效率 下跌效率 分钟弱 次收 等待后保留 综合保留 方向'),stat,frame(tx,'区间 策略 成本 日期 原因 价格 变动 持股 现金 费用'),pair,checks,frame(annual,'年度 策略 期末 收益 回撤 均仓'),diag,pd.concat(paths,names=['区间','策略']).reset_index()]):f.to_csv('R9'+nm+'.csv',index=False)
# Additional bottom signal audit; start from each B sale with a dip, entries timed independently.
rows=[]
for i in sorted(top):
 if D[i]<long or i+31>=n:continue
 dip=next((k for k in range(i+1,i+20) if cp[k]<=O[i+1]*.97),None)
 if dip is None:continue
 for mode in ['低接','底部','分钟底部']:
  if mode=='分钟底部' and not short<=D[i]<=D[D.get_loc(end)-31]:continue
  k=dip if mode=='低接' else next((t for t in range(dip,i+20) if green[t] and cp[t]>fast[t] and (mode=='底部' or buy[t])),i+20)
  rows.append([D[i],mode,D[dip],D[k+1],k-dip,k==i+20,O[k+1]/O[dip+1]-1,cp[k+10]/O[k+1]-1,short<=D[i]<=D[D.get_loc(end)-31]])
bb=frame(rows,'信号日 条件 触发日 买回日 延迟 到期 比原价贵 后十日收益 分钟可比')
bb.to_csv('R9底部.csv',index=False)
print(bb[bb.分钟可比].groupby('条件').agg({'延迟':['size','mean'],'到期':'sum','比原价贵':'mean','后十日收益':'mean'}))
s0=diag.pivot(index='信号日',columns='模式',values='相对差')
for k in ['BF','BS','R']:
 diff=s0[k]-s0.B;print(k,diff.mean(),diff.drop(diff.idxmax()).mean(),diff.drop('2026-10-28').mean())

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
