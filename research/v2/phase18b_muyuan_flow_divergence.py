"""Causal Muyuan price/large-order divergence and same-move comparisons."""

from decimal import Decimal, InvalidOperation
from math import ceil, erfc, sqrt

import numpy as np

from research.v2 import phase18b_muyuan_t as base

HORIZONS = (1, 3, 5, 10)
WINDOWS = dict(FULL=("2015-01-05", "2026-11-20"), IS=("2015-01-05", "2023-01-20"),
               **{name: base.WINDOWS[name] for name in ("OOS", "PIG_BULL_2019_2020", "BEAR_2021_2025")})
WAVES = {"LATE_AUG_EARLY_SEP": ("2026-08-24", "2026-09-04"),
         "LATE_OCT_EARLY_NOV": ("2026-10-26", "2026-11-06")}
EXITS = ("CLOSE_PROXY", "NEXT_OPEN")
DRAWS = 2000
BLOCK = 5
AMOUNT_FIELDS = tuple(f"{side}_{level}_amount" for level in ("sm", "md", "lg", "elg") for side in ("buy", "sell"))


def signals(bars, flow):
    """Only the signed reference, same-day close and same-day reported flow qualify."""
    moves, amounts, ratios = (np.full(len(bars), np.nan) for _ in range(3))
    for i, bar in enumerate(bars):
        if not bar.tradable or bar.ref <= 0:
            continue
        moves[i] = float(bar.close / bar.ref - 1)
        row = flow.get(bar.day.replace("-", ""))
        if row is None or any(not row[k] for k in AMOUNT_FIELDS):
            continue
        try:
            values = [Decimal(row[k]) for k in AMOUNT_FIELDS]
        except InvalidOperation:
            continue
        if not all(x.is_finite() and x >= 0 for x in values):
            continue
        total = sum(values) / 2
        if total <= 0:
            continue
        net = values[-4] + values[-2] - values[-3] - values[-1]
        amounts[i] = float(net)
        ratios[i] = float(net / total)
    return moves, amounts, ratios


def forward(bars, horizon, execution):
    prices = np.asarray([float(b.close * b.factor) if b.tradable else np.nan for b in bars])
    opened = np.asarray([float(b.opening * b.factor) if b.tradable else np.nan for b in bars])
    lhs = prices[:-horizon] if execution == "CLOSE_PROXY" else opened[1:len(bars) - horizon + 1]
    out = np.full(len(bars), np.nan)
    out[:-horizon] = prices[horizon:] / lhs - 1
    return out


def cohorts(moves, amounts, ratios, threshold, criterion):
    if criterion == "SYMMETRIC_AMOUNT":
        select = moves <= -threshold
        return select & (amounts > 0), select & (amounts < 0)
    select = moves >= threshold
    if criterion == "RATIO_3":
        return select & (ratios <= -.03), select & (ratios >= .03)
    return select & (amounts < 0), select & (amounts > 0)


def match(moves, outcomes, a, b):
    buckets = np.digitize(np.abs(moves), (.015, .03))
    finite = np.isfinite(outcomes)
    strata = []
    for k in range(3):
        x, y = (finite & part & (buckets == k) for part in (a, b))
        if x.any() and y.any():
            strata.append((k, x, y))
    return strata


def resample(n, seed):
    rng = np.random.default_rng(seed)
    starts = rng.integers(n, size=(DRAWS, ceil(n / BLOCK)))
    picks = ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]
    weights = np.zeros((DRAWS, n), dtype=np.float64)
    np.add.at(weights, (np.arange(DRAWS)[:, None], picks), 1)
    return weights


def one_group(outcomes, selected):
    values = outcomes[selected & np.isfinite(outcomes)]
    if not values.size:
        return dict(n=0, prob_down_pct=None, mean_pct=None, median_pct=None)
    return dict(n=len(values), prob_down_pct=float((values < 0).mean() * 100),
                mean_pct=float(values.mean() * 100), median_pct=float(np.median(values) * 100))


def inference(outcomes, strata, boot, horizon):
    empty = dict(matched_a_n=0, matched_b_n=0, matched_diff_pp=None, matched_a_prob_down_pct=None,
                 matched_b_prob_down_pct=None, strata_weights=None,
                 nw_t=None, nw_p_lower=None, nw_p_upper=None, nw_p_two=None, bootstrap_p_lower=None,
                 bootstrap_p_upper=None, bootstrap_p_two=None, bootstrap_draws_valid=0)
    if not strata:
        return empty
    total = sum(int(x.sum() + y.sum()) for _, x, y in strata)
    n = len(outcomes)
    diff = down_a = down_b = 0.
    influence = np.zeros(n)
    simulated = np.zeros(len(boot))
    sample = np.nan_to_num(outcomes)
    support = []
    for bucket, a, b in strata:
        na, nb = a.sum(), b.sum()
        weight = (na + nb) / total
        support.append(dict(bucket=("0.5%-<1.5%", "1.5%-<3%", "3%+")[bucket], a=int(na), b=int(nb), weight=float(weight)))
        ma, mb = sample[a].mean(), sample[b].mean()
        diff += weight * (ma - mb)
        down_a += weight * (sample[a] < 0).mean()
        down_b += weight * (sample[b] < 0).mean()
        influence += n * weight * (a * (sample - ma) / na - b * (sample - mb) / nb)
        # Restrict matrix multiplication to actual signal sessions within this stratum.
        ba, bb = boot[:, a], boot[:, b]
        with np.errstate(invalid="ignore", divide="ignore"):
            simulated += weight * ((ba @ sample[a]) / ba.sum(axis=1) - (bb @ sample[b]) / bb.sum(axis=1))
    lag = min(n - 1, max(BLOCK - 1, horizon - 1))
    variance = float(influence @ influence)
    for j in range(1, lag + 1):
        variance += 2 * (1 - j / (lag + 1)) * float(influence[j:] @ influence[:-j])
    t = diff * n / sqrt(variance) if variance > 0 else None
    errors = simulated[np.isfinite(simulated)] - diff
    denom = len(errors) + 1
    return dict(matched_a_n=sum(v["a"] for v in support), matched_b_n=sum(v["b"] for v in support),
                matched_diff_pp=float(diff * 100), matched_a_prob_down_pct=float(down_a * 100),
                matched_b_prob_down_pct=float(down_b * 100), strata_weights=support,
                nw_t=float(t) if t is not None else None,
                nw_p_lower=erfc(-t / sqrt(2)) / 2 if t is not None else None,
                nw_p_upper=erfc(t / sqrt(2)) / 2 if t is not None else None,
                nw_p_two=erfc(abs(t) / sqrt(2)) if t is not None else None,
                bootstrap_p_lower=float((1 + (errors <= diff).sum()) / denom) if errors.size else None,
                bootstrap_p_upper=float((1 + (errors >= diff).sum()) / denom) if errors.size else None,
                bootstrap_p_two=float((1 + (np.abs(errors) >= abs(diff)).sum()) / denom) if errors.size else None,
                bootstrap_draws_valid=len(errors))


def compare(bars, moves, amounts, ratios, labels):
    dates = np.asarray([b.day for b in bars])
    cases = [(threshold, criterion) for threshold in (.005, .01, .02) for criterion in ("AMOUNT_SIGN", "RATIO_3")]
    cases.append((.005, "SYMMETRIC_AMOUNT"))
    result = []
    for index, (window, (first, last)) in enumerate(WINDOWS.items()):
        begin, end = np.searchsorted(dates, [first, last], side="left")
        end += end < len(dates) and dates[end] == last
        span = slice(begin, end)
        boot = resample(end - begin, 181214 + index)
        moves_window, flow_window, ratio_window = moves[span], amounts[span], ratios[span]
        for threshold, criterion in cases:
            a, b = cohorts(moves_window, flow_window, ratio_window, threshold, criterion)
            for (execution, horizon), forward_returns in labels.items():
                outcomes = forward_returns[span].copy()
                outcomes[-horizon:] = np.nan
                stats_a = one_group(outcomes, a)
                stats_b = one_group(outcomes, b)
                row = dict(window=window, execution=execution, horizon=horizon, criterion=criterion,
                           threshold_pct=threshold * 100)
                row.update({f"{key}_{field}": value for key, stats in (("a", stats_a), ("b", stats_b))
                            for field, value in stats.items()})
                row["raw_diff_pp"] = (stats_a["mean_pct"] - stats_b["mean_pct"] if stats_a["n"] and stats_b["n"] else None)
                row.update(inference(outcomes, match(moves_window, outcomes, a, b), boot, horizon))
                result.append(row)
    return result


def waves(bars, moves, amounts, ratios, labels):
    peaks = {}
    for key, (start, end) in WAVES.items():
        candidates = [b for b in bars if start <= b.day <= end and b.tradable]
        highest = max(candidates, key=lambda b: b.close * b.factor, default=None)
        peaks[key] = highest.day if highest else None
    rows = []
    for i, bar in enumerate(bars):
        if not ("2026-08-01" <= bar.day <= "2026-11-20" and moves[i] >= .005 and amounts[i] < 0):
            continue
        selected = [key for key, (start, end) in WAVES.items() if start <= bar.day <= end]
        row = dict(date=bar.day, close=float(bar.close), ret_t_pct=float(moves[i] * 100), big_net_amount=float(amounts[i]),
                   big_net_ratio_pct=float(ratios[i] * 100), hits_ratio_3=bool(ratios[i] <= -.03),
                   pivot_window=selected[0] if selected else "", hits_pivot=bar.day in peaks.values())
        for (execution, horizon), label in labels.items():
            row[f"{execution.lower()}_{horizon}d_pct"] = float(label[i] * 100) if np.isfinite(label[i]) else None
        rows.append(row)
    return peaks, rows


def replay_divergence(bars, moves, amounts, ratios):
    """Sell the 30% sleeve on predeclared divergence, refill at eligible opens only."""
    book = base.Book(bars[0], base.STANDARD, 1, 0.)
    sold_at = None
    buy_active = False
    daily, trades = [], []
    for i, bar in enumerate(bars):
        dividend = book.start(bar)
        if i:
            previous = i - 1
            lower, upper = bar.limits()
            opening = base.ticks(bar.opening)
            can_trade = bar.tradable and lower < opening < upper
            if sold_at is not None:
                buy_active |= i >= sold_at + 5 or (moves[previous] <= -.005 and amounts[previous] > 0)
                if buy_active and can_trade:
                    fill = book.fill(bar, "buy", opening, True, (lower, upper), order_shares=base.RESERVE_SHARES)
                    if fill is not None:
                        trades.append(fill)
                    if book.target - book.position.shares < 100:
                        sold_at = None
                        buy_active = False
            elif moves[previous] >= .01 and ratios[previous] <= -.03 and can_trade:
                fill = book.fill(bar, "sell", opening, True, (lower, upper), order_shares=base.RESERVE_SHARES)
                if fill is not None:
                    trades.append(fill)
                    sold_at = i
        daily.append(dict(date=bar.day, equity=book.mark(base.ticks(bar.close)), dual=False,
                          dividend=dividend, interest=0, holding=book.position.shares))
    return book.initial, daily, trades


def verdict(rows):
    selected = [r for r in rows if r["window"] in ("IS", "OOS") and r["execution"] == "NEXT_OPEN"
                and r["horizon"] == 5 and r["criterion"] == "RATIO_3" and r["threshold_pct"] == 1.]
    checks = []
    for row in selected:
        stats = {key: row[key] for key in ("window", "a_n", "b_n", "a_prob_down_pct", "matched_diff_pp",
                                           "nw_p_lower", "bootstrap_p_lower")}
        values = [stats[k] for k in ("a_prob_down_pct", "matched_diff_pp", "nw_p_lower", "bootstrap_p_lower")]
        stats["pass"] = (None not in values and values[0] >= 55 and values[1] <= -.80
                         and max(values[2:]) <= .10)
        checks.append(stats)
    passed = len(checks) == 2 and all(c["pass"] for c in checks)
    return dict(verdict="CANDIDATE_FOR_1430_ALERT" if passed else "ARCHIVE_ONLY", checks=checks,
                gate="IS/OOS: NEXT_OPEN 5D, +1% and -3% ratio; both one-sided HAC and bootstrap thresholds")
