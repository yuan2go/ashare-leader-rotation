"""IS-locked, monthly L3 migration test of value, low volatility and turnover."""

from bisect import bisect_right
from itertools import product
from types import SimpleNamespace

import numpy as np

from research.pit.pit_backtest_engine import statistics
from research.pit.pit_dataset import require
from research.v2.factors import value_scores_v2
from research.v2.frictions import adv_caps, verify_units
from research.v2.phase18b_csi800_factors import BIG, MarketFeatures18B, flow_veto, standardized
from research.v2.phase18b_csi800_study import (
    CAPITALS, IS, OOS, POOLS, W1, WINDOWS, blend, equal_weight, hit_rate,
    load_stock, market_for, paired, replay, selection_key, slice_book,
)
from research.v2.portfolio_blend import returns

FAMILIES = {"EP": "EP_v2", "VD": "ValueDiv_v2"}
CANDIDATES = tuple(f"{family}_LV_LT{suffix}" for family in FAMILIES for suffix in ("", "_VETO"))
SLOTS = (5, 8)
ALPHA_MAX = .05
BLEND_MAX = .15
CALMAR_MIN = .70
CORRELATION_MAX = .75
SHADOW = "POST_HOC_SHADOW_CANDIDATE"
STANDALONE = "STANDALONE_OBSERVER_ONLY"
ARCHIVE = "ARCHIVE_ONLY"


def valuation_at(panel, i, ids, family):
    pe = panel["pe_ttm"][i, ids]
    if family == "EP":
        # The signed routine's first component is independent of its second input.
        return value_scores_v2(pe, np.zeros_like(pe))[0]
    require(family == "VD", "估值因子族未预注册")
    return value_scores_v2(pe, panel["dv_ttm"][i, ids])[2]


def family_orders(panel, i, ids, raw, family, veto):
    scores = (standardized(valuation_at(panel, i, ids, family))
              + standardized(raw["IVOL_60D"]) + standardized(raw["LOW_TURN_20D"])) / 3
    valid = np.flatnonzero(np.isfinite(scores))
    rank = tuple(map(int, ids[valid[np.argsort(-scores[valid], kind="stable")]]))
    name = f"{family}_LV_LT"
    return {name: (rank, frozenset()), f"{name}_VETO": (rank, veto)}


def signal_orders(tape, mask, features, monthly):
    orders = {}
    for i in monthly:
        ids = np.flatnonzero(mask[i] & tape.opened[i])
        values = features.at(i, ids)
        veto = flow_veto(ids, values[BIG])
        orders[i] = {name: order for family in FAMILIES for name, order in
                     family_orders(tape.panel, i, ids, values, family, veto).items()}
    return orders


def train(markets, orders):
    selected, records = {}, []
    for pool, market in markets.items():
        trials = []
        for slots, rule in product(SLOTS, CANDIDATES):
            result = replay(market, IS, CAPITALS[0], slots, orders[pool], rule)
            stats = statistics(result, market.days)
            row = dict(pool=pool, rule=rule, slots=slots, retain=slots + 3, **stats)
            trials.append(row)
            records.append(row)
        selected[pool] = {}
        for role in ("primary", *FAMILIES):
            choices = [row for row in trials if role == "primary" or row["rule"].startswith(f"{role}_")]
            best = max(choices, key=selection_key)
            require(best["calmar"] is not None, f"{pool} {role} IS 缺有效 L3 结果")
            selected[pool][role] = {key: best[key] for key in ("rule", "slots", "retain", "calmar", "sharpe")}
    return selected, records


def selection_roles(selections):
    configs = {}
    for role, row in selections.items():
        key = row["rule"], row["slots"]
        configs.setdefault(key, []).append(role)
    return configs


def signed_entries(book):
    require(len(book["holdings"]) == len(book["nav"]), "签发 E4M 持仓与净值轴不符")
    entries, previous = [], set()
    for i, held in enumerate(book["holdings"], book["first"]):
        current = set(held)
        entries.extend((i, c) for c in sorted(current - previous))
        previous = current
    return dict(book, entries=entries)


def held_symbols(legs, i):
    return {tape.codes[c] for tape, book in legs for c in book["holdings"][i - book["first"]]}


def stock_overlap(part, legs, reference):
    values = []
    for i in range(part["first"], part["end"]):
        actual = held_symbols(legs, i)
        baseline = held_symbols((reference,), i)
        if union := actual | baseline:
            values.append(len(actual & baseline) / len(union))
    return dict(holding_overlap_e4m_pct=100 * float(np.mean(values)) if values else None,
                holding_overlap_sessions=len(values))


def summarize(tag, source, days, reference, legs, labels):
    rows = []
    for window, span in WINDOWS.items():
        part = slice_book(source, days, span)
        base = slice_book(reference[1], days, span)
        x, y = returns(part), returns(base)
        corr = float(np.corrcoef(x, y)[0, 1]) if len(x) > 1 and np.ptp(x) and np.ptp(y) else None
        outcomes, alpha, n = [], [], 0
        for tape, book in legs:
            sample = slice_book(book, days, span)
            wins, excess = hit_rate(tape, sample, labels)
            outcomes.extend(wins)
            alpha.extend(excess)
            n += len(sample["entries"])
        rows.append(dict(tag, window=window, **statistics(part, days),
                         correlation_e4m=corr, **stock_overlap(part, legs, reference),
                         stock_hit_20d_pct=100 * float(np.mean(outcomes)) if outcomes else None,
                         stock_hit_20d_vs_csi300_pct=100 * float(np.mean(alpha)) if alpha else None,
                         stock_hit_20d_labelled=len(outcomes), stock_entries=n))
    return rows


def adjudicate(calmar, corr, alpha, blend_result):
    def passes(result, threshold):
        return bool(result["delta"] is not None and result["delta"] > 0
                    and result["p_upper"] is not None and result["p_upper"] <= threshold)

    gates = dict(calmar=bool(calmar is not None and calmar >= CALMAR_MIN),
                 e4m_correlation=bool(corr is not None and corr < CORRELATION_MAX),
                 equal_weight_alpha=passes(alpha, ALPHA_MAX),
                 four_pillar_improvement=passes(blend_result, BLEND_MAX))
    independent = all(gates[k] for k in ("calmar", "e4m_correlation", "equal_weight_alpha"))
    return (SHADOW if independent and gates["four_pillar_improvement"]
            else STANDALONE if independent else ARCHIVE), gates


def evaluate(stock, signed, markets, masks, orders, selections, reference):
    days = stock.days
    summary, comparisons, judgments = [], [], []
    labels, reference_cache = {}, {}

    def ref(key, capital):
        if (key, capital) not in reference_cache:
            book = reference(key, capital)
            reference_cache[key, capital] = signed_entries(book) if key == "E4M" else book
        return reference_cache[key, capital]

    for capital in CAPITALS:
        e4m, e60 = ref("E4M", capital), ref("E4M", capital * 60 // 100)
        ballast = ref("GLOBAL_BALLAST", capital * 40 // 100)
        tri = blend((e60, ballast), (.60, .40), capital, days)
        comparison = signed, e4m

        def collect(key, source, legs, pool="SIGNED", rule="", slots=None, roles=()):
            tag = dict(key=key, pool=pool, capital=capital, rule=rule, slots=slots, roles="|".join(roles))
            rows = summarize(tag, source, days, comparison, legs, labels)
            summary.extend(rows)
            return next(row for row in rows if row["window"] == "OOS")

        collect("E4M", e4m, (comparison,))
        collect("THREE_PILLAR_60_40", tri, ((signed, e60),))
        for pool, market in markets.items():
            ew = equal_weight(stock, masks[pool], capital, track_holdings=True)
            ew_key = f"{pool}_EW"
            collect(ew_key, ew, ((stock, ew),), pool)
            locked = selection_roles(selections[pool])
            primary_slots = selections[pool]["primary"]["slots"]
            configurations = dict.fromkeys([(rule, primary_slots) for rule in CANDIDATES] + list(locked))
            for rule, slots in configurations:
                roles = locked.get((rule, slots), ())
                qf = replay(market, W1, capital, slots, orders[pool], rule, track_holdings=True)
                oos = collect(rule, qf, ((stock, qf),), pool, rule, slots, roles)
                if not roles:
                    continue
                half, quarter = capital // 2, capital // 4
                h = replay(market, W1, half, slots, orders[pool], rule, track_holdings=True)
                q = replay(market, W1, quarter, slots, orders[pool], rule, track_holdings=True)
                e50, e35 = ref("E4M", half), ref("E4M", capital * 35 // 100)
                dual = blend((e50, h), (.50, .50), capital, days)
                quad = blend((e35, q, ballast), (.35, .25, .40), capital, days)
                collect("DUAL_EQUITY_50_50", dual, ((signed, e50), (stock, h)), pool, rule, slots, roles)
                collect("FOUR_PILLAR_35_25_40", quad, ((signed, e35), (stock, q)), pool, rule, slots, roles)
                alpha, _ = paired(slice_book(qf, days, OOS), slice_book(ew, days, OOS), days, "cagr_pp")
                improvement, _ = paired(slice_book(quad, days, OOS), slice_book(tri, days, OOS), days, "calmar")
                key = dict(pool=pool, capital=capital, rule=rule, slots=slots, roles="|".join(roles))
                comparisons.extend((dict(key, baseline=ew_key, **alpha),
                                    dict(key, baseline="THREE_PILLAR_60_40", **improvement)))
                verdict, gates = adjudicate(oos["calmar"], oos["correlation_e4m"], alpha, improvement)
                judgments.append(dict(key, calmar=oos["calmar"], correlation_e4m=oos["correlation_e4m"],
                                      alpha=alpha, blend=improvement, checks=gates, verdict=verdict))
    primary = [row["verdict"] for row in judgments if "primary" in row["roles"].split("|")]
    require(len(primary) == len(POOLS) * len(CAPITALS), "主候选裁决覆盖不齐")
    verdict = SHADOW if all(v == SHADOW for v in primary) else STANDALONE if ARCHIVE not in primary else ARCHIVE
    return dict(summary=summary, paired=comparisons, judgments=judgments, verdict=verdict)


def run(root, dest, manifest, write_lock):
    from research.v2.phase14_study import Study
    from research.v2.phase15_three_pillar_observer import MACRO

    stock, financial, flow, calendars = load_stock(root, dest, manifest)
    del financial
    masks = {pool: stock.panel[key] for pool, key in POOLS.items()}
    monthly = calendars["monthly"]
    caps = adv_caps(stock.panel)
    units = verify_units(stock.panel)
    markets = {pool: market_for(stock, member, caps, set(monthly)) for pool, member in masks.items()}
    cut = bisect_right(stock.days, IS[1])
    past = tuple(i for i in monthly if i + 1 < cut)
    prefix = SimpleNamespace(codes=stock.codes, opened=stock.opened[:cut], index_close=stock.index_close[:cut],
                             panel={k: stock.panel[k][:cut] for k in ("adj_factor", "close", "pre_close",
                                    "amount", "pe_ttm", "dv_ttm", "turnover_rate_f")})
    train_features = MarketFeatures18B(prefix, {k: value[:cut] for k, value in flow.items() if value.ndim == 2})
    choices, trials = train(markets, {pool: signal_orders(prefix, mask, train_features, past)
                                      for pool, mask in masks.items()})
    write_lock(choices, trials)
    del train_features

    features = MarketFeatures18B(stock, flow)
    orders = {pool: signal_orders(stock, mask, features, monthly) for pool, mask in masks.items()}
    del features, flow
    comparison = Study()
    require(comparison.days == stock.days, "三柱与 PIT 日历不符")
    signed = comparison.base.stock
    signed.index_open = stock.index_open

    def reference(key, capital):
        return comparison.book(MACRO if key == "GLOBAL_BALLAST" else key, W1, capital, 3)

    return evaluate(stock, signed, markets, masks, orders, choices, reference) | dict(
        stock_units=units, reference_coverage=comparison.coverage)
