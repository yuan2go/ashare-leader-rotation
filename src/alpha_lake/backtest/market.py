"""Read only the admitted snapshot views and organize signals on the exchange calendar."""

from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from ..catalog import open_snapshot_views
from .engine import Bar

EVENT_TABLES = ("events_forecast", "events_express", "events_disclosure")


class Market:
    def __init__(self, sessions, rows, index_pool, rule_pool=None, events=(), manifest=None, calendar=None, *,
                 delist_dates=None):
        self.sessions = tuple(sessions)
        self.calendar = self.sessions if calendar is None else tuple(calendar)
        self.index = pd.DatetimeIndex(self.sessions, name="trade_date")
        self.index_pool = index_pool
        self.rule_pool = rule_pool or {}
        self.events = tuple(events)
        self.manifest = manifest
        self.delist_dates = dict(delist_dates or {})
        self.codes = pd.Index(sorted(rows["ts_code"].unique()), name="ts_code")
        rows["trade_date"] = pd.to_datetime(rows["trade_date"])
        self.rows = rows.set_index(["trade_date", "ts_code"]).sort_index()
        if not self.rows.index.is_unique:
            raise ValueError("Duplicate market row key")
        self._days = {day: pd.Timestamp(day) for day in self.sessions}

    def panel(self, field):
        wide = self.rows[field].unstack("ts_code")
        return wide.reindex(index=self.index, columns=self.codes)

    def pool(self, name):
        if name == "index_proxy":
            return self.index_pool
        if name == "rule_pool":
            return self.rule_pool
        raise ValueError(f"Unknown universe: {name}")

    def get_bar(self, day, code):
        try:
            row = self.rows.loc[(self._days[day], code), :]
        except KeyError:
            return None
        return Bar(row["open"], row["close"], row["adj_factor"], bool(row["is_suspended"]),
                   row["limit_status"], row["up_limit"], row["down_limit"],
                   suspended_at_open=bool(row.get("is_suspended_at_open", False)))

    def adjusted(self, name):
        # raw_s * factor_s / factor_t is the as-of price at signal t. The shared
        # denominator cancels in ratios and Pearson correlations inside that window.
        return self.panel(name) * self.panel("adj_factor")


def _members(rows):
    result = {}
    for day, code in rows:
        result.setdefault(day, set()).add(code)
    return {day: tuple(sorted(codes)) for day, codes in result.items()}


def read_market(root: Path, *, through: date | None, universe: str, include_events: bool) -> Market:
    config = {"autoinstall_known_extensions": "false", "autoload_known_extensions": "false"}
    with duckdb.connect(":memory:", config=config) as db:
        _, manifest = open_snapshot_views(root, db, through=through)
        calendar = db.sql("SELECT trade_date, in_snapshot_window FROM trading_sessions ORDER BY trade_date").fetchall()
        sessions = tuple(day for day, active in calendar if active)
        if not sessions:
            raise ValueError("No admitted sessions in the requested window")
        db.execute("""
            CREATE TEMP VIEW step2_index_pool AS
            SELECT DISTINCT trade_date, con_code AS ts_code
            FROM pit_index_members
            WHERE index_code IN ('000905.SH', '000852.SH') AND membership_tier = 'monthly_lagged_proxy'
        """)
        index_pool = _members(db.sql("""
            SELECT m.trade_date, m.ts_code FROM step2_index_pool m
            JOIN trading_sessions c USING (trade_date) WHERE c.in_snapshot_window
        """).fetchall())
        if any(day not in index_pool for day in sessions):
            raise ValueError("The lagged CSI 500/1000 membership union is missing on an admitted session")
        pool_queries = "SELECT ts_code FROM step2_index_pool"
        rule_pool = {}
        if universe == "rule_pool":
            rule_pool = _members(db.sql("SELECT trade_date, ts_code FROM v_rule_mid_small_universe").fetchall())
            if not rule_pool:
                raise ValueError("The snapshot has no usable prior month-end rule-pool ranks")
            pool_queries += " UNION SELECT ts_code FROM v_rule_mid_small_universe"
        db.execute("CREATE TEMP TABLE step2_symbols AS SELECT DISTINCT ts_code FROM (" + pool_queries + ")")
        delist_dates = dict(db.execute("""
            SELECT ts_code, delist_date FROM instruments_all JOIN step2_symbols USING (ts_code)
            WHERE delist_date <= ?
        """, (sessions[-1],)).fetchall())
        rows = db.sql("""
            WITH cal AS (
                SELECT *, lag(trade_date, 120) OVER (ORDER BY trade_date) AS listing_cutoff
                FROM trading_sessions
            )
            SELECT b.ts_code, b.trade_date, b.open, b.high, b.low, b.close, b.pre_close,
                   b.amount, b.adj_factor, b.is_suspended, d.turnover_rate_f,
                   coalesce(l.limit_status, 'missing') AS limit_status, l.up_limit, l.down_limit,
                   coalesce(s.is_st, true) AS is_st,
                   coalesce(s.is_suspended_at_open, false) AS is_suspended_at_open,
                   coalesce(i.list_date <= c.listing_cutoff AND
                            (i.delist_date IS NULL OR b.trade_date < i.delist_date), false) AS listed_120
            FROM raw_daily_bars b JOIN step2_symbols USING (ts_code)
            JOIN cal c USING (trade_date)
            LEFT JOIN daily_basic d USING (ts_code, trade_date)
            LEFT JOIN daily_stk_limit l USING (ts_code, trade_date)
            LEFT JOIN pit_st_status s USING (ts_code, trade_date)
            LEFT JOIN instruments_all i USING (ts_code)
            WHERE c.in_snapshot_window
        """).to_arrow_table().to_pandas()
        if rows.empty or set(pd.to_datetime(rows["trade_date"]).dt.date) != set(sessions):
            raise ValueError("Raw bars are missing for at least one admitted session")
        views = {name for (name,) in db.sql("SHOW TABLES").fetchall()}
        events = []
        if include_events:
            for name in EVENT_TABLES:
                if name not in views:
                    continue
                relation = db.sql(f"""
                    SELECT e.* FROM {name} e JOIN step2_symbols USING (ts_code)
                    WHERE e.first_tradable_session <= (SELECT max(trade_date)
                        FROM trading_sessions WHERE in_snapshot_window)
                """)
                events.extend(dict(zip(relation.columns, row)) for row in relation.fetchall())
    return Market(sessions, rows, index_pool, rule_pool, events, manifest, [day for day, _ in calendar],
                  delist_dates=delist_dates)


def benchmark(market):
    """Each close fixes next-session weights. Missing marks are carried and counted."""
    close = market.adjusted("close")
    marked = close.ffill()
    returns = marked.pct_change(fill_method=None)
    tr20 = marked.pct_change(20, fill_method=None)
    missing_limits = ~market.panel("limit_status").isin(("bounded", "unbounded"))
    result = []
    held = ()
    for day, stamp in zip(market.sessions, market.index):
        members = market.index_pool.get(day, ())
        held_returns = returns.loc[stamp].reindex(held)
        # An unknown return keeps its equal-weight capital in cash.
        valued = held_returns.fillna(0)
        daily = float(valued.mean()) if held else 0.0
        drifted = (1 + valued) / (len(held) * (1 + daily)) if held else valued
        target = pd.Series(1 / len(members), index=members) if members else pd.Series(dtype=float)
        traded = float(target.sub(drifted, fill_value=0).abs().sum())
        sample = tr20.loc[stamp].reindex(members)
        valid = sample.notna()
        denom = len(members)
        result.append({
            "session": day, "return": daily, "rebalance_traded_fraction": traded, "return_denom": len(held),
            "return_valid": int(held_returns.notna().sum()),
            "return_stale_marks": int((close.loc[stamp].reindex(held).isna() & held_returns.notna()).sum()),
            "breadth": float((sample[valid] > 0).mean()) if valid.any() else np.nan,
            "breadth_denom": denom, "breadth_valid": int(valid.sum()),
            "breadth_stale_marks": int((close.loc[stamp].reindex(members).isna() & valid).sum()),
            "breadth_missing_limits": int(missing_limits.loc[stamp].reindex(members).fillna(True).sum()),
        })
        held = members
    return pd.DataFrame(result).set_index("session")
