# Step 1B 历史回填验收

## 年度汇总

市场请求数含失败尝试。沪深板价分母为有涨跌幅限制的日线。快报衍生同比以全部入库快报为分母，要求直接同比为空、两期金额有限且上年同期净利润为正。

| 年份 | 交易日 | 验收月数 | 市场请求数 | 双边板价 | 已核验无板价 | 快报衍生同比 | 年度目录 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2019 | 244 | 12/12 | 1,507 | 884,520/884,520（100%，其中 34 条按交易所规则复原） | 347 | 874/900（97.11%） | `data/lake/step1b_catalogs/2019-07a6fc3f59348b0f` |
| 2020 | 243 | 12/12 | 1,496 | 944,934/944,934（100%） | 1,028 | 787/853（92.26%） | `data/lake/step1b_catalogs/2020-0daff75eb09ce0ce` |

## 逐项核验事件

事件明细及原始行 SHA-256 保存在关联的月度 JSON。摘牌日期取已归档交易所证券名录。

- `X19363.SH` 万联证券是非上市主体的名称参考记录。 [2019-01 月度审计](step1b_backfill_month_2019-01.json) [官方披露](https://static.cninfo.com.cn/finalpage/2020-09-11/1208423964.PDF#page=22)
- 600270.SH 自 2019-01-02 从 000905.SH 剔除 22 个交易日。 [2019-01 月度审计](step1b_backfill_month_2019-01.json) [摘牌公告](https://www.sse.com.cn/disclosure/announcement/general/c/c_20181225_4698811.shtml)
- 2019-01-08 601975.SH 无涨跌幅限制。 [2019-01 月度审计](step1b_backfill_month_2019-01.json) [交易公告](https://edu.sse.com.cn/attention/c/4747935.shtml) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/general/c/c_20190108_4706227.shtml)
- 2019-01 按原始时间字段归类的有成交盘中临停 12 条。 [2019-01 月度审计](step1b_backfill_month_2019-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-02 按原始时间字段归类的有成交盘中临停 5 条。 [2019-02 月度审计](step1b_backfill_month_2019-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-03 按原始时间字段归类的有成交盘中临停 12 条。 [2019-03 月度审计](step1b_backfill_month_2019-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-04 按原始时间字段归类的有成交盘中临停 8 条。 [2019-04 月度审计](step1b_backfill_month_2019-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-05 按原始时间字段归类的有成交盘中临停 11 条。 [2019-05 月度审计](step1b_backfill_month_2019-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 000418.SZ 自 2019-06-21 从 000905.SH 剔除 6 个交易日。 [2019-06 月度审计](step1b_backfill_month_2019-06.json) [摘牌公告](https://static.cninfo.com.cn/finalpage/2019-06-19/1206364715.PDF)
- 2019-06 按原始时间字段归类的有成交盘中临停 9 条。 [2019-06 月度审计](step1b_backfill_month_2019-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-07 注册制 `688` 新股无板价 125 条。 [2019-07 月度审计](step1b_backfill_month_2019-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-07 按原始时间字段归类的有成交盘中临停 36 条。 [2019-07 月度审计](step1b_backfill_month_2019-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-08 注册制 `688` 新股无板价 15 条。 [2019-08 月度审计](step1b_backfill_month_2019-08.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-08 按原始时间字段归类的有成交盘中临停 5 条。 [2019-08 月度审计](step1b_backfill_month_2019-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-09 注册制 `688` 新股无板价 12 条。 [2019-09 月度审计](step1b_backfill_month_2019-09.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-09 按原始时间字段归类的有成交盘中临停 7 条。 [2019-09 月度审计](step1b_backfill_month_2019-09.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-10 注册制 `688` 新股无板价 33 条。 [2019-10 月度审计](step1b_backfill_month_2019-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-10 34 条原始板价为供应商占位值。以前收、复权和交易所规定核验双边限价，并标记为规则复原。 [2019-10 月度审计](step1b_backfill_month_2019-10.json) [上交所科创板交易特别规定](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf#page=5)
- 2019-10 按原始时间字段归类的有成交盘中临停 9 条。 [2019-10 月度审计](step1b_backfill_month_2019-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2019-11 注册制 `688` 新股无板价 95 条。 [2019-11 月度审计](step1b_backfill_month_2019-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-11 按原始时间字段归类的有成交盘中临停 17 条。 [2019-11 月度审计](step1b_backfill_month_2019-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 000043.SZ → 001914.SZ，2019-12-16 生效，涵盖 12 个代理池交易日。 [2019-12 月度审计](step1b_backfill_month_2019-12.json) [改码公告](https://static.cninfo.com.cn/finalpage/2019-12-06/1207141416.PDF)
- 2019-12 注册制 `688` 新股无板价 66 条。 [2019-12 月度审计](step1b_backfill_month_2019-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2019-12 按原始时间字段归类的有成交盘中临停 18 条。 [2019-12 月度审计](step1b_backfill_month_2019-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-01 注册制 `688` 新股无板价 35 条。 [2020-01 月度审计](step1b_backfill_month_2020-01.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-01 按原始时间字段归类的有成交盘中临停 9 条。 [2020-01 月度审计](step1b_backfill_month_2020-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-02 注册制 `688` 新股无板价 69 条。 [2020-02 月度审计](step1b_backfill_month_2020-02.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-02 按原始时间字段归类的有成交盘中临停 17 条。 [2020-02 月度审计](step1b_backfill_month_2020-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-03 注册制 `688` 新股无板价 17 条。 [2020-03 月度审计](step1b_backfill_month_2020-03.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-03 按原始时间字段归类的有成交盘中临停 10 条。 [2020-03 月度审计](step1b_backfill_month_2020-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-04 注册制 `688` 新股无板价 29 条。 [2020-04 月度审计](step1b_backfill_month_2020-04.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-04 按原始时间字段归类的有成交盘中临停 18 条。 [2020-04 月度审计](step1b_backfill_month_2020-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-05 注册制 `688` 新股无板价 29 条。 [2020-05 月度审计](step1b_backfill_month_2020-05.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-05 按原始时间字段归类的有成交盘中临停 12 条。 [2020-05 月度审计](step1b_backfill_month_2020-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-06-08 601399.SH 无涨跌幅限制。 [2020-06 月度审计](step1b_backfill_month_2020-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2020-05-30/1207878481.PDF#page=24) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/general/c/c_20200608_5120027.shtml)
- 2020-06 注册制 `688` 新股无板价 50 条。 [2020-06 月度审计](step1b_backfill_month_2020-06.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-06 按原始时间字段归类的有成交盘中临停 12 条。 [2020-06 月度审计](step1b_backfill_month_2020-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-07 注册制 `688` 新股无板价 130 条。 [2020-07 月度审计](step1b_backfill_month_2020-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-07 按原始时间字段归类的有成交盘中临停 34 条。 [2020-07 月度审计](step1b_backfill_month_2020-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-08 注册制 `30` 新股无板价 90 条。 [2020-08 月度审计](step1b_backfill_month_2020-08.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2020-08 注册制 `688` 新股无板价 103 条。 [2020-08 月度审计](step1b_backfill_month_2020-08.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-08 按原始时间字段归类的有成交盘中临停 38 条。 [2020-08 月度审计](step1b_backfill_month_2020-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-09 注册制 `30` 新股无板价 81 条。 [2020-09 月度审计](step1b_backfill_month_2020-09.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2020-09 注册制 `688` 新股无板价 97 条。 [2020-09 月度审计](step1b_backfill_month_2020-09.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-09 按原始时间字段归类的有成交盘中临停 37 条。 [2020-09 月度审计](step1b_backfill_month_2020-09.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-10-29 689009.SH 无涨跌幅限制。 [2020-10 月度审计](step1b_backfill_month_2020-10.json) [交易公告](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/c/c_20201027_5242851.shtml)
- 2020-10-30 689009.SH 无涨跌幅限制。 [2020-10 月度审计](step1b_backfill_month_2020-10.json) [交易公告](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/c/c_20201027_5242851.shtml)
- 2020-10 注册制 `30` 新股无板价 25 条。 [2020-10 月度审计](step1b_backfill_month_2020-10.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2020-10 注册制 `688` 新股无板价 39 条。 [2020-10 月度审计](step1b_backfill_month_2020-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-10 按原始时间字段归类的有成交盘中临停 18 条。 [2020-10 月度审计](step1b_backfill_month_2020-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-11-02 689009.SH 无涨跌幅限制。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [交易公告](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/c/c_20201027_5242851.shtml)
- 2020-11-03 689009.SH 无涨跌幅限制。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [交易公告](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/c/c_20201027_5242851.shtml)
- 2020-11-04 689009.SH 无涨跌幅限制。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [交易公告](https://www.sse.com.cn/lawandrules/sselawsrules/repeal/rules/c/10118601/files/f6fc4a1d4c1f469183a013c4dc36a535.pdf) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/c/c_20201027_5242851.shtml)
- 2020-11 注册制 `30` 新股无板价 46 条。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2020-11 注册制 `688` 新股无板价 36 条。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-11 按原始时间字段归类的有成交盘中临停 9 条。 [2020-11 月度审计](step1b_backfill_month_2020-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2020-12-16 000995.SZ 无涨跌幅限制。 [2020-12 月度审计](step1b_backfill_month_2020-12.json) [交易公告](https://disc.static.szse.cn/download/disc/disk02/finalpage/2020-12-15/03bcc8ea-5b2d-4b00-a2c1-74dd60c52484.PDF#page=1)
- 2020-12-25 601956.SH 无涨跌幅限制。 [2020-12 月度审计](step1b_backfill_month_2020-12.json) [交易公告](https://static.cninfo.com.cn/finalpage/2020-12-24/1208972705.PDF#page=4) [开盘或交易安排公告](https://english.sse.com.cn/news/publications/monthly/c/10114331/files/86fd3231fc874509bc443b3783638900.pdf#page=28)
- 2020-12 注册制 `30` 新股无板价 66 条。 [2020-12 月度审计](step1b_backfill_month_2020-12.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2020-12 注册制 `688` 新股无板价 78 条。 [2020-12 月度审计](step1b_backfill_month_2020-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2020-12 按原始时间字段归类的有成交盘中临停 26 条。 [2020-12 月度审计](step1b_backfill_month_2020-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)

## IS / OOS 目录

待全时段验收通过后封存。
