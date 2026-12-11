# Step 1B 历史回填验收

## 年度汇总

市场请求数含失败尝试。沪深板价分母为有涨跌幅限制的日线。快报衍生同比以全部入库快报为分母，要求直接同比为空、两期金额有限且上年同期净利润为正。

| 年份 | 交易日 | 验收月数 | 市场请求数 | 双边板价 | 已核验无板价 | 快报衍生同比 | 年度目录 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2021 | 243 | 12/12 | 1,496 | 1,058,054/1,058,054（100%） | 809 | 580/612（94.77%） | `data/lake/step1b_catalogs/2021-710abe56e519585c` |
| 2022 | 242 | 12/12 | 1,489 | 1,145,626/1,145,626（100%） | 637 | 532/556（95.68%） | `data/lake/step1b_catalogs/2022-2119abe68ab871d0` |

## 逐项核验事件

事件明细及原始行 SHA-256 保存在关联的月度 JSON。摘牌日期取已归档交易所证券名录。

- `X19363.SH` 万联证券是非上市主体的名称参考记录。 [2021-01 月度审计](step1b_backfill_month_2021-01.json) [官方披露](https://static.cninfo.com.cn/finalpage/2020-09-11/1208423964.PDF#page=22)
- 2021-01 注册制 `688` 新股无板价 47 条。 [2021-01 月度审计](step1b_backfill_month_2021-01.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-01 按原始时间字段归类的有成交盘中临停 19 条。 [2021-01 月度审计](step1b_backfill_month_2021-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-02 注册制 `688` 新股无板价 42 条。 [2021-02 月度审计](step1b_backfill_month_2021-02.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-02 按原始时间字段归类的有成交盘中临停 27 条。 [2021-02 月度审计](step1b_backfill_month_2021-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-03 注册制 `688` 新股无板价 87 条。 [2021-03 月度审计](step1b_backfill_month_2021-03.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-03 按原始时间字段归类的有成交盘中临停 14 条。 [2021-03 月度审计](step1b_backfill_month_2021-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-04 注册制 `688` 新股无板价 94 条。 [2021-04 月度审计](step1b_backfill_month_2021-04.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-04 按原始时间字段归类的有成交盘中临停 30 条。 [2021-04 月度审计](step1b_backfill_month_2021-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-05 注册制 `688` 新股无板价 74 条。 [2021-05 月度审计](step1b_backfill_month_2021-05.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-05 按原始时间字段归类的有成交盘中临停 22 条。 [2021-05 月度审计](step1b_backfill_month_2021-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-06 注册制 `688` 新股无板价 83 条。 [2021-06 月度审计](step1b_backfill_month_2021-06.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-06 按原始时间字段归类的有成交盘中临停 17 条。 [2021-06 月度审计](step1b_backfill_month_2021-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-07-07 `forecast:300114.SZ:2021-06-30` 的双代码摘要版本已对账。 [2021-07 月度审计](step1b_backfill_month_2021-07.json) [原始业绩公告](https://static.cninfo.com.cn/finalpage/2021-07-07/1210428963.PDF#page=1)
- 2021-07 注册制 `688` 新股无板价 85 条。 [2021-07 月度审计](step1b_backfill_month_2021-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-07 按原始时间字段归类的有成交盘中临停 23 条。 [2021-07 月度审计](step1b_backfill_month_2021-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-08 注册制 `688` 新股无板价 69 条。 [2021-08 月度审计](step1b_backfill_month_2021-08.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-08 按原始时间字段归类的有成交盘中临停 14 条。 [2021-08 月度审计](step1b_backfill_month_2021-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 600068.SH 自 2021-09-13 从 000905.SH 剔除 12 个交易日。 [2021-09 月度审计](step1b_backfill_month_2021-09.json) [摘牌公告](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20210909_82957014.shtml)
- 2021-09-28 601868.SH 无涨跌幅限制。 [2021-09 月度审计](step1b_backfill_month_2021-09.json) [交易公告](https://static.cninfo.com.cn/finalpage/2021-09-27/1211161840.PDF#page=2)
- 2021-09 注册制 `688` 新股无板价 55 条。 [2021-09 月度审计](step1b_backfill_month_2021-09.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-09 按原始时间字段归类的有成交盘中临停 14 条。 [2021-09 月度审计](step1b_backfill_month_2021-09.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-10 注册制 `688` 新股无板价 46 条。 [2021-10 月度审计](step1b_backfill_month_2021-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-10 按原始时间字段归类的有成交盘中临停 10 条。 [2021-10 月度审计](step1b_backfill_month_2021-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-11 注册制 `688` 新股无板价 54 条。 [2021-11 月度审计](step1b_backfill_month_2021-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-11 按原始时间字段归类的有成交盘中临停 16 条。 [2021-11 月度审计](step1b_backfill_month_2021-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2021-12 注册制 `688` 新股无板价 72 条。 [2021-12 月度审计](step1b_backfill_month_2021-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2021-12 按原始时间字段归类的有成交盘中临停 11 条。 [2021-12 月度审计](step1b_backfill_month_2021-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-01-13 `forecast:300114.SZ:2021-12-31` 的双代码摘要版本已对账。 [2022-01 月度审计](step1b_backfill_month_2022-01.json) [原始业绩公告](https://static.cninfo.com.cn/finalpage/2022-01-13/1212158025.PDF#page=1)
- 2022-01 注册制 `688` 新股无板价 50 条。 [2022-01 月度审计](step1b_backfill_month_2022-01.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-01 按原始时间字段归类的有成交盘中临停 10 条。 [2022-01 月度审计](step1b_backfill_month_2022-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-02 注册制 `688` 新股无板价 28 条。 [2022-02 月度审计](step1b_backfill_month_2022-02.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-02 按原始时间字段归类的有成交盘中临停 7 条。 [2022-02 月度审计](step1b_backfill_month_2022-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-03 注册制 `688` 新股无板价 58 条。 [2022-03 月度审计](step1b_backfill_month_2022-03.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-03 按原始时间字段归类的有成交盘中临停 8 条。 [2022-03 月度审计](step1b_backfill_month_2022-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-04-22 603157.SH 无涨跌幅限制。 [2022-04 月度审计](step1b_backfill_month_2022-04.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-04-22/1213018191.PDF#page=1)
- 2022-04-22 603996.SH 无涨跌幅限制。 [2022-04 月度审计](step1b_backfill_month_2022-04.json) [交易公告](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20220414_84883285.shtml)
- 2022-04 注册制 `688` 新股无板价 76 条。 [2022-04 月度审计](step1b_backfill_month_2022-04.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-04 按原始时间字段归类的有成交盘中临停 12 条。 [2022-04 月度审计](step1b_backfill_month_2022-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-05-17 600291.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-10/1213302626.PDF)
- 2022-05-17 600695.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-10/1213302649.PDF)
- 2022-05-25 600091.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213384478.PDF)
- 2022-05-25 600209.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213385235.PDF)
- 2022-05-25 600275.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213385237.PDF)
- 2022-05-25 600652.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213383927.PDF)
- 2022-05-25 600856.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213385072.PDF)
- 2022-05-25 600890.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-18/1213385192.PDF)
- 2022-05-26 600093.SH 无涨跌幅限制。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-19/1213402699.PDF)
- 2022-05 注册制 `688` 新股无板价 28 条。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-05 按原始时间字段归类的有成交盘中临停 9 条。 [2022-05 月度审计](step1b_backfill_month_2022-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-06-02 600146.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-26/1213501853.PDF)
- 2022-06-02 600870.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-05-26/1213501752.PDF)
- 2022-06-10 600090.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-06-02/1213591384.PDF)
- 2022-06-10 600385.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-06-02/1213590229.PDF)
- 2022-06-16 600555.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-06-09/1213647599.PDF)
- 2022-06-28 600896.SH 无涨跌幅限制。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2022-06-21/1213762164.PDF)
- 2022-06 注册制 `688` 新股无板价 35 条。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-06 按原始时间字段归类的有成交盘中临停 12 条。 [2022-06 月度审计](step1b_backfill_month_2022-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-07 注册制 `688` 新股无板价 51 条。 [2022-07 月度审计](step1b_backfill_month_2022-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-07 按原始时间字段归类的有成交盘中临停 8 条。 [2022-07 月度审计](step1b_backfill_month_2022-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-08 注册制 `688` 新股无板价 85 条。 [2022-08 月度审计](step1b_backfill_month_2022-08.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-08 按原始时间字段归类的有成交盘中临停 16 条。 [2022-08 月度审计](step1b_backfill_month_2022-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-09 注册制 `688` 新股无板价 69 条。 [2022-09 月度审计](step1b_backfill_month_2022-09.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-09 按原始时间字段归类的有成交盘中临停 10 条。 [2022-09 月度审计](step1b_backfill_month_2022-09.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-10 注册制 `688` 新股无板价 53 条。 [2022-10 月度审计](step1b_backfill_month_2022-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-10 按原始时间字段归类的有成交盘中临停 10 条。 [2022-10 月度审计](step1b_backfill_month_2022-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-11 注册制 `688` 新股无板价 29 条。 [2022-11 月度审计](step1b_backfill_month_2022-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-11 按原始时间字段归类的有成交盘中临停 5 条。 [2022-11 月度审计](step1b_backfill_month_2022-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2022-12 注册制 `688` 新股无板价 58 条。 [2022-12 月度审计](step1b_backfill_month_2022-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2022-12 按原始时间字段归类的有成交盘中临停 7 条。 [2022-12 月度审计](step1b_backfill_month_2022-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)

## IS / OOS 目录

待全时段验收通过后封存。
