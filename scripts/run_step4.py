"""Execute only the preregistered Step 4 IS research. No path or strategy overrides."""

import argparse
import sys

from alpha_lake.step4_report import run


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("Step 4 is offline")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mode", choices=("is-only",), default="is-only")
    parser.parse_args(argv)
    sys.addaudithook(offline)
    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
