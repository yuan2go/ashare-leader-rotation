"""Verify immutable, per-interval evidence before comparing the two pools."""

from hashlib import sha256
import json

from .backtest import protocol as p
from .step3b import CASES, POOLS, require
from .step3c import checked_json, write_json
from .step3d import MODELS, identity, prior_report
from .step3d_analysis import FAMILY_SIZE, PERMUTATIONS, SEED, analyze_case, bridge, evaluate


def compile_report(root):
    raw = (root / "evidence.json").read_bytes()
    evidence = json.loads(raw)
    require(all(evidence[k] == v for k, v in identity().items()), "Wrong Step 3D run")
    days = evidence["days"]
    require(len(days) == 1703 and days == sorted(set(days)) and
            (days[0], days[-1]) == ("2016-01-04", "2022-12-30"), "Invalid IS sessions")
    reference = prior_report()
    pools, records, series, daily = {}, {}, {}, {}
    for pool in POOLS:
        pools[pool] = {}
        for case in CASES:
            filename = f"{pool}_{case}.json"
            data = checked_json(root / filename, evidence["files"][filename])
            reported = reference["pools"][pool]["c2"][case]
            info, records[pool, case], path = analyze_case(data, days, reported)
            pools[pool][case] = info
            daily[pool + "_" + case] = {k: {name: v.tolist() for name, v in path[k].items()} for k in MODELS}
            daily[pool + "_" + case]["account"] = path["account"].tolist()
            if case == "primary":
                series[pool] = path["expanded"]["clean"]
    passed = evaluate(pools, series, days)
    gap = {}
    for case in CASES:
        gap[case] = {}
        for name in MODELS:
            left, right = POOLS
            delta = bridge(records[left, case][name], records[right, case][name])
            require(abs(delta["total"] - (pools[right][case][name]["clean"]["full"] -
                                           pools[left][case][name]["clean"]["full"])) < 1e-12,
                    "Pool contributions do not reconcile")
            gap[case][name] = delta
    report = {**identity(), "first": days[0], "last": days[-1], "sessions": len(days), "complete_is_coverage": True,
              "evidence_sha256": sha256(raw).hexdigest(), "both_pools_pass": passed,
              "permutation": {"seed": SEED, "n_perm": PERMUTATIONS, "family_size": FAMILY_SIZE,
                              "method": "Holm", "alpha": .05, "block": p.BLOCK_SESSIONS},
              "pools": pools, "rule_minus_index": gap}
    return report, {"days": days, "series": daily}


def publish(root):
    from .step3d_markdown import render
    report, daily = compile_report(root)
    markdown = render(report)
    report["daily_sha256"] = write_json(root / "daily.json", daily)
    write_json(root / "report.json", report)
    with (root / "report.md").open("x", encoding="utf-8", newline="\n") as f:
        f.write(markdown)
    print(f"Step 3D complete. Dual-pool support {report['both_pools_pass']}. Market HTTP 0.")
