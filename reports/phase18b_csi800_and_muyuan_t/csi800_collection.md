# Phase 18B 中证 500/800 采集验收

逐月复核了 142/143 个 CSI 500 成分截面。2015-01 至 2026-10 的截面从次月首个交易日生效，覆盖冻结日 2026-11-20。2026-11 归档查询两次返回空表。

| 项目 | 实测 |
| --- | ---: |
| CSI 500 / CSI 800 生效成分行 | 68,307 / 109,847 |
| 科创板剔除行，CSI 500 / CSI 300 | 2,693 / 1,060 |
| CSI 300 与 CSI 500 同月重复成分行 | 0 |
| CSI 800 历史母池股票 | 1,462 |
| 可复用的签发 CSI 300 行情列 | 640 |
| 增量行情采集任务 | 1 / 822 |
| 财报期 / 原始财报行 | 51 / 454,322 |
| 单股利润表和资产负债表核对下载 | 5 只 |
| 实际有资金流回包的股票 / 母池 | 5 / 1,462 |
| 资金流行 | 13,990 |

母池财报的初始版本初筛保留 56,122 条。按 Phase 13 签发公告表初筛对齐 39.57%，修订标记覆盖 100.00%。这些比例待全量单股公告与净资产口径核对后更新。财报分页以实测的 12,000 行上限续页。

两轮合计发出 237 次 HTTP。首轮 211/220，以 11 月归档空表结束。续采 26/26，触及硬预算，最小请求间隔 1.156 秒。原始回包及凭证保留于工作树本地的 `data/pit_phase18b/raw/`。

离线编译已输出两份生效月成分表及覆盖审计，随后因缺少逐股证券名录续采凭证退出 2。完整面板验收和研究入口均退出 2，全程 0 HTTP。因子法庭、L3 消融、组合对照、OOS 置换和晋级门槛均待数据就绪。Phase 18B 的 `stock_issues` 与 `etf_issues` 未评估，`production_replay = false`。

后续用 Python 3.11 在本工作树继续。采集从本地凭证恢复，并复查冻结月归档。

```powershell
python -B -X utf8 scripts/fetch_phase18b_csi800.py --collect --max-requests 220 --rate-interval 1.15 --settings-root ../ashare-leader-rotation
python -B -X utf8 scripts/fetch_phase18b_csi800.py --compile
python -B -X utf8 scripts/fetch_phase18b_csi800.py --verify-only
python -B -X utf8 scripts/run_phase18b_csi800_study.py
```
