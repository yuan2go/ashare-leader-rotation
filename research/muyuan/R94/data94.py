"""R94 locked sources, stop mechanisms, delayed targets and complete 745-case audit."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "R93"
sys.path.insert(0, str(OLD))
from data93 import CAL, END, MY, SPLIT, pairs, prev, save, sha, verify
from score83 import table

TASKS = ("Long", "First", "Break3", "Tech", "Damage", "Late")
MODES = ("Raw", "Offset", "Mono", "Free")
ARMS = tuple(m + b for b in ("B", "Z") for m in MODES)
CONTRASTS = tuple((m + "B", m + "Z") for m in MODES) + tuple(
    ("FreeZ", m + "Z") for m in MODES[:-1]
)


def inputs(ev, r91, old, ext, sector):
    protocol = HERE / "protocol.md"
    assert (
        sha(protocol)
        == "aaa8a9c6c91b5da156e6ea3d58aa0792394e84f96b23e34f67a391606e8cc048"
    )
    doc = protocol.read_text("utf8")
    audit = OLD / "report/audit.json"
    info = json.loads(audit.read_bytes())
    identities = {
        p.name: sha(p)
        for p in [
            audit,
            old / "dev.parquet",
            old / "eval.parquet",
            old / "events.parquet",
            OLD / "report/long33.csv",
            HERE.parent / "R88/report/pairs.csv",
        ]
    }
    assert all(v in doc for v in identities.values())
    assert all(
        sha(OLD / "report" / (k + ".csv")) == v for k, v in info["tables"].items()
    )
    verify(old, "eval")
    assert all(sha(old / k) == v for k, v in info["private"].items())
    panels, _, _, upstream = prev.inputs(ev, r91, ext, sector)
    assert upstream == info["inputs"]["upstream"]
    return panels, {
        "protocol": sha(protocol),
        "inputs": identities,
        "upstream": upstream,
    }


def trigger(c, u, end):
    """Observed trigger type at u, confirmed recovery/damage only at u+5."""
    line = min(c[u - 5 : u])
    old = min(c[u - 6 : u - 1])
    assert c[u] < line
    mechanical = c[u] >= old
    z = {
        "moving": int(mechanical),
        "outcome": "pending",
        "higher": np.nan,
        "drawdown": np.nan,
    }
    if u + 5 < end:
        sigma = np.diff(np.log(c[u - 21 : u])).std()
        recover = max(c[u + 1 : u + 4]) >= line and c[u + 5] >= line
        damage = c[u + 5] < line and np.log(c[u - 1] / min(c[u : u + 6])) >= 1.5 * sigma
        assert not (recover and damage)
        z["outcome"] = "recovered" if recover else "damaged" if damage else "unclear"
    return z


def follow(c, u, t, end):
    r = trigger(c, u, end)
    if u + 10 < end:
        r["higher"] = int(max(c[u + 1 : u + 11]) > max(c[t:u]))
        r["drawdown"] = min(0.0, min(c[u + 1 : u + 11]) / c[u] - 1)
    return r


def path(c, o, i, t, d, end, sigma):
    known = c[d - 4 : d + 1]
    line = min(known)
    ordinary = (
        max(c[t + 1 : d + 1]) / o[t + 1] < 1.05
        and abs(np.log(c[d] / o[t + 1])) <= sigma
    )
    row = {
        "ordinary": bool(ordinary),
        "lift2": np.log(min(known[1:]) / line) / sigma,
        "lift3": np.log(min(known[2:]) / line) / sigma,
        "ready8": np.nan,
        "Tech": np.nan,
        "Damage": np.nan,
        "Late": np.nan,
        "Late15": np.nan,
        "slow10": np.nan,
        "early5": np.nan,
        "slow15": np.nan,
    }
    stop = next(
        (j for j in range(d + 1, min(end, d + 21)) if c[j] < min(c[j - 5 : j])), d + 21
    )
    if d + 8 < end:
        row.update(ready8=i[d + 8], Tech=0.0, Damage=0.0)
        if stop <= d + 3:
            z = trigger(c, stop, end)
            row.update(
                Tech=float(z["moving"] and z["outcome"] == "recovered"),
                Damage=float(z["outcome"] == "damaged"),
            )
    if d + 20 < end:
        r = np.log(c[d + 1 : stop] / o[d + 1])
        row["early5"] = float(len(r) > 0 and max(r[:3]) >= np.log1p(0.05))
        for x, name in ((10, "Late"), (15, "Late15")):
            reached = np.flatnonzero(r >= np.log1p(x / 100))
            late = len(reached) > 0 and not row["early5"]
            row["slow" + str(x)] = float(late)
            row[name] = 0.0
            if late:
                j = int(reached[0]) + 1
                assert j > 3
                row[name] = float((r[j - 1] - r[2]) / (j - 3) > r[2] / 3)
    return row


def build(ev, r91, old, ext, sector, dest):
    panels, info = inputs(ev, r91, old, ext, sector)
    e = pd.read_parquet(old / "events.parquet")
    fixed = pairs().reset_index(drop=True)
    codes = {(r.code, r.watch): j for j, r in fixed.iterrows()}
    cases = []
    records = []
    for code, g in e.groupby("code"):
        source = panels[code]
        a = source[source.i.between(0, END - 1)].reset_index(drop=True)
        c, o, i = [a[v].to_numpy() for v in ["close", "open", "i"]]
        assert np.array_equal(CAL[i], a.dt)
        lo = i.searchsorted(SPLIT)
        if code in set(fixed.code):
            for b in prev.base.baseline(a, lo, len(c), True):
                if b["exit"] is None:
                    continue
                t, u = b["t"], b["u"]
                case = codes[code, CAL[i[t]]]
                r = fixed.iloc[case]
                assert CAL[i[b["entry"]]] == r.entry and CAL[i[b["exit"]]] == r.exit
                assert u > t and u < b["exit"]
                cases.append(
                    dict(
                        case=case + 1,
                        held=r.held,
                        offset=u - t,
                        delay=b["exit"] - u,
                        **follow(c, u, t, len(c)),
                    )
                )
        for r in g.itertuples():
            t = r.serial
            d = t + r.k
            assert i[d] == r.i and i[t] == r.watch_i
            end = lo if r.i < SPLIT else len(c)
            if r.s20 > 0:
                row = path(c, o, i, t, d, end, r.s20)
                assert bool(np.isfinite(row["Late"])) == bool(np.isfinite(r.ready20))
                if np.isfinite(r.ready20):
                    assert row["Late"] <= row["slow10"] <= r.P10by20
                    assert row["Late15"] <= row["slow15"] <= r.P15by20
                if np.isfinite(row["Tech"]):
                    assert row["Tech"] + row["Damage"] <= r.Break3
            else:
                row = {"ordinary": False}
            records.append(dict(index=r.Index, **row))
    cases = pd.DataFrame(cases).sort_values("case")
    assert cases.case.tolist() == list(range(1, 746)) and cases.held.ge(21).sum() == 33
    z = e.join(pd.DataFrame(records).set_index("index"), validate="1:1")
    a = z[z.eligible & z.i.ge(SPLIT)]
    assert (
        len(a) == 21754
        and a.code.eq(MY).sum() == 99
        and len(a.drop_duplicates(["code", "watch"])) == 8816
    )
    dest.mkdir(parents=True, exist_ok=False)
    z.to_parquet(dest / "events.parquet", index=False)
    table(dest / "cases.csv", cases)
    save(
        dest / "inputs.json",
        dict(
            **info, events=sha(dest / "events.parquet"), cases=sha(dest / "cases.csv")
        ),
    )
    print("frozen and joined", len(z), len(a), len(cases), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))
