-- Each component uses its newest period among versions already disclosed.
CREATE OR REPLACE VIEW v_cn_pit_ttm_snapshots AS
WITH snapshots AS (
    SELECT ts_code,f_ann_date FROM v_phase25_first_income
    UNION SELECT ts_code,f_ann_date FROM v_phase25_first_cashflow
    UNION SELECT ts_code,f_ann_date FROM v_phase25_first_balancesheet
), available AS (
    SELECT s.ts_code,s.f_ann_date,
           c.end_date AS cashflow_period,i.end_date AS income_period,b.end_date AS balance_period,
           CASE WHEN month(c.end_date)=12 THEN c.n_cashflow_act
                ELSE c.n_cashflow_act + cy.n_cashflow_act - cp.n_cashflow_act END AS ocf_ttm,
           CASE WHEN month(c.end_date)=12 THEN c.c_pay_acq_const_fiolta
                ELSE c.c_pay_acq_const_fiolta + cy.c_pay_acq_const_fiolta - cp.c_pay_acq_const_fiolta END AS capex_ttm,
           CASE WHEN month(i.end_date)=12 THEN i.n_income_attr_p
                ELSE i.n_income_attr_p + iy.n_income_attr_p - ip.n_income_attr_p END AS ni_ttm,
           b.total_hldr_eqy_exc_min_int AS eq_curr, byear.total_hldr_eqy_exc_min_int AS eq_prev_yr,
           b.total_assets,
           i.n_income_attr_p - CASE WHEN month(i.end_date)=3 THEN 0.0 ELSE iq.n_income_attr_p END AS ni_quarter,
           ip.n_income_attr_p - CASE WHEN month(ip.end_date)=3 THEN 0.0 ELSE ipq.n_income_attr_p END AS ni_last_year_quarter,
           iq.n_income_attr_p - CASE WHEN month(iq.end_date)=3 THEN 0.0 ELSE iqq.n_income_attr_p END AS ni_prev_quarter,
           ipq.n_income_attr_p - CASE WHEN month(ipq.end_date)=3 THEN 0.0 ELSE ipqq.n_income_attr_p END AS ni_prev_year_quarter
    FROM snapshots s
    LEFT JOIN LATERAL (
        SELECT * FROM v_phase25_first_income
        WHERE ts_code=s.ts_code AND f_ann_date<=s.f_ann_date ORDER BY end_date DESC LIMIT 1
    ) i ON true
    LEFT JOIN LATERAL (
        SELECT * FROM v_phase25_first_cashflow
        WHERE ts_code=s.ts_code AND f_ann_date<=s.f_ann_date ORDER BY end_date DESC LIMIT 1
    ) c ON true
    LEFT JOIN LATERAL (
        SELECT * FROM v_phase25_first_balancesheet
        WHERE ts_code=s.ts_code AND f_ann_date<=s.f_ann_date ORDER BY end_date DESC LIMIT 1
    ) b ON true
    LEFT JOIN v_phase25_first_cashflow cp
        ON cp.ts_code=s.ts_code AND cp.end_date=last_day(c.end_date - INTERVAL '1 year') AND cp.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_cashflow cy
        ON cy.ts_code=s.ts_code AND cy.end_date=make_date(year(c.end_date)-1,12,31) AND cy.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income ip
        ON ip.ts_code=s.ts_code AND ip.end_date=last_day(i.end_date - INTERVAL '1 year') AND ip.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income iy
        ON iy.ts_code=s.ts_code AND iy.end_date=make_date(year(i.end_date)-1,12,31) AND iy.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income iq
        ON iq.ts_code=s.ts_code AND iq.end_date=last_day(i.end_date - INTERVAL '3 months') AND iq.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income iqq
        ON iqq.ts_code=s.ts_code AND iqq.end_date=last_day(i.end_date - INTERVAL '6 months') AND iqq.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income ipq
        ON ipq.ts_code=s.ts_code AND ipq.end_date=last_day(i.end_date - INTERVAL '15 months') AND ipq.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_income ipqq
        ON ipqq.ts_code=s.ts_code AND ipqq.end_date=last_day(i.end_date - INTERVAL '18 months') AND ipqq.f_ann_date<=s.f_ann_date
    LEFT JOIN v_phase25_first_balancesheet byear
        ON byear.ts_code=s.ts_code AND byear.end_date=last_day(b.end_date - INTERVAL '1 year') AND byear.f_ann_date<=s.f_ann_date
)
SELECT ts_code,f_ann_date,cashflow_period,income_period,balance_period,
       ocf_ttm,capex_ttm,ni_ttm,total_assets,
       ocf_ttm-coalesce(capex_ttm,0) AS fcf_ttm,
       ni_ttm/nullif((eq_curr+eq_prev_yr)/2,0) AS roe_ttm,
       (ocf_ttm-ni_ttm)/nullif(total_assets,0) AS accrual_quality,
       (ni_quarter-ni_last_year_quarter)/nullif(abs(ni_last_year_quarter),0) -
       (ni_prev_quarter-ni_prev_year_quarter)/nullif(abs(ni_prev_year_quarter),0) AS ni_yoy_accel
FROM available;

-- exp_date distinguishes reported programs. The unidentified bucket is
-- conservative: provider rows without a program identifier can overlap.
CREATE OR REPLACE VIEW v_phase25_buyback_cumulative AS
WITH progress AS (
    SELECT ts_code,exp_date,ann_date,max(amount) AS published
    FROM v_phase25_raw_repurchase
    WHERE proc IN ('实施','已实施','实施中','完成','已完成','实施完成') AND amount>0 AND ann_date IS NOT NULL
    GROUP BY ts_code,exp_date,ann_date
), confirmed AS (
    SELECT *, max(published) OVER (
        PARTITION BY ts_code,exp_date ORDER BY ann_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative
    FROM progress
), changes AS (
    SELECT ts_code,ann_date,exp_date,
           cumulative-coalesce(lag(cumulative) OVER (PARTITION BY ts_code,exp_date ORDER BY ann_date),0) AS amount
    FROM confirmed
), by_day AS (
    SELECT ts_code,ann_date,
           coalesce(sum(amount) FILTER (WHERE exp_date IS NOT NULL),0) AS identified,
           coalesce(sum(amount) FILTER (WHERE exp_date IS NULL),0) AS ambiguous
    FROM changes GROUP BY ts_code,ann_date
)
SELECT ts_code,ann_date,
       greatest(sum(identified) OVER timeline,sum(ambiguous) OVER timeline) AS cumulative
FROM by_day WINDOW timeline AS (PARTITION BY ts_code ORDER BY ann_date);

CREATE OR REPLACE VIEW v_cn_pit_buyback_12m AS
SELECT p.trade_date,p.ts_code,
       coalesce(latest.cumulative,0)-coalesce(past.cumulative,0) AS buyback_amt_12m
FROM v_cn_equity_pit300_bars p
ASOF LEFT JOIN v_phase25_buyback_cumulative latest
    ON p.ts_code=latest.ts_code AND p.trade_date>latest.ann_date
ASOF LEFT JOIN v_phase25_buyback_cumulative past
    ON p.ts_code=past.ts_code AND (p.trade_date - INTERVAL '365 days')>past.ann_date;

CREATE OR REPLACE VIEW v_cn_pit_quality_panel AS
-- DuckDB can simplify an ASOF LEFT JOIN against a statically empty typed view
-- to an empty result. This row has no matching security and preserves the left side.
WITH valuation_source AS (
    SELECT * FROM v_phase25_raw_valuations
    UNION ALL SELECT ''::VARCHAR, DATE '0001-01-01', NULL::DOUBLE, NULL::DOUBLE
), combined AS (
    SELECT p.*, t.* EXCLUDE (ts_code), v.total_mv, v.trade_date AS valuation_as_of,
           v.dv_ttm AS visible_dv_ttm, r.buyback_amt_12m,
           CASE WHEN v.dv_ttm>0 THEN v.total_mv*v.dv_ttm/100 END AS est_cash_div_ttm
    FROM v_cn_equity_pit300_bars p
    ASOF LEFT JOIN v_cn_pit_ttm_snapshots t ON p.ts_code=t.ts_code AND p.trade_date>t.f_ann_date
    ASOF LEFT JOIN valuation_source v ON p.ts_code=v.ts_code AND p.trade_date>v.trade_date
    LEFT JOIN v_cn_pit_buyback_12m r ON p.ts_code=r.ts_code AND p.trade_date=r.trade_date
)
SELECT *, fcf_ttm/nullif(total_mv,0) AS fcf_yield,
       ocf_ttm/nullif(est_cash_div_ttm,0) AS div_cash_coverage,
       buyback_amt_12m/nullif(total_mv,0) AS buyback_yield_12m,
       greatest(0,coalesce(visible_dv_ttm,0)/100)+coalesce(buyback_amt_12m/nullif(total_mv,0),0) AS net_shareholder_yield
FROM combined;
