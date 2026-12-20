# R48 复现与审计

[结论](README.md) · [协议](protocol.md) · [校验清单](SHA256SUMS) · [输入指纹](../R42/inputs.sha256) · [受限输出指纹](report/private_index.csv)

## 版本及边界

已按分支 research/muyuan-volume-price 的两级 AGENTS 读取，初见 1e8d067 仅有 R47 协议和实施、没有结果归档。R42 固定证据为 3e501bdfa56577b0ed575ef618a50a9184c781c7，之后该目录仅新增补充研究。R42/addendum 确有结果，已复核。R47 逐步对账 57723bf，R48 协议 af1bcdcc28fe9b7b64e59a37413d528091a57403，R47 归档 a4cedc434d0d96383b894f76ce55e5796ade0005，R48 实现 ac83b3723b33c316069f22ccaab4f5b90867ea96。R48 在 R47 基准已知后登记，没有修改原轮的交易、模型、脚本或历史记录。

Python 3.12.16，NumPy 2.3.5，pandas 2.2.3，SciPy 1.17.0。本次 R42 与补充、R43、R46、R47 和 R48 公开验证、R47 历史重算、R48 历史主程序、评价、恢复、打包和校验均退出 0。受限快照经 R43 准入，36 项身份匹配。初次只按路径查找有 4 个前轮文件不在展开目录，改从 R05、R33 已有证据包读取，完整性核对后才启动。普通 Git 推送因缺用户名退出 128，改用同一仓库的 GitHub 接口逐文件对照 Git 对象，检查父提交并仅做快进更新。未强推、合并或提交私有行情。

## 运行命令

在完整仓库根目录运行。下列公开核验不读取私有快照。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
repo="$PWD"
src="$repo/research/muyuan"
work=$(mktemp -d)
cd "$work"
(cd "$src/R42" && sha256sum -c SHA256SUMS --quiet && python verify_public.py)
(cd "$src/R42/addendum" && sha256sum -c SHA256SUMS --quiet && python verify.py)
python "$src/R43/verify_public.py"
python "$src/R46/verify46.py"
for n in 47 48; do
    (cd "$src/R$n" && sha256sum -c SHA256SUMS --quiet)
    python "$src/R$n/verify$n.py"
done
~~~

完整历史回放接续上面的临时目录。PRIVATE 指向已有使用权限且身份匹配的快照根目录。固定引用先前提交的权重，不调用训练。只加载本次生成且留在受限工作区的本地断点，不加载外部 pickle。

~~~bash
mkdir -p stage prior42/R05 prior42/R33 prior43
for f in data.csv input float36.csv r34; do ln -s "$PRIVATE/$f" "$f"; done
for n in 37 38 39 42 43 44 45 46 47; do ln -s "$src/R$n" "stage/R$n"; done
tar -xJf "$src/R05/evidence.tar.xz" -C prior42/R05 base.py feature.py
cat "$src"/R33/evidence.tar.xz.0* | tar -xJf - -C prior42/R33 signals.csv accounts.csv
git -C "$repo" show 57723bf893aedf8a3753ea3873af76eb12a03006:data/actions.csv >prior43/data_actions.csv
sha256sum -c stage/R42/inputs.sha256 --quiet
cp -R "$src/R48" stage/R48
mv stage/R48/report expected48
mv stage/R48/SHA256SUMS expected48.sha
for f in run48 eval48 restart48 bundle48 verify48; do python "stage/R48/$f.py"; done
for f in summary accounts stress tests risk pool_bridge raw_bridge checks restart; do
    cmp "expected48/$f.csv" "stage/R48/report/$f.csv"
done
~~~

## 执行时序、公式和风险

- [R43 账户](../R43/kernel.py)和[输入](../R43/data43.py)保持原样。沿用 R42 固定 F，波内首报后 1 至 3 个市场日首次确认形成 B。所有臂在 B 空闲且不早于上单 T 才共享新机会，各在决定日收盘锁定下一市场日可卖的一半 q、参考价 P、名义额 N=qP 与计划卖出日 D。原价向下取整至 100 股，卖单只在指定槽有效。T=D+5 收盘，T 后一个市场日才纳入已成熟样本。
- 时槽 t=48i+j，i 为[日历序号](../R43/report/calendar.csv)，j 从 0 到 47。开盘与收盘不同相位。比较价按原价乘当时复权因子。原 R0 以扣除滑点后经济卖价的 97% 为回调线，未触发则 T 开盘回补。上行观察锚为卖出槽无滑点价。R47 首次观察达到 103% 且有合法更早槽时，使用决定年度留组模型，输入为截至此刻已完成柱和已知开盘。不可看到本柱成交量或收盘。开盘后至少隔一槽，收盘后跳过同刻开盘，午休和隔夜例外。L、Q、QV 只在请求后第一个市场日开盘复查，原指令优先，执行再加压力延迟。R0 已下单、无可靠报价、早接不再早于超时均不再发单。禁止实际使用未来标签或提前读取是否有请求。
- 单笔克隆保留相同税批和权益，比较窗口内该笔不动用独立储备。连续账户回补限该笔净卖款，零头和股息最早下一市场日开盘再投。佣金每边 0.025% 最低 5 元，过户费在 2022-04-29 由 0.002% 到 0.001%，卖出印花在 2023-08-28 由 0.1% 到 0.05%，FIFO 股息税 20%/10%/0，基准各边滑点 2 bp。这些是继承的模拟假设。成本、额外一槽和一日分别重算。T 仍有订单时保留状态，不把未完成动作当作零效果。
- W 为含应收的同批终值，H 为同批不卖终值，S 为同批股数。事件 gain=(W_臂−W_B)/N，dk=(S_臂−S_B)/S_持有。对每个共同成熟首触等权。extra 为原价同批绝对股数差。账本日差为 10000×两臂各自 log(本日净值/上日净值) 之差。组合按股合计净值，再计算增长。随机按股票与路径编号各 1,000 条，按路径先合成篮子再平均日对数增长。每个 B 意向取一次均匀数，概率只用决定年初前其他组且非牧原的已到隔夜决定，未按将来发生次数重抽。两个边界路径另用未合并的独立递推计算，每日对照。
- [检验程序](stats48.py)以共同终点 T 聚合事件，按同步循环市场日块重采样并重算分母。令观测为 x，抽样量为 s，单侧门槛为 c，p=(1+计数[s−x≥x−c])/10001，基本区间为 2x 减倒序的 97.5%、2.5% 分位。缺分母或退化令 p=1，保留 identified。误差子项使用 0.99×P 的 MSE 减 V 的 MSE，单位 bp²。对组内最大 p 作四项 Holm。附属样本仅诊断。尾部损失为 max(0,1−W/H)，严重界限为 5%，最差一成笔数向上取整。严重率差和最差一成损失差单侧上界用 2x 减 5% 分位。以原正 Y 为上限计算保留率，Y=(W_B−H)/N。支持不足优先记为不确定。
- 两面板四个执行场景合计 1,523,592 个逐日账户行，30,592 条委托和状态日志，108,000 条单股随机路径。[跨进程检查](report/restart.csv)对 108 组股票场景的 B 与 Q 在 5,955 个边界实际恢复。含 1,235 个挂卖、3,655 个已卖、752 个挂买、278 个待复查，类别可重叠。第二个解释器逐段从断点续算，逐行比对 253,932 个市场日股票场景的两套账本与指令。另在触线时去除后续柱，复查开盘时切掉本日分钟，验证请求与确认保持一致。历史路径的可重复性不等于经纪商恢复验收。
- 各场景压缩包仅存衍生量。events 含逐意向反事实、未完成与未知标志，ignored 为未授权记录，journal 已去价，balances 按股与臂保存变动点，状态延续到下一变动前。basket 为对照股合计逐日资产，peers_daily 和 MY_daily 记录日差，rates、draws、random_ends 为概率、随机决定和期末结果。公开复算能核对动作、逐笔关联、统计与顺序归因，不能替代从原始报价独立重放。中间含价流水、完整权重输入、断点及独立随机净值留在本地临时工作区，文件名和指纹见 private_index.csv。序列化和压缩版本可能影响二进制指纹。

## 数据范围和生产隔离

前轮已观察资料，20 股分钟从 2020-07-01 至 2026-08-06 共 1,420,800 柱，牧原从 2020-09-01 至 2026-12-10 共 73,008 柱。20 股是现存标的固定组。原价仅 002311、600428、601600、601899、601919 及牧原 002714，后四只对照股有早期不确定状态。沿用 [R44 核查](../R44/reproduce.md) 的缺口，305 个缺失股日未逐一验证，600428 三日隔离，最后 13 日交易日历未完整交叉核验。未证实全部历史发布时点、可成交队列、分红税批和真实费用。没有新增可用前瞻数据，没有锁定或启动 504 日研究，不得把重复使用、补采或重算的历史当成新 OOS。

[原包数据审计](../../../results/data_audit.json)记载 stock_issues=0、etf_issues=0、production_replay=true，50 股 136,476 行。2020 年起至 2026-11-20，159915 计 1,667 行、可见 1,666，缺 2021-02-08。159919、510050、510300、510330、510500 各 1,668 行、可见 1,667。588000 从 2020-11-16 计 1,459 行、可见 1,458。上述均为原包证据。本次未启动正式全池、CI、Python 3.11 双端核验或真实委托。

两份冻结引擎与三份输入锁实测 SHA-256 如下，与[原指纹](../R47/pinned.json)相同。正式配置及 results 无差异。

~~~text
090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80  engine.py
26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945  offline/engine.js
3dc3639a1b498c2e1620a9d5eecb18da477357293005f75826dcdd8bd717f55a  policy.json
3d7368c679d4ed6935bbd0769cd0acf96f29b5a6bdbe9ba77d46de0878dc2c75  inputs.py
ee9336ef3e41da02d0dd1e9045eeb6e623465d6ec1727d52123b38ebd3b2ffca  offline/input.js
~~~
