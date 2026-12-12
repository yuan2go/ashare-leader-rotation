"""20-session forward diagnostics. Labels never enter the ranking path."""

from itertools import combinations

import numpy as np

from . import step6 as s
from .backtest import protocol as p
from .step4_court import observations
from .step5_report import monotonicity

HORIZON = 20
SUBSETS = [(sum(1 << i for i in group), "&".join(s.FILTERS[i] for i in group))
           for n in range(1, 5) for group in combinations(range(4), n)]


def counts(t):
    flags = t[list(s.FILTERS)].to_numpy(dtype=int)
    exact = np.bincount(flags @ np.array([1, 2, 4, 8]), minlength=16)
    result = {"base": len(t), "healthy": int(exact[0]), "excluded": len(t) - int(exact[0]),
              "ret_valid": int(t.ret_5d.notna().sum()), "ivol_valid": int(t.ivol_20d.notna().sum()),
              "positive_pe": int((~t.bad_pe).sum()), "missing_ret": int(t.ret_5d.isna().sum()),
              "missing_ivol": int(t.ivol_20d.isna().sum()),
              **{k: int(t.loc[t.healthy, k].notna().sum()) for k in s.FACTORS}}
    for mask, name in SUBSETS:
        result["only_" + name] = int(exact[mask])
        result[name] = sum(int(v) for i, v in enumerate(exact) if i & mask == mask)
    s.require(result["healthy"] == t.healthy.sum()
              and result["hot"] == result["missing_ret"] + (result["ret_valid"] + 4) // 5
              and result["volatile"] == result["missing_ivol"] + (result["ivol_valid"] + 4) // 5
              and result["expensive"] == (result["positive_pe"] + 4) // 5
              and not result["bad_pe&expensive"], "Filter denominator mismatch")
    return result


def coverage(screen):
    totals = {k: sum(day[k] for day in screen) for k in screen[0] if k != "session"}
    active = [d["session"] for d in screen if d[s.CORE] >= s.TOTAL_SLOTS]
    return {**totals, "retention": totals["healthy"] / totals["base"] if totals["base"] else None,
            "guard_days": len(screen) - len(active), "first_rotation": active[0] if active else None}


def summarize(daily, key):
    rows = [d["scores"][key] for d in daily]
    ic = np.array([r["rank_ic"] for r in rows], dtype=float)
    valid = np.isfinite(ic)
    n = int(valid.sum())
    mean = float(ic[valid].mean()) if n else None
    std = float(ic[valid].std(ddof=1)) if n > 1 else None
    hac = None
    if std:
        centered = np.where(valid, ic - mean, 0)
        variance = centered @ centered
        for lag in range(1, HORIZON):
            variance += 2 * (1 - lag / HORIZON) * (centered[lag:] @ centered[:-lag])
        if variance > 0:
            hac = float(mean * n / np.sqrt(variance))
    annual = {}
    years = np.array([d["session"].year for d in daily])
    for year in sorted(set(years)):
        values = ic[valid & (years == year)]
        annual[str(year)] = {"ic_sessions": len(values), "mean_rank_ic": float(values.mean()) if len(values) else None}
    groups = [r["quintile_excess"] for r in rows if r["quintile_excess"] is not None]
    excess = (np.mean(groups, axis=0) * p.SESSIONS_PER_YEAR / HORIZON).tolist() if groups else None
    return {"ic_sessions": n, "mean_rank_ic": mean, "icir": mean / std if std else None,
            "hac_t": hac, "annual_ic": annual, "quintile_sessions": len(groups),
            "annualized_quintile_excess": excess, "monotonicity": monotonicity(excess)}


def evaluate(market, pool, features, events):
    opens = market.adjusted("open").mask(market.panel("is_suspended").eq(True))
    opens = opens.where(np.isfinite(opens) & opens.gt(0))
    ranks, screen, daily = [], [], []
    sums = np.zeros((3, 3))
    pairs = np.zeros_like(sums, dtype=int)
    for i, t in enumerate(s.sections(market, pool, features, events)):
        day = market.sessions[i]
        sample = counts(t)
        screen.append({"session": day, **sample})
        ranks.append(s.prev.base.ordered(t, s.CORE) if sample[s.CORE] >= s.TOTAL_SLOTS else ())
        end = i + 1 + HORIZON
        if end >= len(market.sessions):
            continue
        valid = t.loc[t.healthy, list(s.FACTORS)]
        corr = valid.corr(method="spearman", min_periods=5).to_numpy()
        pairs += np.isfinite(corr)
        sums += np.nan_to_num(corr)
        label = (opens.iloc[end] / opens.iloc[i + 1] - 1).replace([np.inf, -np.inf], np.nan)
        daily.append({"session": day, "label_start": market.sessions[i + 1], "label_end": market.sessions[end],
                      "scores": {k: observations(valid[k], label) for k in s.FACTORS}})
    matrix = [[float(sums[i, j] / n) if n else None for j, n in enumerate(row)] for i, row in enumerate(pairs)]
    return ranks, {"pool": pool, "label_sessions": HORIZON, "hac_lags": HORIZON - 1,
                   "summary": {k: summarize(daily, k) for k in s.FACTORS},
                   "correlation_factors": s.FACTORS, "rank_correlation_sessions": pairs.tolist(),
                   "mean_rank_correlation": matrix, "coverage": coverage(screen), "screen": screen, "daily": daily}
