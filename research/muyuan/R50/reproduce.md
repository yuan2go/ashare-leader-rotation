# R50 复算说明与审计记录

[报告](README.md) · [先行协议](protocol.md) · [清单](SHA256SUMS) · [受限中间文件摘要](report/private_index.csv)

## 版本与证据

先读仓库根与牧原两级 AGENTS 和前轮报告。在 research/muyuan-volume-price 最新 87ad9117747911bbd06e43cdc6048bcd7f14a207 上隔离追加。先发布[协议和参数](https://github.com/yuan2go/ashare-leader-rotation/commit/d4fe8e6df995625dbbf20873f83c37c135b4b00f)，再发布[主实现和已看主表之后的诊断计划](https://github.com/yuan2go/ashare-leader-rotation/commit/9a639b2dabc5b16c4ecade7d358f22cb90efb9a0)及[求解回退与核验](https://github.com/yuan2go/ashare-leader-rotation/commit/46c08340913afad4fbe29d7a11f085d9e7964856)。程序只处理既有历史，主协议和阈值未改动。没有运行前瞻、调参、交易、账户回测、正式全池、CI 或 Python 3.11 双端验收。

R42 锚点 3e501bdfa56577b0ed575ef618a50a9184c781c7。36 项输入摘要全过。R49 清单 SHA-256 为 ed788e8f80142c9eb2588b29f861678eacd07cd798ea571307785f0fb774f683，前轮八组公开复算退出 0。本轮只取 [R42 清单](../R42/inputs.sha256) 中 r34/assets.csv.gz，SHA-256 为 b76d9e69caa3de83908d58b0e40a4029008ad48695f9d0830eed29b931467081。逐一校验 R43 固定组和日历、R44 分钟收盘不符记录、协议与参数的哈希，见 [trend50.py](trend50.py)。每日价格、可反推路径的连续收益、受限中间文件均不入 Git。

[覆盖](report/coverage.csv)从 2015-01-05 至 2026-11-20，21 股 × 2,887 市场日，59,307 条原始日线。1,320 个空格包含上市前与缺失，未认定为停牌。600428 在 2020-09-17、10-16、10-20 的三日额外隔离。复权开高低收按当日 f 相乘，无补价，不使用分钟字段、交易信号或账户。日历与仓库 data/calendar.csv 完全一致。R49 因同业分钟覆盖只到 8 月 6 日，日线本轮可延至 11 月 20 日。统一排除之后的日期，未解释为新样本外。存续股票、固定行业、历史复权与数据到达时间不能恢复到完全的当时状态。

[状态表](report/counts.csv)按期限、代码、信号和成熟状态统计。每期 19,740 个评价股日，当前缺失 10、历史不连续 115、20 日持平 113，合计 238 次未出预测。主期余下 19,502 次中，230 个未成熟、10 个未来缺口、19,262 个成熟。缺口不赋零。牧原只作独立诊断。所有期限共享决定日样本，标签成熟数量不同，不能相加当成独立观察。

## 字段与统计

- [5 日](report/events5.csv.xz)、[10 日](report/events10.csv.xz)、[20 日](report/events20.csv.xz)均为 UTF-8 CSV 的 XZ 压缩。i 为 R43 日历零基序号，d 为方向，S 为强度，band 为档位。五个分量为 0 至 1，当前值只与此前 252 市场日相比，低于当前者计一、相同计半。n 日斜率为中心化时间与对数价格的乘积和除以中心化时间平方和，R² 为两者相关系数平方。斜率的标准化波动小于 1e−14 视同零。ADX 变体取正负 DM 滚动和之差的绝对值除以两和之和，再做 14 日简单平均。其余公式见[协议](protocol.md)。
- maturity 为终点后一市场日序号，−1 代表尚无可用标签。F、P、R 为实际类别，recovery 为曾逆行后恢复，nextOpen 为次开至终点同向，days 为同向天数占比。signed 为有方向的终点对数变化，adverse 为最大逆向对数偏离且下限为零，drawdown 为含起点的未来复权收盘路径相对运行高点的最大跌幅。连续幅度仅公布分组均值及中位数。
- 后缀 N、B、T、C 为预测，三类目标独立拟合，概率存八位小数后统一计分。N 取对应训练集均值。B 的顺向变化为 d 乘过去 n 日对数变化。T 加 S 和 d×S，C 在 B 上分别加入五分量和与 d 的交互。截距在首列。标准差用总体值，训练截断规则原样应用到预测。学习目标和留组见[协议](protocol.md)。[模型](report/models.json)包括全部年折变换、列名和系数，预测只读决定日及此前数据。成熟日不得等于训练年度首日。每折恰好 15 只股票。[校准表](report/calibration.csv)按 0.1 等宽分箱，decile 从 0 开始。
- [同步检验](evaluate50.py)按评价日历包含空日取循环块，各任务与全股共用块起点，尾块截断。gap 为强减弱，gain 为 1−T误差/B误差，margin 为 0.99B误差−T误差。方向和持续检验 gap>0，转折检验 gap<0，各自同时要求 margin>0。若方向化统计量为 u，误差 e=u*−u，则单侧 p=(1+次数[e≥u])/10001，基本区间为原估计减误差的 97.5% 和 2.5% 分位。每项取较大 p，三项按序 Holm。所有支持度门槛满足。重抽固定历史预测，未重训。区间未做多重校正。
- scores 的 drop 为删除一只股票后重新计分，offset 按决定日相对首日模 h 取不重叠子列，oldEnd 按成熟日截止。episode 的 onset 为同方向同档连续预测首日，later 为随后日，spaced 按强信号间隔抽取。固定门槛和区段复核均为[事后说明](diagnostic_plan.md)内的描述性分析。

## 运行

Python 3.12.16、pandas 2.2.3、NumPy 2.3.5、SciPy 1.17.0，仓库根目录执行。公开复算只读归档，临时目录重建八张表做字节比对，并检查折、留组、概率、成熟、合成路径和块权重。无法由公开文件独立重建原始路径或训练。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root="$PWD"
src="$root/research/muyuan/R50"
python scripts/check_integrity.py
(cd "$src" && sha256sum -c SHA256SUMS --quiet)
python "$src/verify50.py"
python - "$src/report" <<'PY'
import sys,csv,lzma
from pathlib import Path
base=Path(sys.argv[1])
with (base/"muyuan10.csv").open() as dest,lzma.open(base/"events10.csv.xz","rt") as src:
    rows=list(csv.DictReader(dest))
    assert len(rows)==940
    assert rows==[{k:r[k] for k in rows[0]} for r in csv.DictReader(src) if r["code"]=="002714"]
PY
~~~

授权数据重放在临时副本中进行。PRIVATE 为含 r34/assets.csv.gz 的绝对路径。无需任何账号或在线接口。此段沿用上段环境。

~~~bash
work=$(mktemp -d)
mkdir -p "$work/research/muyuan" "$work/data"
cp -R "$src" "$work/research/muyuan/"
for r in 42 43 44 49; do ln -s "$root/research/muyuan/R$r" "$work/research/muyuan/R$r"; done
cp data/calendar.csv "$work/data/"
cd "$work"
ln -s "$PRIVATE/r34" r34
study=research/muyuan/R50
mv "$study/report" expected
for f in fit50 evaluate50 diagnose50 audit50 verify50; do python "$study/$f.py"; done
for name in tests scores bands events10.csv.xz events5.csv.xz events20.csv.xz; do
    case "$name" in *.xz) ;; *) name="$name.csv" ;; esac
    cmp "expected/$name" "$study/report/$name"
done
~~~

## 执行与失败记录

首次并行汇总早于 20 日文件产生，缺文件退出 1。首次 20 日拟合时 L-BFGS-B 返回 ABNORMAL，因严格检查退出 1。复查同一处梯度最大绝对值约 2.58e−9，仍使用同一损失、惩罚和样本以精确 Hessian 做牛顿修正。重跑全部期限，5 和 10 日事件包与首次逐字节相同。完整拟合、串行汇总、补充诊断、原始路径审计和公开复算最终各退出 0。

[410 个截断点](report/cuts.csv)及其 [11,070 个预测](report/prefix.csv.xz)通过前缀检查。截断的是输入价格序列，预测复用对应年初模型。[独立审计](report/audit.csv)按股逐日标量重算训练与评价标签，5、10、20 日分别 48,294、48,130、47,800 条，检查全部 540 个拟合的标准化、梯度和公开预测。最大梯度绝对值低于 1.17e−7，预测最大差低于 5.1e−9。公开核验不替代原价源头验收。

仓库原包 [data_audit.json](../../../results/data_audit.json) 记载 stock_issues=0、etf_issues=0、production_replay=true，50 股 136,476 行。ETF 到 2026-11-20，159915 从 2020-01-02 共 1,667 行可见 1,666，缺 2021-02-08。同期 159919、510050、510300、510330、510500 各 1,668 行可见 1,667。588000 从 2020-11-16 共 1,459 行可见 1,458。以上仅为旧包记载。本轮完整性命令退出 0，实测如下。与 R42 锚点相比正式配置、引擎、输入锁和 results 无差异。

~~~text
090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80  engine.py
26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945  offline/engine.js
3dc3639a1b498c2e1620a9d5eecb18da477357293005f75826dcdd8bd717f55a  policy.json
3d7368c679d4ed6935bbd0769cd0acf96f29b5a6bdbe9ba77d46de0878dc2c75  inputs.py
ee9336ef3e41da02d0dd1e9045eeb6e623465d6ec1727d52123b38ebd3b2ffca  offline/input.js
~~~
