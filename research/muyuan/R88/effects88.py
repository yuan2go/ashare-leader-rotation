"""Post-stratified diagnostics. Short and long are never decision inputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data88 import CLOCKS
from score83 import table


def read(folder, name):
    return pd.read_csv(folder / (name + ".csv"), dtype={"code": str})


def random_exit(a, k):
    pool = a[a.arm == "All" + str(k)]
    b = a[a.arm == "Exit" + str(k)]
    x = pool.merge(b, on=["code", "signal"], validate="1:1", suffixes=("", "_chosen"))
    assert len(x) == len(pool) == len(b)
    np.testing.assert_allclose(
        x.delta_chosen, x.delta * (x.early_chosen > 0), atol=1e-9
    )
    g = x[x.early > 0].copy()
    g["year"] = g.entry.str[:4]
    rng = np.random.default_rng(8801)
    sims = np.zeros(10000)
    for _, v in g.groupby(["code", "year"]):
        n = (v.early_chosen > 0).sum()
        if n:
            take = np.argpartition(rng.random((len(sims), len(v))), n - 1, axis=1)[
                :, :n
            ]
            sims += v.delta.to_numpy()[take].sum(axis=1)
    total = b.delta.sum()
    return {
        "k": k,
        "n": len(b),
        "eligible": len(g),
        "short_eligible": g.short.sum(),
        "selected": b.early.gt(0).sum(),
        "short_selected": b.loc[b.early > 0, "short"].sum(),
        "actual": total / len(b),
        "random": sims.mean() / len(b),
        "low": np.quantile(sims, 0.025) / len(b),
        "high": np.quantile(sims, 0.975) / len(b),
        "p": (1 + (sims >= total - 1e-9).sum()) / 10001,
    }


def run(dest):
    folder = dest / "report"
    a = read(folder, "pairs")
    a["year"] = a.entry.str[:4]
    effects = []
    choices = []
    for sample, g in a.groupby("sample"):
        for k in CLOCKS:
            choices.append({"sample": sample, **random_exit(g, k)})
        for arm, b in g.groupby("arm"):
            for kind in ["all", "year", "sector", "short", "winner", "large_win"]:
                if kind == "all":
                    parts = [("all", b)]
                elif kind in ["winner", "large_win"]:
                    parts = [
                        ("yes", b[b.base > (0 if kind == "winner" else 0.2 - 1e-12)])
                    ]
                else:
                    parts = b.groupby(kind)
                for value, v in parts:
                    effects.append(
                        {
                            "sample": sample,
                            "arm": arm,
                            "group": kind,
                            "value": value,
                            "n": len(v),
                            "early": (v.early > 0).sum(),
                            "restore": v.restore.sum(),
                            "extended": v.extended.sum(),
                            "better": (v.delta > 1e-9).sum(),
                            "worse": (v.delta < -1e-9).sum(),
                            "base": v.base.mean(),
                            "gross": v.gross.mean(),
                            "gain": v.delta.mean(),
                            "saved": v.delta.clip(lower=0).mean(),
                            "miss": -v.delta.clip(upper=0).mean(),
                            "loss": -v.gross.clip(upper=0).mean(),
                            "old_loss": -v.base.clip(upper=0).mean(),
                        }
                    )
    table(folder / "effects.csv", effects)
    table(folder / "random.csv", choices)
    risk = read(folder, "risk")
    risk["state"] = np.select(
        [risk.weak.eq(1), risk.strong.eq(1)], ["weak", "strong"], default="middle"
    )
    states = []
    for (s, k, state), v in risk.groupby(["sample", "k", "state"]):
        states.append(
            {
                "sample": s,
                "k": k,
                "state": state,
                "n": len(v),
                "mature": v.net.count(),
                "failure": v.F.mean(),
                "down": v.D.mean(),
                "hold_net": v.net.mean(),
                "median_net": v.net.median(),
            }
        )
    table(folder / "states.csv", states)
    print(len(a), "paired cycles", len(risk), "risk decisions")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
