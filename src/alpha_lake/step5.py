"""Preregistered Step 5B IS inputs, point-in-time financial state and close scores."""

from collections import defaultdict
from datetime import date
from hashlib import sha256
import json

import numpy as np
import pandas as pd

from . import step4 as base
from . import step5_fundamentals as financial
from .backtest import protocol as p
from .step1b_daily import CODE_CHANGES, historical_code
from .step3b import POOLS, ROOT, require
from .strategies.track_b_staggered import _zscore

START = "69188a75af80662cba36d62bc81475210ea22495"
REGISTRATION = "5ddd6fea9b190a622669ce1c0517f31764e1bcd7"
PROTOCOL_SHA = "b0473b37fa2d1778c3fb7dfb84715ee8acb4e9e8db8743caa6d5e379c24e683a"
MARKET_ID = "c9f3b0450a302500d2fa3b5507ebc5e72525df89d0b7b9925cbc79761f3d589c"
FINANCIAL_ID = "43b5c5dd6673da470d915f900be30227aa48a3024ae2080a560388881e1a7f16"
RESEARCH_ID = "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083"
STEP4_SHA = "6845a25284f6dcf824203e6d4f3a11cb8ccfa683a749b4295f6859a42e5a6bd4"
DEPENDENCIES_SHA = "4fc28ea38142f9f33a728f3934d4b54e08fce8efc9d752d41a4f71e143a14d6f"
MARKET_ROOT = ROOT / "data/lake/step1b_catalogs/2016-01-01-2022-12-31-0c4932fcbede084b"
FINANCIAL_ROOT = ROOT / "data/lake/step5_fundamentals_is"
OUTPUT = ROOT / "reports/step5_is_fundamental"
PV, PROFIT, DELTA = FACTORS = ("PV_CORR_20D", "Q_PROFIT_YOY", "DELTA_ROE_Q")
PV_ONLY, FUND_ONLY, COMBINED = VARIANTS = ("S5_PV_ONLY", "S5_FUND_ONLY", "S5_PV_FUND")
MAX_AGE = 200


def verify_protocol(path=ROOT / "docs/step5_preregistration.md"):
    require(sha256(path.read_bytes()).hexdigest() == PROTOCOL_SHA, "Step 5B preregistration mismatch")
    require(p.research_identity() == RESEARCH_ID, "Frozen research identity mismatch")
    package = ROOT / "src/alpha_lake"
    files = [*package.glob("step4*.py"), package / "step5_fundamentals.py", package / "step1b_daily.py",
             package / "step3c.py", package / "step3b_attribution.py"]
    require(p.digest({f.name: sha256(f.read_bytes()).hexdigest() for f in files}) == DEPENDENCIES_SHA,
            "Changed execution, PIT or attribution code")
    base.verify_protocol()
    require((base.FAMILY, base.N_PERM, base.SEED, p.BLOCK_SESSIONS, p.ALPHA) == (6, 999, 173, 20, .05)
            and len(VARIANTS) * len(POOLS) == 6, "Unexpected inference settings")


def verify_evidence():
    base.verify_archive()
    paths = [f for f in base.OUTPUT.rglob("*") if f.is_file()]
    hashes = {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in paths}
    require(len(paths) == 35 and p.digest(hashes) == STEP4_SHA, "Changed Step 4 evidence")
    return json.loads((base.OUTPUT / "report.json").read_bytes())


def load_is():
    require(base.SNAPSHOT == MARKET_ROOT and base.SNAPSHOT_ID == MARKET_ID, "Wrong market target")
    for path, expected in ((MARKET_ROOT, MARKET_ID), (FINANCIAL_ROOT, FINANCIAL_ID)):
        manifest = path / "snapshot_manifest.json"
        require(manifest.resolve() == manifest and json.loads(manifest.read_bytes())["snapshot_id"] == expected,
                "Unexpected IS manifest")
    table = financial.read_is(FINANCIAL_ID, FINANCIAL_ROOT)
    require(table.num_rows == 269858, "Incomplete financial sidecar")
    market = base.load_is()
    require(market.manifest["snapshot_id"] == MARKET_ID, "Market identity mismatch")
    return market, table


# The old code is an internal security key only. External keys always follow
# the effective date, including lookbacks spanning a verified code change.
ALIASES = {code: old for old, new, *_ in CODE_CHANGES for code in (old, new)}


def disclosures(table):
    """Resolve ties only within an announcement. Never aggregate across disclosure dates."""
    keys = ["first_tradable_session", "ann_date", "end_date", "raw_ts_code"]
    fields = ["q_profit_yoy", "q_roe"]
    frame = table.select(keys + fields).to_pandas()
    require((frame.end_date <= frame.ann_date).all() and (frame.ann_date < frame.first_tradable_session).all()
            and (frame.first_tradable_session <= p.IS_END).all(), "Invalid financial clock")
    frame["raw_ts_code"] = frame["raw_ts_code"].replace(ALIASES)
    groups = frame.groupby(keys, sort=True)[fields]
    consensus = groups.first().where(groups.nunique(dropna=False).eq(1))
    return tuple(consensus.reset_index().itertuples(index=False, name=None))


class FinancialBook:
    """One chronological sweep over the IS disclosures. Revisions update only visible history."""

    def __init__(self, events):
        self.events = events
        self.cursor = 0
        self.history = defaultdict(dict)
        self.current = {}
        self.day = date.min

    def advance(self, day):
        require(self.day <= day <= p.IS_END, "Invalid IS signal clock")
        self.day = day
        while self.cursor < len(self.events) and self.events[self.cursor][0] <= day:
            _, ann, end, code, profit, roe = self.events[self.cursor]
            self.cursor += 1
            book = self.history[code]
            if end in book and book[end][0] > ann:
                continue
            book[end] = (ann, profit, roe)
            recent = max(book)
            _, growth, current_roe = book[recent]
            lag = book.get(recent.replace(year=recent.year - 1))
            self.current[code] = (recent, growth, current_roe - lag[2] if lag else np.nan)

    def lookup(self, code):
        if code in ALIASES and historical_code(code, self.day) != code:
            return np.nan, np.nan, np.nan
        value = self.current.get(ALIASES.get(code, code))
        if value is None:
            return np.nan, np.nan, np.nan
        end, profit, delta = value
        age = (self.day - end).days
        return (age, profit, delta) if 0 <= age <= MAX_AGE else (age, np.nan, np.nan)


def panels(market):
    field = market.panel
    suspended = field("is_suspended").eq(True)
    adv = field("amount").mask(suspended, 0).rolling(20).mean()
    adj = market.adjusted("close")
    return {
        "eligible": (adv.ge(30_000_000) & field("is_st").eq(False)
                     & field("is_suspended").eq(False) & field("listed_120").eq(True)),
        "ret_5d": adj.pct_change(5, fill_method=None),
        "ivol_20d": adj.pct_change(fill_method=None).rolling(20).std(ddof=0),
        "pe_ttm": field("pe_ttm"),
        PV: -adj.rolling(20).corr(field("turnover_rate_f")),
    }


def worst_fifth(series):
    # Input is code sorted. Both filters see their own full valid base sample.
    valid = series.dropna().sort_values(ascending=False, kind="stable")
    return series.index.isin(valid.index[:(len(valid) + 4) // 5])


def score(cross):
    out = cross.sort_index().replace([np.inf, -np.inf], np.nan)
    out["hot"] = worst_fifth(out.ret_5d)
    out["volatile"] = worst_fifth(out.ivol_20d)
    out["bad_pe"] = ~out.pe_ttm.gt(0).fillna(False)
    out["missing_risk"] = out.ret_5d.isna() | out.ivol_20d.isna()
    out["healthy"] = ~out[["hot", "volatile", "bad_pe", "missing_risk"]].any(axis=1)
    eligible = out.loc[out.healthy, list(FACTORS)]
    z = pd.DataFrame(index=eligible.index)
    for k in FACTORS:
        valid = eligible[k].dropna()
        z[k] = _zscore(valid) if len(valid) else np.nan
    out[PV_ONLY] = z[PV]
    out[FUND_ONLY] = (z[PROFIT] + z[DELTA]) / 2
    out[COMBINED] = (out[PV_ONLY] + out[FUND_ONLY]) / 2
    return out


def sections(market, pool, features, events):
    membership, book = market.pool(pool), FinancialBook(events)
    for i, day in enumerate(market.sessions):
        book.advance(day)
        risk = features["eligible"].iloc[i].reindex(membership[day])
        codes = risk.index[risk.eq(True).fillna(False)]
        cross = pd.DataFrame({k: v.iloc[i].reindex(codes) for k, v in features.items() if k != "eligible"})
        values = [book.lookup(code) for code in codes]
        cross[["age", PROFIT, DELTA]] = np.asarray(values, dtype=float).reshape(-1, 3)
        yield score(cross)
