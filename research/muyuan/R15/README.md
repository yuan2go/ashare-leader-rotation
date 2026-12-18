# R15 · 趋势下降主动空仓

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

允许下降趋势主动空仓。谷底保护与样本期末资产分别评估，避免以事后最低价判断退出成功。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 93行 × 10列

```text

牧原股份    /    15      主动空仓与趋势恢复

同仓 1 万股 · QD 在谷日多保住 7.73 万元，至 12 月 10 日比 Q 少 1.61 万元。

分钟区间 QD 的增益依赖 2021 年的一段防守。主检验均未通过。详见同仓轨迹和删段。

十年   /   初始40万元   ·   基础成本

模型 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 交易 | 空仓天数 | 均仓

H | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 69401 | 373994.4249845 | 78056.27482028466 | 1 | 0 | 0.9591213215639884

L | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 100100 | 3321.847879999317 | 100176.876831289 | 105 | 0 | 0.8889182881492396

W | 2420814.0877 | 5.052035219249999 | -0.5647085527021964 | 56000 | 1054.087699999567 | 56024.39453135847 | 37 | 803 | 0.6657139928802952

D | 2261066.885780001 | 4.652667214450002 | -0.4848046963766517 | 52300 | 1183.885780000594 | 52327.39842119881 | 53 | 778 | 0.676741608744757

LW | 2851264.967110001 | 6.128162417775004 | -0.5181574024069151 | 65900 | 3725.967110001249 | 65986.22927817638 | 119 | 803 | 0.5901530709134711

LD | 2843983.73535 | 6.109959338374999 | -0.4578466209128462 | 65800 | 765.7353499999736 | 65817.72125318213 | 128 | 778 | 0.6013549186014333

分钟   /   初始40万元   ·   基础成本

模型 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 交易 | 空仓天数 | 均仓

H | 316161.54985 | -0.2095961253750001 | -0.6229025930582195 | 6300 | 35370.54984999997 | 7093.595464437962 | 1 | 0 | 0.9395407589768447

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 8160 | 3416.637219999946 | 8236.657779223693 | 61 | 0 | 0.8822503949044729

W | 264129.0868399999 | -0.3396772829000001 | -0.5629687608104684 | 5900 | 1166.086839999945 | 5926.163043302668 | 29 | 643 | 0.5721699133274298

D | 357408.75991 | -0.1064781002249999 | -0.4830320287933164 | 8000 | 848.7599100000225 | 8019.043300650663 | 33 | 587 | 0.6077404831100234

LW | 298636.9175599999 | -0.2534077061000004 | -0.5152102941869408 | 6700 | 17.91755999982706 | 6700.402009423376 | 76 | 643 | 0.4976358685529547

LD | 425247.2662799997 | 0.0631181656999992 | -0.454934855639061 | 9500 | 1832.266279999749 | 9541.109855956916 | 77 | 587 | 0.5371187888784512

AM | 382460.26206 | -0.04384934485 | -0.5629768738396195 | 8500 | 3615.262059999979 | 8581.11424859771 | 59 | 0 | 0.8868372914869916

Q | 405067.8852399999 | 0.0126697130999997 | -0.5642659729755625 | 9060 | 1263.685239999904 | 9088.352821180164 | 55 | 0 | 0.8987213694824836

QW | 308036.3867499999 | -0.2299090331250001 | -0.5279653711628007 | 6900 | 503.3867499999469 | 6911.294295490239 | 69 | 643 | 0.5132128734764327

QD | 449858.6647099999 | 0.1246466617749997 | -0.4519406857339565 | 10000 | 4158.664709999895 | 10093.30636549248 | 72 | 587 | 0.5481714679415748

QT | 387650.3014600001 | -0.0308742463499996 | -0.563725467315561 | 8660 | 1674.101460000064 | 8697.561172537584 | 105 | 0 | 0.8367518119061051

QWT | 349746.5155200001 | -0.1256337111999996 | -0.4481318853732076 | 7800 | 2100.515520000103 | 7847.128461296839 | 99 | 643 | 0.4811368638872395

截图   /   初始40万元   ·   基础成本

模型 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 交易 | 空仓天数 | 均仓

H | 482621.27696 | 0.2065531923999999 | -0.4196763100449536 | 10300 | 23550.27696 | 10828.38853399147 | 1 | 0 | 0.9673523164566704

L | 467472.9077699999 | 0.1686822694249998 | -0.4132825840010991 | 10400 | 3944.907769999904 | 10488.51038299304 | 21 | 0 | 0.862568747911442

W | 475423.18542 | 0.1885579635499998 | -0.3152874268989342 | 10600 | 2981.185419999936 | 10666.8877141575 | 5 | 180 | 0.6072587724076514

D | 485037.5284 | 0.212593821 | -0.3365512759180965 | 10800 | 3681.52840000001 | 10882.60104105901 | 7 | 167 | 0.637859843311523

LW | 459994.9514499999 | 0.1499873786249999 | -0.2687510583532856 | 10300 | 923.951449999906 | 10320.73034440206 | 21 | 180 | 0.5109515465998478

LD | 461818.3298500001 | 0.1545458246250002 | -0.3123895494643302 | 10300 | 2747.329850000126 | 10361.64078640341 | 21 | 167 | 0.5424160861602355

AM | 485223.26828 | 0.2130581707000001 | -0.3727768427074537 | 10800 | 3867.268280000018 | 10886.76841552614 | 19 | 0 | 0.8825271867549318

Q | 522878.9513600001 | 0.3071973784000001 | -0.3930787031052708 | 11700 | 1409.951360000035 | 11731.63453803007 | 17 | 0 | 0.9059981153934866

QW | 488286.8106099999 | 0.2207170265249998 | -0.2821599502823922 | 10900 | 2473.810609999899 | 10955.50394009423 | 17 | 180 | 0.5367465682166931

QD | 499632.4339600002 | 0.2490810849000004 | -0.3114852557177656 | 11200 | 448.4339600001695 | 11210.06134081221 | 19 | 167 | 0.5631929656465204

QT | 522856.8672400001 | 0.3071421681000001 | -0.3574798726630807 | 11700 | 1387.86724000005 | 11731.1390450976 | 33 | 0 | 0.8229004327811882

QWT | 490610.42047 | 0.2265260511749998 | -0.2534862760900164 | 11000 | 340.4204699999536 | 11007.63788355396 | 29 | 180 | 0.4707941344483176

七月底   /   初始40万元   ·   基础成本

```

### 方法 · 10行 × 1列

```text

牧原股份 · 第十五轮    |    大趋势清仓与五分钟预警

同仓回放  事后从2025-09-15开盘已有1万股、零现金开始，不收初始买入费用，初值57.50万元。到2026-06-25收盘QD比Q多77,256元，到12月10日少16,058元。复入前已错过低收后26.42%的反弹。峰谷变动按两个收盘计算，收益按初始开盘计算。图表单位万元。该组独立重置卖出引擎，与40万账户触发日可不同。

主要结果  40万元分钟窗口QD比Q多940股，最大回撤缩小11.23个百分点。事后逐次取消16个空仓段，若取消2021年5月19日至9月29日防守，期末降至30.57万元。2023—25重启QD收益为负，十年LD相比L也付出明显收益代价。六项配对日收益差均未通过Holm。仅作历史开发，未获独立样本验证。

数据  十年2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10，共73,008根。截图区间独立从2025年1月2日起，七月底从2026年7月31日起，今年从2026年首日起，均至12月10日。主期为2023—25，数字年份独立重启。除同仓外起始40万元，起始时可能已处空仓状态。早期分钟极值差异及来源见input/data_notes.md。分钟缺失日期不可解释为预警消失。12月18日盘中截图不入信号。

模型  H持有并留存现金分红。L沿用影子账户趋势破坏或ATR保护减仓时点，Q过滤连续量价修复，AM过滤快速修复。L/Q通常减至半仓，收盘相对首次卖出开盘下跌3%或满20个交易日次开买回，AM用1.5%至6%范围内的ATR比例。W或D单用为持有与现金切换，后缀W/D表示覆盖原交易。空仓取消一切接回条件，复入后等待新卖点。复权信号、原价成交，清仓可含零股。

日线D  收盘和20均都低于60均，60均低于10日前时次开清仓。连续两日收盘各自高于当日60均时次开复入。周线W用已结束交易周，周收低于20周均且均线低于4周前时下周首开清仓，周收高于20周均即下周首开复入。信号表当日开盘状态仅使用此前信息，日均原价为当日收盘后值。周均为前一完整周均线折算。

五分钟T  每根对数收益以基点计，按阳阴分别将绝对收益求和除以同向相对量之和。相对量按过去20天同槽中位量标准化并截在0.1至10。只作价格响应代理。高位要求近五日有20日收盘新高。五项见plan15。半恢复取上下午各自前18根中跌最重一根，未来6根首次收复一半的时间，未收复按35分钟，两段取中位。突破接受度是五分钟收盘超过前十日最高价的比例。

交易T  高位三票且此前5日没有三票高位信号，次开降至70%，首次卖后5个收盘内跌破5均或出现Q卖点再降至50%，首卖价为接回锚。QT无空仓，QWT叠加周线。高点按前后各5日最高且后10日有收盘低至少7%，预警容许前后3日，非一一匹配。预警表和高点表各自剔除边界。分项按高位日统计次开至未来10个收盘是否跌7%，观察日相互重叠。

评估  波段用收盘从高位下跌20%追踪最低点，反弹20%确认后重置。图示行单列同一对日期，统计不重复计。谷日空仓不等同于预测顶部。空仓表只列已完成的清仓复入，起始已空的天数计入账户；涨跌按复权开盘，低收至复入用期间最低复权收盘。删段是事后取消单段并接续回放。检验为配对日收益差基点，60日循环块5000次，双侧中心化p与六项Holm，区间为未调整95%。

成本及限制  佣金万2.5最低5元、单边滑点万2，卖税按2023年8月28日前千1以后万5模拟。成本2仅加倍佣金滑点。近似10%开盘限价，整手买卖，清仓卖尽，除权日计税前分红，未计过户费、红利税、排队、现金利息和市场冲击。非逐单实盘。回撤按日收权益含起始值，等值股为权益除期末收盘。数据沿用历史存档。复现按requirements.txt安装后运行 OPENBLAS_NUM_THREADS=1 python run15.py 及 python export15.py。

```

### 同仓 · 7行 × 11列

```text

模型 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 谷日股数 | 谷日资产 | 峰谷变动

H | 459245.213 | -0.2013126730434783 | -0.4263310992002722 | 0.975626520089854 | 10000 | 13545.213 | 10303.90875028046 | 10000 | 337145.213 | -0.4263310992002722

Q | 495397.33583 | -0.138439415947826 | -0.4015590372128637 | 0.9398750347713848 | 11100 | 670.3358299999963 | 11115.04006798295 | 10700 | 351703.75383 | -0.4015590372128637

QD | 479338.84375 | -0.1663672282608697 | -0.3215712538710226 | 0.5386075558261899 | 10700 | 2439.843749999942 | 10754.74183868073 | 0 | 428960.0328999999 | -0.2701037384720096

QW | 471343.98305 | -0.1802713338260869 | -0.2920429913221031 | 0.5189896015466847 | 10500 | 3358.983049999981 | 10575.36421471842 | 0 | 432520.2659 | -0.2640458296750042

QT | 504997.3308499999 | -0.1217437724347827 | -0.3856344152628893 | 0.8867083366677057 | 11300 | 1356.33084999994 | 11330.43147520754 | 11000 | 361062.65415 | -0.3856344152628893

QWT | 474152.0041 | -0.1753878189565216 | -0.2844513408201462 | 0.4916898543024572 | 10600 | 1710.00410000002 | 10638.36670630469 | 0 | 437202.7662 | -0.2560783287391526

```

### 同仓交易 · 59行 × 11列

```text

区间 | 模型 | 成本 | 信息日 | 成交日 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用

同仓 | Q | 1 | 2025-10-31 | 2025-11-03 | 减半 | 50.35 | -5000 | 5000 | 260786.0515 | 239.1625

同仓 | Q | 1 | 2025-11-17 | 2025-11-18 | 接回 | 48 | 5400 | 10400 | 1469.411499999987 | 116.64

```

### 同仓轨迹 · 300行 × 7列

```text

日期 | H | Q | QD | QW | QD仓位 | 收盘

2025-09-15 | 58.77 | 58.77 | 58.77 | 58.77 | 1 | 58.77

2025-09-16 | 57.35 | 57.35 | 57.35 | 57.35 | 1 | 57.35

```

### 账户 · 217行 × 14列

```text

区间 | 模型 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 交易 | 费用 | 空仓天数 | 末次未复入

十年 | H | 1 | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 69401 | 373994.4249845 | 78056.27482028466 | 1 | 179.2611 | 0

十年 | H | 2 | 3372632.3738845 | 7.431580934711249 | -0.6244586190001027 | 0.9592247174763372 | 69401 | 373815.1638845 | 78052.12621810923 | 1 | 358.5222 | 0

```

### 波段 · 217行 × 11列

```text

区间 | 模型 | 峰日 | 谷日 | 确认 | 股价变动 | 权益变动 | 总天数 | 空仓天数 | 首日空仓 | 谷日股数

十年 | H | 2018-01-23 | 2018-03-30 | 2018-05-25 | -0.2722597235615557 | -0.268883372406382 | 44 | 0 |  | 16200

十年 | L | 2018-01-23 | 2018-03-30 | 2018-05-25 | -0.2722597235615557 | -0.2378879653905045 | 44 | 0 |  | 16600

```

### 空仓 · 642行 × 11列

```text

区间 | 模型 | 成本 | 清仓 | 复入 | 清仓价 | 复入价 | 天数 | 期间涨跌 | 最低相对涨跌 | 低收至复入

十年 | W | 1 | 2018-04-16 | 2018-05-21 | 51 | 53.05 | 23 | 0.0401960784313724 | -0.078235294117647 | 0.1284833014252286

十年 | W | 1 | 2018-06-11 | 2018-08-06 | 50.48 | 26.9 | 39 | -0.0256074527894636 | -0.2154147742535235 | 0.2419205909510617

```

### 删段 · 17行 × 6列

```text

取消清仓 | 至复入 | 期末 | 实股 | 回撤 | 相对Q

2020-09-25 | 2020-12-01 | 468497.4697699999 | 10500 | -0.4518128658650041 | 63429.58452999993

2021-05-19 | 2021-09-29 | 305749.82367 | 6800 | -0.5879975707776179 | -99318.06156999996

```

### 分项 · 13行 × 5列

```text

因子 | 满足 | 天数 | 十日跌七 | 十日收益

效率低 | True | 215 | 0.2 | -0.0020402869870922

效率低 | False | 189 | 0.2222222222222222 | -0.0138127637100911

```

### 高点 · 54行 × 5列

```text

高点 | 最高 | 后续低收 | 附近预警 | 命中

2020-10-13 | 81.89 | -0.1571620466479424 |  | False

2020-11-02 | 73.24 | -0.0700436919716002 |  | False

```

### 预警 · 38行 × 5列

```text

预警 | 次开 | 附近高点 | 命中 | 十日收益

2021-01-06 | 2021-01-07 | 2021-01-06 | True | -0.1352398910538446

2021-02-04 | 2021-02-05 |  | False | 0.1545370370370371

```

### 检验 · 7行 × 7列

```text

比较 | 日数 | 日差bp | 下界 | 上界 | p | Holm

分钟QWT-QW | 1521 | 0.6814750346944971 | -0.1511192301722648 | 1.521853872055647 | 0.1107778444311137 | 0.6646670665866827

十年LW-L | 2428 | -2.404055243245029 | -6.622431331603227 | 2.102555938778896 | 0.2631473705258948 | 1

```

### 交易 · 4662行 × 11列

```text

区间 | 模型 | 成本 | 信息日 | 成交日 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用

十年 | H | 1 | 2016-12-16 | 2016-12-19 | 建仓 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | H | 2 | 2016-12-16 | 2016-12-19 | 建仓 | 24.59 | 16200 | 16200 | 1283.477799999993 | 358.5222

```

### 信号 · 2429行 × 17列

```text

日期 | 效率低 | 卖强 | 边际弱 | 滞涨 | 突破失败 | 阳冲击 | 阴冲击 | 接受度 | 高位 | 分数 | 预警 | 当日开盘周空 | 当日开盘日空 | 收盘 | 周均原价 | 日均原价

2016-12-19 | 0 | 0 | 0 | 0 | 0 |  |  |  | False | 0 | False | True | True | 24.5 | 25.386 | 24.89216666666667

2016-12-20 | 0 | 0 | 0 | 0 | 0 |  |  |  | False | 0 | False | True | True | 23.9 | 25.386 | 24.87383333333333

```

## 来源与复核

原研究包 `Muyuan_R15.zip` SHA256 `4270cc99a032212088f9fbc247db5bea243421dea4b438f832e1757e1296606d`

原表 `Muyuan_R15.xlsx` SHA256 `b24fff89231f06df30ef3e4b42a37c00fed24d31236a6c835825200d91661a2a`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README15.txt

````text
牧原股份 · 第十五轮    |    大趋势清仓与五分钟预警
同仓回放  事后从2025-09-15开盘已有1万股、零现金开始，不收初始买入费用，初值57.50万元。到2026-06-25收盘QD比Q多77,256元，到12月10日少16,058元。复入前已错过低收后26.42%的反弹。峰谷变动按两个收盘计算，收益按初始开盘计算。图表单位万元。该组独立重置卖出引擎，与40万账户触发日可不同。
主要结果  40万元分钟窗口QD比Q多940股，最大回撤缩小11.23个百分点。事后逐次取消16个空仓段，若取消2021年5月19日至9月29日防守，期末降至30.57万元。2023—25重启QD收益为负，十年LD相比L也付出明显收益代价。六项配对日收益差均未通过Holm。仅作历史开发，未获独立样本验证。
数据  十年2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10，共73,008根。截图区间独立从2025年1月2日起，七月底从2026年7月31日起，今年从2026年首日起，均至12月10日。主期为2023—25，数字年份独立重启。除同仓外起始40万元，起始时可能已处空仓状态。早期分钟极值差异及来源见input/data_notes.md。分钟缺失日期不可解释为预警消失。12月18日盘中截图不入信号。
模型  H持有并留存现金分红。L沿用影子账户趋势破坏或ATR保护减仓时点，Q过滤连续量价修复，AM过滤快速修复。L/Q通常减至半仓，收盘相对首次卖出开盘下跌3%或满20个交易日次开买回，AM用1.5%至6%范围内的ATR比例。W或D单用为持有与现金切换，后缀W/D表示覆盖原交易。空仓取消一切接回条件，复入后等待新卖点。复权信号、原价成交，清仓可含零股。
日线D  收盘和20均都低于60均，60均低于10日前时次开清仓。连续两日收盘各自高于当日60均时次开复入。周线W用已结束交易周，周收低于20周均且均线低于4周前时下周首开清仓，周收高于20周均即下周首开复入。信号表当日开盘状态仅使用此前信息，日均原价为当日收盘后值。周均为前一完整周均线折算。
五分钟T  每根对数收益以基点计，按阳阴分别将绝对收益求和除以同向相对量之和。相对量按过去20天同槽中位量标准化并截在0.1至10。只作价格响应代理。高位要求近五日有20日收盘新高。五项见plan15。半恢复取上下午各自前18根中跌最重一根，未来6根首次收复一半的时间，未收复按35分钟，两段取中位。突破接受度是五分钟收盘超过前十日最高价的比例。
交易T  高位三票且此前5日没有三票高位信号，次开降至70%，首次卖后5个收盘内跌破5均或出现Q卖点再降至50%，首卖价为接回锚。QT无空仓，QWT叠加周线。高点按前后各5日最高且后10日有收盘低至少7%，预警容许前后3日，非一一匹配。预警表和高点表各自剔除边界。分项按高位日统计次开至未来10个收盘是否跌7%，观察日相互重叠。
评估  波段用收盘从高位下跌20%追踪最低点，反弹20%确认后重置。图示行单列同一对日期，统计不重复计。谷日空仓不等同于预测顶部。空仓表只列已完成的清仓复入，起始已空的天数计入账户；涨跌按复权开盘，低收至复入用期间最低复权收盘。删段是事后取消单段并接续回放。检验为配对日收益差基点，60日循环块5000次，双侧中心化p与六项Holm，区间为未调整95%。
成本及限制  佣金万2.5最低5元、单边滑点万2，卖税按2023年8月28日前千1以后万5模拟。成本2仅加倍佣金滑点。近似10%开盘限价，整手买卖，清仓卖尽，除权日计税前分红，未计过户费、红利税、排队、现金利息和市场冲击。非逐单实盘。回撤按日收权益含起始值，等值股为权益除期末收盘。数据沿用历史存档。复现按requirements.txt安装后运行 OPENBLAS_NUM_THREADS=1 python run15.py 及 python export15.py。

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

### plan13.txt

````text
第十三轮 | 单股历史开发，非独立盲测，沿用冻结输入。L、AM、Q与前轮完全一致。每日收盘信号，次开卖，之后从卖日开始20个收盘评价，强制第20次开盘买回。1）次开作锚点，先触及±3%或未决，并单列5分钟收盘顺序。2）最低收盘回调达到1、1.5、2、3、5%的概率，条件“差一点”为2%至不足3%，另记盘中已达3%而收盘未达。3）S卖出净款按30/40/30在1.5/3/5%收盘分批触发、次开按累计目标买，G仅为差一点保险：达到2%先买半数，3%买全；2%后反弹1%（相对最低收盘）买全。D在S上加已跌1.5%后从低收盘回升1%或相对卖出涨3%次开全补。M按5分钟收盘到3%，跳过一根完整线再在下一根开盘回补，跨日未及则次开。4）原单逐笔对照与动态账户分开，记等待期间最大踏空及到期。5）预测先触+3%与深度、先冲+10%且仍未低接的风险；独立风险规则R：D遇极端风险预测高于训练基率时只卖25%。6）E逐年预测不交易、固定3%、S、D及25% D相对不卖的净等值增股择最大者，训练以1万股实际整手、20开后现金按当期开盘折算、送转还原，训练目标稳定到初始股本，最终同时比较期末实股及含现金等值股。全部同费用。卖点来自原L或Q，AM独立对照。预先设定日线2017年起，分钟2023年起逐年扩展训练，隔离21日，Ridge100及逻辑回归C0.1，未训练时回退原策略。概率用训练基率和Brier比较。无逐参搜索。
十年日线2016-12-19至2026-12-17。分钟2020-09-01至2026-12-10，独立重启2023—25主期及2026，7月底重启。提前锁定主检验十年G、S、D相对L，分钟M相对L，主期分钟E相对Q及AM（E基于Q）。日净收益差60日循环块5000次双侧Holm。佣金滑点翻倍，逐年重启，2025-08-01强制取消。事后诊断不据此调参。

````

### plan14.txt

````text
第十四轮，单股反复开发，无独立盲样本。不优化阈值。承接第13轮L、AM、Q及账户假设。
1 主升代理为收盘高于20均且20均高于60均、20均高于5日前，另计20日涨幅超2ATR。2 近10日出现20日收盘新高且当日量比≥1.5、收在振幅上1/3且至今未跌破该次突破前高（只取最近一次新高）。分钟版强收再要求尾一小时量差正且收盘高于日内近似VWAP。独立统计所有突破后5收盘守住前高和20收盘先触方向。3 第四票日线用5日涨且收于5日线上，分钟用近3天尾盘收益均值正且跑赢首小时。分组统计卖出开盘后20个收盘低接3%概率与深度，先触±3%，触及前上涨10%。4 按四项票数0至4分别卖50/30/20/10/0%，V，其余沿用3%接回。F固定30%对照。5 X在V上加空缺比例（计划卖出比例）乘卖后涨幅≥2%时次开全补，C单用此保护，均执行20日上限。6 40万股数、现金等值股、净值、最大回撤、两倍佣滑、逐年重启、排除2025-08-01减仓。主检验十年LV/L、LX/L，完整分钟QV/Q、QX/Q、QX/AM、QX/L，配对日收益差60日循环块5000次双侧Holm 5%。晋级须同时增实股和净值、回撤不恶化、显著优于原型，分期不可依赖单笔。7月末与2026年仅作已知案例。

````

### plan15.txt

````text
R15 单股历史探索。冻结原L/AM/Q。主动空仓优先级最高，清除回调与到期买回，恢复时全额买入，等新卖点；空仓现金无息，按历史状态初始化。全部收盘判定次开交易。每周首次交易开盘前使用上一交易周最后收盘。
W以周收低于20周均且20周均低于4周前清仓，周收回到20周均以上复入。D以日收低于60均且20均低于60均且60均低于10日前清仓，连续两收回到60均以上复入。分别测纯择时、叠加L/Q。十年及分钟窗，逐年重启，费用翻倍，截图从2025年首日及2026年7月底独立重启。
五分钟单位同槽相对量的阳线冲击低于前20日中位、阴线冲击大于阳线、近3日阳线冲击低于再前2日且近3日价格涨、量比≥1.5且涨幅≤0.5ATR且半恢复超过15分钟、盘中突破前10日高位但收回且不足半数五分钟收在突破线上。近5日有20日收盘新高且当日五项至少三项为预警，五日内首次预警减到七成，五日内收破5均再到五成；Q正式减仓可直接到五成，首次减仓价为锚，3%或20日接回。QT独立、QWT叠周线。前后各5日的局部高点且后10日内收盘跌≥7%（取日高），预警前后3日评价，单列已知日期；十年收盘20%反转波段评价避跌及空仓代价。
六项主检验十年LW/LD对L，分钟QW/QD/QT对Q、QWT对QW，60日循环块双侧5000次Holm。关注实股、等值股、回撤及错失反弹。历史未盲，不能按案例调参。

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

### export15.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R15.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份    /    15      主动空仓与趋势恢复',nav)
line(1,'同仓 1 万股 · QD 在谷日多保住 7.73 万元，至 12 月 10 日比 Q 少 1.61 万元。')
line(2,'分钟区间 QD 的增益依赖 2021 年的一段防守。主检验均未通过。详见同仓轨迹和删段。')
a=pd.read_csv('账户.csv')
for k,sc in enumerate(['十年','分钟','截图','七月底','主期','今年']):
 j=4+k*15;line(j,sc+'   /   初始40万元   ·   基础成本',teal)
 cols='模型 期末 收益 回撤 实股 现金 等值股 交易 空仓天数 均仓'.split();s.write_row(j+1,0,cols,teal)
 for i,row in enumerate(a[(a.成本==1)&(a.区间==sc)][cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in (2,3,9) else num if x in (1,5,6) else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('方法');sh.set_column(0,0,125)
for i,t in enumerate(open('README15.txt').read().splitlines()):
 sh.set_row(i,145 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '同仓 同仓交易 同仓轨迹 账户 波段 空仓 删段 分项 高点 预警 检验 交易 信号'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 峰谷变动 期间涨跌 低收至复入 最低相对涨跌 股价变动 权益变动 十日跌七 十日收益 后续低收 QD仓位 接受度 五日收益 P25 P50 P75 计划减仓 均仓 相对增益 最大上涨 回调 低接前最大上涨 分钟收盘深度 分钟最低深度 到期涨价比例 次开平均涨幅 真实率 预测率 概率 训练基率'.split() else num if a[c].dtype.kind=='f' and name not in ['检验','评分','卖点预测'] else None
  sh.set_column(j,j,18,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
 if name=='同仓轨迹':
  for cols,title,at in [([1,2,3,4],'相同起点的账户权益（万元）','I2'),([5],'QD 收盘持仓比例','I24')]:
   chart=w.add_chart({'type':'line'})
   for j in cols:chart.add_series({'name':a.columns[j],'categories':[name,1,0,len(a),0],'values':[name,1,j,len(a),j],'line':{'color':['','#8794A5','#1F5590','#008775','#CF7430','#008775'][j],'width':1.8}})
   chart.set_title({'name':title});chart.set_size({'width':820,'height':370});chart.set_legend({'position':'bottom'});chart.set_x_axis({'interval_unit':42})
   chart.set_y_axis({'min':30} if len(cols)>1 else {'num_format':'0%','min':0,'max':1})
   sh.insert_chart(at,chart)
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

### run15.py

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
assert hashlib.sha256(open('plan13.txt','rb').read()).hexdigest()==open('hash13').read().split()[0]
def lots(t,p,m,budget):
 x=int(max(0,budget)/(100*p))*100
 while x and x*p+fees(t,p,x,m)>budget:x-=100
 return x
assert hashlib.sha256(open('plan15.txt','rb').read()).hexdigest()==open('hash15').read().split()[0]
def regime(x,y):
 return pd.Series(np.where(x,1.,np.where(y,0.,np.nan)),index=x.index).ffill().fillna(0).astype(bool)
week=pd.to_datetime(D).to_period('W-FRI')
w=C.groupby(week).last();wm=w.rolling(20).mean()
W=regime((w<wm)&(wm<wm.shift(4)),w>wm).shift(fill_value=False).reindex(week).values
dd=regime((C<slow)&(M<slow)&(slow<slow.shift(10)),(C>slow)&(C.shift()>slow.shift())).shift(fill_value=False).values
up=series(np.maximum(r,0).sum(1)/np.maximum(.01,(rv*(r>0)).sum(1)))
res=H.shift().rolling(10).max()
accept=series((c>(res/d.factor).reindex(g.size().index).values[:,None]).mean(1))
ff=pd.DataFrame(dict(效率低=up<up.shift().rolling(20).median(),卖强=down>up,边际弱=(rise(up)<0)&(C>C.shift(3)),滞涨=(vol>=1.5)&(C-C.shift()<=atr*.5)&(ht>15),突破失败=(H>res)&(C<res)&(accept<.5)))
eligible=(C>=C.rolling(20).max()).rolling(5).max().eq(1)&up.shift().rolling(20).median().notna()&up.notna()
warn=eligible&(ff.sum(axis=1)>=3)
alert=(warn&~warn.shift().rolling(5).max().eq(1)).values
sig=ff.astype(int).assign(阳冲击=up,阴冲击=down,接受度=accept,高位=eligible,分数=ff.sum(axis=1),预警=alert,当日开盘周空=W,当日开盘日空=dd,收盘=cl,周均原价=wm.shift().reindex(week).values/d.factor.values,日均原价=slow/d.factor)
sig.index.name='日期';sig.loc[long:].to_csv('信号.csv')
scens=[('十年',long,last),('分钟',short,end),('截图','2025-01-02',end),('七月底',jul,end),('主期','2023-01-03','2025-12-31'),('今年',D[D.searchsorted('2026')],end)]+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]
tx=[];summary=[];paths={};spans=[]
def simulate(sc,nm,a,z,orders,m):
 q=10000 if sc=="同仓" else 0;cash=0. if q else 400000.;rows=[];sale=None;level=0;flat=None;cost=0;times=0
 gate=W if 'W' in nm else dd if 'D' in nm else np.zeros(n,bool)
 for i in range(a,z+1):
  p=op[i];cash+=div[i]*q;q=round(q*split[i]);eq=cash+q*p
  action='';dq=0
  if gate[i]:
   if q:dq=-q;action='清仓'
  elif not q:
   dq=lots(i,p,m,cash);action='建仓' if i==a else '复入'
  elif sale is not None and (cp[i-1]<=O[sale]*(1-(atrpct[sale-1] if nm=='AM' else .03)) or i-sale>=20 or due):
   dq=lots(i,p,m,cash);action='接回';due=True
  elif (sale is None or level==1) and (i in orders or (level==1 and i-sale<=5 and cp[i-1]<fast[i-1])):
   action='减半';dq=-max(0,(q-int(eq*.5/(100*p))*100)//100)*100
  elif sale is None and 'T' in nm and alert[i-1]:
   action='预减';dq=-max(0,(q-int(eq*.7/(100*p))*100)//100)*100
  if (dq<0 and p<=round(ref[i]*.9,2)) or (dq>0 and p>=round(ref[i]*1.1,2)):
   action='受限';dq=0
  if dq:
   fee=fees(i,p,dq,m);cash-=dq*p+fee;q+=dq;cost+=fee;times+=1
   if action in ['清仓','接回','复入','建仓']:sale=None;level=0
   else:
    if sale is None:sale=i;due=False
    level=1 if action=='预减' else 2
   tx.append([sc,nm,m,D[i-1],D[i],action,p,dq,q,cash,fee])
   if action=='清仓':flat=i
   if action=='复入' and flat is not None:
    spans.append([sc,nm,m,D[flat],D[i],op[flat],p,i-flat,O[i]/O[flat]-1,min(cp[flat:i])/O[flat]-1,O[i]/min(cp[flat:i])-1]);flat=None
  assert q>=0 and cash>=-.01
  val=cash+q*cl[i];rows.append([D[i],val,q,cash,q*cl[i]/val])
 path=frame(rows,'日期 权益 股数 现金 仓位').set_index('日期')
 if m==1:paths[sc,nm]=path
 summary.append([sc,nm,m,*perf(path,10000*op[a] if sc=="同仓" else 400000),q,cash,val/cl[z],times,cost,(path.股数==0).sum(),D[flat] if flat is not None else ''])
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en);minute=st>=short and en<=end
 tr=replay(st,en,'B')[1];cand=set(D.get_indexer(tr.loc[tr.变动<0,'成交日']))
 for nm in ['H','L','W','D','LW','LD']+(['AM','Q','QW','QD','QT','QWT'] if minute else []):
  orders={i for i in cand if nm[0]=='L' or nm[0]=='Q' and not strong.iloc[i-1] or nm=='AM' and not fastfix.iloc[i-1]}
  for m in ([1] if sc.isdigit() else [1,2]):simulate(sc,nm,a,z,orders,m)
acc=frame(summary,'区间 模型 成本 期末 收益 回撤 均仓 实股 现金 等值股 交易 费用 空仓天数 末次未复入')
trades=frame(tx,'区间 模型 成本 信息日 成交日 动作 价格 变动 持仓 现金 费用')
period=frame(spans,'区间 模型 成本 清仓 复入 清仓价 复入价 天数 期间涨跌 最低相对涨跌 低收至复入')
for sc,k,am in [('十年','L',4328642.84788),('分钟','L',367107.83722),('分钟','AM',382460.26206),('分钟','Q',405067.88524),('七月底','Q',468671.8802)]:assert abs(paths[sc,k].权益.iloc[-1]-am)<.01,(sc,k,paths[sc,k].权益.iloc[-1])
for sc,k,vv in [('十年','LW','L'),('十年','LD','L'),('分钟','QW','Q'),('分钟','QD','Q'),('分钟','QT','Q'),('分钟','QWT','QW')]:
 def ret(key):
  w0=np.r_[400000,paths[sc,key].权益];return w0[1:]/w0[:-1]-1
 test(sc+k+'-'+vv,ret(k)-ret(vv))
checks=frame(checks,'比较 日数 日差bp 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*np.arange(6,0,-1)).cummax().clip(upper=1)
for nm,tab in [('账户',acc),('交易',trades),('空仓',period),('检验',checks),('持仓',pd.concat(paths,names=['区间','模型']).reset_index())]:tab.to_csv(nm+'.csv',index=False)
print(acc.query("区间 in ['十年','分钟','截图','七月底'] and 成本==1").round(4).to_string(index=False));print(checks)
a0=D.get_loc(short)+21;z0=D.get_loc(end)
peaks=np.array([i for i in range(a0+3,z0-12) if H.iloc[i]==H.iloc[i-5:i+6].max() and cp[i+1:i+11].min()<=.93*H.iloc[i]])
near=lambda i,arr:[D[j] for j in arr if abs(i-j)<=3]
al=np.flatnonzero(alert);mature=al[(al>=a0+6)&(al<=z0-16)]
tops=frame([[D[i],d.high.iloc[i],min(cp[i+1:i+11])/H.iloc[i]-1,','.join(near(i,al)),bool(near(i,al))] for i in peaks],'高点 最高 后续低收 附近预警 命中')
alarm=frame([[D[i],D[i+1],','.join(near(i,peaks)),bool(near(i,peaks)),cp[i+10]/O[i+1]-1] for i in mature],'预警 次开 附近高点 命中 十日收益')
ev=[]
for k,x in list(ff.items())+[('三票',warn)]:
 sample=idx[eligible.values&(idx>=a0)&(idx<=z0-10)]
 for y in [True,False]:
  ii=sample[x.values[sample]==y]
  if not len(ii):continue
  ev.append([k,y,len(ii),np.mean([min(cp[i+1:i+11])<=.93*O[i+1] for i in ii]),np.mean([cp[i+10]/O[i+1]-1 for i in ii])])
print(tops.命中.sum(),len(tops),alarm.命中.sum(),len(alarm),ev)
waves=[];a=D.get_loc(long);hi=lo=a;s=0
for i in range(a,n):
 if s==0:
  if cp[i]>=cp[hi]:hi=i
  if cp[i]<=cp[hi]*.8:s=1;lo=i
 else:
  if cp[i]<=cp[lo]:lo=i
  if cp[i]>=cp[lo]*1.2:
   waves.append((hi,lo,i));s=0;hi=i
if s:waves.append((hi,lo,None))
out=[]
for hi,lo,i in waves+[(D.get_loc('2025-09-15'),D.get_loc('2026-06-25'),-1)]:
 for (sc,nm),p0 in paths.items():
  if sc not in ['十年','分钟','截图'] or D[hi]<p0.index[0] or D[lo]>p0.index[-1]:continue
  p1=p0.loc[D[hi]:D[lo]]
  gap=p1[p1.股数==0]
  out.append([sc,nm,D[hi],D[lo],'图示' if i==-1 else D[i] if i else '',cp[lo]/cp[hi]-1,p1.权益.iloc[-1]/p1.权益.iloc[0]-1,len(p1),len(gap),gap.index[0] if len(gap) else '',p1.股数.iloc[-1]])
wave=frame(out,'区间 模型 峰日 谷日 确认 股价变动 权益变动 总天数 空仓天数 首日空仓 谷日股数')
print(wave.query("区间=='十年' and 模型=='LD' or 区间=='截图' and 确认=='图示'").round(3).to_string(index=False))
assert (trades.loc[trades.动作!='清仓','变动']%100==0).all()
for (sc,nm),path in paths.items():
 assert np.allclose(path.权益,path.现金+path.股数*d.close.loc[path.index])
 if nm.endswith('D'):assert (path.股数[dd[D.get_indexer(path.index)]]==0).all()
audit=[];save=dd.copy();a,z=D.get_loc(short),D.get_loc(end)
tr=replay(short,end,'B')[1];orders={i for i in D.get_indexer(tr.loc[tr.变动<0,'成交日']) if not strong.iloc[i-1]}
for row in period.query("区间=='分钟' and 模型=='QD' and 成本==1").itertuples():
 dd=save.copy();dd[D.get_loc(row.清仓):D.get_loc(row.复入)]=False
 simulate('删段','QD',a,z,orders,1)
 audit.append([row.清仓,row.复入,summary[-1][3],summary[-1][7],summary[-1][5],summary[-1][3]-paths['分钟','Q'].权益.iloc[-1]])
dd=save
for key,tb in [('高点',tops),('预警',alarm),('分项',frame(ev,'因子 满足 天数 十日跌七 十日收益')),('波段',wave),('删段',frame(audit,'取消清仓 至复入 期末 实股 回撤 相对Q'))]:tb.to_csv(key+'.csv',index=False)
# Same initial shares, retrospective stress case. No claim to know peak.
a=D.get_loc('2025-09-15');z=D.get_loc(end)
tr=replay(D[a],end,'B')[1];orders={i for i in D.get_indexer(tr.loc[tr.变动<0,'成交日']) if not strong.iloc[i-1]}
cases=[]
for nm in ['H','Q','QD','QW','QT','QWT']:
 simulate('同仓',nm,a,z,set() if nm=='H' else orders,1)
 pt=paths['同仓',nm];lowday=pt.loc['2026-06-25']
 cases.append([nm,*summary[-1][3:10],lowday.股数,lowday.权益,lowday.权益/pt.权益.iloc[0]-1])
frame(cases,'模型 期末 收益 回撤 均仓 实股 现金 等值股 谷日股数 谷日资产 峰谷变动').to_csv('同仓.csv',index=False)
frame(tx,'区间 模型 成本 信息日 成交日 动作 价格 变动 持仓 现金 费用').query("区间=='同仓'").to_csv('同仓交易.csv',index=False)
chart=pd.DataFrame({nm:paths['同仓',nm].权益/10000 for nm in ['H','Q','QD','QW']})
chart['QD仓位']=paths['同仓','QD'].仓位;chart['收盘']=d.close
chart.to_csv('同仓轨迹.csv')

````
