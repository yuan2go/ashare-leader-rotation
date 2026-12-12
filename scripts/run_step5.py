"""Step 5B. Accept only the two local IS snapshots pinned by the preregistration."""

import argparse
import os
import sys


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("Step 5B is offline")
    if event in {"open", "os.listdir", "os.scandir"} and args and isinstance(args[0], (str, bytes)):
        parts = os.fsdecode(args[0]).casefold().replace("\\", "/").split("/")
        if any(k in (".env", "step5_fundamentals_oos") or k.startswith("2023-01-01-2026-11-30-") for k in parts):
            raise PermissionError("Not an IS input")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--mode", choices=("is-only",), default="is-only")
    cli.parse_args(argv)
    sys.addaudithook(offline)
    from alpha_lake.step5_report import run
    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
