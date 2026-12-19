# 数据、复现、验证与已知失败

[报告](README.md) · [事前方案](protocol.md) · [公式](methods.md) · [证据](evidence.md)

## 数据范围和来源

- 使用此前授权的 [R34](../R34/) 归档日线、21份分钟矩阵、固定证券分组、[R05](../R05/) 牧原原始日线和5分钟表，以及 [R36](../R36/sources.csv) 变动股本。它们是历史快照。本轮没有向交易所逐笔独立验真，亦无重建早年分钟线。私有行情、持仓或密钥不在提交内。[输入摘要](inputs.sha256)固定36份文件。原始抓取时间、最初入库时间、后续供应商改版和修订链无法由旧文件完整恢复。
- [覆盖](coverage.csv)合计48,950个有报价股票日、31,121个分钟股票日、1,493,808根真实5分钟记录。牧原十年起点2016-12-09，与R36用12-12首日收益计数差一个基准日。牧原2,429日、73,008根。20股46,521个有报价日、1,420,800根，首批2020-07-01，截止2026-08-06。没有将牧原12月数据外推给同业。信号训练前120个交易日用于预热，预测开始前也可以有已成熟训练行。
- 21股共同市场日历由原日线日期并集得到。[缺口](gaps.csv)逐股登记379次无报价，缺报价不撮合，已有仓位按上次价格计，不能一律认作停牌。2023年起仅601088在2025-08-04到08-15的10个市场日缺失，按[发行人复牌公告](https://static.cninfo.com.cn/finalpage/2025-08-16/1224500923.PDF)核为停牌，08-18复牌。其余369次发生在新模型生效前，缺少全部原始交易状态，是旧账户和十年回放的局限。
- 日开与首槽开锚定后对比日收和末槽，600428在2020-09-17、10-16、10-20有三个误差超过10⁻⁷的交易日，最大相对误差约0.2994%，都在预热期。2023年起无超过该阈值的记录。特征计算按日收对齐，成交按开盘对齐。牧原全部原始日开、日收与账户来源一致。
- [股本审计](pit.csv)有999条新浪历史流通A股变动记录，排除R36已识别的超期记录。每一日均能找到早于当日的历史值。牧原120条，中位间隔26自然日，最长201日。600362个别日距所用股本记录长达5,781日。间隔很长不能直接推定错误，也无法证明中间没有漏报。未获得足以逐时复现的 AQL 历史行业进出及首次公开快照。原资料无法补出退市历史、分类版本与修订时间。两列验证标记均为0，即未证实。严格行业中性、严格历史市值和真实可执行性均未验收。
- 对后续历史版本表，最低核对项为证券代码、分类体系和版本、行业、进出有效区间、首次公开与修订时间、覆盖退市证券，以及流通股本、单位、变动生效日、原公告编号和首次可见时间。决策时需同时满足生效和当时可见。原公告与更正公告各留版本，禁止后来的修订覆盖先前时点。完整性合格后才值得运行另一轮协议。A0/B0 仅去掉估算规模，分组仍固定。
- 四组分别为养殖（300498、000876、002100、002385、002311），煤炭（601088、601225、600188、601898、600348），金属（601899、600362、601600、000630、600019），航运含港口（601919、600428、601872、600026、600018）。002714 单列。各股实际起止按覆盖表。20股的调整份额、股息处理、佣金与整手简化会影响外推，不是20个可直接下单的真实账户。

## 路径一 · 只用仓库即可核对核心结论

在本分支完整检出的仓库根执行。脚本直接读五个分片，不必先写合并文件。Python、NumPy、pandas 即可。完整账本按3,600,000字节顺序拆分，原 gzip 共14,697,012字节。文件校验清单包含分片，整包哈希另存。

```bash
set -eu
cd research/muyuan/R42
sha256sum -c SHA256SUMS --quiet
python verify_public.py
# 如需独立展开，写入新的临时目录
out=$(mktemp -d)
cat ledger.csv.gz.part-?? > "$out/ledger.csv.gz"
cp ledger.sha256 "$out/"
(cd "$out" && sha256sum -c ledger.sha256)
```

[verify_public.py](verify_public.py)从逐日净资产重建主检验，不要求取回私有行情。它核对每条路径累积收益、两段期初期末、全期复合、两个同频对照逐股逐段次数、增股拆分与账本哈希。历史成交价和模型重训仍需下述原始快照。

## 路径二 · 使用授权原始快照完整重算

下列命令使用有30余份原始文件的独立工作目录。变量 REPO 指向本分支仓库根，PRIVATE 指向带 data.csv、input/bars.csv.gz、float36.csv 和 r34/ 的只读目录。r34/ 放 assets.csv.gz、universe.csv 和原21个代码的 npz。使用 Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、scikit-learn 1.8.0、SciPy 1.17.0、openpyxl 3.1.5。关闭优化模式以保留断言。命令不向正式 results 或原始快照写入。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
REPO=$(realpath "$REPO")
PRIVATE=$(realpath "$PRIVATE")
work=$(mktemp -d)
cd "$work"
mkdir -p stage/R42 prior42/R05 prior42/R33
for name in data.csv input float36.csv r34; do ln -s "$PRIVATE/$name" "$name"; done
src="$REPO/research/muyuan"
for name in R37 R38 R39; do ln -s "$src/$name" "stage/$name"; done
cp "$src"/R42/*.py "$src"/R42/inputs.sha256 stage/R42/
tar -xJf "$src/R05/evidence.tar.xz" -C prior42/R05 base.py feature.py frozen locked2.sha256 protocol.txt plan.txt
ln -s ../../data.csv prior42/R05/data.csv
ln -s ../../input prior42/R05/input
cat "$src"/R33/evidence.tar.xz.0* | tar -xJf - -C prior42/R33 signals.csv accounts.csv
sha256sum -c stage/R42/inputs.sha256 --quiet
for step in signals accounts random_control evaluate diagnose flow stress case_study tests; do
  python "stage/R42/$step.py"
done
cd stage/R42
sha256sum -c "$src/R42/ledger.sha256"
split -d -b 3600000 ledger.csv.gz ledger.csv.gz.part-
cp "$src"/R42/*.md "$src"/R42/ledger.sha256 .
sha256sum -c "$src/R42/SHA256SUMS" --quiet
python verify_public.py
```

上游复核在单独的仓库副本执行。需准备原分支 [R33](../R33/)、[R39](../R39/)、[R41](../R41/) 和审阅目录内的原文件。

```bash
set -eu
cd research/muyuan/reviews/R01-R41
python account.py
python reconcile.py
sha256sum -c SHA256SUMS --quiet
```

## 代码与产物索引

| 步骤 | 职责和输出 |
|---|---|
| [signals](signals.py) | coverage、gaps、pit、eligibility、signals、labels、training、weights、correction。按代码日期保存，波段与等待使用原市场日序号 |
| [book](book.py) 与 [accounts](accounts.py) | ledger、orders、fills、cycles、snapshots、audit、performance、restart。未重启使用同一状态。snapshots 是恢复核验所用状态的摘录，程序在内存中序列化完整 State。slot=0 为开盘，正数为零起算的分钟槽开，1 为第二个五分钟槽开 |
| [random_control](random_control.py) | match 和 online 的 draws、random_audit。多进程逐股固定种子 |
| [evaluate](evaluate.py) | test、groups、contrasts、stocks、muyuan、muyuan_cycles、random、tail、omit、paired8、calibration、depth、maturity |
| [diagnose](diagnose.py) | 事后核对委托、主检验、配额与跨窗，输出 bridge、cash_legs、cash_summary。独立同日只再投路径只用于现金归因 |
| [flow](flow.py) | calendar、flow、decision、recovery。确认超时、未成交或期末尚未恢复单列 |
| [stress](stress.py) | 事后按市场代理与波动分层的 state_strata、state_control、state_audit、state_draws，以及 omit_trade 配对删一机会 |
| [case_study](case_study.py) | july_signals、july_fills、july_cycles。重启回放与 restart 原结果逐项比较 |
| [tests](tests.py) | 合成样例独立于行情，测试确认期限、段边界、到期重载、开盘与槽末触发、限价、无报价和股息 |

CSV 比例用小数，收益差乘100为百分点，乘10,000为基点。performance 的 recent 是原账本切段，restart 才是重启。history、minute、main、late、active 分别从2016-12-09、2020-09-01、2023-01-03、2025-09-01、2023-01-03开始，只有 main 截至2025-08-29。部分分组无对应记录时留空。ledger 没有原始行情字段，记录模拟账本。代码列按字符串读取。

## 已运行的检查和勘误

- 复查 R33 工作簿80行汇总及审阅中 E、ET 各228条流水，R39/R41 原表复核与校验均退出0，详见[原审阅脚本](../reviews/R01-R41/audit.md)。本次另对牧原十年 H、R、G 终值、现金和股数逐项断言。未重训此前全部41轮。
- 原输入36项校验退出0。复现 R39 全部3,661条原始报警和五个原预测，核对 R38 旧报警。截断至2025-08-01重算21股特征及往年训练，2,697条预测前缀一致。牧原全规则截断账户、成交、各年与逐笔恢复检查通过。无标签行也能产生决策。
- 基础及压力共337条路径、791,693个日终记录、2,022条切段结果。基础路径序列化恢复5,940个检查点，含终点。全体 A/B/D1 840个决策状态，A/B/A0/B0 日期一致，63,000条预设同频配额及63,000条附加同频配额均核验。仓库独立脚本从净值重算单侧 p=0.0273972602739726。
- 补充跨界核验第一版要求每个跨界订单最后都必须闭合，在601899期末待回补处失败。已改为保留最后未闭合记录并断言余额状态，未改变原始成交或主检验。accounts 的 pandas 空表拼接出现未来版本警告，当前版本两次输出一致。
- signals、accounts、random_control、evaluate 在隔离目录再次运行，首批37个脚本与数据文件字节相同。diagnose、flow、stress、case_study 分别重跑，输出逐字节相同。以上最终退出码均为0。tests 七项通过、verify_public 退出0。重跑使用相同输入与逻辑，不能替代独立未来样本。
- 额外事后核对有单独标记，未进入策略决策。主协议未指定未来执行误差缓冲或前瞻最小可检效应。这里不对前瞻检验把握度作承诺，也没有增加正式显著性主张。

## 原仓保护

只在 research/muyuan/R42 新增研究档案。未改正式引擎、配置和结果，未重跑生产回放、双端回归或CI，未触发交易。分支基准 [原审计](../../../results/data_audit.json) 记录 stock_issues=0、etf_issues=0、production_replay=true，50股136,476行。7只 ETF 中159915覆盖2020-01-02至2026-11-20，1,667行、1,666行可用，缺2021-02-08。159919、510050、510300、510330、510500同期各1,668行、1,667可用。588000自2020-11-16至2026-11-20，1,459行、1,458可用。最后可用观测均为2026-11-19。[完整快照](../reviews/R01-R41/audit.md)。该审计与本轮股票样本分开。

协议提交处远端读取并实测，校验命令退出0。

| 冻结文件 | SHA-256 |
|---|---|
| engine.py | 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80 |
| offline/engine.js | 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945 |
