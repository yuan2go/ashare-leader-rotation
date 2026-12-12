"""Run only the two registered Step 3C comparisons on the pinned IS data."""

import argparse
from pathlib import Path

from alpha_lake.step3b import ROOT, load_is
from alpha_lake.step3c import extract, verify_protocol


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode", required=True, choices=("is-only",))
    cli.add_argument("--stage", choices=("b", "c2", "report", "all"), default="all")
    cli.add_argument("--output-dir", type=Path, default=ROOT / "reports/step3c_is_validation")
    args = cli.parse_args(argv)
    root = args.output_dir.absolute()
    if "data" in {part.casefold() for part in root.parts} or (args.stage == "all" and root.exists()):
        cli.error("Choose a new research directory outside data for a full run")
    verify_protocol()
    if args.stage != "report":
        market = load_is()
        for stage in ("b", "c2") if args.stage == "all" else [args.stage]:
            extract(stage, market, root)
        del market
    if args.stage in ("report", "all"):
        from alpha_lake.step3c_report import publish
        publish(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
