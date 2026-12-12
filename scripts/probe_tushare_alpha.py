"""Explicitly opt in to the fixed 32-call survey. Default to verified local replay."""

import argparse

from alpha_lake.backtest.protocol import research_identity
from alpha_lake.providers.tushare_alpha_probe import publish


def verify():
    if research_identity() != "2e08f0b5fb963e6deb9df3a1cc978901f2d8752796084fd580f9053fda758083":
        raise RuntimeError("Research identity mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--fetch", action="store_true")
    modes.add_argument("--replay-only", action="store_true")
    args = parser.parse_args()
    verify()
    try:
        publish(replay_only=not args.fetch)
    except Exception as exc:
        print(type(exc).__name__, "survey stopped")
        return 1
    finally:
        verify()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
