"""Audit paired predictions on identical outcome windows and refreshed price paths."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data95 import ARMS, MILESTONES, MY, SPLIT, save, sha, verify
from diag95 import diagnose
from report83 import auc
from score83 import table
from score95 import CUM, DRAWS, HOLM, N, signals

ID = ["code", "watch"]


def measure(y, p):
    return {
        "n": len(y),
        "pos": y.sum(),
        "rate": y.mean(),
        "pred": p.mean(),
        "auc": auc(y, p),
        "brier": np.mean((p - y) ** 2),
    }


def paired(d):
    main = d[
        d.task.isin([k + "_" + j for k in ("U0", "U3", "U5") for j in ("H", "L")])
    ].dropna(subset=["target", *ARMS])
    rows = []
    for (layer, sample), g in main.groupby(["layer", "sample"]):
        for label in ("H", "L"):
            streams = [
                g[g.task == k + "_" + label].set_index(ID) for k in ("U0", "U3", "U5")
            ]
            common = (
                streams[0]
                .index.intersection(streams[1].index)
                .intersection(streams[2].index)
            )
            if not len(common):
                continue
            y = streams[0].loc[common, "target"].to_numpy()
            for arm in ARMS:
                old = np.mean((streams[0].loc[common, arm].to_numpy() - y) ** 2)
                for f in streams:
                    a = f.loc[common]
                    np.testing.assert_array_equal(y, a.target)
                    out = measure(y, a[arm].to_numpy())
                    rows.append(
                        {
                            "layer": layer,
                            "sample": sample,
                            "task": a.task.iat[0],
                            "arm": arm,
                            **out,
                            "from_initial": 100 * (1 - out["brier"] / old)
                            if old > 0
                            else np.nan,
                        }
                    )
    return rows


def panels(d, e):
    fields = ["R", "D", "moving", "reclaimed", "started", "Late", "P10"]
    e = e[ID + ["clock", *fields]]
    dist = []
    changes = []
    for (layer, sample), g in d.groupby(["layer", "sample"]):
        f = g[g.task.str.endswith("_First")].set_index([*ID, "clock"])[
            ["upside"] + [m + q for m in ARMS for q in ("q25", "q50", "q75")]
        ]
        for p in MILESTONES:
            v = g[g.task.str.endswith("_" + p)].set_index([*ID, "clock"])
            f = f.join(v[["target", *ARMS]].add_prefix(p), validate="1:1", how="inner")
            assert len(f) == len(v)
        f = f.dropna().reset_index().merge(e, on=[*ID, "clock"], validate="1:1")
        for clock, a in f.groupby("clock"):
            groups = {"all": a}
            if clock == "U0":
                groups.update(lift=a[a.moving == 1], old=a[a.moving == 0])
            if clock == "U3":
                groups.update(
                    reclaim=a[a.reclaimed == 1], no_reclaim=a[a.reclaimed == 0]
                )
            if clock == "U5":
                groups.update(R=a[a.R == 1], D=a[a.D == 1], other=a[a.R + a.D == 0])
            for group, b in groups.items():
                if not len(b):
                    continue
                for arm in ARMS:
                    low, med, high = (b[arm + col] for col in ("q25", "q50", "q75"))
                    row = {
                        "layer": layer,
                        "sample": sample,
                        "clock": clock,
                        "group": group,
                        "arm": arm,
                        "n": len(b),
                        "actual_median": 100 * b.upside.median(),
                        "pred_median": 100 * med.median(),
                        "mae": 100 * (med - b.upside).abs().mean(),
                        "cover": b.upside.between(low, high).mean(),
                        "width": 100 * (high - low).mean(),
                    }
                    for p in MILESTONES:
                        row[p] = b[p + "target"].mean()
                        row[p + "_pred"] = b[p + arm].mean()
                    dist.append(row)
            if clock in ("U0", "D0"):
                continue
            start = f[f.clock.eq(clock[0] + "0")].set_index(ID)
            later = a.set_index(ID)
            same = later.index.intersection(start.index)
            if not len(same):
                continue
            for arm in ARMS:
                for step, frame in [("base", start), ("update", later)]:
                    x = frame.loc[same]
                    changes.append(
                        {
                            "layer": layer,
                            "sample": sample,
                            "clock": clock,
                            "step": step,
                            "arm": arm,
                            "n": len(x),
                            "actual_median": 100 * x.upside.median(),
                            "mae": 100 * (x.upside - x[arm + "q50"]).abs().mean(),
                            "pred_median": 100 * x[arm + "q50"].median(),
                            **{p: x[p + "target"].mean() for p in MILESTONES},
                            **{p + "_pred": x[p + arm].mean() for p in MILESTONES},
                        }
                    )
    return dist, changes


def late_calls(d, e):
    rows = []
    for (layer, task, sample), a in d[
        d.task.isin(["D0_S", "D0_Late", "D0_P10", "D3_P10", "DS_P10"])
    ].groupby(["layer", "task", "sample"]):
        frame = signals(a).merge(
            e[e.clock == "D0"][ID + ["Late", "S", "P10"]], on=ID, validate="1:1"
        )
        for arm in ARMS:
            g = frame[frame.Late.notna()]
            hit = g[g["fire_" + arm]]
            rows.append(
                {
                    "layer": layer,
                    "task": task,
                    "sample": sample,
                    "arm": arm,
                    "mature": len(g),
                    "scored": g[arm].count(),
                    "late": g.Late.sum(),
                    "restart": g.S.sum(),
                    "original10": g.P10.sum(),
                    "fire": len(hit),
                    "catch_late": hit.Late.sum(),
                    "catch_restart": hit.S.sum(),
                    "catch_original10": hit.P10.sum(),
                    "hit_target": hit.target.sum(),
                }
            )
    return rows


def summaries(dest):
    verify(dest, "eval")
    diagnose(dest)
    d = pd.read_parquet(dest / "eval.parquet")
    d["sample"] = np.where(d.code == MY, "MY", "peers")
    e = pd.read_parquet(dest / "events.parquet")
    dist, changes = panels(d, e)
    rows = []
    for (layer, task, sample, year), a in d.dropna(subset=["target", *ARMS]).groupby(
        ["layer", "task", "sample", "year"]
    ):
        for arm in ARMS:
            rows.append(
                {
                    "layer": layer,
                    "sample": sample,
                    "task": task,
                    "arm": arm,
                    "year": year,
                    **measure(a.target.to_numpy(), a[arm].to_numpy()),
                }
            )
    for k, values in {
        "paired": paired(d),
        "distribution": dist,
        "refresh": changes,
        "annual": rows,
        "late_calls": late_calls(d, e),
    }.items():
        table(dest / "details" / (k + ".csv"), values)
    print("paired, dynamic and annual forecasts verified", flush=True)


def threshold_check(dest):
    """Report near-edge sensitivity without ever changing the R93 comparison."""
    a = pd.read_parquet(dest / "events.parquet")
    a = a[a.ordinary & a.eligible & a.space.notna()].copy()
    a["pool"] = np.where(a.code == MY, "MY", a.cohort)
    rows = []
    for (pool, k), g in a[a.i >= SPLIT].groupby(["pool", "clock"]):
        for p in (5, 10, 15):
            q = np.log1p(p / 100)
            actual = g["P" + str(p)]
            assert np.array_equal(actual, g.space >= q)
            rows.append(
                {
                    "pool": pool,
                    "clock": k,
                    "threshold": p,
                    "n": len(g),
                    "hit": actual.sum(),
                    "tight": (g.space >= q + 1e-12).sum(),
                    "loose": (g.space >= q - 1e-12).sum(),
                    "level_compare": (np.exp(g.space) >= 1 + p / 100).sum(),
                }
            )
    return rows


def publish(dest):
    verify(dest, "eval")
    out = dest / "report"
    out.mkdir(exist_ok=True)
    table(dest / "details/precision.csv", threshold_check(dest))
    names = (
        "precision",
        "paired",
        "distribution",
        "refresh",
        "annual",
        "late_calls",
        "coverage",
        "state",
        "breaks",
        "starts",
        "wait",
        "tests",
        "models",
        "folds",
        "shifts",
        "equal",
        "deletions",
        "power",
    )
    digests = {}
    for k in names:
        name = k + ".csv"
        source = dest / "details" / name
        if not source.exists():
            source = dest / "stats" / name
        (out / name).write_bytes(source.read_bytes())
        digests[k] = sha(source)
    assert len(pd.read_csv(out / "tests.csv")) == 3 * N
    save(
        out / "audit.json",
        {
            "inputs": json.loads((dest / "inputs.json").read_bytes()),
            "private": {
                k: sha(dest / k) for k in ["dev.lock", "power.lock", "eval.lock"]
            },
            "tables": digests,
            "draws": DRAWS,
            "family": HOLM,
            "cumulative": CUM,
            "strict_pit": "INCONCLUSIVE",
            "status": "DRAFT_NOT_LOCKED",
            "natural_oos": 0,
        },
    )
    print("published", len(names), "aggregate tables")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"summaries": summaries, "publish": publish}[sys.argv[1]](Path(sys.argv[2]))
