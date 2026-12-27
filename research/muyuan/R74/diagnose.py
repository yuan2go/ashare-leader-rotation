"""After inspecting R74, compare levels and changes. Never change the orders."""

from pathlib import Path
from statistics import mean
import sys
from study74 import prev, base, emit


def report(directory):
    all_rows = prev.read(directory / "decisions_pre.csv")
    paired = {z["origin"]: z for z in prev.read(base.HERE / "report/paired_pre.csv")}
    reasons = []
    available = []
    for z in all_rows:
        other = paired[z["origin"]]
        assert other["end"] >= z["maturity"] and (
            other["end"] != z["maturity"] or z["t_net"] == other["T_excess"]
        )
        if (
            other["end"] != z["maturity"]
            or z["t_change"] != other["T_delta"]
            or z["opportunity"] == "0"
        ):
            reasons.append(
                dict(
                    date=z["origin"],
                    maturity=z["maturity"],
                    opportunity=z["opportunity"],
                    change=z["t_change"],
                    end_change=other["T_delta"],
                    end=other["end"],
                    net=z["t_net"],
                    end_net=other["T_excess"],
                    X=z["X"],
                    F=z["F"],
                    label=z["label"],
                )
            )
        if z["score"] == "":
            continue
        ahead = float(z["xs20"]) > 0
        positive = float(z["own_flow"]) > 0
        peers = int(z["positive"]) * 2 > int(z["n"])
        available.append(
            dict(
                wave=z["wave"],
                first=int(z["first"]),
                date=z["origin"],
                label=z["label"],
                lot=int(z["opportunity"]),
                change=int(z["t_change"]),
                nav=float(z["t_net"]),
                ahead=ahead,
                positive=positive,
                peers=peers,
                joint=peers and positive,
                F=z["F"] == "1",
                combination=("lead" if ahead else "lag") + ("+" if positive else "-"),
            )
        )
    result = []
    for scope, group in [
        ("all", available),
        ("first", [z for z in available if z["first"]]),
        ("2015-20", [z for z in available if z["date"] < "2021"]),
        ("2021-26H1", [z for z in available if z["date"] >= "2021"]),
    ]:
        for field in ("ahead", "positive", "peers", "joint", "F", "combination"):
            for val in sorted(set(z[field] for z in group)):
                a = [z for z in group if z[field] == val]
                result.append(
                    dict(
                        scope=scope,
                        field=field,
                        level=val,
                        n=len(a),
                        relay=sum(z["label"] == "relay" for z in a),
                        top=sum(z["label"] == "top" for z in a),
                        no_lot=sum(not z["lot"] for z in a),
                        win=sum(z["change"] > 0 for z in a),
                        loss=sum(z["change"] < 0 for z in a),
                        total=sum(z["change"] for z in a),
                        avg=mean(z["change"] for z in a),
                        net=mean(z["nav"] for z in a),
                    )
                )
    emit(directory, "levels", result)
    emit(directory, "bridge", reasons)


if __name__ == "__main__":
    report(Path(sys.argv[1]))
