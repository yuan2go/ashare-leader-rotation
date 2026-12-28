"""Keep both event clocks, including alarms spent while a position was already reduced."""

from collections import defaultdict

import numpy as np
import pandas as pd
from fit82 import CAL, FARM, LAYERS, MY, SETS, TARGETS, phase
from score82 import LEADS, alarms, equal, infer, make


def summarize(rows):
    v = pd.DataFrame(rows)
    keys = ["phase", "layer", "group", "event", "budget", "arm"]
    parts = []
    for key, g in v.groupby(keys):
        r = dict(zip(keys, key))
        for col in (
            "n",
            "positive",
            "alerts",
            "pending",
            "unknown",
            "fp",
            "matched",
            "all_events",
            "events",
            "blocked",
            "eligible",
            "lead_sum",
            "fresh",
            "both",
            "unique",
            "base_only",
            "joint",
            "eq_fp",
            "eq_base",
            "eq_new",
            *[f"{p}{i}" for p in ["at", "exact"] for i in LEADS],
        ):
            r[col] = g[col].sum()
        for j in LEADS:
            for side in ("eq_ref", "eq_arm", "fresh_at", "high_at"):
                r[side + str(j)] = g[side + str(j)].sum()
        r["brier"] = g.loss.sum() / r["n"] if r["n"] else None
        r["precision"] = (
            r["matched"] / (r["matched"] + r["fp"]) if r["matched"] + r["fp"] else None
        )
        r["fp242"] = 242 * r["fp"] / r["eligible"] if r["eligible"] else None
        for i in LEADS:
            r["recall" + str(i)] = (
                r["at" + str(i)] / r["events"] if r["events"] else None
            )
        r["mean_lead"] = r["lead_sum"] / r["matched"] if r["matched"] else None
        parts.append(r)
    return parts


def by_group(g, state, model, base):
    y = state["y"]
    m = state["full"]
    w = state["ready"]
    ev = state["ev"]
    ids = model["ids"]
    times = model["times"]
    hit = times > 0
    ref = base["times"] > 0
    at = ev[hit] - times[hit]
    b, x, z = equal(state, base, model)
    return dict(
        n=m.sum(),
        positive=y[m].sum(),
        loss=((model["p"][m] - y[m]) ** 2).sum(),
        eligible=w.sum(),
        alerts=len(ids),
        pending=(ids >= len(g) - 11).sum(),
        unknown=np.sum(np.isnan(y[ids]) & (ids < len(g) - 11)),
        fp=len(model["miss"]),
        matched=hit.sum(),
        all_events=len(state["events"]),
        events=len(ev),
        blocked=model["blocked"],
        lead_sum=times.sum(),
        fresh=(g.off.to_numpy()[at] < 0.05).sum(),
        both=g.both.to_numpy()[at].sum(),
        unique=(hit & ~ref).sum(),
        base_only=(ref & ~hit).sum(),
        joint=(ref & hit).sum(),
        eq_fp=b,
        eq_base=(x > 0).sum(),
        eq_new=(z > 0).sum(),
        **{"eq_ref" + str(k): (x >= k).sum() for k in LEADS},
        **{"eq_arm" + str(k): (z >= k).sum() for k in LEADS},
        **{
            "fresh_at" + str(k): (
                (g.off.to_numpy()[at] < 0.05) & (times[hit] >= k)
            ).sum()
            for k in LEADS
        },
        **{
            "high_at" + str(k): ((g.both.to_numpy()[at] > 0) & (times[hit] >= k)).sum()
            for k in LEADS
        },
        **{"at" + str(k): (times >= k).sum() for k in LEADS},
        **{"exact" + str(k): (times == k).sum() for k in LEADS},
    )


def subgroups(g, state, k, arms, tag, layer, code, tables):
    ev = state["ev"]
    for j, i in enumerate(ev):
        day = CAL[g.i.iloc[i]]
        t = int(arms["Z"]["times"][j])
        row = dict(
            phase=tag,
            layer=layer,
            code=code,
            sector=g.sector.iloc[i],
            event=k,
            date=day,
            year=day[:4],
            high=int(g.both.iloc[i - t]) if t else None,
            fresh=int(g.off.iloc[i - t] < 0.05) if t else None,
            **{arm: int(val["times"][j]) for arm, val in arms.items()},
        )
        tables["events"].append(row)
    for arm in ["B", "Z", "P"]:
        if arm not in arms:
            continue
        for i in arms[arm]["ids"]:
            y = state["y"][i]
            status = (
                "hit"
                if y == 1
                else "false"
                if y == 0
                else "pending"
                if i >= len(g) - 11
                else "unknown"
            )
            tables["alerts"].append(
                {
                    "phase": tag,
                    "layer": layer,
                    "code": code,
                    "event": k,
                    "arm": arm,
                    "date": CAL[g.i.iloc[i]],
                    "status": status,
                    "high": int(g.both.iloc[i]),
                    "fresh": int(g.off.iloc[i] < 0.05),
                }
            )
    if code not in FARM:
        return
    for name in ["hog", "ratio", "sow", "near", "weekly_pair"]:
        flag = g[name] if name != "weekly_pair" else (g.hog + g.ratio) / 2
        for sign in (0, 1):
            ids = state["full"] & g.up.eq(1).to_numpy() & flag.eq(sign).to_numpy()
            tables["industry"].append(
                {
                    "phase": tag,
                    "layer": layer,
                    "code": code,
                    "event": k,
                    "signal": name,
                    "adverse": sign,
                    "n": ids.sum(),
                    "positive": state["y"][ids].sum(),
                    "expected": arms["Z"]["p"][ids].sum(),
                }
            )


def evaluate(frame, tag, tables):
    lo, hi = phase(tag)
    counts = []
    for layer in LAYERS:
        src = frame[frame.layer == layer]
        shifts = defaultdict(lambda: np.zeros(hi - lo))
        if tag == "eval":
            for typ in TARGETS:
                used = src[
                    (src.code != MY) & src["B_" + typ].notna() & src["y_" + typ].notna()
                ].copy()
                for a in ("B", "Z"):
                    used["loss_" + a] = (used[a + "_" + typ] - used["y_" + typ]) ** 2
                for col in ("sector", "year"):
                    for label in used[col].unique():
                        for drop in (0, 1):
                            rows = used[(used[col] == label) != bool(drop)]
                            tables["loss_groups"].append(
                                {
                                    "layer": layer,
                                    "event": typ,
                                    "group": col,
                                    "value": label,
                                    "omit": drop,
                                    "n": len(rows),
                                    "gain": 100
                                    * (1 - rows.loss_Z.sum() / rows.loss_B.sum()),
                                }
                            )
        for k in (*TARGETS, "any"):
            if k != "any" and tag == "eval":
                infer(src, layer, k, tables)
            for code, g in src.groupby("code"):
                g = g.reset_index(drop=True)
                state = make(g, k)
                farm = code in FARM
                groups = (
                    ["MY"] if code == MY else ["pool"] + (["peers"] if farm else [])
                )
                for budget in (8, 4, 12):
                    names = list(SETS) if budget == 8 else ["B", "Z"]
                    if farm and budget == 8:
                        names += ["P", "lateP"]
                    arms = {arm: alarms(state, arm, budget) for arm in names}
                    if budget == 8:
                        subgroups(g, state, k, arms, tag, layer, code, tables)
                        if code != MY and tag == "eval" and k != "any":
                            # Preserve synchronous offsets. Ineligible source/destination pairs never count.
                            for arm in ["B", "Z"]:
                                flags = np.zeros(len(g))
                                flags[arms[arm]["good"]] = 1
                                # Each alarm covers the ten subsequent event days.
                                for j in LEADS:
                                    hit = sum(np.roll(flags, d) for d in range(j, 11))
                                    hit[:j] = 0
                                    if j < 10:
                                        hit[:10] = [
                                            flags[
                                                max(0, q - 10) : max(0, q - j + 1)
                                            ].sum()
                                            for q in range(10)
                                        ]
                                    mask = np.zeros(len(g))
                                    mask[state["ev"]] = 1
                                    seq = np.rint(
                                        np.fft.irfft(
                                            np.fft.rfft(mask) * np.fft.rfft(hit).conj(),
                                            n=len(g),
                                        )
                                    )
                                    assert seq[0] == sum(arms[arm]["times"] >= j)
                                    shifts[k, j] += seq * (1 if arm == "Z" else -1)
                    for arm, result in arms.items():
                        details = by_group(
                            g,
                            state,
                            result,
                            arms["Z" if arm in ("P", "lateP") else "B"],
                        )
                        for group in groups:
                            if group == "pool" and arm in ("P", "lateP"):
                                continue
                            counts.append(
                                dict(
                                    phase=tag,
                                    layer=layer,
                                    group=group,
                                    event=k,
                                    budget=budget,
                                    arm=arm,
                                    **details,
                                )
                            )
        for (kind, j), val in shifts.items():
            tables["shifts"].append(
                {
                    "layer": layer,
                    "event": kind,
                    "lead": j,
                    "actual": val[0],
                    "offsets": len(val) - 1,
                    "tail": (val[1:] >= val[0]).mean(),
                }
            )
    tables["summary"].extend(summarize(counts))


def diagnostics(tables, power):
    frame = pd.DataFrame(tables["events"])
    for layer in LAYERS:
        for ev in TARGETS:
            x = frame[
                (frame.phase == "eval")
                & (frame.layer == layer)
                & (frame.code != MY)
                & (frame.event == ev)
            ]
            for key in ["sector", "year"]:
                for label, chunk in x.groupby(key):
                    for drop, sub in [(False, chunk), (True, x.drop(chunk.index))]:
                        r = {
                            "layer": layer,
                            "event": ev,
                            "group": key,
                            "value": label,
                            "omit": int(drop),
                            "n": len(sub),
                        }
                        for j in LEADS:
                            r["gain" + str(j)] = 100 * (
                                (sub.Z >= j).mean() - (sub.B >= j).mean()
                            )
                        tables["stability"].append(r)
    for block in [60, 20, 120]:
        tests = sorted(
            (z for z in tables["tests"] if z["block"] == block), key=lambda z: z["p"]
        )
        assert len(tests) == 20
        holm = 0
        for i, t in enumerate(tests):
            holm = max(holm, min(1, t["p"] * (20 - i)))
            t["holm"] = holm
            t["bonf87"] = min(1, t["p"] * 87)
            t["power"] = power.loc[(t["layer"], t["event"], t["metric"]), "power"]
            t["formal"] = "INCONCLUSIVE"
