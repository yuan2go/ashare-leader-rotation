# Step 1B 历史回填验收

## 年度汇总

市场请求数含失败尝试。沪深板价分母为有涨跌幅限制的日线。快报衍生同比以全部入库快报为分母，要求直接同比为空、两期金额有限且上年同期净利润为正。

| 年份 | 交易日 | 验收月数 | 市场请求数 | 双边板价 | 已核验无板价 | 快报衍生同比 | 年度目录 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2025 | 243 | 12/12 | 1,496 | 1,247,653/1,247,653（100%） | 455 | 315/367（85.83%） | `data/lake/step1b_catalogs/2025-fd2e1a1950de50ef` |

## 逐项核验事件

事件明细及原始行 SHA-256 保存在关联的月度 JSON。摘牌日期取已归档交易所证券名录。

- `X19363.SH` 万联证券是非上市主体的名称参考记录。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [官方披露](https://static.cninfo.com.cn/finalpage/2020-09-11/1208423964.PDF#page=22)
- 2025-01 注册制 `00` 新股无板价 7 条。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-01 注册制 `30` 新股无板价 19 条。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-01 注册制 `60` 新股无板价 5 条。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-01 注册制 `688` 新股无板价 15 条。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-01 按原始时间字段归类的有成交盘中临停 4 条。 [2025-01 月度审计](step1b_backfill_month_2025-01.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 300114.SZ → 302132.SZ，2025-02-17 生效，涵盖 10 个代理池交易日。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [改码公告](https://disc.static.szse.cn/disc/disk03/finalpage/2025-02-15/cedb693a-f5ee-4463-9682-ea33d406b569.PDF)
- 2025-02-07 600225.SH 无涨跌幅限制。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-01-23/1222405170.PDF) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/general/mainsuspension/c/c_20250207_10770842.shtml)
- 2025-02 注册制 `00` 新股无板价 6 条。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-02 注册制 `30` 新股无板价 1 条。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-02 注册制 `688` 新股无板价 5 条。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-02 按原始时间字段归类的有成交盘中临停 2 条。 [2025-02 月度审计](step1b_backfill_month_2025-02.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-03 注册制 `00` 新股无板价 5 条。 [2025-03 月度审计](step1b_backfill_month_2025-03.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-03 注册制 `30` 新股无板价 36 条。 [2025-03 月度审计](step1b_backfill_month_2025-03.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-03 注册制 `60` 新股无板价 15 条。 [2025-03 月度审计](step1b_backfill_month_2025-03.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-03 注册制 `688` 新股无板价 5 条。 [2025-03 月度审计](step1b_backfill_month_2025-03.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-03 按原始时间字段归类的有成交盘中临停 4 条。 [2025-03 月度审计](step1b_backfill_month_2025-03.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-04-28 300630.SZ 无涨跌幅限制。 [2025-04 月度审计](step1b_backfill_month_2025-04.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-04-28/1223322074.PDF)
- 2025-04 注册制 `00` 新股无板价 10 条。 [2025-04 月度审计](step1b_backfill_month_2025-04.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-04 注册制 `30` 新股无板价 23 条。 [2025-04 月度审计](step1b_backfill_month_2025-04.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-04 注册制 `60` 新股无板价 20 条。 [2025-04 月度审计](step1b_backfill_month_2025-04.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-04 按原始时间字段归类的有成交盘中临停 4 条。 [2025-04 月度审计](step1b_backfill_month_2025-04.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-05 注册制 `00` 新股无板价 2 条。 [2025-05 月度审计](step1b_backfill_month_2025-05.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-05 注册制 `30` 新股无板价 11 条。 [2025-05 月度审计](step1b_backfill_month_2025-05.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-05 注册制 `60` 新股无板价 5 条。 [2025-05 月度审计](step1b_backfill_month_2025-05.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-05 注册制 `688` 新股无板价 5 条。 [2025-05 月度审计](step1b_backfill_month_2025-05.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-05 按原始时间字段归类的有成交盘中临停 2 条。 [2025-05 月度审计](step1b_backfill_month_2025-05.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-06-06 002750.SZ 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-06/1223786637.PDF)
- 2025-06-10 600804.SH 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-10/1223826616.PDF) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/general/mainsuspension/c/c_20250610_10781430.shtml)
- 2025-06-10 603003.SH 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-10/1223826542.PDF) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20250530_10780474.shtml)
- 2025-06-10 603003.SH 停复牌冲突已核验。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [停复牌公告](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20250530_10780474.shtml)
- 2025-06-13 002336.SZ 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-13/1223859806.PDF)
- 2025-06-16 600387.SH 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-14/1223879841.PDF)
- 2025-06-20 000584.SZ 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-20/1223933612.PDF)
- 2025-06-24 600462.SH 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-17/1223888513.PDF) [开盘或交易安排公告](https://www.sse.com.cn/disclosure/announcement/general/mainsuspension/c/c_20250624_10782857.shtml)
- 2025-06-25 000622.SZ 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-25/1223974374.PDF)
- 2025-06-30 300208.SZ 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-30/1224016424.PDF)
- 2025-06-30 600190.SH 无涨跌幅限制。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-06-28/1224016614.PDF)
- 2025-06 注册制 `00` 新股无板价 3 条。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-06 注册制 `30` 新股无板价 10 条。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-06 注册制 `60` 新股无板价 15 条。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-06 注册制 `688` 新股无板价 5 条。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-06 按原始时间字段归类的有成交盘中临停 5 条。 [2025-06 月度审计](step1b_backfill_month_2025-06.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-07 注册制 `00` 新股无板价 7 条。 [2025-07 月度审计](step1b_backfill_month_2025-07.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-07 注册制 `30` 新股无板价 10 条。 [2025-07 月度审计](step1b_backfill_month_2025-07.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-07 注册制 `60` 新股无板价 10 条。 [2025-07 月度审计](step1b_backfill_month_2025-07.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-07 注册制 `688` 新股无板价 5 条。 [2025-07 月度审计](step1b_backfill_month_2025-07.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-07 按原始时间字段归类的有成交盘中临停 2 条。 [2025-07 月度审计](step1b_backfill_month_2025-07.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-08 注册制 `00` 新股无板价 3 条。 [2025-08 月度审计](step1b_backfill_month_2025-08.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-08 注册制 `30` 新股无板价 10 条。 [2025-08 月度审计](step1b_backfill_month_2025-08.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-08 注册制 `60` 新股无板价 5 条。 [2025-08 月度审计](step1b_backfill_month_2025-08.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-08 按原始时间字段归类的有成交盘中临停 1 条。 [2025-08 月度审计](step1b_backfill_month_2025-08.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-09-15 300280.SZ 无涨跌幅限制。 [2025-09 月度审计](step1b_backfill_month_2025-09.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-09-15/1224658968.PDF)
- 2025-09 注册制 `00` 新股无板价 1 条。 [2025-09 月度审计](step1b_backfill_month_2025-09.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-09 注册制 `30` 新股无板价 17 条。 [2025-09 月度审计](step1b_backfill_month_2025-09.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-09 注册制 `60` 新股无板价 10 条。 [2025-09 月度审计](step1b_backfill_month_2025-09.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-10 注册制 `00` 新股无板价 9 条。 [2025-10 月度审计](step1b_backfill_month_2025-10.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-10 注册制 `30` 新股无板价 8 条。 [2025-10 月度审计](step1b_backfill_month_2025-10.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-10 注册制 `60` 新股无板价 10 条。 [2025-10 月度审计](step1b_backfill_month_2025-10.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-10 注册制 `688` 新股无板价 12 条。 [2025-10 月度审计](step1b_backfill_month_2025-10.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-10 按原始时间字段归类的有成交盘中临停 5 条。 [2025-10 月度审计](step1b_backfill_month_2025-10.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-11-04 603897.SH 核验为全日停牌。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [停牌公告](https://static.cninfo.com.cn/finalpage/2025-11-03/1224782056.PDF) [复牌公告](https://static.cninfo.com.cn/finalpage/2025-11-08/1224792149.PDF)
- 2025-11-26 688766.SH 核验为全日停牌。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [停牌公告](https://static.cninfo.com.cn/finalpage/2025-11-26/1224826077.PDF) [复牌公告](https://static.cninfo.com.cn/finalpage/2025-12-09/1224858827.PDF)
- 2025-11 注册制 `00` 新股无板价 4 条。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-11 注册制 `30` 新股无板价 5 条。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-11 注册制 `60` 新股无板价 15 条。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-11 注册制 `688` 新股无板价 8 条。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-11 按原始时间字段归类的有成交盘中临停 1 条。 [2025-11 月度审计](step1b_backfill_month_2025-11.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)
- 2025-12-09 600200.SH 无涨跌幅限制。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-12-02/1224842172.PDF)
- 2025-12-30 300379.SZ 无涨跌幅限制。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易公告](https://static.cninfo.com.cn/finalpage/2025-12-30/1224904228.PDF)
- 2025-12 注册制 `00` 新股无板价 15 条。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易所规则](https://www.szse.cn/www/marketServices/technicalservice/doc/P020230724535729507237.pdf#page=18)
- 2025-12 注册制 `30` 新股无板价 11 条。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易所规则](https://www.szse.cn/aboutus/trends/news/t20200821_580924.html)
- 2025-12 注册制 `60` 新股无板价 5 条。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易所规则](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20250612_10824490.shtml)
- 2025-12 注册制 `688` 新股无板价 32 条。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [交易所规则](https://star.sse.com.cn/star/media/news/c/c_20190719_4866789.shtml)
- 2025-12 按原始时间字段归类的有成交盘中临停 6 条。 [2025-12 月度审计](step1b_backfill_month_2025-12.json) [上交所停复牌制度](https://www.sse.com.cn/lawandrules/sselawsrules2025/repeal/rules/c/c_20180806_10784917.shtml) · [深交所停牌制度](https://docs.static.szse.cn/www/disclosure/notice/general/W020180328432865528017.pdf#page=17)

## IS / OOS 目录

待全时段验收通过后封存。
