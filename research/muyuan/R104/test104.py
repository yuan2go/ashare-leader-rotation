"""R104 frozen identities, synthetic clocks and real-data reconciliation."""

import json
import sys
from pathlib import Path

import data104 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, read
from book104 import choose
from score104 import holm


def fixtures():
    from types import SimpleNamespace

    from book104 import reprice, vote

    data = {
        "status": "OK",
        "rise": True,
        "repair": 1,
        "eff_v": 0,
        "loss_count": 2,
        "day": "b",
        "watch": "a",
        "horizon": "30",
        "confirm": "10:00",
        "execution": "10:05",
        "price": 110.0,
        "raw_buy": 110.0,
        "tradable": True,
        "premium": 0.1,
    }
    s = SimpleNamespace(**data)
    assert vote("Quality30", s) == vote("Streak30", s) == "inefficient"
    s.loss_count = 1
    assert vote("Streak30", s) == "order"
    s.eff_v = 1
    s.repair = 0
    assert vote("Quality30", s) == "unrecovered"
    s.rise = False
    assert vote("Rise30", s) == "no_advance"
    g = pd.DataFrame(
        {
            "close": [100.0, 102.0, 104.0, 90.0],
            "open": [100.0, 100.0, 99.0, 100.0],
            "dt": list("abcd"),
            "blocked": False,
            "can_sell": True,
        }
    )

    def run(n):
        return choose(
            g.iloc[:n],
            None,
            0,
            {0: (1.0, "enter")},
            np.zeros(n, bool),
            "Clock30",
            {0: s},
        )

    plan, orders = run(4)
    assert list(plan) == [0, 1] and plan[1][0] == 0.0
    assert run(2)[0] == plan
    px, _ = reprice(g, None, orders)
    assert list(px.open) == [100, 110, 99, 100] and g.open.iat[1] == 100
    s.tradable = False
    assert run(4)[0] == {}
    o = np.array([100, 99, 100], float)
    x = np.array([99, 100, 100], float)
    v = np.ones(3)

    def f(n):
        return c.features(o[:n], x[:n], v[:n], v[:n], 0.0, 0.01, 2)

    assert f(1)["repair"] == 0 and f(2)["repair"] == 1
    snap = f(2)
    x[-1] = 70.0
    v[-1] = 1e9
    assert f(2) == snap and f(3)["reclaim"] == 0.5
    assert c.TIMES == {"30": (6, 7, "10:00", "10:05"), "AM": (24, 24, "11:30", "13:00")}
    assert abs(holm([0.001, 0.002, 0.1])[0] - 0.644) < 1e-10
    assert c.sha(c.HERE / "protocol.md") == c.PROTOCOL
    print("PASS intraday prefix, loss gate, limit, actual peak, recovery and Holm")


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
    ext = infer.pool.str.startswith("EXT")
    assert infer.loc[ext, "effect"].isna().all() and infer[~ext].effect.notna().all()
    assert (infer.formal_p == 1).all()
    w = pd.read_csv(root / "winners.csv").query("pool=='ORIG'").groupby("arm")
    assert w.n.sum().eq(24).all()
    primary = pd.read_csv(root / "outcomes.csv").query("pool=='ORIG'").set_index("arm")
    np.testing.assert_array_equal(
        w.kept.sum(), primary.loc[w.kept.sum().index, "big_keep"]
    )
    np.testing.assert_allclose(
        primary.profit_change,
        primary.rejected + primary.wait_cost + primary.exit_effect,
        atol=1e-9,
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
        len(a) == 2448
        and len(s) == len(a) * 3
        and not s.duplicated(KEY + ["scene"]).any()
    )
    assert (
        s.match_error.abs().max() < 1e-10 and a.loc[a.valid == 0, "three"].isna().all()
    )
    assert not (a.pool.str.startswith("EXT") & a.arm.isin(c.NEW)).any()
    assert not a[a.arm.isin(c.NEW) & a.screen.eq(1)].entry_gate.ne("met").any()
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
    assert len(b) == 20363 and not b.policy.isna().any()
    z = read(root, "decisions")
    assert len(z) == 20812 and not z.duplicated(KEY + ["watch"]).any()
    for arm, lag in [
        ("Wait1", 2),
        ("Wait3", 4),
        ("K7", 1),
        *((arm, 1) for arm in c.NEW),
    ]:
        g = z[z.arm == arm]
        assert g.accepted.sum() == len(t[(t.arm == arm) & (t.scene == "normal")])
        assert g.loc[g.accepted, "lag"].eq(lag).all()
        assert not (g.accepted & ~g.original_fill).any()
        assert not g[(g.reason == "censored") | ~g.original_fill].late.notna().any()
        if arm == "K7":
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
        & b.arm.isin(c.NEW)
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
            (1 - 0.00045) * liquid(col) / (price("entry") * (1 + d0.premium)) - 1,
            d0[field],
            atol=1e-9,
            rtol=0,
        )
    changed = d0[d0.exit != d0.original_exit]
    assert len(changed) > 0
    print(
        "PASS repriced",
        len(d0),
        "intraday fills including",
        len(changed),
        "different exits",
    )
    intraday = read(root, "events")
    # Verify the first executable quote directly from the private archive.
    for code, group in intraday[intraday.status == "OK"].groupby("code"):
        with np.load(ev / "R34-verified" / (code + ".npz")) as data:
            dt = data["dt"]
            op = data["o"]
            for s in group.itertuples():
                i = dt.searchsorted(s.entry)
                assert dt[i] == s.day
                k = 7 if s.horizon == "30" else 24
                assert abs(s.premium + 1 - op[i, k] / op[i, 0]) < 1e-6
                assert s.watch < s.day and s.confirm < s.execution
                assert -1.000001 <= s.eff_v <= 1.000001 and 0 <= s.reclaim <= 1
    assert (
        f.loc[f.pool.str.startswith("EXT"), ["pOffsetZ", "pOffsetI"]].isna().all().all()
    )
    np.testing.assert_allclose(
        z.groupby(KEY).actual.sum().sort_index(),
        a.set_index(KEY).net.reindex(z.groupby(KEY).actual.sum().index),
        atol=1e-9,
    )
    j = pd.read_csv(r / "entry_alignment.csv")
    assert j[j.arm.isin(c.NEW) & (j.scene != "delay")].new_only.sum() == 0
    e = pd.read_csv(r / "inference.csv")
    assert len(e) == 1920 and set(e.width) == {20, 60, 120} and e.formal_p.eq(1).all()
    assert set(e.status) == {"NO_MINUTE", "INCONCLUSIVE"}
    assert e.loc[e.status == "NO_MINUTE", "effect"].isna().all()
    for row in e.query(
        "width==60 and study=='Trading' and status!='NO_MINUTE'"
    ).itertuples():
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
    assert pd.read_csv(r / "power.csv").pass_power.sum() == 0
    july = pd.read_csv(r / "extension.csv")
    assert (
        abs(july.query("pool=='JUL31' and arm=='Wait1'").ending.iat[0] - 380661.72)
        < 0.001
    )
    print(
        "PASS input identities, annual decomposition, full cash paths, trading effects, labels, scores, pressure, cases"
    )
    print(
        "evaluated",
        len(read(root, "single")),
        "scenarios",
        len(t),
        "trade rows",
        len(e),
        "inference rows",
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
