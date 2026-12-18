# R20 · 十日因子增量

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

从账户收益回到十日预测误差，单独检验各因子相对基准的增量。

[evidence.tar.xz](evidence.tar.xz)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 结论 · 14行 × 8列

```text

牧原股份    /    R20     因子对未来十日的预测能力

12个因子 × 2个目标，全部未通过。保留分钟波动做风险观察，暂不加入买卖规则。

主检验按年滚动训练。测试信号日从2023年1月至2026年11月。统计口径与局限见方法页。

60日反转    /    高分组表现与首次触发差异大

199个高分日均值 +1.96%，其中有连续重复信号。12次分隔后的首次进入均值 −1.41%，7涨5跌。

补充探索    /    五分钟波动预测未来振幅

历史分位组 | 信号日数 | 后续波动 | 平均收益 | 平均浮亏深度

1 | 381 | 0.0149727469593487 | 0.0040451424999897 | 0.0274990010094235

2 | 224 | 0.016497776718108 | -0.0048974739313702 | 0.0373336149888155

3 | 219 | 0.0179496129456397 | -0.0017571378465694 | 0.0357035078721842

4 | 65 | 0.0206383191867647 | 0.0204811147385958 | 0.0314005906469172

5 | 54 | 0.021989421384341 | -0.0033008028760203 | 0.0436728024716055

```

### 方法 · 15行 × 1列

```text

牧原股份 R20 | 从交易规则退回单因子验证

结论    主检验没有因子通过。60日反转看似四年同向，首次进入高分区的12个不重叠窗口平均却亏1.41%。分钟波动能预警震幅，尚未证明提高方向判断。账户规则保持不变。

数据    2016-12-09至2026-12-10日线，2020-09-01至2026-12-10牧原73008根五分钟线。含2015起日线预热。2023-01-03至2026-11-25共943个成熟信号日，猪价940个。2026为部分年度。牧原前轮归档见data_notes.md。指数与日线来源同R18，沪深300来自新浪，其他个股日线为CryUshio/ashare-market-base，猪价逐条来源在weekly.csv。未点时重建历史数据修订，同行固定。所有收益均为复权毛收益，未含费用、滑点和交易限制。没有交易账户回测。

阅读    IC是对训练期历史分位定向后的得分与下一段结果做Spearman时间序列相关。分位越高代表模型预计收益越大或风险越高，方向四个符号依次对应2023至2026年。正错位指十个间隔10交易日的错位子序列中正IC个数，子序列之间不独立。高低组按训练分位前后20%划分，样本量不固定。风险为买入后10日最深收盘浮亏，单位为正。首日买入起点为次开。逐日表的实际值为未来标签，不能作为输入。

证据    筛选24项，增量18项分族校正。按60日循环块对秩相关删一法影响值或配对平方损失差做5000次中心化检验。上下界为近似未校正区间，p为原始双侧值，Holm为多重比较校正值。正误差改善表示较基准降低了均方误差。主检验两次运行摘要及逐日完全一致。未对前19轮所有历史探索统一校正，不能视为全新盲测。

反转    高分对应60日跌幅大。事件表为高分由外进入或测试首日已在高分，冷却10个信号日。原始迁移IC用负60日收益和未来10日收益，未按年映射，与主表不同。固定20股，数据可能有幸存偏差。

探索    看完主结果后另定波动检验。分钟波动是5日内各日48根五分钟开收到收盘的对数收益平方和，按日平均再开方。未来波动为次开至第10日收盘的日收益均方根，首日开到收，其余收至收。它没有方向。三项单独校正，前两行为分位IC，联合行为相对20日波动预测的均方误差减少量。前两项误差改善对比训练均值。波动稳健按年度及10个错位复核。年度差异大，合并强度部分来自跨年差异。

补充    分钟迁移表为看完探索结果后追加的描述性检查，使用同期原始指标相关，不做符号调整。2023年起，分钟到2026-08-06，剔除末10个信号及无有效日线的分钟日，逐日核对首开末收。牧原与其他20股用相同截止。原始分钟为neigezhu/china-a-share-1min-ohlcv，版本ba589a11534825044fe5a6b84838f50ba8d8d188，牧原按data_notes.md。年度排名只作诊断。

复现    解压后 Python 3.12 按requirements.txt安装，依次执行 OPENBLAS_NUM_THREADS=1 python extra.py、python check20.py、python report.py。extra.py自动先跑run20.py。sha256sum -c testlock 检查主结果。rv.csv.gz已包含预处理好的分钟平方和，prep20.py仅供按R18原始分钟目录选做重建，不影响离线运行。

第20轮 只研究牧原。2026-12-10截止。已多次见过历史，任何发现均须新数据确认。用收盘已知量，预测次开买入到第11个开盘退出的10日复权收益，以及从次开到第10日收盘期间相对买价的最深收盘损失（最低为0）。不预测日内极值。后一目标高值表示风险。5/20日只描述。

日线2016-12-09起、分钟2020-09-01起，各自滚动预热。统一评估2023、2024、2025、2026四段，年度重置拟合，只用该年前已完整退出且在起始日后的记录。冻结方向为与实际目标正或负相关均可，仅从此前数据学符号。不按样本挑阶段或反向交易。历史时点非真正盲样本。

预选12因子各检验2目标。日线类为5日收益、60日收益、20日收盘实现波动率、近10日沪深300下跌日超额之和、近5日对数成交量相对前20日中位与绝对收益的相关系数、近10日隔夜对数收益减日内对数收益之和、已公布猪价4期涨跌。五分钟类为阴线单位成交额跌幅衰减、阳线单位成交额涨幅衰减（均用此前5日相对近3日的对数比）、近5日尾小时相对首小时收益差均值、近5日日内相对固定5同行收益均值、近5日5分钟下行平方收益占比。猪价严格晚于发布日、观察不超过35天。价量相关按绝对日收益。成交额以线段开收均价乘量近似。

每年按训练样本分位映射并按训练Spearman符号定向，测试期合并定向秩与未来目标的Spearman。24项统一Holm，双侧60日循环块重采样5000次，固定种子，秩相关影响函数近似，另按年度、十个错位不重叠样本复核。通过需校正p<0.05，至少3个年度定向IC正，至少7个错位IC正，四年训练符号不变，同方向最高与最低20%样本目标差正。单因子通过仅说明历史关联，不主张独立于其他因子。

增量检验用年滚动线性岭回归（标准化训练分位，alpha=10），基线为5日、60日收益、20日波动。比较加每个其他因子后测试误差，18项配对平方误差差单独Holm。同样本内报告波动与常数均值比较。无交易调参，不更改QDBM、QDBV。极端分组为诊断，不当作独立收益叠加。

读过主结果后的探索，不能升格主检验。检查60日反转高分位与五分钟承接。以原事前分位上20%首次进入为事件，冷却10日，全样本和去掉最佳事件，按年列示。固定负号迁移20股。检验20日历史波动预测未来10日收盘收益波动，另比较5分钟过去5日平方收益和开方（5日平均日方差开方），预测目标统一为从次开至第十日收盘的10个日收益均方根，首日从开盘算。两项及分钟对20日波动增量，3项统一Holm。年滚动拟合，2023年起，2020-09-01起训练，固定正向。检验60日反转和两个波动指标在20股的原始IC，分钟指标跨股未提供，只迁移日线，收盘总波动预测不解释为方向。

```

### 筛选 · 25行 × 17列

```text

因子 | 目标 | 样本 | IC | 下界 | 上界 | p | 方向 | 正年 | 正错位 | 高组 | 低组 | 差 | 五日IC | 二十日IC | Holm | 通过

隔夜日内差 | 收益 | 943 | -0.1446064392603243 | -0.2894949586178364 | 0.0167414156794293 | 0.0665866826634673 | ++-- | 0 | 0 | -0.0012147311287555 | -0.0055046631285109 | 0.0042899319997553 | -0.0779993788782518 | -0.1613809138092953 | 1 | False

上涨衰减 | 收益 | 943 | -0.057723603395676 | -0.1220304783430786 | 0.0079537743950581 | 0.0845830833833233 | +++- | 0 | 4 | -0.0020972981534645 | 0.0019663263373106 | -0.0040636244907752 | 0.0858717423671975 | 0.0072256957242647 | 1 | False

同行超额 | 风险 | 943 | 0.0817689239899067 | -0.0192507539545378 | 0.1759383027283594 | 0.1085782843431313 | ++++ | 3 | 9 | 0.0335337205847776 | 0.0350953739391159 | -0.0015616533543382 | 0.0729033071566795 | -0.0113570570649989 | 1 | False

量价相关 | 风险 | 943 | -0.0676350106307077 | -0.1541010319170711 | 0.020602401806308 | 0.1307738452309538 | ---- | 1 | 2 | 0.0283622734281656 | 0.0339963004510648 | -0.0056340270228992 | -0.0481229679532757 | 0.0115130523717496 | 1 | False

二十日波动 | 收益 | 943 | -0.1398824184123174 | -0.3187647526548332 | 0.0425022840346211 | 0.132373525294941 | -+++ | 2 | 0 | -0.0116424355451564 | 0.0082117037422441 | -0.0198541392874005 | -0.0731494118786229 | -0.234579909669302 | 1 | False

五日收益 | 风险 | 943 | -0.0718103027445242 | -0.1851256651042397 | 0.0431863865384277 | 0.2255548890221955 | ---- | 2 | 2 | 0.0363162607527029 | 0.03504941261281 | 0.0012668481398928 | -0.0692311587381585 | -0.0163464511795129 | 1 | False

下行波动占比 | 风险 | 943 | 0.0651822194051702 | -0.0576384383657865 | 0.1815970308156992 | 0.2919416116776644 | ---- | 2 | 7 | 0.0338391378788749 | 0.0324859231397958 | 0.0013532147390791 | 0.0757029996034186 | -0.0219597384161153 | 1 | False

```

### 分年 · 97行 × 9列

```text

因子 | 目标 | 年度 | 训练数 | 最晚退出 | 测试数 | 训练IC | 方向 | 测试IC

五日收益 | 收益 | 2023 | 1464 | 2022-12-30 | 242 | 0.0104892810148223 | 1 | -0.0638963243983299

五日收益 | 收益 | 2024 | 1706 | 2023-12-29 | 242 | 0.0085440235778787 | 1 | 0.0017777141788357

```

### 分组 · 121行 × 8列

```text

因子 | 目标 | 分组 | 数量 | 平均收益 | 上涨率 | 平均风险 | 跌幅达5比例

五日收益 | 收益 | 1 | 105 | 0.009724260339619 | 0.5333333333333333 | 0.0316857499937963 | 0.2285714285714285

五日收益 | 收益 | 2 | 236 | 0.0021893714566336 | 0.5042372881355932 | 0.0300894110246307 | 0.1779661016949152

```

### 反转事件 · 13行 × 9列

```text

日期 | 买入 | 退出 | 过去收益 | 分位 | 收益 | 风险 | 卖压衰减 | 尾盘修复

2023-01-03 | 2023-01-04 | 2023-01-18 | -0.1827734711455642 | 0.8995901639344263 | 0.0426160337552743 | 0 | 0.1420155274173241 | 0.0032466804583155

2023-01-18 | 2023-01-19 | 2023-02-09 | -0.1044087806677735 | 0.805327868852459 | 0.0146240988671473 | 0.0115345005149329 | 0.1740022266902502 | -0.0013090229609882

```

### 增量 · 19行 × 9列

```text

因子 | 目标 | 基准RMSE | 模型RMSE | 误差改善 | 平方差下界 | 平方差上界 | p | Holm

隔夜日内差 | 收益 | 0.0603360735622057 | 0.0605070572145907 | -0.0056757396917186 | -3.539205615614066e-05 | -6.709422973446107e-06 | 0.0035992801439712 | 0.0647870425914817

逆市强度 | 收益 | 0.0603360735622057 | 0.0608550668412452 | -0.0172774051261254 | -0.000123749628915 | -1.421923141377646e-06 | 0.0451909618076384 | 0.768246350729854

```

### 单项 · 7行 × 8列

```text

因子 | 目标 | 基准RMSE | 模型RMSE | 误差改善 | 平方差下界 | 平方差上界 | p

五日收益 | 收益 | 0.0608446496424793 | 0.0608692931170531 | -0.0008102097819294 | -1.372541758998078e-05 | 6.641027537481035e-06 | 0.5598880223955209

五日收益 | 风险 | 0.0356086365434404 | 0.0357046681342822 | -0.0054009977447389 | -1.758537817321474e-05 | 4.459064568947223e-06 | 0.2145570885822835

```

### 错位 · 25行 × 12列

```text

因子 | 目标 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9

五日收益 | 收益 | 0.0606075931076834 | 0.0158003677361423 | 0.0361957605453982 | 0.0418602298960708 | -0.0403207744825344 | -0.2189000406155192 | -0.087892244864217 | -0.0179171959589421 | 0.0004045818899057 | -0.0525884210111476

五日收益 | 风险 | 0.0305701968620452 | 0.0872845294364854 | -0.0737022450208638 | -0.0281005527479028 | -0.0619592680572072 | -0.0667386465545888 | -0.1497008884131898 | -0.1187854952164294 | -0.1975941984660425 | -0.0978641302123905

```

### 波动检验 · 4行 × 9列

```text

因子 | 统计量 | 下界 | 上界 | p | 误差改善 | RMSE | 对照RMSE | Holm

分钟波动 | 0.3084607718239261 | 0.1587790531012649 | 0.4769559389738804 | 0.0005998800239952 | 0.3007314720301848 | 0.0082947607644207 | 0.0099193193740429 | 0.0017996400719856

联合 | 4.465494023044401e-06 | -9.249179536487912e-07 | 1.017245520173654e-05 | 0.1145770845830833 | 0.0634696839402408 | 0.0081173170379273 | 0.0083878680197812 | 0.2291541691661667

```

### 波动分组 · 11行 × 6列

```text

因子 | 分组 | 数量 | 实际波动 | 平均收益 | 平均风险

历史日波动 | 1 | 383 | 0.0152730518310156 | -0.0014551834970782 | 0.0292236611978776

历史日波动 | 2 | 249 | 0.0178971397895077 | 0.0065976266875136 | 0.036574632644852

```

### 波动稳健 · 15行 × 6列

```text

区间 | 样本 | 分钟IC | 日线IC | 相对均值改善 | 联合改善

2023 | 242 | 0.0048002596728769 | 0.0569902675533094 | 0.4644906001139506 | 0.142567819751922

2024 | 242 | 0.1371226727052445 | 0.0742324174557885 | 0.1127763062651143 | -0.0241290958432494

```

### 分钟迁移 · 22行 × 10列

```text

代码 | 名称 | 行业 | 样本 | 分钟IC | 日线IC | 年2023 | 年2024 | 年2025 | 年2026

300498 | 温氏股份 | 养殖 | 860 | 0.3450295771526978 | 0.0961677756428475 | 0.1627461166000082 | 0.2470706477999323 | 0.0608151393049554 | 0.4003835912712581

000876 | 新希望 | 养殖 | 860 | 0.4258753038297906 | 0.2139377916197643 | -0.0222278106095533 | 0.21993479368055 | 0.3482958413410474 | 0.4261178727007477

```

### 迁移20 · 22行 × 6列

```text

代码 | 名称 | 行业 | 数量 | 反转IC | 波动IC

300498 | 温氏股份 | 养殖 | 943 | 0.0995606399823744 | 0.1233517046175911

000876 | 新希望 | 养殖 | 943 | 0.219062610228245 | 0.2579755069513952

```

### 波动逐日 · 944行 × 10列

```text

date | 历史日波动 | 分钟波动 | 目标 | 历史日波动预测 | 历史日波动分位 | 分钟波动预测 | 分钟波动分位 | 联合预测 | 常数预测

2023-01-03 | 0.0160171005153543 | 0.0128081060258588 | 0.0127561003411671 | 0.0223783483605255 | 0.0706521739130434 | 0.021032030860543 | 0.0018115942028985 | 0.0207820074119462 | 0.0264388746426937

2023-01-04 | 0.0157744432002316 | 0.0129296789670485 | 0.0138400794880488 | 0.0222916528428856 | 0.056159420289855 | 0.0210869512268853 | 0.0036231884057971 | 0.0207984279079798 | 0.0264388746426937

```

### 研究面板 · 2430行 × 20列

```text

date | 五日收益 | 六十日收益 | 二十日波动 | 逆市强度 | 量价相关 | 隔夜日内差 | 猪价变化 | 卖压衰减 | 上涨衰减 | 尾盘修复 | 同行超额 | 下行波动占比 | 收益5 | 风险5 | 收益10 | 风险10 | 收益20 | 风险20 | 退出日

2016-12-09 | 0.0161877782274382 | -0.0379310344827586 | 0.0081945001073912 | 0.023079994794902 | 0.104389928844035 | 0.0027083777360952 |  |  |  |  |  |  | -0.0203187250996016 | 0.0258964143426296 | -0.051792828685259 | 0.049800796812749 | -0.0613545816733069 | 0.0924302788844622 | 2016-12-26

2016-12-12 | -0.0052525252525252 | -0.0559815950920244 | 0.0084471581570989 | 0.0277582604702958 | 0.4060486526366298 | 0.0255851184789119 |  |  |  |  |  |  | -0.0088996763754044 | 0.0109223300970874 | -0.0444983818770224 | 0.044093851132686 | -0.0380258899676374 | 0.0784789644012944 | 2016-12-27

```

### 逐日 · 22627行 × 7列

```text

因子 | 目标 | 日期 | 分位 | 实际 | 基准 | 预测

五日收益 | 收益 | 2023-01-03 | 0.3326502732240437 | 0.0426160337552743 | 0.0197595493527591 | 0.0189989893460487

五日收益 | 收益 | 2023-01-04 | 0.2616120218579235 | 0.0167539267015706 | 0.0197595493527591 | 0.0186761393840166

```

## 来源与复核

原研究包 `Muyuan_R20.zip` SHA256 `4ced2ee35cece76fdd9b2d307cc0521008051db588cce8de05e123bdf0cc591a`

原表 `Muyuan_R20.xlsx` SHA256 `7b2a6cda70f15259b9f633e722a762dfec81a15b11e79149f2dcfa933b30ac9b`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README20.txt

````text
牧原股份 R20 | 从交易规则退回单因子验证
结论    主检验没有因子通过。60日反转看似四年同向，首次进入高分区的12个不重叠窗口平均却亏1.41%。分钟波动能预警震幅，尚未证明提高方向判断。账户规则保持不变。
数据    2016-12-09至2026-12-10日线，2020-09-01至2026-12-10牧原73008根五分钟线。含2015起日线预热。2023-01-03至2026-11-25共943个成熟信号日，猪价940个。2026为部分年度。牧原前轮归档见data_notes.md。指数与日线来源同R18，沪深300来自新浪，其他个股日线为CryUshio/ashare-market-base，猪价逐条来源在weekly.csv。未点时重建历史数据修订，同行固定。所有收益均为复权毛收益，未含费用、滑点和交易限制。没有交易账户回测。
阅读    IC是对训练期历史分位定向后的得分与下一段结果做Spearman时间序列相关。分位越高代表模型预计收益越大或风险越高，方向四个符号依次对应2023至2026年。正错位指十个间隔10交易日的错位子序列中正IC个数，子序列之间不独立。高低组按训练分位前后20%划分，样本量不固定。风险为买入后10日最深收盘浮亏，单位为正。首日买入起点为次开。逐日表的实际值为未来标签，不能作为输入。
证据    筛选24项，增量18项分族校正。按60日循环块对秩相关删一法影响值或配对平方损失差做5000次中心化检验。上下界为近似未校正区间，p为原始双侧值，Holm为多重比较校正值。正误差改善表示较基准降低了均方误差。主检验两次运行摘要及逐日完全一致。未对前19轮所有历史探索统一校正，不能视为全新盲测。
反转    高分对应60日跌幅大。事件表为高分由外进入或测试首日已在高分，冷却10个信号日。原始迁移IC用负60日收益和未来10日收益，未按年映射，与主表不同。固定20股，数据可能有幸存偏差。
探索    看完主结果后另定波动检验。分钟波动是5日内各日48根五分钟开收到收盘的对数收益平方和，按日平均再开方。未来波动为次开至第10日收盘的日收益均方根，首日开到收，其余收至收。它没有方向。三项单独校正，前两行为分位IC，联合行为相对20日波动预测的均方误差减少量。前两项误差改善对比训练均值。波动稳健按年度及10个错位复核。年度差异大，合并强度部分来自跨年差异。
补充    分钟迁移表为看完探索结果后追加的描述性检查，使用同期原始指标相关，不做符号调整。2023年起，分钟到2026-08-06，剔除末10个信号及无有效日线的分钟日，逐日核对首开末收。牧原与其他20股用相同截止。原始分钟为neigezhu/china-a-share-1min-ohlcv，版本ba589a11534825044fe5a6b84838f50ba8d8d188，牧原按data_notes.md。年度排名只作诊断。
复现    解压后 Python 3.12 按requirements.txt安装，依次执行 OPENBLAS_NUM_THREADS=1 python extra.py、python check20.py、python report.py。extra.py自动先跑run20.py。sha256sum -c testlock 检查主结果。rv.csv.gz已包含预处理好的分钟平方和，prep20.py仅供按R18原始分钟目录选做重建，不影响离线运行。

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

### extra-plan.txt

````text
读过主结果后的探索，不能升格主检验。检查60日反转高分位与五分钟承接。以原事前分位上20%首次进入为事件，冷却10日，全样本和去掉最佳事件，按年列示。固定负号迁移20股。检验20日历史波动预测未来10日收盘收益波动，另比较5分钟过去5日平方收益和开方（5日平均日方差开方），预测目标统一为从次开至第十日收盘的10个日收益均方根，首日从开盘算。两项及分钟对20日波动增量，3项统一Holm。年滚动拟合，2023年起，2020-09-01起训练，固定正向。检验60日反转和两个波动指标在20股的原始IC，分钟指标跨股未提供，只迁移日线，收盘总波动预测不解释为方向。

````

### protocol20.txt

````text
第20轮 只研究牧原。2026-12-10截止。已多次见过历史，任何发现均须新数据确认。用收盘已知量，预测次开买入到第11个开盘退出的10日复权收益，以及从次开到第10日收盘期间相对买价的最深收盘损失（最低为0）。不预测日内极值。后一目标高值表示风险。5/20日只描述。
日线2016-12-09起、分钟2020-09-01起，各自滚动预热。统一评估2023、2024、2025、2026四段，年度重置拟合，只用该年前已完整退出且在起始日后的记录。冻结方向为与实际目标正或负相关均可，仅从此前数据学符号。不按样本挑阶段或反向交易。历史时点非真正盲样本。
预选12因子各检验2目标。日线类为5日收益、60日收益、20日收盘实现波动率、近10日沪深300下跌日超额之和、近5日对数成交量相对前20日中位与绝对收益的相关系数、近10日隔夜对数收益减日内对数收益之和、已公布猪价4期涨跌。五分钟类为阴线单位成交额跌幅衰减、阳线单位成交额涨幅衰减（均用此前5日相对近3日的对数比）、近5日尾小时相对首小时收益差均值、近5日日内相对固定5同行收益均值、近5日5分钟下行平方收益占比。猪价严格晚于发布日、观察不超过35天。价量相关按绝对日收益。成交额以线段开收均价乘量近似。
每年按训练样本分位映射并按训练Spearman符号定向，测试期合并定向秩与未来目标的Spearman。24项统一Holm，双侧60日循环块重采样5000次，固定种子，秩相关影响函数近似，另按年度、十个错位不重叠样本复核。通过需校正p<0.05，至少3个年度定向IC正，至少7个错位IC正，四年训练符号不变，同方向最高与最低20%样本目标差正。单因子通过仅说明历史关联，不主张独立于其他因子。
增量检验用年滚动线性岭回归（标准化训练分位，alpha=10），基线为5日、60日收益、20日波动。比较加每个其他因子后测试误差，18项配对平方误差差单独Holm。同样本内报告波动与常数均值比较。无交易调参，不更改QDBM、QDBV。极端分组为诊断，不当作独立收益叠加。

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

### check20.py

````python
import pandas as pd,numpy as np
from scipy.stats import spearmanr
b=pd.read_csv('波动逐日.csv',index_col=0)
def ic(x,y):return spearmanr(x,y).statistic
def check(b):
 return [len(b),ic(b.分钟波动分位,b.目标),ic(b.历史日波动分位,b.目标),1-((b.分钟波动预测-b.目标)**2).sum()/((b.常数预测-b.目标)**2).sum(),1-((b.联合预测-b.目标)**2).sum()/((b.历史日波动预测-b.目标)**2).sum()]
rows=[[k,*check(v)] for k,v in b.groupby(b.index.str[:4])]+[['起点'+str(i),*check(b.iloc[i::10])] for i in range(10)]
pd.DataFrame(rows,columns='区间 样本 分钟IC 日线IC 相对均值改善 联合改善'.split()).to_csv('波动稳健.csv',index=False)
a=pd.read_csv('assets.csv.gz',dtype={'code':str});v=pd.read_csv('rv.csv.gz',dtype={'code':str});rows=[]
for code,name,group in [s.strip().split(',') for s in open('universe.csv')]+[['002714','牧原股份','牧原']]:
 if code!='002714':s=a[a.code==code].set_index('dt').sort_index()
 else:s=pd.read_csv('data.csv',index_col=0).rename(columns={'close':'c','open':'o','factor':'f'})
 r=v[v.code==code].set_index('dt');r=r.loc[r.index.isin(s.index)];q=s.loc[r.index]
 assert ((q.c-r.cl).abs()<.011).all() and ((q.o-r.op).abs()<.011).all()
 c=q.c*q.f;o=q.o*q.f
 u=pd.DataFrame(dict(rv=r.rv.rolling(5).mean()**.5,target=(((c/o-1).shift(-1)**2+c.pct_change().pow(2).rolling(9).sum().shift(-10))/10)**.5,day=c.pct_change().rolling(20).std())).loc['2023-01-01':'2026-08-06'].copy()
 u=u.iloc[:-10].dropna();annual=[ic(x.rv,x.target) for k,x in u.groupby(u.index.str[:4])]
 rows.append([code,name,group,len(u),ic(u.rv,u.target),ic(u.day,u.target),*annual])
out=pd.DataFrame(rows,columns='代码 名称 行业 样本 分钟IC 日线IC 年2023 年2024 年2025 年2026'.split())
out.to_csv('分钟迁移.csv',index=False);print(out.round(3).to_string(index=False));print(out.iloc[:-1,4:].median())
# Supplementary checks only. Ranking annual observations for diagnosis, never prediction.
k=b.groupby(b.index.str[:4])[['分钟波动','目标']].rank(pct=True)
print(k.corr(method='spearman'))
e=pd.read_csv('反转事件.csv');print(e[e.收益>0].收益.mean(),e[e.收益<0].收益.mean())
print(b.index[0],b.index[-1])

````

### extra.py

````python
from run20 import *
for l in open('lock_extra'):
 h,p=l.split();assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
def rms(c,o):
 return np.sqrt(((c/o-1).shift(-1)**2+c.pct_change().pow(2).rolling(9).sum().shift(-10))/10)
V=pd.DataFrame({'历史日波动':rr.rolling(20).std(),'分钟波动':np.sqrt(day(z**2).rolling(5).mean()),'目标':rms(c,o)}).loc['2020-09-01':].reindex(X.index).dropna()
paths=[]
for year in range(2023,2027):
 tr=V.loc[exitday.loc[V.index].fillna('9999')<str(year)+'-01-01'];te=V[V.index.str.startswith(str(year)) & exitday.loc[V.index].notna()].copy()
 for i,k in enumerate(['历史日波动','分钟波动','联合']):
  cols=[['历史日波动'],['分钟波动'],['历史日波动','分钟波动']][i]
  te[k+'预测']=make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(tr[cols],tr.目标).predict(te[cols])
  if i<2:te[k+'分位']=pct(tr[k],te[k])
 te['常数预测']=tr.目标.mean();paths.append(te)
w=pd.concat(paths);w.to_csv('波动逐日.csv')
result=[];groups=[]
for k in ['历史日波动','分钟波动','联合']:
 x=w[k+'预测'];loss=(w.目标-x)**2;orig=(w.目标-w['历史日波动预测' if k=='联合' else '常数预测'])**2
 diff=orig-loss
 stat=inference(w[k+'分位'].values,w.目标.values) if k!='联合' else [diff.mean(),*boot(diff.values,diff.mean())]
 result.append([k,*stat,1-loss.mean()/orig.mean(),np.sqrt(loss.mean()),np.sqrt(orig.mean())])
 if k!='联合':
  for level,su in w.groupby(np.minimum((w[k+'分位']*5).astype(int),4)):
   groups.append([k,level+1,len(su),su.目标.mean(),Y.收益10.loc[su.index].mean(),Y.风险10.loc[su.index].mean()])
holm(records(result,'因子 统计量 下界 上界 p 误差改善 RMSE 对照RMSE')).to_csv('波动检验.csv',index=False)
records(groups,'因子 分组 数量 实际波动 平均收益 平均风险').to_csv('波动分组.csv',index=False)
p=pd.read_csv('逐日.csv');p=p[(p.因子=='六十日收益')&(p.目标=='收益')].set_index('日期')
a=p.分位.ge(.8);u=[];last=-100
for i in np.flatnonzero(a&~a.shift(fill_value=False)):
 if i-last<=10:continue
 t=p.index[i];j=dates.get_loc(t);last=i
 u.append([t,dates[j+1],dates[j+11],X.六十日收益[t],p.分位[t],p.实际[t],Y.风险10[t],X.卖压衰减[t],X.尾盘修复[t]])
records(u,'日期 买入 退出 过去收益 分位 收益 风险 卖压衰减 尾盘修复').to_csv('反转事件.csv',index=False)
raw=pd.read_csv('assets.csv.gz',dtype={'code':str});out=[]
for code,name,group in [s.strip().split(',') for s in open('universe.csv')]+[['002714','牧原股份','牧原']]:
 sub=raw[raw.code==code].set_index('dt').sort_index()
 cc,oo=(c,o) if code=='002714' else (sub.c*sub.f,sub.o*sub.f)
 q=pd.DataFrame(dict(rev=-cc.pct_change(60),ret=oo.shift(-11)/oo.shift(-1)-1,vol=cc.pct_change().rolling(20).std(),actual=rms(cc,oo))).loc['2023':].dropna()
 out.append([code,name,group,len(q),ic(q.rev,q.ret),ic(q.vol,q.actual)])
records(out,'代码 名称 行业 数量 反转IC 波动IC').to_csv('迁移20.csv',index=False)

````

### prep20.py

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
 r=np.log(a.close/a.open);v=(a.close+a.open)*.5*a.volume
 t=pd.DataFrame({'up':r.clip(lower=0),'down':(-r).clip(lower=0),'buy':v*(r>0),'sell':v*(r<0),'amt':v}).groupby(a.dt).sum()
 t=pd.DataFrame(dict(rv=(r**2).groupby(a.dt).sum(),op=a.open.groupby(a.dt).first(),cl=a.close.groupby(a.dt).last(),code=code));out.append(t)
pd.concat(out).to_csv('rv.csv.gz')

````

### report.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R20.xlsx')
def header(color,size=11):return w.add_format(dict(bold=True,bg_color=color,font_color='white',font_size=size,valign='vcenter'))
dark=header('#15324A',15);teal=header('#086E70')
pct=w.add_format({'num_format':'0.00%'});num=w.add_format({'num_format':'0.0000'});tiny=w.add_format({'num_format':'0.00000000'})
s=w.add_worksheet('结论');s.hide_gridlines(2);s.set_column(0,7,16)
def line(i,v,f=None):
 s.set_row(i,27);s.merge_range(i,0,i,7,v,f)
line(0,'牧原股份    /    R20     因子对未来十日的预测能力',dark)
line(1,'12个因子 × 2个目标，全部未通过。保留分钟波动做风险观察，暂不加入买卖规则。')
line(2,'主检验按年滚动训练。测试信号日从2023年1月至2026年11月。统计口径与局限见方法页。')
line(4,'60日反转    /    高分组表现与首次触发差异大',teal)
line(5,'199个高分日均值 +1.96%，其中有连续重复信号。12次分隔后的首次进入均值 −1.41%，7涨5跌。')
line(7,'补充探索    /    五分钟波动预测未来振幅',teal)
a=pd.read_csv('波动分组.csv').tail(5)
s.write_row(8,0,['历史分位组','信号日数','后续波动','平均收益','平均浮亏深度'],teal)
for i,row in enumerate(a.iloc[:,1:].values,9):
 for j,v in enumerate(row):s.write(i,j,v,pct if j>=2 else None)
chart=w.add_chart({'type':'column'});chart.add_series({'categories':['结论',9,0,13,0],'values':['结论',9,2,13,2],'fill':{'color':'#0B8380'},'data_labels':{'value':True,'num_format':'0.00%'}})
chart.set_title({'name':'按历史分钟波动分组的未来日收益均方根'});chart.set_y_axis({'num_format':'0.0%','min':0});chart.set_legend({'none':True});chart.set_size({'width':770,'height':320});s.insert_chart('A16',chart)
s=w.add_worksheet('方法');s.set_column(0,0,128);fmt=w.add_format({'text_wrap':True,'valign':'vcenter'})
for i,t in enumerate(sum([open(x).read().splitlines() for x in ['README20.txt','protocol20.txt','extra-plan.txt']],[])):
 s.set_row(i,112);s.write(i,0,t,fmt)
for name in '筛选 分年 分组 反转事件 增量 单项 错位 波动检验 波动分组 波动稳健 分钟迁移 迁移20 波动逐日 研究面板 逐日'.split():
 a=pd.read_csv(name+'.csv',dtype={'代码':str});s=w.add_worksheet(name);s.freeze_panes(1,2);s.write_row(0,0,a.columns.tolist(),teal);s.set_row(0,25);s.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  fm=pct if c in '高组 低组 差 收益 风险 过去收益 平均收益 上涨率 平均风险 跌幅达5比例 误差改善 实际波动 相对均值改善 联合改善 实际 基准 预测 收益5 收益10 收益20 风险5 风险10 风险20'.split() else tiny if c.startswith('平方差') or name=='波动检验' and c in ['统计量','下界','上界'] else num if a[c].dtype.kind=='f' else None
  s.set_column(j,j,17,fm);s.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
w.close()

````

### run20.py

````python
import numpy as np,pandas as pd,hashlib
from scipy.stats import rankdata
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
for l in open('lock20'):
 h,p=l.split();assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
d=pd.read_csv('data.csv',index_col=0).loc[:'2026-12-10'];dates=d.index
m=pd.read_csv('shsz.csv',index_col=0).sh000300.reindex(dates);assert m.notna().all()
b=pd.read_csv('bars.csv.gz');b['dt']=b.day.str[:10];g=b.groupby('dt')
assert len(b)==73008 and b.day.is_monotonic_increasing and b.day.is_unique and g.size().eq(48).all()
assert np.allclose(g.open.first(),d.open.reindex(g.size().index)) and np.allclose(g.close.last(),d.close.reindex(g.size().index))
c=d.close*d.factor;o=d.open*d.factor;rr=c.pct_change();ix=m.pct_change()
X=pd.DataFrame(index=dates)
X['五日收益']=c.pct_change(5);X['六十日收益']=c.pct_change(60);X['二十日波动']=rr.rolling(20).std()
X['逆市强度']=(rr-ix).where(ix<0,0).rolling(10).sum()
X['量价相关']=np.log(d.volume/d.volume.shift().rolling(20).median()).rolling(5).corr(rr.abs())
X['隔夜日内差']=(np.log(o/c.shift())-np.log(c/o)).rolling(10).sum()
w=pd.read_csv('weekly.csv').sort_values('observation');w['chg']=w.hog.pct_change(4)
def price(t):
 a=w[w.release<t]
 if len(a) and (pd.Timestamp(t)-pd.Timestamp(a.observation.iloc[-1])).days<=35:return a.chg.iloc[-1]
X['猪价变化']=[price(t) for t in dates]
z=np.log(b.close/b.open);amount=(b.close+b.open)*b.volume/2
def day(v):return v.groupby(b.dt).sum()
for k,name in [(-1,'卖压衰减'),(1,'上涨衰减')]:
 a=day((z*k).clip(lower=0));v=day(amount*(z*k>0))
 def imp(n):return a.rolling(n).sum()/v.rolling(n).sum()
 X[name]=np.log(imp(5).shift(3)/imp(3))
X['尾盘修复']=((g.close.last()/g.open.nth(-12).set_axis(g.size().index))-(g.close.nth(11).set_axis(g.size().index)/g.open.first())).rolling(5).mean()
X['同行超额']=(g.close.last()/g.open.first()-1-g.peer.last()).rolling(5).mean()
X['下行波动占比']=day(z.clip(upper=0)**2).rolling(5).sum()/day(z**2).rolling(5).sum()
X=X.loc['2016-12-09':].replace([np.inf,-np.inf],np.nan);assert len(X.columns)==12
Y=pd.DataFrame(index=dates)
for n in [5,10,20]:
 Y['收益'+str(n)]=o.shift(-n-1)/o.shift(-1)-1
 Y['风险'+str(n)]=(1-c.rolling(n).min().shift(-n)/o.shift(-1)).clip(lower=0).where(Y['收益'+str(n)].notna())
Y=Y.loc[X.index];exitday=dates.to_series().shift(-11).reindex(X.index)
pd.concat([X,Y,exitday.rename('退出日')],axis=1).to_csv('研究面板.csv')
rng=np.random.default_rng(20020)
def boot(u,obs):
 n=len(u);a=np.r_[0,np.tile(u-u.mean(),2)].cumsum();j=rng.integers(n,size=(5000,(n+59)//60));ends=j+60;ends[:,-1]=j[:,-1]+(n-1)%60+1
 dif=(a[ends]-a[j]).sum(1)/n
 return [*np.quantile(obs+dif,[.025,.975]),(1+sum(abs(dif)>=abs(obs)))/5001]
def ic(a,b):return np.corrcoef(rankdata(a),rankdata(b))[0,1]
def inference(a,b):
 n=len(a);val=ic(a,b)
 def jack(x):
  r=rankdata(x);w=r[None,:]-(r[:,None]<r[None,:])-.5*(r[:,None]==r[None,:])
  np.fill_diagonal(w,0);w-=w.sum(1)[:,None]/(n-1);np.fill_diagonal(w,0)
  return w/np.linalg.norm(w,axis=1)[:,None]
 u=(n-1)*(val-(jack(a)*jack(b)).sum(1))
 return [val,*boot(u,val)]
def pct(tr,a):
 v=np.sort(tr);return (np.searchsorted(v,a,'left')+np.searchsorted(v,a,'right'))/(2*len(v))
def holm(a):
 a=a.sort_values('p');a['Holm']=(a.p*np.arange(len(a),0,-1)).cummax().clip(upper=1);return a
out=[];yrs=[];incr=[];paths=[];quant=[];offset=[];raw=[]
for factor in X:
 for label in ['收益','风险']:
  target=label+'10';cols=list(dict.fromkeys([*X.columns[:3],factor]))
  mask=X[cols].notna().all(axis=1)&Y[target].notna()
  ps=[];signs=[]
  for year in range(2023,2027):
   start=str(year)+'-01-01';tr=mask&(exitday.fillna('9999')<start);te=mask&X.index.str.startswith(str(year))
   assert exitday[tr].max()<X.index[te].min()
   train=X.loc[tr,cols];test=X.loc[te,cols];y=Y.loc[tr,target];real=Y.loc[te,target]
   train_ic=ic(train[factor],y);sgn=1 if train_ic>=0 else -1;signs.append(sgn)
   u=np.stack([pct(train[k],train[k]) for k in cols],1);v=np.stack([pct(train[k],test[k]) for k in cols],1)
   def fit(idx):
    return make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(u[:,idx],y).predict(v[:,idx])
   base=fit([0,1,2]);pred=fit(list(range(len(cols)))) if len(cols)>3 else fit([cols.index(factor)])
   q=pct(train[factor],test[factor]);q=q if sgn>0 else 1-q
   res=pd.DataFrame(dict(因子=factor,目标=label,日期=test.index,分位=q,实际=real.values,基准=base if len(cols)>3 else y.mean(),预测=pred))
   ps.append(res);yrs.append([factor,label,year,len(y),exitday[tr].max(),len(real),train_ic,sgn,ic(q,real)])
  p=pd.concat(ps,ignore_index=True);paths.append(p)
  a=p.分位.to_numpy();y=p.实际.to_numpy();idx=X.index.get_indexer(p.日期)
  stats=inference(a,y)
  splits=[ic(a[idx%10==i],y[idx%10==i]) for i in range(10)]
  offset.append([factor,label,*splits]);yy=Y.loc[p.日期]
  ss=[]
  for n in (5,20):
   val=yy[label+str(n)];ok=val.notna().values;ss.append(ic(a[ok],val[ok]))
  for j in range(5):
   sub=yy[np.minimum((a*5).astype(int),4)==j]
   quant.append([factor,label,j+1,len(sub),sub.收益10.mean(),(sub.收益10>0).mean(),sub.风险10.mean(),(sub.风险10>=.05).mean()])
  lo=y[a<.2];hi=y[a>=.8]
  out.append([factor,label,len(y),*stats,''.join('+' if i==1 else '-' for i in signs),sum(k[-1]>0 for k in yrs[-4:]),sum(np.array(splits)>0),hi.mean(),lo.mean(),hi.mean()-lo.mean(),*ss])
  loss=(p.基准-y)**2;loss2=(p.预测-y)**2;diff=loss-loss2
  rec=[factor,label,np.sqrt(loss.mean()),np.sqrt(loss2.mean()),diff.mean()/loss.mean(),*boot(diff.values,diff.mean())]
  (incr if len(cols)>3 else raw).append(rec)
t=holm(pd.DataFrame(out,columns='因子 目标 样本 IC 下界 上界 p 方向 正年 正错位 高组 低组 差 五日IC 二十日IC'.split()))
t['通过']=(t.Holm<.05)&(t.正年>=3)&(t.正错位>=7)&(t.差>0)&t.方向.isin(['++++','----'])
def records(x,cols):return pd.DataFrame(x,columns=cols.split())
cols='因子 目标 基准RMSE 模型RMSE 误差改善 平方差下界 平方差上界 p'
for k,a in [('筛选',t),('分年',records(yrs,'因子 目标 年度 训练数 最晚退出 测试数 训练IC 方向 测试IC')),('分组',records(quant,'因子 目标 分组 数量 平均收益 上涨率 平均风险 跌幅达5比例')),('增量',holm(records(incr,cols))),('单项',records(raw,cols)),('错位',pd.DataFrame(offset,columns=['因子','目标']+list(range(10)))),('逐日',pd.concat(paths))]:
 a.to_csv(k+'.csv',index=False)
print(t.round(4).to_string(index=False))

````
