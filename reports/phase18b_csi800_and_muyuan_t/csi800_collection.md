# Phase 18B 中证 500/800 采集验收

## Phase 18B.2 托管续采

托管程序一次运行一批 `--collect`，沿用原始凭证和采集器的单写锁。批次达到预算后正常接续。遇到 429 时尊重 `Retry-After`，按连续受限次数增加冷却，并上调请求间隔。连续两个到达预算且传输失败率不高于 5% 的批次逐步恢复速度。默认单路 220 次一批，初始间隔 13.5 秒，间隔范围 4–30 秒。冷却截止、批次数和数据进度随状态落盘。

从 Phase 18B 工作树运行下列命令。最后一批确认采齐后，托管程序依次运行离线编译、验收和研究。每一步通过后才进入下一步。

```powershell
python -B -X utf8 scripts/run_phase18b_csi800_supervisor.py --run --settings-root ../ashare-leader-rotation
python -B -X utf8 scripts/run_phase18b_csi800_supervisor.py --status
python -B -X utf8 scripts/run_phase18b_csi800_supervisor.py --stop
```

`--status` 读取 `data/pit_phase18b/raw/supervisor/status.json`。单股 ETA 来自采集器的 `collection_progress.json`。`--stop` 请求在批次边界或冷却期间停止，保留续采凭证和冷却截止时间。

## 续采检查点

冻结期成分验收覆盖至 2026-11-20，2026-10 月末截面在 11 月首个交易日生效。11 月归档空表单独记录。冻结月空表编译、凭证核验、限流停机及权益入账均有零 HTTP 回归用例。

本检查点已结批累计 4,321 次请求。一轮受限后的中断批次没有完整请求计数。已结批确认增量行情任务 **395 / 822**，资金流 **644 / 1,462**，单股财报核对 **88 / 386**。51 个报告期完整。复用签发证券名录 822 只，扩展 Phase 13 签发凭证中的实际披露日 35,942 条。补采 2014 年前三季正式披露后，有 3,471 个母池财报可用已核验公告日，单股核对任务由 1,456 只降至 386 只。补齐单股核对后再签发财报对齐率。

并发采集的一批出现 417 次 429。后续改为单路并先按四秒间隔采集。本检查点再遇 429 时，已结束当批，等待 90 秒并调为六秒间隔。批次复用成功回包凭证。

读取包含下一批新增凭证的逐股零 HTTP 复核已有 403 只通过，418 只仍缺凭证，1 只有待核验的权益缺口。已归档 46 份官方公告 PDF。原始回包保留在独立工作树。

- 000155.SZ 的转增股份归重整投资人，原股东股数不变，恢复上市参考价为 ¥10.27。[川化股份转增实施公告](https://static.cninfo.com.cn/finalpage/2016-12-10/1202868053.PDF) · [恢复上市公告](https://static.cninfo.com.cn/finalpage/2017-12-18/1204231959.PDF)
- 000525.SZ 的普通股东获配比例与除权参考价分别核算，参考价 ¥9.07，转增股份于 2024-12-13 复牌当日上市。[除权专项意见](https://static.cninfo.com.cn/finalpage/2024-11-16/1221743101.PDF) · [转增登记进展](https://static.cninfo.com.cn/finalpage/2024-11-20/1221778041.PDF) · [复牌公告](https://static.cninfo.com.cn/finalpage/2024-12-13/1222007211.PDF)
- 001914.SZ 自 2019-12-16 由 000043.SZ 换码。同一上市主体按旧证券代码补足 1,207 条历史涨跌停价，经逐股行情校验通过。[换码实施公告](https://static.cninfo.com.cn/finalpage/2019-12-16/1207164397.PDF)
- 002192.SZ 三次现金业绩补偿的登记及中国结算派发日期早于首个生效成分日，故策略无应收权益。三次公告对应四条原始记录。[2016 年度](https://static.cninfo.com.cn/finalpage/2017-08-31/1203908223.PDF) · [2017 年度](https://static.cninfo.com.cn/finalpage/2018-10-18/1205510978.PDF) · [2018 年度](https://static.cninfo.com.cn/finalpage/2019-10-29/1207027106.PDF)
- 002219.SZ 和 002309.SZ 的转增股份未向原股东分配。相应复牌参考价分别为 ¥2.49 和 ¥2.44，并与原始行情核对通过。[恒康医疗除权意见](https://static.cninfo.com.cn/finalpage/2022-06-22/1213776412.PDF) · [中利集团参考价公告](https://static.cninfo.com.cn/finalpage/2024-12-21/1222090543.PDF)
- 002506.SZ 在研究样本起点至 2015-08-11 的 149 个交易日停牌，2015-08-12 恢复上市首日无涨跌幅限制。正式公告、恢复首日实际行情及参考价均经零 HTTP 核对。[暂停上市公告](https://static.cninfo.com.cn/finalpage/2014-05-23/64056862.PDF) · [恢复上市公告](https://static.cninfo.com.cn/finalpage/2015-08-12/1201424146.PDF)
- 300116.SZ 的转增权益仍在核实官方公告。

全池编译、因子法庭、L3 和 OOS 等待剩余凭证，晋级门槛尚未评估。

## 首轮留痕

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
python -B -X utf8 scripts/fetch_phase18b_csi800.py --collect --max-requests 220 --workers 1 --rate-interval 6.0 --settings-root ../ashare-leader-rotation
python -B -X utf8 scripts/fetch_phase18b_csi800.py --compile
python -B -X utf8 scripts/fetch_phase18b_csi800.py --verify-only
python -B -X utf8 scripts/run_phase18b_csi800_study.py
```
