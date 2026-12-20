"""Post-hoc accounting specified in attribution_plan.md. No choices feed back."""
import copy
from base47 import (check, universe, panel, TMP, OUT, Book, Rules, old, np, pd,
                    read, save, MY, FIRST, CAL)
from touch47 import advance
from fit47 import prepare, prefix, decision


def endpoint(m, schedule, enabled):
    b = Book("bridge", Rules())
    for i in range(m.start, m.end+1):
        if b.e:
            advance(b, m, i, lambda e, *_: e.key in enabled)
        else:
            b.day(m, i)
        if i in schedule:
            assert old.authorize(b, m, i, schedule[i]) == "SEND"
    return np.array([b.state(m, m.end)[6], b.q, b.cash+b.wallet])


def bridge(mode, ms):
    home = TMP / (mode+"_base")
    events = read(home/"events.csv")
    ledger = read(home/"ledger.csv.gz").groupby(["code", "arm"]).last()
    rows = []
    for k, m in ms.items():
        z = events[events.code == k].sort_values("i")
        schedule = dict(zip(z.i, z.key))
        enabled = set()
        def actual(a):
            t = ledger.loc[k, a]
            return np.array([t.nav, t.shares, t.reserve+t.fresh+t.sale])
        start = last = endpoint(m, schedule, enabled)
        np.testing.assert_allclose(start, actual("B"), rtol=1e-10, atol=1e-5)
        total = np.zeros(3)
        for r in z[z.P_act].itertuples():
            enabled.add(r.key)
            current = endpoint(m, schedule, enabled)
            total += current-last
            rows.append([mode, k, r.key, r.date, r.status, r.timely, r.A, r.dK,
                         *last, *current, *(current-last)])
            last = current
        np.testing.assert_allclose(start+total, actual("P"), rtol=1e-10, atol=1e-5)
    return rows


def waves(mode):
    t = read(TMP/(mode+"_targets.csv"))
    t = t[t.i >= FIRST].set_index(["code", "i"])
    rows = []
    for (k, i), r in t[t.mark == 1].iterrows():
        for j in range(i+1, i+4):
            if (k, j) in t.index and t.at[(k, j), "mark"] == 2:
                s = t.loc[k, j]
                rows.append([mode, k, r.event, s.event, j-i, r.date, s.date,
                             r.status, s.status, r.y, s.y, r.K, s.K, r.loss, s.loss])
                break
    return rows


def suffix(ms, mode):
    import json
    rows = []
    weights = json.loads((TMP/(mode+"_weights.json")).read_text())
    e = read(TMP/(mode+"_base")/"events.csv")
    for k, g in e[e.legal].groupby("code"):
        m = ms[k]
        prepare(m)
        for r in g.itertuples():
            op = r.phase == "OPEN"
            stop = r.t+int(not op)
            x = prefix(m, r.i, r.due, r.t, op)
            a = copy.copy(m)
            for name in ("mc", "mo", "close", "bar", "u47"):
                v = getattr(m, name).copy()
                v.reshape(-1)[stop:] = np.nan
                setattr(a, name, v)
            a.o = m.o.copy()
            a.o[r.t//48+1:] = np.nan
            a.pre47 = m.pre47[:r.i+1]
            y = prefix(a, r.i, r.due, r.t, op)
            np.testing.assert_array_equal(x, y)
            for name, val in decision(weights, m.g, r.date, y).items():
                np.testing.assert_allclose(val, getattr(r, name), atol=1e-10)
            rows.append([mode, k, r.key, r.t, r.phase, r.slot, len(x)])
    return rows


if __name__ == "__main__":
    check()
    stocks = universe()
    steps, pairs, tests = [], [], []
    for mode in ("pool", "raw"):
        ms = panel(stocks, mode)
        steps.extend(bridge(mode, ms))
        pairs.extend(waves(mode))
        tests.extend(suffix(ms, mode))
    save(OUT/"bridge.csv", steps, "mode code key date status timely A dK nav0 q0 cash0 nav1 q1 cash1 nav shares cash")
    save(OUT/"pairs.csv", pairs, "mode code first second gap date1 date2 status1 status2 y1 y2 K1 K2 L1 L2")
    save(OUT/"prefix.csv", tests, "mode code key t phase slot features")
    print(len(steps), "steps", len(pairs), "waves", len(tests), "suffix checks")
