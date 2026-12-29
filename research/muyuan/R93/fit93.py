"""Annual, held-industry forecasts. Risk sets are used only for historical fitting."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from data93 import (
    ARMS,
    CAL,
    END,
    MY,
    SPLIT,
    TARGETS,
    TASKS,
    WINDOWS,
    prev,
    save,
    sha,
    verify,
)
from fit92 import (
    ALL,
    CLOCKS,
    EXT,
    KEY,
    LAYERS,
    ROOT,
    START,
    VOL,
    WIDE,
    checkpower,
    enough,
    project,
    train,
)
from scipy.special import expit

BLOCKS, CONTROL, EXTRA = prev.BLOCKS, prev.CONTROL, prev.EXTRA
DROP = {
    "Peak": BLOCKS["High"][:3],
    "Raise": BLOCKS["High"][3:],
    "Peer": BLOCKS["Relative"],
}
LOGITS = ("First", "Long", "Break3", "Break10", "Break20")


def specs(layer):
    b = VOL + CONTROL + (WIDE if layer in LAYERS else [])
    cols = b + EXTRA
    keep = [list(range(len(b))), list(range(len(cols)))]
    keep += [[j for j, v in enumerate(cols) if v not in omit] for omit in DROP.values()]
    assert len(set(cols)) == len(cols)
    return cols, len(b), keep


def masks(a, hi):
    targets = {}
    ready = {}
    for task in TASKS:
        h = (
            task[5:]
            if task.startswith("Break")
            else task.split("by")[-1]
            if task.startswith("P")
            else "Long"
            if task == "Long"
            else "20"
        )
        r = a["ready" + h].to_numpy()
        ready[task] = r
        targets[task] = np.where(r < hi, a[task], np.nan)
    return targets, ready


def bands(hist, pred, sigmas, scales, n):
    """Return coherent empirical path quantiles and milestone probabilities."""
    q = np.quantile(hist, [1 / 3, 2 / 3])
    group = np.searchsorted(q, np.r_[hist, pred])
    result = np.full((len(group), 3, 6), np.nan)
    for b in range(3):
        sel = group == b
        values = scales[sel[:n]]
        if not len(values):
            continue
        for j in range(3):
            v = np.sort(values[:, j])
            result[sel, j, :3] = np.quantile(v, [0.25, 0.50, 0.75])
            for t, x in enumerate(TARGETS):
                result[sel, j, t + 3] = 1 - np.searchsorted(
                    v, np.log1p(x / 100) / sigmas[sel]
                ) / len(v)
    return result


def forecast(g, layer, lo, hi, mapping, farm):
    cols, nb, keep = specs(layer)
    use = g.common & g.sector.notna() & np.isfinite(g[cols]).all(1)
    a = g[use].copy().reset_index(drop=True)
    x = a[cols].to_numpy(float)
    y, ready = masks(a, hi)
    risk = {task: np.isfinite(y[task]) for task in LOGITS}
    risk["Break10"] &= y["Break3"] == 0
    risk["Break20"] &= (y["Break3"] == 0) & (y["Break10"] == 0)
    orig = a.cohort.eq("ORIG").to_numpy()
    i, year, code = (a[v].to_numpy() for v in ["i", "year", "code"])
    sigma = a.s20.to_numpy()
    spaces = a[["before3", "before10", "before20"]].to_numpy() / sigma[:, None]
    cache = {}

    def raw(yy, banned, task):
        key = (yy, banned, task)
        if key not in cache:
            cut = CAL.searchsorted(str(yy) + "-01-01")
            tr = np.flatnonzero(
                orig
                & (i + 60 < cut)
                & (ready[task] < cut)
                & risk[task]
                & ~a.code.isin(banned).to_numpy()
            )
            te = np.flatnonzero(year == yy)
            scores = np.full((len(te), len(ARMS)), np.nan)
            if enough(y[task][tr]) and len(te):
                assert (
                    MY not in code[tr]
                    and orig[tr].all()
                    and not set(code[tr]).intersection(banned)
                )
                t, v = project(x[tr], x[te], nb)
                for j, idx in enumerate(keep):
                    w = train(np.c_[np.ones(len(t)), t[:, idx]], y[task][tr])
                    scores[:, j] = v[:, idx] @ w[1:] + w[0]
            cache[key] = tr, te, scores
        return cache[key]

    def fit_one(yy, banned, task):
        tr, te, scores = raw(yy, banned, task)
        # Forward scores for all past rows, including non-survivors for product gates.
        earlier = np.full((len(a), len(ARMS)), np.nan)
        if enough(y[task][tr]):
            for old in np.unique(year[tr]):
                _, idx, z = raw(old, banned, task)
                select = (
                    orig[idx]
                    & (i[idx] + 60 < CAL.searchsorted(str(yy) + "-01-01"))
                    & ~a.code.iloc[idx].isin(banned).to_numpy()
                )
                earlier[idx[select]] = z[select]
        h = tr[np.isfinite(earlier[tr]).all(1)]
        # Match R92's inner forward pass: year first, original order within each year.
        h = h[np.argsort(year[h], kind="stable")]
        assert not len(h) or np.isin(h, tr).all()
        out = np.full_like(scores, np.nan)
        cal = np.full_like(earlier, np.nan)
        slope = np.full(len(ARMS), np.nan)
        if enough(y[task][h]):
            calibration = np.column_stack((y[task][h], earlier[h]))
            for j in range(len(ARMS)):
                intercept, slope[j] = train(
                    np.c_[np.ones(len(h)), calibration[:, j + 1]],
                    calibration[:, 0],
                    penalty=1.0,
                )
                out[:, j] = expit(intercept + slope[j] * scores[:, j])
                cal[:, j] = expit(intercept + slope[j] * earlier[:, j])
        formal = enough(y[task][tr], 1000, 50) and enough(y[task][h], 100, 20)
        return tr, h, te, out, cal, scores, slope, formal

    test = a.cohort.eq(layer if layer in EXT else "ORIG") & (a.i >= lo)
    idx = np.flatnonzero(test)
    n = len(idx)
    scores = {task: np.full((n, len(ARMS)), np.nan) for task in TASKS}
    gates = {task: np.full_like(scores[task], np.nan) for task in TASKS}
    support = {task: np.zeros(n, bool) for task in TASKS}
    quant = {h: np.full((n, len(ARMS), 3), np.nan) for h in WINDOWS}
    extra = {task: np.full_like(scores[task], np.nan) for task in LOGITS}
    folds = []
    groups = {}
    for (yy, sector), sub in a[test].groupby(["year", "sector"]):
        for current, block in [(None, sub)] if layer in EXT else sub.groupby("code"):
            ban = mapping.get((yy, sector), set()) | {MY}
            if current is not None:
                ban = ban | {current}
            if current == MY:
                ban = ban | farm
            groups.setdefault((yy, tuple(sorted(ban))), []).extend(block.index)
    for (yy, ban), rows in groups.items():
        cut = CAL.searchsorted(str(yy) + "-01-01")
        at = np.searchsorted(idx, rows)
        assert np.array_equal(idx[at], rows)
        survival = 1.0
        cal_survival = 1.0
        valid = True
        for task in LOGITS:
            tr, h, te, out, cal, logits, slope, formal = fit_one(yy, ban, task)
            loc = np.searchsorted(te, rows)
            assert np.array_equal(te[loc], rows)
            assert set(code[rows]).isdisjoint(code[tr]) and set(
                a.sector.iloc[rows]
            ).isdisjoint(a.sector.iloc[tr])
            is_break = task.startswith("Break")
            if is_break:
                extra[task][at] = out[loc]
                value = survival * out[loc]
                past = cal_survival * cal
                survival = survival * (1 - out[loc])
                cal_survival = cal_survival * (1 - cal)
                valid = valid and formal
                hist = np.flatnonzero(
                    np.isfinite(past).all(1)
                    & (ready[task] < cut)
                    & np.isfinite(y[task])
                )
                formal = valid and enough(y[task][hist], 100, 20)
            else:
                extra[task][at] = logits[loc]
                value = out[loc]
                hist = h
                past = cal

            def record(
                name,
                ok,
                at=at,
                yy=yy,
                rows=rows,
                tr=tr,
                task=task,
                h=h,
                hist=hist,
                cut=cut,
                slope=slope,
            ):
                support[name][at] = ok
                folds.append(
                    {
                        "layer": layer,
                        "year": yy,
                        "task": name,
                        "test": len(rows),
                        "train": len(tr),
                        "pos": int(y[task][tr].sum()),
                        "inner": len(h),
                        "inner_pos": int(y[task][h].sum()),
                        "gate_n": len(hist),
                        "support": ok,
                        "scored": int(np.isfinite(scores[name][at]).all(1).sum()),
                        "latest": ready[task][tr].max() if len(tr) else -1,
                        "cut": cut,
                        "slope_B": slope[0],
                        "slope_Z": slope[1],
                    }
                )

            if len(hist) and np.isfinite(value).all():
                scores[task][at] = value
                gates[task][at] = np.quantile(past[hist], 0.9, axis=0)
            record(task, formal)
            if task != "First":
                continue
            if len(h) and np.isfinite(value).all():
                assert np.isfinite(spaces[h]).all()
                for j in range(len(ARMS)):
                    p = bands(
                        cal[h, j], value[:, j], sigma[np.r_[h, rows]], spaces[h], len(h)
                    )
                    for m, end in enumerate(WINDOWS):
                        quant[end][at, j] = p[len(h) :, m, :3]
                        for u, xval in enumerate(TARGETS):
                            name = f"P{xval}by{end}"
                            scores[name][at, j] = p[len(h) :, m, 3 + u]
                            gates[name][at, j] = np.quantile(p[: len(h), m, 3 + u], 0.9)
            for end in WINDOWS:
                for xval in TARGETS:
                    name = f"P{xval}by{end}"
                    record(
                        name,
                        formal
                        and enough(y[name][tr], 1000, 50)
                        and enough(y[name][h], 100, 20),
                    )
    data = []
    for task in TASKS:
        keys = [v for v in KEY if v not in ("target", "ready")]
        frame = a.iloc[idx][keys].copy()
        frame["target"] = y[task][idx]
        frame["ready"] = ready[task][idx]
        frame["support"] = support[task]
        frame["layer"] = layer
        frame["task"] = task
        missing = ~np.isfinite(scores[task]).all(1)
        scores[task][missing] = np.nan
        gates[task][missing] = np.nan
        for j, arm in enumerate(ARMS):
            frame[arm] = scores[task][:, j]
            frame["gate_" + arm] = gates[task][:, j]
            if task in LOGITS:
                frame["aux_" + arm] = extra[task][:, j]
            if task.startswith("P5by"):
                for m, q in enumerate([25, 50, 75]):
                    frame[arm + "_q" + str(q)] = quant[int(task[4:])][:, j, m]
        data.append(frame)
    return pd.concat(data, ignore_index=True), pd.DataFrame(folds)


def clock(ev, dest, tag, k):
    assert tag in ("dev", "eval") and not (dest / (tag + ".lock")).exists()
    if tag == "eval":
        checkpower(dest)
    lo, hi = (START, SPLIT) if tag == "dev" else (SPLIT, END)
    lock = json.loads((dest / "inputs.json").read_bytes())
    assert lock["events"] == sha(dest / "events.parquet")
    e = pd.read_parquet(
        dest / "events.parquet",
        filters=[("i", "<", hi), ("k", "=", k), ("eligible", "=", True)],
    )
    farm = set(
        pd.read_csv(ROOT / "R50/report/coverage.csv", dtype={"code": str})
        .query('group=="养殖"')
        .code
    ) | {MY}
    assert len(farm) == 6
    preds = []
    folds = []
    for layer in ALL:
        kind = (
            "REVISED_PROXY"
            if layer in EXT
            else ("FIXED_ONLY" if layer == "BRIDGE" else layer)
        )
        name = "R62/v3/" + kind + ".parquet"
        assert sha(ev / name) == lock["upstream"]["daily"][name]
        daily = pd.read_parquet(ev / name, filters=[("i", "<", hi)])
        mapping = {}
        for year in sorted(daily.loc[daily.i >= lo, "year"].unique()):
            for sector, b in daily[daily.year < year].groupby("sector"):
                mapping[year, sector] = set(b.code)
        common = e[e.cohort == "ORIG"].drop(columns="sector")
        if layer in LAYERS:
            a = common.merge(daily, on=["code", "i"], validate="1:1")
        else:
            a = common.merge(
                daily[["code", "i", "sector", "year"]], on=["code", "i"], validate="1:1"
            )
            if layer in EXT:
                other = e[e.cohort == layer].copy()
                other["year"] = other.dt.str[:4].astype(int)
                a = pd.concat([a, other], ignore_index=True)
            a["common"] = True
        assert np.array_equal(a.dt, CAL[a.i])
        prefix = "fixed_" if layer == "FIXED_ONLY" else "sw_"
        for col in BLOCKS["Relative"]:
            a[col] = a[prefix + col]
        p, f = forecast(a, layer, lo, hi, mapping, farm)
        p["k"] = k
        f["k"] = k
        p["task"] = str(k) + "_" + p.task
        f["task"] = str(k) + "_" + f.task
        preds.append(p)
        folds.append(f)
        print(tag, k, layer, flush=True)
    return pd.concat(preds, ignore_index=True), pd.concat(folds, ignore_index=True)


def fit(ev, dest, tag):
    if tag == "eval":
        checkpower(dest)
    with ProcessPoolExecutor(max_workers=len(CLOCKS)) as pool:
        jobs = [pool.submit(clock, ev, dest, tag, k) for k in CLOCKS]
        preds, folds = zip(*(job.result() for job in jobs), strict=True)
    p = pd.concat(preds, ignore_index=True).sort_values(["code", "i", "layer", "task"])
    assert not p.duplicated(["code", "i", "layer", "task"]).any()
    p.to_parquet(dest / (tag + ".parquet"), index=False)
    pd.concat(folds, ignore_index=True).to_csv(
        dest / (tag + "_folds.csv"), index=False, lineterminator="\n"
    )
    save(
        dest / (tag + ".lock"),
        [
            sha(dest / k)
            for k in [
                "inputs.json",
                "events.parquet",
                tag + ".parquet",
                tag + "_folds.csv",
            ]
        ],
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    tag = sys.argv[1]
    ev, dest = map(Path, sys.argv[2:])
    fit(ev, dest, tag)
    verify(dest, tag)
