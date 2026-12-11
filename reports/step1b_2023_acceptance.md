# Step 1B 历史回填验收

## 年度汇总

市场请求数含失败尝试。沪深板价分母为有涨跌幅限制的日线。快报衍生同比以全部入库快报为分母，要求直接同比为空、两期金额有限且上年同期净利润为正。

| 年份 | 交易日 | 验收月数 | 市场请求数 | 双边板价 | 已核验无板价 | 快报衍生同比 | 年度目录 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2023 | 242 | 12/12 | 1,491 | 1,208,367/1,208,367（100%） | 1,101 | 420/449（93.54%） | `data/lake/step1b_catalogs/2023-7b34697f88045195` |

## 逐项核验事件

事件明细及原始行 SHA-256 保存在关联的月度 JSON。摘牌日期取已归档交易所证券名录。

- `X19363.SH` 万联证券是非上市主体的名称参考记录。 [2023-01 月度审计](step1b_backfill_month_2023-01.json) [官方披露](https://static.cninfo.com.cn/finalpage/2020-09-11/1208423964.PDF#page=22)
- 2023-01-13 `forecast:300114.SZ:2022-12-31` 的双代码摘要版本已对账。 [2023-01 月度审计](step1b_backfill_month_2023-01.json) [原始业绩公告](https://static.cninfo.com.cn/finalpage/2023-01-13/1215591289.PDF#page=1)
- 2023-01 注册制 `30` 新股无板价 14 条。 [2023-01 月度审计](step1b_backfill_month_2023-01.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-01 注册制 `688` 新股无板价 22 条。 [2023-01 月度审计](step1b_backfill_month_2023-01.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-01 按原始时间字段归类的有成交盘中临停 3 条。 [2023-01 月度审计](step1b_backfill_month_2023-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-02 注册制 `30` 新股无板价 26 条。 [2023-02 月度审计](step1b_backfill_month_2023-02.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-02 注册制 `688` 新股无板价 16 条。 [2023-02 月度审计](step1b_backfill_month_2023-02.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-02 按原始时间字段归类的有成交盘中临停 8 条。 [2023-02 月度审计](step1b_backfill_month_2023-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-03-27 002499.SZ 无涨跌幅限制。 [2023-03 月度审计](step1b_backfill_month_2023-03.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-03-27/1216217906.PDF)
- 2023-03 注册制 `30` 新股无板价 42 条。 [2023-03 月度审计](step1b_backfill_month_2023-03.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-03 注册制 `688` 新股无板价 11 条。 [2023-03 月度审计](step1b_backfill_month_2023-03.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-03 按原始时间字段归类的有成交盘中临停 14 条。 [2023-03 月度审计](step1b_backfill_month_2023-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-04-28 300330.SZ 无涨跌幅限制。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-04-28/1216648722.PDF)
- 2023-04 注册制 `00` 新股无板价 25 条。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-04 注册制 `30` 新股无板价 42 条。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-04 注册制 `60` 新股无板价 30 条。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-04 注册制 `688` 新股无板价 49 条。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-04 按原始时间字段归类的有成交盘中临停 11 条。 [2023-04 月度审计](step1b_backfill_month_2023-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-05-09 300309.SZ 无涨跌幅限制。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易公告](https://investor.szse.cn/knowledge/t20220414_592386.html) [开盘或交易安排公告](https://www.szse.cn/disclosure/notice/temp/t20230509_600304.html)
- 2023-05-30 600532.SH 无涨跌幅限制。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-05-23/1216875822.PDF)
- 2023-05-30 600781.SH 无涨跌幅限制。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-05-23/1216874063.PDF)
- 2023-05-31 600242.SH 无涨跌幅限制。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-05-24/1216885816.PDF)
- 2023-05-31 600767.SH 无涨跌幅限制。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-05-24/1216886202.PDF)
- 2023-05 注册制 `00` 新股无板价 15 条。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-05 注册制 `30` 新股无板价 52 条。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-05 注册制 `60` 新股无板价 5 条。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-05 注册制 `688` 新股无板价 45 条。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-05 按原始时间字段归类的有成交盘中临停 7 条。 [2023-05 月度审计](step1b_backfill_month_2023-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 601258.SH 自 2023-06-30 从 000852.SH 剔除 1 个交易日。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [摘牌公告](https://static.cninfo.com.cn/finalpage/2023-06-22/1217116389.PDF#page=1)
- 000540.SZ 自 2023-06-30 从 000905.SH 剔除 1 个交易日。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [摘牌公告](https://static.cninfo.com.cn/finalpage/2023-07-07/1217260200.PDF#page=1)
- 2023-06-08 688086.SH 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20230531_89787013.shtml) [开盘或交易安排公告](https://star.sse.com.cn/disclosure/listedinfo/announcement/c/new/2023-06-14/688086_20230614_746M.pdf#page=1)
- 2023-06-08 688555.SH 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://big5.sse.com.cn/site/cht/www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20230531_89787014.shtml)
- 2023-06-12 002781.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-12/1217028329.PDF)
- 2023-06-12 300336.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-10/1217027696.PDF)
- 2023-06-13 000606.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-13/1217044273.PDF)
- 2023-06-13 000806.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-13/1217044278.PDF)
- 2023-06-13 300273.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-13/1217042953.PDF)
- 2023-06-15 002417.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-15/1217065381.PDF)
- 2023-06-15 300392.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-15/1217066427.PDF)
- 2023-06-19 000038.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-19/1217085441.PDF)
- 2023-06-19 002411.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-19/1217084183.PDF)
- 2023-06-19 300526.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-19/1217086759.PDF)
- 2023-06-20 002751.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-20/1217099782.PDF)
- 2023-06-20 300089.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-20/1217100912.PDF)
- 2023-06-20 300356.SZ 无涨跌幅限制。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2023-06-20/1217101237.PDF)
- 2023-06 注册制 `00` 新股无板价 5 条。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-06 注册制 `30` 新股无板价 80 条。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-06 注册制 `688` 新股无板价 59 条。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-06 按原始时间字段归类的有成交盘中临停 6 条。 [2023-06 月度审计](step1b_backfill_month_2023-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-07-10 300297.SZ 无涨跌幅限制。 [2023-07 月度审计](step1b_backfill_month_2023-07.json) [交易公告](https://disc.static.szse.cn/disc/disk03/finalpage/2023-06-30/00f9f9dc-ed7a-4a59-9b8b-c8080933690e.PDF#page=2)
- 2023-07 注册制 `30` 新股无板价 116 条。 [2023-07 月度审计](step1b_backfill_month_2023-07.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-07 注册制 `688` 新股无板价 56 条。 [2023-07 月度审计](step1b_backfill_month_2023-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-07 按原始时间字段归类的有成交盘中临停 6 条。 [2023-07 月度审计](step1b_backfill_month_2023-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-08 注册制 `30` 新股无板价 84 条。 [2023-08 月度审计](step1b_backfill_month_2023-08.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-08 注册制 `60` 新股无板价 15 条。 [2023-08 月度审计](step1b_backfill_month_2023-08.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-08 注册制 `688` 新股无板价 40 条。 [2023-08 月度审计](step1b_backfill_month_2023-08.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-08 按原始时间字段归类的有成交盘中临停 17 条。 [2023-08 月度审计](step1b_backfill_month_2023-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-09 注册制 `30` 新股无板价 39 条。 [2023-09 月度审计](step1b_backfill_month_2023-09.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-09 注册制 `60` 新股无板价 14 条。 [2023-09 月度审计](step1b_backfill_month_2023-09.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-09 注册制 `688` 新股无板价 16 条。 [2023-09 月度审计](step1b_backfill_month_2023-09.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-09 按原始时间字段归类的有成交盘中临停 1 条。 [2023-09 月度审计](step1b_backfill_month_2023-09.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-10 注册制 `00` 新股无板价 2 条。 [2023-10 月度审计](step1b_backfill_month_2023-10.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-10 注册制 `30` 新股无板价 21 条。 [2023-10 月度审计](step1b_backfill_month_2023-10.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-10 注册制 `60` 新股无板价 11 条。 [2023-10 月度审计](step1b_backfill_month_2023-10.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-10 注册制 `688` 新股无板价 9 条。 [2023-10 月度审计](step1b_backfill_month_2023-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-10 按原始时间字段归类的有成交盘中临停 6 条。 [2023-10 月度审计](step1b_backfill_month_2023-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-11 注册制 `00` 新股无板价 18 条。 [2023-11 月度审计](step1b_backfill_month_2023-11.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-11 注册制 `30` 新股无板价 7 条。 [2023-11 月度审计](step1b_backfill_month_2023-11.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-11 注册制 `60` 新股无板价 10 条。 [2023-11 月度审计](step1b_backfill_month_2023-11.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-11 注册制 `688` 新股无板价 12 条。 [2023-11 月度审计](step1b_backfill_month_2023-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-11 按原始时间字段归类的有成交盘中临停 2 条。 [2023-11 月度审计](step1b_backfill_month_2023-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2023-12 注册制 `00` 新股无板价 10 条。 [2023-12 月度审计](step1b_backfill_month_2023-12.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2023-12 注册制 `30` 新股无板价 29 条。 [2023-12 月度审计](step1b_backfill_month_2023-12.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2023-12 注册制 `60` 新股无板价 23 条。 [2023-12 月度审计](step1b_backfill_month_2023-12.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2023-12 注册制 `688` 新股无板价 8 条。 [2023-12 月度审计](step1b_backfill_month_2023-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2023-12 按原始时间字段归类的有成交盘中临停 3 条。 [2023-12 月度审计](step1b_backfill_month_2023-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)

## IS / OOS 目录

待全时段验收通过后封存。
