# R89　复算和边界检查

父节点为 [R88](../R88/reproduce.md) ce4792da849159c7f9bbc4a9bd7d3d6edd2649e5，计算前已提交 [协议](protocol.md) 3d23ede。Python 3.11.18，NumPy 2.4.6，pandas 2.3.3，PyArrow 23.0.1，SciPy 1.17.0。保留 LF 并开启断言。根目录执行公开检查 `python -B research/muyuan/R89/test89.py`，只跳过私有复算。交互页下载单文件后在浏览器打开，不请求外部资源。

## 完整复算

在 PowerShell 预设 $EV 为私有证据根、$O 为仓库外尚不存在的新目录。每步须退出 0。重复时更换新目录。行情、逐行概率、私有快照、令牌均不入库。只有公开报告无法从原始数据完整复算。

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:PYTHONPATH="$EV/R60/packages"
$n="research/muyuan/R89"
python -B scripts/check_integrity.py
python -B "$n/model89.py" $EV $O
python -B "$n/ledger89.py" $EV $O
python -B "$n/effects89.py" $O
python -B "$n/diagnose89.py" $EV $O
python -B "$n/review89.py" $O
python -B "$n/test89.py" $O $EV
git diff --no-index -- "$n/report" "$O/report"
git diff --no-index -- "$n/review.html" "$O/review.html"
```

## 证据与时点

- [审计清单](report/audit.json) 记录协议、输入及开发、功效、评价锁摘要。逐层沿用 R88 至 R84，ALR R34-verified/assets.csv.gz、R44 清洗后进入 R83/build/panel.parquet 的分钟量价、R79/v1 牧原原价及权益，Alpha Lake R54/v1/governed.parquet、R62/v3 的 lake、FIXED_ONLY、REVISED_PROXY。20 股开收与 Alpha Lake 核对后按 R34 因子复权。牧原因果复权并用原价独立核算。历史版本未替换。固定同行和回填行业重叠，后者的分类回填不具备严格 PIT。
- data89 以原 B10 突破日 t、次开 P、第五日 d=t+5 及 a=d+1 的个股可交易日序计算。20:00 生成决定，早期开发缺限制证据只建研究信号，2020 和 2023 年初重置。保留已入场、第五日可观察的全部交易含早退者，active 要求至 d 无原卖令。risk 的 G 只在 C_d>P 时有定义。r5next、r15next 是从 O_a 到 O_{a+5}、O_{a+15} 的对数变化。T、W 的标签均到 a+15 才成熟，G 到 a+5。W 与 policy 分别为晚卖净价较低标记和净价比的对数，两卖点按单边 2bp、佣金 2.5bp 和当日卖税扣减，不含最低佣金。提前退出者只作固定时钟反事实，W、policy 留空。未来开盘受限不选择性删行，实际模拟另看账户。
- 设 x=(P,C_{t+1},…,C_d)，r_j=log(x_j/x_{j−1})，h_j 为第 j 日收盘大于 x 中所有前值。records5=mean(h)，acceleration=mean(r_4,r_5)−mean(r_1,r_2,r_3)，stall=mean(未创新高且成交额高于前 20 日均额)。sector_return_gap 为五日个股对数收益减五个市场日的 market_mean+industry_mean 之和，R62 行业量已减市场。五日不连续则相对量缺失，模型不补值。基准含 R88 六项当期上下文和四项质量指标。宽基准另含 R83 分钟路径、阴柱收复与承接，以及前一市场日止五日合计大额和超大单的净额指标均值，合计大额包含超大单。缺失不补零。
- fit89 沿 R84 前推结构，在同一层同一目标相同训练和评估键拟合 B 与 Z，宽层另拟合 plain 以检验加入分钟及资金整体后的 B 相对 plain 变化。wider 不作单个资金因子的归因。ranks 单项 AUC 在层内 common 且该项有值的成熟观察上算，T 以正向为高分，滞涨取反，G/W 方向相反。样本可不同。低于 0.5 未事后翻向。
- 每年留一行业扩窗剔除历年同行、目标股、牧原，牧原测试再排养殖。决定加 60 市场日及成熟日均严格早于年首，开发期 2020–22 先封预测、功效再开评价。嵌套逻辑回归、支持、警报间隔、误报和稳定性全部按协议。逐股同误报截断至两臂各自达到共同较少误报数的位置。同步错位用市场日滚动增量残差，仅在重叠键比较。预测本身没有下单用途。
- 各块长 24 项加 4 预留。Brier 为 100×(1−BS_Z/BS_B)，召回差为 100×(命中_Z−命中_B)/成熟正例数。p 为历史未校正单侧值，holm28 和 bound263 由历史 p 计算。缺正式资格 strict_p=1。728 开发市场日向 843 日设计长度重抽，无可用开发对或噪声不可估时功效保守记 0。宽层开发期配对为 0，评价期部分折可按低支持下限诊断，不得升级。严格 PIT 和正式支持未通过，未进入原 45 万、136/86、逐年双胜和尾部验收。

## 成交和收益归因

1. ledger89 复用 R87 replay 及 R88 订单、桥接和波段函数。收盘发令次开执行，买受限取消、卖受限顺延、未决不叠单，期末留仓盯市。正常 2bp，单边滑点 7bp 和额外双边延迟一日为两个独立压力场景。20 股可分割持仓，按成交额占交易前权益比例扣摩擦。牧原 40 万现金独立计算，买入 100 股整手，减半卖出 floor(股数/200)×100，清仓含余股，计红利送转，佣金单边 2.5bp 最低 5 元，2023-08-28 前卖税 10bp、此后 5bp。未建模排队、实际冲击或账户专属税费。fills 均是模拟成交。延迟时原待执行单会压过新指令。
2. E、All5、Extend5 三个对照逐项核对 R88。动态保护在 d 起更新 M=max(P,入场以来收盘)，若 M>P 且收盘≤(M+P)/2 则全退。原退出优先。若 Hybrid 同日有减半和全退，执行全退。Split 和 AllExtend 仅对第五日仍可干预者变更。延长遇原下一轮重置。详见 [协议](protocol.md)。pairs 的 exit、held 是原退出日与原持期，early 是第五日清仓或减半指令日龄，protect 是首次动态保护日龄，零代表未发。extended 表示切换退出日程，可能当天已触发十日低。
3. 逐笔按基准入场开盘前的毛权益到下一基准入场开盘前或期末收盘的变化，空仓部分不计息。令 A 为 All5 该笔毛收益，R 为候选毛收益，x⁺=max(x,0)，x⁻=min(x,0)。giveback=(A⁺−R⁺)⁺，principal=(A⁻−R⁻)⁺，upside=(R−A)⁺。逐笔满足 R−A=upside−giveback−principal。各组等本金算术平均，不把逐笔结果连乘成账户。effects 的年度、行业、强势、浮盈分组限原可干预交易，big 为原收益至少 20%。balance 的 both 仅指 6–10 日组回吐下降且超过 20 日组平均收益保留至少 80%，无长单或基准均值非正则保留率留空。
4. Profit 随机对照在 E、Half 中选，Split 在 Half、AllExtend 中选，固定同股同入场年采取高分支的数量，含实际被选事件，无放回 10000 次。random 中 actual 和 mean 都是相对 E 的组均毛收益差，p 含加一修正，overlap 为具有相反动作对照的被选数。cluster 是见到结果后增加的敏感性。令 s 为动作标记、b 为两动作毛收益之差，取 (s−格内均值)×(b−格内均值) 按 d 聚合，与事件数在相同市场日块重抽，固定格内均值，给出近似基本区间，非新增主检验。
5. 逐股独立账户算术平均。cover 取原 7% 交替极值涨幅至少 20% 的 114 个完整上涨段，按对数涨幅中间 60% 的首次创新高，隔夜归昨收仓位、日内归开盘成交后仓位。retained 为谷峰账户毛对数收益之和除以各段总对数宽度。log 为逐股平均累计毛对数收益。同步错位保留每股隔夜和日内仓位路径，同一偏移按个股交易日数取模，停牌等合计短 10 股日，日历同步不完全。shift 均值排除原路径，rank 含原路径，未重撮合。

## 核验范围

两次独立输出的 22 份报告与离线页逐字节一致。公开检查覆盖三个对照、逐笔收益分解、各持期、时钟前缀与推断。私有检查另核对信号与标签成熟边界、锁、全部牧原模拟成交、费用及期末权益到分。复跑 R88 完整测试。HTML 仅做结构验证，未做真实浏览器视觉验收。未执行正式股票、ETF 或生产回放，stock_issues、etf_issues、etf_coverage、production_replay 未测。没有真实交易。
