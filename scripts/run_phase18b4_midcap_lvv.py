"""Run the Phase 18B.4 L3 migration study against the pinned local panel."""

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.integrity import sha256_file
from research.pit import pit_csi800_dataset as ds, pit_dataset as pit
from research.v2 import phase18b4_midcap_lvv as study
from scripts.run_phase18b_muyuan_t_study import write_csv
from scripts.run_phase5a_multi_shadow import forbid_http

DATA = ROOT / "data/pit_phase18b/compiled"
PRIOR = ROOT / "reports/phase18b_csi800_and_muyuan_t"
OUT = ROOT / "reports/phase18b4_midcap_lvv"
PINNED = "b55225859a2c6059472fe30d1a310e651ab4b6f81eebb42602d18ea0c6f89d3f"
BASE = "d0dea83ce70a1111fce359af846331efc398081e"
OUTPUTS = ("midcap_lvv_l3_summary.csv", "midcap_lvv_paired_summary.csv", "phase18b4_is_lock.json",
           "phase18b4_verdict.json", "midcap_lvv_report.md")


def verified_panel(dest):
    pit.require(sha256_file(dest / ds.MANIFEST) == PINNED, "Phase18B.3 编译清单 SHA-256 不符")
    return ds.verify(dest)


def protected_snapshot(root, expected):
    result = {}
    for name, checksum in expected.items():
        relative = Path(name)
        path = root / relative
        pit.require(not relative.is_absolute() and ".." not in relative.parts and path.is_file(),
                    f"受保护路径无效 {name}")
        result[name] = sha256_file(path)
        pit.require(result[name] == checksum, f"受保护路径摘要失配 {name}")
    return result


def inventory(folder):
    return {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def fmt(value, decimals=2):
    return "—" if value is None else f"{value:.{decimals}f}"


def report(lock, verdict, results):
    lines = [
        "# Phase 18B.4 中证 500/800 估值、低波、低换手迁徙验证", "",
        f'综合裁决为 **{verdict["verdict"]}**。迁徙假设取自 Phase 18B.3 因子法庭，'
        "沿用其样本外区间，晋级仅适用于前瞻影子观察。", "",
        "两个估值因子采用相同的月末收盘时点，并在下一会话开盘执行。"
        "EP 使用签发盈利收益率排名，股息输入取与实际数据无关的常量。"
        "ValueDiv 使用同一签发函数的估值和股息综合分。"
        "低波、低换手和资金流沿用 Phase 18B.3 因果窗口，三项复合因子分别经 MAD 去极值和 Z-Score 后等权。"
        "VETO 沿用 Phase 18B.3 在当日开市成分中剔除有效资金流末尾 15% 及资金流缺失者，"
        "限制新买入，旧仓继续适用排名缓冲和正常交易规则。", "",
        "IS 仅使用 45 万元和预注册的月频 K=5、K=8，各组合按 Calmar、Sharpe、预注册顺序取首。"
        "每池同时锁定主候选和两个估值族的首选。四个候选均在主槽位数上全程回放，"
        "估值族首选有不同槽位时按其 IS 槽位单独展示。综合裁决只使用两个股票池各自的 IS 主候选及两档资金。"
        "四个主检验均达到相应级别时才提升综合标签。", "",
        "候选复用 L3 的分段费用、按 FIFO 结算红利税、单边最少一分滑点、1% ADV、停牌和涨跌停约束。"
        "等权对照复用无摩擦 PIT 日度口径。协同组合按年度恢复权重并计入调拨摩擦。"
        "日收益相关性以同档全额 E4M 为对照，股票重叠为收盘持仓代码集合的日均 Jaccard 重叠率。"
        "两个组合均为空仓的会话不计入重叠率。持有胜率采用成交入选后 20 个会话的开盘收益，标签须在评价窗口内。"
        "等权指数没有选股成交标签。", "",
        "## IS 锁定", "", "| 股票池 | 用途 | 规则 | 槽位 / 保留 | IS Calmar | IS Sharpe |",
        "|---|---|---|---:|---:|---:|",
    ]
    for pool, selected in lock["selection"].items():
        for role, case in selected.items():
            lines.append(f'| {pool} | {role} | {case["rule"]} | {case["slots"]} / {case["retain"]} |'
                         f' {fmt(case["calmar"], 3)} | {fmt(case["sharpe"], 3)} |')
    lines += ["", "## OOS 主检验和估值族对照", "",
              "| 股票池 | 资金元 | 用途 | 规则 | CAGR % | 最大回撤 % | Calmar | E4M 相关 | 重叠 % | 等权差 pp / p | 四柱 Calmar 差 / p | 裁决 |",
              "|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for j in verdict["judgments"]:
        row = next(r for r in results["summary"] if r["window"] == "OOS" and r["key"] == j["rule"]
                   and all(r[k] == j[k] for k in ("pool", "capital", "slots")))
        alpha, blend = j["alpha"], j["blend"]
        roles = j["roles"].replace("|", " / ")
        lines.append(f'| {j["pool"]} | {j["capital"]} | {roles} | {j["rule"]} |'
                     f' {fmt(row["cagr_pct"])} | {fmt(row["max_dd_pct"])} | {fmt(j["calmar"], 3)} |'
                     f' {fmt(j["correlation_e4m"], 3)} | {fmt(row["holding_overlap_e4m_pct"])} |'
                     f' {fmt(alpha["delta"])} / {fmt(alpha["p_upper"], 3)} |'
                     f' {fmt(blend["delta"], 3)} / {fmt(blend["p_upper"], 3)} | {j["verdict"]} |')
    lines += ["", "全部候选和对照的 IS、OOS 及两段熊市指标见 midcap_lvv_l3_summary.csv。"
              "配对检验使用 200 次置换、每块 20 个会话。", "",
              "编译与研究输入仅以签发本地文件读取，本次行情 HTTP 请求数为 0。"]
    return "\n".join(lines) + "\n"


def run(guard):
    manifest = verified_panel(DATA)
    prior = json.loads((PRIOR / "phase18b_manifest.json").read_bytes())
    expected = prior["before"]
    pit.require(len(expected) == 426 and expected == prior["after"], "Phase18B 保护清单不符")
    before = protected_snapshot(ROOT, expected)
    prior_files, compiled_files = inventory(PRIOR), inventory(DATA)
    coverage = json.loads((DATA / ds.AUDIT).read_bytes())
    OUT.mkdir(parents=True, exist_ok=True)
    lock = {}

    def write_lock(selections, records):
        lock.update(status="locked", window=list(study.IS), capital=study.CAPITALS[0], level=3,
                    clock="monthly", candidates=list(study.CANDIDATES), allowed_slots=list(study.SLOTS),
                    ordering=["IS Calmar", "IS Sharpe", "preregistered enumeration"],
                    compiled_manifest_sha256=PINNED, selection=selections, trials=records)
        pit.write_json(OUT / OUTPUTS[2], lock)

    results = study.run(ROOT, DATA, manifest, write_lock)
    after = protected_snapshot(ROOT, before)
    pit.require(prior_files == inventory(PRIOR) and compiled_files == inventory(DATA),
                "既有报告或签发编译产物发生变化")
    pit.require(guard["attempts"] == 0, "Phase18B.4 离线研究触发网络守卫")
    verdict = dict(status="evaluated", verdict=results["verdict"], compiled_manifest_sha256=PINNED,
                   market_http_requests=guard["attempts"], production_replay=False,
                   selection_basis="post_hoc_from_phase18b3_factor_court", evaluation_completed=True,
                   thresholds=dict(calmar_min=study.CALMAR_MIN, alpha_p_upper_max=study.ALPHA_MAX,
                                   correlation_max_exclusive=study.CORRELATION_MAX, blend_p_upper_max=study.BLEND_MAX),
                   judgments=results["judgments"], stock_issues=coverage["stock_issues"],
                   etf_issues=results["reference_coverage"]["etf_issues"],
                   etf_coverage=results["reference_coverage"]["etf_coverage"], stock_units=results["stock_units"])
    write_csv(OUT / OUTPUTS[0], results["summary"])
    write_csv(OUT / OUTPUTS[1], results["paired"])
    pit.write_json(OUT / OUTPUTS[3], verdict)
    pit.atomic(OUT / OUTPUTS[4], report(lock, verdict, results).encode())
    pit.write_json(OUT / "phase18b4_manifest.json", dict(
        base_commit=BASE, compiled_manifest_sha256=PINNED, market_http_requests=guard["attempts"],
        protected_paths=len(before), before=before, after=after,
        preserved_phase18b3_reports=prior_files, preserved_compiled_files=compiled_files,
        sessions=manifest["sessions"], stocks=manifest["stocks"], stock_issues=verdict["stock_issues"],
        etf_issues=verdict["etf_issues"], etf_coverage=verdict["etf_coverage"],
        production_replay=False, report_sha256={name: sha256_file(OUT / name) for name in OUTPUTS}))
    print(f'Phase 18B.4 {verdict["verdict"]} | {len(results["summary"])} L3 rows | market_http_requests=0')


def main():
    with forbid_http() as guard:
        try:
            run(guard)
        finally:
            assert guard["attempts"] == 0


if __name__ == "__main__":
    main()
