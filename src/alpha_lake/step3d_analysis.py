"""Paired IS decompositions. No changes to the precommitted trades or comparison family."""

from collections import Counter
from decimal import Decimal as D

import numpy as np

from .backtest import protocol as p
from .step3b import POOLS, require
from .step3b_attribution import STAGES
from .step3d import FEATURES, MODELS

YEARS = tuple(str(y) for y in range(2016, 2023))
TESTS = ("full", "other")
SEED = 173
PERMUTATIONS = 999
FAMILY_SIZE = 4


def special_days(days):
    return np.array([d[:4] in ("2020", "2021") for d in days])


def concentration(values, days):
    series = np.asarray(values, dtype=float)
    special = special_days(days)
    scale = p.SESSIONS_PER_YEAR / len(days)
    years = np.array([d[:4] for d in days])
    annual = {y: float(series[years == y].mean() * p.SESSIONS_PER_YEAR) for y in YEARS}
    return {"annual": annual, "positive_years": sum(x > 0 for x in annual.values()),
            "full": float(series.sum() * scale),
            "special": float(series[special].mean() * p.SESSIONS_PER_YEAR),
            "other": float(series[~special].mean() * p.SESSIONS_PER_YEAR),
            "special_contribution": float(series[special].sum() * scale),
            "other_contribution": float(series[~special].sum() * scale),
            "special_share": float(series[special].sum() / series.sum()) if series.sum() > 0 else None}


def weighted(values):
    valid = [(x, w) for x, w in values if x is not None and w > 0]
    total = sum(w for x, w in valid)
    return {"mean": sum(x*w for x, w in valid) / total if total else None,
            "mae": sum(abs(x)*w for x, w in valid) / total if total else None,
            "valid_amount": total, "missing": sum(x is None for x, w in values)}


def balance(lots, name, amount):
    rows = [(e["styles"], h) for e in lots for h in e[name]["peers"]]
    stats = {}
    for k in FEATURES:
        stats[k] = weighted([(a[k] - h[k] if a[k] is not None and h[k] is not None else None, h[amount])
                             for a, h in rows])
    stats["rho"] = weighted([(h["rho"], h[amount]) for a, h in rows])
    return stats


def quality(result):
    checks = {"count": result["coverage"] >= .90, "amount": result["amount_coverage"] >= .90,
              "retained": result["clean_fraction"] >= .50}
    for feature in FEATURES:
        stats = result["clean_styles"][feature]
        checks[feature + "_bias"] = stats["mean"] is not None and abs(stats["mean"]) <= .02
        checks[feature + "_mae"] = stats["mae"] is not None and stats["mae"] <= .10
    return checks


def key(lot):
    return tuple(lot[k] for k in ("code", "event_id", "reaction", "entry", "exit"))


def analyze_model(data, name, days, equity):
    offsets = {d: i for i, d in enumerate(days)}
    lots = data["lots"]
    n = len(days)
    scale = p.SESSIONS_PER_YEAR / n
    contributions = {}
    full, clean, post, actual = np.zeros((4, n))
    by_source = {k: np.zeros(n) for k in STAGES}
    daily_net = [D(0)] * n
    matched = 0
    amount = matched_amount = clean_amount = 0.
    missed = D(0)
    for lot in lots:
        start = offsets[lot["entry"]]
        stop = offsets[lot["exit"]] + 1
        model = lot[name]
        ident = key(lot)
        require(ident not in contributions and len(lot["actual"]) == stop - start, "Lot identity or duration mismatch")
        contributions[ident] = None
        for i, (value, net) in enumerate(lot["actual"], start):
            amount += float(value)
            daily_net[i] += D(net)
        if not model["peers"]:
            missed += sum(D(net) for _, net in lot["actual"])
            continue
        matched += 1
        event_total = control_total = 0.
        for i, ((value, net), (weight, pre, later)) in enumerate(zip(lot["actual"], model["intervals"], strict=True), start):
            require(0 <= weight <= 1, "Invalid surviving control weight")
            matched_amount += float(value)
            clean_amount += float(value) * weight
            base, profit = equity[i], float(net)
            event_total += profit * weight / base
            control_total += pre / base
            full[i] += (profit - pre - later) / base
            clean[i] += (profit * weight - pre) / base
            post[i] += (profit * (1-weight) - later) / base
            by_source[lot["stage"]][i] += (profit * weight - pre) / base
        contributions[ident] = (event_total * scale, control_total * scale)
    marks = [*data["previous_equity"], data["ending_equity"]]
    for i, net in enumerate(daily_net):
        require(D(marks[i+1]) - D(marks[i]) == net, "C2 equity discrepancy")
        actual[i] = float(net) / equity[i]
    peers = [h for e in lots for h in e[name]["peers"]]
    require(abs(sum(h["amount"] for h in peers) - matched_amount) < 1e-4 and
            abs(sum(h["clean_amount"] for h in peers) - clean_amount) < 1e-4, "Exposure not conserved")
    require(np.allclose(full, clean + post, atol=1e-13, rtol=0) and
            np.allclose(clean, sum(by_source.values()), atol=1e-13, rtol=0), "Daily split inconsistent")
    summary = {"buys": len(lots), "matched": matched, "coverage": matched/len(lots),
               "statuses": dict(Counter(e[name]["status"] for e in lots)), "unmatched_net_yuan": missed,
               "amount_coverage": matched_amount / amount, "matched_amount": matched_amount,
               "clean_amount": clean_amount, "clean_fraction": clean_amount / matched_amount if matched_amount else 0.,
               "legs": len(peers), "later": sum(h["first_later"] is not None for h in peers),
               "carried_marks": sum(e[name].get("carried_marks", 0) for e in lots),
               "blocked_exits": sum(e[name].get("blocked_exits", 0) for e in lots),
               "full_styles": balance(lots, name, "amount"), "clean_styles": balance(lots, name, "clean_amount"),
               "complete": concentration(full, days), "clean": concentration(clean, days),
               "post": concentration(post, days), "sources": {k: concentration(v, days) for k, v in by_source.items()}}
    combined = sum(x[0] - x[1] for x in contributions.values() if x is not None)
    require(abs(combined - summary["clean"]["full"]) < 1e-10, "Invalid contributions")
    return summary, contributions, {"complete": full, "clean": clean, "post": post}, actual


def bridge(left, right):
    """Exactly reconcile right minus left, with a separate group for support changes."""
    result = {}
    for name, own, other in (("left", left, right), ("right", right, left)):
        rows = {}
        groups = {"common": [], "other_unmatched": [], "exclusive": []}
        for ident, row in own.items():
            if row is not None:
                group = "exclusive" if ident not in other else ("other_unmatched" if other[ident] is None else "common")
                groups[group].append(row)
        for group, entries in groups.items():
            actual = sum(a for a, b in entries)
            control = sum(b for a, b in entries)
            rows[group] = {"n": len(entries), "event": actual, "control": control, "difference": actual - control}
        result[name] = rows
    result["changes"] = {g: result["right"][g]["difference"] - result["left"][g]["difference"]
                         for g in result["left"]}
    result["total"] = sum(result["changes"].values())
    return result


def analyze_case(data, days, reference):
    equity = np.array(data["previous_equity"], dtype=float)
    require(len(equity) == len(days) and equity[0] == 450000 and min(equity) > 0, "Invalid account")
    summary, records, daily = {}, {}, {}
    for model in MODELS:
        summary[model], records[model], daily[model], actual = analyze_model(data, model, days, equity)
    old, new = (summary[k] for k in MODELS)
    require(abs(old["complete"]["full"] - reference["annualized_difference"]) < 1e-12 and
            old["later"] == reference["control_audit"]["with_later_disclosures"] and
            old["matched"] == reference["matched"], "3C replication failed")
    summary["account"] = concentration(actual, days)
    summary["rematch"] = bridge(records["original"], records["expanded"])
    require(abs(summary["rematch"]["total"] - new["clean"]["full"] + old["clean"]["full"]) < 1e-12,
            "Unreconciled matching change")
    summary["quality_checks"] = quality(new)
    daily["account"] = actual
    return summary, records, daily


def evaluate(pools, series, days):
    require(set(series) == set(POOLS) and len(days) == 1703, "Incomplete family")
    offsets = np.arange(len(days))
    tests = {"full": offsets, "other": offsets[~special_days(days)]}
    raw = {}
    for pool in POOLS:
        require(len(series[pool]) == len(days), "Misaligned observations")
        for window, idx in tests.items():
            raw[pool, window] = p.block_permutation(series[pool][idx], idx, n_perm=PERMUTATIONS, seed=SEED)
    adjusted = p.holm(raw, FAMILY_SIZE)
    for pool in POOLS:
        primary = pools[pool]["primary"]
        checks = primary["quality_checks"]
        outcomes = {}
        for window, idx in tests.items():
            stat = primary["expanded"]["clean"][window]
            outcomes[window] = {"sessions": len(idx), "annualized": stat, "raw_p": raw[pool, window],
                                "holm_p": adjusted[pool, window],
                                "pass": stat > 0 and adjusted[pool, window] < .05}
        pools[pool]["tests"] = outcomes
        pools[pool]["pass"] = all(checks.values()) and all(x["pass"] for x in outcomes.values())
    return all(pools[pool]["pass"] for pool in POOLS)
