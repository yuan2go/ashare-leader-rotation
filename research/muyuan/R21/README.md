# R21 · 冲击猪周期与波动

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

比较冲击保留、周期和分钟波动，增加更强的日线波动基准检验信息重复。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001) · [evidence.tar.xz.002](evidence.tar.xz.002) · [evidence.tar.xz.003](evidence.tar.xz.003) · [evidence.tar.xz.004](evidence.tar.xz.004)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究结论 · 26行 × 8列

```text

牧原股份    /    R21     量价冲击、猪周期与未来十日交易空间

没有因子通过全部条件。分钟波动改善简单日线基准，但未胜过加入5日波动与日振幅的基准。

正增量代表误差下降。预测改善不代表交易收益。训练仅使用各测试年前已退出的完整样本。

预设12项检验    /    牧原滚动预测与20股迁移

因子 | 样本 | 增量 | 正年 | 跨股正 | 中位增量 | Holm | 通过

冲击持续 | 943 | -0.0182680051484938 | 1 | 4 | -0.0081542515484042 | 0.1299740051989602 | 否

涨幅保留 | 943 | -0.0036331462927241 | 1 | 5 | -0.0070151226937898 | 1 | 否

冲击不对称 | 943 | 0.000675750221401 | 2 | 4 | -0.0019049076163908 | 1 | 否

下跌修复 | 943 | -0.0218053277815957 | 1 | 6 | -0.0034021024777403 | 0.710257948410318 | 否

期限结构 | 939 | -0.0430378905810677 | 0 | 5 | -0.0197304506375854 | 0.9952009598080384 | 否

猪跌股稳 | 921 | -0.0375722805660037 | 1 | 5 | -0.0049848532668538 | 0.0287942411517696 | 否

饲料毛差 | 939 | -0.0048537113740525 | 2 | 6 | -0.002801138670103 | 1 | 否

猪粮比 | 940 | -0.0180921112429639 | 0 | 2 | -0.0045851685983131 | 0.1099780043991201 | 否

波动收缩 | 943 | 0.0232516054002722 | 3 | 16 | 0.0152377633511549 | 1 | 否

波动不对称 | 943 | -0.0006479347536141 | 2 | 8 | -0.0034200809402243 | 1 | 否

分钟波动 | 943 | 0.0181507187946183 | 4 | 18 | 0.0244540735149197 | 0.4427114577084583 | 否

先触三点 | 943 | -0.0091133364286717 | 1 | 12 | 0.0021377550665008 | 1 | 否

三次关注日期    /    相对次开，未来10个收盘价的最大浮盈与浮亏

日期 | 基准上涨 | 预测上涨 | 上涨 | 基准下跌 | 预测下跌 | 下跌

2026-09-04 | 0.0425780129672375 | 0.0388793740003238 | 0.0015967153284668 | 0.0434851479766123 | 0.0393371751216354 | 0.0629562043795622

2026-10-29 | 0.0468786677221406 | 0.0488066508976833 | 0.0928466438020576 | 0.0426966461775905 | 0.0448588528564643 | 0.0102890739833415

2026-11-16 | 0.0376087061034049 | 0.0346192461980715 | 0 | 0.0383035789322923 | 0.0349509406647321 | 0.0819743422483149

主检验7用期货饲料毛差代理。主检验12为收盘先触，分钟重训见反证。方法页附冻结规则。

```

### 方法 · 15行 × 1列

```text

牧原股份 R21 | 因子是否带来额外预测信息

结论    12项没有一项满足升格条件。五日分钟波动在简单日线基础上改善十日上下空间合并均方误差1.82%，主要来自上侧。更强日线加入5日波动和5日平均日振幅后，分钟波动增量为负0.48%。不据此改变QDBM、QDBV交易。价格冲击量只衡量成交行为，无法辨认机构。

窗口    牧原日线2016-12-09至2026-12-10，2429个交易日，预热数据始于2015。五分钟自2020-09-01共73008根。训练只用此前已退出样本。按2023至2026自然年滚动，牧原最晚信号2026-11-25。期限结构和饲料毛差的源截止2026-11-18。其他20股按相同规则逐股重训，分钟截止2026-08-06，最晚信号7月22日。观察其他股票的迁移性，未联合训练，固定股票与同一市场导致样本不独立。

目标    信号收盘后次开为起点，上涨与下跌分别为随后10个交易日收盘相对次开最大浮盈和最大浮亏，最低记0，两者相加为振幅。端点收益采用第11日开盘。日高、日低另按10日日线盘中极值算。先触以相对次开±3%为界，收盘版和五分钟末价版都保留未触。五分钟末价不等于逐笔，不能证明限价成交。不计费用。涨跌空间为事后标签，无法同时兑现。

判读    主检验增量为1−模型损失合计/基准损失合计，正数为误差下降。回归用平方误差，上下合并为两项相加，分类用三类概率与独热标签的平方误差之和。单项改善仅相对训练均值或历史频率。置信区间为未校正的60日循环块近似区间，按原损失均值缩放，校正p看Holm。正年为滚动增量为正的年份。跨股正为20股中改善家数。状态按当时价格、均线判定，切片不再选参。历史反复使用，不能视为独立盲测。

价格冲击    过去20日同槽成交量中位数为分母，前42根取最大倍数且至少2倍，排除平盘。01有符号净变化用冲击开至随后第6根收盘，包含当根；02保留率用冲击开到当天收盘的收益除以冲击收益；04无恢复记7。按有事件日取五日均值，完全没有事件记0。半小时为六个交易时段，可能跨午休。冲击表只统计滚动评价期内单日事件，三日从次开至第三日收盘，日终保留冲击至少一半为保留组，非事前交易。

猪周期    LH合约同一对远近月按当日和20日前比较，远月较近月晚4或6个月。F7沿用历史代理，远月生猪减2.7倍的玉米65%和豆粕25%加权报价，除1000后作20日变化。未计仔猪、人工和其余成本，不能解释为真实养殖利润。现货周度猪价及猪粮比取观察日、发布日均早于信号的最近已知记录，超过35天停用。F6要求20日窗口都有可用值。其负增量通过校正仅说明该预测模型变差，不能事后反向做多。

核验    先触表用收盘训练的同一模型打分两个标签。反证、分钟判定表另用五分钟先触标签重训，若训练时某类未出现，为该类补零概率。强日线添加5日收盘收益标准差和5日均值log(高/低)。反证与同步截止、关注日期、状态分组和错位是补充描述，不能推翻主检验。十年表按信号日期归年，最后年度不完整。个股历史停牌只计有效交易日。

数据    牧原及同行分钟沿用前轮快照，详见data_notes.md。其他20股用neigezhu/china-a-share-1min-ohlcv固定版本ba589a11534825044fe5a6b84838f50ba8d8d188聚合，核对48根与日开收。日线来自前轮留档和CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399。生猪、玉米、豆粕来自新浪逐合约日线，现货来源逐条列在weekly.csv。行情可能存在修订与幸存偏差。数据快照未使用上传工作簿之后的新增行情。

复跑    Python 3.12安装requirements.txt，解压后bash repeat.sh，再python report21.py。verify21保存参考结果。micro21.csv.gz含21只股票已聚合的分钟输入，离线复跑不需要原始分钟库。prep21.py仅用于选做重建，额外依赖DuckDB和../r18/raw/的20股原始分钟。附件工作簿哈希与R20归档相同。所有模型仅做预测，不改交易引擎。

R21 历史探索，不使用结果选参。主资产牧原，附加20股固定迁移。日线2016-12-09至2026-12-10，分钟牧原2020-09-01起、其他2020-09-01至2026-08-06，期货按源覆盖。2023-26逐年滚动训练，严格过滤退出日在测试年前的训练行，至少180条。所有预测时点为收盘，次开为基准。10日收益为次开至第11日开，空间为期内10个收盘相对次开的最大上涨和最大亏损（均非负），振幅为两者之和，方向差为上减下。先触达按收盘±3%，未触为第三类。5分钟触达另诊断，避免跨源高低误差。

01-04 当日取前42根内同槽量比最高的五分钟（过去20日中位，至少2倍），按5日滚动聚合。01有符号冲击的30分钟后净变动（相对冲击开盘）均值；02上涨冲击至收盘保留率（冲击开至收盘对冲击涨幅，截于正负3）；03 五日阳/阴单位成交额绝对对数收益比取log；04阴线冲击修复一半的速度（随后6根收盘，未恢复记7根，取负）。无事件记0，另给事件条件统计。大额按开收均价乘量。仅用结束后信息。

05 生猪固定远近月价差比例20日变化。06 最近20个交易日猪价4期下降且股票20日不跌的比例。07 养殖利润速度以既有同月期货饲料毛差20日变化代理，不等同净利润。08 现货猪粮比4期变化。期货滞后一交易日，现货严格晚于发布且观察距今不超35天。01至08预测收益，09 过往20日相对5日分钟日均平方和开方对数比预测未来振幅，10近5日上下行平方差占比预测方向差。11 五日分钟波动预测上下空间，合并平方误差，12同一波动和不对称度预测先触达三类。

12项均以在日线基准（5、60日收益和20日波动）上新增变量后的配对损失降幅为准，年度重训训练分位标准化，Ridge alpha10，三分类Logistic C=1，Brier总和。损失差60日循环块5000次双侧，12项Holm，正改善、校正p<.05、3年改善、20股至少12股改善才保留，猪周期另要求养殖5股至少3股改善，其余行业视负对照。09至12同时作分钟波动单因子对照历史均值（附加），不改变主判断。按过去收盘与20/60均线多空排列划升降，其余按60日区间中点分高低震荡，只作切片。未使用测试集选股或调整阈值。

主检验后反证。A 把日线基准补齐5日收盘标准差、5日均值日高低对数差，问F11是否仍增加信息。B 用5分钟收盘首次越过±3%的标签重新训练并与同标签日线基准比较。C F11预测10日实际日高低空间。D 牧原10日收盘空间的±3%任一触及，以及单侧触及，年滚动逻辑回归，评分Brier。A/B/C跨20股复算，D仅牧原。另查分年和间隔10日结果，不替换主检验。历史十年按实际每日记录描述，无分钟段不补造。只作探索。

```

### 空间图 · 1行 × 1列

```text

```

### 主检验 · 13行 × 16列

```text

编号 | 因子 | 样本 | 截止 | 单项改善 | 增量 | 下界 | 上界 | p | 正年 | 跨股正 | 中位增量 | 养殖正 | 养殖中位 | Holm | 通过

1 | 冲击持续 | 943 | 2026-11-25 | -0.0188708680032205 | -0.0182680051484938 | -0.031533983582189 | -0.0033192262241944 | 0.012997400519896 | 1 | 4 | -0.0081542515484042 | 1 | -0.008670122262963 | 0.1299740051989602 | False

2 | 涨幅保留 | 943 | 2026-11-25 | -0.0073897685631829 | -0.0036331462927241 | -0.0210386220307959 | 0.0132743466690557 | 0.6700659868026395 | 1 | 5 | -0.0070151226937898 | 1 | -0.0171363764714862 | 1 | False

```

### 空间 · 6行 × 13列

```text

分位组 | 样本 | 上涨 | 下跌 | 日高 | 日低 | 期末收益 | 先涨 | 先跌 | 未触 | 分钟先涨 | 分钟先跌 | 分钟未触

1 | 381 | 0.0327350011454643 | 0.0274990010094235 | 0.0438828672826429 | 0.0366849915224395 | 0.0040451424999897 | 0.4304461942257218 | 0.3280839895013123 | 0.2414698162729658 | 0.4488188976377952 | 0.4383202099737532 | 0.1128608923884514

2 | 224 | 0.03313286462243 | 0.0373336149888154 | 0.0447768151438976 | 0.0473531526300528 | -0.0048974739313702 | 0.3794642857142857 | 0.4598214285714285 | 0.1607142857142857 | 0.375 | 0.5625 | 0.0625

```

### 上下分解 · 43行 × 8列

```text

股票 | 目标 | 样本 | IC | 基准RMSE | 新RMSE | 单项RMSE | 误差改善

牧原股份 | 上涨 | 943 | 0.1166840802517468 | 0.0440474760973777 | 0.0434005714555671 | 0.0429628813013951 | 0.0291573686408774

牧原股份 | 下跌 | 943 | 0.0726706436171446 | 0.0351622317061871 | 0.0351467806539286 | 0.0350243965850161 | 0.0008786505715941

```

### 先触 · 7行 × 6列

```text

标签 | 模型 | 数量 | 三类准确率 | 触达方向准确率 | Brier

收盘 | 主模型 | 943 | 0.3722163308589608 | 0.453024453024453 | 0.6581195703306671

五分钟收盘 | 主模型 | 943 | 0.4665959703075291 | 0.5022779043280182 | 0.5780811007777195

```

### 反证 · 67行 × 8列

```text

名称 | 行业 | 目标 | 样本 | 日线损失 | 新损失 | 改善 | 正错位

牧原股份 | 牧原 | 强日线 | 943 | 0.0031073814771367 | 0.0031223294753549 | -0.0048104805696265 | 1

牧原股份 | 牧原 | 分钟先触 | 943 | 0.5751226665038065 | 0.5759219848506294 | -0.0013898223689947 | 3

```

### 反证年度 · 25行 × 3列

```text

目标 | 年 | 改善

强日线 | 2023 | 0.0023064742119709

强日线 | 2024 | -0.0177721108029336

```

### 冲击 · 7行 × 11列

```text

方向 | 分类 | 样本 | 半小时同向 | 收盘同向 | 三日同向 | 三日均值 | 十日均值 | 十日上涨率 | 上涨空间 | 下跌空间

阳 | 全部 | 431 | 0.5986078886310905 | 0.5359628770301624 | 0.4501160092807424 | 0.0019947759377032 | 0.0022516127065936 | 0.4872389791183295 | 0.0376129621340436 | 0.0331633761990198

阳 | 保留 | 188 | 0.824468085106383 | 1 | 0.4042553191489361 | 0.0013284231694726 | 0.0024242775792431 | 0.4893617021276595 | 0.0369960523613689 | 0.0332877741765338

```

### 冲击明细 · 783行 × 38列

```text

r5 | r60 | vol | F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 | F11 | F9 | F10 | 退出 | 收益 | 上涨 | 下跌 | 振幅 | 方向差 | 先触 | 分钟先触 | 状态 | vr | shock | r30 | day | half | slot | 三日 | 日高 | 日低 | 日期 | 时刻 | 同向30分 | 同向收盘 | 同向三日 | 留半

-0.0212502578914793 | -0.1827734711455642 | 0.0160171005153543 | -0.0070957830367902 | 1.083333333333449 | 0.0710110172941658 | -7 | 0.1346447738361355 | 0.8 | -0.5736599999999985 | -0.1944792973651191 | 0.0128081060258586 | 0.1095283246185658 | -0.1316772182753404 | 2023-01-18 | 0.0426160337552743 | 0.0548523206751057 | 0 | 0.0548523206751057 | 0.0548523206751057 | 1 | 1 | 降 | 3.407377922375784 | -0.0114822546972859 | -0.0204592901878913 | -0.0096033402922756 | 7 | 2 | 0.0018987341772154 | 0.0603375527426162 | 0.0116033755274259 | 2023-01-03 | 09:40 | True | True | False | True

-0.0326131267835303 | -0.1853759011328527 | 0.0157744432002316 | -0.0081280533462081 | -0.2499999999999112 | 0.0998156385058316 | -7 | 0.1612257403843891 | 0.75 | -0.5918600000000005 | -0.1944792973651191 | 0.0129296789670483 | 0.0913823569760801 | -0.1639529841482369 | 2023-01-19 | 0.0167539267015706 | 0.0471204188481675 | 0.0054450261780103 | 0.0525654450261778 | 0.0416753926701571 | 1 | 1 | 降 | 2.831914269701329 | 0.0008424599831509 | -0.0010530749789384 | -0.0004212299915753 | 1 | 22 | 0.0196858638743455 | 0.0525654450261781 | 0.0178010471204188 | 2023-01-04 | 11:20 | False | False | True | False

```

### 年份 · 49行 × 8列

```text

编号 | 因子 | 年 | 样本 | 开始 | 截止 | 增量 | 单项改善

1 | 冲击持续 | 2023 | 242 | 2023-01-03 | 2023-12-29 | -0.039221219143017 | -0.0461813413902263

1 | 冲击持续 | 2024 | 242 | 2024-01-02 | 2024-12-31 | 0.003551959715772 | 0.000647818757095

```

### 状态 · 49行 × 8列

```text

编号 | 因子 | 状态 | 样本 | 开始 | 截止 | 增量 | 单项改善

1 | 冲击持续 | 低震荡 | 199 | 2023-01-09 | 2026-10-30 | -0.0163451252646449 | -0.0205525629272682

1 | 冲击持续 | 升 | 263 | 2023-01-18 | 2026-11-24 | -0.0328193422698939 | -0.0275770216431012

```

### 跨股 · 253行 × 9列

```text

编号 | 因子 | 行业 | 名称 | 样本 | 开始 | 截止 | 增量 | 单项改善

1 | 冲击持续 | 养殖 | 大北农 | 859 | 2023-01-03 | 2026-07-22 | -0.008670122262963 | -0.0079994477783329

1 | 冲击持续 | 养殖 | 天康生物 | 859 | 2023-01-03 | 2026-07-22 | 0.0202659842410585 | 0.0089214253209233

```

### 同步截止 · 22行 × 4列

```text

名称 | 样本 | 相同截止改善 | 正年

上港集团 | 859 | -0.0294214389756375 | 2

中国神华 | 849 | 0.0528481189119731 | 3

```

### 错位 · 11行 × 3列

```text

起点 | 样本 | 错位改善

0 | 95 | 0.0129129019434844

1 | 95 | 0.0141304488253525

```

### 十年 · 12行 × 11列

```text

年 | 日线 | 分钟因子 | 期货 | 猪粮比 | 上涨 | 下跌 | 日高 | 日低 | 先涨 | 先跌

2016 | 16 | 0 | 0 | 0 | 0.0114691141240707 | 0.0436936807515604 | 0.0152911351308376 | 0.0502617400640127 | 0.125 | 0.75

2017 | 244 | 0 | 0 | 34 | 0.0697151303643588 | 0.0286147899246155 | 0.0842306855205611 | 0.0381878897812707 | 0.5737704918032787 | 0.3278688524590163

```

### 关注日期 · 4行 × 7列

```text

日期 | 基准上涨 | 预测上涨 | 上涨 | 基准下跌 | 预测下跌 | 下跌

2026-09-04 | 0.0425780129672375 | 0.0388793740003238 | 0.0015967153284668 | 0.0434851479766123 | 0.0393371751216354 | 0.0629562043795622

2026-10-29 | 0.0468786677221406 | 0.0488066508976833 | 0.0928466438020576 | 0.0426966461775905 | 0.0448588528564643 | 0.0102890739833415

```

### 猪周期 · 2902行 × 7列

```text

dt | 观察 | 发布 | 现货 | 猪粮比 | f1 | f2

2015-01-05

2015-01-06

```

### 牧原面板 · 2430行 × 31列

```text

date | r5 | r60 | vol | F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 | F11 | F9 | F10 | 退出 | 收益 | 上涨 | 下跌 | 振幅 | 方向差 | 先触 | 分钟先触 | 状态 | vr | shock | r30 | day | half | slot | 三日

2016-12-09 | 0.0161877782274382 | -0.0379310344827586 | 0.0081945001073912 |  |  |  |  |  |  |  |  |  |  |  | 2016-12-26 | -0.051792828685259 | 0 | 0.049800796812749 | 0.049800796812749 | -0.049800796812749 | -1 |  | 升 |  |  |  |  |  |  | -0.0254980079681275

2016-12-12 | -0.0052525252525252 | -0.0559815950920244 | 0.0084471581570989 |  |  |  |  |  |  |  |  |  |  |  | 2016-12-27 | -0.0444983818770224 | 0.0060679611650487 | 0.044093851132686 | 0.0501618122977347 | -0.0380258899676373 | -1 |  | 低震荡 |  |  |  |  |  |  | -0.0109223300970874

```

### 逐日21 · 11284行 × 47列

```text

日期 | 行业 | 名称 | 编号 | 因子 | 训练数 | 最晚退出 | 状态 | 分位 | 基准损失 | 模型损失 | 常数损失 | 单项损失 | 收益 | 基准收益 | 预测收益 | 单项收益 | 振幅 | 基准振幅 | 预测振幅 | 单项振幅 | 方向差 | 基准方向差 | 预测方向差 | 单项方向差 | 上涨 | 基准上涨 | 预测上涨 | 单项上涨 | 下跌 | 基准下跌 | 预测下跌 | 单项下跌 | 先跌 | 基准先跌 | 预测先跌 | 单项先跌 | 未触 | 基准未触 | 预测未触 | 单项未触 | 先涨 | 基准先涨 | 预测先涨 | 单项先涨 | 分钟先触 | 年

2023-01-03 | 牧原 | 牧原股份 | 1 | 冲击持续 | 532 | 2022-12-30 | 降 | 0.0300751879699248 | 0.0007691683133258 | 0.0004102126732785 | 0.0015499122925453 | 0.0009613464572783 | 0.0426160337552743 | 0.0148821499067068 | 0.0223623261125115 | 0.0116104462382091 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 2023

2023-01-04 | 牧原 | 牧原股份 | 1 | 冲击持续 | 532 | 2022-12-30 | 降 | 0.0244360902255639 | 6.433574062224632e-07 | 4.241401369582565e-05 | 0.0001824341436906 | 2.543306344902153e-05 | 0.0167539267015706 | 0.0159518310674829 | 0.0232665309192262 | 0.0117108062936265 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 2023

```

### 分钟判定 · 1887行 × 5列

```text

模型 | 日期 | 三类正确 | 触达 | 方向正确

日线 | 2023-01-03 | False | True | False

日线 | 2023-01-04 | False | True | False

```

## 来源与复核

原研究包 `Muyuan_R21.zip` SHA256 `efb78f00e2c2e2e7b6e9657b7e6e5ff20049be615fdd0728955805098f22d9b0`

原表 `Muyuan_R21.xlsx` SHA256 `6b81b4523d6c4afe4b16e2e22d9b5717c606bd861b2ec3d4314013e9afce70f2`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README21.txt

````text
牧原股份 R21 | 因子是否带来额外预测信息
结论    12项没有一项满足升格条件。五日分钟波动在简单日线基础上改善十日上下空间合并均方误差1.82%，主要来自上侧。更强日线加入5日波动和5日平均日振幅后，分钟波动增量为负0.48%。不据此改变QDBM、QDBV交易。价格冲击量只衡量成交行为，无法辨认机构。
窗口    牧原日线2016-12-09至2026-12-10，2429个交易日，预热数据始于2015。五分钟自2020-09-01共73008根。训练只用此前已退出样本。按2023至2026自然年滚动，牧原最晚信号2026-11-25。期限结构和饲料毛差的源截止2026-11-18。其他20股按相同规则逐股重训，分钟截止2026-08-06，最晚信号7月22日。观察其他股票的迁移性，未联合训练，固定股票与同一市场导致样本不独立。
目标    信号收盘后次开为起点，上涨与下跌分别为随后10个交易日收盘相对次开最大浮盈和最大浮亏，最低记0，两者相加为振幅。端点收益采用第11日开盘。日高、日低另按10日日线盘中极值算。先触以相对次开±3%为界，收盘版和五分钟末价版都保留未触。五分钟末价不等于逐笔，不能证明限价成交。不计费用。涨跌空间为事后标签，无法同时兑现。
判读    主检验增量为1−模型损失合计/基准损失合计，正数为误差下降。回归用平方误差，上下合并为两项相加，分类用三类概率与独热标签的平方误差之和。单项改善仅相对训练均值或历史频率。置信区间为未校正的60日循环块近似区间，按原损失均值缩放，校正p看Holm。正年为滚动增量为正的年份。跨股正为20股中改善家数。状态按当时价格、均线判定，切片不再选参。历史反复使用，不能视为独立盲测。
价格冲击    过去20日同槽成交量中位数为分母，前42根取最大倍数且至少2倍，排除平盘。01有符号净变化用冲击开至随后第6根收盘，包含当根；02保留率用冲击开到当天收盘的收益除以冲击收益；04无恢复记7。按有事件日取五日均值，完全没有事件记0。半小时为六个交易时段，可能跨午休。冲击表只统计滚动评价期内单日事件，三日从次开至第三日收盘，日终保留冲击至少一半为保留组，非事前交易。
猪周期    LH合约同一对远近月按当日和20日前比较，远月较近月晚4或6个月。F7沿用历史代理，远月生猪减2.7倍的玉米65%和豆粕25%加权报价，除1000后作20日变化。未计仔猪、人工和其余成本，不能解释为真实养殖利润。现货周度猪价及猪粮比取观察日、发布日均早于信号的最近已知记录，超过35天停用。F6要求20日窗口都有可用值。其负增量通过校正仅说明该预测模型变差，不能事后反向做多。
核验    先触表用收盘训练的同一模型打分两个标签。反证、分钟判定表另用五分钟先触标签重训，若训练时某类未出现，为该类补零概率。强日线添加5日收盘收益标准差和5日均值log(高/低)。反证与同步截止、关注日期、状态分组和错位是补充描述，不能推翻主检验。十年表按信号日期归年，最后年度不完整。个股历史停牌只计有效交易日。
数据    牧原及同行分钟沿用前轮快照，详见data_notes.md。其他20股用neigezhu/china-a-share-1min-ohlcv固定版本ba589a11534825044fe5a6b84838f50ba8d8d188聚合，核对48根与日开收。日线来自前轮留档和CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399。生猪、玉米、豆粕来自新浪逐合约日线，现货来源逐条列在weekly.csv。行情可能存在修订与幸存偏差。数据快照未使用上传工作簿之后的新增行情。
复跑    Python 3.12安装requirements.txt，解压后bash repeat.sh，再python report21.py。verify21保存参考结果。micro21.csv.gz含21只股票已聚合的分钟输入，离线复跑不需要原始分钟库。prep21.py仅用于选做重建，额外依赖DuckDB和../r18/raw/的20股原始分钟。附件工作簿哈希与R20归档相同。所有模型仅做预测，不改交易引擎。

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

### extra21.txt

````text
主检验后反证。A 把日线基准补齐5日收盘标准差、5日均值日高低对数差，问F11是否仍增加信息。B 用5分钟收盘首次越过±3%的标签重新训练并与同标签日线基准比较。C F11预测10日实际日高低空间。D 牧原10日收盘空间的±3%任一触及，以及单侧触及，年滚动逻辑回归，评分Brier。A/B/C跨20股复算，D仅牧原。另查分年和间隔10日结果，不替换主检验。历史十年按实际每日记录描述，无分钟段不补造。只作探索。

````

### protocol21.txt

````text
R21 历史探索，不使用结果选参。主资产牧原，附加20股固定迁移。日线2016-12-09至2026-12-10，分钟牧原2020-09-01起、其他2020-09-01至2026-08-06，期货按源覆盖。2023-26逐年滚动训练，严格过滤退出日在测试年前的训练行，至少180条。所有预测时点为收盘，次开为基准。10日收益为次开至第11日开，空间为期内10个收盘相对次开的最大上涨和最大亏损（均非负），振幅为两者之和，方向差为上减下。先触达按收盘±3%，未触为第三类。5分钟触达另诊断，避免跨源高低误差。
01-04 当日取前42根内同槽量比最高的五分钟（过去20日中位，至少2倍），按5日滚动聚合。01有符号冲击的30分钟后净变动（相对冲击开盘）均值；02上涨冲击至收盘保留率（冲击开至收盘对冲击涨幅，截于正负3）；03 五日阳/阴单位成交额绝对对数收益比取log；04阴线冲击修复一半的速度（随后6根收盘，未恢复记7根，取负）。无事件记0，另给事件条件统计。大额按开收均价乘量。仅用结束后信息。
05 生猪固定远近月价差比例20日变化。06 最近20个交易日猪价4期下降且股票20日不跌的比例。07 养殖利润速度以既有同月期货饲料毛差20日变化代理，不等同净利润。08 现货猪粮比4期变化。期货滞后一交易日，现货严格晚于发布且观察距今不超35天。01至08预测收益，09 过往20日相对5日分钟日均平方和开方对数比预测未来振幅，10近5日上下行平方差占比预测方向差。11 五日分钟波动预测上下空间，合并平方误差，12同一波动和不对称度预测先触达三类。
12项均以在日线基准（5、60日收益和20日波动）上新增变量后的配对损失降幅为准，年度重训训练分位标准化，Ridge alpha10，三分类Logistic C=1，Brier总和。损失差60日循环块5000次双侧，12项Holm，正改善、校正p<.05、3年改善、20股至少12股改善才保留，猪周期另要求养殖5股至少3股改善，其余行业视负对照。09至12同时作分钟波动单因子对照历史均值（附加），不改变主判断。按过去收盘与20/60均线多空排列划升降，其余按60日区间中点分高低震荡，只作切片。未使用测试集选股或调整阈值。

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

### evaluate.py

````python
import pandas as pd,numpy as np
from scipy.stats import spearmanr
rng=np.random.default_rng(2100)
a=pd.read_csv('全部预测.csv.gz');assert (a.最晚退出<a.日期).all() and a.名称.nunique()==21
a['年']=a.日期.str[:4];m=a[a.行业=='牧原'];m.to_csv('逐日21.csv',index=False)
def save(rows,title,heads):
 d=pd.DataFrame(rows,columns=heads.split());d.to_csv(title+'.csv',index=False);return d
def score(g):return 1-g.模型损失.sum()/g.基准损失.sum()
def solo(g):return 1-g.单项损失.sum()/g.常数损失.sum()
def test(g):
 v=(g.基准损失-g.模型损失).values/g.基准损失.mean();n=len(v)
 s=np.r_[0,np.tile(v-v.mean(),2)].cumsum();j=rng.integers(n,size=(5000,(n+59)//60));ends=j+60;ends[:,-1]=j[:,-1]+(n-1)%60+1
 r=(s[ends]-s[j]).sum(1)/n
 return [*np.quantile(v.mean()+r,[.025,.975]),(1+(abs(r)>=abs(v.mean())).sum())/5001]
def holm(t):
 t=t.sort_values('p');t['Holm']=(t.p*np.arange(len(t),0,-1)).cummax().clip(upper=1);return t.sort_values('编号')
for label,keys in [('跨股',['编号','因子','行业','名称']),('年份',['编号','因子','年']),('状态',['编号','因子','状态'])]:
 rows=[]
 for k,g in (a if label=='跨股' else m).groupby(keys):
  rows.append([*k,len(g),g.日期.min(),g.日期.max(),score(g),solo(g)])
 df=save(rows,label,' '.join(keys)+' 样本 开始 截止 增量 单项改善')
 if label=='跨股':cross=df[df.行业!='牧原']
rows=[]
for (i,name),g in m.groupby(['编号','因子']):
 h=cross[cross.编号==i];pig=h[h.行业=='养殖']
 rows.append([i,name,len(g),g.日期.max(),solo(g),score(g),*test(g),sum(score(s)>0 for y,s in g.groupby('年')),(h.增量>0).sum(),h.增量.median(),(pig.增量>0).sum(),pig.增量.median()])
r=holm(pd.DataFrame(rows,columns='编号 因子 样本 截止 单项改善 增量 下界 上界 p 正年 跨股正 中位增量 养殖正 养殖中位'.split()))
r['通过']=(r.Holm<.05)&(r.增量>0)&(r.正年>=3)&(r.跨股正>=12)&(~r.编号.between(5,8)|(r.养殖正>=3))
print(r.round(4).to_string(index=False));r.to_csv('主检验.csv',index=False)
b=pd.read_csv('牧原面板.csv',index_col=0)
d=pd.read_csv('data.csv',index_col=0).loc[:'2026-12-10']
for k,price,sgn in [('日高',d.high,1),('日低',d.low,-1)]:
 y=(price*d.factor).rolling(10);v=y.max() if sgn==1 else y.min()
 b[k]=(sgn*(v.shift(-10)/(d.open*d.factor).shift(-1)-1)).clip(lower=0)
b=b.loc['2023':].dropna(subset=['退出'])
z=m[m.编号==11].set_index('日期').join(b[['日高','日低','收益','先触','分钟先触']],rsuffix='_实')
t=m[m.编号==12].set_index('日期')
z['先触']=t.先涨-t.先跌;z['分钟先触']=t.分钟先触
groups=[]
for num,g in z.groupby(np.minimum((z.分位*5).astype(int),4)):
 groups.append([num+1,len(g),g.上涨.mean(),g.下跌.mean(),g.日高.mean(),g.日低.mean(),g.收益_实.mean(),*(g.先触.eq(j).mean() for j in [1,-1,0]),*(g.分钟先触.eq(j).mean() for j in [1,-1,0])])
print(save(groups,'空间','分位组 样本 上涨 下跌 日高 日低 期末收益 先涨 先跌 未触 分钟先涨 分钟先跌 分钟未触').round(4).to_string(index=False))
rows=[]
for name,g in [('牧原',z),('跨股',a[(a.编号==11)&(a.行业!='牧原')])]:
 for side in ['上涨','下跌']:
  for k,v in g.groupby('名称'):
   loss=[np.mean((v[side]-v[model+side])**2) for model in ['基准','预测','单项']]
   rows.append([k,side,len(v),spearmanr(v.分位,v[side]).statistic,*np.sqrt(loss),1-loss[1]/loss[0]])
print(save(rows,'上下分解','股票 目标 样本 IC 基准RMSE 新RMSE 单项RMSE 误差改善').head(2))
rows=[]
for tag,k in [('主模型','预测'),('日线','基准'),('单项','单项')]:
 v=t[[k+s for s in ['先跌','未触','先涨']]].values
 for label,y in [('收盘',t.先涨-t.先跌),('五分钟收盘',t.分钟先触)]:
  rows.append([label,tag,len(y),np.mean(v.argmax(1)-1==y),np.mean(np.sign(v[:,2]-v[:,0])[y!=0]==y[y!=0]),np.mean(((v-np.eye(3)[y.astype(int)+1])**2).sum(1))])
print(save(rows,'先触','标签 模型 数量 三类准确率 触达方向准确率 Brier'))
u=b.loc[(b.vr>=2)&b.shock.ne(0)].copy()
u['日期']=u.index;u['时刻']=u.slot.map(lambda j:str(pd.Timestamp('2000-01-01 09:30')+pd.Timedelta(minutes=5*j+90*(j>24)))[11:16])
u['同向30分']=u.shock*u.r30>0;u['同向收盘']=u.shock*u.day>0;u['同向三日']=u.shock*u.三日>0
u['留半']=u.day/u.shock>=.5
u.to_csv('冲击明细.csv',index=False)
rows=[]
for side,cond in [('阳',u.shock>0),('阴',u.shock<0)]:
 for k,q in [('全部',cond),('保留',cond&u.留半),('未保留',cond&~u.留半)]:
  g=u[q];rows.append([side,k,len(g),g.同向30分.mean(),g.同向收盘.mean(),g.同向三日.mean(),g.三日.mean(),g.收益.mean(),(g.收益>0).mean(),g.上涨.mean(),g.下跌.mean()])
print(save(rows,'冲击','方向 分类 样本 半小时同向 收盘同向 三日同向 三日均值 十日均值 十日上涨率 上涨空间 下跌空间').round(4).to_string(index=False))

````

### inspect21.py

````python
import pandas as pd,numpy as np
t=pd.read_csv('逐日21.csv')
s=t[(t.编号==11)&t.日期.isin(['2026-09-04','2026-10-29','2026-11-16'])][['日期','基准上涨','预测上涨','上涨','基准下跌','预测下跌','下跌']].copy()
print(s.to_string(index=False));s.to_csv('关注日期.csv',index=False)
a=pd.read_csv('反证.csv').iloc[6:];print(a.groupby('目标').改善.agg(['median',lambda x:sum(x>0)]));m=pd.read_csv('分钟判定.csv');print(m.groupby('模型').三类正确.mean(),m[m.触达].groupby('模型').方向正确.mean())
print(pd.read_csv('上下分解.csv').iloc[2:].groupby('目标').误差改善.agg(['median',lambda x:sum(x>0)]))
x=pd.read_csv('牧原面板.csv',index_col=0)
print(x.shape, x.F11.count(),x.F6.count(),x.F7.count(),x.F8.count())
g=t[t.编号==11];print([round(1-g.模型损失.iloc[i::10].sum()/g.基准损失.iloc[i::10].sum(),3) for i in range(10)])
assert len(t.groupby('编号'))==12 and t.最晚退出.lt(t.日期).all()
assert len(pd.read_csv('跨股.csv'))==252

````

### more21.py

````python
from pathlib import Path
exec(Path('run21.py').read_text().split('allr=pd.concat')[0])
from scipy.stats import spearmanr
out=[];years=[];check=[]
for code,name,sector in ls:
 x=features(code)
 d=d0.rename(columns={'high':'h','low':'l'}) if code=='002714' else assets[assets.code==code].set_index('dt').sort_index().loc[:'2026-08-06']
 c=d.c*d.f;o=d.o*d.f
 x['短波']=c.pct_change().rolling(5).std();x['日幅']=np.log(d.h/d.l).rolling(5).mean()
 x['日高']=((d.h*d.f).rolling(10).max().shift(-10)/o.shift(-1)-1).clip(lower=0)
 x['日低']=(1-(d.l*d.f).rolling(10).min().shift(-10)/o.shift(-1)).clip(lower=0)
 if code=='002714':
  rows=[]
  for yy,q in x.groupby(x.index.str[:4]):
   z=q[q.退出.notna()]
   rows.append([yy,len(q),q.F11.count(),q.F5.count(),q.F8.count(),z.上涨.mean(),z.下跌.mean(),z.日高.mean(),z.日低.mean(),z.先触.eq(1).mean(),z.先触.eq(-1).mean()])
  save(pd.DataFrame(rows,columns='年 日线 分钟因子 期货 猪粮比 上涨 下跌 日高 日低 先涨 先跌'.split()),'十年')
  for k in ['上涨','下跌','振幅']:
   x['触'+k]=(x[k]>=.03).astype(int)
  x['触振幅']=(x[['上涨','下跌']].max(axis=1)>=.03).astype(int)
 x=x.loc['2020-09-01':].dropna(subset=['退出','F11','F10','分钟先触'])
 for tag,lab in [('强日线',['上涨','下跌']),('分钟先触',['分钟先触']),('日内极值',['日高','日低'])]+([('曾涨3',['触上涨']),('曾跌3',['触下跌']),('任一3',['触振幅'])] if code=='002714' else []):
  cols=base+(['短波','日幅'] if tag=='强日线' else [])
  full=cols+['F11']+(['F10'] if tag=='分钟先触' else [])
  preds=[]
  for yr in range(2023,2027):
   tr=x[x.退出<str(yr)+'-01-01'];te=x[x.index.str.startswith(str(yr))]
   u=np.column_stack([pct(tr[j],tr[j]) for j in full]);v=np.column_stack([pct(tr[j],te[j]) for j in full])
   y=tr[lab].values;z=te[lab].values;clf=len(lab)==1
   if clf:y=y.ravel().astype(int);z=np.eye(3 if tag=='分钟先触' else 2)[z.ravel().astype(int)+int(tag=='分钟先触')]
   def pred(n):
    p=fit(u,v,y,slice(0,n),clf)
    if clf and p.shape[1]!=z.shape[1]:
     fullp=np.zeros_like(z);fullp[:,np.unique(y)+1]=p;p=fullp
    return ((p-z)**2).sum(1),p
   l1,p1=pred(len(cols));l2,p2=pred(len(full))
   if code=='002714':
    years.append([tag,yr,1-l2.sum()/l1.sum()])
    if tag=='分钟先触':
     for k,p in [('日线',p1),('分钟',p2)]:
      mask=z[:,1]==0;check.extend(zip([k]*len(z),te.index,p.argmax(1)==z.argmax(1),mask,(p[:,2]>p[:,0])==(z[:,2]>z[:,0])))
   preds.append(np.column_stack([l1,l2]))
  loss=np.vstack(preds);out.append([name,sector,tag,len(loss),*loss.mean(0),1-loss[:,1].sum()/loss[:,0].sum(),sum(loss[i::10,0].sum()>loss[i::10,1].sum() for i in range(10))])
save(pd.DataFrame(out,columns='名称 行业 目标 样本 日线损失 新损失 改善 正错位'.split()),'反证')
save(pd.DataFrame(years,columns='目标 年 改善'.split()),'反证年度')
save(pd.DataFrame(check,columns='模型 日期 三类正确 触达 方向正确'.split()),'分钟判定')

````

### prep21.py

````python
import pandas as pd,numpy as np,duckdb
out=[]
for code in ['002714']+[s[:6] for s in open('universe.csv')]:
 if code=='002714':a=pd.read_csv('bars.csv.gz');a['dt']=a.day.str[:10]
 else:
  a=duckdb.sql(f"""select timestamp,open,close,volume from read_parquet('../r18/raw/{code}') where timestamp>='2020-07-01' and timestamp<'2026-08-07' order by timestamp""").df()
  tm=a.timestamp.dt.ceil('5min');tm+=pd.to_timedelta((tm.dt.hour*60+tm.dt.minute).isin([570,780]).astype(int)*5,unit='min')
  a=a.groupby(tm).agg({'open':'first','close':'last','volume':'sum'}).round(2);a['dt']=a.index.strftime('%Y-%m-%d')
 assert a.groupby('dt').size().eq(48).all()
 if code=='002714':d=pd.read_csv('data.csv',index_col=0).rename(columns={'open':'o','close':'c','factor':'f'}).loc[:'2026-12-10']
 else:
  source=pd.read_csv('assets.csv.gz',dtype={'code':str});d=source[source.code==code].set_index('dt').sort_index().loc['2020-07-01':'2026-08-06']
 a=a[a.dt.isin(d.index)];g=a.groupby('dt')
 assert g.size().eq(48).all() and g.ngroups==len(d.loc[a.dt.iloc[0]:])
 assert (g.open.first().sub(d.o.loc[g.size().index]).abs()<.011).all() and (g.close.last().sub(d.c.loc[g.size().index]).abs()<.011).all()
 dt=g.size().index;shape=(-1,48);o,c,v=[a[k].to_numpy().reshape(shape) for k in ['open','close','volume']]
 r=np.log(c/o);amount=v*(c+o)/2
 med=pd.DataFrame(v).shift().rolling(20).median().values
 ratio=np.divide(v,med,out=np.zeros_like(o),where=med>0)
 j=ratio[:,:42].argmax(1);i=np.arange(len(j));q=ratio[i,j];start=o[i,j];last=c[i,j];z=last/start-1
 after=c[i[:,None],j[:,None]+np.arange(1,7)]
 half=np.where(after>=(start+last)[:,None]/2,np.arange(1,7),7).min(1)
 t=pd.DataFrame(dict(code=code,slot=j+1,vr=q,shock=z,r30=after[:,-1]/start-1,day=c[:,-1]/start-1,half=half,up=r.clip(min=0).sum(1),dn=(-r).clip(min=0).sum(1),buy=(amount*(r>0)).sum(1),sell=(amount*(r<0)).sum(1),pos=(r.clip(min=0)**2).sum(1),neg=(r.clip(max=0)**2).sum(1)),index=dt)
 adj=c*d.f.loc[dt].values[:,None];entry=o[:,0]*d.f.loc[dt].values
 seq=np.lib.stride_tricks.sliding_window_view(adj.ravel(),480)[::48]/entry[:-9,None]-1
 hit=np.abs(seq)>=.03;t['first5']=np.r_[np.where(hit.any(1),np.sign(seq[np.arange(len(seq)),hit.argmax(1)]),0),np.full(9,np.nan)]
 out.append(t)
pd.concat(out).to_csv('micro21.csv.gz')

````

### repeat.sh

````text
set -eu
export OPENBLAS_NUM_THREADS=1
python run21.py
python evaluate.py
python more21.py
python inspect21.py
python robustness.py
sha256sum -c verify21

````

### report21.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R21.xlsx')
def head(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=head('#173552',15);teal=head('#086B70')
pct=w.add_format({'num_format':'0.00%;[Red]-0.00%;0.00%'});num=w.add_format({'num_format':'0.0000'});fine=w.add_format({'num_format':'0.00000000'})
s=w.add_worksheet('研究结论');s.set_column(0,7,16);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,27);s.merge_range(i,0,i,7,t,f)
line(0,'牧原股份    /    R21     量价冲击、猪周期与未来十日交易空间',nav)
line(1,'没有因子通过全部条件。分钟波动改善简单日线基准，但未胜过加入5日波动与日振幅的基准。')
line(2,'正增量代表误差下降。预测改善不代表交易收益。训练仅使用各测试年前已退出的完整样本。')
line(4,'预设12项检验    /    牧原滚动预测与20股迁移',teal)
a=pd.read_csv('主检验.csv');c='因子 样本 增量 正年 跨股正 中位增量 Holm 通过'.split();s.write_row(5,0,c,teal)
for i,row in enumerate(a[c].values,6):
 s.set_row(i,21)
 for j,v in enumerate(row):s.write(i,j,('是' if v else '否') if j==7 else v,pct if j in (2,5) else num if j==6 else None)
line(19,'三次关注日期    /    相对次开，未来10个收盘价的最大浮盈与浮亏',teal)
a=pd.read_csv('关注日期.csv');s.write_row(20,0,a.columns.tolist(),teal)
for i,row in enumerate(a.values,21):
 for j,v in enumerate(row):s.write(i,j,v,pct if j else None)
line(25,'主检验7用期货饲料毛差代理。主检验12为收盘先触，分钟重训见反证。方法页附冻结规则。')
s.freeze_panes(3,1)
s=w.add_worksheet('方法');s.set_column(0,0,128);wrap=w.add_format({'text_wrap':True,'valign':'vcenter'})
for i,t in enumerate(sum([open(x).read().splitlines() for x in ['README21.txt','protocol21.txt','extra21.txt']],[])):
 s.set_row(i,135);s.write(i,0,t,wrap)
g=w.add_worksheet('空间图')
for name in '主检验 空间 上下分解 先触 反证 反证年度 冲击 冲击明细 年份 状态 跨股 同步截止 错位 十年 关注日期 猪周期 牧原面板 逐日21 分钟判定'.split():
 a=pd.read_csv(name+'.csv');s=w.add_worksheet(name);s.freeze_panes(1,2);s.write_row(0,0,a.columns.tolist(),teal);s.set_row(0,26);s.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  fm=pct if c in '增量 单项改善 下界 上界 中位增量 养殖中位 上涨 下跌 日高 日低 期末收益 先涨 先跌 未触 分钟先涨 分钟先跌 分钟未触 误差改善 三类准确率 触达方向准确率 改善 半小时同向 收盘同向 三日同向 三日均值 十日均值 十日上涨率 上涨空间 下跌空间 相同截止改善 错位改善 基准上涨 预测上涨 基准下跌 预测下跌 收益 振幅 三日 方向差'.split() and name!='逐日21' else fine if '损失' in c else num if a[c].dtype.kind=='f' else None
  s.set_column(j,j,17,fm);s.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
 if name=='空间':
  chart=w.add_chart({'type':'column'})
  for j,col in zip([2,3],['#127B79','#C8673C']):
   chart.add_series({'name':['空间',0,j],'categories':['空间',1,0,5,0],'values':['空间',1,j,5,j],'fill':{'color':col},'data_labels':{'value':True,'num_format':'0.00%'}})
  chart.set_title({'name':'按过去5日分钟波动分组的后10日收盘空间'});chart.set_y_axis({'num_format':'0%'});chart.set_x_axis({'name':'历史波动分位组，从低到高'});chart.set_size({'width':800,'height':420});chart.set_legend({'position':'bottom'});g.insert_chart('A1',chart)
w.close()

````

### robustness.py

````python
import pandas as pd,numpy as np
a=pd.read_csv('全部预测.csv.gz')
x=a[(a.编号==11)&(a.日期<='2026-07-22')].copy()
res=[]
for title,g in x.groupby('名称'):
 res.append([title,len(g),1-g.模型损失.mean()/g.基准损失.mean(),sum(h.模型损失.mean()<h.基准损失.mean() for _,h in g.groupby(g.日期.str[:4]))])
r=pd.DataFrame(res,columns='名称 样本 相同截止改善 正年'.split());print((r[r.名称!='牧原股份'].相同截止改善>0).sum());print(r[r.名称=='牧原股份'])
r.to_csv('同步截止.csv',index=False)
g=a[(a.编号==11)&(a.行业=='牧原')]
print(1-g.基准损失.mean()/g.常数损失.mean(),1-g.模型损失.mean()/g.常数损失.mean())
print(1-0.003107381477136719/g.基准损失.mean())
print(a[a.编号==11].groupby('名称').日期.max().unique())
pd.DataFrame([[i,len(g.iloc[i::10]),1-g.模型损失.iloc[i::10].sum()/g.基准损失.iloc[i::10].sum()] for i in range(10)],columns=['起点','样本','错位改善']).to_csv('错位.csv',index=False)

````

### run21.py

````python
import hashlib,numpy as np,pandas as pd
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
for file in ['lock21','microlock']:
 for line in open(file):
  h,p=line.split();assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
def read(s):return pd.read_csv(s+'.csv',index_col=0)
def save(df,name):df.to_csv(name+'.csv',index=False)
dates=read('shsz').index
w=pd.read_csv('weekly.csv').sort_values('observation')
def asof(t):
 s=w[(w.release<t)&(w.observation<t)]
 if len(s)<5:return [None]*4
 a=s.iloc[-1];b=s.iloc[-5]
 if (pd.Timestamp(t)-pd.Timestamp(a.observation)).days>35:return [None]*4
 return [a.observation,a.release,a.hog/b.hog-1,a.ratio/b.ratio-1]
macro=pd.DataFrame([asof(t) for t in dates],index=dates,columns=['观察','发布','现货','猪粮比'])
macro=macro.join(read('lh')[['f1','f2']].reindex(dates).shift())
macro.to_csv('猪周期.csv')
d0=read('data').rename(columns={'open':'o','close':'c','factor':'f'}).loc[:'2026-12-10']
assets=pd.read_csv('assets.csv.gz',dtype={'code':str});micro=pd.read_csv('micro21.csv.gz',dtype={'code':str})
def features(code):
 main=code=='002714'
 d=d0 if main else assets[assets.code==code].set_index('dt').sort_index().loc[:'2026-08-06']
 c=d.c*d.f;o=d.o*d.f;ix=c.index;u=micro[micro.code==code].set_index('dt').reindex(ix)
 a=u.vr.ge(2)&u.shock.ne(0);pos=a&(u.shock>0);neg=a&(u.shock<0)
 def evt(v,k):return v.where(k).rolling(5,min_periods=1).mean().fillna(0).where(u.vr.notna().rolling(25).sum()==25)
 x=pd.DataFrame(dict(r5=c.pct_change(5),r60=c.pct_change(60),vol=c.pct_change().rolling(20).std()))
 x['F1']=evt(u.r30,a);x['F2']=evt((u.day/u.shock).clip(-3,3),pos)
 h=u[['up','dn','buy','sell','pos','neg']].rolling(5).sum()
 x['F3']=np.log((h.up/h.buy)/(h.dn/h.sell));x['F4']=evt(-u.half,neg)
 m=macro.reindex(ix);x['F5']=m.f1
 x['F6']=((m.现货<0)&(c.pct_change(20)>=0)).astype(float).where(m.现货.notna()).rolling(20).mean()
 x['F7']=m.f2;x['F8']=m.猪粮比
 x['F11']=np.sqrt((h.pos+h.neg)/5)
 x['F9']=np.log(np.sqrt((u.pos+u.neg).rolling(20).mean())/x.F11)
 x['F10']=(h.pos-h.neg)/(h.pos+h.neg)
 x['退出']=ix.to_series().shift(-11)
 x['收益']=o.shift(-11)/o.shift(-1)-1
 z=pd.concat([c.shift(-i)/o.shift(-1)-1 for i in range(1,11)],axis=1)
 x['上涨']=z.max(axis=1,skipna=False).clip(lower=0);x['下跌']=(-z.min(axis=1,skipna=False)).clip(lower=0)
 x['振幅']=x.上涨+x.下跌;x['方向差']=x.上涨-x.下跌
 x['先触']=np.sign(z.where(z.abs()>=.03).bfill(axis=1).iloc[:,0].fillna(0)).where(x.退出.notna())
 x['分钟先触']=u.first5.shift(-1)
 ma=c.rolling(20).mean();slow=c.rolling(60).mean()
 x['状态']=np.select([(c>ma)&(ma>slow),(c<ma)&(ma<slow),c>=(c.rolling(60).max()+c.rolling(60).min())/2],['升','降','高震荡'],'低震荡')
 for k in ['vr','shock','r30','day','half','slot']:x[k]=u[k]
 x['三日']=c.shift(-3)/o.shift(-1)-1
 return x.loc['2016-12-09':].replace([np.inf,-np.inf],np.nan)
def pct(x,y):
 v=np.sort(x);return (np.searchsorted(v,y,'left')+np.searchsorted(v,y,'right'))/(2*len(v))
def fit(u,v,y,key,clf):
 model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=500) if clf else Ridge(alpha=10))
 model.fit(u[:,key],y)
 return model.predict_proba(v[:,key]) if clf else model.predict(v[:,key])
base=['r5','r60','vol'];sigs='冲击持续 涨幅保留 冲击不对称 下跌修复 期限结构 猪跌股稳 饲料毛差 猪粮比 波动收缩 波动不对称 分钟波动 先触三点'.split()
def replay(code,name,sector):
 x=features(code);main=code=='002714';rows=[]
 if main:x.to_csv('牧原面板.csv')
 for k in range(1,13):
  cols=base+(['F11','F10'] if k==12 else ['F'+str(k)])
  label=['收益'] if k<=8 else {9:['振幅'],10:['方向差'],11:['上涨','下跌'],12:['先触']}[k]
  df=x.dropna(subset=cols+label+['退出'])
  if k not in range(5,9):df=df.loc['2020-09-01':]
  res=[]
  for yr in range(2023,2027):
   tr=df[df.退出<str(yr)+'-01-01'];te=df[df.index.str.startswith(str(yr))]
   if len(tr)<180 or not len(te):continue
   assert tr.退出.max()<te.index.min()
   u=np.column_stack([pct(tr[c],tr[c]) for c in cols]);v=np.column_stack([pct(tr[c],te[c]) for c in cols])
   y=tr[label].values;real=te[label].values;clf=k==12
   if clf:
    y=y.ravel().astype(int);assert set(y)=={-1,0,1}
    real=np.eye(3)[real.ravel().astype(int)+1];avg=np.bincount(y+1)/len(y)
   else:avg=y.mean(axis=0)
   def pred(keys):return fit(u,v,y,keys,clf).reshape(len(te),-1)
   pb=pred(slice(0,3));pf=pred(slice(None));solo=pred(slice(3,None))
   def loss(p):return ((p-real)**2).sum(1)
   q=pd.DataFrame(dict(日期=te.index,行业=sector,名称=name,编号=k,因子=sigs[k-1],训练数=len(tr),最晚退出=tr.退出.max(),状态=te.状态.values,分位=v[:,3],基准损失=loss(pb),模型损失=loss(pf),常数损失=loss(avg),单项损失=loss(solo)))
   for j,t in enumerate(['先跌','未触','先涨'] if clf else label):
    q[t]=real[:,j];q['基准'+t]=pb[:,j];q['预测'+t]=pf[:,j];q['单项'+t]=solo[:,j]
   if clf:q['分钟先触']=te.分钟先触.values
   res.append(q)
  rows.append(pd.concat(res))
 return pd.concat(rows,ignore_index=True)
ls=[['002714','牧原股份','牧原']]+[s.strip().split(',') for s in open('universe.csv')]
allr=pd.concat([replay(*line) for line in ls],ignore_index=True)
allr.to_csv('全部预测.csv.gz',index=False)

````
