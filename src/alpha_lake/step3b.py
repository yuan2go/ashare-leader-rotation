"""Fixed-sample observations for Step 3B. No selection changes or order submission."""

from collections import defaultdict
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path

import duckdb
import numpy as np

from .backtest import protocol as p
from .backtest.engine import money, price
from .backtest.market import read_market
from .catalog import open_snapshot_views
from .strategies import track_b_staggered as b

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"
SNAPSHOT_ID = "c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c"
POOLS = ("index_proxy", "rule_pool")
CASES = ("primary", "stress")
CHARGES = ("commission", "transfer_fee", "stamp_tax", "slippage")
REPORT_SHA = {
    "index_proxy": "f82860f067c7ac5d380133181009ec9cba08c755cd3321104b7d1f80327181dd",
    "rule_pool": "8d1ff18fca37aff7929d4adf0de3ba03dea037f43f2325950f8a76cf251089c8",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def baseline(pool, manifest):
    require(pool in POOLS and manifest["snapshot_id"] == SNAPSHOT_ID, "Wrong IS input")
    directory = ROOT / "reports" / f"step3a_is_baseline_{pool}"
    hashes = {}

    def read(name):
        content = (directory / f"{name}.json").read_bytes()
        hashes[name] = sha256(content).hexdigest()
        return json.loads(content)

    report, lock = read("report"), read("is_lock")
    seal = lock.pop("seal")
    require(hashes["report"] == REPORT_SHA[pool] and p.digest(lock) == seal and
            lock == p.lock_payload(report["settings"], p.input_identity(manifest), hashes["report"]),
            "The Step 3A code, inputs or report differ from the pinned IS baseline")
    require(report["mode"] == "is-only" and report["snapshot_id"] == SNAPSHOT_ID and
            report["complete_is_coverage"] and report["market_http_requests"] == 0 and
            report["settings"]["universe"] == pool, "Not the sealed IS sample")
    return read, report, hashes


def session_activity(ledger):
    fills, settlements = defaultdict(list), defaultdict(list)
    for f in ledger["fills"]:
        fills[f["session"]].append(f)
    for item in ledger.get("delist_settlements", []):
        settlements[item["session"]].append(item)
    return fills, settlements


def flow(f):
    raw = D(f["gross"])
    return (raw + D(f["proxy_settlement"]) if f["side"] == "sell" else -raw) - sum(
        D(f[k]) for k in CHARGES[:3])


def opening_books(market, ledger):
    """Rebuild sleeve values immediately before and after opening trades from the archived ledger."""
    fills, settlements = session_activity(ledger)
    cash = dict.fromkeys(b.SLEEVES, D(ledger["initial_capital"]) / len(b.SLEEVES))
    positions = {}
    books = []
    for day, row in zip(market.sessions, ledger["daily"], strict=True):
        stamp = day.isoformat()
        require(stamp == row["session"], "B session mismatch")
        opening = defaultdict(dict)
        for item in settlements[stamp]:
            del positions[item["sleeve"], item["code"]]
            cash[item["sleeve"]] += D(item["cash_credit"])
            opening[item["sleeve"]][item["code"]] = D(item["cash_credit"])
        for (_, code), pos in positions.items():
            bar = market.get_bar(day, code)
            if bar and price(bar.open) and price(bar.adj_factor):
                pos["value"] = money(pos["shares"] * price(bar.open) * price(bar.adj_factor) / pos["factor"])
        pre = cash.copy()
        for (sleeve, code), pos in positions.items():
            pre[sleeve] += pos["value"]
            opening[sleeve][code] = pos["value"]
        costs = defaultdict(D)
        for f in fills[stamp]:
            sleeve, code = f["sleeve"], f["code"]
            key = sleeve, code
            bar = market.get_bar(day, code)
            require(bar and price(bar.open) == D(f["raw_open"]), "B open differs from fill")
            if f["side"] == "sell":
                pos = positions.pop(key)
                require(pos["value"] == money(price(bar.open)*f["shares"]) + D(f["proxy_settlement"]),
                        "B sale proxy mismatch")
            else:
                require(key not in positions, "Duplicate B position")
                positions[key] = {"shares": f["shares"], "factor": price(bar.adj_factor),
                                  "value": money(price(bar.open)*f["shares"])}
            cash[sleeve] += flow(f)
            costs[sleeve] += sum(D(f[k]) for k in CHARGES)
        post = {s: pre[s] - costs[s] for s in b.SLEEVES}
        marks = defaultdict(dict)
        for (sleeve, code), pos in positions.items():
            marks[sleeve][code] = pos["value"]
        for sleeve in b.SLEEVES:
            require(post[sleeve] == cash[sleeve] + sum(marks[sleeve].values()), "B post-trade NAV mismatch")
        books.append((pre, post, marks, costs, opening))
        require(sum(cash.values()) == D(row["cash"]) and len(positions) == len(row["positions"]), "B balance mismatch")
        for held in row["positions"]:
            pos = positions[held["sleeve"], held["code"]]
            require(pos["shares"] == held["shares"], "B quantity mismatch")
            pos["value"] = D(held["value"])
    return books


def holding_contributions(books, start, stop, sleeve, targets, labeled):
    """Each cohort has no new entries between rotations. A retry realizes the last pre-sale mark."""
    _, post, held, _, _ = books[start]
    pnl = dict.fromkeys(("legacy", "unlabeled", "labeled"), D(0))
    for code, opening in held[sleeve].items():
        category = "legacy" if code not in targets else "labeled" if code in labeled else "unlabeled"
        terminal = next(book[4][sleeve][code] for book in reversed(books[start+1:stop+1])
                        if code in book[4][sleeve])
        pnl[category] += terminal - opening
    interim = sum(book[3].get(sleeve, D(0)) for book in books[start+1:stop])
    require(sum(pnl.values()) == books[stop][0][sleeve] + interim - post[sleeve],
            "Gross holding P&L does not add up to the open-to-open change")
    return {key: float(value / post[sleeve]) for key, value in pnl.items()}


def rotation_window(books, i, intent, labels, ranks):
    start, stop = i + 1, i + 1 + b.LABEL_SESSIONS
    s, targets = intent["sleeve"], intent["targets"]
    nav, marks = books[start][1][s], books[start][2][s]
    known = {code: labels[code] for code in targets if np.isfinite(labels.get(code, np.nan))}
    funded = {code: ret for code, ret in known.items() if code in marks}
    parts = holding_contributions(books, start, stop, s, targets, funded)
    require(len(targets) == b.SLOTS and all(c in ranks for c in targets), "Unexpected B targets")
    return {
        "selected": float(np.mean(list(known.values()))) if known else None,
        "observed_slots": sum(known.values()) / b.SLOTS,
        "funded_slots": sum(funded.values()) / b.SLOTS,
        "funded_weighted": sum(ret * float(marks[c] / nav) for c, ret in funded.items()),
        "sleeve_gross": sum(parts.values()), **parts,
        "target_ranks": [int(ranks[c]) for c in targets],
        "missing_labels": b.SLOTS - len(known), "unfunded": len(set(targets) - marks.keys()),
        "legacy_positions": len(marks.keys() - set(targets)), "cash_weight": float(1 - sum(marks.values()) / nav),
    }


def b_samples(market, pool, report, read):
    court = [row for row in read("factor_court") if row["factor"] == b.COMPOSITE]
    signals = read("track_b_signals")
    ledger = read("track_b_primary_ledger")
    books = opening_books(market, ledger)
    opens = market.adjusted("open").mask(market.panel("is_suspended").eq(True))
    opens = opens.where(np.isfinite(opens) & opens.gt(0))
    samples = []
    for i, table in enumerate(b.rankings(market, pool, report["settings"]["min_amount"])):
        if i + 1 + b.LABEL_SESSIONS >= len(books):
            break
        intent, day = signals[i], court[i]
        require(intent["signal_session"] == market.sessions[i].isoformat() == day["session"] and
                intent["signal_at"] == i and intent["sleeve"] == b.SLEEVES[i % len(b.SLEEVES)] and
                day["label_start"] == market.sessions[i + 1].isoformat() and
                day["label_end"] == market.sessions[i + 1 + b.LABEL_SESSIONS].isoformat(), "Unaligned B labels")
        ranks = table["rank"].dropna()
        if ranks.empty:
            require(not intent["targets"] and day["realized"] == 0, "Missing ranking")
            continue
        future = opens.iloc[i + 1 + b.LABEL_SESSIONS] / opens.iloc[i + 1] - 1
        realized = future.reindex(ranks.index).dropna()
        # The court uses a stable score sort, with code breaking ties within each group.
        ordered = table.loc[realized.index, "score"].sort_index().sort_values(kind="stable").index
        groups = [float(arr.mean()) for arr in np.array_split(realized.loc[ordered].to_numpy(), 5)]
        require(len(realized) == day["realized"] and np.allclose(groups, day["quintile_return"], rtol=0, atol=1e-12),
                "Recomputed quintiles differ from Step 3A")
        lead = future.reindex(ranks.index[:b.SLOTS]).dropna()
        samples.append({"session": day["session"], "label_end": day["label_end"],
                        "universe": float(realized.mean()), "q5": groups[-1],
                        "top4": float(lead.mean()) if len(lead) else None,
                        "missing_top4": b.SLOTS - len(lead),
                        **rotation_window(books, i, intent, future, ranks)})
    summary = report["factor_court"]["summary"][b.COMPOSITE]
    require(len(samples) == summary["quintile_sessions"] and np.isclose(
        np.mean([r["q5"] - r["universe"] for r in samples]) * p.SESSIONS_PER_YEAR / b.LABEL_SESSIONS,
        summary["annualized_quintile_excess"][-1]), "Composite Q5 differs from signed report")
    return samples


def load_is():
    # This view is a superset of both symbol histories. Each score cross-section
    # still uses the correct point-in-time pool. Do not discover sibling catalogs.
    market = read_market(SNAPSHOT, through=p.IS_END, universe="rule_pool", include_events=True)
    require(market.manifest["snapshot_id"] == SNAPSHOT_ID and len(market.sessions) == 1703 and
            p.full_is_coverage(market.sessions, market.calendar) and
            all(p.IS_START <= d <= p.IS_END for d in market.sessions), "Incorrect IS scope")
    return market


def c2_samples(market, pool, read):
    """Resolve the exact archived revision and pre-entry, within-pool exposures."""
    signals = read("track_c2_signals")
    events = {f"{e['event_id']}:{e['revision_seq']}": e for e in market.events}
    requested = {(market.sessions[s["reaction"]], s["code"]) for s in signals}
    membership = ("""SELECT DISTINCT trade_date, con_code AS ts_code FROM pit_index_members
                     WHERE index_code IN ('000905.SH','000852.SH') AND membership_tier='monthly_lagged_proxy'"""
                  if pool == "index_proxy" else "SELECT trade_date, ts_code FROM v_rule_mid_small_universe")
    with duckdb.connect(":memory:", config={"threads": 2, "memory_limit": "1GB",
                                          "autoinstall_known_extensions": False,
                                          "autoload_known_extensions": False}) as db:
        _, manifest = open_snapshot_views(SNAPSHOT, db, through=p.IS_END)
        require(manifest["snapshot_id"] == SNAPSHOT_ID, "IS identity mismatch")
        db.execute("CREATE TEMP TABLE wanted(trade_date DATE, ts_code VARCHAR)")
        db.executemany("INSERT INTO wanted VALUES (?, ?)", sorted(requested))
        size = {(d, code): pct for d, code, pct in db.execute(f"""
            WITH ranks AS (
                SELECT trade_date, ts_code, percent_rank() OVER
                       (PARTITION BY trade_date ORDER BY total_mv) AS size_pct
                FROM ({membership}) JOIN daily_basic USING (trade_date, ts_code)
                WHERE total_mv > 0 AND trade_date IN (SELECT trade_date FROM wanted)
            )
            SELECT trade_date, ts_code, size_pct FROM ranks JOIN wanted USING (trade_date, ts_code)
        """).fetchall()}
    # All price/amount exposures exclude the event reaction session.
    close = market.adjusted("close")
    ret = close.pct_change(fill_method=None)
    adv = market.panel("amount").mask(market.panel("is_suspended").eq(True), 0)
    features = {"adv20": adv.rolling(20).mean().shift(), "vol20": ret.rolling(20).std().shift(),
                "momentum20": close.pct_change(20, fill_method=None).shift()}
    result = {}
    for s in signals:
        day, code, ident = market.sessions[s["reaction"]], s["code"], s["event_id"]
        e = events[ident]
        members = market.pool(pool)[day]
        require(ident not in result and e["ts_code"] == code and code in members and
                e["first_tradable_session"] == day and e["fiscal_period"].isoformat() == s["fiscal_period"] and
                day.isoformat() == s["reaction_session"] and s["entry"] == s["reaction"] + 1 and
                s["evidence_source"] == "orj_open_gap", "Incorrect C2 event source or clock")
        row = {"stage": e["stage"], "size": size.get((day, code)), "code": code, "entry": s["entry"],
               "reaction_session": s["reaction_session"], "gap": s["evidence"]}
        for name, panel in features.items():
            values = panel.iloc[s["reaction"]].reindex(members).dropna()
            row[name] = (float((values < values[code]).sum() / (len(values) - 1))
                         if code in values and len(values) > 1 else None)
        result[ident] = row
    return result


def extract():
    market = load_is()
    days = [d.isoformat() for d in market.sessions]
    for pool in POOLS:
        read, report, hashes = baseline(pool, market.manifest)
        print(f"{pool}: verified IS baseline, reconstructing 5D observations", flush=True)
        samples = b_samples(market, pool, report, read)
        print(f"{pool}: {len(samples)} rotations, resolving C2 event sources", flush=True)
        sources = c2_samples(market, pool, read)
        yield pool, {"pool": pool, "snapshot": SNAPSHOT_ID, "mode": "is-only",
                     "days": days, "market_http_requests": 0,
                     "input_sha256": hashes, "windows": samples, "signals": sources}
