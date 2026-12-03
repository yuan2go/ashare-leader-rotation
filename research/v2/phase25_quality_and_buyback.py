"""Phase 25 causal factor court and four pre-registered L3 research portfolios."""

from collections import defaultdict

import numpy as np

from core.factor_court import cross_section, hac_t, mean, midranks
from research.pit.etf_ledger import Signal
from research.pit.pit_backtest_engine import DEF, read_rows, statistics
from research.v2.factors import OpenSessionMomentum, stock_order, value_scores_v2
from research.v2.inputs import Market
from research.v2.phase10_factors import weighted_quintiles
from research.v2.phase13_study import make_settings
from research.v2.phase14_books import BASE, defense_replay, join_etfs
from research.v2.phase14_study import blend, load_compiled, slice_book
from research.v2.phase20_satellite import BLOCK, DRAWS, returns
from research.v2.signed_baselines import signed_inputs
from research.v2.unified_book import ANN, STOCK, replay as stock_replay
from scripts.run_phase4a_research import open_returns, spearman

SPANS = {"W1": ("2016-01-04", "2026-11-20"), "IS": ("2016-01-04", "2023-01-20"),
         "OOS": ("2023-01-21", "2026-11-20")}
CAPITALS = (450_000, 2_000_000)
FACTORS = {
    "FCF_YIELD": "fcf_yield", "ACCRUAL_QUALITY": "accrual_quality", "ROE_TTM": "roe_ttm",
    "DIV_CASH_COV": "div_cash_coverage", "NET_SHAREHOLDER_YIELD": "net_shareholder_yield",
    "EARNINGS_ACCEL": "ni_yoy_accel",
}
CASES = ("Q1_CASH_TRAP_VETO", "Q2_NET_SHAREHOLDER_YIELD", "Q3_VALUEDIV_QUALITY_70_30", "Q4_DUAL_DEFENSE_50_50")
TRAPS = {"002146.SZ": "荣盛发展", "600606.SH": "绿地控股"}
DATA_FIELDS = (*FACTORS.values(), "ocf_ttm", "total_mv")
BASELINES = ("E4M", "THREE_PILLAR_60_40")


def open_market(repo):
    paths, days = signed_inputs(repo)

    class SignedRoot:
        def __truediv__(self, name):
            return {"data/pit_csi300/compiled": paths["PIT300"],
                    "data/pit_etf/compiled": paths["ETF5"]}.get(name, repo / name)

    base = Market(SignedRoot())
    if base.days != days:
        raise ValueError("Signed stock and index calendars differ")
    _, panel, actions = load_compiled(paths["ETF9"])
    market = join_etfs(base, panel, actions)
    market.signed_attack_tape = base.etf
    catalog = {r["ts_code"]: r["industry_clean"] for r in read_rows(paths["PIT300"]/"pit_universe_catalog.csv")}
    return market, tuple(catalog[code] for code in market.stock.codes)


def read_frames(conn, market, begin, end):
    positions = {day: i for i, day in enumerate(market.days) if begin <= day <= end}
    signal_openings = {i+1 for i in set(market.weeks) | set(market.month_end)}
    columns = {code: i for i, code in enumerate(market.stock.codes)}
    frames = {}
    cursor = conn.execute(f"""
        SELECT trade_date,ts_code,{','.join(DATA_FIELDS)}
        FROM v_cn_pit_quality_panel
        WHERE trade_date BETWEEN ? AND ?
    """, [begin, end])
    while batch := cursor.fetchmany(4096):
        for d, code, *values in batch:
            at, column = positions.get(d.isoformat()), columns.get(code)
            if at is None or column is None or not market.member[at,column]:
                continue
            if at not in frames:
                fields = DATA_FIELDS if at in signal_openings else ("accrual_quality", "ocf_ttm")
                frames[at] = {k: np.full(len(columns), np.nan) for k in fields}
            frame = frames[at]
            for field, value in zip(DATA_FIELDS, values, strict=True):
                if value is not None and field in frame:
                    frame[field][column] = value
    return frames


def rank_fraction(values):
    values = np.asarray(values, dtype=float)
    finite = np.isfinite(values)
    result = np.full(len(values), np.nan)
    result[finite] = midranks(values[finite])
    return result


def ranked(names, score):
    available = np.flatnonzero(np.isfinite(score))
    return tuple(map(int, names[available[np.argsort(-score[available], kind="stable")]]))


def trap_veto(ocf, accrual):
    pct = rank_fraction(accrual)
    return (np.isfinite(ocf) & (ocf <= 0)) | (np.isfinite(pct) & (pct < .15))


def quality_score(fields):
    return (rank_fraction(fields["fcf_yield"]) + rank_fraction(fields["accrual_quality"])
            + rank_fraction(fields["roe_ttm"])) / 3


def phase25_ranks(names, pe, dividend, fields):
    ep, _, value = value_scores_v2(pe, dividend)
    quality = quality_score(fields)
    shareholder = np.where(np.isfinite(fields["total_mv"]), fields["net_shareholder_yield"],
                           np.maximum(0., np.nan_to_num(dividend, nan=0.))/100)
    shareholder = np.where(np.isfinite(ep), shareholder, np.nan)
    combined = np.where(np.isfinite(quality), .70 * value + .30 * quality, value)
    growth = (quality + rank_fraction(fields["ni_yoy_accel"])) / 2
    orders = (ranked(names, value), ranked(names, (ep + rank_fraction(shareholder)) / 2),
              ranked(names, combined), ranked(names, growth))
    blocked = frozenset(map(int, names[trap_veto(fields["ocf_ttm"], fields["accrual_quality"])]))
    return dict(zip(CASES, orders, strict=True)), blocked


def prepare_orders(market, frames, span):
    tape = market.stock
    empty = {name: np.full(len(tape.codes), np.nan) for name in DATA_FIELDS}
    order = {case: {} for case in CASES}
    base, veto, quality_covered = {}, {}, 0
    for i, day in enumerate(market.days):
        if span[0] <= day <= span[1]:
            frame = frames.get(i, empty)
            universe = market.member[i]
            blocked = trap_veto(frame["ocf_ttm"][universe], frame["accrual_quality"][universe])
            veto[i] = frozenset(map(int, np.flatnonzero(universe)[blocked]))
    for i in market.weeks:
        if i == 0 or i + 1 >= len(market.days) or not span[0] <= market.days[i + 1] <= span[1]:
            continue
        base[i] = stock_order(tape, market.member, i, composite=False)
        names = np.flatnonzero(market.member[i] & tape.opened[i] & tape.basic[i - 1])
        frame = {field: frames.get(i+1, {}).get(field, arr)[names] for field, arr in empty.items()}
        quality_covered += int(np.isfinite(frame["ocf_ttm"]).sum())
        proposals, _ = phase25_ranks(names, tape.panel["pe_ttm"][i-1, names],
                                     tape.panel["dv_ttm"][i-1, names], frame)
        for case, ranking in proposals.items():
            order[case][i] = base[i] if case == CASES[0] else ranking
    return order, base, veto, quality_covered


def weighted_rank_ic(score, label, weights):
    good = np.isfinite(score) & np.isfinite(label)
    if good.sum() < 2:
        return None
    w = weights[good]
    x, y = midranks(score[good]), midranks(label[good])
    x -= np.average(x, weights=w)
    y -= np.average(y, weights=w)
    scale = np.sqrt(np.dot(w, x*x) * np.dot(w, y*y))
    return float(np.dot(w, x*y)/scale) if scale else None


def factor_court(market, frames, span, window):
    series, correlations = defaultdict(list), defaultdict(list)
    missing = np.full(len(market.stock.codes), np.nan)
    mainboard = np.asarray([str(code).startswith(("000", "001", "002", "003", "600", "601", "603", "605"))
                           for code in market.stock.codes])
    for i in sorted(market.month_end):
        if i == 0 or i + 1 >= len(market.days) or not span[0] <= market.days[i] <= span[1]:
            continue
        names = np.flatnonzero(market.member[i] & market.stock.opened[i])
        frame = frames.get(i + 1, {})
        scores = {name: frame.get(field, missing)[names] for name, field in FACTORS.items()}
        scores["ValueDiv_v2"] = value_scores_v2(market.stock.panel["pe_ttm"][i-1,names],
                                                market.stock.panel["dv_ttm"][i-1,names])[2]
        mv = frame.get("total_mv", missing)[names]
        for a, x in scores.items():
            for b, y in scores.items():
                correlations[a, b].append(spearman(x, y))
        for horizon in (20, 60):
            j = i + 1 + horizon
            if j >= len(market.days) or market.days[j] > span[1]:
                continue
            labels = open_returns(market.stock, i + 1, j)[names]
            for weighting, flag in (("EW", np.ones(len(names), dtype=bool)),
                                    ("Mainboard-VW", mainboard[names] & np.isfinite(mv) & (mv > 0))):
                for factor, values in scores.items():
                    x, y = values[flag], labels[flag]
                    row = cross_section(x, y)
                    if weighting == "EW":
                        ic = row["ic"]
                        quintiles = [row[f"q{k}_pct"] for k in range(1, 6)]
                    else:
                        ic = weighted_rank_ic(x, y, mv[flag])
                        quintiles = weighted_quintiles(x, y, mv[flag])
                    spread = quintiles[-1] - quintiles[0] if all(v is not None for v in quintiles) else None
                    series[horizon, weighting, factor].append((ic, spread, row["labelled"]))
    stats = []
    for (horizon, weighting, factor), values in sorted(series.items()):
        ic, spread, count = zip(*values)
        s = np.asarray([x for x in ic if x is not None])
        sd = s.std(ddof=1) if len(s) > 1 else 0.
        lag = horizon // 20
        stats.append(dict(window=window, frequency="monthly", horizon=horizon, weighting=weighting, factor=factor,
                          rank_ic=mean(ic), icir=float(s.mean()/sd) if sd else None, hac_t=hac_t(ic, lag), hac_lags=lag,
                          q5_q1_pp=mean(spread), spread_t_hac=hac_t(spread, lag), signals=len(count), labels=sum(count)))
    matrix = []
    for (factor, other), values in sorted(correlations.items()):
        value = mean(values)
        matrix.append(dict(window=window, factor=factor, other=other, rank_corr=value,
                           signals=sum(x is not None for x in values),
                           orthogonal_to_valuediv=other == "ValueDiv_v2" and value is not None and abs(value) < .4))
    return stats, matrix


def gross_trace(book, days):
    if "daily_gross" not in book:
        turnover = defaultdict(int)
        for fill in book["fills"]:
            turnover[fill["day"]] += fill["gross_cents"]
        book["daily_gross"] = np.array([turnover[d] for d in days[book["first"]:book["end"]]])
        book["etf_forecasts"] = {}
    return book


def run_models(market, industries, frames, span):
    proposals, base, veto, coverage = prepare_orders(market, frames, span)
    if not coverage:
        raise ValueError("No PIT financial observations at registered signal dates")
    attack_tape = market.signed_attack_tape
    momentum = OpenSessionMomentum(attack_tape.adjusted, attack_tape.opened)
    columns = tuple(range(len(attack_tape.codes)))
    attack = {i: momentum.rank(i, columns, Signal(240,20)) for i in sorted(market.month_end)
              if i and market.days[i] <= span[1]}
    result = {}
    for capital in CAPITALS:
        settings = make_settings(BASE, ANN, 3)
        for case in CASES[:3]:
            result[case, capital] = defense_replay(market, span, capital, settings, BASE, proposals[case], attack,
                                                   industries, stock_veto=veto if case == CASES[0] else None)
        half = capital // 2
        stock_settings = make_settings("C3", ANN, 3)
        legs = [gross_trace(stock_replay(market, span, size, stock_settings, rank, {}, {}, detail=True), market.days)
                for size, rank in ((half, base), (capital-half, proposals[CASES[3]]))]
        mix = blend(*legs, market.days, capital, .5)
        mix["stock_leg_pnl"] = {key: sum(r["pnl"].get(key, 0) for r in legs)
                                for key in legs[0]["pnl"].keys() | legs[1]["pnl"].keys()}
        mix["fills"] = [fill for leg in legs for fill in leg["fills"]]
        result[CASES[3], capital] = mix
    return result, proposals, base, veto


def lock_model(market, books):
    rows = {case: {str(c): statistics(books[case,c], market.days) for c in CAPITALS} for case in CASES}
    def key(case):
        row = rows[case][str(CAPITALS[0])]
        return (row["calmar"] if row["calmar"] is not None else float("-inf"), row["net_return_pct"])
    winner = max(CASES, key=key)
    return dict(window=SPANS["IS"], pre_registered=list(CASES), capital_selection=CAPITALS[0],
                objective="IS Calmar then net return", winner=winner, candidates=rows,
                veto_bottom_fraction=.15, quality_weight=.30, permutation_repetitions=DRAWS,
                block_sessions=BLOCK, gate_p=.05)


def paired_comparison(control, candidate, days, seed):
    baseline = statistics(control, days)
    variant = statistics(candidate, days)
    if (baseline["first"], baseline["last"], baseline["sessions"]) != (
        variant["first"], variant["last"], variant["sessions"]
    ):
        raise ValueError("Paired accounts have different trading sessions")
    a, b = variant["calmar"], baseline["calmar"]
    delta = a-b if a is not None and b is not None else None
    p = None
    if delta is not None and baseline["sessions"] >= 5*BLOCK:
        fixed = 1 + returns(control)
        relative = (1 + returns(candidate)) / fixed
        blocks = [relative[i:i+BLOCK] for i in range(0,len(relative),BLOCK)]
        random = np.random.default_rng(seed)
        at_least_observed = 0
        for _ in range(DRAWS):
            overlay = np.concatenate([blocks[i] for i in random.permutation(len(blocks))])
            nav = candidate["initial"] * np.cumprod(fixed * overlay)
            draw = statistics(dict(candidate, nav=nav), days)
            comparison = draw["calmar"]
            if comparison is None:
                comparison = float("inf") if draw["cagr_pct"] > 0 else 0.
            at_least_observed += comparison - b >= delta - 1e-12
        p = float((1 + at_least_observed) / (DRAWS + 1))
    return dict(p_upper=p, calmar_lift=delta, first=baseline["first"],
                last=baseline["last"], sessions=baseline["sessions"], baseline=baseline)


def adjudicate(market, books, benchmarks, locked):
    results = {}
    for case in CASES:
        variants = {}
        for capital in CAPITALS:
            book = books[case,capital]
            windows = {w: statistics(slice_book(book, market.days, span), market.days) for w, span in SPANS.items()}
            oos = slice_book(book, market.days, SPANS["OOS"])
            comparisons = {}
            for j, name in enumerate(BASELINES):
                control = slice_book(benchmarks[name,capital], market.days, SPANS["OOS"])
                # Hold the signed path fixed and shuffle blocks of its paired relative returns.
                comparisons[name] = paired_comparison(control, oos, market.days, 25020 + j)
            variants[str(capital)] = dict(windows=windows, comparisons=comparisons)
        results[case] = variants
    winner = results[locked["winner"]]
    accepted = all(row["windows"]["OOS"]["net_return_pct"] > 0 and all(
        comp["calmar_lift"] is not None and comp["calmar_lift"] > 0 and
        comp["p_upper"] is not None and comp["p_upper"] <= .05
        for comp in row["comparisons"].values()) for row in winner.values())
    return dict(verdict="PASS_PIT_QUALITY_OBSERVER_CANDIDATE" if accepted else "ARCHIVE_ONLY", cases=results)


def trap_audit(market, books, baseline, proposals, base, veto):
    rows = []
    for code, name in TRAPS.items():
        if code not in market.stock.codes:
            continue
        c = market.stock.codes.index(code)
        for case in CASES:
            for capital in CAPITALS:
                book = books[case, capital]
                control = baseline["E4M", capital]
                pnl = book.get("stock_leg_pnl", book["pnl"]).get((DEF,c), 0)
                control_pnl = control["pnl"].get((DEF,c), 0)
                filtered = sum(c in rank and (c in veto.get(i+1, ()) if case == CASES[0]
                                               else c not in proposals[case].get(i, ())) for i,rank in base.items())
                buy_days = {f["day"] for f in book["fills"] if f["code"] == c and f["sleeve"] == STOCK and not f["sell"]}
                e4m_buy_days = {f["day"] for f in control["fills"] if f["code"] == c and f["sleeve"] == STOCK and not f["sell"]}
                rows.append(dict(ts_code=code,name=name,case=case,capital=capital,filtered_signal_count=filtered,
                                 buy_days=len(buy_days),e4m_buy_days=len(e4m_buy_days),
                                 omitted_e4m_buy_days=len(e4m_buy_days-buy_days),
                                 e4m_pnl_rmb=control_pnl/100,variant_pnl_rmb=pnl/100,
                                 pnl_change_rmb=(pnl-control_pnl)/100,
                                 attribution="standalone_stock_legs" if case == CASES[3] else "same_account"))
    return rows
