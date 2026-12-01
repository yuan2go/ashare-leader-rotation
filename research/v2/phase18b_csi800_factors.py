
"""Pre-registered non-dividend features and PIT factor inference."""

from collections import defaultdict
from itertools import product
from math import floor

import numpy as np

from core.factor_court import hac_t, mean, midranks
from research.v2.factors import value_scores_v2
from research.v2.phase10_factors import Features, ivol, ratio, sample_mean, weighted_quintiles
from scripts.run_phase4a_research import open_returns

CORE = ("ROE_PIT_TTM", "SUE_PIT", "IVOL_60D", "LOW_TURN_20D")
BIG, SMART = "MF_BIG_NET_20D", "MF_SMART_RETAIL_20D"
FACTORS = (*CORE, "AB_TURN_20_240", BIG, SMART, "ValueDiv_v2")
CANDIDATES = ("QF_BASE", "QF_MF_VETO_15", "QF_MF_COMPOSITE")
FREQUENCIES = {"monthly": (20, (20, 60)), "weekly": (5, (20,))}
WEIGHTINGS = ("Mainboard-VW", "Equal-Weight")


def quarter_number(end):
    return int(end[:4]) * 4 + (int(end[4:6]) - 1) // 3


def quarter_scores(quarters):
    """A Y/Y shock divided by the standard deviation of earlier, same-series Y/Y shocks."""
    if not quarters:
        return np.nan, np.nan
    latest = max(quarters)

    def val(q, col):
        return quarters.get(q, (np.nan, np.nan, np.nan))[col]

    roe = np.asarray([val(latest - lag, 0) for lag in range(4)])
    col = 1 if np.isfinite(val(latest, 1)) else 2
    shock = val(latest, col) - val(latest - 4, col)
    history = []
    for lag in range(1, 9):
        change = val(latest - lag, col) - val(latest - lag - 4, col)
        if not np.isfinite(change):
            break
        history.append(change)
    scale = np.std(history, ddof=1) if len(history) >= 4 else np.nan
    return (float(roe.sum()) if np.isfinite(roe).all() else np.nan,
            float(shock / scale) if np.isfinite(shock) and scale > 0 else np.nan)


class FinancialTimeline:
    def __init__(self, rows, codes, dates, sessions):
        self.snapshots = {}
        columns = {code: c for c, code in enumerate(codes)}
        values = (rows[name] for name in ("ts_code", "end_date", "visible_after", "q_roe", "q_dtprofit", "q_eps"))
        events = sorted((str(ann), columns[code], quarter_number(str(end)), (roe, profit, eps))
                        for code, end, ann, roe, profit, eps in zip(*values, strict=True))
        quarters = defaultdict(dict)
        levels = np.full((2, len(codes)), np.nan)
        j = 0
        for i in sorted(sessions):
            changed = set()
            while j < len(events) and events[j][0] < dates[i]:
                _, column, quarter, record = events[j]
                quarters[column][quarter] = record
                changed.add(column)
                j += 1
            for column in changed:
                levels[:, column] = quarter_scores(quarters[column])
            self.snapshots[i] = levels.copy()

    def at(self, i, ids):
        return self.snapshots[i][:, ids]


def moneyflow_values(flow):
    components = [flow[f"{side}_{size}_amount"] for side in ("buy", "sell")
                  for size in ("sm", "md", "lg", "elg")]
    valid = np.logical_and.reduce([np.isfinite(x) & (x >= 0) for x in components])
    total = np.where(valid, sum(components), np.nan)
    bsm, _, blg, belg, ssm, _, slg, selg = components
    big = blg + belg - slg - selg
    return ratio(big, total), ratio(big - bsm + ssm, total)


class MarketFeatures18B:
    def __init__(self, stock, flow):
        self.prices = Features(stock)
        self.tape = stock
        self.big, self.smart = moneyflow_values(flow)

    def at(self, i, names):
        turnover = self.tape.panel["turnover_rate_f"]
        short = sample_mean(turnover[max(0, i - 19):i + 1, names], 15)
        blank = np.full(len(names), np.nan)
        long = sample_mean(turnover[i - 239:i + 1, names], 180) if i >= 239 else blank
        v = (ivol(self.prices.returns[i - 59:i + 1, names],
                  self.prices.index_returns[i - 59:i + 1, None], 45) if i >= 60 else blank)
        return dict(zip(FACTORS[2:-1], (v, -short, -ratio(short, long),
                                       sample_mean(self.big[max(0, i - 19):i + 1, names], 15),
                                       sample_mean(self.smart[max(0, i - 19):i + 1, names], 15)), strict=True))


class Features18B(MarketFeatures18B):
    def __init__(self, stock, financial, flow, sessions):
        super().__init__(stock, flow)
        self.finance = FinancialTimeline(financial, stock.codes, stock.panel["dates"], sessions)

    def at(self, i, names):
        p = self.tape.panel
        roe, sue = self.finance.at(i, names)
        _, _, value = value_scores_v2(p["pe_ttm"][i, names], p["dv_ttm"][i, names])
        return {"ROE_PIT_TTM": roe, "SUE_PIT": sue, **super().at(i, names), "ValueDiv_v2": value}


def standardized(values):
    """Median ± 3 scaled MAD winsorization, then cross-sectional z-scores."""
    result = np.full(len(values), np.nan)
    valid = np.isfinite(values)
    if valid.any():
        x = values[valid]
        median = np.median(x)
        mad = np.median(abs(x - median))
        if mad > 0:
            x = np.clip(x, median - 4.4478 * mad, median + 4.4478 * mad)
        sigma = x.std()
        result[valid] = (x - x.mean()) / sigma if sigma else 0.
    return result


def flow_veto(ids, big):
    has_flow = np.flatnonzero(np.isfinite(big))
    tail = has_flow[np.argsort(big[has_flow], kind="stable")[:floor(.15 * len(has_flow))]]
    return frozenset(map(int, ids[tail])) | frozenset(map(int, ids[~np.isfinite(big)]))


def composition(ids, raw):
    scores = {key: standardized(raw[key]) for key in FACTORS}
    quality = sum(scores[k] for k in CORE) / len(CORE)
    mixed = .85 * quality + .15 * scores[SMART]

    def order(scores):
        valid = np.flatnonzero(np.isfinite(scores))
        return tuple(map(int, ids[valid[np.argsort(-scores[valid], kind="stable")]]))

    veto = flow_veto(ids, raw[BIG])
    return dict(zip(CANDIDATES, ((order(quality), frozenset()), (order(quality), veto),
                                 (order(mixed), frozenset())), strict=True))


def rank_correlation(a, b, weights):
    good = np.isfinite(a) & np.isfinite(b) & np.isfinite(weights) & (weights > 0)
    if good.sum() < 2:
        return None
    x, y, w = midranks(a[good]), midranks(b[good]), weights[good]
    x -= np.average(x, weights=w)
    y -= np.average(y, weights=w)
    variance = (w @ (x * x)) * (w @ (y * y))
    return float((w @ (x * y)) / np.sqrt(variance)) if variance > 0 else None


def audit_row(ic, quintiles, interval, horizon, labelled):
    lag = horizon // interval
    ic = np.asarray(ic, dtype=float)
    valid = ic[np.isfinite(ic)]
    qs = np.asarray(quintiles, dtype=float)
    complete = np.isfinite(qs).all(axis=1)
    levels = [mean(qs[complete, j]) for j in range(5)]
    spreads = np.where(complete, qs[:, -1] - qs[:, 0], np.nan)
    sigma = valid.std(ddof=1) if len(valid) > 1 else 0.
    return dict(signals=len(ic), ic_signals=len(valid), labelled=sum(labelled), rank_ic=mean(valid),
                icir=float(valid.mean() / sigma) if sigma else None, ic_t_hac=hac_t(ic, lag),
                hac_lags=lag, **{f"q{i + 1}_pct": level for i, level in enumerate(levels)},
                monotone_increasing=bool(complete.any() and np.all(np.diff(levels) >= 0)),
                complete_signal_quintiles=int(complete.sum()), q5_q1_pp=mean(spreads),
                spread_t_hac=hac_t(spreads, lag))


def court(tape, panel, universe, features, calendars, windows):
    series, rank_corr, labels = defaultdict(list), defaultdict(list), {}
    for (window, span), (freq, (interval, horizons)) in product(windows.items(), FREQUENCIES.items()):
        for i in calendars[freq]:
            if not span[0] <= tape.days[i] <= span[1]:
                continue
            entry = i + 1
            available = [h for h in horizons if entry + h < tape.n and tape.days[entry + h] <= span[1]]
            if not available:
                continue
            for horizon in available:
                if (i, horizon) not in labels:
                    labels[i, horizon] = open_returns(tape, entry, entry + horizon)
            for pool, mask in universe.items():
                names = np.flatnonzero(mask[i] & tape.opened[i])
                raw = features.at(i, names)
                values = {k: standardized(raw[k]) for k in FACTORS}
                mv = np.where(panel["mainboard"][names], panel["circ_mv"][i, names], np.nan)
                for weighting, w in zip(WEIGHTINGS, (mv, np.ones(len(names))), strict=True):
                    common = (window, freq, pool, weighting)
                    for a, b in product(FACTORS, repeat=2):
                        if FACTORS.index(a) <= FACTORS.index(b):
                            rank_corr[(*common, a, b)].append(rank_correlation(values[a], values[b], w))
                    for key, score in values.items():
                        for h in available:
                            y = labels[i, h][names]
                            labelled = int((np.isfinite(score) & np.isfinite(y) & np.isfinite(w) & (w > 0)).sum())
                            series[(*common, key, interval, h)].append(
                                (rank_correlation(score, y, w), weighted_quintiles(score, y, w), labelled))
    rows, matrix = [], []
    for (window, freq, pool, weighting, key, interval, horizon), observations in sorted(series.items()):
        ic, quintiles, labelled = zip(*observations)
        rows.append(dict(window=window, frequency=freq, pool=pool, weighting=weighting, factor=key,
                         horizon=horizon, **audit_row(ic, quintiles, interval, horizon, labelled)))
    for (window, freq, pool, weighting, a, b), values in sorted(rank_corr.items()):
        row = dict(window=window, frequency=freq, pool=pool, weighting=weighting, factor=a, other_factor=b,
                   rank_corr=mean(values), signals=sum(v is not None for v in values))
        matrix.append(row)
        if a != b:
            matrix.append(dict(row, factor=b, other_factor=a))
    return rows, matrix
