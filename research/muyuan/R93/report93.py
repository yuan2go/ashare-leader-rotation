"""Summaries on common matured horizons. No historical stock, membership or quote rows exported."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data93 import ARMS, MY, OLD, SPLIT, TARGETS, WINDOWS, save, sha, verify
from detail91 import long_audit
from report83 import auc
from score83 import table


def corr(x, y):
    if len(x) < 2 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return np.nan
    return np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1]


def stages(g):
    blocks = {}
    for task, part in g.groupby("task"):
        name = task.split("_")[1]
        blocks[name] = part.set_index(
            ["code", "watch"], verify_integrity=True
        ).sort_index()
    ref = blocks["Long"]
    for b in blocks.values():
        assert b.index.equals(ref.index)
    out, risk, space, probability = [], [], [], []
    for arm in ARMS:
        hazards = np.stack(
            [blocks["Break" + str(h)]["aux_" + arm] for h in WINDOWS], axis=1
        )
        obs = np.stack([blocks["Break" + str(h)].target for h in WINDOWS], axis=1)
        risks = np.stack([blocks["Break" + str(h)][arm] for h in WINDOWS], axis=1)
        survival = np.cumprod(1 - hazards, axis=1)
        for j, h in enumerate(WINDOWS):
            a = np.isfinite(risks[:, j]) & np.isfinite(obs[:, j])
            np.testing.assert_allclose(
                risks[a, j], hazards[a, j] * (survival[a, j - 1] if j else 1)
            )
            alive = a & (obs[:, :j].sum(1) == 0)
            y = obs[alive, j]
            p = hazards[alive, j]
            risk.append(
                {
                    "arm": arm,
                    "end": h,
                    "eligible": len(ref),
                    "mature": int(np.isfinite(obs[:, j]).sum()),
                    "scored": a.sum(),
                    "alive": alive.sum(),
                    "positive": y.sum(),
                    "conditional": y.mean() if len(y) else np.nan,
                    "q": p.mean() if len(p) else np.nan,
                    "auc": auc(y, p),
                    "brier": np.mean((y - p) ** 2) if len(y) else np.nan,
                }
            )
            b = blocks["P5by" + str(h)]
            use = b[arm].notna() & b.target.notna()
            obs_u = b.loc[use, "before" + str(h)].to_numpy()
            v = b.loc[use, "s20"].to_numpy()
            low, mid, high = [
                b.loc[use, arm + "_q" + str(q)].to_numpy() for q in (25, 50, 75)
            ]
            if len(mid):
                pred = np.expm1(mid * v)
                actual = np.expm1(obs_u)
                space.append(
                    {
                        "arm": arm,
                        "end": h,
                        "n": len(mid),
                        "median": np.median(actual),
                        "pred_median": np.median(pred),
                        "actual_mean": actual.mean(),
                        "upper_quartile": np.quantile(actual, 0.75),
                        "mae_pp": 100 * np.mean(np.abs(pred - actual)),
                        "rank": corr(pred, actual),
                        "normalized": corr(mid, obs_u / v),
                        "coverage": ((low <= obs_u / v) & (high >= obs_u / v)).mean(),
                    }
                )
        use = np.isfinite(obs).all(1) & np.isfinite(risks).all(1)
        if use.any():
            y = np.column_stack([obs[use], 1 - obs[use].sum(1)])
            p = np.column_stack([risks[use], survival[use, -1]])
            np.testing.assert_allclose(p.sum(1), 1.0)
            assert (y >= 0).all()
            for j, h in enumerate([*WINDOWS, "survive"]):
                out.append(
                    {
                        "arm": arm,
                        "end": h,
                        "n": len(y),
                        "events": y[:, j].sum(),
                        "rate": y[:, j].mean(),
                        "prob": p[:, j].mean(),
                        "auc": auc(y[:, j], p[:, j]),
                        "multi_brier": ((p - y) ** 2).sum(1).mean(),
                    }
                )
        prev_p = prev_y = None
        for x in TARGETS:
            p = np.stack([blocks[f"P{x}by{h}"][arm] for h in WINDOWS], axis=1)
            y = np.stack([blocks[f"P{x}by{h}"].target for h in WINDOWS], axis=1)
            use = np.isfinite(p).all(1) & np.isfinite(y).all(1)
            if prev_p is not None:
                assert not (p > prev_p + 1e-12).any() and not (y > prev_y).any()
            prev_p, prev_y = p, y
            if not use.any():
                continue
            v = np.diff(p[use], axis=1, prepend=0)
            w = np.diff(y[use], axis=1, prepend=0)
            assert np.all(v >= -1e-12) and np.all(w >= 0)
            for j, h in enumerate(WINDOWS):
                probability.append(
                    {
                        "arm": arm,
                        "end": h,
                        "x": x,
                        "n": len(v),
                        "actual": y[use, j].mean(),
                        "pred": p[use, j].mean(),
                        "stage_n": w[:, j].sum(),
                        "stage": w[:, j].mean(),
                        "stage_pred": v[:, j].mean(),
                    }
                )
    return {"phases": out, "hazards": risk, "space": space, "targets": probability}


def details(d, e):
    result = {}
    v = d.merge(
        e[["code", "k", "watch", "s20", "before3", "before10", "before20"]],
        on=["code", "k", "watch"],
        validate="m:1",
    )
    assert len(v) == len(d)
    for (layer, my, k), g in v.groupby(["layer", v.code.eq(MY), "k"]):
        for key, rows in stages(g).items():
            result.setdefault(key, []).extend(
                dict(layer=layer, sample="MY" if my else "peers", k=k, **r)
                for r in rows
            )
    result.update(long_audit(d))
    # Descriptive only: direction of the recent-low signal within next-gap bins.
    z = d[d.code.ne(MY) & d.task.str.endswith("Break3")].dropna(
        subset=["target", "Z", "Raise"]
    )
    z = z.merge(
        e[["code", "watch", "k", "raise_low", "next_gap"]],
        on=["code", "watch", "k"],
        validate="m:1",
    )
    z["raised"] = z.raise_low.gt(0)
    z["bin"] = np.searchsorted([1, 2], z.next_gap, side="right")
    result["support_profile"] = z.groupby(
        ["layer", "k", "bin", "raised"], as_index=False
    ).agg(
        n=("target", "size"),
        broken=("target", "sum"),
        rate=("target", "mean"),
        gap=("next_gap", "mean"),
        full=("Z", "mean"),
        no_raise=("Raise", "mean"),
    )
    return result


def reconcile(d, old):
    prior = pd.read_parquet(old / "eval.parquet")
    key = ["code", "watch", "i", "layer", "task"]
    for target in ("First", "Long"):
        a = d[d.task.str.endswith(target)]
        b = prior[prior.task.str.endswith(target)]
        c = a.merge(b, on=key, validate="1:1", suffixes=("", "_old"))
        assert len(a) == len(b) == len(c)
        for name in ["target", "ready", "B", "Z", "gate_B", "gate_Z"]:
            np.testing.assert_allclose(
                c[name], c[name + "_old"], atol=1e-9, rtol=1e-8, equal_nan=True
            )
        np.testing.assert_allclose(
            c.Peer, c.Relative, atol=1e-9, rtol=1e-8, equal_nan=True
        )
        if target == "First":
            for x in TARGETS:
                a = d[d.task.str.endswith(f"P{x}by20")].copy()
                a["task"] = a.k.astype(str) + "_First"
                z = a.merge(b, on=key, validate="1:1", suffixes=("", "_old"))
                for arm in ("B", "Z"):
                    np.testing.assert_allclose(
                        z[arm],
                        z[arm + "_p" + str(x)],
                        atol=1e-9,
                        rtol=1e-8,
                        equal_nan=True,
                    )
    print("R92 forecasts reconciled", flush=True)


def report(dest, old):
    verify(dest, "eval")
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert sha(old / "eval.parquet") == lock["prior"]["92"]
    d = pd.read_parquet(dest / "eval.parquet")
    e = pd.read_parquet(
        dest / "events.parquet", filters=[("i", ">=", SPLIT), ("eligible", "=", True)]
    )
    reconcile(d, old)
    results = details(d, e)
    times = []
    for (layer, task, year), a in (
        d[d.code.ne(MY)]
        .dropna(subset=["target", *ARMS])
        .groupby(["layer", "task", "year"])
    ):
        brier = {arm: ((a[arm] - a.target) ** 2).mean() for arm in ARMS}
        times.append(
            dict(
                layer=layer,
                task=task,
                year=year,
                n=len(a),
                events=a.target.sum(),
                **{
                    arm: 100 * (1 - brier["Z"] / brier[arm]) if brier[arm] else np.nan
                    for arm in ARMS
                    if arm != "Z"
                },
            )
        )
    results["annual"] = times
    folder = dest / "report"
    folder.mkdir(exist_ok=True)
    for key, rows in results.items():
        table(folder / (key + ".csv"), rows)
    for path in [
        *(dest / "stats").glob("*.csv"),
        *(
            dest / filename
            for filename in ["rank_pairs.csv", "rank_steps.csv", "cal_history.csv"]
        ),
    ]:
        (folder / path.name).write_bytes(path.read_bytes())
    assert sha(folder / "long33.csv") == sha(OLD / "report/long33.csv")
    assert len(pd.read_csv(folder / "tests.csv")) == 5040
    save(
        folder / "audit.json",
        {
            "inputs": lock,
            "tables": {p.stem: sha(p) for p in sorted(folder.glob("*.csv"))},
            "private": {
                k: sha(dest / k)
                for k in ["dev.lock", "power.lock", "eval.lock", "rank.parquet"]
            },
            "strict_pit": "INCONCLUSIVE",
            "status": "DRAFT_NOT_LOCKED",
            "natural_oos": 0,
        },
    )
    print("published aggregates", len(list(folder.glob("*.csv"))), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    report(*map(Path, sys.argv[1:]))
