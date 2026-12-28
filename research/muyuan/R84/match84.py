"""Same waiting time diagnostics. Compare within elapsed days, with cash cases counted elsewhere."""

import numpy as np
import pandas as pd
from data84 import END, MY, SPLIT
from score83 import table


def elapsed(panels, events, out):
    rows = []
    for e in events.itertuples(index=False):
        if not np.isfinite(e.ready):
            continue
        if e.code != MY and not (SPLIT <= e.watch_i and e.ready < END):
            continue
        g = panels[e.code]
        low = g.close.iat[e.low]
        c = g.close.to_numpy()
        for day in range(6):
            t = e.s + day
            seen = c[e.s : t + 1]
            if max(seen) >= 1.07 * low:
                break
            if g.blocked.iat[t + 1]:
                continue
            earlier = np.flatnonzero(seen < low)
            for arm in ["V", "D", "R", "H", "P"]:
                hit = getattr(e, arm)
                if hit < day:
                    continue
                if arm == "R":
                    if (
                        not len(earlier)
                        or not 1 <= day - earlier[0] <= 3
                        or min(seen) < 0.97 * low
                    ):
                        continue
                elif len(earlier):
                    continue
                rows.append(
                    {
                        "sample": "MY" if e.code == MY else "peers",
                        "arm": arm,
                        "age": day,
                        "signal": hit == day,
                        "risk": int(min(c[t + 1 : e.s + 21]) < low),
                        "gain": c[e.s + 20] / g.open.iat[t + 1] - 1,
                    }
                )
    result = []
    for (sample, arm, day), block in pd.DataFrame(rows).groupby(
        ["sample", "arm", "age"]
    ):
        selected = block[block.signal]
        other = block[~block.signal]
        result.append(
            {
                "sample": sample,
                "arm": arm,
                "day": day,
                "yes": len(selected),
                "other": len(other),
                "risk": selected.risk.mean(),
                "other_risk": other.risk.mean(),
                "ret": selected.gain.mean(),
                "other_ret": other.gain.mean(),
            }
        )
    a = pd.DataFrame(result)
    table(out / "elapsed.csv", a)
    combined = []
    for (sample, arm), g in a.groupby(["sample", "arm"]):
        v = g[(g.yes > 0) & (g.other > 0)]
        if v.empty:
            continue
        values = {
            k: np.average(v[k], weights=v.yes)
            for k in ["risk", "other_risk", "ret", "other_ret"]
        }
        combined.append(
            dict(
                sample=sample,
                arm=arm,
                bought=g.yes.sum(),
                comparable=v.yes.sum(),
                **values,
            )
        )
    table(out / "same_day.csv", combined)
