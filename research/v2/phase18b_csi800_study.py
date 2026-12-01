
"""PIT factor court, locked L3 ablation and allocation comparisons."""

from bisect import bisect_left, bisect_right
from datetime import date
from itertools import product
from types import SimpleNamespace
import json

import numpy as np

from core.calendar import biweekly_signal_days, trading_month_ends
from research.pit import pit_csi800_dataset as ds
from research.pit.pit_backtest_engine import read_rows, statistics
from research.pit.pit_dataset import ACTIONS_FILE, require
from research.v2 import portfolio_blend
from research.v2.frictions import SLIP_TICK, adv_caps, affordable, execution_price, verify_units
from research.v2.inputs import StockTape
from research.v2.phase10_factors import StockBook
from research.v2.phase14_walkforward import calmar_and_dd
from research.v2.phase18b_csi800_factors import CANDIDATES, Features18B, composition, court
from research.v2.unified_book import targets
from scripts.run_phase4a_research import open_returns

POOLS = {"PIT500_ex688": "is_csi500_pit", "PIT800_ex688": "is_csi800_pit"}
CAPITALS = (450_000, 2_000_000)
IS, OOS = ("2016-01-04", "2023-01-20"), ("2023-01-21", "2026-11-20")
W1 = (IS[0], OOS[1])
WINDOWS = {"IS": IS, "OOS": OOS, "BEAR_2018": ("2018-02-05", "2018-10-18"),
           "BEAR_2021_2023": ("2021-03-01", "2023-11-19")}
DRAWS, BLOCK = 200, 20


def archived_arrays(path):
    with np.load(path, allow_pickle=False) as opened:
        return dict(opened.items())


def apply_published_references(stock):
    """Mark suspended positions at the official reference while the ledger tracks holder shares separately."""
    for i, events in stock.events.items():
        for c, records in events.items():
            for event in records:
                if "published_reference" not in event:
                    continue
                end = stock.session(event["resume_date"])
                ticks = round(event["published_reference"] * 100)
                require(i < end < stock.n and ticks > 0 and stock.opened[end, c]
                        and not stock.opened[i:end, c].any(), "重整估值窗口与停复牌不符")
                stock.refmark[i:end + 1, c] = ticks
                stock.marks[i:end, c] = ticks
                stock.openmark[i:end, c] = ticks


def load_stock(root, dest, manifest):
    panel = archived_arrays(dest / ds.PANEL)
    panel["corporate_actions"] = json.loads((dest / ACTIONS_FILE).read_bytes())
    panel["manifest"] = manifest
    financial = archived_arrays(dest / ds.FINANCIALS)
    flow = archived_arrays(dest / ds.MONEYFLOW)
    shape = manifest["sessions"], manifest["stocks"]
    for key in ("dates", "codes"):
        require(np.array_equal(panel[key], financial[key]) and np.array_equal(panel[key], flow[key]), "因子轴不符")
    require(panel["is_open"].shape == shape and all(panel[key].shape == shape for key in POOLS.values())
            and np.all(panel["is_csi500_pit"] <= panel["is_csi800_pit"]), "PIT 维度或合并成分不符")
    require(all(flow[k].shape == shape for k in ds.FLOW[2:]), "资金流维度不符")
    require(all(not c.startswith(("688", "689")) for c in panel["codes"]), "交易池含科创板")
    index = read_rows(root / "data/index.csv")
    stock = StockTape(panel, index)
    apply_published_references(stock)
    stock.index_open = np.asarray([float(row["open"]) for row in index])
    weeks = {stock.days[i] for i in stock.week_idx}
    dates = {"monthly": trading_month_ends(stock.days), "weekly": weeks,
             "biweekly": biweekly_signal_days(weeks, stock.days[0], sessions=stock.days)}
    schedules = {k: tuple(i for i, d in enumerate(stock.days) if d in calendar and i + 1 < stock.n)
                 for k, calendar in dates.items()}
    return stock, financial, flow, schedules


def market_for(tape, mask, caps, month_end):
    empty = np.empty((len(tape.days), 0), dtype=np.int32)
    return SimpleNamespace(stock=tape, etf=SimpleNamespace(events={}), days=tape.days, ordinals=tape.ordinals,
                           open_ticks=(tape.openmark, empty), close_ticks=(tape.marks, empty),
                           buyable=(tape.buyable, empty), sellable=(tape.sellable, empty),
                           upper=(tape.upper, empty), lower=(tape.lower, empty), adv=(caps, empty),
                           member=mask, month_end=month_end)


def signal_orders(tape, mask, features, dates):
    ranked = {}
    for i in dates:
        ids = np.flatnonzero(mask[i] & tape.opened[i])
        ranked[i] = composition(ids, features.at(i, ids))
    return ranked


def replay(market, span, capital, slots, schedule, rule, *, track_holdings=False):
    book = StockBook(market, span, capital, 3)
    account = book.account
    pending, chosen, plan = set(), (), {}
    entries, holdings = [], []
    for i in range(book.first, book.end):
        book.begin(i)
        j = i - 1
        if j in schedule:
            rank, veto = schedule[j][rule]
            budget = (book.nav[-1] if book.nav else account.initial) // slots
            owned = book.positions
            retain = (c for c in rank[:slots + 3] if c in owned)
            eligible = (c for c in rank if c in owned or c not in veto)
            chosen = tuple(c for c in dict.fromkeys((*retain, *eligible))
                           if 105 * int(market.close_ticks[0][j, c]) <= budget)[:slots]
            plan = {}
            for c in chosen:
                mark = int(market.close_ticks[0][j, c])
                price = execution_price(mark, None, sell=False, mode=SLIP_TICK)
                plan[c] = budget, affordable(price, budget, budget // price, market.days[j],
                                              etf=False, transfer=True)
            pending = set(chosen) | owned.keys()
            account.stats["rebalance_events"] += 1
        if pending:
            previously = set(book.positions)
            targets(account, market, i, (pending, set()), (chosen, ()),
                    (book.equity(i, close=False), 0), (slots, 1), plan)
            entries.extend((i, c) for c in sorted(book.positions.keys() - previously))
        book.finish(i, pending)
        if track_holdings:
            holdings.append(tuple(sorted(book.positions)))
    result = dict(book.result(), entries=entries)
    if track_holdings:
        result["holdings"] = holdings
    return result


def selection_key(stats):
    return (stats["calmar"] if stats["calmar"] is not None else -np.inf,
            stats["sharpe"] if stats["sharpe"] is not None else -np.inf)


def train(markets, train_orders, calendars):
    selected, records = {}, []
    for pool, market in markets.items():
        trial = []
        for slots, clock in product((5, 8), ("monthly", "biweekly")):
            orders = {i: train_orders[pool][i] for i in calendars[clock] if i in train_orders[pool]}
            stats = statistics(replay(market, IS, CAPITALS[0], slots, orders, CANDIDATES[0]), market.days)
            trial.append((slots, clock, stats))
            records.append(dict(pool=pool, stage="cadence", slots=slots, clock=clock, rule=CANDIDATES[0], **stats))
        slots, clock, _ = max(trial, key=lambda r: selection_key(r[2]))
        orders = {i: train_orders[pool][i] for i in calendars[clock] if i in train_orders[pool]}
        variants = []
        for rule in CANDIDATES:
            stats = statistics(replay(market, IS, CAPITALS[0], slots, orders, rule), market.days)
            variants.append((rule, stats))
            records.append(dict(pool=pool, stage="variant", slots=slots, clock=clock, rule=rule, **stats))
        promoted, stats = max(variants, key=lambda r: selection_key(r[1]))
        require(stats["calmar"] is not None, f"{pool} IS 缺有效 L3 结果")
        selected[pool] = dict(slots=slots, retain=slots + 3, clock=clock, candidate_for_judgment=promoted)
    return selected, records


def slice_book(book, days, span):
    first, end = bisect_left(days, span[0]), bisect_right(days, span[1])
    j, k = first - book["first"], end - book["first"]
    assert 0 <= j < k <= len(book["nav"])
    gross = book["daily_gross"][j:k]
    return dict(first=first, end=end, initial=int(book["nav"][j - 1]) if j else book["initial"],
                nav=book["nav"][j:k], cash=book["cash"][j:k], gross=int(gross.sum()), daily_gross=gross,
                pnl={}, idle=None, entries=[(i, c) for i, c in book.get("entries", ()) if first <= i < end])


def equal_weight(tape, mask, capital, *, track_holdings=False):
    first, end = bisect_left(tape.days, W1[0]), tape.n
    initial = value = capital * 100
    nav, gross, holdings = [], [], []
    held = np.zeros(len(tape.codes))
    recorded = {}
    for i in range(first, end):
        # The prior effective membership forms today's frictionless daily equal-weight index.
        old_mark = tape.marks[i - 1].astype(float)
        eligible = mask[i - 1] & (old_mark > 0)
        require(eligible.any(), "等权对照缺失前一向量")
        weight = eligible / eligible.sum()
        change = np.ones(len(tape.codes))
        np.divide(tape.marks[i], old_mark, out=change, where=old_mark > 0)
        for c, events in tape.events.get(i, {}).items():
            if old_mark[c] > 0:
                change[c] = (tape.marks[i, c] * (1 + sum(e["bonus"] for e in events))
                             + 100 * sum(e["holder_cash"] for e in events)) / old_mark[c]
        # Capital returned by terminal settlement remains cash until the next equal weighting.
        gross.append(round(value * np.abs(weight - held).sum()))
        total = float(weight @ change)
        marked_weights = weight * change
        for c, notice in tape.transfer_credit.get(i, ()):
            old_shares = recorded.pop((c, notice["notice_id"]), 0.)
            ratio = (notice["transferred_shares"] / notice["eligible_shares"] if "eligible_shares" in notice
                     else float(notice["per_ten_shares"]) / 10)
            credit = tape.marks[i, c] * old_shares * ratio / value
            marked_weights[c] += credit
            total += credit
        value *= total
        nav.append(round(value))
        held = marked_weights / total
        held[tape.terminal.get(i, [])] = 0.
        if track_holdings:
            holdings.append(np.flatnonzero(held > 0))
        for c, notice_id in tape.transfer_records.get(i, ()):
            if tape.marks[i, c] > 0:
                recorded[c, notice_id] = value * held[c] / tape.marks[i, c]
    result = dict(first=first, end=end, initial=initial, nav=np.array(nav), cash=np.zeros(len(nav), dtype=int),
                  gross=sum(gross), daily_gross=np.array(gross), pnl={}, idle=None)
    if track_holdings:
        result["holdings"] = holdings
    return result


def blend(books, weights, capital, days):
    initial = capital * 100
    adapted = {}
    for name, book in zip(portfolio_blend.ENGINE_NAMES, books, strict=False):
        scale = initial / book["initial"]
        adapted[name] = dict(book, initial=initial, **{k: book[k] * scale for k in ("nav", "cash", "daily_gross")})
    return portfolio_blend.blend(adapted, (*weights, *([0.] * (4 - len(weights)))), days)


def hit_rate(tape, book, labels):
    outcomes, alpha = [], []
    for i, c in book["entries"]:
        if i + 20 >= book["end"]:
            continue
        cache_key = (id(tape), i)
        if cache_key not in labels:
            with np.errstate(divide="ignore", invalid="ignore"):
                labels[cache_key] = open_returns(tape, i, i + 20)
        r = labels[cache_key][c]
        if np.isfinite(r):
            outcomes.append(r > 0)
            alpha.append(r > (tape.index_open[i + 20] / tape.index_open[i] - 1))
    return outcomes, alpha


def paired(candidate, reference, days, metric):
    assert (candidate["first"], candidate["end"]) == (reference["first"], reference["end"])
    first, end = candidate["first"], candidate["end"]
    a, b = (portfolio_blend.returns(x) for x in (candidate, reference))
    blocks = np.arange(len(a)) // BLOCK
    rng = np.random.default_rng(2026113018)
    mask = rng.integers(0, 2, (DRAWS, blocks[-1] + 1), dtype=np.int8)[:, blocks].astype(bool)

    def evaluate(path):
        if metric == "calmar":
            return calmar_and_dd(path, days, first, end)[0]
        duration = (last_day - first_day).days
        return 100 * (np.prod(1 + path, axis=-1) ** (365.25 / duration) - 1)

    first_day, last_day = map(date.fromisoformat, (days[first], days[end - 1]))
    observed = float(evaluate(a) - evaluate(b))
    samples = evaluate(np.where(mask, b, a)) - evaluate(np.where(mask, a, b))
    valid = np.isfinite(samples)
    p = (float((1 + (samples >= observed - 1e-12).sum()) / (DRAWS + 1))
         if np.isfinite(observed) and valid.all() else None)
    return dict(metric=metric, delta=observed if np.isfinite(observed) else None, p_upper=p, draws=DRAWS,
                block_sessions=BLOCK, valid_draws=int(valid.sum())), samples


def evaluate(tape, signed_tape, markets, mask, full_orders, calendars, selections, reference):
    results, distributions, draws, judgment = [], [], [], []
    labels = {}
    reference_books = {}

    def ref(key, size):
        if (key, size) not in reference_books:
            reference_books[key, size] = reference(key, size)
        return reference_books[key, size]

    def summarize(key, pool, capital, source, picks=()):
        for window, span in WINDOWS.items():
            part = slice_book(source, tape.days, span)
            stats = statistics(part, tape.days)
            absolute, excess, n = [], [], 0
            for source_tape, leg in picks:
                cut = slice_book(leg, tape.days, span)
                wins, alpha = hit_rate(source_tape, cut, labels)
                absolute.extend(wins)
                excess.extend(alpha)
                n += len(cut["entries"])
            hits = dict(stock_hit_20d_pct=float(np.mean(absolute) * 100) if absolute else None,
                        stock_hit_20d_vs_csi300_pct=float(np.mean(excess) * 100) if excess else None,
                        stock_hit_20d_labelled=len(absolute), stock_entries=n)
            results.append(dict(key=key, pool=pool, capital=capital, window=window, **stats, **hits))

    for capital in CAPITALS:
        benchmarks = {pool: equal_weight(tape, m, capital) for pool, m in mask.items()}
        e4m = ref("E4M", capital)
        e60 = ref("E4M", capital * 60 // 100)
        tri = blend((e60, ref("GLOBAL_BALLAST", capital * 40 // 100)), (.60, .40), capital, tape.days)
        summarize("E4M", "SIGNED", capital, e4m, ((signed_tape, e4m),))
        summarize("THREE_PILLAR_60_40", "SIGNED", capital, tri, ((signed_tape, e60),))
        for pool, market in markets.items():
            selected = selections[pool]
            slots, clock, winner = (selected[k] for k in ("slots", "clock", "candidate_for_judgment"))
            orders = {i: full_orders[pool][i] for i in calendars[clock]}
            summarize("PIT_EQUAL_WEIGHT", pool, capital, benchmarks[pool])
            books = {}
            for rule in CANDIDATES:
                books[rule] = replay(market, W1, capital, slots, orders, rule)
                summarize(rule, pool, capital, books[rule], ((tape, books[rule]),))
            qf = books[winner]
            oos = slice_book(qf, tape.days, OOS)
            e4_oos = slice_book(e4m, tape.days, OOS)
            x, y = portfolio_blend.returns(oos), portfolio_blend.returns(e4_oos)
            corr = float(np.corrcoef(x, y)[0, 1]) if np.ptp(x) and np.ptp(y) else None
            stat = statistics(oos, tape.days)
            comparisons = {f"{pool}_EW": (oos, slice_book(benchmarks[pool], tape.days, OOS), "cagr_pp")}
            if pool == "PIT800_ex688":
                comparisons["PIT500_ex688_EW"] = (oos, slice_book(benchmarks["PIT500_ex688"], tape.days, OOS), "cagr_pp")
                size = capital // 2
                h = replay(market, W1, size, slots, orders, winner)
                e50 = ref("E4M", size)
                dual = blend((e50, h), (.5, .5), capital, tape.days)
                summarize("DUAL_EQUITY_50_50", pool, capital, dual, ((signed_tape, e50), (tape, h)))
                qsize = capital * 25 // 100
                q = replay(market, W1, qsize, slots, orders, winner)
                e35 = ref("E4M", capital * 35 // 100)
                quad = blend((e35, q, ref("GLOBAL_BALLAST", capital * 40 // 100)),
                             (.35, .25, .40), capital, tape.days)
                summarize("FOUR_PILLAR_35_25_40", pool, capital, quad, ((signed_tape, e35), (tape, q)))
                comparisons["THREE_PILLAR_60_40"] = (slice_book(quad, tape.days, OOS),
                                                     slice_book(tri, tape.days, OOS), "calmar")
            gates = dict(calmar=bool(stat["calmar"] is not None and stat["calmar"] >= .70),
                         e4m_correlation=corr is not None and corr < .75)
            for baseline, (a, b, metric) in comparisons.items():
                result, samples = paired(a, b, tape.days, metric)
                tag = dict(pool=pool, capital=capital, candidate=winner, baseline=baseline)
                distributions.append(dict(tag, **result))
                draws.extend(dict(tag, metric=metric, draw=i, delta=float(d) if np.isfinite(d) else None)
                             for i, d in enumerate(samples, 1))
                limit = .15 if metric == "calmar" else .05
                gates[baseline] = bool(result["delta"] is not None and result["delta"] > 0
                                       and result["p_upper"] is not None and result["p_upper"] <= limit)
            judgment.append(dict(pool=pool, capital=capital, candidate=winner, calmar=stat["calmar"],
                                 correlation_e4m=corr, checks=gates,
                                 verdict="CANDIDATE_FOR_UI_HINT" if all(gates.values()) else "ARCHIVE_ONLY"))
    return results, distributions, draws, judgment


def run(root, dest, manifest, write_lock):
    stock, finance, flow, calendars = load_stock(root, dest, manifest)
    masks = {k: stock.panel[v] for k, v in POOLS.items()}
    caps = adv_caps(stock.panel)
    units = verify_units(stock.panel)
    markets = {k: market_for(stock, m, caps, set(calendars["monthly"])) for k, m in masks.items()}
    rebalance = set(calendars["monthly"]) | set(calendars["biweekly"])
    cut = bisect_right(stock.days, IS[1])
    past = {i for i in rebalance if i + 1 < cut}
    prefix = SimpleNamespace(codes=stock.codes, opened=stock.opened[:cut], index_close=stock.index_close[:cut],
                             panel={k: stock.panel[k][:cut] for k in (
                                 "dates", "adj_factor", "close", "pre_close", "amount", "pe_ttm", "dv_ttm",
                                 "turnover_rate_f")})
    visible = finance["visible_after"] < stock.panel["dates"][cut - 1]
    train_finance = {k: finance[k][visible] for k in ("ts_code", "end_date", "visible_after", "q_roe", "q_dtprofit", "q_eps")}
    train_flow = {k: flow[k][:cut] for k in ds.FLOW[2:]}
    train_features = Features18B(prefix, train_finance, train_flow, past)
    selections, is_results = train(markets, {k: signal_orders(stock, m, train_features, past)
                                              for k, m in masks.items()}, calendars)
    write_lock(selections, is_results)
    del train_features
    feature = Features18B(stock, finance, flow, rebalance | set(calendars["weekly"]))
    all_orders = {k: signal_orders(stock, m, feature, rebalance) for k, m in masks.items()}
    court_rows, corr = court(stock, stock.panel, masks, feature, calendars, {"IS": IS, "OOS": OOS})
    del feature
    from research.v2.phase14_study import Study
    from research.v2.phase15_three_pillar_observer import MACRO

    comparison = Study()
    require(comparison.days == stock.days, "三柱与 PIT 日历不符")

    signed = comparison.base.stock
    signed.index_open = stock.index_open

    def reference(key, amount):
        book = comparison.book(MACRO if key == "GLOBAL_BALLAST" else key, W1, amount, 3)
        entries = []
        previous = set()
        for i, holdings in enumerate(book.get("holdings", ()), book["first"]):
            current = set(holdings)
            entries.extend((i, c) for c in sorted(current - previous))
            previous = current
        return dict(book, entries=entries)

    results, distribution, draws, judgment = evaluate(stock, signed, markets, masks, all_orders, calendars,
                                                       selections, reference)
    verdict = ("CANDIDATE_FOR_UI_HINT" if all(r["verdict"] == "CANDIDATE_FOR_UI_HINT" for r in judgment)
               else "ARCHIVE_ONLY")
    return dict(court=court_rows, correlation=corr, summary=results, distribution=distribution, draws=draws,
                verdict=verdict, judgment=judgment, selection=selections, stock_units=units,
                reference_coverage=comparison.coverage)
