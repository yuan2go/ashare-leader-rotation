# R17 · 市场环境与回踩

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

把市场状态纳入个股判断，考察回踩和再入场延迟。明确同日起点和跨股迁移边界。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 摘要 · 200行 × 10列

```text

牧原股份    /    17      试仓时机与市场方向

14 次试仓，双指数同涨放行 8 次。QDBM 较 QDB 多 1,100 股，最大回撤缩小 2.47 个百分点。

等数量账户组合排名 165 ／ 3,003。校正后未通过检验，2022 年起重启仍亏损。

十年  ·  初始40万元

模型 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 交易 | 空仓天数 | 均仓

H | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 69401 | 373994.4249845 | 78056.27482028466 | 1 | 0 | 0.9591213215639884

L | 4328642.847879999 | 9.821607119699998 | -0.5752013274474177 | 100100 | 3321.847879999317 | 100176.876831289 | 105 | 0 | 0.8889182881492396

LD | 2843983.73535 | 6.109959338374999 | -0.4578466209128462 | 65800 | 765.7353499999736 | 65817.72125318213 | 128 | 778 | 0.6013549186014333

LDB | 3068694.527400001 | 6.671736318500002 | -0.3902989496915958 | 71000 | 784.527400001185 | 71018.15615366815 | 229 | 335 | 0.669754655378444

LDBA | 3179219.486103 | 6.9480487152575 | -0.4236618550071002 | 73514 | 2679.546102999709 | 73576.01217549178 | 230 | 0 | 0.6969428028058081

LDBF | 3538137.189300003 | 7.845342973250007 | -0.3832835615931838 | 81800 | 3559.189300002996 | 81882.36957417271 | 178 | 579 | 0.6342780464313624

LDBR | 2843983.73535 | 6.109959338374999 | -0.4578466209128462 | 65800 | 765.7353499999736 | 65817.72125318213 | 128 | 778 | 0.6013549186014333

分钟  ·  初始40万元

模型 | 期末 | 收益 | 回撤 | 实股 | 现金 | 等值股 | 交易 | 空仓天数 | 均仓

H | 316161.54985 | -0.2095961253750001 | -0.6229025930582195 | 6300 | 35370.54984999997 | 7093.595464437962 | 1 | 0 | 0.9395407589768447

L | 367107.83722 | -0.08223040695 | -0.5720786887901382 | 8160 | 3416.637219999946 | 8236.657779223693 | 61 | 0 | 0.8822503949044729

LD | 425247.2662799997 | 0.0631181656999992 | -0.454934855639061 | 9500 | 1832.266279999749 | 9541.109855956916 | 77 | 587 | 0.5371187888784512

LDB | 420376.6472499999 | 0.0509416181249997 | -0.3838919807393194 | 9400 | 1418.647249999951 | 9431.829644379626 | 157 | 242 | 0.621851791857445

LDBA | 410915.50787 | 0.0272887696749999 | -0.418685645802289 | 9200 | 871.5078699999722 | 9219.553687906662 | 157 | 0 | 0.6509815458186703

LDBF | 493126.2970999999 | 0.2328157427499997 | -0.3180810971345381 | 11000 | 2856.29709999988 | 11064.08564280906 | 115 | 432 | 0.5781463056070433

LDBR | 425247.2662799997 | 0.0631181656999992 | -0.454934855639061 | 9500 | 1832.266279999749 | 9541.109855956916 | 77 | 587 | 0.5371187888784512

AM | 382460.26206 | -0.04384934485 | -0.5629768738396195 | 8500 | 3615.262059999979 | 8581.11424859771 | 59 | 0 | 0.8868372914869916

Q | 405067.8852399999 | 0.0126697130999997 | -0.5642659729755625 | 9060 | 1263.685239999904 | 9088.352821180164 | 55 | 0 | 0.8987213694824836

QD | 449858.6647099999 | 0.1246466617749997 | -0.4519406857339565 | 10000 | 4158.664709999895 | 10093.30636549248 | 72 | 587 | 0.5481714679415748

QDB | 480314.0640399998 | 0.2007851600999994 | -0.3860915303995065 | 10700 | 3415.064039999794 | 10776.62248238725 | 101 | 481 | 0.5749451091580631

QDBI | 462052.0287 | 0.1551300717500001 | -0.4604646141600985 | 10300 | 2981.028700000053 | 10366.88419789096 | 86 | 539 | 0.5625321620560505

QDBA | 477927.5729400001 | 0.1948189323500002 | -0.3803459355251462 | 10700 | 1028.572940000071 | 10723.07769665695 | 101 | 0 | 0.632574176849618

QDBF | 449860.21022 | 0.1246505255500001 | -0.4606021177653511 | 10000 | 4160.210220000037 | 10093.34104150774 | 90 | 519 | 0.565977632834338

QDBR | 449858.6647099999 | 0.1246466617749997 | -0.4519406857339565 | 10000 | 4158.664709999895 | 10093.30636549248 | 72 | 587 | 0.5481714679415748

QDBG | 421426.3782099999 | 0.0535659455249997 | -0.460545565784574 | 9400 | 2468.378209999879 | 9455.38205541844 | 99 | 484 | 0.573939478338156

QDBP | 449860.21022 | 0.1246505255500001 | -0.4606021177653511 | 10000 | 4160.210220000037 | 10093.34104150774 | 90 | 519 | 0.565977632834338

QDBU | 480607.8944399998 | 0.2015197360999994 | -0.4047355068068333 | 10700 | 3708.894439999771 | 10783.2150424052 | 101 | 481 | 0.5698630944589654

QDBM | 527027.93166 | 0.31756982915 | -0.3614000414589362 | 11800 | 1101.931660000002 | 11824.72361812879 | 89 | 505 | 0.5698542162077739

```

### 方法 · 10行 × 1列

```text

牧原股份 · 第十七轮    |    哪些反弹值得试仓

结果   QDBM在14个原始试仓日中放行8次，资产52.70万，较QDB多46,714元和1,100股。被挡的6次原事件股价均下跌，放行的8次中仍有4次下跌。仅7个空仓阶段有试仓，同一阶段可触发多次。2022年起重启QDBM仍亏1.59%。同仓、主期及截图均为已知历史，不能视为盲测。

证据   原六项比较均未通过校正。M按预定事件研究另列，事后纳入第七项配对检验，Holm约0.337。等数量组合中165/3003期末不低于M，含自身。历史试验反复使用，事件不独立，排名仅描述本样本。取消2024年7月底至10月初防守段的提前买回，M仍领先同样取消后的B，两个方案均有损失。

数据   同第16轮，十年日线2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10共73008根，源与拼接见input/data_notes.md。初始40万元，同仓另按2025-09-15开盘已有10000股、无现金。主期2023至2025，去早期2022年起，截图2025年起，今年2026年起，七月底自2026-07-31，均止于对应窗口末，早牛2017至2020，数字年独立重启。轨迹按分钟窗口万元。

市场   market.csv为原试仓信号收盘日期，无连续宽基行情。上证综指与深证成指14日齐全，以当日收盘涨幅均严格为正判断，次日开盘执行。新闻仅溯源官方收盘值，未用新闻内容或发布时间作因子。沪深300仅7日、中证500仅2日、沪深涨跌家数仅2日；成交额含约数，均只作背景，未补值。pct字段为百分点，超300和超500为牧原当日复权涨幅减对应指数涨幅，同行阳数为5只同行收盘高于当日开盘的家数。网站链接见事件表。

定义   H持有、L原50%底仓、Q五分钟保护、AM修复时间及ATR基准，D为日线清仓、B为分批复入。D要求股价与20均均低于60均且60均低于10日前，连续两收站回60均恢复。防守期停止普通回调交易。B在近期触20日低后收复5均，且有卖压衰减与日内修复时试仓30%，20均及KAMA确认升60%，跌破信号近5日收盘低点归零。详见prior16.txt。L前缀B用日线代理，Q前缀用五分钟。

后缀   A把空仓目标改成20%，切换时调仓，不逐日再平衡。F为10日收益或下跌日成交量占比改善。R用20日最低收盘已过至少3天、低点后至昨日反弹至少1ATR且近5日内有回落0.5ATR，当前高于低点。协议简述写10日，执行采用同句具体定义20日。G为5日同行超额正或五家中至少四家日内收阳。P要求F且R或G至少一项，另允许猪价四期降、牧原20日不跌且G。U对P不满足只试10%，后续60%不变。I沿用三项行业过滤。M为双指数同涨。各筛选否决后等到原B复位。M数据限历史14日，不可直接接入实盘。

事件   期间涨跌为原试仓开盘至归零或正常满仓开盘的复权价格变动，无仓位权重和费用。随机对照穷举14选8并以同一交易日历重放账户，序号从1起按日期升序。M轨迹与逐日引擎一致，另抽查多组。删段每次取消整段提前参与。回踩及延迟诊断为事后允许最多再等五个收盘，期间原试仓已终止则停止。波段用20%收盘反转事后标记。检验用日收益差基点、60日循环块5000次、双侧中心化p。

迁移   新希望、温氏原行情取自既有muyuan_pit_pb_hog_cycle_backtest_2026.zip，牧原取本轮日线。三股均截至2026-11-18，各自40万元。只比较防守与复入，不含普通做T。D清仓，B日线试仓，A保留20%，F及R筛选B。未检验M在其他股票的表现。仅两家固定同行，有样本选择限制。未验证整套五分钟模型迁移。

执行   日收盘判断次开交易。持股与现金合计，等值股为资产除末价。分红除权日税前入账，现金无息。佣金万2.5最低5元，滑点万2，卖税按2023年8月28日前千1以后万5，成本2只加倍佣滑。清仓可卖零股，其他买卖按整手，送股后补仓差额向下取整。限价近似，未计过户费、分红个税和冲击排队。未接入实盘。按requirements.txt安装后执行 OPENBLAS_NUM_THREADS=1 python run17.py 和 python export17.py。hash17包括研究规则和新增输入校验，市场数据后补。

```

### 轨迹 · 1522行 × 5列

```text

日期 | Q | QD | QDB | QDBM

2020-09-01 | 40.53124075 | 40.53124075 | 40.53124075 | 40.53124075

2020-09-02 | 40.69774075 | 40.69774075 | 40.69774075 | 40.69774075

2020-09-03 | 40.13074075 | 40.13074075 | 40.13074075 | 40.13074075

2020-09-04 | 39.86974075 | 39.86974075 | 39.86974075 | 39.86974075

2020-09-07 | 37.78624074999999 | 37.78624074999999 | 37.78624074999999 | 37.78624074999999

2020-09-08 | 37.76824075 | 37.76824075 | 37.76824075 | 37.76824075

2020-09-09 | 36.24724075 | 36.24724075 | 36.24724075 | 36.24724075

```

### 事件 · 15行 × 31列

```text

日期 | 上证pct | 深成pct | 沪深300pct | 成交亿元 | 中证500pct | 上涨 | 下跌 | 来源 | 补充 | 牧原pct | 近十日 | 前十日 | 跌日量比 | 前跌量比 | 同行阳数 | 相对同行 | 现货 | 股价20日 | F | R | G | P | 行业拦截 | 双涨 | 超300点 | 超500点 | 试仓 | 结束 | 期间涨跌 | 终点

2021-05-19 | -0.51 | 0.23 | -0.3 | 7914.88 |  |  |  | https://www.nbd.com.cn/articles/2021-05-19/1752650.html |  | 0.2994609702535511 | -0.1116612147467066 | 0.1196792714313998 | 0.4657044486076681 | 0.4169437929365933 | 0 | 0.0078786258510305 | -0.1250507511165245 | -0.0053454761433378 | False | False | True | False | True | False | 0.5994609702535512 |  | 2021-05-20 | 2021-05-25 | -0.1005 | 清仓

2021-06-02 | -0.76 | -1.18 |  |  |  |  |  | https://finance.sina.com.cn/stock/s/2021-06-02/doc-ikqciyzi7336536.shtml |  | 3.467051894654971 | -0.0733479299363059 | -0.1116612147467066 | 0.5710451843987441 | 0.4657044486076681 | 3 | 0.0188555245851081 | -0.1771004942339373 | -0.1768190257271682 | True | False | True | True | True | False |  |  | 2021-06-03 | 2021-06-16 | -0.0519696969696971 | 清仓

```

### 账户 · 418行 × 14列

```text

区间 | 模型 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 交易 | 费用 | 空仓天数 | 末次未复入

十年 | H | 1 | 3372811.6349845 | 7.432029087461249 | -0.6244409404111343 | 0.9591213215639884 | 69401 | 373994.4249845 | 78056.27482028466 | 1 | 179.2611 | 0

十年 | H | 2 | 3372632.3738845 | 7.431580934711249 | -0.6244586190001027 | 0.9592247174763372 | 69401 | 373815.1638845 | 78052.12621810923 | 1 | 358.5222 | 0

```

### 迁移 · 55行 × 9列

```text

标的 | 起始 | 方案 | 期末 | 收益 | 回撤 | 股数 | 现金 | 交易

牧原 | 2016-12-19 | 持有 | 3536597.9949845 | 7.84149498746125 | -0.6244409404111343 | 69401 | 373994.4249845 | 1

牧原 | 2020-09-01 | 持有 | 322461.54985 | -0.1938461253750001 | -0.6229025930582195 | 6300 | 35370.54984999997 | 1

```

### 删段 · 65行 × 6列

```text

起始 | 复入 | 方案 | 期末 | 实股 | 回撤

2020-09-25 | 2020-12-01 | QDB | 480314.0640399998 | 10700 | -0.3860915303995065

2020-09-25 | 2020-12-01 | QDBM | 527027.93166 | 11800 | -0.3614000414589362

```

### 随机对照 · 3004行 × 6列

```text

序号组合 | 双涨组合 | 等权价格变动 | 期末 | 实股 | 回撤

1 2 3 4 5 6 7 8 | False | -0.0482426188232616 | 404818.3015600001 | 9000 | -0.460545565784574

1 2 3 4 5 6 7 9 | False | -0.0023437389239646 | 465698.3813399998 | 10400 | -0.3787087807215523

```

### 扩展检验 · 8行 × 7列

```text

比较 | 日数 | 日差bp | 下界 | 上界 | p | Holm7

分钟QDBM-QDB | 1521 | 0.6032737843611518 | 0.0878906150300093 | 1.315062514075106 | 0.0481903619276144 | 0.3373325334933013

分钟QDBG-QDB | 1521 | -0.8350704026903927 | -2.490683186384609 | -0.00141060787424 | 0.1137772445510897 | 0.6826634673065387

```

### 检验 · 7行 × 7列

```text

比较 | 日数 | 日差bp | 下界 | 上界 | p | Holm

分钟QDBG-QDB | 1521 | -0.8350704026903927 | -2.490683186384609 | -0.00141060787424 | 0.1137772445510897 | 0.6826634673065387

分钟QDBF-QDB | 1521 | -0.4161453012733351 | -2.4284524351005 | 0.9124263412467788 | 0.6384723055388922 | 1

```

### 波段 · 258行 × 12列

```text

区间 | 模型 | 峰日 | 谷日 | 股价变动 | 权益变动 | 总天数 | 空仓天数 | 首日空仓 | 谷日股数 | 谷日资产 | 谷日起有仓

十年 | H | 2018-01-23 | 2018-03-30 | -0.2722597235615557 | -0.268883372406382 | 44 | 0 |  | 16200 | 746192.9389 | 2018-03-30

十年 | L | 2018-01-23 | 2018-03-30 | -0.2722597235615557 | -0.2378879653905045 | 44 | 0 |  | 16600 | 755765.50865 | 2018-03-30

```

### 空仓 · 2261行 × 11列

```text

区间 | 模型 | 成本 | 清仓 | 复入 | 清仓价 | 复入价 | 天数 | 期间涨跌 | 最低相对涨跌 | 低收至复入

十年 | LD | 1 | 2017-02-16 | 2017-02-20 | 24.01 | 24.31 | 2 | 0.0124947938359014 | 0.0095793419408578 | 0.0028877887788778

十年 | LD | 1 | 2017-05-24 | 2017-06-22 | 23.68 | 26.31 | 19 | 0.1110641891891892 | -0.0202702702702702 | 0.1340517241379311

```

### 交易 · 14398行 × 11列

```text

区间 | 模型 | 成本 | 信息日 | 成交日 | 动作 | 价格 | 变动 | 持仓 | 现金 | 费用

十年 | H | 1 | 2016-12-16 | 2016-12-19 | 建仓 | 24.59 | 16200 | 16200 | 1462.738899999997 | 179.2611

十年 | H | 2 | 2016-12-16 | 2016-12-19 | 建仓 | 24.59 | 16200 | 16200 | 1283.477799999993 | 358.5222

```

### 回踩 · 15行 × 4列

```text

初始信号 | 事件结束 | 延迟入场 | 确认数

2021-05-19 | 2021-05-25 |  | 0

2021-06-02 | 2021-06-16 |  | 0

```

### 延迟诊断 · 2行 × 14列

```text

区间 | 模型 | 成本 | 期末 | 收益 | 回撤 | 均仓 | 实股 | 现金 | 等值股 | 交易 | 费用 | 空仓天数 | 末次未复入

诊断 | 延迟 | 1 | 454268.8376699999 | 0.1356720941749998 | -0.4588224261794769 | 0.5577553811729083 | 10100 | 4111.83766999995 | 10192.25572515144 | 80 | 19343.93419999999 | 550

```

## 来源与复核

原研究包 `Muyuan_R17.zip` SHA256 `6b01921c41eab79fd97d2a5f67ff3f4b398c1747eb612a86183ee1b545375389`

原表 `Muyuan_R17.xlsx` SHA256 `e999c2708100f49aa5950dbb6c615ebf6aa7d836ce3d260a704a9fd42f06b594`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README17.txt

````text
牧原股份 · 第十七轮    |    哪些反弹值得试仓
结果   QDBM在14个原始试仓日中放行8次，资产52.70万，较QDB多46,714元和1,100股。被挡的6次原事件股价均下跌，放行的8次中仍有4次下跌。仅7个空仓阶段有试仓，同一阶段可触发多次。2022年起重启QDBM仍亏1.59%。同仓、主期及截图均为已知历史，不能视为盲测。
证据   原六项比较均未通过校正。M按预定事件研究另列，事后纳入第七项配对检验，Holm约0.337。等数量组合中165/3003期末不低于M，含自身。历史试验反复使用，事件不独立，排名仅描述本样本。取消2024年7月底至10月初防守段的提前买回，M仍领先同样取消后的B，两个方案均有损失。
数据   同第16轮，十年日线2016-12-19至2026-12-17，分钟2020-09-01至2026-12-10共73008根，源与拼接见input/data_notes.md。初始40万元，同仓另按2025-09-15开盘已有10000股、无现金。主期2023至2025，去早期2022年起，截图2025年起，今年2026年起，七月底自2026-07-31，均止于对应窗口末，早牛2017至2020，数字年独立重启。轨迹按分钟窗口万元。
市场   market.csv为原试仓信号收盘日期，无连续宽基行情。上证综指与深证成指14日齐全，以当日收盘涨幅均严格为正判断，次日开盘执行。新闻仅溯源官方收盘值，未用新闻内容或发布时间作因子。沪深300仅7日、中证500仅2日、沪深涨跌家数仅2日；成交额含约数，均只作背景，未补值。pct字段为百分点，超300和超500为牧原当日复权涨幅减对应指数涨幅，同行阳数为5只同行收盘高于当日开盘的家数。网站链接见事件表。
定义   H持有、L原50%底仓、Q五分钟保护、AM修复时间及ATR基准，D为日线清仓、B为分批复入。D要求股价与20均均低于60均且60均低于10日前，连续两收站回60均恢复。防守期停止普通回调交易。B在近期触20日低后收复5均，且有卖压衰减与日内修复时试仓30%，20均及KAMA确认升60%，跌破信号近5日收盘低点归零。详见prior16.txt。L前缀B用日线代理，Q前缀用五分钟。
后缀   A把空仓目标改成20%，切换时调仓，不逐日再平衡。F为10日收益或下跌日成交量占比改善。R用20日最低收盘已过至少3天、低点后至昨日反弹至少1ATR且近5日内有回落0.5ATR，当前高于低点。协议简述写10日，执行采用同句具体定义20日。G为5日同行超额正或五家中至少四家日内收阳。P要求F且R或G至少一项，另允许猪价四期降、牧原20日不跌且G。U对P不满足只试10%，后续60%不变。I沿用三项行业过滤。M为双指数同涨。各筛选否决后等到原B复位。M数据限历史14日，不可直接接入实盘。
事件   期间涨跌为原试仓开盘至归零或正常满仓开盘的复权价格变动，无仓位权重和费用。随机对照穷举14选8并以同一交易日历重放账户，序号从1起按日期升序。M轨迹与逐日引擎一致，另抽查多组。删段每次取消整段提前参与。回踩及延迟诊断为事后允许最多再等五个收盘，期间原试仓已终止则停止。波段用20%收盘反转事后标记。检验用日收益差基点、60日循环块5000次、双侧中心化p。
迁移   新希望、温氏原行情取自既有muyuan_pit_pb_hog_cycle_backtest_2026.zip，牧原取本轮日线。三股均截至2026-11-18，各自40万元。只比较防守与复入，不含普通做T。D清仓，B日线试仓，A保留20%，F及R筛选B。未检验M在其他股票的表现。仅两家固定同行，有样本选择限制。未验证整套五分钟模型迁移。
执行   日收盘判断次开交易。持股与现金合计，等值股为资产除末价。分红除权日税前入账，现金无息。佣金万2.5最低5元，滑点万2，卖税按2023年8月28日前千1以后万5，成本2只加倍佣滑。清仓可卖零股，其他买卖按整手，送股后补仓差额向下取整。限价近似，未计过户费、分红个税和冲击排队。未接入实盘。按requirements.txt安装后执行 OPENBLAS_NUM_THREADS=1 python run17.py 和 python export17.py。hash17包括研究规则和新增输入校验，市场数据后补。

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

### plan16.txt

````text
R16 单股历史开发无盲样本，前15轮行情固定，信号t收盘可得，次开交易。固定D及原L/AM/Q。持有现金不计息。E加早退，B仅提前分批复入，EB两者，BI分批加行业，EBI全部。未用行业的B日线版用收在日内上半区且上涨代替分钟承接。另测各单项早退。
早退要求收盘低于60均且四票≥3。S近10日高低同时低于前10日，K收盘低于下行KAMA(10,2,30)，A收盘低于22日最高价减3ATR20，V近10日有涨跌且跌日平均量大于涨日，过去5日至少一次盘中站上20均而收盘跌回。与D取并，退出后连续两收复60均才能正常满仓。
B仅在防守内，从0到30%需收复5均、5日内曾触20日新低、近3日阴线冲击较前2日下降且尾强或半恢复≤15分钟。已试仓收盘破信号日近5日最低收盘清零，收复20均且KAMA较5日前上升加至60%，加仓后失守20均退30%，D或E解除时全补。I仅在三项齐备且至少两项偏弱时否决试仓与加仓，现货四期变化、生猪固定合约20日变化、相对五同行5日超额，缺失回退B。每段切换只交易一次，防守内冻结做T。组合含行业限分钟窗口。
六项检验十年LE、LDB对LD，分钟QE、QDB、QEBI对QD，QEBI对Q。60日循环块5000次双侧Holm。逐年、2017—20、2023—25、2026、同仓、七月底、两倍佣滑、去掉2021保护效果（从2022重启），20%下跌段，空仓期间机会成本。对照原D每段单独测提前复入至正常买回的净贡献。禁止按案例调参。

````

### plan17.txt

````text
第17轮历史探索。冻结16轮D及B。防守试仓事件以原B从零到30%为单位，若否决则跳过至原B归零或恢复满仓。A保留20%观察仓，B其余动作相同。F要求最近10日涨幅优于前10日或最近10日跌日成交量占比下降。R要求从此前10日最低收盘反弹≥1ATR后回踩未破该低，定义为近20日最低收盘距今≥3日，其后到昨天至少反弹1ATR，近5日内有回撤≥0.5ATR，当前收高于低点。G要求5日同行超额正，或五家同行至少4家当日收高于开盘。P要求F及（R或G），猪价四期跌但牧原20日不跌且G时另允许试仓。U用P决定30%或10%，后续60%及恢复不变。I沿用上轮行业过滤。M独立用原14个试仓日前收盘市场数据，沪深两个指数同涨才允许，缺数据回退B；仅事件验证。市场广度、成交金额、300与500按可核实日补充，不把个股当作全市场。日线同业迁移仅比较相同D、B、A、F、R规则，不移植牧原个股卖点，三股统一窗口。六项分钟主检验A/F/R/G/P/U对QDB，配对60日循环块5000次Holm；分年、两倍佣滑、删2024年关键防守段提前交易及同仓，禁止事后选参。

````

### previous.txt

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

### prior16.txt

````text
牧原股份  |  第十六轮   提前清仓与分批复入
判断   保留QD，QDB继续做前瞻对照。分钟全期QDB增加700股，回撤缩小6.58个百分点。16个原QD空仓段内，仅7段发生提前交易，4段正贡献、3段负贡献。若只取消2024-07-31至10-08之间的提前交易，QDB期末42.79万元，低于QD的44.99万元。十年日线版同段取消也落后。六项配对日收益检验均未通过Holm 5%。全为已反复研究的单股历史，无法证明未来有效。
关键案例   同仓从2025-09-15开盘已有1万股无现金开始，初值57.50万元。QDB在2026-06-01和06-16试仓后均退出，06-25仍空仓。06-30试仓，07-03加仓，07-17恢复。行业过滤挡掉第二次试仓，但也挡掉2024-09-26的关键复入。图表为同仓账户万元和收盘仓位。主表另有独立的40万元窗口。
数据   固定历史归档，日线十年2016-12-19至2026-12-17。分钟2020-09-01至2026-12-10共73008根。行业与分钟只在有观测时使用，日线B为独立代理。截图从2025年首日、今年从2026年首日、去早期从2022年首日、七月底从2026年7月31日起，均到分钟末。早牛为2017至2020，主期为2023至2025，数字年份独立重启。数据拼接与早期极值差异见input/data_notes.md。
基准   H持有，L沿用原影子账户趋势或利润保护卖点，Q再以五分钟修复过滤误卖，AM过滤快速修复并按ATR回补。L、Q减至约50%后相对卖出开盘跌3%次开回补，最晚20日。D在收盘及20均低于60均且60均低于10日前时清仓，连续两日收盘站上60均恢复。空仓状态取消原回补计划。除同仓外初始40万元，无现金利息。
早退   S看相邻10日高低均下降，K看收盘低于五日斜率为负的KAMA(10,2,30)，A看跌破22日最高减3倍20日ATR的滚动线，V看10日跌日均量超过涨日且近五日至少一日冲过20均后收回。各单项及E三票均要求收盘低于60均，均保留D，原D恢复条件不变。模型缩写限本轮。试验未对各因子择优重组。
复入   B在防守期间独立执行。进入防守先清仓，随后收复5均且最近5日内触20日低点，Q版需近3日阴线冲击低于此前2日，且尾强或半恢复≤15分钟。L版以当日上涨且收盘位于振幅上半区替代分钟条件。至30%后收复20均且KAMA高于5日前则加到60%，丢失20均退回30%。收盘跌破首次信号日最近5日最低收盘清仓。防守解除直接恢复。信号表开盘上限为阶段目标，仅切换时调仓。其余指标为日期当日收盘可见，次开执行。
行业   I在三项齐全时，至少两项为负则禁止试仓与加仓。现货仅用发布日期早于信号日且观察距今不超过35日的四期猪价变化，生猪近月合约相对同合约20日前变化，牧原相对五家固定同行的5日日内超额之和。数据不足回退无过滤。同行非历史动态行业指数，量价不代表交易者身份。
口径   收益按期末股数与现金合计，最大回撤按收盘权益含起始值，等值股按期末权益除末收。逐段从原D该次清仓后同额现金开始，到原复入日开盘买完计入费用，净贡献为对D的资产差，不能直接加到连续账户。删段每次仅禁止该段提前买入并延续至最后。空仓表只列完成的退出到首次买回。波段为收盘跌20%后反弹20%确认的事后分段。检验为日收益差基点，60日循环块5000次，双侧中心化p，区间未调多重性。
成本   原价执行复权信号，单边佣金万2.5最低5元，单边滑点万2，卖税按2023年8月28日前千1以后万5估算，成本2仅佣金滑点翻倍。整手买卖，清仓含零股，10%开盘限价近似，除权日计税前红利。未计过户费、红利税、成交深度、排队。历史回放无实盘接入。按requirements.txt安装后运行 OPENBLAS_NUM_THREADS=1 python run16.py 和 python export16.py。plan16与hash16为运行前规则及校验，previous.txt为前轮说明。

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

### export17.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R17.xlsx')
def fmt(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=fmt('#173452',14);teal=fmt('#096F70');pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('摘要');s.set_column(0,9,13);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,9,t,f)
line(0,'牧原股份    /    17      试仓时机与市场方向',nav)
line(1,'14 次试仓，双指数同涨放行 8 次。QDBM 较 QDB 多 1,100 股，最大回撤缩小 2.47 个百分点。')
line(2,'等数量账户组合排名 165 ／ 3,003。校正后未通过检验，2022 年起重启仍亏损。')
a=pd.read_csv('账户.csv')
for k,sc in enumerate(['十年','分钟','截图','七月底','主期','今年','去早期','同仓']):
 j=4+k*25;line(j,sc+('  ·  初始1万股' if sc=='同仓' else '  ·  初始40万元'),teal)
 cols='模型 期末 收益 回撤 实股 现金 等值股 交易 空仓天数 均仓'.split();s.write_row(j+1,0,cols,teal)
 for i,row in enumerate(a[(a.成本==1)&(a.区间==sc)][cols].values,j+2):
  for x,v in enumerate(row):s.write(i,x,v,pct if x in (2,3,9) else num if x in (1,5,6) else None)
s.freeze_panes(3,1)
sh=w.add_worksheet('方法');sh.set_column(0,0,125)
for i,t in enumerate(open('README17.txt').read().splitlines()):
 sh.set_row(i,145 if i else 30);sh.write(i,0,t,w.add_format({'text_wrap':True,'valign':'vcenter','bg_color':'#EDF5F6' if i%2 else '#F6F8FB'}))
for name in '轨迹 事件 账户 迁移 删段 随机对照 扩展检验 检验 波段 空仓 交易 回踩 延迟诊断'.split():
 a=pd.read_csv(name+'.csv');sh=w.add_worksheet(name);sh.freeze_panes(1,2);sh.write_row(0,0,a.columns.tolist(),teal);sh.set_row(0,25);sh.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  form=pct if c in '收益 回撤 近十日 前十日 跌日量比 前跌量比 相对同行 等权价格变动 相对贡献 空仓期股价变化 QDB仓位 现货 期货 同行超额 峰谷变动 期间涨跌 低收至复入 最低相对涨跌 股价变动 权益变动 十日跌七 十日收益 后续低收 QD仓位 接受度 五日收益 P25 P50 P75 计划减仓 均仓 相对增益 最大上涨 回调 低接前最大上涨 分钟收盘深度 分钟最低深度 到期涨价比例 次开平均涨幅 真实率 预测率 概率 训练基率'.split() else num if a[c].dtype.kind=='f' and name not in ['检验','评分','卖点预测'] else None
  sh.set_column(j,j,18,form);sh.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
 if name=='轨迹':
  for cols,title,at in [([1,2,3,4],'分钟窗口 · 账户权益（万元）','G2')]:
   chart=w.add_chart({'type':'line'})
   for j in cols:chart.add_series({'name':a.columns[j],'categories':[name,1,0,len(a),0],'values':[name,1,j,len(a),j],'line':{'color':['','#8794A5','#1F5590','#008775','#CF7430','#1F5590','#008775'][j],'width':1.8}})
   chart.set_title({'name':title});chart.set_size({'width':820,'height':370});chart.set_legend({'position':'bottom'});chart.set_x_axis({'interval_unit':42})
   chart.set_y_axis({'min':0} if len(cols)>2 else {'num_format':'0%','min':0,'max':1})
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

### run17.py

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
scens=[('十年',long,last),('分钟',short,end),('截图','2025-01-02',end),('七月底',jul,end),('主期','2023-01-03','2025-12-31'),('今年',D[D.searchsorted('2026')],end)]+[(str(y),D[D.searchsorted(str(y))],D[D.searchsorted(str(y+1))-1]) for y in range(2017,2026)]
tx=[];summary=[];paths={};spans=[]
assert hashlib.sha256(open('plan16.txt','rb').read()).hexdigest()==open('hash16').read().split()[0]
er=(C.diff(10).abs()/C.diff().abs().rolling(10).sum()).fillna(0)
alpha=(2/31+er*(2/3-2/31))**2
ka=cp.copy();ka[9]=cp[:10].mean()
for i in range(10,n):ka[i]=ka[i-1]+alpha.iloc[i]*(cp[i]-ka[i-1])
ka=pd.Series(ka,index=D)
h10=H.rolling(10).max();l10=L.rolling(10).min()
def avgvol(mask):
 return d.volume.where(mask,0).rolling(10).sum()/mask.rolling(10).sum().replace(0,np.nan)
pv=pd.DataFrame(dict(S=(h10<h10.shift(10))&(l10<l10.shift(10)),K=(C<ka)&(ka<ka.shift(5)),A=C<H.rolling(22).max()-3*atr,V=(avgvol(C<C.shift())>avgvol(C>C.shift()))&((H>M)&(C<M)).rolling(5).max().eq(1)))
gates={'D':dd}
for k,vv in list(pv.items())+[('E',pv.sum(axis=1)>=3)]:
 gates[k]=dd|regime((C<slow)&vv,(C>slow)&(C.shift()>slow.shift())).shift(fill_value=False).values
ready=(C>ma5)&(L<=L.rolling(20).min()).rolling(5).max().eq(1)
probe={'Q':(ready&(f.冲击衰减>0)&(flags['尾强信号']|fastfix)).values,'L':(ready&(C>C.shift())&(C>=(H+L)/2)).values}
bad=(ext.notna().all(axis=1)&(ext.lt(0).sum(axis=1)>=2)).values
floor=C.rolling(5).min().values;add=((C>M)&(ka>ka.shift(5))).values;fail=(C<M).values
def levels(nm):
 if nm in ['H','L','Q','AM']:return np.full(n,100)
 gate=gates[nm[1]]
 if 'B' not in nm:return np.where(gate,0,100)
 lv=np.full(n,100);stop=0
 for i in range(1,n):
  if not gate[i]:continue
  t=i-1;prior=lv[t];block='I' in nm and bad[t]
  if prior==100:lv[i]=0
  elif prior==0:
   lv[i]=0
   if probe[nm[0]][t] and not block:lv[i]=30;stop=floor[t]
  elif cp[t]<stop:lv[i]=0
  elif prior==30 and add[t] and not block:lv[i]=60
  elif prior==60 and fail[t]:lv[i]=30
  else:lv[i]=prior
 return lv
for line in open('hash17'):
 h0,file=line.split();assert hashlib.sha256(open(file,'rb').read()).hexdigest()==h0
def filters(C,atr,vol):
 ratio=vol.where(C.diff()<0,0).rolling(10).sum()/vol.rolling(10).sum()
 F=(C.pct_change(10)>C.pct_change(10).shift(10))|(ratio<ratio.shift(10))
 R=np.zeros(len(C),bool);x=C.values
 for t in range(20,len(C)):
  k=t-19+np.argmin(x[t-19:t+1]);amp=atr.iloc[t]
  if t-k<3:continue
  R[t]=max(x[k:t])-x[k]>=amp and x[t]>x[k] and any(max(x[k:j])-x[j]>=amp*.5 for j in range(max(k+1,t-4),t+1))
 return F.values,R,ratio
def variant(x,key,perm):
 if key=='A':return np.maximum(x,20)
 y=x.copy();allow=True
 for i in range(1,len(y)):
  if x[i]==30 and x[i-1]==0:allow=bool(perm[i-1])
  if x[i] in (0,100):allow=True
  if not allow:y[i]=(10 if x[i]==30 else 60) if key=='U' else 0
 return y
peers=pd.read_csv('input/peer_returns.csv.gz',index_col=0)
assert np.allclose(peers.mean(axis=1),b.peer)
breadth=(peers.groupby(peers.index.str[:10]).last()>0).sum(axis=1).reindex(D)
F,R,ratio=filters(C,atr,d.volume)
G=(peer.gt(0)|(breadth>=4)).values
P=F&(R|G)|((spot.现货<0)&(C.pct_change(20)>=0)).values&G
market=pd.read_csv('market.csv',index_col=0)
mm=((market.上证pct>0)&(market.深成pct>0)).reindex(D,fill_value=True).values
perms=dict(A=F,F=F,R=R,G=G,P=P,U=P,M=mm)
dailykeys=['H','L','LD','LDB','LDBA','LDBF','LDBR']
names=dailykeys+['AM','Q','QD','QDB','QDBI']+['QDB'+k for k in perms]
lvls={nm:levels(nm) if len(nm)<4 or nm.endswith('I') else variant(levels(nm[:3]),nm[-1],perms[nm[-1]]) for nm in names}
eidx=np.flatnonzero((lvls['QDB'][1:]==30)&(lvls['QDB'][:-1]==0))
assert list(D[eidx])==list(market.index)
sig=pd.DataFrame(dict(牧原pct=100*C.pct_change(),近十日=C.pct_change(10),前十日=C.pct_change(10).shift(10),跌日量比=ratio,前跌量比=ratio.shift(10),同行阳数=breadth,相对同行=peer,现货=spot.现货,股价20日=C.pct_change(20),F=F,R=R,G=G,P=P,行业拦截=bad))
evt=market.join(sig);evt['双涨']=mm[eidx];evt['超300点']=evt.牧原pct-evt.沪深300pct;evt['超500点']=evt.牧原pct-evt.中证500pct
for t in eidx:
 i=t+1;j=i+1
 while j<n and lvls['QDB'][j] not in [0,100]:j+=1
 evt.loc[D[t],['试仓','结束','期间涨跌','终点']]=[D[i],D[j],O[j]/O[i]-1,'清仓' if lvls['QDB'][j]==0 else '满仓']
evt.to_csv('事件.csv')
scens+=[('早牛','2017-01-03','2020-12-31'),('去早期','2022-01-04',end),('同仓','2025-09-15',end)]
def simulate(sc,nm,a,z,orders,m):
 q=10000 if sc=="同仓" else 0;cash=0. if q else 400000.;rows=[];sale=None;level=0;flat=None;cost=0;times=0
 lv=lvls[nm];old=100
 for i in range(a,z+1):
  p=op[i];cash+=div[i]*q;q=round(q*split[i]);eq=cash+q*p
  action='';dq=0;now=lv[i]
  if now<100:
   sale=None;level=0
   if now!=old or i==a:
    target=int(eq*now/100/(100*p))*100
    dq=min((target-q)//100*100,lots(i,p,m,cash)) if target>=q else -((q-target)//100*100) if now else -q
    action='清仓' if not now else ('试仓' if not q else '加仓' if dq>0 else '退仓')
  elif not q or old<100:
   dq=lots(i,p,m,cash);action='建仓' if i==a else '复入'
  elif sale is not None and (cp[i-1]<=O[sale]*(1-(atrpct[sale-1] if nm=='AM' else .03)) or i-sale>=20 or due):
   dq=lots(i,p,m,cash);action='接回';due=True
  elif (sale is None or level==1) and (i in orders or (level==1 and i-sale<=5 and cp[i-1]<fast[i-1])):
   action='减半';dq=-max(0,(q-int(eq*.5/(100*p))*100)//100)*100
  if (dq<0 and p<=round(ref[i]*.9,2)) or (dq>0 and p>=round(ref[i]*1.1,2)):
   action='受限';dq=0
  if action!='受限':old=now
  if dq:
   fee=fees(i,p,dq,m);cash-=dq*p+fee;q+=dq;cost+=fee;times+=1
   if action in ['清仓','接回','复入','建仓','试仓','加仓','退仓']:sale=None;level=0
   else:
    if sale is None:sale=i;due=False
    level=1 if action=='预减' else 2
   tx.append([sc,nm,m,D[i-1],D[i],action,p,dq,q,cash,fee])
   if action=='清仓':flat=i
   if action in ['复入','试仓'] and flat is not None:
    spans.append([sc,nm,m,D[flat],D[i],op[flat],p,i-flat,O[i]/O[flat]-1,min(cp[flat:i])/O[flat]-1,O[i]/min(cp[flat:i])-1]);flat=None
  assert q>=0 and cash>=-.01
  val=cash+q*cl[i];rows.append([D[i],val,q,cash,q*cl[i]/val])
 path=frame(rows,'日期 权益 股数 现金 仓位').set_index('日期')
 if m==1:paths[sc,nm]=path
 summary.append([sc,nm,m,*perf(path,10000*op[a] if sc=="同仓" else 400000),q,cash,val/cl[z],times,cost,(path.股数==0).sum(),D[flat] if flat is not None else ''])
for sc,st,en in scens:
 a,z=D.get_loc(st),D.get_loc(en);minute=st>=short and en<=end
 tr=replay(st,en,'B')[1];cand=set(D.get_indexer(tr.loc[tr.变动<0,'成交日']))
 for nm in names if minute else dailykeys:
  orders={i for i in cand if nm[0]=='L' or nm[0]=='Q' and not strong.iloc[i-1] or nm=='AM' and not fastfix.iloc[i-1]}
  for m in ([1] if sc.isdigit() else [1,2]):simulate(sc,nm,a,z,orders,m)
acc=frame(summary,'区间 模型 成本 期末 收益 回撤 均仓 实股 现金 等值股 交易 费用 空仓天数 末次未复入')
trades=frame(tx,'区间 模型 成本 信息日 成交日 动作 价格 变动 持仓 现金 费用')
period=frame(spans,'区间 模型 成本 清仓 复入 清仓价 复入价 天数 期间涨跌 最低相对涨跌 低收至复入')
for sc,k,am in [('十年','L',4328642.84788),('分钟','L',367107.83722),('分钟','AM',382460.26206),('分钟','Q',405067.88524),('七月底','Q',468671.8802)]:assert abs(paths[sc,k].权益.iloc[-1]-am)<.01,(sc,k,paths[sc,k].权益.iloc[-1])
assert abs(paths['分钟','QD'].权益.iloc[-1]-449858.6647)<.01 and abs(paths['同仓','QD'].权益.iloc[-1]-479338.84375)<.01 and abs(paths['十年','LD'].权益.iloc[-1]-2843983.7353)<.01
assert abs(paths['分钟','QDB'].权益.iloc[-1]-480314.064)<.01
for sc,k,vv in [('分钟','QDB'+x,'QDB') for x in 'AFRGPU']:
 def ret(key):
  w0=np.r_[400000,paths[sc,key].权益];return w0[1:]/w0[:-1]-1
 test(sc+k+'-'+vv,ret(k)-ret(vv))
checks=frame(checks,'比较 日数 日差bp 下界 上界 p').sort_values('p')
checks['Holm']=(checks.p*np.arange(6,0,-1)).cummax().clip(upper=1)
for nm,tab in [('账户',acc),('交易',trades),('空仓',period),('检验',checks),('持仓',pd.concat(paths,names=['区间','模型']).reset_index())]:tab.to_csv(nm+'.csv',index=False)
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
for hi,lo,i in waves:
 for (sc,nm),p0 in paths.items():
  if sc not in ['十年','分钟','同仓'] or D[hi]<p0.index[0] or D[lo]>p0.index[-1]:continue
  p1=p0.loc[D[hi]:D[lo]];gap=p1[p1.股数==0]
  after=p0.loc[D[lo]:];buy=after[after.股数>0]
  out.append([sc,nm,D[hi],D[lo],cp[lo]/cp[hi]-1,p1.权益.iloc[-1]/p1.权益.iloc[0]-1,len(p1),len(gap),gap.index[0] if len(gap) else '',p1.股数.iloc[-1],p1.权益.iloc[-1],buy.index[0] if len(buy) else ''])
frame(out,'区间 模型 峰日 谷日 股价变动 权益变动 总天数 空仓天数 首日空仓 谷日股数 谷日资产 谷日起有仓').to_csv('波段.csv',index=False)
print(checks)
from itertools import combinations
import itertools
sel=evt.双涨.values;rs=evt.期间涨跌.values;nn=sum(sel)
vals=np.array([rs[list(t)].mean() for t in combinations(range(len(rs)),nn)])
print('event',nn,len(vals),rs[sel].mean(),rs[~sel].mean(),sum(vals>=rs[sel].mean()-1e-10))
pd.DataFrame({'等权价格变动':vals}).to_csv('随机对照.csv',index=False)
checks2=checks.drop(columns='Holm').copy()
def ret2(key):
 w0=np.r_[400000,paths['分钟',key].权益];return w0[1:]/w0[:-1]-1
checks=[];test('分钟QDBM-QDB',ret2('QDBM')-ret2('QDB'))
chk=pd.concat([checks2,pd.DataFrame(checks,columns=checks2.columns)]).sort_values('p')
chk['Holm7']=(chk.p*np.arange(7,0,-1)).cummax().clip(upper=1);print(chk);chk.to_csv('扩展检验.csv',index=False)
ab=[]
a,z=D.get_loc(short),D.get_loc(end)
tr=replay(short,end,'B')[1];orders={i for i in D.get_indexer(tr.loc[tr.变动<0,'成交日']) if not strong.iloc[i-1]}
for row in period.query("区间=='分钟' and 模型=='QD' and 成本==1").itertuples():
 i,j=D.get_loc(row.清仓),D.get_loc(row.复入)
 for key in ['QDB','QDBM','QDBA','QDBU']:
  tmp=lvls[key].copy();lvls[key][i:j]=0
  simulate('删段',key,a,z,orders,1)
  ab.append([row.清仓,row.复入,key,summary[-1][3],summary[-1][7],summary[-1][5]])
  lvls[key]=tmp
abl=frame(ab,'起始 复入 方案 期末 实股 回撤');abl.to_csv('删段.csv',index=False)
print(abl.query("起始=='2024-07-31'"))
for sc,nm in paths:
 pt=paths[sc,nm];assert np.allclose(pt.权益,pt.现金+pt.股数*d.close.loc[pt.index])
assert (trades.loc[trades.动作!='清仓','变动']%100==0).all()
curve=pd.DataFrame({x:paths['分钟',x].权益/10000 for x in ['Q','QD','QDB','QDBM']})
curve.to_csv('轨迹.csv')
# Transfer only defensive timing and staged re-entry to independently sourced daily bars.
def transfer(code):
 d=pd.read_csv(code+'.csv',index_col=0).loc[:'2026-11-18']
 if code=='data':d['auction_guard']=.0995
 assert d.loc[long:].index.equals(D[(D>=long)&(D<='2026-11-18')])
 x=d.close*d.factor;l=d.low*d.factor;h=d.high*d.factor;nn=len(x)
 tr=(pd.concat([h,x.shift()],axis=1).max(axis=1)-pd.concat([l,x.shift()],axis=1).min(axis=1)).rolling(20).mean()
 m=x.rolling(20).mean();s=x.rolling(60).mean()
 gate=regime((x<s)&(m<s)&(s<s.shift(10)),(x>s)&(x.shift()>s.shift())).shift(fill_value=False).values
 alpha=(2/31+x.diff(10).abs().div(x.diff().abs().rolling(10).sum()).fillna(0)*(2/3-2/31))**2
 k=x.copy();k.iloc[9]=x.iloc[:10].mean()
 for t in range(10,nn):k.iloc[t]=k.iloc[t-1]+alpha.iloc[t]*(x.iloc[t]-k.iloc[t-1])
 probe=((x>x.rolling(5).mean())&(l<=l.rolling(20).min()).rolling(5).max().eq(1)&(x>x.shift())&(x>=(h+l)/2)).values
 add=((x>m)&(k>k.shift(5))).values;fail=(x<m).values
 lv=np.full(nn,100);floor=x.rolling(5).min().values
 for i in range(1,nn):
  if not gate[i]:continue
  t=i-1;old=lv[t]
  if old==100:lv[i]=0
  elif old==0:
   lv[i]=0
   if probe[t]:lv[i]=30;stop=floor[t]
  elif x.iloc[t]<stop:lv[i]=0
  elif old==30 and add[t]:lv[i]=60
  elif old==60 and fail[t]:lv[i]=30
  else:lv[i]=old
 if code=='data':assert (lv==lvls['LDB'][:nn]).all()
 f1,r1,_=filters(x,tr,d.volume)
 for label,tar in [('持有',np.full(nn,100)),('D',np.where(gate,0,100)),('B',lv),('A',variant(lv,'A',f1)),('F',variant(lv,'F',f1)),('R',variant(lv,'R',r1))]:
  for start in ['2016-12-19','2020-09-01','2022-01-04']:
   a=d.index.get_loc(start);q=0;cash=400000.;values=[cash];prev=-1;cnt=0
   for i in range(a,nn):
    row=d.iloc[i];p=row.open;cash+=row['div']*q;q=round(q*row.split);v=tar[i]
    if v!=prev:
     t=D.get_loc(row.name);goal=int((cash+q*p)*v/100/(100*p))*100
     delta=min((goal-q)//100*100,lots(t,p,1,cash)) if goal>=q else -((q-goal)//100*100) if v else -q
     if (row.get('tradable',1) and not (delta>0 and p>=row.ref*(1+row.auction_guard) or delta<0 and p<=row.ref*(1-row.auction_guard))):
      cash-=p*delta+fees(t,p,delta,1);q+=delta;prev=v;cnt+=int(delta!=0)
    assert cash>=-.01 and q>=0
    values.append(cash+row.close*q)
   outpeer.append([code,start,label,values[-1],values[-1]/400000-1,min(values/np.maximum.accumulate(values)-1),q,cash,cnt])
outpeer=[]
for code in ['data','300498','000876']:transfer(code)
p17=frame(outpeer,'标的 起始 方案 期末 收益 回撤 股数 现金 交易')
p17.标的=p17.标的.map({'data':'牧原','300498':'温氏','000876':'新希望'})
p17.to_csv('迁移.csv',index=False)
print(p17.pivot(index=['标的','起始'],columns='方案',values='收益').round(4))
# Counterfactual combinatorial portfolio, each mask authorizes 8 of the 14 trials.
comb=list(combinations(range(len(rs)),nn))
mask=np.zeros((len(comb),len(rs)),bool)
for i,t in enumerate(comb):mask[i,list(t)]=True
chosen=np.flatnonzero((mask==sel).all(1))[0]
def enumerate_accounts():
 cash=np.full(len(mask),400000.);q=np.zeros(len(mask),int);high=cash.copy();draw=np.zeros(len(mask))
 base=lvls['QDB'];previous=100;ex=-1
 trades0=trades.query("区间=='分钟' and 模型=='QDB' and 成本==1").set_index('成交日').动作.to_dict()
 for t in range(a,z+1):
  p=op[t];cash+=q*div[t];q=np.rint(q*split[t]).astype(int)
  if base[t]==30 and base[t-1]==0:ex+=1
  lvl=base[t] if base[t] in (100,0) else np.where(mask[:,ex],base[t],0)
  delta=0
  if base[t]<100 and base[t]!=previous:
   goal=((cash+q*p)*lvl/100/(100*p)).astype(int)*100
   delta=np.where(lvl==0,-q,np.trunc((goal-q)/100).astype(int)*100)
  elif base[t]==100:
   act=trades0.get(D[t])
   if previous<100 or t==a or act=='接回':
    delta=(cash/(p*100)).astype(int)*100
    delta-=100*((delta>0)&(delta*p+np.maximum(5,delta*p*.00025)+delta*p*.0002>cash))
   elif act=='减半':delta=-np.maximum(0,(q-((cash+q*p)*.5/(100*p)).astype(int)*100)//100)*100
  if np.any(delta):
   delta=np.asarray(delta)
   delta=np.where(((delta<0)&(p<=round(ref[t]*.9,2)))|((delta>0)&(p>=round(ref[t]*1.1,2))),0,delta)
   v=abs(delta)*p;cash-=delta*p+np.where(delta==0,0,np.maximum(5,v*.00025)+v*.0002+np.where(delta<0,v*(.001 if D[t]<'2023-08-28' else .0005),0));q+=delta
  previous=base[t]
  eq=cash+q*cl[t];high=np.maximum(high,eq);draw=np.minimum(draw,eq/high-1)
  assert abs(eq[chosen]-paths['分钟','QDBM'].权益.iloc[t-a])<.01 and cash.min()>=-.01
 return eq,q,draw
eq,qty,draw=enumerate_accounts()
print('rank',chosen,(eq>=eq[chosen]-.001).sum(),(draw>=draw[chosen]-1e-10).sum(),np.median(eq))
pd.DataFrame(dict(序号组合=[' '.join(str(i+1) for i in t) for t in comb],双涨组合=np.arange(len(mask))==chosen,等权价格变动=vals,期末=eq,实股=qty,回撤=draw)).to_csv('随机对照.csv',index=False)
for it in [0,1000,2000,chosen,len(mask)-1]:
 ok=np.zeros(n,bool);ok[eidx]=mask[it];lvls['验证']=variant(lvls['QDB'],'M',ok)
 simulate('检查','验证',a,z,orders,1)
 assert abs(summary[-1][3]-eq[it])<.01 and summary[-1][7]==qty[it]
# Delayed confirmation, exploratory. Permit retest for five closes after first signal.
lv=lvls['QDB'].copy();rr=[]
for t in eidx:
 j=t+1
 while j<n and lv[j] not in (0,100):j+=1
 matches=[i for i in range(t,min(j-1,t+6)) if R[i] and C.iloc[i]>ma5.iloc[i]]
 k=matches[0]+1 if matches else j
 lv[t+1:k]=0
 rr.append([D[t],D[j],D[k] if matches else '',len(matches)])
lvls['延迟']=lv;simulate('诊断','延迟',a,z,orders,1)
frame(rr,'初始信号 事件结束 延迟入场 确认数').to_csv('回踩.csv',index=False)
pd.DataFrame([summary[-1]],columns=acc.columns).to_csv('延迟诊断.csv',index=False)
print(summary[-1])

````
