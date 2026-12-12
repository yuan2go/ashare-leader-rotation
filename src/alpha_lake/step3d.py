"""Step 3D. Fixed IS matching and two-sided attribution of later disclosures."""

from collections import defaultdict
from decimal import Decimal as D
from hashlib import sha256
import math

import duckdb
import numpy as np
import pandas as pd

from .backtest import protocol as p
from .backtest.engine import money
from .catalog import open_snapshot_views
from .step3b import CASES, CHARGES, POOLS, ROOT, SNAPSHOT, SNAPSHOT_ID, flow, load_is, require, session_activity
from .step3b_attribution import BASELINE_FILES, cost_chain
from .step3c import checked_json, inputs, write_json
from .step3c_events import Basket, CALIPER, PEERS, STYLES, available, recent_exclusions, style_panels
from .step3c_report import audit_controls

REGISTRATION = "c3aa15e05a09f24ef422720a25a80f27d43c3065"
SPEC = "e54f07de4149d28be4d9b09cdc82add9cb868da171b2f09cd5bd6c855d4fdd83"
PRIOR = ROOT / "reports/step3c_is_validation"
PRIOR_SHA = "38bf2ad38e3693bfe906ca69e4c89c4e31de3a6f1615787d7e9d21d1143d98c2"
PRIOR_CHECKS = {
    "index_proxy": "5461f36066db2c86ebfffc48401391e7f8fc2b44cdbe4b7cb21a26feb446dee7",
    "rule_pool": "b8d2829f88a3c50b933ff25301c5aad2d6b64eb5b85d6329da8dbcb1135bb2cc",
}
FEATURES = (*STYLES, "size", "adv20")
MODELS = ("original", "expanded")


def verify_protocol():
    require(sha256((ROOT / "docs/step3d_preregistration.md").read_bytes()).hexdigest() == SPEC,
            "Unrecognized Step 3D protocol")
    require((p.BLOCK_SESSIONS, p.SESSIONS_PER_YEAR, PEERS, CALIPER) == (20, 242, 5, .10), "Rules changed")
    p.validate_resolution(4, 999)


def identity():
    return {"preregistration": REGISTRATION, "protocol_sha256": SPEC, "mode": "is-only",
            "snapshot_id": SNAPSHOT_ID, "step3a_files": BASELINE_FILES, "step3c_sha256": PRIOR_SHA,
            "market_http_requests": 0, "pit_industry_available": False}


def prior_report():
    report = checked_json(PRIOR / "report.json", PRIOR_SHA)
    require(report["mode"] == "is-only" and report["snapshot_id"] == SNAPSHOT_ID and
            report["sessions"] == 1703 and report["complete_is_coverage"], "Wrong Step 3C evidence")
    return report


def capitalization():
    config = {"threads": 2, "memory_limit": "768MB", "autoinstall_known_extensions": False,
              "autoload_known_extensions": False}
    with duckdb.connect(":memory:", config=config) as db:
        _, manifest = open_snapshot_views(SNAPSHOT, db, through=p.IS_END)
        require(manifest["snapshot_id"] == SNAPSHOT_ID, "Unexpected capitalization panel")
        df = db.sql("""
            SELECT trade_date, ts_code, total_mv FROM daily_basic
            JOIN trading_sessions USING (trade_date) WHERE in_snapshot_window AND total_mv > 0
        """).to_arrow_table().to_pandas(date_as_object=False, categories=["ts_code"])
    return df.pivot(index="trade_date", columns="ts_code", values="total_mv")


def panels(market, cap):
    suspended = market.panel("is_suspended").eq(True)
    size = cap.reindex(index=market.index, columns=market.codes).shift(1)
    adv = market.panel("amount").mask(suspended, 0.).rolling(20, min_periods=20).mean().shift(1)
    close = market.adjusted("close").mask(suspended)
    ret = close.where(np.isfinite(close) & close.gt(0)).pct_change(fill_method=None)
    return (*style_panels(market), size, adv.where(adv > 0)), ret


def ranks_at(features, members, i):
    result = {}
    for name, panel in zip(FEATURES, features, strict=True):
        values = panel.iloc[i].reindex(members)
        values = values.where(np.isfinite(values))
        n = values.count()
        result[name] = (values.rank(method="min") - 1) / (n-1) if n > 1 else values * np.nan
    return pd.DataFrame(result)


def residual_panel(returns, daily_members):
    moves = returns.to_numpy()
    common = np.full(len(moves), np.nan)
    for i, members in enumerate(daily_members):
        ids = returns.columns.get_indexer(members)
        subset = moves[i, ids[ids >= 0]]
        valid = subset[np.isfinite(subset)]
        if len(valid):
            common[i] = valid.mean()
    return moves - common[:, None]


def comovement(residual, i, left, right):
    window = residual[max(0, i-60):i]
    a, b = window[:, left], window[:, right]
    valid = np.isfinite(a) & np.isfinite(b)
    n = int(valid.sum())
    if n < 40:
        return None, n
    a, b = a[valid], b[valid]
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return None, n
    a, b = a - a.mean(), b - b.mean()
    return float(np.clip((a @ b) / math.sqrt((a @ a) * (b @ b)), -1., 1.)), n


def select(ranks, code, excluded, tradable, correlation):
    own = ranks.loc[code]
    if own.isna().any():
        return "missing_style", []
    delta = ranks - own
    eligible = delta.notna().all(axis=1) & delta[list(STYLES)].abs().le(CALIPER + 1e-14).all(axis=1)
    candidates = []
    for symbol, distance in (delta[eligible] ** 2).sum(axis=1).items():
        if symbol != code and symbol not in excluded and tradable(symbol):
            rho, _ = correlation(symbol)
            if rho is not None:
                candidates.append((distance + .04 * (1 - rho), symbol))
    if len(candidates) < PEERS:
        return "insufficient_peers", []
    return "matched", [s for _, s in sorted(candidates)[:PEERS]]


class RiskSet:
    def __init__(self, market, pool, features, ret):
        self.market = market
        self.days = [d.isoformat() for d in market.sessions]
        self.offset = {day: i for i, day in enumerate(self.days)}
        self.members = market.pool(pool)
        self.features = features
        self.residual = residual_panel(ret, (self.members[d] for d in market.sessions))
        self.columns = {c: i for i, c in enumerate(ret.columns)}
        self.clock = defaultdict(set)
        for e in market.events:
            if e["stage"] != "financial" or e["actual_disclosure_date"] is not None:
                self.clock[e["first_tradable_session"].isoformat()].add(e["ts_code"])
        self.cache = {}

    def match(self, event):
        i, j = (self.offset[event[k]] for k in ("reaction", "entry"))
        symbol = event["code"]
        sessions = self.market.sessions
        if i not in self.cache:
            self.cache[i] = ranks_at(self.features, self.members[sessions[i]], i)
        ranks = self.cache[i]
        excluded = recent_exclusions(self.clock, self.days, i, j)
        require(symbol in ranks.index, "Missing C2 pool member")
        day = sessions[j]

        def tradable(code):
            end = self.market.delist_dates.get(code)
            return (end is None or end > day) and available(self.market.get_bar(day, code))

        def correlation(code):
            return comovement(self.residual, i, self.columns[symbol], self.columns[code])

        def describe(code):
            return {k: float(x) if np.isfinite(x) else None for k, x in ranks.loc[code].items()}

        def peer(code):
            rho, n = correlation(code)
            return {"code": code, "rho": rho, "common_sessions": n, **describe(code)}

        own = describe(symbol)
        original = [peer(x["code"]) for x in event["peers"]]
        for saved, fresh in [(event, own), *zip(event["peers"], original, strict=True)]:
            require(all(saved[k] == fresh[k] for k in STYLES), "Step 3C style mismatch")
        require(all(tradable(c["code"]) for c in original), "Original control was not buyable")
        status, chosen = select(ranks, symbol, excluded, tradable, correlation)
        return {"styles": own, "original": {"status": event["status"], "peers": original},
                "expanded": {"status": status, "peers": [peer(c) for c in chosen]}}


def intervals(ledger, events, days):
    """Rebuild per-lot start amounts and actual net P&L, with cent-level ledger checks."""
    fills, settlements = session_activity(ledger)
    require(not settlements, "Unexpected C2 delisting")
    active, paths = {}, []
    prev = D(ledger["initial_capital"])
    for i, (day, row) in enumerate(zip(days, ledger["daily"], strict=True)):
        require(row["session"] == day, "Misaligned ledger")
        net = D(0)
        for f in fills[day]:
            code = f["code"]
            if f["side"] == "buy":
                k = len(paths)
                e = events[k]
                require(code not in active and f["signal_id"] == "C2:" + e["event_id"] and
                        code == e["code"] and day == e["entry"], "Entry differs from 3C")
                paths.append([])
                start = money(D(f["raw_open"]) * f["shares"])
                fee = sum(D(f[x]) for x in CHARGES)
                require(-flow(f) == start + fee, "Buy cash mismatch")
                active[code] = k, start, f["shares"], fee
            else:
                k, start, shares, charge = active.pop(code)
                require(day == events[k]["exit"] and shares == f["shares"] and not charge, "Exit mismatch")
                profit = flow(f) - start
                paths[k].append((i, start, profit))
                net += profit
        require(set(active) == {h["code"] for h in row["positions"]}, "Unreconciled positions")
        for pos in row["positions"]:
            code = pos["code"]
            k, start, shares, charge = active[code]
            require(pos["shares"] == shares, "Incorrect shares")
            end = D(pos["value"])
            profit = end - start - charge
            paths[k].append((i, start, profit))
            net += profit
            active[code] = k, end, shares, D(0)
        prev += net
        require(prev == D(row["equity"]), "Unreconciled event P&L")
    require(not active and len(paths) == len(events), "Unclosed or missing C2 lot")
    for path, e in zip(paths, events, strict=True):
        require(sum(r[1] for r in path) == D(e["exposure"]) and sum(r[2] for r in path) == D(e["net"]),
                "Lot differs from sealed attribution")
    return paths


def split_interval(before, after, affected):
    """Return the surviving start weight and the two contributions to basket return."""
    total = sum(before.values())
    require(total > 0 and before.keys() == after.keys(), "Invalid control marks")
    keep = sum(x for c, x in before.items() if c not in affected) / total
    pre = sum(after[c] - x for c, x in before.items() if c not in affected) / total
    post = sum(after[c] - x for c, x in before.items() if c in affected) / total
    return keep, pre, post


def trace(universe, model, path):
    peers = model["peers"]
    if not peers:
        return
    market = universe.market
    basket = Basket(market, market.sessions[path[0][0]], peers)
    affected = set()
    for h in peers:
        h.update(first_later=None, clean_amount=0., amount=0.)
    records = []
    for i, start, _ in path:
        stamp = universe.days[i]
        before = basket.last.copy()
        total = sum(before.values())
        ret = basket.advance(market.sessions[i], i == path[-1][0])
        for h in peers:
            code = h["code"]
            if code in universe.clock.get(stamp, ()) and code not in affected:
                require(i > path[0][0], "Entry included an ineligible control")
                affected.add(code)
                h["first_later"] = stamp
            amount = float(start) * before[code] / total
            h["amount"] += amount
            if code not in affected:
                h["clean_amount"] += amount
        weight, pre, post = split_interval(before, basket.last, affected)
        require(abs(pre + post - ret) < 1e-12, "Control return not additive")
        records.append([weight, float(start) * pre, float(start) * post])
    model.update(intervals=records, carried_marks=basket.carried_marks, blocked_exits=basket.blocked_exits)


def observe(universe, pairs, ledger, previous):
    days = universe.days
    events = pairs["events"]
    require(audit_controls(events, days, universe.clock) == previous["control_audit"], "Clock differs from 3C")
    paths = intervals(ledger, events, days)
    lots, reproduced = [], np.zeros(len(days))
    for e, path in zip(events, paths, strict=True):
        lot = {k: e[k] for k in ("code", "event_id", "entry", "exit", "stage", "reaction")}
        lot.update(universe.match(e))
        lot["actual"] = [[start, profit] for _, start, profit in path]
        for name in MODELS:
            trace(universe, lot[name], path)
        old = lot["original"]
        if old["peers"]:
            require(abs(sum(a + b for _, a, b in old["intervals"]) - e["control"]) < 1e-6 and
                    all(old[k] == e[k] for k in ("carried_marks", "blocked_exits")), "3C controls differ")
            for (i, _, profit), (_, pre, post) in zip(path, old["intervals"], strict=True):
                reproduced[i] += float(profit) - pre - post
        lots.append(lot)
    prior = [ledger["initial_capital"], *[row["equity"] for row in ledger["daily"][:-1]]]
    for i, (row, equity) in enumerate(zip(pairs["daily"], prior, strict=True)):
        require(row["session"] == days[i] and D(equity) == D(row["previous_equity"]) and
                abs(reproduced[i] / float(equity) - row["difference"]) < 1e-12, "3C daily difference mismatch")
    return {"lots": lots, "previous_equity": prior, "ending_equity": ledger["daily"][-1]["equity"]}


def extract(root):
    prior = prior_report()
    print("Verifying the pinned IS snapshot and reading capitalization", flush=True)
    cap = capitalization()
    market = load_is()
    print("Deriving lagged features for the two IS pools", flush=True)
    features, ret = panels(market, cap)
    del cap
    checks = {}
    for pool in POOLS:
        read, signed = inputs(pool, market.manifest)
        verification = checked_json(PRIOR / pool / "c2_verification.json", PRIOR_CHECKS[pool])
        universe = RiskSet(market, pool, features, ret)
        days = universe.days
        require(days == [r["session"] for r in read("benchmark_and_breadth")], "Signed calendar differs")
        for case in CASES:
            print(f"{pool} {case}: reproducing C2 ledger and matching controls", flush=True)
            path = f"{pool}_{case}.json"
            pairs = checked_json(PRIOR / pool / f"c2_{case}_pairs.json", verification[case]["sha256"])
            ledger = read(f"track_c2_{case}_ledger")
            cost_chain(ledger, days, signed["strategies"]["track_c2"][case])
            data = observe(universe, pairs, ledger, prior["pools"][pool]["c2"][case])
            checks[path] = write_json(root / path, data)
            print(f"Verified {len(data['lots'])} lots over {len(days)} IS sessions", flush=True)
        del universe
    write_json(root / "evidence.json", {**identity(), "days": days, "files": checks,
               "step3c_verification": PRIOR_CHECKS,
               "actual_columns": ["start_yuan", "net_yuan"],
               "interval_columns": ["clean_start_weight", "clean_control_yuan", "post_control_yuan"]})
