"""Decompose what is given back, added and lost after the fifth open-to-open interval."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data89 import PREV
from score83 import table

KEY = ["sample", "code", "entry"]


def read(dest, name):
    return pd.read_csv(dest / "report" / (name + ".csv"), dtype={"code": str})


def randomize(b, arm):
    # Same number of assignments in each entry-year and symbol.
    data = b.pivot(index=KEY, columns="arm", values="gross")
    attrs = b[b.arm == "E"].set_index(KEY).reindex(data.index)
    take = attrs["profit" if arm == "Profit" else "strong"].astype(bool)
    other = data.E if arm == "Profit" else data.Half
    high = data.Half if arm == "Profit" else data.AllExtend
    np.testing.assert_allclose(np.where(take, high, other), data[arm], atol=1e-9)
    rng = np.random.default_rng(8901)
    x = data.reset_index()
    inc = high - other
    total = (other - data.E).sum()
    sims = np.full(10000, total)
    overlap = 0
    for _, z in x.groupby(["code", x.entry.str[:4]]):
        v = inc.iloc[z.index].to_numpy()
        n = take.iloc[z.index].sum()
        if n == len(v):
            sims += v.sum()
        elif n:
            overlap += n
            idx = np.argpartition(rng.random((len(sims), len(v))), n - 1, axis=1)[:, :n]
            sims += v[idx].sum(axis=1)
    actual = (data[arm] - data.E).sum()
    return {
        "arm": arm,
        "n": len(b[b.arm == "E"]),
        "selected": take.sum(),
        "overlap": overlap,
        "actual": actual / len(x),
        "mean": sims.mean() / len(x),
        "low": np.quantile(sims, 0.025) / len(x),
        "high": np.quantile(sims, 0.975) / len(x),
        "p": (1 + (sims >= actual - 1e-9).sum()) / 10001,
    }


def decompose(b):
    five = b[b.arm == "All5"][KEY + ["gross"]].rename(columns={"gross": "five"})
    x = b.merge(five, on=KEY, validate="m:1")
    x["giveback"] = (x.five.clip(lower=0) - x.gross.clip(lower=0)).clip(lower=0)
    x["principal"] = (x.five.clip(upper=0) - x.gross.clip(upper=0)).clip(lower=0)
    x["upside"] = (x.gross - x.five).clip(lower=0)
    np.testing.assert_allclose(
        x.gross - x.five, x.upside - x.giveback - x.principal, atol=1e-9
    )
    x["year"] = x.entry.str[:4]
    x["duration"] = pd.cut(
        x.held, [0, 5, 10, 20, np.inf], labels=["1-5", "6-10", "11-20", "21+"]
    )
    return x


def run(dest):
    p = decompose(read(dest, "pairs"))
    rows = []
    random = []
    for sample, all_rows in p.groupby("sample"):
        active = all_rows[all_rows.active == 1]
        for arm in ["Profit", "Split"]:
            random.append({"sample": sample, **randomize(active, arm)})
        for arm, g in all_rows.groupby("arm"):
            a = g[g.active == 1]
            for field in [
                "all",
                "active",
                "duration",
                "sector",
                "year",
                "profit",
                "strong",
                "big",
            ]:
                if field == "all":
                    parts = [("all", g)]
                elif field == "active":
                    parts = [("all", a)]
                elif field == "big":
                    parts = [(">=20%", g[g.base >= 0.2 - 1e-12])]
                elif field == "duration":
                    parts = g.groupby(field, observed=True)
                else:
                    parts = a.groupby(field)
                for key, q in parts:
                    rows.append(
                        dict(
                            sample=sample,
                            arm=arm,
                            group=field,
                            value=key,
                            n=len(q),
                            early=q.early.gt(0).sum(),
                            protect=q.protect.gt(0).sum(),
                            better=q.delta.gt(1e-9).sum(),
                            worse=q.delta.lt(-1e-9).sum(),
                            **q[
                                [
                                    "base",
                                    "gross",
                                    "five",
                                    "delta",
                                    "giveback",
                                    "principal",
                                    "upside",
                                ]
                            ]
                            .mean()
                            .to_dict(),
                        )
                    )
    table(dest / "report/effects.csv", rows)
    table(dest / "report/random.csv", random)
    summary = []
    for sample, g in p[p.active == 1].groupby("sample"):
        for arm, v in g.groupby("arm"):
            mid = v[v.held <= 10]
            long = v[v.held > 20]
            if sample == "peers":
                assert len(mid) == 288 and len(long) == 33 and len(v) == 469
            base = g[(g.arm == "E") & (g.held <= 10)]
            frac = long.gross.sum() / long.base.sum() if long.base.sum() > 0 else np.nan
            gain = base.giveback.mean() - mid.giveback.mean()
            summary.append(
                {
                    "sample": sample,
                    "arm": arm,
                    "mid": len(mid),
                    "mean_mid": mid.gross.mean(),
                    "giveback_mid": mid.giveback.mean(),
                    "saved": gain,
                    "long": len(long),
                    "mean_long": long.gross.mean(),
                    "retention": frac,
                    "both": int(gain > 1e-9 and frac >= 0.8),
                    "active_delta": v.delta.mean(),
                }
            )
    table(dest / "report/balance.csv", summary)
    ref = read(PREV, "pairs")
    assert len(p[p.arm == "E"]) == len(ref[ref.arm == "E"])
    print("Reconciled", len(p), "cycles")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
