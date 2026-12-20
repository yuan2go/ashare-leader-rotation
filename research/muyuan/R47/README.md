# R47 · 涨 3% 后要不要立刻追回

**结论为历史经济检验 FAIL，尾部 INCONCLUSIVE。** 在相同卖单上，价格路径 P 减少了严重踏空，也牺牲了原本有利的回落。没有足够证据用 P 替换 B。DRAFT_NOT_LOCKED，T_lock 为空，新 OOS 0。只作模拟。

[先行协议](protocol.md) · [事后对账计划](attribution_plan.md) · [逐臂汇总](report/summary.csv) · [原价账户](report/accounts.csv) · [四项检验](report/tests.csv) · [风险](report/risk.csv) · [数据边界与费用](../R46/reproduce.md)

## 分清发生、可决定和可兑现

- 20 股 177 个 B 意向，175 个成熟。R46 先涨 3% 的 70 个成熟样本中，3 个已经错过原回补决定，67 个首触有合法提前槽。以触线价重新起算到共同终点，27 个先跌 3%、20 个先涨 3%、20 个都没碰到。真正等到原 R0 回调且完成回补的只有 8 个。另有 2 个未成熟意向，1 个已请求提前，保留账户，不计入成熟标签。[去向](report/routes.csv)和[分组](report/paths.csv)
- 在 67 笔可操作机会中 P 请求 47 次，21 次比等待好，25 次更差，1 次相同。平均政策财富差 −20.18 bp，股数差 −26.69 bp，均按 67 笔分母。原来 15 次严重踏空降至 4 次，最差一成平均损失减少 1.98 个百分点。严重并集只有 15 次，未满足 20 次下限。[机会](report/opportunity.csv)
- 最大单根占正收益过半的只有 4 个，分散上涨 63 个，无法从前者概括大阳线规律。完整价格特征包含交易时长、方向、涨跌数量、冲击集中度、回撤与恢复，V 另用相对量，详见[预设](protocol.md)、[列名](report/schema.json)和[计算式](fit47.py)。1,386 个成熟高位触线中，P 对 S 的财富和股数 MSE 分别增加约 1.36% 和 1.10%，V 比 P 又略差。四项主检验 60 日块 Holm 校正 p 均为 1，保留 20/120 日块及不支持项。[分数](report/scores.csv)
- 首报 266 个，其中 177 个波段有二报，89 个未确认。后者 87 个成熟首报若直接卖，平均 Y +80.48 bp。对 175 对都成熟的同波机会，首报与二报平均 Y 分别 −98.39、+12.34 bp，112 对改善，严重次数 24 到 15。两者终点不同，且事后知道有二报。764 个参考峰中，波内首次预警覆盖 84 个，二次确认卖单覆盖 61 个。二报有时延优势也会漏报。[同波明细](report/pairs.csv)、[覆盖](report/peaks.csv)、[首报](report/waves.csv)

## 连续账户与反例

20 股复权可分组合合计资产，2023-01-03 至 2026-08-06 共 870 日，以前一收盘为起点。H_R +76.81%，B +80.05%，必接 +76.29%，简单模型 S +75.69%，P +78.28%，V +77.73%。P 对 B 每日 −0.1131 bp，对随机 +0.0208 bp，随机平均 41.09 次对实际 48 次。相对 B 在 7 bp、一槽、一日压力分别 −0.1090、−0.0373、−0.0939 bp/日。四个行业组分别为负。[压力](report/stress.csv)、[年度](report/years.csv)、[行业](report/groups.csv)、[删一](report/remove.csv)

[顺序替换](report/bridge.csv)从 B 逐笔启用 P。3 笔随后原本能等到回调的交易贡献 −318,748.54 元，其余 44 笔成熟请求 −14,515.26 元，1 笔未成熟按末日盯市 +49,949.62 元，合计 −283,314.18 元。单笔最大拖累为 601899 在 2024-07-12 的决定，−196,559.04 元。金额包括后续复利和规模效应，依赖加入次序。后来是否回调不能成为当时输入。

牧原原价整手截至 2026-12-10。H_R 78,571 股，B 77,371 股，P 76,271 股。P 的两次提前分别贡献 +100、−1,200 股，期末较 B 少 48,887.19 元。[七个指定日期](report/dates.csv)按 H_R 的一半仓位独立假设卖出。9 月 10 日、10 月 28 日、11 月 19 日若首触即接相对原回补分别 −2,400、+1,200、−1,700 股，P 三次均未要求提前。三日均未进入 B，不能计入交易成绩。

## 复现和审计

协议提交 125a90a，执行与对账登记 1e8d067，顺序替换和删尾 57723bf。先核对 R42 固定证据 3e501bdfa56577b0ed575ef618a50a9184c781c7 和已存在的 addendum，36 项输入通过。两种面板、四场景共 1,523,592 个逐日账户行，108,000 条单股随机路径。101 个基准可决策点删掉未完成柱及其后所有柱，24 个特征及预测一致。两个面板共 70 次顺序替换、247 对预警。已执行 R42、addendum、R43、R46 公开复算，R47 全流程和公开复算，退出码均 0。

仓库根目录运行，公开复算无需行情。Python 3.12.16，numpy 2.3.5，pandas 2.2.3。正式双端核验另需 Python 3.11。

~~~bash
set -eu
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
src="$PWD/research/muyuan"
(cd "$src/R47" && sha256sum -c SHA256SUMS --quiet)
cd "$(mktemp -d)"
python "$src/R47/verify47.py"
~~~

用授权快照重算时按 [R43](../R43/reproduce.md) 准备 36 项，stage/R42 至 R46 使用完整归档，勿移走其校验表。工作区以全新副本承接输出。

~~~bash
cp -R "$src/R47" stage/R47
mv stage/R47/report expected47
mv stage/R47/SHA256SUMS expected47.sha
for f in touch47 fit47 accounts47 eval47 diagnose47 bundle47 bridge47 verify47; do
    python "stage/R47/$f.py"
done
for f in summary bridge tests pairs risk stress scores prefix; do cmp "expected47/$f.csv" "stage/R47/report/$f.csv"; done
~~~

每个场景包保存 events、journal、余额变动、篮子资产、每日差额、随机概率、抽样与终值。预测包保存完整高位集、预测与权重。未上传含价委托、缓存、私有路径，保留[私有指纹](report/private_index.csv)。空白和未成熟不记零。blocked、UNKNOWN 和价格带代理均保留不确定性。原价仅 5 股和牧原，缺 305 个股日逐日证实，末段日历未全交叉核验。存续股选择、反复查看旧资料、权益与税费假设和成交队列缺失限制解释。上述费用、样本和原包覆盖沿用 [R46 复现说明](../R46/reproduce.md)，本次未运行正式全池、CI、实盘或新 OOS。
