# 离线复核、口径和文件说明

[结论与反例](README.md) ｜ [完整数学协议](ALR_R43_Independent_Protocol.md) ｜ [源码和证据身份](source_manifest.json) ｜ [失败记录](failures.md)

## 公开路径

仓库根目录启动，使用独立临时目录。历史开发运行环境 Python 3.12.16、numpy 2.3.5、pandas 2.2.3，单线程 BLAS。没有执行正式双端对账。禁用 Python 优化模式，保留断言。tar.xz 只在内存逐文件读，不执行归档内容。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
REPO=$(pwd)
src="$REPO/research/muyuan"
cd "$(mktemp -d)"
(cd "$src/R42" && sha256sum -c SHA256SUMS --quiet && python verify_public.py)
(cd "$src/R42/addendum" && sha256sum -c SHA256SUMS --quiet && python verify.py)
(cd "$src/R43" && sha256sum -c SHA256SUMS --quiet)
python "$src/R43/verify_public.py"
~~~

公开核验检查草案与协议指纹、八组历史证据、1,000 路随机计划、账户汇总、共同样本、MSE、120 行分块检验和 Holm。只能核验已保存的衍生结果，不能核验原始行情或恢复真实委托队列。正式请求 `python "$src/R43/admission.py" prospective` 必须以 1 退出。该程序没有发放实盘或前瞻授权的功能。

## 授权历史快照路径

需拥有 [R42 的原始输入](../R42/inputs.sha256)，PRIVATE 指向其根目录。REPO 取本研究分支工作副本，需可读取固定提交。使用全新临时目录，无需写入仓库。下列公开数据取固定提交，避免日后源文件变化。当前绝不重写 R42。pickle 只读同一可信工作目录本次生成的文件。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
REPO=$(realpath "$REPO")
PRIVATE=$(realpath "$PRIVATE")
src="$REPO/research/muyuan"
work=$(mktemp -d)
cd "$work"
mkdir -p stage prior42/R05 prior42/R33 prior43
for name in data.csv input float36.csv r34; do ln -s "$PRIVATE/$name" "$name"; done
for name in R37 R38 R39; do ln -s "$src/$name" "stage/$name"; done
cp -R "$src/R42" stage/R42
cp -R "$src/R43" stage/R43
mv stage/R43/report expected
mv stage/R43/SHA256SUMS expected_manifest
tar -xJf "$src/R05/evidence.tar.xz" -C prior42/R05 base.py feature.py frozen locked2.sha256 protocol.txt plan.txt
ln -s ../../data.csv prior42/R05/data.csv
ln -s ../../input prior42/R05/input
cat "$src"/R33/evidence.tar.xz.0* | tar -xJf - -C prior42/R33 signals.csv accounts.csv
git -C "$REPO" show 28fd234d9a2221ecf5f5e9acbf8ce20443a87cb3:data/actions.csv >prior43/data_actions.csv
python stage/R43/admission.py historical
sha256sum -c stage/R42/inputs.sha256 --quiet
cp -R stage/R42 stage/R42_recheck
python stage/R42_recheck/addendum/resume.py save
python stage/R42_recheck/addendum/resume.py check
python stage/R42_recheck/addendum/cash.py
for f in recovery.csv cash.csv cash_fills.csv cash_path.csv.gz; do
  cmp "stage/R42_recheck/addendum/$f" "stage/R42/addendum/$f"
done
python stage/R43/legacy.py
python stage/R43/run43.py
python stage/R43/random43.py
python stage/R43/stats43.py
python stage/R43/audit43.py
python stage/R43/checks.py save
python stage/R43/checks.py check
python stage/R43/bundle.py
python stage/R43/verify_public.py
cmp expected/mse.csv stage/R43/report/mse.csv
cmp expected/accounts.csv stage/R43/report/accounts.csv
cmp expected/hypotheses.csv stage/R43/report/hypotheses.csv
~~~

生产输入受仓库保护。这里仅使用历史研究快照和当时分支的 actions.csv。未重新训练旧 F 和 R42 全部模型，F 入口读固定归档中 code、group、date、F、markF 五列。每个高位日单独跑首报、1 至 3 日确认、遇高位间隔大于 5 个市场日重开段，逐项断言与 markF 匹配。未把原表后验目标或预测列交给执行器。F 自带分钟信息，随机比较只检验给定 F 的确认价值。

## 数据和时钟

- [逐证券清单](report/coverage.csv)和[暴露记录](exposure_log.csv)。日历是 21 股日线日期并集，索引 0 为 2015-01-05。非官方日历。2016-12-09 各账户首次建仓。牧原 2,429 个市场日，分钟从 2020-09-01 至 2026-12-10，1,521 日、73,008 根。20 股各 2,345 个市场日，分钟从 2020-07-01 至 2026-08-06。合计 1,493,808 根。缺日线 379 个股票日，无法仅从缺报价认定停牌。持仓按上次价格作条件估值并留 stale，实际状态未知。禁止以其取得正式资格。
- 日线趋势用原收盘乘当日复权因子。分钟以当日日开除以首柱开盘作锚，不用末收缩放。600428 三个早期交易日末收不一致，隔离于执行和当天分钟输入。隔离日期已事后暴露，不能视作当日可见资格。成交量保留源记录的股数口径，未核实跨送转单位连续性。复权因子修订和原始消息到达时点无法从归档恢复。
- 时间键 t=48i+j，i 见 [calendar](report/calendar.csv)，j 从 0 至 47。上午 9:30 起 24 槽，下午 13:00 起 24 槽。订单结合 kind 和 reason 解读。intent 是末柱收盘，sell/cover 是开盘，commit/open97 在观察到开盘后创建，commit/close97 与 advantage 在完成柱后创建。同一键分开盘和收盘两个阶段。开盘触发最早 t+1。收盘触发通常 t+2，午休前末柱和收市末柱为 t+1。时点假设为观察可见后在下一合法开盘之前处理完。未取得真实行情发布时间或处理延迟。
- 第一阶段按当日可见的持仓及计划执行时可卖库存确定半仓，锁定 P 为信号日收盘报价、N=qP、D 为预定槽所在日，T=D+5。主版卖出在下一日开盘，单槽余量撤销。已核验零成交的标记为 ZERO。UNKNOWN 和 PENDING_END 无可用标签；OPEN 在有估值时可保留尚待成交的终点净值。价格带近似阻断归不可核。实际 T 之后次日才将标签送入成熟池，年初训练还要求成熟日严格早于截断日。最后一天才到 T 的行保留 AWAIT_MATURITY 及预测。
- R0 观察卖出后 5 个市场日的日开和已完成柱收盘，按同一经济尺度首次下跌至少 3% 后下单，否则第 6 日开盘。延迟压力对每笔卖出和回补各自再顺延，T 始终以移动后的 D 计算。储备 R 仍按次日开盘。从卖出到回补前最大上冲取可观察 5 分钟收盘序列，不能当作逐笔最高价。
- 早回模型逐完成柱预测，超过 0.001 首次承诺一次。现有承诺优先，价格触发 R0 时不再产生自由决策行。已卖后未完成的回补单继续保留，T 不平仓。参考与动态同源，锁止到 T 收盘且参考和本臂都无待单。native 不受额外锁约束。每臂按各自库存和卖款预测，不能抄静态臂的绝对金额。共同预测样本由静态参考产生，和动态自身决策日志分开。
- 本轮没有正式逐笔容量规则。历史条件下有价且未触及近似价格带时假定足量撮合，用复权尺度与前收比近似 10% 或 20% 价格带。只用于压力筛查。人工状态和容量接口只在合成测试注入，绝不使用未来柱量。没有逐日官定涨跌停、首次可成交量、排队和冲击证据。

## 资金和权益

[费用证据与生效表](costs.json)。模拟佣金万 2.5、非零成交最低 5 元，其他券商收费假设包含在佣金，真实额外费用 UNKNOWN。过户按生效日分别双边 0.2 和 0.1 bp，卖方印花税分别 10 和 5 bp。每边 2 bp 滑点直接进入价，压力 7 bp。无外部流、无利息。浮点全精度累计，分位核对，未模拟券商每项逐分舍入或逐笔最小价位。

raw 条件池为 002714、002311、600428、601600、601899、601919，权益日与因子变动日期集合对齐。除息前一市场日收盘批次暂作登记，除息开盘前确认应收，支付日入账，送转上市日才入库存。送转按总数就近取整，新批次按交付日记录。现金红利税基随购入批次，卖出 FIFO 按自然月和年计算持有期，分别按 20%、10%、0% 估扣，负债与付税同步冲销。送转税务性质、真实登记日、代扣分币和券商清算流水未获独立核实。该模拟只能分析条件敏感性。

每笔卖款扣费用及相关股息税后进入专属钱包。回补只消耗该钱包。余款、初始余款及已到账分红从下一市场日才可以合并参加 R，后续每个开盘重试。两个买单各付最低费用。净值为持股市值、待回补专款、储备及新余款、应收之和减负债。持股与在途转换不重复计价。pool 使用复权价和可分份额，已隐含权益，不再次入账或称真实股数。不能把两个面板混成一条财富路径。

## 特征、推断与证据

- [特征白名单](report/feature_schema.json)依次为任务状态、D、DP 新列、DPV 新列。具体公式见协议 7.1 至 7.3。盘中 D 只读上一完整市场日，DP 最近六柱不跨日，RV 不含隔夜，P11、P04、Rank 均用同槽历史前缀。没有交易发起方标签，不得解释成识别机构身份。
- sell_pre 只有参考价、库存、可卖数、计划量、按信号日估算费用及报价状态。repair_post 才允许成交价、专款、偏离、时距、时段、挂单状态。日线高位为 20 日收益正、收盘高于 MA20 高于 MA60 且不低于 20 日最高收盘的 97%。Y=(R0终值−持有终值)/N，A=(下一合法槽回补终值−继续R0终值)/N。L=max(0,1−策略终值/持有终值)。Y 和 A 是名义额比例，L 是持有终值比例。三者不可混用。
- 年度滚动只做开发。训练剔除目标固定组和牧原，牧原不训练。每个 A 事件全部状态完整成熟后总权重为 1，高位日各权重 1。加权中位数填缺失并加缺失指示，全缺列用 0 加指示，训练集标准化、截到 ±5 后再次中心化。加权岭系数固定 0.1，截距不罚。不足 60 事件或 252 市场日时回退 R0 和缺失预测。未替测试年另调门槛。辅助误卖定义为 Y<0，训练残差经验分布给出概率，另报 Brier、线性校准斜率、实际触及率和最差一成 Y。该映射只作附加说明。
- 每个首报抽 skip 或等 1、2、3 日。状态按 20 股当日过去 20 日收益中位数符号、个股波动对滞后 120 日中位数，至少 60 日。缺失单列。按年度截止剔除未走满 3 日首报、目标组和牧原。20 个伪观测收缩，缺全局时四等分，复权面板 280 个首报中 93 个处于这一低支持情形。SeedSequence([43,int(code),draw_id,1])，全部保留。计划在抽样时已确定，不根据未来成交次数删改。相同计划合并计算，复权池缓存相同槽位的 R0 时序，数量与费用逐路径计算。每股前两种计划另作逐日无缓存对照。
- 以合计篮子净值计算日对数增长，随机按每条完整篮子路径先取增长再平均。四假设、max p 与 Holm、基本置信区间遵循协议 8。按共同到期日归集事件和预测损失分子分母，同一索引循环块重抽日向量。60 日主块、20 和 120 日敏感性，10,000 次、种子 43。无分母的重抽不能产生零损失，主检验保守记未通过，缺失区间留空。最差一成用向上取整的配对事件数。留一移除为已有账户重聚合，不重新拟合。功效按固定长度 504 的同步块对中心化误差加备择距离，重算家族和支持度，退化或无法估计不当作有利证据。
- 各 tar.xz 分别对应 pool 或 raw 与 base、cost7、slot、day。sell/repair 为静态标签和共同预测，decisions 为实际动态账户，events 为意向和同终点归因，orders 和 cf_orders 为实际及反事实执行时间线，skip 保留受阻机会。balances 按各股各臂仅存变化行，沿 calendar 前填，basket 为对照股合计逐日净值。mc_terminal、mc_stats、mc_identity 配套 plans 和 prob 文件。fits 和 weights 为开发参数，days 表用于重算主检验。表中数值用比例，stress 和 remove 为 bp/市场日。公开文件剔除报价、原始行情、私有账户及精确批次。
- 私有工作区 prior43 保存每一场景的完整日账、逐股随机路径及委托、反事实终值、买卖报价、模型矩阵、时序映射、最终批次和独立进程恢复文件。[私有产物清单](report/private_index.csv)只公布文件名、大小和哈希。所有时间字段均为历史模拟，feature_asof、data_available_at 等不冒充交易所发布时钟。未来若要正式采集，必须先验收真实时间、不可覆盖的预测日志、权重和初始化版本，并另行记录实际锁定时刻。
