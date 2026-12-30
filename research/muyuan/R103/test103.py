"""R103 frozen identities, synthetic clocks and real-data reconciliation."""

import json
import sys
from pathlib import Path

import data103 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, read
from book103 import choose
from score103 import holm


def fixtures():
    g = pd.DataFrame(
        {
            "close": [
                100,
                101,
                102,
                90,
                94,
                100,
                101,
                102,
                90,
                90,
                100,
                101,
                103,
                95,
                90,
            ],
            "open": [
                100,
                100,
                101,
                102,
                91,
                100,
                101,
                102,
                99,
                90,
                100,
                101,
                102,
                99,
                92,
            ],
            "dt": pd.date_range("2020-01-01", periods=15).astype(str),
            "blocked": False,
            "eligible": True,
            "can_sell": True,
        }
    )
    s = {
        j: (1.0, "enter") if j % 5 == 0 else (0.0, "drawdown")
        for j in [0, 3, 5, 8, 10, 13]
    }

    def run(arm, frame=g, clocks=s):
        return choose(
            frame,
            None,
            0,
            clocks,
            np.zeros(len(frame), bool),
            arm,
            {0: True, 5: True, 10: True},
        )

    assert list(run("Skip")[0]) == [0, 3, 10, 13]
    assert list(run("Price")[0]) == [5, 8]
    assert list(run("Wait1")[0]) == [1, 3, 6, 8, 11, 13]
    assert run("Wait3")[0] == {}
    h = g.copy()
    h.loc[1, "close"] = 100
    assert run("Wait1", h)[1][0]["reason"] == "no_advance"
    h.loc[1, "blocked"] = True
    assert run("Wait1", h)[1][0]["reason"] == "original_block"
    assert list(run("Skip", h)[0]) == [0, 5, 8]
    h = g.copy()
    h.loc[2, "open"] = 120
    assert list(run("Wait1", h)[0])[:2] == [1, 2]
    for arm in c.NEW:
        orig = run(arm)[0]
        for j in range(1, len(g) + 1):
            shadow = {a: b for a, b in s.items() if a < j}
            assert run(arm, g.iloc[:j], shadow)[0] == {
                a: b for a, b in orig.items() if a < j
            }
    close = np.array([100.0, 90.0, 97.0, 94.0, 92.0, 85.0, 93.0, 88.0])
    turn = dict(c.paths(close))[6]
    assert turn == dict(c.paths(close[:7]))[6]
    assert c.snapshot(close, 6, turn, 0.02, (5, -0.03), 1) == c.snapshot(
        close[:7], 6, turn, 0.02, (5, -0.03), 1
    )
    assert abs(holm([0.001, 0.002, 0.1])[0] - 0.324) < 1e-10
    assert c.sha(c.HERE / "protocol.md") == c.PROTOCOL
    print(
        "PASS prefixes, loss skip/reset, veto restoration, expiry, tie, block, actual peak, features and Holm"
    )


def public(root):
    meta = json.loads((root / "audit.json").read_bytes())
    assert meta["protocol"] == c.sha(c.HERE / "protocol.md")
    assert meta["dev_lock"] == c.sha(root / "lock.json")
    assert {f.name: c.sha(f) for f in root.iterdir() if f.name != "audit.json"} == meta[
        "aggregates"
    ]
    infer = pd.read_csv(root / "inference.csv")
    for _, g in infer.groupby("width"):
        assert len(g) == c.FAMILY - 4
        np.testing.assert_allclose(
            holm(g.diagnostic_p.to_numpy()), g.diagnostic_holm, atol=1e-8
        )
    z = pd.read_csv(root / "periods.csv")
    np.testing.assert_allclose(
        z.major_log + z.minor_log + z.other_log, z.total_log, atol=1e-8
    )
    print("PASS public checksums, Holm and period identities")


def check(o):
    c.verify(o)
    root = o / "eval"
    r = o / "report"
    meta = json.loads((r / "audit.json").read_bytes())
    for folder, k in [(root, "private"), (r, "aggregates")]:
        assert {
            p.name: c.sha(p) for p in folder.iterdir() if p.name != "audit.json"
        } == meta[k]
    m = read(root, "members")
    assert len(m) == 283 and (m.valid == 0).sum() == 7 and m.ended.sum() == 18
    base = m[~m.pool.str.startswith("JUL")]
    assert base.code.nunique() == len(base) == 281 and list(m[m.pool == "MY"].code) == [
        "002714"
    ]
    s = read(root, "single")
    a = read(root, "reviews")
    assert (
        len(a) == 3111
        and len(s) == len(a) * 3
        and not s.duplicated(KEY + ["scene"]).any()
    )
    assert (
        s.match_error.abs().max() < 1e-10 and a.loc[a.valid == 0, "three"].isna().all()
    )
    assert a.loc[a.arm.isin(c.NEW), "screen"].sum() == 0
    for col in ["major", "all"]:
        f = a.loc[a[col + "_count"] > 0]
        sums = f[
            [
                col + "_" + x
                for x in ["before", "after", "flat_between", "absent", "held"]
            ]
        ].sum(axis=1)
        np.testing.assert_allclose(sums, 1, rtol=0, atol=1e-8)
        np.testing.assert_allclose(
            f[col + "_held"] + f[col + "_fee_log"] + f[col + "_basis"],
            f[col + "_capture"],
            atol=1e-9,
        )
    np.testing.assert_allclose(
        np.expm1(a.gap + a.intraday + a.fee_log + a.basis), a.dd, atol=1e-9
    )
    w = read(root, "legs").query("kind=='auto'").sort_values(KEY + ["low"])
    assert (w.groupby(KEY).high.shift().fillna("") <= w.low).all()
    full = a[a.valid > 0].set_index(KEY)
    seg = w[w.move >= 0.2 - 1e-12].groupby(KEY).netlog.sum()
    np.testing.assert_allclose(
        seg.reindex(full.index, fill_value=0), full.major_log, atol=1e-9
    )
    np.testing.assert_allclose(a.gain + a.loss + a.open_gain, a.net, atol=1e-9)
    y = read(root, "annual")
    check = y.assign(value=1 + y.net).groupby(KEY).value.prod() - 1
    np.testing.assert_allclose(check, a.set_index(KEY).net.sort_index(), atol=1e-9)
    f = read(root, "forecast")
    assert (
        f.ready.isna().equals(f.target.isna())
        and (f.ready.dropna() > f.loc[f.ready.notna(), "i"]).all()
    )
    for task, v in c.TASKS.items():
        t = f[f.target.notna() & f.task.eq(task)]
        assert ((t.payoff < 0 if task == "KLoss" else t.payoff >= v) == t.target).all()
    t = read(root, "trades")
    assert (
        t.loc[t.signal != "initial", "signal"] < t.loc[t.signal != "initial", "entry"]
    ).all()
    assert set(read(root, "fills").target) == {0.0, 1.0}
    b = read(root, "matched")
    assert len(b) == 35042 and not b.policy.isna().any()
    z = read(root, "decisions")
    assert len(z) == 35828 and not z.duplicated(KEY + ["watch"]).any()
    for arm, lag in [
        ("Wait1", 2),
        ("Wait3", 4),
        ("Price", 1),
        ("Skip", 1),
        ("Lake", 1),
        ("K7", 1),
    ]:
        g = z[z.arm == arm]
        assert g.accepted.sum() == len(t[(t.arm == arm) & (t.scene == "normal")])
        assert g.loc[g.accepted, "lag"].eq(lag).all()
        assert not (g.accepted & ~g.original_fill).any()
        assert not g[(g.reason == "censored") | ~g.original_fill].late.notna().any()
        if lag == 1:
            p = g[g.accepted]
            np.testing.assert_allclose(p.late, p.policy, atol=1e-9, equal_nan=True)
    q = b[b.pool == "ORIG"]
    for arm, g in q.groupby("arm"):
        assert (
            len(g) == 338 and (g.late < 0).sum() == 208 and (g.late >= 0.2).sum() == 24
        )
        np.testing.assert_allclose(
            g.common - g.late + g.policy - g.common, g.delta, atol=1e-10
        )
    # Independent quote-at-original-open check. Changing the exit string alone cannot reprice a trade.
    d0 = b[
        b.accepted
        & b.arm.str.startswith("Wait")
        & (b.pool != "MY")
        & ~b.pool.str.startswith("JUL")
    ].copy()
    ev = o.parents[1]
    panel = (
        pd.read_parquet(
            ev / "R98/v2/eval/panel.parquet", columns=["pool", "code", "dt", "open"]
        )
        .set_index(["pool", "code", "dt"])
        .open
    )

    def price(col):
        return panel.reindex(
            pd.MultiIndex.from_frame(d0[["pool", "code", col]])
        ).to_numpy()

    def liquid(col):
        return price(col) * (
            1 - (4.5 + np.where(d0[col] < "2023-08-28", 10, 5)) / 10000
        )

    for col, field in [("exit", "policy"), ("original_exit", "common")]:
        np.testing.assert_allclose(
            (1 - 0.00045) * liquid(col) / price("entry") - 1,
            d0[field],
            atol=1e-9,
            rtol=0,
        )
    changed = d0[d0.exit != d0.original_exit]
    assert len(changed) > 0 and (changed.policy - changed.common).abs().max() > 0.01
    print(
        "PASS repriced",
        len(d0),
        "delayed fills including",
        len(changed),
        "different exits",
    )
    for _, g in z[z.arm == "Skip"].sort_values("watch").groupby(KEY):
        skip = False
        for r0 in g.itertuples():
            assert (r0.reason == "skip_loss") == skip
            skip = r0.accepted and pd.notna(r0.exit) and r0.actual < 0
    np.testing.assert_allclose(
        z.groupby(KEY).actual.sum().sort_index(),
        a.set_index(KEY).net.reindex(z.groupby(KEY).actual.sum().index),
        atol=1e-9,
    )
    j = pd.read_csv(r / "entry_alignment.csv")
    assert (
        j[j.arm.isin(["Skip", "Price", "Lake"]) & (j.scene != "delay")].new_only.sum()
        == 0
    )
    e = pd.read_csv(r / "inference.csv")
    assert len(e) == 960 and set(e.width) == {20, 60, 120} and e.formal_p.eq(1).all()
    assert e.diagnostic_holm.min() > 0.05 and e.status.eq("INCONCLUSIVE").all()
    for row in e.query("width==60 and study=='Trading'").itertuples():
        sub = a[(a.arm == row.arm) & (a.pool == row.pool)].set_index("code")
        if row.metric == "Log":
            ref = (
                sub.equal
                if row.baseline == "Equal"
                else a[(a.pool == row.pool) & (a.arm == row.baseline)]
                .set_index("code")
                .net
            )
            est = np.log((1 + sub.net) / (1 + ref)).mean()
        else:
            est = sub.cap_diff.mean()
        assert abs(100 * est - row.effect) < 1e-7
    assert pd.read_csv(r / "power.csv").pass_power.sum() == 31
    july = pd.read_csv(r / "extension.csv")
    assert (
        abs(july.query("pool=='JUL31' and arm=='Wait1'").ending.iat[0] - 380661.72)
        < 0.001
    )
    print(
        "PASS input identities, annual decomposition, full cash paths, trading effects, labels, scores, pressure, cases"
    )
    print(
        "evaluated", len(s), "scenarios", len(t), "trade rows", len(e), "inference rows"
    )


if __name__ == "__main__":
    assert __debug__
    fixtures()
    if len(sys.argv) > 1:
        root = Path(sys.argv[1])
        public(root / "report")
        check(root)
    else:
        public(c.HERE / "report")
