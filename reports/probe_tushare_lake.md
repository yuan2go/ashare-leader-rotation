# Tushare 数据源能力探针

模式 `fetch`，状态 `sampled`，行情 HTTP 尝试 **32 / 35**。
本地令牌配置 已就绪。

| 分组 | 接口与抽样参数 | 结果 / 权限 | 行数 | 截断证据 |
| --- | --- | --- | ---: | --- |
| calendar | `trade_cal` exchange=SSE, start_date=20160101, end_date=20261231 | ok / response_accepted | 4018 | unknown_cap |
| instruments | `stock_basic` list_status=L | ok / response_accepted | 5583 | unknown_cap |
| instruments | `stock_basic` list_status=D | ok / response_accepted | 346 | unknown_cap |
| instruments | `stock_basic` list_status=P | empty / response_accepted | 0 | unknown_cap |
| index_membership | `index_weight` index_code=000905.SH, start_date=20160601, end_date=20160630 | ok / response_accepted | 500 | unknown_cap |
| index_membership | `index_weight` index_code=000905.SH, start_date=20200601, end_date=20200630 | ok / response_accepted | 500 | unknown_cap |
| index_membership | `index_weight` index_code=000905.SH, start_date=20250601, end_date=20250630 | ok / response_accepted | 500 | unknown_cap |
| index_membership | `index_weight` index_code=000852.SH, start_date=20160601, end_date=20160630 | ok / response_accepted | 1000 | unknown_cap |
| index_membership | `index_weight` index_code=000852.SH, start_date=20200601, end_date=20200630 | ok / response_accepted | 1000 | unknown_cap |
| index_membership | `index_weight` index_code=000852.SH, start_date=20250601, end_date=20250630 | ok / response_accepted | 1000 | unknown_cap |
| st_name_intervals | `namechange` ts_code=000656.SZ | ok / response_accepted | 9 | unknown_cap |
| st_name_intervals | `namechange` ts_code=600870.SH | ok / response_accepted | 14 | unknown_cap |
| daily_microstructure | `daily` trade_date=20160615 | ok / response_accepted | 2613 | unknown_cap |
| daily_microstructure | `adj_factor` trade_date=20160615 | ok / response_accepted | 2858 | unknown_cap |
| daily_microstructure | `daily_basic` trade_date=20160615 | ok / response_accepted | 2575 | unknown_cap |
| daily_microstructure | `stk_limit` trade_date=20160615 | ok / response_accepted | 2862 | unknown_cap |
| daily_microstructure | `daily` trade_date=20250616 | ok / response_accepted | 5400 | unknown_cap |
| daily_microstructure | `adj_factor` trade_date=20250616 | ok / response_accepted | 5418 | unknown_cap |
| daily_microstructure | `daily_basic` trade_date=20250616 | ok / response_accepted | 5400 | unknown_cap |
| daily_microstructure | `stk_limit` trade_date=20250616 | ok / response_accepted | 5500 | unknown_cap |
| events | `forecast_vip` period=20250331 | ok / response_accepted | 261 | unknown_cap |
| events | `forecast_vip` ts_code=600000.SH, start_date=20160101, end_date=20251231 | empty / response_accepted | 0 | unknown_cap |
| events | `express_vip` period=20250331 | ok / response_accepted | 16 | unknown_cap |
| events | `express_vip` ts_code=600000.SH, start_date=20160101, end_date=20251231 | ok / response_accepted | 15 | unknown_cap |
| events | `disclosure_date` ts_code=600000.SH | ok / response_accepted | 104 | below_cap_not_proof |
| events | `report_rc` ts_code=600000.SH, start_date=20160101, end_date=20251231 | ok / response_accepted | 1053 | below_cap_not_proof |
| minutes | `stk_mins` ts_code=000009.SZ, freq=5min, start_date=2020-06-15 09:00:00, end_date=2020-06-17 15:05:00 | permission_denied / denied | 0 | — |
| minutes | `stk_mins` ts_code=000009.SZ, freq=5min, start_date=2025-06-16 09:00:00, end_date=2025-06-18 15:05:00 | permission_denied / denied | 0 | — |
| minutes | `stk_mins` ts_code=000009.SZ, freq=15min, start_date=2025-06-16 09:00:00, end_date=2025-06-18 15:05:00 | permission_denied / denied | 0 | — |
| minutes | `stk_mins` ts_code=000019.SZ, freq=5min, start_date=2020-06-15 09:00:00, end_date=2020-06-17 15:05:00 | permission_denied / denied | 0 | — |
| minutes | `stk_mins` ts_code=000019.SZ, freq=5min, start_date=2025-06-16 09:00:00, end_date=2025-06-18 15:05:00 | permission_denied / denied | 0 | — |
| minutes | `stk_mins` ts_code=000019.SZ, freq=15min, start_date=2025-06-16 09:00:00, end_date=2025-06-18 15:05:00 | permission_denied / denied | 0 | — |

## 抽样结论

- 涨跌停最早有有效双板价的试探日为 2016-06-15。两天抽样无法定位接口真实起始日。
- 上交所日历样本覆盖 4018 个自然日，缺 0 日，识别 2672 个开市会话。
- 退市样本 345 只，346 行有退市日期，覆盖率 100.0%。
- 指数 000905.SH，2016 年 6 月成分快照 `{'2016-06-30': 500}`。单月样本只说明观察到的频次。
- 指数 000905.SH，2020 年 6 月成分快照 `{'2020-06-30': 500}`。单月样本只说明观察到的频次。
- 指数 000905.SH，2025 年 6 月成分快照 `{'2025-06-30': 500}`。单月样本只说明观察到的频次。
- 指数 000852.SH，2016 年 6 月成分快照 `{'2016-06-30': 1000}`。单月样本只说明观察到的频次。
- 指数 000852.SH，2020 年 6 月成分快照 `{'2020-06-30': 1000}`。单月样本只说明观察到的频次。
- 指数 000852.SH，2025 年 6 月成分快照 `{'2025-06-30': 1000}`。单月样本只说明观察到的频次。
- 日指标 20160615 的 `turnover_rate_f` 字段可见。
- 日指标 20250616 的 `turnover_rate_f` 字段可见。
- `forecast_vip` 的时钟证据为 `date_only_observed`。
- `forecast_vip` 的时钟证据为 `unobserved`。
- `express_vip` 的时钟证据为 `date_only_observed`。
- `express_vip` 的时钟证据为 `date_only_observed`。
- `disclosure_date` 的时钟证据为 `date_only_observed`。
- `report_rc` 的时钟证据为 `provider_time_values_observed_exchange_unverified`。`np` 字段可见，非空 1032 行，`eps` 非空 1036 行。研报更新时间和归母净利润口径需独立核验。
- 000009.SZ 5min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。
- 000009.SZ 5min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。
- 000009.SZ 15min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。
- 000019.SZ 5min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。
- 000019.SZ 5min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。
- 000019.SZ 15min 首柱时点 `{}`，价格证据 `unverified_no_complete_daily_overlap`。月度成分样本可核对 是。

## Step 1B 日频与事件库

- 历史日历按交易所逐年分块并核对自然日集合。证券按 L/D/P 与交易所分块，保留退市记录；退市日缺失的记录进入待核验区。
- 成分按指数和月份取回，核对每个有效日 500/1000 只及公告时点。缺口查指数公司公告及生效证据，冻结受影响的历史信号窗口。
- 日线、因子、指标、板价先按交易日采集，命中上限或覆盖不足时改为证券和短日期区间。缺板价标记 `missing`；无板或规则推导需可追溯证据。
- ST 按证券拆分更名区间，重叠和断点查公告。事件 VIP 按公告日或报告期小窗口，非 VIP 按股票与短时间块保留版本和首次见证时间。
- 只取得日期时按次一交易日开盘准入。仅当研报 `np` 有足够的历史覆盖、单位和时点证据时才启动共识双轨，否则先做公告与 ORJ。

## Step 1C 日内执行切片

- 每次仅取一只股票和一个频度，从短交易日窗口开始。遇截断按交易日拆分，按证券、交易日和柱时钟校验缺失、重叠与去重。
- 先用同日未复权 OHLC 和成交额核对分钟口径，确认柱时间映射后再物化。09:30 只接受独立开盘见证，缺证保留空值。
- 5 分钟证据不足时，将对应切片标记缺失。15 分钟样本只用于独立覆盖评估。板价缺失阻断执行信号。
