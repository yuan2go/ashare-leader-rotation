"""Point-in-time Chinese financial statements, repurchases and research views."""

from calendar import monthrange
from datetime import date, timedelta
from math import isfinite
from pathlib import Path
import re

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from research.lake.build import CN300_MANIFEST, find_source, verify_directory
from research.lake.offline import digest, dump, load
from research.lake.phase21_storage import atomic_parquet, day, open_catalog, parquet_view, register_phase20
from research.lake.schemas import D, F, S, schema
from tushare_client import TushareError

SUBDIR = "cn_equity/pit_financials"
STATEMENTS = {
    "income": ("revenue", "n_income_attr_p"),
    "cashflow": ("n_cashflow_act", "c_pay_acq_const_fiolta", "c_pay_dist_dpcp_int_exp"),
    "balancesheet": ("total_assets", "total_hldr_eqy_exc_min_int", "money_cap", "st_borr", "lt_borr"),
}
IDENTITY = ("ts_code", "ann_date", "f_ann_date", "end_date", "report_type", "update_flag")
BUYBACK_FIELDS = ("ts_code", "ann_date", "end_date", "proc", "exp_date", "vol", "amount", "high_limit", "low_limit")
ACTUAL = {"实施", "已实施", "实施中", "完成", "已完成", "实施完成"}
LIMITS = {name: 4500 if name != "balancesheet" else 4000 for name in STATEMENTS}
BUYBACK_LIMIT = 2000
SCHEMAS = {
    name: schema((S, "ts_code report_type update_flag"), (D, "ann_date f_ann_date end_date"), (F, " ".join(fields)))
    for name, fields in STATEMENTS.items()
} | {
    "repurchase": schema((S, "ts_code proc"), (D, "ann_date end_date exp_date"), (F, "vol amount high_limit low_limit")),
    "valuations": schema((S, "ts_code"), (D, "trade_date"), (F, "total_mv dv_ttm")),
}


def quarter_ends(start, end):
    return [d for y in range(start.year, end.year + 1) for m in (3, 6, 9, 12)
            if start <= (d := date(y, m, monthrange(y, m)[1])) <= end]


def date_window(left, right):
    return {"start_date": left.strftime("%Y%m%d"), "end_date": right.strftime("%Y%m%d")}


def number(value):
    if value is None or isinstance(value, str) and not value.strip():
        return None
    parsed = float(value)
    if not isfinite(parsed):
        raise ValueError("Non-finite financial evidence")
    return parsed


def optional_day(value):
    return day(str(value)) if value else None


def admission(rows, name, universe, begin, end):
    for raw in rows:
        code = raw["ts_code"]
        if code not in universe:
            continue
        data = {"ts_code": code, "ann_date": optional_day(raw["ann_date"]), "end_date": optional_day(raw["end_date"])}
        if name == "repurchase":
            actual = str(raw["proc"] or "").strip() in ACTUAL
            amount = number(raw["amount"])
            if not actual or not amount or amount < 0:
                continue
            if data["ann_date"] is None or not begin <= data["ann_date"] <= end:
                raise ValueError("Repurchase announcement escaped requested date range")
            yield data | {"proc": str(raw["proc"]).strip(), "exp_date": optional_day(raw["exp_date"]), "amount": amount,
                          **{k: number(raw[k]) for k in ("vol", "high_limit", "low_limit")}}
        else:
            flag = "" if raw["update_flag"] is None else str(raw["update_flag"]).strip()
            if str(raw["report_type"]) != "1" or flag not in {"", "0"}:
                continue
            filed, period = optional_day(raw["f_ann_date"]), data["end_date"]
            if filed is None or period is None:
                continue
            if period > filed or period.month not in (3, 6, 9, 12) or period.day != monthrange(period.year, period.month)[1]:
                raise ValueError("Invalid reporting period or actual announcement date")
            if begin <= period and filed <= end:
                yield data | {"f_ann_date": filed, "report_type": "1", "update_flag": flag,
                              **{k: number(raw[k]) for k in STATEMENTS[name]}}


def saved_path(root, name):
    return root / SUBDIR / (name + ".parquet")


def save_rows(root, name, rows):
    path = saved_path(root, name)
    previous = pq.read_table(path).to_pylist() if path.is_file() else []
    if name in STATEMENTS:
        admitted = {}
        for row in [*previous, *rows]:
            key = row["ts_code"], row["end_date"]
            old = admitted.get(key)
            if old is None or row["f_ann_date"] < old["f_ann_date"]:
                admitted[key] = row
            elif row["f_ann_date"] == old["f_ann_date"]:
                if any(row[field] != old[field] for field in STATEMENTS[name]):
                    raise ValueError("Conflicting first-release amounts")
                if row["update_flag"] == "0":
                    admitted[key] = row
        packed = [admitted[k] for k in sorted(admitted)]
    else:
        keys = SCHEMAS[name].names
        records = {tuple(row[k] for k in keys): row for row in [*previous, *rows]}
        packed = sorted(records.values(), key=lambda r: (r["ts_code"], r.get("ann_date") or r.get("trade_date")))
    atomic_parquet(path, pa.Table.from_pylist(packed, schema=SCHEMAS[name]))
    return len(packed)


def signed_stock_source(repo):
    relative = Path("data/pit_csi300/compiled")
    owner = repo.with_name("ashare-leader-rotation")
    found = find_source((repo / relative, owner / relative), CN300_MANIFEST)
    signed = load(repo / "reports/phase14_three_pillar/phase14_manifest.json")["before"]
    if digest(found / CN300_MANIFEST) != signed[(relative / CN300_MANIFEST).as_posix()]:
        raise ValueError("Signed PIT300 manifest differs")
    verify_directory(found, CN300_MANIFEST)
    return found / "pit_panel_snapshot.npz"


def signed_valuations(repo, root):
    with np.load(signed_stock_source(repo), allow_pickle=False) as data:
        codes = np.asarray(data["codes"], dtype=str)
        # Keep the signed historical source roster. The ex688 study applies
        # its own historical membership and STAR exclusion on each date.
        eligible = data["is_csi300_pit"].any(axis=0)
        price_mv = data["total_mv"][:, eligible]
        dividends = data["dv_ttm"][:, eligible]
        dates = [date.fromisoformat(str(d)) for d in data["dates"]]
        selected = codes[eligible].tolist()
        path = saved_path(root, "valuations")
        path.parent.mkdir(parents=True, exist_ok=True)
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(dir=path.parent) as temporary:
            candidate = Path(temporary) / path.name
            with pq.ParquetWriter(candidate, SCHEMAS["valuations"], compression="zstd") as writer:
                for i in range(0, len(dates), 90):
                    chunk = slice(i, i + 90)
                    valid = np.isfinite(price_mv[chunk]) & (price_mv[chunk] > 0)
                    r, c = np.nonzero(valid)
                    dv = dividends[chunk][r, c]
                    writer.write_table(pa.Table.from_arrays([
                        pa.array([selected[k] for k in c], type=S),
                        pa.array([dates[i + j] for j in r], type=D),
                        pa.array(price_mv[chunk][r, c] * 10_000, type=F),
                        pa.array(dv, mask=~np.isfinite(dv), type=F),
                    ], schema=SCHEMAS["valuations"]))
            candidate.replace(path)
        return set(selected)


def checkpoint(client, path, api, params, fields, resume):
    if not resume or not path.is_file():
        dump(path, client.query(api, params, fields))
    return load(path)


def split_fetch(client, folder, api, fields, params, left, right, limit, resume):
    dates = date_window(left, right)
    path = folder / f"{dates['start_date']}_{dates['end_date']}.json"
    rows = checkpoint(client, path, api, params | dates, fields, resume)
    if len(rows) < limit:
        return rows
    if left == right:
        raise ValueError("Financial response reached the one-day limit")
    split = left + (right - left) // 2
    return (split_fetch(client, folder, api, fields, params, left, split, limit, resume)
            + split_fetch(client, folder, api, fields, params, split + timedelta(days=1), right, limit, resume))


def synchronize(root, repo, client, start, end, *, resume=False):
    if start > end:
        raise ValueError("Invalid financial date range")
    from research.lake.cn_futures import window_slices

    universe = signed_valuations(repo, root)
    folder = root / SUBDIR / "checkpoints"
    modes, counts = {}, {}
    for name, columns in STATEMENTS.items():
        fields = (*IDENTITY, *columns)
        vip = name + "_vip"
        received = []
        modes[name] = "quarter_batch"
        for quarter in quarter_ends(start, end):
            period = quarter.strftime("%Y%m%d")
            try:
                rows = checkpoint(client, folder / vip / (period + ".json"), vip,
                                  {"period": period, "report_type": "1"}, fields, resume)
            except TushareError:
                modes[name] = "single_security"
                break
            if len(rows) >= LIMITS[name]:
                modes[name] = "single_security"
                break
            if any(optional_day(row["end_date"]) != quarter for row in rows):
                raise ValueError("VIP financial report period mismatch")
            received.extend(rows)
        if modes[name] == "single_security":
            for code in sorted(universe):
                rows = split_fetch(client, folder / name / code, name, fields, {"ts_code": code, "report_type": "1"},
                                   start, end, LIMITS[name], resume)
                if any(row["ts_code"] != code for row in rows):
                    raise ValueError("Single-security financial identity mismatch")
                received.extend(rows)
        counts[name] = save_rows(root, name, list(admission(received, name, universe, start, end)))
    buybacks = []
    for lower, upper in window_slices(start, end, 90):
        rows = split_fetch(client, folder / "repurchase", "repurchase", BUYBACK_FIELDS, {}, lower, upper,
                           BUYBACK_LIMIT, resume)
        buybacks.extend(admission(rows, "repurchase", universe, lower, upper))
    counts["repurchase"] = save_rows(root, "repurchase", buybacks)
    with open_catalog(root) as conn:
        register_phase20(conn, root)
        register_pit_financials(conn, root)
    return {"modes": modes, "rows": counts, "pit300_candidates": len(universe)}


def register_pit_financials(conn, root):
    from research.lake.catalog import DUCK_TYPES

    for name, spec in SCHEMAS.items():
        parquet_view(conn, "v_phase25_raw_" + name, root, SUBDIR + "/" + name + ".parquet",
                     tuple((column.name, DUCK_TYPES[str(column.type)]) for column in spec))
    for name in STATEMENTS:
        conn.execute(f"""
            CREATE OR REPLACE VIEW v_phase25_first_{name} AS
            SELECT * FROM v_phase25_raw_{name}
            WHERE report_type='1' AND coalesce(update_flag,'') IN ('','0') AND f_ann_date IS NOT NULL
            QUALIFY row_number() OVER (
                PARTITION BY ts_code,end_date ORDER BY f_ann_date,update_flag DESC NULLS LAST
            )=1
        """)
    conn.execute(Path(__file__).with_name("cn_pit_financials.sql").read_text(encoding="utf-8"))
