"""Wave-clustered inference. Skip payoffs are zero; unresolved trades are not zero."""

from math import ceil

import numpy as np
from rules79 import ARMS, SCENES


def first(rows):
    seen = {}
    for z in rows:
        seen.setdefault(z["wave"], z)
    return list(seen.values())


def shape(events):
    reject = [z for z in events if z["kind"] == "R" and not z["G"]]
    for scope, group in (("all", reject), ("first", first(reject))):
        for gate in ("persistent", "weak", "clean", "late"):
            labels = {
                k: [z for z in group if z["label"] == k]
                for k in ("top", "relay", "timeout", "pending")
            }
            t, r = labels["top"], labels["relay"]
            hits, false = sum(z[gate] for z in t), sum(z[gate] for z in r)
            yield {
                "scope": scope,
                "gate": gate,
                "n": len(group),
                "unknown": sum(not z["available"] for z in group),
                "top": len(t),
                "relay": len(r),
                "timeout": len(labels["timeout"]),
                "pending": len(labels["pending"]),
                "hits": hits,
                "false": false,
                "spread_pp": 100 * (hits / len(t) - false / len(r)) if t and r else "",
            }


def boot(group, values):
    if not group:
        return {}
    keys = np.array([z["wave"] for z in group])
    waves, idx = np.unique(keys, return_inverse=True)
    n = len(waves)
    if n < 2:
        return {"waves": n}
    totals = np.zeros((n, 3))
    np.add.at(totals, idx, np.column_stack((values, np.ones(len(group)))))
    rng = np.random.default_rng(79)
    # Integer cluster counts give the same law as drawing n waves with replacement.
    sample = rng.multinomial(n, np.full(n, 1 / n), size=5000) @ totals
    leave = totals.sum(axis=0) - totals
    out = {"waves": n}
    for i, key in enumerate(("shares", "nav")):
        mu = values[:, i].mean()
        x = sample[:, i] / sample[:, 2]
        drop = leave[:, i] / leave[:, 2]
        out[key + "_lo"], out[key + "_hi"] = np.quantile(x, [0.025, 0.975])
        out[key + "_drop_min"] = drop.min()
        out[key + "_drop_max"] = drop.max()
        out[key + "_p"] = (1 + int(np.count_nonzero(x - mu >= mu - 1e-10))) / 5001
    return out


def paired(group, arm, ref, scope, scene, bootstrap):
    # Unavailable forward paths are dropped for all arms on the same keys.
    ready = [z for z in group if z["eligible"]]
    r = {
        "scene": scene,
        "scope": scope,
        "arm": arm,
        "ref": ref,
        "n": len(ready),
        "excluded": len(group) - len(ready),
    }
    if not ready:
        return r

    def payoff(z, k):
        return (z["change"], z["net20"]) if z.get(k, 0) else (0, 0)

    a, b = [np.asarray([payoff(z, k) for z in ready], dtype=float) for k in (arm, ref)]
    diff = a - b
    q = ceil(len(a) / 10)
    deep = np.array([z.get("deep") == 1 for z in ready])
    r.update(
        trades=sum(z[arm] for z in ready),
        changed=sum(z[arm] != z.get(ref, 0) for z in ready),
        positive=int((diff[:, 0] > 0).sum()),
        negative=int((diff[:, 0] < 0).sum()),
        no_lot_loss=sum(z[arm] and z["best"] < 100 and z["change"] < 0 for z in ready),
        shares=diff[:, 0].mean(),
        nav=diff[:, 1].mean(),
        total_shares=diff[:, 0].sum(),
        total_nav=diff[:, 1].sum(),
        tail_a=np.sort(a[:, 0])[:q].mean(),
        tail_ref=np.sort(b[:, 0])[:q].mean(),
        deep_traded=int(sum(z[arm] and z["deep"] == 1 for z in ready)),
        deep_delta=diff[deep, 0].sum(),
        late_covers=sum(z[arm] and z["after20"] for z in ready),
    )
    if bootstrap:
        r.update(boot(ready, diff))
    return r


def holm(primary):
    vals = sorted(
        (r.get(k + "_p", 1.0), r["arm"], k) for r in primary for k in ("shares", "nav")
    )
    assert len(vals) == 4
    prior = 0.0
    for j, (p, arm, k) in enumerate(vals):
        prior = max(prior, min(1.0, p * (4 - j)))
        yield {"arm": arm, "metric": k, "p": p, "holm": prior}


def summarize(obs):
    for scene in SCENES:
        all_rows = [z for z in obs if z["scene"] == scene]
        group = [z for z in all_rows if z["kind"] == "R" or z["B"] or z["AB"]]
        for arm in ARMS[1:]:
            pool = all_rows if arm.startswith("late_") else group
            added = [z for z in pool if z[arm] and not z["U"]]
            scopes = {
                "all": pool,
                "first": first(pool),
                "added": added,
                "first_added": first(added),
                "early": [z for z in pool if z["origin"] < "2021"],
                "later": [z for z in pool if z["origin"] >= "2021"],
            }
            if arm == "B":
                for label in ("top", "relay", "timeout", "pending"):
                    scopes["turn_" + label] = [z for z in added if z["label"] == label]
            for name, part in scopes.items():
                yield paired(
                    part,
                    arm,
                    "U",
                    name,
                    scene,
                    name in ("all", "first", "added", "first_added")
                    and scene in ("base", "T2"),
                )
        for arm in ("late_A", "late_B"):
            yield paired(all_rows, arm, "late_U", "all", scene, scene in ("base", "T2"))
        for ref in ("W", "X"):
            for scope, part in (("all", group), ("first", first(group))):
                yield paired(part, "A", ref, scope, scene, scene in ("base", "T2"))
