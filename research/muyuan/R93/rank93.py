"""Matched, sequential attribution of R91 -> R92 Long rankings at day five."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from data93 import CAL, END, MY, SPLIT, prev, sha, verify
from fit93 import CONTROL, DROP, EXTRA, VOL, enough, project, train
from report83 import auc
from scipy.special import expit
from score83 import table

STEPS = ("R91", "Filter", "Control", "Path", "Peer")
K = ["code", "i", "watch"]
KEYS = ["layer", *K]


def reconstruct(a, group, mapping, layer, trace):
    common = a[["excess", "excess5", "ahead5"]].notna().all(1)
    out = []
    for step in STEPS:
        base = VOL if step in ("R91", "Filter") else VOL + CONTROL
        if step in ("R91", "Filter", "Control"):
            cols = base + [v for v in prev.base.EXTRA if v not in base]
        else:
            cols = base + EXTRA
        used = a.sector.notna() & np.isfinite(a[cols]).all(1)
        if step != "R91":
            used &= common
        z = a[used].copy().reset_index(drop=True)
        x = z[cols].to_numpy(float)
        y = z.Long.to_numpy()
        keep = [
            j for j, col in enumerate(cols) if step != "Path" or col not in DROP["Peer"]
        ]
        cache = {}

        def raw(yy, banned, z=z, keep=keep, y=y, x=x, base=base, cache=cache):
            if (yy, banned) in cache:
                return cache[yy, banned]
            cut = CAL.searchsorted(str(yy) + "-01-01")
            tr = np.flatnonzero(
                z.cohort.eq("ORIG")
                & (z.i + 60 < cut)
                & (z.readyLong < cut)
                & z.Long.notna()
                & ~z.code.isin(banned)
            )
            te = np.flatnonzero(z.year.eq(yy))
            score = np.full(len(te), np.nan)
            if enough(y[tr]):
                u, v = project(x[tr], x[te], len(base))
                w = train(np.c_[np.ones(len(tr)), u[:, keep]], y[tr])
                score = v[:, keep] @ w[1:] + w[0]
            cache[yy, banned] = tr, te, score
            return tr, te, score

        pool = z[z.cohort.eq(group) & z.i.ge(SPLIT) & z.code.ne(MY)]
        for (year, sector), slab in pool.groupby(["year", "sector"]):
            for name, g in slab.groupby("code") if group == "ORIG" else [(None, slab)]:
                excluded = mapping.get((year, sector), set()) | {MY}
                if name is not None:
                    excluded = excluded | {name}
                ban = tuple(sorted(excluded))
                tr, te, score = raw(year, ban)
                assert not z.iloc[tr].sector.eq(sector).any()
                assert not set(z.code.iloc[tr]) & set(g.code)
                if not enough(y[tr]):
                    continue
                hist = []
                for yy in sorted(z.year.iloc[tr].unique()):
                    _, idx, old = raw(yy, ban)
                    use = np.isin(idx, tr) & np.isfinite(old)
                    if use.any():
                        hist.append(
                            np.c_[y[idx[use]], old[use], np.full(use.sum(), yy)]
                        )
                if not hist:
                    continue
                hist = np.vstack(hist)
                if not enough(hist[:, 0]):
                    continue
                bias, slope = train(
                    np.c_[np.ones(len(hist)), hist[:, 1]], hist[:, 0], penalty=1.0
                )
                if layer != "BRIDGE":
                    key = (layer, step, year)
                    if key in trace:
                        np.testing.assert_array_equal(trace[key][0], hist)
                    else:
                        trace[key] = hist, slope
                s = score[np.searchsorted(te, g.index)]
                frame = g[K].copy()
                frame["layer"] = layer
                frame["step"] = step
                frame["raw"] = s
                frame["prob"] = expit(bias + slope * s)
                frame["bias"] = bias
                frame["slope"] = slope
                frame["train"] = len(tr)
                frame["cal"] = len(hist)
                out.append(frame)
    return pd.concat(out, ignore_index=True)


def audit(ev, old91, old92, dest):
    verify(dest, "eval")
    lock = json.loads((dest / "inputs.json").read_bytes())
    e = pd.read_parquet(
        dest / "events.parquet", filters=[("k", "=", 5), ("eligible", "=", True)]
    )
    z = pd.read_parquet(dest / "eval.parquet", filters=[("task", "=", "5_Long")])
    z = z[z.layer.isin(["BRIDGE", "EXT59", "EXT90"]) & z.code.ne(MY)].dropna(
        subset=["target", "Z"]
    )
    for r, path in [("91", old91), ("92", old92)]:
        assert sha(path / "eval.parquet") == lock["prior"][r]
        b = pd.read_parquet(path / "eval.parquet", filters=[("task", "=", "5_Long")])
        z = z.merge(
            b[KEYS + ["Z", "B", "target", "ready"]],
            on=KEYS,
            how="left",
            suffixes=("", r),
            validate="1:1",
        )
        np.testing.assert_array_equal(z.target, z["target" + r])
        np.testing.assert_array_equal(z.ready, z["ready" + r])
    np.testing.assert_allclose(z.Z, z.Z92, atol=1e-9)
    np.testing.assert_allclose(z.B, z.B92, atol=1e-9)
    all_rows = []
    trace = {}
    for layer in ["BRIDGE", "EXT59", "EXT90"]:
        kind = "FIXED_ONLY" if layer == "BRIDGE" else "REVISED_PROXY"
        name = f"R62/v3/{kind}.parquet"
        assert sha(ev / name) == lock["upstream"]["daily"][name]
        daily = pd.read_parquet(
            ev / name,
            filters=[("i", "<", END)],
            columns=["code", "i", "sector", "year"],
        )
        mapping = {
            (yy, s): set(b.code)
            for yy in range(2023, 2027)
            for s, b in daily[daily.year < yy].groupby("sector")
        }
        a = (
            e[e.cohort == "ORIG"]
            .drop(columns="sector")
            .merge(daily, on=["code", "i"], validate="1:1")
        )
        if layer != "BRIDGE":
            other = e[e.cohort == layer].copy()
            other["year"] = other.dt.str[:4].astype(int)
            a = pd.concat([a, other], ignore_index=True)
        for key in DROP["Peer"]:
            a[key] = a["sw_" + key]
        fitted = reconstruct(
            a, "ORIG" if layer == "BRIDGE" else layer, mapping, layer, trace
        )
        data = z[z.layer == layer][
            KEYS + ["sector", "year", "target", "Z91", "Z92", "Peer", "aux_Z"]
        ].merge(
            a[K + ["s20", "floor_gap", "next_gap", "net_break", "excess5"]],
            on=K,
            validate="1:1",
        )
        assert len(data) == len(z[z.layer == layer])
        data["industry5"] = data.net_break - data.excess5 * data.s20 * np.sqrt(5)
        data["stock5"] = data.net_break
        data["relative5"] = data.net_break - data.industry5
        for step in STEPS:
            part = fitted[fitted.step == step].drop(columns="step")
            data = data.merge(
                part.rename(columns={v: step + "_" + v for v in part if v not in KEYS}),
                how="left",
                on=KEYS,
                validate="1:1",
            )
        for name, ref in [
            ("R91_prob", "Z91"),
            ("Peer_prob", "Z92"),
            ("Peer_raw", "aux_Z"),
            ("Path_prob", "Peer"),
        ]:
            np.testing.assert_allclose(data[name], data[ref], rtol=1e-8, atol=1e-9)
        all_rows.append(data)
    all_rows = pd.concat(all_rows, ignore_index=True)
    assert not all_rows.isna().any().any() and len(all_rows) == len(z)
    all_rows.to_parquet(dest / "rank.parquet", index=False)
    print("five attribution steps", len(all_rows), flush=True)
    table(dest / "cal_history.csv", history(trace))
    return all_rows


def history(trace):
    rows = []
    for (layer, step, year), (h, slope) in sorted(trace.items()):
        y, s, v = h.T
        product = (s - s.mean()) * (y - y.mean())
        assert np.sign(product.sum()) == np.sign(slope)
        for yy in np.unique(v):
            use = v == yy
            without = (s[~use] - s[~use].mean()) @ (y[~use] - y[~use].mean())
            rows.append(
                {
                    "layer": layer,
                    "step": step,
                    "year": year,
                    "history": int(yy),
                    "n": int(use.sum()),
                    "pos": y[use].sum(),
                    "raw_auc": auc(y[use], s[use]),
                    "contribution": product[use].sum(),
                    "without": without,
                    "total": product.sum(),
                    "slope": slope,
                }
            )
    return rows


def split_pairs(g):
    y = g.target.to_numpy()
    pos = np.flatnonzero(y == 1)
    neg = np.flatnonzero(y == 0)
    i = np.repeat(pos, len(neg))
    j = np.tile(neg, len(pos))
    yr = g.year.to_numpy()
    sector = pd.factorize(g.sector)[0]
    code = pd.factorize(g.code)[0]
    s = g.s20.to_numpy()
    floor = g.floor_gap.to_numpy()
    line = g.next_gap.to_numpy()
    same = yr[i] == yr[j]
    inside = same & (sector[i] == sector[j])
    near = (
        inside
        & (np.abs(np.log(s[i] / s[j])) <= np.log(1.5))
        & (np.abs(floor[i] - floor[j]) <= 0.5)
        & (np.abs(line[i] - line[j]) <= 0.5)
    )
    masks = {
        "all": np.ones(len(i), bool),
        "within": inside,
        "across": same & ~inside,
        "years": ~same,
        "matched": near,
        "different": near & (code[i] != code[j]),
    }
    cols = [step + "_" + field for step in STEPS for field in ["raw", "prob"]] + [
        "industry5",
        "stock5",
        "relative5",
        "excess5",
    ]
    rows = []
    for name, mask in masks.items():
        row = {
            "group": name,
            "pairs": mask.sum(),
            "weight": mask.mean(),
            "positives": len(np.unique(i[mask])),
        }
        for col in cols:
            a = g[col].to_numpy()
            v = a[i[mask]] - a[j[mask]]
            row[col] = (
                ((v > 0).sum() + 0.5 * (v == 0).sum()) / len(v) if len(v) else np.nan
            )
            if name == "all":
                np.testing.assert_allclose(row[col], auc(y, a))
        row["change"] = row["Peer_prob"] - row["R91_prob"]
        row["weighted_change"] = row["weight"] * row["change"]
        rows.append(row)
    np.testing.assert_allclose(
        sum(r["weighted_change"] for r in rows[1:4]), rows[0]["change"]
    )
    return rows


def summarize(data, dest):
    pairs, annual = [], []
    for layer, g in data.groupby("layer"):
        pairs.extend(dict(layer=layer, **r) for r in split_pairs(g))
        for year, part in [(0, g), *g.groupby("year")]:
            prior = np.nan
            for step in STEPS:
                p = part[step + "_prob"].to_numpy()
                raw = part[step + "_raw"].to_numpy()
                slope = part[step + "_slope"].to_numpy()
                y = part.target.to_numpy()
                v = auc(y, p)
                annual.append(
                    {
                        "layer": layer,
                        "year": year,
                        "step": step,
                        "n": len(y),
                        "positive": y.sum(),
                        "train_min": part[step + "_train"].min(),
                        "train_max": part[step + "_train"].max(),
                        "slope_min": slope.min(),
                        "slope_max": slope.max(),
                        "negative_slope": (slope < 0).sum(),
                        "raw_auc": auc(y, raw),
                        "auc": v,
                        "change": v - prior,
                        "prob": p.mean(),
                        "brier": np.mean((p - y) ** 2),
                    }
                )
                prior = v
    table(dest / "rank_pairs.csv", pairs)
    table(dest / "rank_steps.csv", annual)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    paths = list(map(Path, sys.argv[1:]))
    summarize(audit(*paths), paths[-1])
