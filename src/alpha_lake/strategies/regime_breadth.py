"""P0-3: expanding weekly prediction of the CSI 500/1000 pool's own 20-session sign."""

import numpy as np
import pandas as pd

HORIZON = 20
IS_VALIDATION_YEARS = (2019, 2020, 2021, 2022)
BASE = ("M200_dist", "r_20", "r_60", "log_RV_20")
EXTENDED = BASE + ("Bull", "Correction", "Bear", "Rebound", "delta_breadth_5")
RIDGE = 1.0
STATES = EXTENDED[len(BASE):-1]


def design(reference):
    index = pd.to_datetime(reference.index)
    returns = reference["return"]
    level = (1 + returns).cumprod()
    fast, slow = level.pct_change(20), level.pct_change(252)
    rv = np.sqrt(returns.pow(2).rolling(20).sum())
    positive_fast, positive_slow = fast.gt(0), slow.gt(0)
    known = fast.notna() & slow.notna()
    frame = pd.DataFrame({
        "M200_dist": level / level.rolling(200).mean() - 1,
        "r_20": fast, "r_60": level.pct_change(60),
        "log_RV_20": np.log(rv.where(rv > 0)),
        "Bull": (positive_fast & positive_slow).where(known),
        "Correction": (~positive_fast & positive_slow).where(known),
        "Bear": (~positive_fast & ~positive_slow).where(known),
        "Rebound": (positive_fast & ~positive_slow).where(known),
        "delta_breadth_5": reference["breadth"].diff(5),
        "label": (level.shift(-HORIZON) < level).where(level.shift(-HORIZON).notna()),
        "offset": np.arange(len(reference)), "label_offset": np.arange(len(reference)) + HORIZON,
        "session": index, "label_session": pd.Series(index, index=reference.index).shift(-HORIZON),
    })
    # Use the first session of each ISO week, independently of how the sample ends.
    week = index.to_period("W-SUN")
    return frame.loc[~week.duplicated()].dropna(subset=[*EXTENDED, "label"]).reset_index(drop=True)


def expanding_splits(frame, *, oos=False):
    if oos:
        boundaries = [("OOS", pd.Timestamp(2023, 1, 1), None)]
    else:
        boundaries = [(str(y), pd.Timestamp(y, 1, 1), pd.Timestamp(y + 1, 1, 1)) for y in IS_VALIDATION_YEARS]
    for name, start, end in boundaries:
        train = frame[frame["label_session"] < start]
        valid = frame[frame["session"] >= start]
        if end is not None:
            valid = valid[valid["label_session"] < end]
        yield name, train, valid


def _logistic(x):
    return np.exp(-np.logaddexp(0, -x))


def _predict(train, y, valid):
    mean, sigma = train.mean(axis=0), train.std(axis=0)
    sigma[sigma == 0] = 1
    x = np.column_stack((np.ones(len(train)), (train - mean) / sigma))
    v = np.column_stack((np.ones(len(valid)), (valid - mean) / sigma))
    ridge = np.r_[0.0, np.full(x.shape[1] - 1, RIDGE)]
    beta = np.zeros(x.shape[1])

    def objective(candidate):
        z = x @ candidate
        return (np.logaddexp(0, z) - y * z).sum() + 0.5 * (ridge * candidate ** 2).sum()

    for _ in range(100):
        p = _logistic(x @ beta)
        gradient = x.T @ (p - y) + ridge * beta
        if np.max(np.abs(gradient)) < 1e-8:
            return _logistic(v @ beta)
        hessian = x.T @ ((p * (1 - p))[:, None] * x) + np.diag(ridge)
        step = np.linalg.solve(hessian, gradient)
        value = objective(beta)
        for backtrack in range(30):
            candidate = beta - step / (2 ** backtrack)
            if objective(candidate) <= value + 1e-13:
                beta = candidate
                break
        else:
            raise RuntimeError("Logit line search failed")
    raise RuntimeError("Logit did not converge")


def evaluate(reference, *, oos=False):
    folds, predictions = [], []
    for name, train, valid in expanding_splits(design(reference), oos=oos):
        block = {"block": name, "train": len(train), "validation": len(valid), "scored": False,
                 "effective_n": 0, "G_LL": None, "log_loss_p0": None, "log_loss_p1": None,
                 "state_counts": dict.fromkeys(STATES, 0), "breadth_valid_mean": None, "breadth_denom_mean": None}
        folds.append(block)
        if valid.empty or train["label"].nunique() < 2:
            continue
        y = train["label"].to_numpy(dtype=float)
        cols = [list(BASE), list(EXTENDED)]
        probs = [_predict(train[c].to_numpy(dtype=float), y, valid[c].to_numpy(dtype=float)) for c in cols]
        actual = valid["label"].to_numpy(dtype=bool)
        losses = [-np.log(np.clip(np.where(actual, p, 1 - p), 1e-15, 1)) for p in probs]
        ll0, ll1 = (float(loss.mean()) for loss in losses)
        source = reference.iloc[valid["offset"].to_numpy()]
        for field in ("breadth_valid", "breadth_denom"):
            if field in source and source[field].notna().any():
                block[f"{field}_mean"] = float(source[field].mean())
        block.update({"scored": True, "train_last_label": train["label_session"].max().date(),
                      "validation_first": valid["session"].min().date(),
                      "validation_last_label": valid["label_session"].max().date(), "effective_n": len(valid),
                      "G_LL": 1 - ll1 / ll0 if ll0 else None, "log_loss_p0": ll0, "log_loss_p1": ll1,
                      "state_counts": {state: int(valid[state].sum()) for state in STATES}})
        for i, row in enumerate(valid.itertuples(index=False)):
            predictions.append({
                "block": name, "session": row.session.date(), "label_session": row.label_session.date(),
                "offset": row.offset, "label": bool(row.label), "p0": probs[0][i], "p1": probs[1][i],
                "loss_p0": losses[0][i], "loss_p1": losses[1][i],
            })
    ll0 = float(np.mean([p["loss_p0"] for p in predictions])) if predictions else None
    ll1 = float(np.mean([p["loss_p1"] for p in predictions])) if predictions else None
    return {"G_LL": 1 - ll1 / ll0 if ll0 else None, "log_loss_p0": ll0, "log_loss_p1": ll1,
            "folds": folds, "predictions": predictions}
