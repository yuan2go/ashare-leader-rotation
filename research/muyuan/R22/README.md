# R22 · 密集区与猪周期

[返回目录](../README.md) · [原始结果工作簿](results.xlsx) · [证据目录](manifest.tsv)

## 研究问题与验证逻辑

检验成交密集区与猪周期，保留零预测及估值反证，区分误差改善和方向可交易。

[evidence.tar.xz.000](evidence.tar.xz.000) · [evidence.tar.xz.001](evidence.tar.xz.001) · [evidence.tar.xz.002](evidence.tar.xz.002) · [evidence.tar.xz.003](evidence.tar.xz.003)

## 原始记录与判据

以下为归档材料中的口径、结果和检验摘录。数值使用底层单元格值，显示格式、图表、完整行列请查工作簿。脚本中的实际分支、窗口、费用和舍入优先于简称。

### 研究结论 · 32行 × 8列

```text

牧原股份   /   R22      成交密集区和猪周期能否帮助判断涨跌

21 项主检验均未通过。新增短期因子的预测误差均高于日线基准。

猪价与猪粮比的60日增量为正，但误差仍比零收益预测高58.81%，20只对照股均未改善。

正增量表示预测误差下降。跨股正与养殖正是家数。长期窗口的独立信息有限。

因子 | 目标 | 增量 | 不重叠数 | 正年 | 跨股正 | 养殖正 | 通过

成交密集 | 10 | -0.0118822387540389 | 86 | 1 | 1 | 0 | 否

POC迁移 | 10 | -0.033768418520135 | 86 | 0 | 4 | 1 | 否

锚定均价 | 10 | -0.0116640608690792 | 86 | 2 | 7 | 1 | 否

突破回踩 | 10 | -0.0033577064848646 | 86 | 0 | 4 | 0 | 否

首尾量 | 10 | -0.0424541720900721 | 86 | 2 | 3 | 1 | 否

连续冲击 | 10 | -0.0002997698731188 | 86 | 2 | 3 | 1 | 否

低点修复 | 10 | -0.0346993760304512 | 86 | 2 | 3 | 1 | 否

隔日保留 | 10 | -0.0160788275500365 | 86 | 0 | 3 | 1 | 否

隔夜日内 | 10 | -0.0059664970663944 | 86 | 1 | 6 | 1 | 否

猪价猪粮 | 20 | -0.0228416598472012 | 45 | 2 | 1 | 1 | 否

猪价猪粮 | 60 | 0.0353437756925411 | 15 | 4 | 0 | 0 | 否

猪价猪粮 | 120 | -0.0449772606094158 | 7 | 1 | 3 | 1 | 否

猪价猪粮 | 250 | -0.1834439081148779 | 3 | 1 | 7 | 1 | 否

母猪去化 | 20 | -0.0243755274731596 | 45 | 0 | 4 | 3 | 否

母猪去化 | 60 | -0.0512300369682081 | 15 | 1 | 7 | 3 | 否

母猪去化 | 120 | -0.0276824198595364 | 7 | 2 | 11 | 2 | 否

母猪去化 | 250 | -0.1504654238847191 | 3 | 0 | 11 | 1 | 否

毛利成本估值 | 20 | -0.3246929076078075 | 45 | 1 |  |  | 否

毛利成本估值 | 60 | -0.9596847568431144 | 15 | 2 |  |  | 否

毛利成本估值 | 120 | -2.583985243826596 | 7 | 2 |  |  | 否

毛利成本估值 | 250 | -6.131874267624482 | 3 | 0 |  |  | 否

关键日期   /   当时可见的价格与事后10日复权收益

日期 | 收盘 | POC | 平移POC | 低锚 | 高锚 | 回踩 | 10日收益

2026-09-04 | 43.97 | 39.94445440945771 | 39.74621768005781 | 41.40069423964362 | 43.63613353601718 | 0 | -0.0561131386861314

2026-10-29 | 41.15 | 41.98202303010132 | 41.77367423520308 | 41.15164398331905 | 41.43856370937664 | 0 | 0.0926016658500734

2026-11-16 | 46.3 | 41.56635943574388 | 41.77367423520308 | 43.69372376073344 | 46.18325597822857 | 0 | -0.0780604479234616

```

### 方法 · 13行 × 1列

```text

牧原股份 R22 | 成交密集区、锚定均价与猪周期

结论    12组21项主检验均未过关。9个短期组合未降低误差。猪价与猪粮比在60日降低3.53%的日线模型误差，仍落后零收益预测。保持原策略，不用于自动买卖。

口径    主检验的增量为1减新增模型均方误差与日线基准均方误差之比，正值代表误差降低。目标为交易日。基准和模型用同一训练行与评价行。零基准为始终预测零收益。实际值用复权次开到第H+1个开盘，不含交易摩擦和限价。全部是预测诊断，不能将改善幅度视为收益。

样本    牧原2016-12-09至2026-12-10，2429条有效日线。分钟2020-09-01起73008根。20只对照股分钟截止2026-08-06，含2020-07预热，合计1420800根。3个中远海特交易日的分钟开收与日线差1分，按上轮同样的1.1分容差保留。牧原完全相符。逐股滚动重训，行业和时间相关，固定样本有幸存偏差。牧原历史已重复研究。20股使用本股价格和共用的猪周期数据，非养殖股仅为负对照，分部财务指标仅检验牧原。

统计    训练标签的退出日严格早于每个测试年首日。正错位比例为每隔H个有效样本抽一条、H个起点中增量正的比例，抽样之间相关。不重叠数用真实退出日贪心筛选。上下界为未校正区间。块数不足的长期项目p在代码中按1占位，不解释为显著性结论。十年不等于十年样本外。120和250日尤其缺少独立窗口。跨股正为增量正值家数，养殖正单列5股。

成交密集    以五分钟线开收均价近似全根成交价，在复权价格上按1%等比格累计过去20日成交量。POC为最大量格的几何中心，平移版把格界移动半格。下方占比直接按开收均价计算。价位表换回当天未复权尺度，面板中POC为复权值。回踩1为突破后回踩，-1为跌破后反抽，0为无信号。守住字段表示两种格界的信号相同。5分钟估算不代表真实成交分布，不能确认机构身份或成本。

锚点    每日使用当时最近20日内日低最低日和日高最高日作为两个起点，累计到当天。不存在事后确认的未来高低点。低点修复采用收盘触碰，连续多根可多次计入，无触碰修复比例记0。隔日保留在冲击次日收盘才进入因子。隔夜日内从10日对数收益拆分。

财务    巨潮资讯2015年半年报至2026年半年报23期，从生猪分产品行提取累计收入与营业成本。下半年由年报减半年报，按年报公告时点后生效。总成本同比受销量变化影响，非每公斤成本。毛利不含期间费用，不是净利润。能繁母猪存栏27期按公布日期后生效，来源见sow_releases.csv。猪价和猪粮比最近4期变化，按发布后使用并限制时效，来自R21。PB为上轮按公开时点股本和归母权益计算的756交易日历史分位，再延后1日。

探索    全比较中版本主为预设组合，其余为拆分或半格。估值反证额外要求3年价格排名可用，因此训练期与全比较的单PB口径不同。估值首次用测试期首日已处于低20%或此后由外进入，保留不重叠60日窗口。历史日线模型长周期预测偏乐观，训练期包含牧原早期上涨行情，未证明原因。估值分组按历史分位固定分箱，没有按事后样本等分。零收益对照属于事后诊断。

复现    Python 3.12安装requirements.txt，解压后运行 bash repeat.sh 和 python report22.py。verify22验证核心结果。21个npz存放预处理的复权五分钟开收、量与日期，离线可跑。prep22.py仅用于从原R18目录重建，需要DuckDB。download.py与extract.py供核对财报来源，离线使用生猪分部.csv已足够。其他股分钟为neigezhu/china-a-share-1min-ohlcv版本ba589a11534825044fe5a6b84838f50ba8d8d188，日线为CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399，牧原见data_notes.md。模型与原账户代码隔离。

R22 历史开发，截止2026-12-10，非前瞻。方向预测优先。日线基准为5日和60日收益、20日和5日收益标准差、5日日内高低对数差均值。日线2016-12-09起，分钟2020-09-01起，其他20股分钟截止2026-08-06。2023至26按年扩展训练，标签次开至第H+1日开，训练要求退出日期早于测试年，至少180行。按训练分位标准化后岭回归alpha10。主指标为加入因子组后均方误差降幅，不按结果选方向。配对循环块5000次，块长max(60,2H)，双侧，H大于等于120只作描述，少于10个块不准入。1至9预测10日收益，10至12预测20/60/120/250日收益。全部21项统一Holm，检验不足按1。要求正增量、校正p<.05、至少3年改善，1至9还需至少12只改善，10、11至少3只养殖股改善，12只做公司研究。长期另按每H日错位检查。禁止按案例调参。

1 20日5分钟开收均价，按等比1%价格格分配整根成交量，收盘下方成交量比例和最密格占比。价格复权后计算，格宽半格平移作反证。2 POC五日迁移幅度及现价偏离。3 以近20日最低日低价、最高日高价各自所在日为起点的量加权均价偏离。4 昨收上穿前一日之前计算的POC，今低触及锚价上方1%内且收盘守住，反向跌破回抽对称编码。5 首尾各一小时量占比五日均值。6 同向连续成交冲击以同一半日相邻两根同向且均放量过前20日同槽中位数的有符号对数收益五日和。7 前五日低点上方0.5%内的五分钟触碰数、随后6根内恢复1%的比例，限前42根，滚动5日。8 前一日最大相对量冲击至今日收盘的净变动、冲击至当日收盘后被反转的部分，要求前42根内相对放量至少2倍，五日均值。9 10日隔夜和日内对数收益分列。

10 猪价和猪粮比最近4期变化。11 季度能繁母猪存栏环比及环比变化，严格晚于公告，超150天失效。12 生猪半年毛利率、成本同比和历史3年PB分位，严格按发布时间，PB延后一天，报告超260天失效。同业缺乏同口径分产品数据，不拿牧原财务冒充其他股票。跨股逐股按相同算法训练。关注日期和单项拆分仅描述。

```

### 生猪毛利图 · 1行 × 1列

```text

```

### 主检验 · 22行 × 20列

```text

编号 | 因子 | 目标 | 版本 | 样本 | 不重叠数 | 不重叠增量 | 增量 | 基准RMSE | 新RMSE | 正年 | 正错位比例 | 跨股正 | 中位增量 | 养殖正 | 下界 | 上界 | p | Holm | 通过

1 | 成交密集 | 10 | 主 | 943 | 86 | -0.0128776154022431 | -0.0118822387540389 | 0.0602966812454423 | 0.0606538531594481 | 1 | 0.1 | 1 | -0.0140434464344781 | 0 | -0.0427869915969346 | 0.014091401827793 | 0.4245150969806038 | 1 | False

2 | POC迁移 | 10 | 主 | 943 | 86 | -0.0235769071706453 | -0.033768418520135 | 0.0603385345677645 | 0.061348844681425 | 0 | 0 | 4 | -0.0067761236851838 | 1 | -0.0653854290365294 | -0.0056772184863727 | 0.0273945210957808 | 0.4931013797240551 | False

```

### 零基准 · 53行 × 9列

```text

编号 | 因子 | 目标 | 版本 | 样本 | 实际均值 | 预测均值 | 基准对零 | 模型对零

1 | 成交密集 | 10 | 主 | 943 | 0.0012856638877774 | -0.0007044097974305 | -0.0522952792872311 | -0.0647989030354692

1 | 成交密集 | 10 | 半格 | 943 | 0.0012856638877774 | -0.0006810512503283 | -0.0522952792872311 | -0.07784608265135

```

### 事件 · 7行 × 7列

```text

划分 | 方向 | 次数 | 同格信号率 | 均值 | 中位数 | 上涨率

回踩 | 1 | 27 | 0.3333333333333333 | 0.006903976551515 | -0.0013525698827774 | 0.4814814814814814

回踩 | -1 | 40 | 0.425 | 0.019002506968648 | 0.01084158632691 | 0.575

```

### 价位 · 944行 × 11列

```text

date | 收盘 | POC | POC平移 | 迁移 | 低锚均价 | 高锚均价 | 回踩 | 回踩平移 | 守住 | ret10

2023-01-03 | 47.44 | 48.29940795625861 | 49.02570729595175 | 0 | 48.11765578485911 | 48.44973287563455 | 0 | 0 | True | 0.0426160337552743

2023-01-04 | 47.46 | 48.29940795625861 | 49.02570729595175 | 0 | 48.06045748823378 | 48.41323483659403 | 0 | 0 | True | 0.0167539267015706

```

### 生猪分部 · 24行 × 10列

```text

报告期 | 公告 | 累计收入 | 累计成本 | 披露毛利率 | 半年收入 | 半年成本 | 半年毛利 | 半年毛利率 | 链接

2015-06-30 | 2015-07-28 | 1124571310.65 | 1004244178.62 | 0.107 | 1124571310.65 | 1004244178.62 | 120327132.0300001 | 0.1069982231366468 | https://static.cninfo.com.cn/finalpage/2015-07-28/1201352726.PDF

2015-12-31 | 2016-02-25 | 3002995668.79 | 2263875472.92 | 0.2460999999999999 | 1878424358.14 | 1259631294.3 | 618793063.8399997 | 0.3294213371746964 | https://static.cninfo.com.cn/finalpage/2016-02-25/1201997101.PDF

```

### 估值首次 · 6行 × 4列

```text

信号 | 退出 | PB分位 | 收益

2023-01-03 | 2023-04-06 | 0.1388888888888889 | 0.0630801687763713

2023-04-11 | 2023-07-12 | 0.1970899470899471 | -0.1454730417090538

```

### 估值分组 · 56行 × 7列

```text

名称 | 天数 | 分组 | 天数样本 | 均值 | 中位数 | 上涨率

牧原股份 | 20 | 1 | 542 | 0.0115010806712685 | 0.0207755028067455 | 0.5830258302583026

牧原股份 | 20 | 2 | 225 | -0.0054305338765568 | -0.0021659085986571 | 0.4666666666666667

```

### 估值反证 · 37行 × 9列

```text

名称 | 天数 | 变量 | 数量 | 对基准改善 | 对零预测改善 | PB相关 | 价格相关 | MSE

牧原股份 | 20 | PB | 933 | 0.0137182173313089 | -0.1068322703353807 | -0.2409939324893183 | 0.8134968009262306 | 0.0073346889707767

牧原股份 | 20 | 长期价格 | 933 | 0.0076213794822876 | -0.1136743077701993 | -0.2409939324893183 | 0.8134968009262306 | 0.0073800293695487

```

### 年度 · 199行 × 7列

```text

编号 | 因子 | 目标 | 版本 | 年 | 样本 | 增量

1 | 成交密集 | 10 | 主 | 2023 | 242 | -0.0771154597442467

1 | 成交密集 | 10 | 主 | 2024 | 242 | -0.010277661479114

```

### 全比较 · 53行 × 18列

```text

编号 | 因子 | 目标 | 版本 | 样本 | 不重叠数 | 不重叠增量 | 增量 | 基准RMSE | 新RMSE | 正年 | 正错位比例 | 跨股正 | 中位增量 | 养殖正 | 下界 | 上界 | p

1 | 成交密集 | 10 | 主 | 943 | 86 | -0.0128776154022431 | -0.0118822387540389 | 0.0602966812454423 | 0.0606538531594481 | 1 | 0.1 | 1 | -0.0140434464344781 | 0 | -0.0427869915969346 | 0.014091401827793 | 0.4245150969806038

1 | 成交密集 | 10 | 半格 | 943 | 86 | -0.0362602616524752 | -0.024281020609943 | 0.0602966812454423 | 0.0610243232443599 | 1 | 0 | 3 | -0.0118713708096983 | 0 | -0.0566117079651184 | 0.0014702808391505 | 0.1023795240951809

```

### 迁移 · 453行 × 11列

```text

编号 | 因子 | 目标 | 版本 | 名称 | 行业 | 样本 | 首日 | 末日 | 增量 | 正年

1 | 成交密集 | 10 | 主 | 上港集团 | 港口 | 859 | 2023-01-03 | 2026-07-22 | -0.0509648045344934 | 0

1 | 成交密集 | 10 | 主 | 中国神华 | 煤炭 | 849 | 2023-01-03 | 2026-07-22 | -0.0025195382878639 | 2

```

### 质检 · 22行 × 4列

```text

代码 | 交易日 | 开收偏差天数 | 最大偏差元

002714 | 1521 | 0 | 1.4210854715202e-14

300498 | 1481 | 0 | 3.552713678800501e-15

```

### 面板22 · 2430行 × 46列

```text

date | r5 | r60 | sd20 | sd5 | range5 | 隔夜 | 日内 | 现货 | 猪粮比 | 存栏变化 | 存栏加速度 | 半年毛利率 | 成本同比 | PB分位 | ret10 | end10 | ret20 | end20 | ret60 | end60 | ret120 | end120 | ret250 | end250 | POC | 密集度 | 下方占比 | 距低锚 | 距高锚 | 迁移 | 偏离 | 回踩 | POC平移 | 密集度平移 | 下方占比平移 | 迁移平移 | 偏离平移 | 回踩平移 | 首量 | 尾量 | 连续 | 触点 | 修复 | 持续 | 回吐

2016-12-09 | 0.0161877782274382 | -0.0379310344827586 | 0.0081945001073912 | 0.0045131670094185 | 0.0112347430766763 | 0.0055533737174632 | 0.0028449959813679 |  |  |  |  | 0.5138714549370416 | 0.105108909603091 | 0.0639013452914798 | -0.051792828685259 | 2016-12-26 | -0.0613545816733069 | 2017-01-10 | 0.0577689243027887 | 2017-03-14 | 0.0179282868525896 | 2017-06-13 | 1.102097018907103 | 2017-12-19

2016-12-12 | -0.0052525252525252 | -0.0559815950920244 | 0.0084471581570989 | 0.0112543256722185 | 0.0117783350341262 | 0.0015471053095089 | -0.024038013169403 |  |  |  |  | 0.5138714549370416 | 0.105108909603091 | 0.0536912751677852 | -0.0444983818770224 | 2016-12-27 | -0.0380258899676374 | 2017-01-11 | 0.0671521035598705 | 2017-03-15 | 0.0457119741100324 | 2017-06-14 | 1.170025734204761 | 2017-12-20

```

### 牧原预测 · 44919行 × 15列

```text

日期 | 编号 | 因子 | 目标 | 版本 | 训练 | 最晚退出 | 退出 | 实际 | 基准 | 预测 | 名称 | 行业 | l0 | l1

2023-01-03 | 1 | 成交密集 | 10 | 主 | 537 | 2022-12-30 | 2023-01-18 | 0.0426160337552743 | 0.0101356971374222 | 0.012897409701525 | 牧原股份 | 牧原 | 0.0010549722668089 | 0.000883196615648

2023-01-04 | 1 | 成交密集 | 10 | 主 | 537 | 2022-12-30 | 2023-01-19 | 0.0167539267015706 | 0.0113012700749459 | 0.0109733048656347 | 牧原股份 | 牧原 | 2.973146428787424e-05 | 3.341558881009892e-05

```

## 来源与复核

原研究包 `Muyuan_R22.zip` SHA256 `e7e030f513ab28584eed2c8202eab1d1584fd0967a874db75b79e1243e515460`

原表 `Muyuan_R22.xlsx` SHA256 `3ba138e410ead70f2d42b06c786604fc57ff2433e415e8d3c6e715e953cdda3e`

输入标为 external，仅保留校验清单。研究代码、模拟输出及协议在证据包内保持相对路径。另见下方可全文检索的计算式。

## 研究协议、口径和原始说明

### README22.txt

````text
牧原股份 R22 | 成交密集区、锚定均价与猪周期
结论    12组21项主检验均未过关。9个短期组合未降低误差。猪价与猪粮比在60日降低3.53%的日线模型误差，仍落后零收益预测。保持原策略，不用于自动买卖。
口径    主检验的增量为1减新增模型均方误差与日线基准均方误差之比，正值代表误差降低。目标为交易日。基准和模型用同一训练行与评价行。零基准为始终预测零收益。实际值用复权次开到第H+1个开盘，不含交易摩擦和限价。全部是预测诊断，不能将改善幅度视为收益。
样本    牧原2016-12-09至2026-12-10，2429条有效日线。分钟2020-09-01起73008根。20只对照股分钟截止2026-08-06，含2020-07预热，合计1420800根。3个中远海特交易日的分钟开收与日线差1分，按上轮同样的1.1分容差保留。牧原完全相符。逐股滚动重训，行业和时间相关，固定样本有幸存偏差。牧原历史已重复研究。20股使用本股价格和共用的猪周期数据，非养殖股仅为负对照，分部财务指标仅检验牧原。
统计    训练标签的退出日严格早于每个测试年首日。正错位比例为每隔H个有效样本抽一条、H个起点中增量正的比例，抽样之间相关。不重叠数用真实退出日贪心筛选。上下界为未校正区间。块数不足的长期项目p在代码中按1占位，不解释为显著性结论。十年不等于十年样本外。120和250日尤其缺少独立窗口。跨股正为增量正值家数，养殖正单列5股。
成交密集    以五分钟线开收均价近似全根成交价，在复权价格上按1%等比格累计过去20日成交量。POC为最大量格的几何中心，平移版把格界移动半格。下方占比直接按开收均价计算。价位表换回当天未复权尺度，面板中POC为复权值。回踩1为突破后回踩，-1为跌破后反抽，0为无信号。守住字段表示两种格界的信号相同。5分钟估算不代表真实成交分布，不能确认机构身份或成本。
锚点    每日使用当时最近20日内日低最低日和日高最高日作为两个起点，累计到当天。不存在事后确认的未来高低点。低点修复采用收盘触碰，连续多根可多次计入，无触碰修复比例记0。隔日保留在冲击次日收盘才进入因子。隔夜日内从10日对数收益拆分。
财务    巨潮资讯2015年半年报至2026年半年报23期，从生猪分产品行提取累计收入与营业成本。下半年由年报减半年报，按年报公告时点后生效。总成本同比受销量变化影响，非每公斤成本。毛利不含期间费用，不是净利润。能繁母猪存栏27期按公布日期后生效，来源见sow_releases.csv。猪价和猪粮比最近4期变化，按发布后使用并限制时效，来自R21。PB为上轮按公开时点股本和归母权益计算的756交易日历史分位，再延后1日。
探索    全比较中版本主为预设组合，其余为拆分或半格。估值反证额外要求3年价格排名可用，因此训练期与全比较的单PB口径不同。估值首次用测试期首日已处于低20%或此后由外进入，保留不重叠60日窗口。历史日线模型长周期预测偏乐观，训练期包含牧原早期上涨行情，未证明原因。估值分组按历史分位固定分箱，没有按事后样本等分。零收益对照属于事后诊断。
复现    Python 3.12安装requirements.txt，解压后运行 bash repeat.sh 和 python report22.py。verify22验证核心结果。21个npz存放预处理的复权五分钟开收、量与日期，离线可跑。prep22.py仅用于从原R18目录重建，需要DuckDB。download.py与extract.py供核对财报来源，离线使用生猪分部.csv已足够。其他股分钟为neigezhu/china-a-share-1min-ohlcv版本ba589a11534825044fe5a6b84838f50ba8d8d188，日线为CryUshio/ashare-market-base版本aca15d635487af438d73de9f90e82666900d7399，牧原见data_notes.md。模型与原账户代码隔离。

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

### protocol22.txt

````text
R22 历史开发，截止2026-12-10，非前瞻。方向预测优先。日线基准为5日和60日收益、20日和5日收益标准差、5日日内高低对数差均值。日线2016-12-09起，分钟2020-09-01起，其他20股分钟截止2026-08-06。2023至26按年扩展训练，标签次开至第H+1日开，训练要求退出日期早于测试年，至少180行。按训练分位标准化后岭回归alpha10。主指标为加入因子组后均方误差降幅，不按结果选方向。配对循环块5000次，块长max(60,2H)，双侧，H大于等于120只作描述，少于10个块不准入。1至9预测10日收益，10至12预测20/60/120/250日收益。全部21项统一Holm，检验不足按1。要求正增量、校正p<.05、至少3年改善，1至9还需至少12只改善，10、11至少3只养殖股改善，12只做公司研究。长期另按每H日错位检查。禁止按案例调参。
1 20日5分钟开收均价，按等比1%价格格分配整根成交量，收盘下方成交量比例和最密格占比。价格复权后计算，格宽半格平移作反证。2 POC五日迁移幅度及现价偏离。3 以近20日最低日低价、最高日高价各自所在日为起点的量加权均价偏离。4 昨收上穿前一日之前计算的POC，今低触及锚价上方1%内且收盘守住，反向跌破回抽对称编码。5 首尾各一小时量占比五日均值。6 同向连续成交冲击以同一半日相邻两根同向且均放量过前20日同槽中位数的有符号对数收益五日和。7 前五日低点上方0.5%内的五分钟触碰数、随后6根内恢复1%的比例，限前42根，滚动5日。8 前一日最大相对量冲击至今日收盘的净变动、冲击至当日收盘后被反转的部分，要求前42根内相对放量至少2倍，五日均值。9 10日隔夜和日内对数收益分列。
10 猪价和猪粮比最近4期变化。11 季度能繁母猪存栏环比及环比变化，严格晚于公告，超150天失效。12 生猪半年毛利率、成本同比和历史3年PB分位，严格按发布时间，PB延后一天，报告超260天失效。同业缺乏同口径分产品数据，不拿牧原财务冒充其他股票。跨股逐股按相同算法训练。关注日期和单项拆分仅描述。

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

### audit22.py

````python
import pandas as pd,numpy as np
p=pd.read_csv('面板22.csv',index_col=0);x=p.loc['2023':].dropna(subset=['ret60'])
s=x.PB分位<.2
rows=[];end=''
for i in np.flatnonzero(s&~s.shift(fill_value=False)):
 t=x.index[i]
 if t>=end:
  end=x.end60.iloc[i];rows.append([t,end,x.PB分位.iloc[i],x.ret60.iloc[i]])
z=pd.DataFrame(rows,columns='信号 退出 PB分位 收益'.split());print(z, z.收益.mean());z.to_csv('估值首次.csv',index=False)
q=pd.read_csv('牧原预测.csv')
g=q[(q.编号==10)&(q.目标==60)&(q.版本=='主')]
print('pig',1-g.l1.mean()/(g.实际**2).mean(),g.预测.mean(),g.实际.mean())
rows=[]
for (i,n,h,t),g in q.groupby(['编号','因子','目标','版本']):
 rows.append([i,n,h,t,len(g),g.实际.mean(),g.预测.mean(),1-g.l0.mean()/(g.实际**2).mean(),1-g.l1.mean()/(g.实际**2).mean()])
v=pd.DataFrame(rows,columns='编号 因子 目标 版本 样本 实际均值 预测均值 基准对零 模型对零'.split())
v.to_csv('零基准.csv',index=False);print(v[v.版本=='主'].round(3).to_string(index=False))

````

### download.py

````python
from pathlib import Path
Path('raw').mkdir(exist_ok=True)
from pathlib import Path
import csv,concurrent.futures
SAVE=Path('raw')
from urllib.request import urlopen,Request
import subprocess
def pdf(r):
    c,p=r['code'],r['report_date']
    out=SAVE/f'{c}_{p}.pdf'
    text=out.with_suffix('.txt')
    if text.exists():
        return
    try:
        if not out.exists():
            with urlopen(Request(r['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=18) as f: b=f.read()
            if not b.startswith(b'%PDF'):
                raise ValueError('Not PDF')
            out.write_bytes(b)
        subprocess.run(['pdftotext','-layout',str(out),str(text)],timeout=18,check=True)
    except Exception as e: print('PDF error',c,p,str(e),flush=True)

list(concurrent.futures.ThreadPoolExecutor(5).map(pdf,[r for r in csv.DictReader(open('index.csv')) if r['report_date']>='2015' and r['report_date'].endswith(('06-30','12-31'))]))

````

### eval22.py

````python
import numpy as np,pandas as pd
rng=np.random.default_rng(2200)
a=pd.read_csv('预测22.csv.gz')
assert (a.最晚退出<a.日期).all() and a.名称.nunique()==21
a['l0']=(a.基准-a.实际)**2;a['l1']=(a.预测-a.实际)**2
m=a[a.行业=='牧原'];m.to_csv('牧原预测.csv',index=False)
def skill(g):return 1-g.l1.sum()/g.l0.sum()
def write(x,cols,n):
 df=pd.DataFrame(x,columns=cols.split());df.to_csv(n+'.csv',index=False);return df
def test(g,h):
 v=((g.l0-g.l1)/g.l0.mean()).values;N=len(v);B=max(60,2*h)
 if N<10*B or h>=120:return [np.nan,np.nan,1.]
 cs=np.r_[0,np.tile(v-v.mean(),2)].cumsum();j=rng.integers(N,size=(5000,(N+B-1)//B));k=j+B;k[:,-1]=j[:,-1]+(N-1)%B+1
 z=(cs[k]-cs[j]).sum(1)/N
 return [*np.quantile(v.mean()+z,[.025,.975]),(1+sum(abs(z)>=abs(v.mean())))/5001]
keys=['编号','因子','目标','版本'];rows=[];annual=[]
for key,g in a.groupby(keys+['名称','行业']):
 h=key[2];v=[]
 for yr,gg in g.groupby(g.日期.str[:4]):
  v.append(skill(gg))
  if key[-1]=='牧原':annual.append([*key[:4],yr,len(gg),v[-1]])
 rows.append([*key,len(g),g.日期.min(),g.日期.max(),skill(g),sum(np.array(v)>0)])
tab=write(rows,'编号 因子 目标 版本 名称 行业 样本 首日 末日 增量 正年','迁移')
write(annual,'编号 因子 目标 版本 年 样本 增量','年度')
x=tab[tab.行业!='牧原'];rows=[]
for key,g in m.groupby(keys):
 i,n,h,tag=key
 s=x[(x.编号==i)&(x.目标==h)&(x.版本==tag)];farm=s[s.行业=='养殖']
 offs=[skill(g.iloc[j::h]) for j in range(h) if len(g.iloc[j::h])]
 # greedy nonoverlap on actual dates (including where inputs are missing)
 kept=[];end=''
 for p in g.itertuples():
  if p.日期>=end:kept.append(p.Index);end=p.退出
 rows.append([i,n,h,tag,len(g),len(kept),skill(g.loc[kept]),skill(g),np.sqrt(g.l0.mean()),np.sqrt(g.l1.mean()),sum(skill(q)>0 for _,q in g.groupby(g.日期.str[:4])),np.mean(np.array(offs)>0),sum(s.增量>0) if len(s) else None,s.增量.median(),sum(farm.增量>0) if len(farm) else None,*test(g,h)])
df=write(rows,'编号 因子 目标 版本 样本 不重叠数 不重叠增量 增量 基准RMSE 新RMSE 正年 正错位比例 跨股正 中位增量 养殖正 下界 上界 p','全比较')
r=df[df.版本=='主'].copy().sort_values('p');assert len(r)==21
r['Holm']=(r.p*np.arange(21,0,-1)).cummax().clip(upper=1)
r['通过']=(r.Holm<.05)&(r.增量>0)&(r.正年>=3)&np.where(r.编号<=9,r.跨股正>=12,np.where(r.编号<=11,r.养殖正>=3,True))
r=r.sort_values(['编号','目标']);r.to_csv('主检验.csv',index=False)
print(r[['因子','目标','增量','不重叠数','正年','跨股正','养殖正','p','Holm']].round(4).to_string(index=False))
print(df.query('版本=="半格"')[['因子','增量','跨股正']])
panel=pd.read_csv('面板22.csv',index_col=0);data=pd.read_csv('data.csv',index_col=0)
q=panel.loc['2023':].dropna(subset=['ret10']).copy()
for c in ['POC','POC平移']:q[c]=q[c]/data.factor
q['收盘']=data.close;q['低锚均价']=q.收盘/(1+q.距低锚);q['高锚均价']=q.收盘/(1+q.距高锚)
q['守住']=q.回踩==q.回踩平移
q=q['收盘 POC POC平移 迁移 低锚均价 高锚均价 回踩 回踩平移 守住 ret10'.split()]
q.to_csv('价位.csv')
rows=[]
for tag in ['回踩','回踩平移']:
 for k in [1,-1,0]:
  s=q[q[tag]==k];rows.append([tag,k,len(s),s.守住.mean(),s.ret10.mean(),s.ret10.median(),s.ret10.gt(0).mean()])
print(write(rows,'划分 方向 次数 同格信号率 均值 中位数 上涨率','事件').round(4))
print(q.loc[['2026-09-04','2026-10-29','2026-11-16']])

````

### extra22.py

````python
from run22 import *
from scipy.stats import spearmanr
rows=[];bins=[]
for code,name in [('002714','牧原股份'),('300498','温氏股份'),('000876','新希望')]:
 f=features(code)
 if code!='002714':
  d=raw[raw.code==code].set_index('dt').sort_index().loc[:'2026-08-06']
  f['PB分位']=pd.read_csv('daily_pit_pb_'+code+'.csv',index_col='date').pb3_close.reindex(d.index).shift()/100
  c=d.c*d.f
 else:c=pd.read_csv('data.csv',index_col=0);c=c.close*c.factor
 f['长期价格']=c.rolling(756,min_periods=504).rank(pct=True)
 for h in [20,60,120,250]:
  x=f.dropna(subset=['长期价格','PB分位'])
  for tag,cols in [('PB',['PB分位']),('长期价格',['长期价格']),('两者',['长期价格','PB分位'])]:
   z=run(x,12,h,cols,tag)
   z['分位']=x.loc[z.日期,'PB分位'].values;z['价格']=x.loc[z.日期,'长期价格'].values
   loss=(z.预测-z.实际)**2;base0=(z.基准-z.实际)**2
   rows.append([name,h,tag,len(z),1-loss.mean()/base0.mean(),1-loss.mean()/(z.实际**2).mean(),spearmanr(z.实际,z.分位).statistic,spearmanr(z.分位,z.价格).statistic,loss.mean()])
   if tag=='PB':
    for l,g in z.groupby(np.minimum((z.分位*5).astype(int),4)):
     bins.append([name,h,l+1,len(g),g.实际.mean(),g.实际.median(),(g.实际>0).mean()])
out=pd.DataFrame(rows,columns='名称 天数 变量 数量 对基准改善 对零预测改善 PB相关 价格相关 MSE'.split());out.to_csv('估值反证.csv',index=False)
b=pd.DataFrame(bins,columns='名称 天数 分组 天数样本 均值 中位数 上涨率'.split());b.to_csv('估值分组.csv',index=False)
print(out[(out.名称=='牧原股份')|(out.变量=='PB')].round(4).to_string(index=False));print(b.query("名称=='牧原股份' and 天数==60"))

````

### extract.py

````python
import re,pandas as pd,pathlib
df=pd.read_csv('index.csv');rows=[]
for a in df.itertuples():
 if a.report_date<'2015' or a.report_date[5:] not in ['06-30','12-31']:continue
 s=pathlib.Path('raw/002714_'+a.report_date+'.txt').read_text()
 m=re.search(r'^ *生猪 +([\d,.]+) +([\d,.]+) +(-?[\d.]+)%',s,re.M)
 rev,cost,rate=[float(v.replace(',','')) for v in m.groups()]
 assert abs(1-cost/rev-rate/100)<.000051
 if a.report_date.endswith('06-30'):first=(rev,cost);r,c=first
 else:r,c=rev-first[0],cost-first[1]
 rows.append([a.report_date,a.ann_date,rev,cost,rate/100,r,c,r-c,1-c/r,a.url])
x=pd.DataFrame(rows,columns='报告期 公告 累计收入 累计成本 披露毛利率 半年收入 半年成本 半年毛利 半年毛利率 链接'.split())
assert len(x)==23 and x.报告期.is_monotonic_increasing
x.to_csv('生猪分部.csv',index=False)

````

### prep22.py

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
 adj=d.f.loc[dt].values[:,None];out.append(pd.DataFrame(dict(code=code,dt=dt)))
 np.savez_compressed(code+'.npz',o=o*adj,c=c*adj,v=v,dt=dt.to_numpy(str))

````

### qc.py

````python
from run22 import *
q=[]
for code in ['002714']+[s[:6] for s in open('universe.csv')]:
 a=pd.read_csv('data.csv',index_col=0).rename(columns={'open':'o','close':'c','factor':'f'}) if code=='002714' else raw[raw.code==code].set_index('dt')
 m=np.load(code+'.npz');s=a.loc[m['dt']];diff=np.maximum((s.c-m['c'][:,-1]/s.f).abs(),(s.o-m['o'][:,0]/s.f).abs())
 q.append([code,len(s),sum(diff>.00001),diff.max()])
q=pd.DataFrame(q,columns=['代码','交易日','开收偏差天数','最大偏差元']);print(q[q.开收偏差天数>0]);q.to_csv('质检.csv',index=False)

````

### repeat.sh

````text
set -eu
export OPENBLAS_NUM_THREADS=1
python run22.py
python eval22.py
python qc.py
python extra22.py
python audit22.py
sha256sum -c verify22

````

### report22.py

````python
import pandas as pd,xlsxwriter as xl
w=xl.Workbook('Muyuan_R22.xlsx')
def head(bg,size=11):return w.add_format(dict(bold=True,bg_color=bg,font_color='white',font_size=size,valign='vcenter'))
nav=head('#153757',15);teal=head('#106D69')
pct=w.add_format({'num_format':'0.00%;[Red]-0.00%;0.00%'});num=w.add_format({'num_format':'0.0000'});money=w.add_format({'num_format':'#,##0.00'})
s=w.add_worksheet('研究结论');s.set_column(0,7,16);s.hide_gridlines(2)
def line(i,t,f=None):
 s.set_row(i,26);s.merge_range(i,0,i,7,t,f)
line(0,'牧原股份   /   R22      成交密集区和猪周期能否帮助判断涨跌',nav)
line(1,'21 项主检验均未通过。新增短期因子的预测误差均高于日线基准。')
line(2,'猪价与猪粮比的60日增量为正，但误差仍比零收益预测高58.81%，20只对照股均未改善。')
line(3,'正增量表示预测误差下降。跨股正与养殖正是家数。长期窗口的独立信息有限。',teal)
a=pd.read_csv('主检验.csv');cols='因子 目标 增量 不重叠数 正年 跨股正 养殖正 通过'.split();s.write_row(4,0,cols,teal)
for i,row in enumerate(a[cols].values,5):
 for j,v in enumerate(row):
  if not pd.isna(v):s.write(i,j,('是' if v else '否') if j==7 else v,pct if j==2 else None)
line(27,'关键日期   /   当时可见的价格与事后10日复权收益',teal)
x=pd.read_csv('价位.csv');x=x[x.date.isin(['2026-09-04','2026-10-29','2026-11-16'])]
s.write_row(28,0,['日期','收盘','POC','平移POC','低锚','高锚','回踩','10日收益'],teal)
for i,row in enumerate(x[['date','收盘','POC','POC平移','低锚均价','高锚均价','回踩','ret10']].values,29):
 for j,v in enumerate(row):s.write(i,j,v,pct if j==7 else money if j and j!=6 else None)
s.freeze_panes(5,1)
s=w.add_worksheet('方法');s.set_column(0,0,126);wrap=w.add_format({'text_wrap':True,'valign':'vcenter'})
for i,t in enumerate(open('README22.txt').read().splitlines()+open('protocol22.txt').read().splitlines()):s.set_row(i,135);s.write(i,0,t,wrap)
g=w.add_worksheet('生猪毛利图')
for name in '主检验 零基准 事件 价位 生猪分部 估值首次 估值分组 估值反证 年度 全比较 迁移 质检 面板22 牧原预测'.split():
 a=pd.read_csv(name+'.csv',dtype={'代码':str});s=w.add_worksheet(name);s.freeze_panes(1,2);s.write_row(0,0,a.columns.tolist(),teal);s.set_row(0,26);s.autofilter(0,0,len(a),len(a.columns)-1)
 for j,c in enumerate(a):
  fm=pct if c in '增量 不重叠增量 正错位比例 中位增量 下界 上界 迁移 同格信号率 均值 中位数 上涨率 基准对零 模型对零 实际均值 预测均值 披露毛利率 半年毛利率 对基准改善 对零预测改善 PB分位 收益 实际 预测 基准 ret10 ret20 ret60 ret120 ret250'.split() else money if c in '累计收入 累计成本 半年收入 半年成本 半年毛利'.split() else num if a[c].dtype.kind=='f' else None
  s.set_column(j,j,23 if fm==money else 16,fm);s.write_column(1,j,a[c].astype(object).where(a[c].notna(),None).tolist())
 if name=='生猪分部':
  chart=w.add_chart({'type':'column'});chart.add_series({'categories':[name,1,0,len(a),0],'values':[name,1,8,len(a),8],'fill':{'color':'#137D73'},'invert_if_negative':True,'invert_if_negative_color':'#BA5731'})
  chart.set_title({'name':'牧原生猪分产品半年毛利率'});chart.set_y_axis({'num_format':'0%'});chart.set_x_axis({'label_position':'low'});chart.set_size({'width':950,'height':440});chart.set_legend({'none':True});g.insert_chart('A1',chart)
w.close()

````

### run22.py

````python
import pandas as pd,numpy as np,hashlib
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
for lock in ['lock22','minlock']:
 for s in open(lock):
  h,p=s.split();assert hashlib.sha256(open(p,'rb').read()).hexdigest()==h
raw=pd.read_csv('assets.csv.gz',dtype={'code':str})
hog=pd.read_csv('猪周期.csv',index_col=0)[['现货','猪粮比']]
sow=pd.read_csv('sow_releases.csv');sow['存栏变化']=sow.sow_10k.pct_change();sow['存栏加速度']=sow.存栏变化.diff()
seg=pd.read_csv('生猪分部.csv');seg['成本同比']=seg.半年成本.pct_change(2)
pb=pd.read_csv('pb.csv',index_col='date')
def align(ix,d,key,cols,n):
 a=pd.merge_asof(pd.DataFrame({'asof':pd.to_datetime(ix)}),d.assign(known=pd.to_datetime(d[key])),left_on='asof',right_on='known',allow_exact_matches=False,tolerance=pd.Timedelta(days=n))
 return a[cols].set_axis(ix)
names=['成交密集','POC迁移','锚定均价','突破回踩','首尾量','连续冲击','低点修复','隔日保留','隔夜日内','猪价猪粮','母猪去化','毛利成本估值']
groups=[['下方占比','密集度'],['迁移','偏离'],['距低锚','距高锚'],['回踩'],['首量','尾量'],['连续'],['触点','修复'],['持续','回吐'],['隔夜','日内'],['现货','猪粮比'],['存栏变化','存栏加速度'],['半年毛利率','成本同比','PB分位']]
base=['r5','r60','sd20','sd5','range5']
def features(code):
 main=code=='002714'
 d=pd.read_csv('data.csv',index_col=0).rename(columns={'open':'o','close':'c','factor':'f','high':'h','low':'l'}).loc[:'2026-12-10'] if main else raw[raw.code==code].set_index('dt').sort_index().loc[:'2026-08-06']
 ix=d.index;C=d.c*d.f;O=d.o*d.f;L=d.l*d.f;H=d.h*d.f
 f=pd.DataFrame(dict(r5=C.pct_change(5),r60=C.pct_change(60),sd20=C.pct_change().rolling(20).std(),sd5=C.pct_change().rolling(5).std(),range5=np.log(H/L).rolling(5).mean()))
 f['隔夜']=np.log(O/C.shift()).rolling(10).sum();f['日内']=np.log(C/O).rolling(10).sum()
 f=f.join(hog).join(align(ix,sow,'release',groups[10],150))
 if main:
  f=f.join(align(ix,seg,'公告',groups[11][:2],260));f['PB分位']=pb.pb3_close.reindex(ix).shift()/100
 for h in [10,20,60,120,250]:
  f['ret'+str(h)]=O.shift(-1-h)/O.shift(-1)-1;f['end'+str(h)]=ix.to_series().shift(-1-h)
 m=np.load(code+'.npz');o,c,v,t=[m[k] for k in ['o','c','v','dt']];n=len(t)
 assert np.allclose(d.c.loc[t],c[:,-1]/d.f.loc[t],atol=.011,rtol=0) and np.allclose(d.o.loc[t],o[:,0]/d.f.loc[t],atol=.011,rtol=0)
 x=pd.DataFrame(index=t)
 mid=(o+c)/2;u=(v*mid).sum(1);vol=v.sum(1);daily=C.loc[t].values
 lo=L.loc[t].values;hi=H.loc[t].values
 for shift,suf in [(0,''),(.5,'平移')]:
  bins=np.floor(np.log(mid)/np.log(1.01)+shift).astype(int)
  rows=[]
  for i in range(19,n):
   sl=slice(i-19,i+1);k=bins[sl].ravel();w=v[sl].ravel();a=np.bincount(k-k.min(),weights=w)
   poc=1.01**(a.argmax()+k.min()+.5-shift)
   rows.append([poc,a.max()/w.sum(),w[mid[sl].ravel()<daily[i]].sum()/w.sum()])
   if not suf:
    for key,start in [('距低锚',lo[sl].argmin()),('距高锚',hi[sl].argmax())]:
     j=i-19+start;rows[-1].append(daily[i]*vol[j:i+1].sum()/u[j:i+1].sum()-1)
  keys=['POC'+suf,'密集度'+suf,'下方占比'+suf]+([] if suf else groups[2])
  x[keys]=pd.DataFrame(rows,columns=keys,index=t[19:])
  p=x['POC'+suf];a=p.shift(2)
  x['迁移'+suf]=p.pct_change(5,fill_method=None);x['偏离'+suf]=daily/p-1
  q=C.loc[t];up=(q.shift(2)<=a)&(q.shift()>a)&(lo<=a*1.01)&(q>=a)
  dn=(q.shift(2)>=a)&(q.shift()<a)&(hi>=a*.99)&(q<=a)
  x['回踩'+suf]=(up.astype(float)-dn.astype(float)).where(a.notna())
 def roll(y):return pd.Series(y,index=t).rolling(5).sum()
 x['首量']=roll(v[:,:12].sum(1)/vol)/5;x['尾量']=roll(v[:,-12:].sum(1)/vol)/5
 med=pd.DataFrame(v).shift().rolling(20).median().values
 ratio=np.divide(v,med,out=np.zeros_like(o),where=med>0);r=np.log(c/o)
 mask=(r[:,1:]*r[:,:-1]>0)&(ratio[:,1:]>1)&(ratio[:,:-1]>1);mask[:,23]=False
 x['连续']=roll((r[:,1:]*mask).sum(1));x.iloc[:24,x.columns.get_loc('连续')]=np.nan
 anchor=L.shift().rolling(5).min().loc[t].values
 touch=np.abs(c[:,:42]/anchor[:,None]-1)<=.005
 bounce=np.lib.stride_tricks.sliding_window_view(c[:,1:],6,axis=1).max(axis=2)>=c[:,:42]*1.01
 x['触点']=roll(touch.sum(1));x['修复']=roll((touch&bounce).sum(1))/x.触点.clip(lower=1)
 j=ratio[:,:42].argmax(1);i=np.arange(n);large=(ratio[i,j]>=2);start=o[i,j]
 x['持续']=roll(np.r_[0,np.log(daily[1:]/start[:-1])*large[:-1]])/5
 x['回吐']=roll(np.r_[0,-np.diff(np.log(daily))*large[:-1]])/5
 x.loc[t[:25],['持续','回吐']]=np.nan
 return f.join(x).loc['2016-12-09':]
def pct(z,a):
 s=np.sort(z);return (np.searchsorted(s,a,'left')+np.searchsorted(s,a,'right'))/(2*len(z))
def run(f,id,h,cols,tag):
 end='end'+str(h);target='ret'+str(h);cols=base+cols
 d=f.dropna(subset=cols+[target,end])
 if id<=8:d=d.loc['2020-09-01':]
 rows=[]
 for year in range(2023,2027):
  tr=d[d[end]<str(year)+'-01-01'];te=d[d.index.str.startswith(str(year))]
  if len(tr)<180 or not len(te):continue
  assert tr[end].max()<te.index.min()
  u=np.column_stack([pct(tr[k],tr[k]) for k in cols]);q=np.column_stack([pct(tr[k],te[k]) for k in cols])
  def fit(k):return make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(u[:,:k],tr[target]).predict(q[:,:k])
  rows.append(pd.DataFrame(dict(日期=te.index,编号=id,因子=names[id-1],目标=h,版本=tag,训练=len(tr),最晚退出=tr[end].max(),退出=te[end].values,实际=te[target].values,基准=fit(5),预测=fit(len(cols)))))
 return pd.concat(rows,ignore_index=True)
def process(code,name,group):
 f=features(code);res=[]
 if code=='002714':f.to_csv('面板22.csv')
 for i,cols in enumerate(groups,1):
  if i==12 and code!='002714':continue
  for h in ([10] if i<=9 else [20,60,120,250]):
   res.append(run(f,i,h,cols,'主'))
   if i in [1,2,4]:res.append(run(f,i,h,[k+'平移' for k in cols],'半格'))
   if code=='002714' and len(cols)>1 and i>=10:
    for k in cols:res.append(run(f,i,h,[k],k))
 a=pd.concat(res,ignore_index=True);a['名称']=name;a['行业']=group
 return a
if __name__=='__main__':
 ls=[['002714','牧原股份','牧原']]+[s.strip().split(',') for s in open('universe.csv')]
 pd.concat([process(*line) for line in ls],ignore_index=True).to_csv('预测22.csv.gz',index=False)

````
