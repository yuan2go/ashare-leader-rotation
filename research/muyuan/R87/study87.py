"""Analysis of R86 events after verification of sealed forecasts."""

import json
import sys
from pathlib import Path

from data87 import inputs
from fit84 import verify
from interval87 import construct, contrasts, describe


def run(ev, dest):
    verify(dest, "eval")
    panels, _rows, locks = inputs(ev)
    locked = json.loads((dest / "inputs.json").read_bytes())
    assert all(locked[k] == v for k, v in locks.items())
    out = dest / "report"
    a, f = construct(panels, out)
    describe(a, f, out)
    contrasts(a, f, out)
    print("matched", len(a), "intervals and", len(f), "fixed paths")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
