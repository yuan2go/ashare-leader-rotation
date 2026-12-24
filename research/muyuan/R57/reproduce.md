# R57　复现与核验

[事前协议](protocol.md) · [完整报告](README.md) · [输入和输出摘要](report/manifest.json) · [独立复算](report/crosscheck.json)

## 输入

在 ALR 仓库根目录运行。实测 Python 3.11，numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1，断言开启。仅核对公开汇总可运行 `python -B research/muyuan/R57/verify57.py`。完整重算需要私有原件。

- EV 沿用 [R56 证据目录](../R56/reproduce.md)，含 R34-verified、R53-diagnostic、R54/v1、R55/v1 和 R56/v1。复核 R42 记录的行情锁和 R53–56 派生摘要。ALR 指向保留 data/pit_csi300/compiled/pit_membership_monthly.csv 的主项目根目录。LAKE 指向 Alpha Lake 的 data/lake。保留历史 is、oos 文件夹原名，不据此认定自然样本外。
- 使用两套 step1b_catalogs 的 instruments_all、raw_daily_bars、pit_st_status、daily_basic 和 sidecars 的 sw2021_industry。逐项校验文件 SHA-256 与行数。资金控制沿用 R54 坏键置缺、滞后一日、20 日至少 15 条，不再引入新资金信号。清单和私有账本校验值见 manifest。公开 JSON 使用 LF，私有 JSON 记录本机原字节摘要。
- OUT 必须全新并位于仓库外。研究时钟为北京时间 t 日 20:00，日期精度按 23:59:59 处理。原件公开、供应商可见、系统取得、质检完成及生效和许可时点缺任一项均不能进入严格层。本地快照缺足够的修订和历史可见证据，只有受限历史诊断。没有任何交易模拟。

## 命令

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R57'
$ev = $env:R57_EV
$out = Join-Path $ev 'R57/reproduction'
function Invoke-R57Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R57 exited $LASTEXITCODE" }
}
Invoke-R57Python scripts/check_integrity.py
Invoke-R57Python "$r/test_r57.py" -v
Invoke-R57Python "$r/inputs57.py" $ev $env:R57_LAKE $env:R57_ALR $out
Invoke-R57Python "$r/trace57.py" $ev $out
foreach ($phase in @('dev','eval','purged','paired')) {
    Invoke-R57Python "$r/fit57.py" $out $phase
    if ($phase -in @('dev','eval')) {
        Invoke-R57Python "$r/score57.py" $out $phase
    }
}
Invoke-R57Python "$r/controls57.py" $out
Invoke-R57Python "$r/check57.py" $ev $out
Invoke-R57Python "$r/explain57.py" $ev $out
Invoke-R57Python "$r/verify57.py"
foreach ($k in @('trace','power','results','controls','crosscheck','explain')) {
    $local = Get-Content -Raw -Encoding utf8 "$out/$k.json"
    $saved = Get-Content -Raw -Encoding utf8 "$r/report/$k.json"
    if ($local.Replace("`r`n","`n") -cne $saved.Replace("`r`n","`n")) {
        throw "check numeric differences in $k"
    }
}
```

首次归档在 report 尚不存在时给 verify57.py 传 OUT 生成六份公开汇总和清单，拒绝覆盖已有报告。重算时不传 OUT。精确文本对比假定相同数值库与线程环境。跨环境复核应区分微小舍入和实际差异，独立复算容差为 1e−10。

## 口径和账本

1. 日收盘乘当日复权因子。R44 收盘冲突置缺，R34 计算原篮子和目标，Alpha Lake 计算替代股。复用原固定 g4 的有效位置，按 R55 的实际上市、停牌、ST、退市和此前 20 日波动资格恢复外部成员。原篮子当日及五日 D 与 g4、g10 连同缺失位置逐项对账。W² 为按人数加权的组内总体方差。每一替代股继承所替代成员的经济组，同时要求申万一级一致。
2. 每日对每一目标分别作无放回近邻匹配。候选含沪深 00、30、60、68 开头的非池股票。按日历取 t−1 流通市值，历史相关在 t−120 到 t−1 按成对有限值计算。匹配和随机对照共用合格集合，缺口不改用其他行业。随机优先级以 5702 生成 1000000×10 矩阵，按六位代码索引。私有 pairs.npy 各列依次为日期序号、目标序号、原股序号、11 个替代代码、原股对数市值与相关、11 个替代对数市值及 11 个相关。balance 按评价日各有效成员加权，smd 分母为原成员总体标准差。
3. 年初固定截尾，按目标所在组或一级行业排除历史曾属该行业的全部股票，另排除目标与牧原。先按完整风险键构造错位与迟一日对照，再筛训练和测试键。训练标准化、截尾、截距及非截距惩罚沿用 R55。相同设计矩阵缓存一次拟合，H2/H3 及 H5/H6 的扩展列集分别相同，基准各异。预测与标签分进程封存。purged 对训练也删除窗口重叠行，评分再删重叠日。未重算特征的历史滚动窗口，不将该敏感性描述成完全未接触 2024 年。
4. results 的 year 和 sector 每行依次为样本数、组内改善、删该组后改善。months 为样本数、月内改善、对全期的贡献。drop 以样本数定最大，平手选排序最小者。inside、outside、post、no_overlap 分别指两月、其余、2025 年以后、剔除跨窗标签。controls 的 orig、match、rand、both 分别对应共同键原篮、替代、随机和已控制匹配三项后加入原变量。所有 skill 和 contribution 乘 100 为百分数和百分点。区间为基本区间，诊断 p 以 1% 为界。正式缺证据时 p 占位 1。
5. trace 对原 64 个组合使用四因素及组外三因素子集权重，替换前后损失差除以所在组合全期基准损失。explain 为事后说明，在相同权重下将误差平方分为平均偏差平方与总体方差，数组按此顺序。between_share 为 ΣX²/ΣD²。旧差距和新模型贡献分开核对。

## 纠错与验证记录

- 初次输入对账发现 2016 年上半年原篮子有 R34 预热历史，替代篮子没有满 120 日的 Alpha Lake 历史。分开预热后重建到私有 v2，未使用 v1 训练。首次旧账核对又发现每种留出有 217 条待成熟及 10 条路径未知，现先核全量再取 16,734 个共同成熟键。
- 初次匹配对照在回填层多出 8 个主检验共同资格外的预测键。保留原辅助账本于私有 before-common-keys，补齐主检验全部有效列条件，重新拟合匹配臂。主预测、功效、窗口剔除和主评分保持原封存值。
- 最终数据构造、旧差距复核、拟合、评分、对照、偏差分解、九项合成测试、独立复算、汇总检查及冻结校验退出码均为 0。复算从 R34 价格比值重新求 V，以直接取模抽样复核 36 组区间与 p 值，核对 48 个主臂与留出数值和 90 个对照。另在两层 2025 年首个留出折用单列目标回归复核共 228 组预测，未逐折另写第二套拟合器。
- 三份输入锁一致。engine.py SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。未运行 CI、双端回归或生产回放，未生成新的 stock_issues、etf_issues、ETF 覆盖或 production_replay。无真实下单。
