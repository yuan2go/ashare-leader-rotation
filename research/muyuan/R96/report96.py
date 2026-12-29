"""Aggregate the public report. Predictions, identifiers and prices stay local."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data96 import ARMS, IDS, MY, SPLIT, save, sha, verify
from diag96 import diagnostics, fixed
from report83 import auc
from score83 import table
from score95 import signals
from score96 import CUM, DRAWS, HOLM, N


def metrics(g, arm):
    y = g.target.to_numpy()
    p = g[arm].to_numpy()
    return {
        "n": len(g),
        "positive": y.sum(),
        "actual": y.mean(),
        "pred": p.mean(),
        "brier": np.mean((p - y) ** 2),
        "auc": auc(y, p),
        "hits": g["hit_" + arm].sum(),
        "false": (g["fire_" + arm] & (y == 0)).sum(),
    }


def long_audit(d, e):
    groups = {}
    for k in ("D0", "D3", "D5"):
        g = d[(d.layer == "BRIDGE") & (d.task == k + "_Long") & d.code.ne(MY)]
        groups[k] = signals(g).set_index("case")
        assert groups[k].index.is_unique
    raw = e[(e.pool == "ORIG") & e.space.notna()]
    at = {k: raw[raw.clock == k].set_index("case") for k in groups}
    assert len(at["D0"]) == 170 and len(at["D3"]) == 98
    both = at["D0"][at["D0"].winner].index.sort_values()
    assert len(both) == 14 and set(both) <= set(at["D3"].index)
    cases = pd.DataFrame({"case": both}).set_index("case")
    stats = []
    for k, values in groups.items():
        cases[k + "_eligible"] = both.isin(at[k].index).astype(int)
        cases[k + "_scored"] = values.reindex(both).FreeZ.notna().astype(int)
        for arm in ARMS:
            cases[k + "_" + arm] = (
                values["fire_" + arm].reindex(both).eq(True).astype(int)
            )
        for subset, idx in (
            ("active", at[k].index),
            ("fixed98", at["D3"].index),
            ("fixed170", at["D0"].index),
        ):
            x = values.reindex(idx)
            expected = at["D0"].loc[idx, "winner"]
            a = x.dropna(subset=["target", *ARMS])
            assert np.array_equal(a.target, expected.loc[a.index])
            for arm in ARMS:
                stats.append(
                    {
                        "clock": k,
                        "cohort": subset,
                        "arm": arm,
                        "pool_n": len(idx),
                        "pool_long": expected.sum(),
                        "not_active": len(idx.difference(at[k].index)),
                        "unscored": len(idx.intersection(at[k].index)) - len(a),
                        "miss": expected.sum() - a["hit_" + arm].sum(),
                        **metrics(a, arm),
                    }
                )
    return stats, cases.reset_index()


def reviewed(d, e):
    cohorts = []
    annual = []
    spaces = []
    for (layer, who), v in d.groupby(["layer", "sample"]):
        parts = {}
        for task, part in v.groupby("task"):
            a = signals(part).dropna(subset=["target", *ARMS]).copy()
            if not len(a):
                continue
            key = {"layer": layer, "sample": who, "task": task}
            for year, g in a.groupby("year"):
                for arm in ARMS:
                    annual.append({**key, "year": year, "arm": arm, **metrics(g, arm)})
            if task in ("D0_Long", "D3_Long", "D5_Long"):
                parts[task] = a.set_index(IDS)
            if not task.endswith("_First"):
                continue
            b = a.merge(
                e[
                    IDS
                    + [
                        "clock",
                        "full",
                        "space",
                        "High",
                        "New5",
                        "above",
                        "Over",
                        "post",
                    ]
                ],
                on=[*IDS, "clock"],
                validate="1:1",
            )
            assert len(b) == len(a)
            for arm in ARMS:
                q = b[arm + "q50"]
                spaces.append(
                    {
                        **key,
                        "arm": arm,
                        "n": len(b),
                        "safe_median": 100 * b.upside.median(),
                        "model_median": 100 * q.median(),
                        "mae": 100 * (q - b.upside).abs().mean(),
                        "cover": b.upside.between(
                            b[arm + "q25"], b[arm + "q75"]
                        ).mean(),
                        "full_median": 100 * np.expm1(b.full).median(),
                    }
                )
        for before, after in (("D0_Long", "D3_Long"), ("D3_Long", "D5_Long")):
            if before not in parts or after not in parts:
                continue
            common = parts[before].index.intersection(parts[after].index)
            if not len(common):
                continue
            x, y = (parts[name].loc[common] for name in (before, after))
            assert np.array_equal(x.target, y.target)
            for arm in ARMS:
                first = metrics(x, arm)
                last = metrics(y, arm)
                # Descriptive identity only. No re-estimation or change to the predictions.
                bias_change = (first["pred"] - first["actual"]) ** 2 - (
                    last["pred"] - last["actual"]
                ) ** 2
                residual_change = np.var(x[arm] - x.target) - np.var(y[arm] - y.target)
                assert (
                    abs(bias_change + residual_change - first["brier"] + last["brier"])
                    < 1e-12
                )
                scale = 100 / first["brier"] if first["brier"] else np.nan
                cohorts.append(
                    {
                        "layer": layer,
                        "sample": who,
                        "from_clock": before[:2],
                        "to_clock": after[:2],
                        "arm": arm,
                        "n": len(common),
                        "positive": first["positive"],
                        "pred_before": first["pred"],
                        "pred_after": last["pred"],
                        "bias_contribution": scale * bias_change,
                        "variance_contribution": scale * residual_change,
                        "auc_before": first["auc"],
                        "auc_after": last["auc"],
                        "brier_before": first["brier"],
                        "brier_after": last["brier"],
                        "change": 100 * (1 - last["brier"] / first["brier"])
                        if first["brier"]
                        else np.nan,
                        "hits_before": first["hits"],
                        "hits_after": last["hits"],
                        "false_before": first["false"],
                        "false_after": last["false"],
                    }
                )
    return cohorts, annual, spaces


def summaries(dest):
    verify(dest, "eval")
    diagnostics(dest)
    d = pd.read_parquet(dest / "eval.parquet")
    d["sample"] = np.where(d.code == MY, "MY", "peers")
    stats, cases = long_audit(d, fixed(dest))
    ev = pd.read_parquet(dest / "events.parquet", filters=[("i", ">=", SPLIT)])
    cohorts, annual, spaces = reviewed(d, ev)
    for name, x in {
        "long": stats,
        "fourteen": cases,
        "matched": cohorts,
        "annual": annual,
        "spaces": spaces,
    }.items():
        table(dest / "details" / (name + ".csv"), x)
    print("verified the fixed 14 and comparable forecast cohorts", flush=True)


def publish(dest):
    verify(dest, "eval")
    out = dest / "report"
    out.mkdir(exist_ok=True)
    digests = {}
    for k in (
        "coverage",
        "peaks",
        "races",
        "waiting",
        "long",
        "fourteen",
        "matched",
        "annual",
        "spaces",
        "models",
        "tests",
        "power",
        "folds",
        "deletions",
        "shifts",
        "equal",
    ):
        name = k + ".csv"
        src = dest / "details" / name
        if not src.exists():
            src = dest / "stats" / name
        (out / name).write_bytes(src.read_bytes())
        digests[k] = sha(src)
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
    print("ready", len(digests), "tables")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"summaries": summaries, "publish": publish}[sys.argv[1]](Path(sys.argv[2]))
