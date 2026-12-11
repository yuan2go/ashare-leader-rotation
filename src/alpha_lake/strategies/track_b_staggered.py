"""Track B: four fixed factors and five independently funded rotating cohorts."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..backtest.engine import Engine

FACTORS = ("REV_5D", "INTRADAY_OVERNIGHT_10D", "PV_CORR_20D", "LOW_IVOL_20D")
SLEEVES = tuple(f"Cohort {i}" for i in range(5))
SLOTS = 4
BUFFER_RANK = 40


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


def _rotate(engine, rotation):
    sleeve, targets = rotation.sleeve, rotation.targets
    held = engine.positions[sleeve]
    signal_id = f"B:{engine.sessions[rotation.signal_at]}:{sleeve}"
    for code in sorted(held.keys() - set(targets)):
        engine.exit(sleeve, code, signal_id)
    budget = engine.equity(sleeve) / SLOTS
    for code in targets:
        if len(held) == SLOTS:
            break
        if code not in held:
            engine.buy(sleeve, code, budget, signal_id)


def run(market, ranked, *, start=0, capital=450_000, scenario="primary",
        rotations=None, excluded=()):
    """Primary decides at close; stress consumes exactly those primary rotations."""
    if (scenario == "primary") != (rotations is None):
        raise ValueError("Stress requires the original primary signal tape")
    engine = Engine(market.sessions[start:], market.get_bar, capital=capital, sleeves=SLEEVES,
                    scenario=scenario, weight_cap=0.10)
    original = rotations is None
    tape = [] if original else list(rotations)
    queue = defaultdict(list)
    for intent in tape:
        queue[intent.signal_at + 1 + engine.cost.delay].append(intent)
    for offset, table in enumerate(ranked[start:]):
        engine.start(offset)
        for intent in queue.pop(offset, ()):
            _rotate(engine, intent)
        engine.close()
        if not original:
            continue
        sleeve = SLEEVES[offset % len(SLEEVES)]
        ranks = table["rank"].dropna().drop(index=list(excluded), errors="ignore")
        if excluded:
            ranks = pd.Series(np.arange(1, len(ranks) + 1), index=ranks.index)
        held = engine.positions[sleeve]
        other_codes = set().union(*(positions for name, positions in engine.positions.items() if name != sleeve))
        targets = [
            code for code in ranks.index if code in held and ranks[code] <= BUFFER_RANK
            and (sleeve, code) not in engine.pending_exits
        ]
        for code in ranks.index:
            if len(targets) == SLOTS:
                break
            if code not in targets and code not in other_codes and code not in held:
                targets.append(code)
        intent = Rotation(offset, sleeve, tuple(targets))
        tape.append(intent)
        queue[offset + 1].append(intent)
    return engine, tape


def factor_court(market, ranked, start=0):
    """Compare raw signals with next-open to following-open returns, within the run window."""
    opens = market.adjusted("open")
    future = opens.shift(-2) / opens.shift(-1) - 1
    rows = []
    for offset in range(start, len(ranked)):
        table = ranked[offset]
        realized = future.iloc[offset].reindex(table.index)
        for name in FACTORS:
            sample = pd.DataFrame({"factor": table[name], "forward": realized}).dropna()
            ic, means, counts = None, [None] * 5, [0] * 5
            if len(sample) >= 5:
                left, right = sample["factor"].rank(), sample["forward"].rank()
                if left.nunique() > 1 and right.nunique() > 1:
                    ic = float(left.corr(right))
                ordered = sample.sort_index().sort_values("factor", kind="stable")["forward"]
                for quintile, offsets in enumerate(np.array_split(np.arange(len(ordered)), 5)):
                    values = ordered.iloc[offsets]
                    means[quintile], counts[quintile] = float(values.mean()), len(values)
            rows.append({"session": market.sessions[offset], "factor": name, "eligible": len(table),
                         "realized": len(sample), "rank_ic": ic, "quintile_return": means,
                         "quintile_count": counts})
    return rows
