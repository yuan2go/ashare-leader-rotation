"""Forward labels for diagnostics only. Never exposed to selection or execution."""

import numpy as np

from .backtest.protocol import SESSIONS_PER_YEAR
from .step4 import FACTORS, FUND, QUANT, ordered, sections

NAMES = (*FACTORS, QUANT, FUND)
HORIZON = 10


def observations(values, forward):
    sample = values.dropna()
    paired = sample.index[forward.reindex(sample.index).notna()]
    x, y = sample.loc[paired], forward.loc[paired]
    result = {"eligible": len(sample), "realized": len(x), "rank_ic": None,
              "quintile_return": None, "quintile_excess": None, "quintile_count": [0] * 5}
    if len(x) < 5 or x.nunique() < 2:
        return result
    if y.nunique() > 1:
        result["rank_ic"] = float(x.rank().corr(y.rank()))
    # x already has code order for ties.
    groups = np.array_split(y.to_numpy()[np.argsort(x.to_numpy(), kind="stable")], 5)
    means = np.array([g.mean() for g in groups])
    result.update(quintile_count=list(map(len, groups)), quintile_return=means.tolist(),
                  quintile_excess=(means - y.mean()).tolist())
    return result


def summarize(daily, name):
    rows = [day["scores"][name] for day in daily]
    ic = np.asarray([r["rank_ic"] for r in rows], dtype=float)
    known = np.isfinite(ic)
    n = int(known.sum())
    mean = float(ic[known].mean()) if n else None
    sigma = float(ic[known].std(ddof=1)) if n > 1 else None
    hac = None
    if sigma:
        residuals = np.where(known, ic - mean, 0)
        variance = residuals @ residuals
        for lag in range(1, HORIZON):
            variance += 2 * (1 - lag / HORIZON) * (residuals[lag:] @ residuals[:-lag])
        if variance > 0:
            hac = float(mean * n / np.sqrt(variance))
    annual = {}
    years = np.array([d["session"].year for d in daily])
    for year in sorted(set(years)):
        values = ic[known & (years == year)]
        annual[str(year)] = {"ic_sessions": len(values), "mean_rank_ic": float(values.mean()) if len(values) else None}
    groups = [r["quintile_excess"] for r in rows if r["quintile_excess"] is not None]
    return {"ic_sessions": n, "mean_rank_ic": mean, "icir": mean / sigma if sigma else None,
            "hac_t": hac, "annual_ic": annual, "quintile_sessions": len(groups),
            "annualized_quintile_excess": (np.mean(groups, axis=0) * SESSIONS_PER_YEAR / HORIZON).tolist()
            if groups else None}


def evaluate(market, pool, features):
    opens = market.adjusted("open").mask(market.panel("is_suspended").eq(True))
    opens = opens.where(np.isfinite(opens) & opens.gt(0))
    ranks, counts, daily, correlations = {QUANT: [], FUND: []}, [], [], []
    for i, table in enumerate(sections(market, pool, features)):
        day = market.sessions[i]
        for name in ranks:
            ranks[name].append(ordered(table, name))
        eligible = table.loc[table["screened_in"], list(NAMES)]
        counts.append({"session": day, "base": len(table), "missing_5d": int(table["ret_5d"].isna().sum()),
                       "hot": int(table["hot"].sum()), "remaining": len(eligible),
                       "ep_known": int(eligible["EP_TTM"].notna().sum()),
                       **{name: len(tape[-1]) for name, tape in ranks.items()}})
        end = i + 1 + HORIZON
        if end >= len(market.sessions):
            continue
        forward = (opens.iloc[end] / opens.iloc[i + 1] - 1).replace([np.inf, -np.inf], np.nan)
        correlations.append(eligible.corr(method="spearman", min_periods=5).to_numpy())
        daily.append({"session": day, "label_start": market.sessions[i + 1], "label_end": market.sessions[end],
                      "scores": {k: observations(eligible[k], forward) for k in NAMES}})
    n = np.isfinite(correlations).sum(axis=0)
    total = np.nansum(correlations, axis=0)
    matrix = [[float(total[i, j] / v) if v else None for j, v in enumerate(row)] for i, row in enumerate(n)]
    return ranks, {"pool": pool, "label_sessions": HORIZON, "hac_lags": HORIZON - 1,
                   "summary": {k: summarize(daily, k) for k in NAMES}, "correlation_factors": NAMES,
                   "rank_correlation_sessions": n.tolist(), "mean_rank_correlation": matrix,
                   "screen": counts, "daily": daily}
