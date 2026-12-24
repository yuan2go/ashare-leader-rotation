"""Export only named statistical summaries. Run in repository root."""
import hashlib
import json
from pathlib import Path
import sys


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(out,folder):
    folder.mkdir(parents=True,exist_ok=False)
    info = json.loads((out/"panel.lock").read_bytes())
    info.pop("offsets")
    info["artifacts"] = {p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()}
    info["public_lf"] = {}
    for name in ["results.json","power.json","sorting.json","crosscheck.json","common.json"]:
        f = folder/name
        f.write_bytes((out/name).read_bytes().replace(b"\r\n",b"\n"))
        info["public_lf"][name] = digest(f)
    (folder/"manifest.json").write_bytes((json.dumps(info,indent=2)+"\n").encode())


if __name__=="__main__":
    export(*map(Path,sys.argv[1:]))
