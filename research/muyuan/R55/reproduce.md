# R55 复现与证据层级

[先行协议](protocol.md) · [报告](README.md) · [输入输出摘要](report/manifest.json)

## 资源与时间

- 在 ALR 根目录运行。本次 Python 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1。沿用 R54 的日历、行业留出、标准化、正则和推断函数。只读本地素材。新建仓库外的 OUT，每个阶段单独运行，不使用 python -O，已有输出不能覆盖。下列命令用 PowerShell，三个环境变量为已有目录的绝对路径。
- EV 是本地证据父目录。R34-verified 下 assets.csv.gz、universe.csv 和 21 个 48 槽 npz 由 [R42](../R42/inputs.sha256) 的 23 项摘要核对。按 [R44](../R44/report/bar_review.csv) 隔离 600428 三个日线及分钟日，牧原另隔离 16 个分钟日。日 OHLC 按同日因子相乘。槽内比值不依赖同日共同尺度。分钟盘中价格取首开及逐槽收盘，首开前的隔夜跳空不属于分钟路径。日线标签保留隔夜变化。
- EV/R53-diagnostic 需要 sources.json、panel.parquet、features.parquet，EV/R54/v1 需要 governed.parquet、extras.parquet、features.lock、inputs.lock。旧特征是 R53 本地 f75fc8d 封存的无未来标签面板，R54 在 1ab1cf8 登记输入摘要。使用全日字段，重新定义风险集，不承接 R53 的下跌筛选。没有上传逐行行情及预测。仅用 Git 仓库可检验公开汇总和合成逻辑，不能替代私有数据复算。
- LAKE 为 Alpha Lake 的 data/lake。重新查读 step1b_catalogs 下后缀 0c4932fcbede084b 和 8ba027d4663de16e 的名册、每日原始价格、复权因子、停牌及 ST 字段，并读 sidecars 下 sw2021_industry_is、sw2021_industry_oos。每文件核对 SHA-256 和行数。ALR 指持有 data/pit_csi300/compiled/pit_membership_monthly.csv 的本地主工作区。换手、资金及原同行收益控制复用既有签名特征，不重复调用供应商。
- 数据时钟截至 2026-11-20。实际评价的 20 同业于 2026-08-06 截尾。跨月计算保留 21 个交易日价格，以免历史波动在月份边界丢失。首次纳入按 ALR 日历定位，上市早于日历起点的在 2016 年起已足龄。沪深主板、创业板和科创板口径与 R53 一致。退市日起不再参与。PIT 不能通过回填行业或当前复权快照证明。信息不足时两层代理均保留偏差。

## 运行

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R55'
$ev = $env:R55_EV
$lake = $env:R55_LAKE
$alr = $env:R55_ALR
$out = Join-Path $ev 'R55/reproduction'
function Invoke-R55Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R55 exited $LASTEXITCODE" }
}
Invoke-R55Python scripts/check_integrity.py
Invoke-R55Python "$r/test_r55.py" -v
Invoke-R55Python "$r/panel.py" $ev $lake $alr $out
foreach ($phase in @('dev','eval')) {
    Invoke-R55Python "$r/forecast.py" $out $phase
    Invoke-R55Python "$r/evaluate.py" $out $phase
}
Invoke-R55Python "$r/crosscheck.py" $out $ev
Invoke-R55Python "$r/sorting.py" $out
Invoke-R55Python "$r/common.py" $out
Invoke-R55Python "$r/verify_report.py" $out
```

无私有输入时省略中间生成步骤，单独运行 test_r55.py 及不带路径的 verify_report.py。

## 怎样读取结果

1. panel.py 核实旧标签以外的输入及复权收盘、σ，按代码升序、固定层先于回填层、G 先于 M 的顺序逐次抽滞后量。不同股票和层的 lag 存在 panel.lock。G 的分母先按资格和行业非空限定，再检查前 20 日有波动和当日有收益的比例。固定外部组要求三个均有，回填外部组剔除同一二级行业。M 的五日均值要求连续五个有效市场日。三臂和额外延迟共用键。
2. 基准 B 为 R54 的 27 项加本轮 13 项。G、M 分别 12 和 10 项。G 先比较 B 与 B+G，M 再比较 B+G 与 B+G+M。R54 资金控制是截至 t−1 的大额净流、小单反向及小中超大三档占比，沿用金额差异 >1% 置缺、20 日至少 15 日。同期复权价换手相关和行业背景均只作代理。M 对比的 B+G 会在 M 的共同训练键重新估计。
3. 年初历史只截到上年末，标签必须 t+11 已到且 t 至 t+10 路径完整。历史中曾属被留出组的股票与当前目标一起排除，牧原永不入训。仅对排除集合完全相同的测试股复用拟合。连续回归截距不受罚，使用截尾后重新中心化的岭回归闭式解。分阶段输出纯预测和训练折，先封存开发预测和功效，才运行评价。评价期不输入未成熟标签。
4. 两种误差均按成熟股日等权。完整 870 日含空日同步抽样，基本区间由 2S 减重抽比率分位数给出。中心化检验使用每日配对损失和与数量，按样本行数还原均值。止于 60 日主块，20 和 120 日只作敏感性。开发期 728 个市场日中，某年有同业缺训折或无成熟预测即不计该完整年。功效用 870 日、3% 备择，模拟和正态取小者。连续幅度用 E 的两类门槛额外限制。诊断 Holm 始终同时包含四项，正式未决项另记 1。
5. results.json 按证据层、增量组、peer 或 MY、终点索引。coverage 每项为牧原标志、合格风险股日、共同特征可用数，issued 为真正可预测数。V 为对数日波动量级，E 为双向大行情，U 为期末上涨，K 为顺势，F 为固定 5 个对数百分点。skill、fake、delay、interval 均为相对改善比率，乘 100 为百分数。V 的平均值乘 100 为日波动百分比。校准二元组为截距与斜率，未收敛则为空。按样本量剔除最大日期和一级行业，平手按小者。
6. crosscheck.py 另从 R34 生成收益、未来路径高低比与结果，通过直接循环索引校验主比较区间和 p。sorting.py 在登记的 E 分位外附加相同预算的基础模型及 V 排序，expanded 表示未来 V 大于 t 日已知 20 日均方根。这些附加项仅用于解释，年内分位需要完整年度的预测序列，不是当时可执行的警报。
7. common.py 为看到初步结果后追加的诊断，限制到两层已发预测的同一批成熟键重算误差，另核对各层原始 E 最高五分之一的阈值与绝对行情，不重新训练或调整主统计。export.py 只提取预先列明的五份汇总及摘要，第二个参数要求全新目录，不参与复算。
8. 本机原始 JSON 使用系统换行。发布汇总统一 LF，manifest 分开记录本地摘要和发布摘要。复验时数值比较容差 1e−10。未执行生产回放、CI、双端回归、模拟成交或下单，没有新的 stock_issues、etf_issues、production_replay。两份引擎和三份输入锁在 scripts/check_integrity.py 单独检查。

本次核验退出码均为 0。engine.py 实测 SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。三份输入锁匹配。首次连接空历史与首月价格面板时 pandas 2.3.3 提示未来版本可能改变空列类型推断，本次未更换版本。
