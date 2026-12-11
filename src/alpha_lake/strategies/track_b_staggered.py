"""Track B: four fixed factors and five independently funded rotating cohorts."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..backtest.engine import Engine
from ..backtest.protocol import SESSIONS_PER_YEAR

FACTORS = ("REV_5D", "INTRADAY_OVERNIGHT_10D", "PV_CORR_20D", "LOW_IVOL_20D")
SLEEVES = tuple(f"Cohort {i}" for i in range(5))
SLOTS = 4
BUFFER_RANK = 40
COMPOSITE = "EQUAL_WEIGHT"
LABEL_SESSIONS = 5


@dataclass(frozen=True)
class Rotation:
    signal_at: int
    sleeve: str
    targets: tuple[str, ...]


def _zscore(values):
    median = values.median()
    mad = (values - median).abs().median()
    clipped = values.clip(median - 3 * mad, median + 3 * mad)
    sigma = clipped.std(ddof=0)
    return (clipped - clipped.mean()) / sigma if sigma > 0 else clipped * 0.0


def rankings(market, universe, min_amount=30_000_000):
    if not np.isfinite(min_amount) or min_amount < 0:
        raise ValueError("Minimum turnover amount must be nonnegative")
    close = market.adjusted("close")
    raw_open = market.panel("open")
    # Layer 1 pre_close is the exchange previous-close reference in raw yuan.
    intraday_minus_overnight = (
        market.panel("close") / raw_open - raw_open / market.panel("pre_close")
    )
    features = (
        -close.pct_change(5, fill_method=None),
        intraday_minus_overnight.rolling(10, min_periods=10).mean(),
        -close.rolling(20, min_periods=20).corr(market.panel("turnover_rate_f")),
        -close.pct_change(fill_method=None).rolling(20, min_periods=20).std(ddof=0),
    )
    # Suspended shares have no traded amount. A wholly unknown bar stays missing.
    suspended = market.panel("is_suspended").eq(True)
    amount = market.panel("amount").mask(suspended, 0)
    eligible = (amount.rolling(20, min_periods=20).mean().ge(min_amount)
                & market.panel("is_st").eq(False) & ~suspended
                & market.panel("listed_120").eq(True))
    pool = market.pool(universe)
    for day, stamp in zip(market.sessions, market.index):
        members = list(pool.get(day, ()))
        codes = eligible.loc[stamp].reindex(members).fillna(False)
        codes = codes.index[codes.to_numpy(dtype=bool)]
        cross = pd.DataFrame({name: feat.loc[stamp, codes] for name, feat in zip(FACTORS, features)})
        cross = cross.replace([np.inf, -np.inf], np.nan)
        complete = cross.dropna()
        cross["score"] = complete.apply(_zscore).mean(axis=1) if len(complete) else pd.Series(dtype=float)
        # The pool codes were ordered lexicographically, which breaks score ties.
        cross = cross.sort_values("score", ascending=False, kind="stable")
        cross["rank"] = pd.Series(np.arange(1, len(complete) + 1), index=cross.index[:len(complete)])
        yield cross


def rotation_id(engine, rotation):
    return f"B:{engine.sessions[rotation.signal_at]}:{rotation.sleeve}"


def rotation_exits(engine, rotation):
    held = engine.positions[rotation.sleeve]
    for code in sorted(held.keys() - set(rotation.targets)):
        engine.exit(rotation.sleeve, code, rotation_id(engine, rotation))


def rotation_entries(engine, rotation, *, blocked=()):
    sleeve, targets = rotation.sleeve, rotation.targets
    held = engine.positions[sleeve]
    budget = engine.equity(sleeve) / SLOTS
    for code in targets:
        if len(held) == SLOTS:
            break
        if code not in held and code not in blocked:
            engine.buy(sleeve, code, budget, rotation_id(engine, rotation))


def select_rotation(engine, table, offset, excluded):
    sleeve = SLEEVES[offset % len(SLEEVES)]
    ranks = table["rank"].dropna().drop(index=list(excluded), errors="ignore")
    if excluded:
        ranks = pd.Series(np.arange(1, len(ranks) + 1), index=ranks.index)
    held = engine.positions[sleeve]
    other_codes = set().union(*(positions for name, positions in engine.positions.items() if name != sleeve))
    targets = [code for code in ranks.index if code in held and ranks[code] <= BUFFER_RANK
               and (sleeve, code) not in engine.pending_exits]
    for code in ranks.index:
        if len(targets) == SLOTS:
            break
        if code not in targets and code not in other_codes and code not in held:
            targets.append(code)
    return Rotation(offset, sleeve, tuple(targets))


def run(market, ranked, *, start=0, capital=450_000, scenario="primary",
        rotations=None, excluded=()):
    """Primary decides at close; stress consumes exactly those primary rotations."""
    if (scenario == "primary") != (rotations is None):
        raise ValueError("Stress requires the original primary signal tape")
    engine = Engine(market.sessions[start:], market.get_bar, capital=capital, sleeves=SLEEVES,
                    scenario=scenario, weight_cap=0.10, delist_dates=market.delist_dates)
    original = rotations is None
    tape = [] if original else list(rotations)
    queue = defaultdict(list)
    for intent in tape:
        queue[intent.signal_at + 1 + engine.cost.delay].append(intent)
    for offset, table in enumerate(ranked[start:]):
        engine.start(offset)
        for intent in queue.pop(offset, ()):
            rotation_exits(engine, intent)
            rotation_entries(engine, intent)
        engine.close()
        if original:
            intent = select_rotation(engine, table, offset, excluded)
            tape.append(intent)
            queue[offset + 1].append(intent)
    return engine, tape


def _ic_summary(rows):
    ic = np.array([np.nan if row["rank_ic"] is None else row["rank_ic"] for row in rows])
    known = np.isfinite(ic)
    n = int(known.sum())
    mean = float(ic[known].mean()) if n else None
    sigma = float(ic[known].std(ddof=1)) if n > 1 else None
    t_stat = None
    if sigma:
        # Missing dates stay in their original positions in the lag products.
        residuals = np.where(known, ic - mean, 0)
        lags = LABEL_SESSIONS - 1
        variance = residuals @ residuals
        for lag in range(1, lags + 1):
            variance += 2 * (1 - lag / (lags + 1)) * (residuals[lag:] @ residuals[:-lag])
        if variance > 0:
            t_stat = float(mean * n / np.sqrt(variance))
    daily_excess = [row["quintile_excess"] for row in rows if row["quintile_count"][0]]
    annual = (np.mean(daily_excess, axis=0) * SESSIONS_PER_YEAR / LABEL_SESSIONS).tolist() if daily_excess else None
    return {"ic_sessions": n, "mean_rank_ic": mean, "icir": mean / sigma if sigma else None,
            "hac_t": t_stat, "quintile_sessions": len(daily_excess), "annualized_quintile_excess": annual,
            "monotonic_steps": int((np.diff(annual) > 0).sum()) if annual is not None else None}


def factor_court(market, ranked, start=0):
    """Score close signals using five-session next-open to exit-open labels."""
    opens = market.adjusted("open").mask(market.panel("is_suspended").eq(True))
    opens = opens.where(np.isfinite(opens) & opens.gt(0))
    exit_offset = 1 + LABEL_SESSIONS
    future = (opens.shift(-exit_offset) / opens.shift(-1) - 1).replace([np.inf, -np.inf], np.nan)
    rows, correlations = [], []
    by_factor = {name: [] for name in (*FACTORS, COMPOSITE)}
    for offset in range(start, len(ranked) - exit_offset):
        table = ranked[offset]
        realized = future.iloc[offset].reindex(table.index)
        scores = table.loc[:, list(FACTORS)].copy()
        scores[COMPOSITE] = table["score"]
        correlations.append(scores.loc[:, list(FACTORS)].corr(method="spearman", min_periods=5).to_numpy())
        for name, daily in by_factor.items():
            sample = pd.DataFrame({"factor": scores[name], "forward": realized}).dropna()
            ic, means, excess, counts = None, [None] * 5, [None] * 5, [0] * 5
            if len(sample) >= 5 and sample["factor"].nunique() > 1:
                left, right = sample["factor"].rank(), sample["forward"].rank()
                if right.nunique() > 1:
                    ic = float(left.corr(right))
                ordered = sample.sort_index().sort_values("factor", kind="stable")["forward"]
                baseline = sample["forward"].mean()
                for quintile, offsets in enumerate(np.array_split(np.arange(len(ordered)), 5)):
                    values = ordered.iloc[offsets]
                    means[quintile], counts[quintile] = float(values.mean()), len(values)
                    excess[quintile] = float(values.mean() - baseline)
            row = {"session": market.sessions[offset], "label_start": market.sessions[offset + 1],
                   "label_end": market.sessions[offset + exit_offset], "factor": name,
                   "eligible": int(scores[name].notna().sum()), "realized": len(sample), "rank_ic": ic,
                   "quintile_return": means, "quintile_excess": excess, "quintile_count": counts}
            rows.append(row)
            daily.append(row)
    counts = np.isfinite(correlations).sum(axis=0) if correlations else np.zeros((len(FACTORS), len(FACTORS)), dtype=int)
    total = np.nansum(correlations, axis=0) if correlations else np.zeros_like(counts)
    matrix = [[float(total[i, j] / count) if count else None for j, count in enumerate(row)]
              for i, row in enumerate(counts)]
    return {"daily": rows, "summary": {name: _ic_summary(daily) for name, daily in by_factor.items()},
            "label_sessions": LABEL_SESSIONS, "hac_lags": LABEL_SESSIONS - 1,
            "correlation_factors": FACTORS, "mean_rank_correlation": matrix, "rank_correlation_sessions": counts.tolist()}
