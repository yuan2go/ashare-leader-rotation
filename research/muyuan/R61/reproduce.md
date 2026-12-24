# R61　复现与前瞻账本使用说明

[主报告](README.md) · [协议](protocol.md) · [明细表](tables.md) · [输入与制品摘要](report/manifest.json) · [账本起点](report/genesis.json)

## 历史研究

使用 [R60 的私有目录及依赖](../R60/reproduce.md)。在研究分支仓库根目录运行，保留 Python 断言。实测 CPython 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1，复用 R60 的独立 scipy 1.17.0 等研究依赖。EV 含 R34-verified、R53-diagnostic、R54–60 各原封存目录及 R60/v1/recheck。ALR 是有历史输入的主项目，LAKE 是 Alpha Lake 的 data/lake。输出使用独立新目录。命令不会联网采集或触发交易。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$r = 'research/muyuan/R61'
$ev = $env:R61_EV
$out = Join-Path $ev 'R61/reproduction'
function Invoke-R61Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw 'R61 failed' }
}
Invoke-R61Python scripts/check_integrity.py
Invoke-R61Python "$r/verify61.py"
Invoke-R61Python "$r/test_r61.py"
Invoke-R61Python "$r/source61.py" $ev $env:R61_LAKE $env:R61_ALR $out
Invoke-R61Python "$r/stats61.py" $ev $out
Invoke-R61Python "$r/score61.py" $ev $out
Invoke-R61Python "$r/freeze61.py" $ev $out
Invoke-R61Python "$r/ledger61.py" init $out
Invoke-R61Python "$r/ledger61.py" audit $out
Invoke-R61Python "$r/check61.py" $ev $out
```

verify61.py 无参数仅需标准库，核对本轮及上游公开摘要、Holm、误报和分组勾稽。首次归档才以输出目录作为唯一参数导出白名单，要求 report 目录不存在且账本只有 INIT。比较历史复算用解析后的 results、groups、power、crosscheck，不以不同开账时刻的记录摘要作为一致性要求。私有 JSON 和公开 LF 摘要分别记录。模型浮点数可能有平台末位差异。

1. source61 校验 R60 的 17 个私有制品、R59 及更早的原件和锁，重读 408 个分区。历史沿用 R60 的年度扩窗、共同键和留出，未用结果重拟合阈值。R34 的收盘乘当日复权因子，R44 错价隔离。固定组同行同口径。回填同行用 R57 日历、挂牌 120 市场日、非 ST、未退市、非停牌及当期申万一级。对数收益从当日向前累加 1 至 10 日的最小值不高于 log(0.9) 为回撤触发，单日不高于 log(0.95) 为急跌。市场与回填同行均去掉原 21 股。同行比例只作事后标签。
2. alarm61 只对已发预测计算滚动分位。历史回放预先建立匹配索引，用途限于结算。每次警报先占一个名额，在命中可证之前与误报占用相同。警报当天算第一个市场日，命中 t+11 才释放，否则 t+242 到期。路径未知和未成熟不进入精确率分母。对照 f4 和 d4 移动环境组，M3 及更早特征不动。等额对照逐股分别在第 b 次成熟误报截尾，b 取两模型的较小误报数，b 为零则两边均不发。即使全组总误报数相同，逐股截尾后的总数也可能变化。
3. stats61 先封存开发功效。score61 在该锁后接回独立评价期，比较按决定日的 Brier 相对改善和按事件日的召回差。各层以四项新比较加 R60 已登记的 20 项一起校正。原轮文件保持不变。日期重抽同步覆盖全部股票。单侧中心化 p 为 (1 + 重抽统计量至少为两倍观测统计量的次数)/10001。分组不重复筛选主项。
4. check61 重新读取 R34 价格，滚动触发和反查预警机会，用逐日占额向量而非发警记录列表复算所有预算，逐笔验发出日、成熟、命中日与提前量。对重抽显式生成日期频数矩阵，复算 24 组区间及 p。verify61 另按并列秩检查 Holm。
5. results 的 coverage.events 是上游 E 正例，终点的 n 才是可评首发。8、4、12 代表滚动误报上限，equal 代表事后等额。issued 为全部警报，alerts 为成熟警报，false242 的分母是预热后可评股票日。groups 中 ref 为计算压力和剔除路径时使用的最后合格决定日，日期等权对每个有可评首发的日期先算日内平均。isolated 仅表示同行触发比例较低，broad 可同时出现。2026 只有部分年度。

## 前瞻账本

私有工作目录为 EV 下的 R61/v1，与重算副本分离。models.json 保存按 R60 原目标函数用牛顿法复原的 9 折 2026 年参数，包括训练均值、总体标准差和截断 ±5 后的系数。冻结时只用 2025 年末已成熟训练行，按 R60 在 2026 年实际使用的代码及行业映射确定模型，遇到不在映射中的组合拒收。评价期预测只用于数值对账。公开仅留[模型身份与误差](report/freeze.json)。过期模型禁止跨年沿用。

**当前只有一条真实 INIT。** 账本支持有凭证的批量输入、打分、预热、预警、结算和校验，未接入自动数据采集或调度。现有历史面板不满足当天输入。没有把既有行情回填成前瞻样本。2026 年余下交易日无法攒满 60 条新预测，年内即使取得合格输入也只有概率观察。下一年度需另行封存 2027 年合格训练折并做账本版本衔接，当前程序拒绝用 2026 折外推。

- 运行 ledger61.py audit 加私有工作目录，检查顺序号、前序哈希、记录内容、时间顺序、模型和协议身份。只用 init 创建新目录。记录逐个以排他创建写入 forward，内容内含预测输入、证明清单及摘要。公开起始哈希锚定首条。哈希链提供本机改动检查，不能代替第三方时间戳、独立保管或外部备份。后续链尾须另行留存以发现整段截尾。
- 有经核验的新输入后，ledger61.py ingest 加私有工作目录及输入 JSON 路径。每个文件旁须有同名 .receipt.json。只接收审核过的上游数据，程序检查格式、摘要和时钟顺序，不能单凭声明证明供应商历史版本真实性。所有源证据和记录留在本机。
- 凭证字段为 payload_sha256，pit_verified、calendar_verified、universe_verified、versioned 四个真值，evidence 为同目录证据文件名到 SHA-256 的非空映射。published、visible、received、checked、effective、permitted 分别记录原始公开、供应商可见、取得、质检、生效及许可时间。带时区 ISO 8601，纯日期按北京时间 23:59:59。采用整批最晚时刻。预测批须在北京当日收盘后至 20:00 之间完成，当日收盘信息不可由未来取得的文件补发。
- 输入含 sessions，依次列出自 2026-11-20 起至已确认交易日的完整市场日历，固定已写前缀。FORECAST 的 kind 取该值，day 为当日，items 数组各项含 code、layer、sector 和 features。特征按 R60 同一生效口径和 [R60 清单](../R60/report/manifest.json) 的第 1–4 组原值输入，键集合须完全相同，M2 从中抽取，禁止附入标签。仅输入共同资格已核验行，按日单批，拒收重复日期。未通过资格或缺失的行不得填零。
- OUTCOME 的 kind 取该值，forecast 为既有预测序号，code 为对应股票。dates 与 close 是 t−19 至 t+11 的 31 条交易日和同期复权收盘，缺失用 null。达到 t+11 并有收盘凭证后才能追加一次。程序据此重算首发、是否命中及提前日，历史预测记录只读。未结算项保守占额，晚到的结算不改变已发警报。正式验收仍要求 T_lock 和独立 PIT 审核。
