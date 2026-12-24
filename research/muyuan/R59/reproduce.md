# R59　复现、核验与归档勘误

[主报告](README.md) · [协议](protocol.md) · [原料与制品摘要](report/manifest.json) · [独立核验记录](report/crosscheck.json)

## 一　输入及命令

仓库根目录运行。实测 Python 3.11.18、numpy 2.4.6、pandas 2.3.3、pyarrow 23.0.1，启用断言和 UTF-8。克隆仓库后可运行合成测试与无参数 verify59.py。完整重算需本机授权原件，所有中间制品留在仓库外。

- EV 沿用 [R58](../R58/reproduce.md) 的证据根目录，包括 R34-verified、R53-diagnostic、R54/v1、R55/v1、R56/v1、R57/v2、R58/v1。R42 清单中 23 项原料、R44 隔离、R53 输入以及 R54–58 派生摘要沿用前轮。ALR 指向保留 data/pit_csi300/compiled/pit_membership_monthly.csv 的主项目，LAKE 指向 Alpha Lake 的 data/lake。
- 重读两区 step1b_catalogs 以及申万行业 sidecar，沿 R57 读取器校验 408 个文件的行数及 SHA-256。抽样和外部行情重读相关分区，不重复计数。另核对两区资金流清单和 R54 治理后控制。历史快照以实际版本为准，目录名 oos 不等于自然样本外。
- 北京时间 t 日 20:00 截止。严格层须核对原件公开、供应商可见、系统取得与质检完成的最晚时点，并满足生效与许可时间。日期精度按 23:59:59。历史回填、名册和复权修订缺完整时间证据，不能作正式 PIT。仅预测，不涉及费用、成交或下单。

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$r = 'research/muyuan/R59'
$ev = $env:R59_EV
$lake = $env:R59_LAKE
$out = Join-Path $ev 'R59/reproduction'
function Invoke-R59Python {
    python -B @args
    if ($LASTEXITCODE -ne 0) { throw "R59 exited $LASTEXITCODE" }
}
Invoke-R59Python scripts/check_integrity.py
Invoke-R59Python "$r/test_r59.py" -v
Invoke-R59Python "$r/lake59.py" $ev $lake $env:R59_ALR $out
Invoke-R59Python "$r/features59.py" $ev $out
Invoke-R59Python "$r/fit59.py" $out dev
Invoke-R59Python "$r/loss59.py" $out
Invoke-R59Python "$r/fit59.py" $out eval
Invoke-R59Python "$r/score59.py" $out
Invoke-R59Python "$r/check59.py" $ev $out
Invoke-R59Python "$r/review59.py" $out $lake
Invoke-R59Python "$r/verify59.py"
foreach ($k in @('results','power','calibration','crosscheck','review')) {
    $a = Get-Content -Raw -Encoding utf8 "$out/$k.json"
    $b = Get-Content -Raw -Encoding utf8 "$r/report/$k.json"
    if ($a.Replace("`r`n","`n") -cne $b.Replace("`r`n","`n")) {
        throw "inspect numeric differences in $k"
    }
}
```

OUT 必须全新。首次归档时才为 verify59.py 传 OUT 和 LAKE，复核抽样后导出五份汇总和清单，拒绝覆盖已有 report。私有校验值基于本机字节，公开汇总统一 LF。文本精确比较假定同版本同线程，跨环境核对需区分数值舍入与实质差异。

## 二　关键口径

1. 2019-12-31 抽样框限定 00、30、60、68 开头的沪深股票。按流通市值、代码排序，以零起名次分五档，行业代码、档位升序，numpy.default_rng(5902) 独立抽取。每日重查交易资格。日收盘乘当日因子，停牌和缺价置缺。行业重合按当日或此前原 20 股曾有该申万一级分类保守排除，即使该股当日没有发预测也排除。2019 年按 5 个原池行业筛选，其余行业变化按逐日规则处理。外部极端状态市场同时排除 21 和 130 股，只作描述分组。市场有效成员最低 2,100，覆盖最低 90.44%。
2. 固定和回填全模型从 R58 取 Z 和历史 C 原值，附加四个历史发生率、波动倍数历史分位和交互。原 R58 风险样本两层均 17,355 条，回填有一行缺二级行业，进入候选前已剔除。个股简模用相同原料重算价格和波动，完整列见 features59.py 的 OWN。BRIDGE 与 EXTERNAL 在训练时均读取 BRIDGE 面板。外部行业与训练集合无交集，可共用每年一折，原池逐行业留出。牧原未进拟合或其他股票的特征。原池完整 Z 的宽市场历史含当时符合资格的其他市场股票，跨行业验证专用模型不使用此输入。
3. 截至 t−11 才使用历史标签，四类频率与倍数分位取市场日 t−130 到 t−11，至少 90 条有效。原 C 取 t−70 到 t−11，至少 45 条。错位按有效行滞后，迟一日按完整市场日。各层共同键同时要求基准、真实、错位与延迟可算。E 为原双侧 1.5σ√10 阈值收盘触线。开发期、评价期先按年末价格截断再计算训练标签，按年扩窗。同一目标及历史曾在留出行业的所有股票均被排除。
4. 训练均值和总体标准差，截到 ±5。平均交叉熵或半均方误差，加 0.05 倍非截距平方和，截距不惩罚。逻辑回归梯度最大绝对值小于 1e−9。V 原始零值只在训练取对数时设 1e−6 下限，分布还原后在 V 原始值上评分。私有预测文件只含当时可见键、尺度和概率等，不含评价标签。同折正尺度与排序后的指数残差相乘得到离散经验分布。CRPS 使用绝对差均值减半个配对绝对差均值。概率事件用包含端点的独立二元模型，H1 另比较分布隐含的右尾概率。
5. 20/60/120 日同步循环块均含空日，种子 5301，10,000 次，基本区间。0.99 倍基准损失减扩展损失的中心化单侧检验。六项同族 Holm。开发期按 3% 对 1%、首位 0.05/6，以正态与模拟较低功效判断。缺条件的正式 p 保留 1。外部只作迁移诊断，不回流开发。
6. results 各项 skill、fake、delay、prior 以基准损失作分母。year 和 sector 行为样本数、组内改善及剔除该组后的改善。最大行业和日期按样本数，平手取排序最小者。clean 只剔除 t 至 t+10 与 2024 年 10–11 月相交的评价行。calibration 中 low 和 high 分别为低于下界和高于上界的比例，excess 为全样本平均的上界超出距离，未超出记零。概率 bins 按该模型概率、日期、代码排序后分五档，每档为样本数、平均预测和实际频率。比例乘 100 转为百分数。review 是事后按原抽样档和当日行业的描述性审计。

## 三　核验和勘误

- 首轮 Windows 把 external.parquet 与 EXTERNAL.parquet 解析到同一文件，派生特征覆盖了研究输出中的外部中间面板，原始行情、旧轮次和训练输入来源未改动。改为 raw_external.parquet 与 EXTERNAL.parquet，新增文件存在检查和大小写冲突检查。在私有 v2 从原始快照重建，恢复的原始面板与首轮 lake.lock 预先记录的 SHA-256 一致，抽样、四份特征、lake.lock、inputs.lock 逐字节一致。核对开发、功效和评价封存后沿用原预测，未重新拟合第二套预测。重新评分和独立核验均与首轮结果逐字节相同。首轮目录仅供追溯，以 v2 为准。
- 9 项合成测试，包括时序峰谷、连续下跌、t+11、历史截断、区间及 CRPS、抽样分档和原逻辑回归一致性。check59.py 从 R34 和重建的外部原始面板重算价格路径，直接积分预测 CDF 复核 CRPS，按抽样日期频数矩阵重算区间与 p。共核对 144 个改善率、72 组区间与 p 值、728,355 个股日与模型臂的分布评分，容差 1e−10。该次数含多模型重复，未视为独立样本。未用第二家供应商验证行情。
- 数据重建、模型训练、评分、扩样复核、独立复算、合成测试、汇总及冻结检查最终退出码均为 0。三份输入锁一致。engine.py SHA-256 为 090dc7f92ca6f90f4e76ad07a5606dfbbac7a044e87ab572215dce54d38bda80，offline/engine.js 为 26094e36ba5c79a243cce72fa5604e723fd485f851da237360b6228bc05ef945。
- 没有运行 CI、双端回归、生产回放或真实交易，未生成新的 stock_issues、etf_issues、ETF 覆盖或 production_replay。
