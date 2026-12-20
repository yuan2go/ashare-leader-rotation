# R44 复现、证据与失败记录

[研究报告](README.md) · [输入身份](inputs.json) · [先行协议](protocol.md) · [工程追加诊断](diagnostic.md) · [历史验收](report/admission.json)

## 边界

本轮在原分支 9051286e82fd674c55d384d666d259bfa87ed285 上追加。主协议 370561b177f5cfca59867195aa89bb99fc9aab98。已见历史汇总后提出的计量与逐笔影响诊断 ed4802c781420f07b878d41e741d66c21eab0f5f。代码 dda3a59eb6143a1e622d9bc137f4c3329dd420d3。衍生证据和事后组内分解 9c254fbcaedadde5106b76d1841f75289b581575。无正式前瞻、无实盘交易。没有回写旧轮次，没有用未见历史之名重复开发。

## 运行方式

仓库根目录执行。历史开发环境为 Python 3.12.16、numpy 2.3.5、pandas 2.2.3。先复核公开材料。验证器只读压缩包数据，不执行包内文件，不需要行情。禁用优化以保留断言。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
REPO=$(pwd)
src="$REPO/research/muyuan"
(cd "$src/R43" && sha256sum -c SHA256SUMS --quiet)
(cd "$src/R44" && sha256sum -c SHA256SUMS --quiet)
work=$(mktemp -d)
cd "$work"
python "$src/R43/verify_public.py"
python "$src/R44/verify.py"
~~~

完整重放须预先设置 PRIVATE 指向经授权的 [R42 历史工作目录](../R42/reproduce.md) 绝对路径，包含其 [36 份输入](../R42/inputs.sha256) 所需的相对目录。沿用上一代码块变量。阶段目录用新副本，避免修改已提交内容。R43 模型参数取自签名基线的衍生归档，不需要原始模型对象。

~~~bash
set -eu
mkdir -p stage prior43 prior44
for f in data.csv input float36.csv r34; do ln -s "$PRIVATE/$f" "$f"; done
ln -s "$PRIVATE/prior42" prior42
for f in R37 R38 R39 R42 R43; do ln -s "$src/$f" "stage/$f"; done
cp -R "$src/R44" stage/R44
mv stage/R44/report expected
mv stage/R44/SHA256SUMS expected_checksums
base=9051286e82fd674c55d384d666d259bfa87ed285
git -C "$REPO" show "$base:data/actions.csv" >prior43/data_actions.csv
for f in data/calendar.csv historical_calendar_crosscheck.json data/verified/calendar_lookahead.csv data/verified_actions_override.csv; do
  git -C "$REPO" show "$base:$f" >"prior44/$(echo "$f" | tr / _)"
done
sha256sum -c stage/R42/inputs.sha256 --quiet
for step in replay control stats audit diagnose selection state_contract checks bundle verify; do
  python "stage/R44/$step.py"
done
for f in accounts summary opportunity tests units; do cmp "expected/$f.csv" "stage/R44/report/$f.csv"; done
~~~

原输入清单中的旧路径若由之前工作目录提供，需使用对应原文件。未授权快照不能由复权价格或汇总表倒推。不同运行环境的压缩文件和浮点最低位可能不同，比较时还应核对源哈希、行动键及人民币分位。

## 实施契约

1. [R43 口径](../R43/reproduce.md)沿用统一执行器、权益批次、税费、原始数据和估值限制。每股 40 万元，自 2016-12-09 独立初始化。20 股截止 2026-08-06，牧原截止 2026-12-10。F 入口固定。票池为固定分层，牧原不训练。基准 D、DP、DPV 使用 R43 留组、按年滚动且只训练此前已成熟行的 Ridge，正则 0.1。未重新拟合。检查每个年度最后入训成熟日小于年初。重算基准 H_R 的 sell_pre，截距加标准化截断后各列的中心化值乘系数。与原归档逐笔核值和符号。压力回放不换压力权重。
2. 时钟 t=48i+j，i 查 [R43 日历](../R43/report/calendar.csv)，j 从 0 开始。卖出意向在 i 收盘锁定。q 为预计可卖库存的一半，原价按百股向下取整；P 为收盘参考，名义额 N=qP。卖单只在 D 的计划槽执行一次，余量撤销。局部克隆共同终点为 T=D+5 收盘，成熟至少晚至下个市场日。实际成交与未来状态只进入事后评价。静态参考未完成或早于 T 不开新机会。跳过状态保持原持仓，允许正常储备再投。有效信号只来自此前和当前，模型不读 Y 或未来可成交性。B 完整共锁，quarter 每次卖四分之一，early2 是卖出后第二市场日首个可用开盘回补。
3. R0 下跌 3% 首次触发后严格晚于观察时间买入，未触发于第六日开盘回补。回补只消耗该单卖款。其他储备按下一市场日开盘可用规则处理。本槽余款不拼手。T 不强制重置。费用继承[已记录假设](../R43/costs.json)，滑点入价，基准 2 bp/边，压力 7 bp/边，另分别追加一槽或一市场日执行延迟。价格带及容量按历史条件模拟，未取得真实排队、成交冲击、实际到账清算和完整批次凭据。原价只覆盖 6 股。复权份额内含分红，不能换称真实股数。
4. 相同计划量克隆的 Y=(卖出并按R0接回的终值−继续持有终值)/N。L=max(0,1−卖出路径终值/持有终值)。未知与未成熟标签为空。严重机会损失取 L≥5%。所有对照按卖前共锁机会配对。风险表使用原 B 相同批次的局部损失，否决时持有，独立递归账户的股数、现金和回撤另算。通过标签核验的 175 笔组成主表。局部 Y 和连续财富差不可混加。
5. 在线随机的每股每路用独立 SeedSequence([44,int(code),draw_id,1])，年度概率只用此前年度其他组的非牧原决策。全局无支持时为一半。每次意向抽一次。代码按相同已发生决策前缀共享状态，在本次选择不同时深拷贝分叉。没有未来次数约束。每证券另验首末两条独立逐日路径，所有抽样都做前缀核验。
6. 合计净值 V_t 为各股净资产之和。主比较量为一万乘 D 和对照的日对数增长差，随机用每路篮子增长后均值。同步抽市场日向量，首日用上个交易日净值。循环连续日历块，10,000 次，种子 44。中心化误差 e 为重抽均值减原均值，单侧 p=(1+满足 e≥原均值−0.5 的次数)/10001。基本区间用原估计减误差分位数。只对 D 的三个必要条件作单一交并检验。DP、DPV、其他诊断和压力不宣称独立显著。60 日风险块按共同 T 整笔抽取，最差一成向上取整，严重概率差和最差一成平均损失差的单侧基本上界分别不得超过 1、0.5 个百分点，信号期最大回撤恶化不超 1 个百分点。支持度不足优先记 INCONCLUSIVE。
7. [单位诊断](diagnostic.md)、事后组内分解和无量纲状态接口均在看到开发汇总后实施。分解按每组内的实际否决比例 p_g，把 (p−s)Y 写为 (p−p_g)Y+(p_g−s)Y。它们没有改变拟合、判断、路径或检验。

## 数据核验与未复现

- [日历和逐证券核验](report/data.csv)比对仓库历史日历及交叉表共 2,887 日，另核对 2026-11-23 的向前日历一日。其后 13 日仍仅由研究并集供给。旧快照到达时间和历史修订未恢复。
- [牧原权益](rights.csv)的 11 次现金金额和实施日期逐项与公司披露核对，10 次能核登记日，8 次另核到账安排，3 次转增当中 2 次另核上市日。空白表示没有在指定来源独立核该项或该项不适用。权益证据用于核对，不能把事后年报当原日可见信号。分红实施数据来自原分支 actions.csv。原始复权不用于生成缺失权益。
- [缺失日](report/absent.csv)共 379 个股票日。依据[停复牌及分红证据](suspension.csv)，中国神华 2017-06-05 至复牌前及 2025-08-04 至复牌前共解释 74 日。2017-07-10 在停牌期内除息，9 月 1 日复牌时才在研究日线看到因子跳变。日期差异因此有解释。未改权益日、不把停牌期估值视为可成交、不将其新增为原价样本。仍有 305 个缺失股票日未用逐日公告核实，另 14 股缺对应权益台账。
- 牧原两个历史快照重叠的 2,876 日开高低收在 0.005 元内相符。73,008 根分钟柱收盘和量在 0.005 元及 0.5 股内相符，不代表来源独立。对 21 股约 149 万根分钟柱做日末锚定复核。600428 三个旧日期收盘不合，沿用旧隔离。牧原 16 日分钟总量与日量相差超过 1 bp，其中 2026-09-21 相差约 2.73%。见[异常明细](report/bar_review.csv)。不假定差额来源，不回填或根据收益筛选。
- 正式 21 股原价试验仍未复现。未运行新前瞻、CI、Python 3.11 双端生产对账、生产回放或实盘。单股成功样本、重复历史、随机积分及通过程序测试均不代表投资有效性。已见数据重算不增加 OOS。

## 文件与验收回执

report 下 8 个 tar.xz 按 pool/raw 和 base/cost7/slot/day 命名。events 为逐意向冻结分数、动作、共同局部 Y、L 与未完成标记；journal 为去报价后的逐笔账；balances 为去单股估值后的连续余额变化行，同股票同账户按日历向前延续；basket 为非牧原篮子日净值；daily 为对照差和平均随机日对数增长；draws、rates、random_ends 为完整随机决策、概率与终值。private_index 只列原始运行产物的哈希和字节数，私有快照、精确报价、批次和凭据均不入库。

R43 旧清单、36 项输入和历史公开复核退出 0。R44 replay、control、stats、audit、diagnose、selection、state_contract、checks、bundle、verify 都退出 0。各场景核对 B、H_R、early2 参照及逐笔反事实，20 个真实前缀截断各核 7 臂，实际回放规模见[检查表](report/checks.csv)。公开验证从衍生记录重算动作、随机抽样、差额、交并检验及风险，不声称通过汇总文件验证逐柱成交。

原仓冻结文件实测 SHA-256 与锁一致。三份输入协议锁及原料的 Git 身份见 [inputs.json](inputs.json)。

| 冻结文件 | SHA-256 |
|---|---|
| engine.py | 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80 |
| offline/engine.js | 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945 |

[原包审计](../../../results/data_audit.json)记载 stock_issues=0、etf_issues=0、production_replay=true。50 股 136,476 行。以下 ETF 最后可用观察均为 2026-11-19。本轮只读原包记录。

| 代码 | 区间 | 行数 / 可用 |
|---|---|---:|
| 159915 | 2020-01-02 至 2026-11-20，缺 2021-02-08 | 1,667 / 1,666 |
| 159919、510050、510300、510330、510500 | 2020-01-02 至 2026-11-20 | 各 1,668 / 1,667 |
| 588000 | 2020-11-16 至 2026-11-20 | 1,459 / 1,458 |
