"""R95. Fixed event replay and decision-time snapshots, no order logic."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "R94"
sys.path.insert(0, str(PREV))
import data94
from data84 import RICH
from data94 import CAL, END, MY, SPLIT, pairs, prev, save, sha, verify

base = prev.base
ALL, EXT, LAYERS, START = base.ALL, base.EXT, base.LAYERS, base.START
ARMS = ("FreeB", "FreeZ", "OffsetB", "OffsetZ")
CONTRASTS = (("FreeB", "FreeZ"), ("OffsetB", "OffsetZ"))
CLOCKS = ("U0", "U3", "U5", "D0", "D3", "DS")
MILESTONES = ("P5", "P10", "P15")
TASKS = {
    k: (
        "First",
        *MILESTONES,
        *(("H", "L") if k[0] == "U" else ()),
        *(("R", "D") if k == "U0" else ("S", "Late") if k == "D0" else ()),
    )
    for k in CLOCKS
}
HORIZON = {"R": 5, "D": 5, "S": 5, "H": 10, "L": 10}
CTRL = base.VOL + prev.CONTROL + ["days", "gap_peak", "gap_anchor"]
EXTRA = prev.EXTRA + [
    "lift",
    "old_gap",
    "motion",
    "sync",
    "solo",
    "change",
    "best",
    "worst",
    "back",
    "holding",
]
assert sum(map(len, TASKS.values())) == 34


def anchors(c, o, t, b, end, is_u):
    """Generate decision times as the tape advances. Do not require a mature label."""
    line = min(c[b - 5 : b])
    peak = max(c[t:b]) if is_u else max(c[t : b + 1])
    sig = np.diff(np.log(c[b - 20 : b + 1])).std()
    clocks = {}
    if is_u:
        assert c[b] < line
        for k in (0, 3, 5):
            if b + k < end:
                clocks["U" + str(k)] = b + k
        for j in range(b + 1, min(end, b + 4)):
            if c[j] >= line:
                clocks["reclaim"] = j
                break
        if b + 5 < end and "reclaim" in clocks and c[b + 5] >= line:
            clocks["confirmed"] = b + 5
        normal = True
    else:
        assert b == t + 5
        normal = (
            max(c[t + 1 : b + 1]) / o[t + 1] < 1.05
            and abs(np.log(c[b] / o[t + 1])) <= sig
        )
        clocks["D0"] = b
        for j in range(b + 1, min(end, b + 6)):
            if c[j] < min(c[j - 5 : j]):
                break
            if j == b + 3:
                clocks["D3"] = j
            if c[j] > peak and "DS" not in clocks:
                clocks["DS"] = j
    return clocks, normal, peak, line, sig


def future(c, o, i, b, end, is_u, clocks, peak, line, sig):
    """Only labels and diagnostic accounting. All outcomes have explicit maturity."""
    y = {
        "H": np.nan,
        "L": np.nan,
        "R": np.nan,
        "D": np.nan,
        "S": np.nan,
        "Late": np.nan,
    }
    for n in (5, 10, 20):
        y[f"ready{n}"] = i[b + n] if b + n < end else np.nan
    if b + 5 < end:
        if is_u:
            outcome = data94.trigger(c, b, end)["outcome"]
            y.update(R=int(outcome == "recovered"), D=int(outcome == "damaged"))
            assert y["R"] == int("confirmed" in clocks)
        else:
            y["S"] = int("DS" in clocks)
    if is_u and b + 10 < end:
        later = c[b + 6 : b + 11]
        y["H"] = int(max(later) > peak and c[b + 10] >= line)
        y["L"] = int(
            np.log(c[b] / min(later)) >= 1.5 * sig and c[b + 10] < min(c[b], line)
        )
        assert y["H"] + y["L"] <= 1
    limit = b + 21
    if not is_u and b + 20 < end:
        limit = next(
            (j for j in range(b + 1, b + 21) if c[j] < min(c[j - 5 : j])), b + 21
        )
        y["Late"] = data94.path(c, o, i, b - 5, b, end, sig)["Late"]
    return y, limit


def room(c, o, j, limit):
    if j + 1 >= limit:
        return 0.0
    return max(0.0, np.log(max(c[j + 1 : limit]) / o[j + 1]))


def costs(c, o, b, limit, clocks, kind):
    """Space lost on the common deadline, separating missed paths from price drift."""
    initial = room(c, o, b, limit)
    waits = ("U3", "U5", "reclaim", "confirmed") if kind == "U" else ("D3", "DS")
    for name in waits:
        j = clocks.get(name)
        yield {
            "wait": name,
            "seen": j is not None,
            "days": np.nan if j is None else j - b,
            "initial": initial,
            "before": initial if j is None else room(c, o, b, min(limit, j + 1)),
            "after": np.nan if j is None else room(c, o, j, limit),
            "drift": np.nan if j is None else o[j + 1] / o[b + 1] - 1,
        }


def prefix(c, o, logs, log_op, t, b, j, is_u, peak, line, sig):
    """Prices up to j only. Anchor conditions already known at j."""
    f = base.factors(c, o, j, j - t)
    if not f or not sig > 0:
        return {}
    v = f["s20"]
    g = prev.geometry(logs, log_op, j, j - t, v)
    old = min(c[b - 6 : b - 1])
    x = c[b : j + 1]
    back = max(x) >= line if is_u else max(x) > peak
    holding = c[j] >= line if is_u else c[j] > peak
    return {
        **{name: f[name] for name in base.VOL},
        **g,
        "days": np.log1p(j - t),
        "gap_peak": np.log(c[j] / peak) / v,
        "gap_anchor": np.log(c[j] / line) / v,
        "lift": np.log(line / old) / sig,
        "old_gap": np.log(c[b] / old) / sig,
        "motion": np.log(c[b] / c[b - 1]) / sig,
        "change": np.log(c[j] / c[b]) / v,
        "best": np.log(max(x) / c[b]) / v,
        "worst": np.log(min(x) / c[b]) / v,
        "back": int(back),
        "holding": int(holding),
    }


def inputs(ev, r91, old, src, sector):
    doc = HERE / "protocol.md"
    assert (
        sha(doc) == "55e2ab98aea8042039a5b15125552370998276efd5017ab4550d0f2922b91fc1"
    )
    audit = PREV / "report/audit.json"
    prior = json.loads(audit.read_bytes())
    verify(old, "eval")
    for k, v in prior["private"].items():
        assert sha(old / k) == v
    for k, v in prior["tables"].items():
        assert sha(PREV / "report" / (k + ".csv")) == v
    ids = {
        f.name: sha(f)
        for f in [
            audit,
            PREV / "report/fixed745.csv",
            PREV / "report/late.csv",
            old / "events.parquet",
            old / "cases.csv",
            HERE.parent / "R88/report/pairs.csv",
        ]
    }
    assert all(v in doc.read_text("utf8") for v in ids.values())
    panels, sw, fixed, upstream = prev.inputs(ev, r91, src, sector)
    assert upstream == prior["inputs"]["upstream"]
    # Preserve the original unadjusted comparisons at exchange price limits.
    bars = pd.read_parquet(src / "bars.parquet", filters=[("is_suspended", "=", False)])
    bars["blocked"] = ~(
        bars.is_st.eq(False)
        & bars.is_suspended_at_open.eq(False)
        & (bars.open < bars.up_limit)
        & (bars.open > bars.down_limit)
    )
    bars["can_sell"] = bars.is_suspended_at_open.eq(False) & (
        bars.open > bars.down_limit
    )
    for code, g in bars.groupby("code"):
        assert np.array_equal(panels[code].i, g.i)
        panels[code] = panels[code].assign(
            blocked=g.blocked.to_numpy(), can_sell=g.can_sell.to_numpy()
        )
    return panels, sw, fixed, {"protocol": sha(doc), "ids": ids, "upstream": upstream}


def build(ev, r91, old, src, sector, dest):
    panels, sw, fixed, info = inputs(ev, r91, old, src, sector)
    sectors = pd.read_parquet(
        ev / "R62/v3/REVISED_PROXY.parquet", columns=["i", "sector"]
    )
    forbidden = sectors.dropna().groupby("i").sector.agg(set).to_dict()
    prior = pd.read_parquet(old / "events.parquet")
    prior = prior[prior.k == 5].set_index(["code", "watch"])
    cases = pairs().reset_index(drop=True)
    codes = {(r.code, r.watch): j + 1 for j, r in cases.iterrows()}
    part = pd.read_csv(old / "cases.csv").set_index("case")
    records = []
    waits = []
    checked = []
    matched = []
    for num, (code, raw) in enumerate(panels.items()):
        outside = code not in fixed.columns
        g = raw[raw.i.between(0, END - 1)].reset_index(drop=True)
        c, o, i = [g[k].to_numpy() for k in ("close", "open", "i")]
        lc, lo = np.log(c), np.log(o)
        assert np.array_equal(CAL[i], g.dt) and (np.diff(i) > 0).all()
        cohort = g.cohort.iat[0] if outside else "ORIG"
        peers = {"sw_": sw[code].to_numpy()}
        if not outside:
            peers["fx_"] = fixed[code].to_numpy()
        dev, split, end = i.searchsorted([START, SPLIT, END])
        daily = {} if outside else g[RICH].to_dict("index")
        for start, stop in [(0, dev), (dev, split), (split, end)]:
            if outside and start == 0 and stop == dev:
                continue
            for trade in base.baseline(g, start, stop, outside or start == split):
                if trade["entry"] is None:
                    continue
                t, u = trade["t"], trade["u"]
                watch = CAL[i[t]]
                case = codes.get((code, watch), 0)
                if (
                    not outside
                    and code != MY
                    and start == split
                    and trade["exit"] is not None
                ):
                    assert case and u is not None
                    ref = cases.iloc[case - 1]
                    assert (
                        ref.entry == CAL[i[t + 1]] and ref.exit == CAL[i[trade["exit"]]]
                    )
                    assert (
                        u - t == part.loc[case, "offset"]
                        and ref.held == part.loc[case, "held"]
                    )
                    checked.append(case)
                for kind, b in (("U", u), ("D", t + 5)):
                    is_u = kind == "U"
                    if (
                        b is None
                        or b >= stop
                        or (not is_u and u is not None and u <= b)
                    ):
                        continue
                    clocks, ordinary, peak, line, sig = anchors(c, o, t, b, stop, is_u)
                    y, limit = future(c, o, i, b, stop, is_u, clocks, peak, line, sig)
                    key = {
                        "code": code,
                        "watch": watch,
                        "watch_i": i[t],
                        "cohort": cohort,
                        "case": case,
                        "kind": kind,
                        "anchor": i[b],
                        "ordinary": ordinary,
                    }
                    if is_u and case:
                        row = part.loc[case]
                        assert (
                            row.moving == int(c[b] >= min(c[b - 6 : b - 1]))
                            and row.outcome == data94.trigger(c, b, stop)["outcome"]
                        )
                    if not is_u and i[b] >= START:
                        oldrow = prior.loc[(code, watch)]
                        matched.append((code, watch))
                        assert oldrow.i == i[b] and oldrow.ordinary == ordinary
                        if b + 20 < stop:
                            assert (
                                oldrow.Late == y["Late"]
                                and abs(oldrow.before20 - room(c, o, b, limit)) < 1e-10
                            )
                    if i[b] >= SPLIT and b + 20 < stop and ordinary:
                        for cost in costs(c, o, b, limit, clocks, kind):
                            waits.append({**key, **cost})
                    for label, j in clocks.items():
                        if label not in CLOCKS:
                            continue

                        def status(q, g=g, i=i, outside=outside):
                            if not outside:
                                return True
                            group = g.l1_code.iat[q]
                            return (
                                pd.notna(group)
                                and pd.notna(g.is_st.iat[q])
                                and not g.is_st.iat[q]
                                and pd.notna(g.is_suspended_at_open.iat[q])
                                and i[q] in forbidden
                                and group not in forbidden[i[q]]
                            )

                        eligible = status(b) and status(j)
                        meta = {
                            "clock": label,
                            "dt": CAL[i[j]],
                            "i": i[j],
                            "serial": t,
                            "lag": j - b,
                            "eligible": eligible,
                            "sector": g.l1_code.iat[j] if outside else None,
                            "moving": int(c[b] >= min(c[b - 6 : b - 1])),
                            "reclaimed": int("reclaim" in clocks),
                            "confirmed": int("confirmed" in clocks),
                            "started": int("DS" in clocks),
                            "survived": int("D3" in clocks),
                        }
                        f = prefix(c, o, lc, lo, t, b, j, is_u, peak, line, sig)
                        if f:
                            for name, p in peers.items():
                                rel = prev.relative(
                                    lc, i, j, min(5, j - t), f["s20"], p
                                )
                                f.update(
                                    {
                                        name + k: v
                                        for k, v in zip(
                                            prev.BLOCKS["Relative"], rel, strict=True
                                        )
                                    }
                                )
                                f[name + "sync"] = (
                                    p[i[b]] / sig if i[b] - i[b - 1] == 1 else np.nan
                                )
                                f[name + "solo"] = f["motion"] - f[name + "sync"]
                        if not outside:
                            f.update(daily[j])
                        space = room(c, o, j, limit) if b + 20 < stop else np.nan
                        outcome = {"space": space}
                        for k, threshold in [
                            ("First", 3 * f.get("s20", np.nan)),
                            *((f"P{a}", np.log1p(a / 100)) for a in [5, 10, 15]),
                        ]:
                            outcome[k] = (
                                int(space >= threshold)
                                if np.isfinite(space + threshold)
                                else np.nan
                            )
                        records.append({**key, **meta, **f, **y, **outcome})
        if num % 50 == 0:
            print("series", num, len(records), flush=True)
    assert sorted(checked) == list(range(1, 746))
    assert set(matched) == set(prior[prior.i >= START].index)
    df = pd.DataFrame(records)
    assert (
        not df.duplicated(["code", "watch", "clock"]).any()
        and not df.duplicated(["code", "i", "clock"]).any()
    )
    z = df[df.case.gt(0) & df.clock.eq("D0") & df.ordinary & df.space.notna()]
    assert (
        len(z) == 170 and z.Late.sum() == 8 and z.P10.sum() == 16 and z.P15.sum() == 11
    )
    assert (cases.held.to_numpy()[z.case - 1] >= 21).sum() == 14
    assert len(df[df.case.gt(0) & df.clock.eq("U0")]) == 745
    dest.mkdir(parents=True, exist_ok=False)
    df.to_parquet(dest / "events.parquet", index=False)
    pd.DataFrame(waits).to_parquet(dest / "waits.parquet", index=False)
    save(
        dest / "inputs.json",
        dict(
            **info,
            events=sha(dest / "events.parquet"),
            waits=sha(dest / "waits.parquet"),
            matched=len(matched),
            rows=len(df),
        ),
    )
    print("checked 745, 170 and", len(matched), "D5 rows", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))
