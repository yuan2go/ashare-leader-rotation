"""Post-result R1 attribution up to the first account reset, without overlapping segments."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data86 import inputs, prev
from score83 import table


def run(ev, dest):
    out = dest / "report"
    a = (
        pd.read_csv(out / "accounts.csv", dtype={"code": str})
        .query("scene=='normal'")
        .set_index(["sample", "code", "arm"])
    )
    panels, _, _ = inputs(ev)
    rows = []
    for code, g in panels.items():
        c, o = g.close.to_numpy(), g.open.to_numpy()
        for sample in ["MY_all", "MY_eval"] if code == prev.MY else ["peers"]:
            lo, end = (0, len(c)) if sample == "MY_all" else prev.bounds(g)
            breaks = prev.baseline(g, lo, end)
            gain = 0.0
            for j, b in enumerate(breaks):
                u = b["u"]
                next_t = breaks[j + 1]["t"] if j + 1 < len(breaks) else end
                if u is None or u + 1 >= next_t or u + 2 >= end or g.blocked.iat[u + 2]:
                    continue
                x = min(next_t + 1, u + 21, end)
                if x < end:
                    assert g.can_sell.iat[x]
                flag = c[u + 1] >= min(c[u - 5 : u])
                r = np.log((o[x] if x < end else c[end - 1]) / o[u + 2])
                gain += r * flag
                rows.append(
                    {
                        "sample": sample,
                        "code": code,
                        "year": g.dt.iat[u][:4],
                        "day": g.dt.iat[u],
                        "chosen": int(flag),
                        "span": x - u - 2,
                        "reset": int(next_t < u + 20 and next_t + 1 < end),
                        "log_change": r,
                        "full": np.log(c[u + 20] / o[u + 2])
                        if u + 20 < end
                        else np.nan,
                    }
                )

            def gross(k, s=sample, key=code):
                return np.log1p(a.loc[(s, key, k), "gross"])

            assert np.isclose(gain, gross("R1") - gross("E"), atol=1e-8)
    allrows = pd.DataFrame(rows)
    table(out / "intervals.csv", allrows)
    records = []
    for sample, d in allrows.groupby("sample"):
        stocks = d.code.nunique()
        for comparison, frame, field in [
            ("account", d, "log_change"),
            ("mature_cut", d[d.full.notna()], "log_change"),
            ("mature_full", d[d.full.notna()], "full"),
        ]:
            rng = np.random.default_rng(8602)
            simulated = np.zeros(10000)
            for _, block in frame.groupby(["code", "year"]):
                n = int(block.chosen.sum())
                if not n:
                    continue
                ix = np.argpartition(
                    rng.random((len(simulated), len(block))), n - 1, axis=1
                )[:, :n]
                simulated += block[field].to_numpy()[ix].sum(axis=1) / stocks
            q = frame[frame.chosen == 1]
            actual = q[field].sum() / stocks
            records.append(
                {
                    "sample": sample,
                    "comparison": comparison,
                    "eligible": len(frame),
                    "buys": len(q),
                    "resets": q.reset.sum(),
                    "positive": q[field].gt(0).sum(),
                    "observed": actual,
                    "top10": q[field].nlargest(10).sum() / stocks,
                    "mean": simulated.mean(),
                    "low": np.quantile(simulated, 0.025),
                    "high": np.quantile(simulated, 0.975),
                    "p": (1 + (simulated >= actual - 1e-12).sum()) / 10001,
                }
            )
    table(out / "bridge.csv", records)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
