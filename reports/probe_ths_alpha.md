# 同花顺 Financial-API 历史数据能力核验

最后回执时间 2026-12-12T15:09:46.270648+00:00。目标区间为 2016-01 至 2026-11。仅审计历史深度、字段完整性与可见时点，未进行收益或因子检验。最早日期仅指本次可核实的非空样本，未证明连续覆盖。

## 请求与审计

数据尝试共 28/35 次，计入重试。快照认证尝试 3 次，A 域 8 次，B 域 10 次，C 域 4 次，D 域 3 次。归档 26 个不同查询回执。官方契约请求单列，不占数据配额。

|认证标的|HTTP|业务码|返回行数|未收到回执的认证尝试|
|---|---|---|---|---|
|600519.SH|200|0|1|2|

**间隔审计未通过。** 发送前 UTC 记账间隔中有 13/27 次短于 0.5 秒，最短 0.485953 秒。记账时间与上网发送时间有差异，无法逐次证明实际间隔符合要求。已停止联网，后续仅从不可变回执重建报告。

## 历史数据裁决

GO 要求有可核实的历史覆盖和可见时钟。PARTIAL 仅支持有限用途，NO-GO 表示无法满足历史用途。请求估算按 131 个月、每年约 242 会话，合计约 2,642 日，不含失败重试。

|数据域|裁决|最早核实日期|PIT 判断|回填估算|
|---|---|---|---|---|
|龙虎榜|NO-GO|2026-11-20|仅可考虑近一年补录和向前留存，缺首次发布时间及历史修订证据|理论全期约 7,926 次。三个榜单每天各一次，滚动一年约 726 次，早期历史无法按现契约回填|
|涨跌停与炸板|PARTIAL|—|只能确认指定参数下的响应。就绪时间不能证明交易日、发布时间或历史版本|约 7,926 次起，三池每天各取一页。每页 200 行，按各池各日 max(1, ceil(总数/200)) 相加，未计失败重试。历史可回填范围未证实|
|行业与概念|NO-GO|—|NO-GO for historical PIT industry|当前一次快照约 712 次，两张目录加每指数一次，按目录行数未去重。当前成分不能恢复历史进出，历史回填无可行预算|
|公司行动|PARTIAL|1991-05-02|缺公告、登记、支付及版本时钟，送股与转增未独立列示。不能替换 adj_factor_total_return_proxy|每个历史证券代码一次，无日期筛选。N 个代码约 N 次，例如 6,000 个约 6,000 次，退市代码仍可能失败|

## A · 龙虎榜

交易日以返回的 trade_date 为准。all、org 用股票行，hot_money 展开各游资的 rows，保留相同股票出现在不同游资或区间榜的记录。买卖和净额指股票行字段。

|请求日|榜单|HTTP|业务码|实际交易日|行数|不同 ticker|游资组|净额|买入|卖出|涨跌停原因|完整代码|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|2016-01-15|all|200|1003|—|—|—|—|—|—|—|—|—|
|2018-06-15|all|200|1003|—|—|—|—|—|—|—|—|—|
|2020-07-15|all|200|1003|—|—|—|—|—|—|—|—|—|
|2022-06-15|all|200|1003|—|—|—|—|—|—|—|—|—|
|2024-02-05|all|200|1003|—|—|—|—|—|—|—|—|—|
|2026-11-20|all|200|0|2026-11-20|68|63|0|100.00%|100.00%|100.00%|30.88%|98.53%|
|2026-11-20|org|200|0|2026-11-20|35|32|0|100.00%|100.00%|100.00%|31.43%|100.00%|
|2026-11-20|hot_money|200|0|2026-11-20|62|40|14|100.00%|100.00%|100.00%|19.35%|95.16%|

官方仅提供一年内数据。实测 5 个锚点因超出一年被拒。limit_reason 对应涨跌停原因，不能替代交易所披露的上榜原因。

000748 样本无命中，名称含退字的行数为 0。缺完整代码的 ticker 为 111024。本次未核实退市老股覆盖，不能据此排除幸存者偏差。

机构榜专用净额 org_net_value 和游资分股净额 hot_money_item_net_value 的非空率见附录。普通买卖额不能直接视为机构或游资席位的独立买卖额。

## B · 涨停、跌停和炸板

请求 date_ms 为上海零点毫秒，page=1、size=200。10 次上限下涨停池取六日，跌停与炸板各取首尾。timestamp 表示数据就绪时间，缺交易日回显。业务错误不算零行，零行也无法证明当日市场无记录。

|池|请求日|HTTP|业务码|行数|总数|页数|就绪日期|交易日回显|
|---|---|---|---|---|---|---|---|---|
|涨停|2016-01-15|200|0|0|0|0|2026-12-12|—|
|涨停|2018-06-15|200|0|0|0|0|2026-12-12|—|
|涨停|2020-07-15|200|0|0|0|0|2026-12-12|—|
|涨停|2022-06-15|200|1002|—|—|—|—|—|
|涨停|2024-02-05|200|1002|—|—|—|—|—|
|涨停|2026-11-20|200|0|30|30|1|2026-12-12|—|
|跌停|2016-01-15|200|1002|—|—|—|—|—|
|跌停|2026-11-20|200|0|61|61|1|2026-12-12|—|
|炸板|2016-01-15|200|1002|—|—|—|—|—|
|炸板|2026-11-20|200|0|7|7|1|2026-12-12|—|

|非空请求日|池|连板计数|封单额|涨停时间|开板次数|首次封板|首次跌停|末次跌停|
|---|---|---|---|---|---|---|---|---|
|2026-11-20|涨停|100.00%|100.00%|100.00%|40.00%|—|—|—|
|2026-11-20|跌停|—|—|—|—|—|100.00%|100.00%|
|2026-11-20|炸板|—|—|—|100.00%|100.00%|—|—|

涨停时间字段 limit_up_time 未注明是首次封板。炸板池另有首次、末次封板时间。按官方参数传入仍出现 1002，具体原因未核实。非空样本均只有一页，未实测跨页衔接。

## C · 行业与概念

🔴 **NO-GO for historical PIT industry**

官方成分查询仅接受 thscode，返回当前成分。未发送未声明的日期参数，实测成分不含 in_date 或 out_date。无法比较 2016-06-30 与 2026-11-20，不能把当前成分回填到历史。

|目录或指数|业务码|行数|字段|
|---|---|---|---|
|industry|0|320|name、thscode|
|881101.TI|0|29|name、thscode、ticker|
|cn_concept|0|390|name、thscode|
|885431.TI|0|1069|name、thscode、ticker|

## D · 显式公司行动

按单一 thscode 查询全部事件，ex_date_ms 按上海日期解析。全历史统计保留供应商已列出的未来事件。窗口内只计 2016-01-01 至 2026-11-30。现金、送股分别统计每股分红和送股比例大于零的行数。

|证券|业务码|全量|最早除息日|最晚除息日|现金正值|送股正值|窗口行数|窗口现金|窗口送股|采集后除息日|
|---|---|---|---|---|---|---|---|---|---|---|
|600519.SH|0|31|2002-07-25|2026-12-18|31|8|15|15|0|2026-12-18|
|000001.SZ|0|32|1991-05-02|2026-09-24|29|13|14|14|1|—|
|000748.SZ|1002|—|—|—|—|—|—|—|—|—|

未知代码错误不能解释为零分红。per_share_bonus 不能单独证明转增、配股已完整覆盖。将除息日当作公告日会造成错误的历史可见时钟，保留现有复权口径。

|证券|窗口首日|窗口末日|除权除息日|每股现金分红|每股送股比例|
|---|---|---|---|---|---|
|600519.SH|2016-07-01|2026-06-26|100.00%|100.00%|100.00%|
|000001.SZ|2016-06-16|2026-09-24|100.00%|100.00%|100.00%|
|000748.SZ|—|—|—|—|—|

## 字段与回执索引

零和 false 计作有效。缺值、空字符串、占位符和空集合不计入有效值。每份回执的参数、SHA-256、分页和字段计数保存在同目录 JSON 中。

- [llms.txt](https://fuyao.aicubes.cn/llms.txt) · SHA-256 `c558221c18a295313c0cfd14a9ff7e5c45a5522436845786e0360f88f6c084e6`

- [llms-full.txt](https://fuyao.aicubes.cn/llms-full.txt) · SHA-256 `af39ea654a9d35f50c1cc32830d7884599b3221587c885a22f6efee47fa37da5`

- dragon-tiger-list {"board_type": "all", "date": "2016-01-15"} · 1003 · date must be within one year

- dragon-tiger-list {"board_type": "all", "date": "2018-06-15"} · 1003 · date must be within one year

- dragon-tiger-list {"board_type": "all", "date": "2020-07-15"} · 1003 · date must be within one year

- dragon-tiger-list {"board_type": "all", "date": "2022-06-15"} · 1003 · date must be within one year

- dragon-tiger-list {"board_type": "all", "date": "2024-02-05"} · 1003 · date must be within one year

- dragon-tiger-list {"board_type": "all", "date": "2026-11-20"} · buy_value 100.00%，change 100.00%，concept_list 92.65%，hot_money_net_value 83.82%，hot_rank 97.06%，limit_reason 30.88%，name 100.00%，net_rate 100.00%，net_value 100.00%，org_net_value 51.47%，range_days 100.00%，sell_value 100.00%，thscode 98.53%，ticker 100.00%

- dragon-tiger-list {"board_type": "org", "date": "2026-11-20"} · buy_value 100.00%，change 100.00%，concept_list 91.43%，hot_money_net_value 71.43%，hot_rank 97.14%，limit_reason 31.43%，name 100.00%，net_rate 100.00%，net_value 100.00%，org_buy_num 100.00%，org_net_rate 100.00%，org_net_value 100.00%，org_sell_num 100.00%，range_days 100.00%，sell_value 100.00%，thscode 100.00%，ticker 100.00%

- dragon-tiger-list {"board_type": "hot_money", "date": "2026-11-20"} · amount 100.00%，buy_value 100.00%，change 100.00%，concept_list 88.71%，hot_money_item_net_rate 100.00%，hot_money_item_net_value 100.00%，hot_money_net_rate 100.00%，hot_money_net_value 100.00%，hot_rank 95.16%，limit_reason 19.35%，name 100.00%，net_rate 100.00%，net_value 100.00%，org_net_value 37.10%，range_days 100.00%，sell_value 100.00%，thscode 95.16%，ticker 100.00%

- limit-up-pool {"date_ms": 1655222400000, "page": 1, "size": 200} · 1002 · Invalid parameter format

- limit-up-pool {"date_ms": 1707062400000, "page": 1, "size": 200} · 1002 · Invalid parameter format

- limit-up-pool {"date_ms": 1795104000000, "page": 1, "size": 200} · continue_day_cnt 100.00%，continue_day_text 100.00%，is_new 100.00%，is_st 100.00%，last_price 100.00%，limit_up_reason 100.00%，limit_up_time 100.00%，max_seal_money 100.00%，name 100.00%，open_times 40.00%，price_change_ratio_pct 100.00%，seal_money 100.00%，thscode 100.00%，ticker 100.00%

- limit-down-pool {"date_ms": 1452787200000, "page": 1, "size": 200} · 1002 · Invalid parameter format

- limit-down-pool {"date_ms": 1795104000000, "page": 1, "size": 200} · first_limit_time 100.00%，last_limit_time 100.00%，last_price 100.00%，name 100.00%，price_change_ratio_pct 100.00%，thscode 100.00%，ticker 100.00%，turnover_ratio_pct 100.00%

- limit-break-pool {"date_ms": 1452787200000, "page": 1, "size": 200} · 1002 · Invalid parameter format

- limit-break-pool {"date_ms": 1795104000000, "page": 1, "size": 200} · first_seal_time 100.00%，last_price 100.00%，last_seal_time 100.00%，name 100.00%，open_times 100.00%，price_change_ratio_pct 100.00%，thscode 100.00%，ticker 100.00%，turnover 100.00%，turnover_ratio_pct 100.00%

- ths-index-list {"tag": "industry"} · name 100.00%，thscode 100.00%

- ths-stock-list {"thscode": "881101.TI"} · name 100.00%，thscode 100.00%，ticker 100.00%

- ths-index-list {"tag": "cn_concept"} · name 100.00%，thscode 100.00%

- ths-stock-list {"thscode": "885431.TI"} · name 100.00%，thscode 100.00%，ticker 100.00%

- adjustment-factors {"thscode": "600519.SH"} · dividend_per_share 100.00%，ex_date_ms 100.00%，per_share_bonus 100.00%，ticker 100.00%

- adjustment-factors {"thscode": "000001.SZ"} · dividend_per_share 100.00%，ex_date_ms 100.00%，per_share_bonus 100.00%，ticker 100.00%

- adjustment-factors {"thscode": "000748.SZ"} · 1002 · Unknown thscode: 000748.SZ
