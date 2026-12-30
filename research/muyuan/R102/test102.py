"""R102 contract tests. No broker, no production replay."""

import json
import sys
from pathlib import Path

import data102 as c
import numpy as np
import pandas as pd
from attribute102 import KEY, disassemble, read
from book102 import policy
from score102 import holm


def fixtures():
    g = pd.DataFrame(
        {
            "close": [100] * 6
            + [104, 105, 99, 100, 106, 105, 97, 107, 107, 98, 111, 112],
            "open": 100.0,
            "eligible": True,
            "blocked": False,
            "can_sell": True,
        }
    )
    s = {5: (1.0, "enter"), 12: (0.0, "drawdown")}
    x = np.zeros(len(g), bool)
    x[[8, 11, 12]] = True

    def run(arm="Line", v=None, t=None, z=None, n=None):
        return policy(
            (g if t is None else t).iloc[:n], 5, s if z is None else z, x, arm, v or {}
        )

    assert list(run()) == [5, 8, 9, 12]
    assert list(run("High")) == [5, 8, 10, 12]
    assert list(run("Shield")) == [5, 12]
    assert list(run("Shield", {5: 0})) == [5, 8, 9, 12]
    assert list(run("Lake", {8: 1, 5: 0})) == [5, 12]
    assert list(run("After")) == [5, 12, 13, 15]
    assert (
        list(run("After", z={**s, 13: (1.0, "enter")}))[2] == 13
        and run("After", z={**s, 13: (1.0, "enter")})[13][1] == "enter"
    )
    t = g.copy()
    t.loc[9, "can_sell"] = False
    assert list(run(t=t)) == [5, 8, 10, 12]
    t = g.copy()
    t.loc[10, "blocked"] = True
    assert list(run(t=t)) == [5, 8, 9]
    assert list(run(z={5: s[5], 8: s[12]})) == [5, 8]
    t = g.copy()
    t.loc[13, "close"] = 106
    assert list(run("After", t=t)) == [5, 12, 14]
    t.loc[13:, "eligible"] = False
    assert list(run("After", t=t)) == [5, 12]
    t = pd.concat([t] + [g.iloc[[-1]]] * 19, ignore_index=True)
    t.loc[13:32, "eligible"] = False
    assert list(run("After", t=t)) == [5, 12]
    t.loc[32, "eligible"] = True
    assert list(run("After", t=t)) == [5, 12, 32]
    for arm in c.NEW:
        full = run(arm, {5: 0, 8: 0})
        for j in range(6, len(g) + 1):
            assert run(
                arm, {5: 0, 8: 0}, n=j, z={a: b for a, b in s.items() if a < j}
            ) == {a: b for a, b in full.items() if a < j}
    legs = np.arange(1, 7).reshape(3, 2)
    np.testing.assert_equal(disassemble(legs, legs % 3 == 2), [1, 7, 7, 6, 0])
    np.testing.assert_equal(disassemble(legs, legs == 8), [0, 0, 0, 0, 21])
    assert abs(holm([0.001, 0.002, 0.1])[0] - 0.292) < 1e-10
    assert (
        c.sha(c.HERE / "protocol.md")
        == "a494527a45081a15136256a62a478ec9720497418756b02cc6d7a0d47ffeb753"
    )
    print(
        "PASS prefix, tie, delayed sale, no retry, primary priority, day 20 cutoff, missing score, attribution, family"
    )


def public():
    root = c.HERE / "report"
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
    assert not a.query("pool=='ORIG'").loc[lambda z: z.arm.isin(c.NEW), "three"].any()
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
        assert ((t.payoff >= v) == t.target).all()
    t = read(root, "trades")
    assert (
        t.loc[t.signal != "initial", "signal"] < t.loc[t.signal != "initial", "entry"]
    ).all()
    assert set(read(root, "fills").target) == {0.0, 1.0}
    assert len(read(root, "matched")) == 51816
    j = pd.read_csv(r / "entry_alignment.csv")
    assert j[(j.arm != "After") & (j.scene != "delay")].prior_only.sum() == 0
    assert (
        j.query(
            "arm=='After' and pool in ['MY','ORIG'] and scene=='normal'"
        ).new_only.sum()
        == 0
    )
    e = pd.read_csv(r / "inference.csv")
    assert len(e) == 864 and set(e.width) == {20, 60, 120} and e.formal_p.eq(1).all()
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
    assert pd.read_csv(r / "power.csv").pass_power.sum() == 22
    july = pd.read_csv(r / "extension.csv")
    assert (
        abs(july.query("pool=='JUL31' and arm=='Line'").ending.iat[0] - 384786.47)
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
    public()
    if len(sys.argv) > 1:
        check(Path(sys.argv[1]))
