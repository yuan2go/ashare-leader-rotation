"""Offline build by default. Each explicit fetch reserves at most 35 HTTP attempts."""

import argparse

from alpha_lake import step5_fundamentals as f


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--probe", action="store_true")
    action.add_argument("--fetch", action="store_true")
    action.add_argument("--build", action="store_true")
    cli.add_argument("--rate-limit-sec", type=float, default=f.INTERVAL)
    cli.add_argument("--max-requests", type=int, default=f.MAX_BATCH)
    args = cli.parse_args(argv)
    if args.fetch or args.probe:
        return f.fetch(args.max_requests, args.rate_limit_sec, args.probe)
    f.build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
