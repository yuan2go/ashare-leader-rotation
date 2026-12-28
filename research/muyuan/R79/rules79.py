"""Compile the additional signals without changing R78 execution or settlement."""

from collections import defaultdict
from types import SimpleNamespace

from inputs79 import CUT, END, read, s

ARMS = ("U", "A", "B", "AB", "W", "X", "late_U", "late_A", "late_B", "clean_A")
SCENES = ("base", "slip7", "T2", "sell_late", "buy_late")
STOPS = (CUT, "2026-11-20", "2026-12-25", END)


def pressure(w):
    if len(w) != 10 or not all(w):
        return {"available": 0, "weak": 0, "persistent": 0, "veto": 0}
    a, b = w[:5], w[5:]
    sums = [sum(x["C"] for x in part) for part in (a, b)]
    neg = [sum(x["C"] < 0 for x in part) for part in (a, b)]
    e = sum(x["E"] for x in b)
    weak = sums[1] < 0 and e < 0
    return {
        "available": 1,
        "weak": int(weak),
        "veto": int(sums[1] > 0 or e > 0),
        "persistent": int(weak and sums[0] < 0 and min(neg) >= 3),
        "prev_neg": neg[0],
        "recent_neg": neg[1],
    }


def windows(days, bars, bad):
    result = {}
    for i, day in enumerate(days):
        k = days[max(i - 9, 0) : i + 1]
        f = pressure([bars.get(t) for t in k])
        f["clean"] = int(f["persistent"] and bad.isdisjoint(k))
        before = result.get(days[i - 1], {}) if i else {}
        f.update(late_veto=before.get("veto", 0), late=before.get("persistent", 0))
        result[day] = f
    return result


def admitted(arm, sig, f):
    if sig["G"]:
        return not f["late_veto" if arm.startswith("late") else "veto"]
    return {
        "A": f["persistent"],
        "AB": f["persistent"],
        "W": f["weak"],
        "X": 1,
        "late_A": f["late"],
        "clean_A": f["clean"],
    }.get(arm, 0)


def compile_rules(rows, features, stop):
    h = s.base.History([r for r in rows if r["date"] <= stop])
    sig = {k: {} for k in ARMS}
    events, by_wave = {}, defaultdict(list)
    for i, v in h.sig.items():
        day = h.dates[i]
        wave, rank = h.ids[i]
        f = features[day]
        assert (f["veto"], f["late_veto"]) == (h.rows[i]["U"], h.rows[i]["late_U"])
        restored = dict(v, G=True)
        state, k = s.prev.confirm(h.rows, i, restored, len(h.rows) - 1)
        label, j = s.prev.label(h.rows, i, v["peak"], len(h.rows) - 1)
        rec = dict(
            wave=wave,
            rank=rank,
            origin=day,
            kind="R",
            G=int(v["G"]),
            efficiency=round(v["ratio"], 6),
            **f,
            label=label,
            known=h.dates[j] if j is not None else "",
            T_if_allowed=state,
            decision=h.dates[k] if k is not None else "",
        )
        for arm in ARMS:
            allow = admitted(arm, v, f)
            if allow:
                # Preserve T's wait/expiry even if it has no confirmation by the cutoff.
                sig[arm][i] = restored
            rec[arm] = int(allow and k is not None)
        events[i] = rec
        by_wave[wave].append(i)
    waves = []
    for w in h.waves:
        wave = w["wave"]
        ids = by_wave[wave]
        turned = w["turned"]
        z = dict(
            w,
            first_label=events[ids[0]]["label"] if ids else "",
            rejected=sum(not h.sig[i]["G"] for i in ids),
        )
        for arm in ("U", "A", "W", "X"):
            z[arm + "_confirmed"] = sum(events[i][arm] for i in ids)
        extra = {}
        for arm, parent in (("B", "U"), ("AB", "A"), ("late_B", "late_U")):
            add = False
            if turned and ids:
                j = h.idx[turned]
                # Do not use the eventual T status beyond the close of the turn.
                status = [
                    s.prev.confirm(h.rows, i, sig[parent][i], j)
                    for i in ids
                    if i in sig[parent]
                ]
                add = not any(k is not None or st == "pending" for st, k in status)
                if add:
                    assert j not in h.sig
                    sig[arm][j] = {"G": True, "strong": False, "peak": j}
            z[arm + "_second"] = extra[arm] = int(add)
        if any(extra.values()):
            events[j] = dict(
                wave=wave,
                rank=len(ids) + 1,
                origin=turned,
                kind="turn",
                label=z["first_label"],
                decision=turned,
                **{arm: extra.get(arm, 0) for arm in ARMS},
            )
        waves.append(z)
    # Cash, order timing, turnover and rounding stay entirely inside R78.
    cleared = [dict(x, U=0) for x in h.rows]
    plans = {
        arm: SimpleNamespace(rows=cleared, sig=rules, dates=h.dates, idx=h.idx)
        for arm, rules in sig.items()
    }
    return SimpleNamespace(
        h=h, plans=plans, waves=waves, events=dict(sorted(events.items()))
    )


def anchors(pack, tag):
    waves = read(77, "waves_" + tag)
    for z, ref in zip(pack.waves, waves, strict=True):
        for key in (
            "wave",
            "trough",
            "confirmed",
            "peak_asof",
            "turned",
            "R",
            "G",
            "alerts",
        ):
            assert str(z[key]) == ref[key], (tag, key, z)
    alerts = [e for e in pack.events.values() if e["kind"] == "R"]
    for z, ref in zip(alerts, read(77, "alerts_" + tag), strict=True):
        for k in ("origin", "wave", "G", "label", "known"):
            assert str(z[k]) == ref[k], (tag, k, z, ref)
        assert (z["decision"] if z["G"] else "") == ref["decision"]
        assert z["veto"] == int(ref["U"])
    return {"waves": len(waves), "alerts": len(alerts)}


def opportunities(pack):
    result = []
    for z in pack.events.values():
        for scene in SCENES:
            out = dict(
                z,
                scene=scene,
                mature="",
                sale="",
                trigger="",
                cover="",
                change="",
                net20="",
                deep="",
                best="",
                lot_days="",
                why="",
                after20="",
                eligible=1,
            )
            if z["decision"]:
                q = s.last.opportunity(pack.h, z, scene)
                for key in (
                    "sale",
                    "trigger",
                    "cover",
                    "change",
                    "net20",
                    "mature",
                    "best",
                    "lot_days",
                    "why",
                ):
                    out[key] = q[key]
                if q["mature"]:
                    i = pack.h.idx[q["sale"]]
                    x = pack.h.rows
                    out["deep"] = int(
                        min(t["op"] for t in x[i + 1 : i + 21]) <= 0.95 * x[i]["op"]
                    )
                    if q["cover"]:
                        out["after20"] = int(q["cover"] > q["mature"])
                out["eligible"] = int(bool(q["mature"] and q["cover"]))
            elif z["T_if_allowed"] == "pending":
                out["eligible"] = 0
            result.append(out)
    return result
