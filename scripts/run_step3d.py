"""Run the registered C2 IS study. Only a new directory may receive a full run."""

import argparse
from pathlib import Path

from alpha_lake.step3d import ROOT, extract, verify_protocol


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode", required=True, choices=("is-only",))
    cli.add_argument("--stage", choices=("all", "extract", "report"), default="all")
    cli.add_argument("--output-dir", type=Path, default=ROOT / "reports/step3d_is_robustness")
    args = cli.parse_args(argv)
    root = args.output_dir.absolute()
    if any(x.casefold() in {"data", ".env", ".."} for x in root.parts):
        cli.error("Use a research output directory")
    if args.stage != "report" and root.exists():
        cli.error("Use a new output directory")
    verify_protocol()
    if args.stage != "report":
        root.mkdir(parents=True)
        extract(root)
    if args.stage != "extract":
        from alpha_lake.step3d_report import publish
        publish(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
