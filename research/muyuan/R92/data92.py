"""Append causal controls and four feature groups to the R91 locked opportunities."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "R91"
sys.path.insert(0, str(PRIOR))
import data91 as base
from data91 import CAL, END, MY, SPLIT, data89, pairs, save, sha, verify

BLOCKS = {
    "Push": ["up_steps", "worst_step", "max_share", "up_recent"],
    "Recover": [
        prefix + v
        for prefix in ("five_", "since_")
        for v in ("dip", "recovery", "pace")
    ],
    "High": ["refresh", "retain", "tested", "raise_line", "raise_low"],
    "Relative": ["excess", "excess5", "ahead5"],
}
CONTROL = [
    "floor_gap",
    "next_gap",
    "at_low",
    "net_entry",
    "net_break",
    "advance",
    "gain_break",
    "age20",
    "age60",
]
EXTRA = [f for group in BLOCKS.values() for f in group]
ARMS = ["B", "Z", *BLOCKS]


def recovery(x):
    high = np.maximum.accumulate(x)
    dd = high - x
    bottom = int(dd.argmax())
    if dd[bottom] <= 0:
        return (0.0, 0.0, 0.0)
    after = x[bottom:]
    recovered = np.flatnonzero(after >= high[bottom])
    return (
        1.0,
        min(1.0, (after.max() - after[0]) / dd[bottom]),
        1.0 / recovered[0] if len(recovered) else 0.0,
    )


def geometry(c, o, d, k, sigma):
    """c and o are logs. No future price or future realization of a signal is used."""
    t = d - k
    if d < 60 or not sigma > 0:
        return {}
    recent = c[d - 5 : d + 1]
    x = np.r_[o[t + 1], c[t + 1 : d + 1]]
    step = np.diff(x)
    pos = step.clip(min=0)
    peak = np.maximum.accumulate(x)
    gain = peak[-1] - x[0]
    fresh = x[1:] > peak[:-1]
    probed = fresh[:-1]
    tested = np.mean(x[2:][probed] > peak[:-2][probed]) if probed.any() else 0.0
    low = min(recent[1:])
    b = [
        (x[-1] - min(recent[:-1])) / sigma,
        (x[-1] - low) / sigma,
        float(low == x[-1]),
        x[-1] - x[0],
        x[-1] - c[t],
        (x[-1] - x[0]) / sigma,
        (x[-1] - c[t]) / sigma,
        *[np.argmin(c[d - n + 1 : d + 1][::-1]) / n for n in (20, 60)],
    ]
    push = [
        (step > 0).mean(),
        step.min() / sigma,
        pos.max() / pos.sum() if pos.sum() else 0.0,
        (np.diff(recent) > 0).mean(),
    ]
    high = [
        fresh.mean(),
        max(0.0, x[-1] - x[0]) / gain if gain > 0 else 0.0,
        tested,
        (low - min(c[t - 4 : t + 1])) / sigma,
        (min(recent[3:]) - min(recent[:3])) / sigma,
    ]
    vals = b + push + [*recovery(recent), *recovery(x)] + high
    return dict(zip(CONTROL + EXTRA[:-3], vals, strict=True))


def relative(c, i, d, k, sigma, peer):
    if not sigma > 0 or d < 5 or i[d] - i[d - 5] != 5:
        return [np.nan] * 3
    p = peer[i[d] - 4 : i[d] + 1]
    if not np.isfinite(p).all():
        return [np.nan] * 3
    residual = np.diff(c[d - 5 : d + 1]) - p
    return [
        residual[-k:].sum() / (sigma * np.sqrt(k)),
        residual.sum() / (sigma * np.sqrt(5)),
        (residual > 0).mean(),
    ]


def inputs(ev, old, ext, sector):
    doc = HERE / "protocol.md"
    assert (
        sha(doc) == "b85e237afe919c3e10983a4f30e043485d5dbd911222ce4ca937d9028d4bfe0d"
    )
    audit = PRIOR / "report/audit.json"
    for path in [
        audit,
        old / "events.parquet",
        ext / "source.json",
        PRIOR / "report/long33.csv",
        base.ROOT / "R88/report/pairs.csv",
    ]:
        assert sha(path) in doc.read_text("utf8")
    prev = json.loads(audit.read_bytes())
    verify(old, "eval")
    assert all(sha(old / k) == v for k, v in prev["private"].items())
    locked = prev["inputs"]
    assert all(sha(Path(k)) == v for k, v in locked["frozen"].items())
    assert all(sha(ev / k) == v for k, v in locked["daily"].items())
    assert all(sha(ext / k) == v for k, v in locked["source"]["digests"].items())
    lake = json.loads((sector / "lake.json").read_bytes())
    assert (
        lake["industry"] == sha(sector / "industry.parquet")
        and lake["manifests"] == locked["source"]["manifests"]
    )
    assert lake["end"] == END and lake["subjects"] == 281 and lake["files"] == 408
    orig, _, checks = data89.inputs(ev)
    prior90 = json.loads((base.ROOT / "R90/report/audit.json").read_bytes())
    assert sha(base.ROOT / "R90/report/audit.json") == locked["R90"]
    assert all(prior90["inputs"]["R89"]["inputs"][k] == v for k, v in checks.items())
    z = pairs().reset_index(drop=True)
    assert set(pd.read_csv(PRIOR / "report/long33.csv")["case"]) == set(
        z.index[z.held >= 21] + 1
    )
    raw = pd.read_parquet(ext / "bars.parquet", filters=[("is_suspended", "=", False)])
    for col in ["close", "open"]:
        raw[col] = raw[col] * raw.adj_factor
    panels = {**orig, **{k: g for k, g in raw.groupby("code")}}
    ref = pd.read_parquet(sector / "industry.parquet")
    assert set(panels) <= set(ref.columns) and len(set(orig) & set(raw.code)) == 0
    fixed = pd.read_parquet(
        ev / "R62/v3/FIXED_ONLY.parquet",
        columns=["code", "i", "market_mean", "industry_mean"],
    )
    fixed = fixed.assign(peer=fixed.market_mean + fixed.industry_mean).pivot(
        index="i", columns="code", values="peer"
    )
    assert np.array_equal(fixed.index[:END], np.arange(END))
    return (
        panels,
        ref,
        fixed,
        {
            "protocol": sha(doc),
            "R91": sha(audit),
            "R91_events": sha(old / "events.parquet"),
            "source": locked["source"],
            "daily": locked["daily"],
            "frozen": locked["frozen"],
            "lake": lake,
        },
    )


def build(ev, old, ext, sector, dest):
    panels, ref, fixed, lock = inputs(ev, old, ext, sector)
    e = pd.read_parquet(old / "events.parquet")
    m = e[e.i.ge(SPLIT) & e.eligible]
    assert len(m) == 21754 and len(m.drop_duplicates(["code", "watch"])) == 8816
    assert len(m[m.code == MY]) == 99
    records = []
    for code, g in e.groupby("code"):
        stock = panels[code]
        stock = stock.loc[stock.i.between(0, END - 1)]
        i = stock.i.to_numpy()
        c, o = [np.log(stock[v].to_numpy(float)) for v in ("close", "open")]
        assert np.array_equal(CAL[i], stock.dt)
        targets = {"sw_": ref[code].to_numpy()}
        if code in fixed:
            targets["fixed_"] = fixed[code].to_numpy()
        for r in g.itertuples():
            d = r.serial + r.k
            assert i[d] == r.i and i[r.serial] == r.watch_i
            row = geometry(c, o, d, r.k, r.s20)
            if row:
                np.testing.assert_allclose(
                    [
                        row["floor_gap"],
                        row["advance"],
                        row["refresh"],
                        row["max_share"],
                    ],
                    [r.floor_gap, r.advance, r.new_share, r.concentration],
                    atol=1e-10,
                )
                row.pop("floor_gap")
                row.pop("advance")
            for prefix, peer in targets.items():
                values = relative(c, i, d, r.k, r.s20, peer)
                row.update(
                    {
                        prefix + name: v
                        for name, v in zip(BLOCKS["Relative"], values, strict=True)
                    }
                )
            row.update(index=r.Index, continuous=int(i[d] - i[d - 5] == 5))
            records.append(row)
    features = pd.DataFrame(records).set_index("index", verify_integrity=True)
    data = e.join(features, validate="1:1")
    assert len(data) == len(e)
    dest.mkdir(parents=True, exist_ok=False)
    data.to_parquet(dest / "events.parquet", index=False)
    save(dest / "inputs.json", dict(**lock, events=sha(dest / "events.parquet")))
    print("frozen clocks and augmented rows", len(data), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    build(*map(Path, sys.argv[1:]))
