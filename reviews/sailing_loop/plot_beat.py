"""Assemble an offline report from matching upwind, holdout and mission outputs."""

import argparse
import json
from pathlib import Path
from statistics import mean


def render(root, mission):
    """Keep matched denominators, trip samples, and the independent release log."""

    def read(path):
        return json.loads(path.read_text())

    hold = root.with_name(root.name + "-holdout")
    replay = read(root / "same-duty.json")
    sets = []
    meta = read(root / "provenance.json")
    for folder in (root, hold):
        data = read(folder / "provenance.json")
        if data["sources"] != meta["sources"] or data["binary"] != meta["binary"]:
            raise ValueError("Mixed studies")
        arms = read(folder / "summary.json")
        for a in arms:
            template = read(folder / (a["case"] + "-" + a["arm"] + ".json"))
            a["rows"] = template["rows"]
        if folder == hold:
            for extra in replay["holdout"].values():
                arms.append(extra["summary"] | dict(rows=extra["rows"]))
        for a in arms:
            if [x["seed"] for x in a["rows"]] != data["seeds"]:
                raise ValueError("Out-of-order seeds")
            good = [r for r in a["rows"] if r["terminal"] == "finish"]
            a["finishWh"] = mean(r["wh"] for r in good) if good else None
            a["finishWing"] = mean(r["wingWh"] for r in good) if good else None
        sets.append(arms)
    gated = read(mission / "summary.json")
    if gated["provenance"]["binary"] != meta["binary"]:
        raise ValueError("Changed solver")
    doc = dict(
        groups=sets,
        bench=read(root / "bench.json"),
        gated=gated["rows"],
        replay=replay["summary"],
        variant=gated["provenance"]["variant"],
    )
    template = Path(__file__).with_name("beat.html").read_text(encoding="utf-8")
    (root / "results.html").write_text(
        template.replace("/*DATA*/", json.dumps(doc).replace("<", r"\u003c")),
        encoding="utf-8",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("mission", type=Path)
    args = cli.parse_args()
    render(args.root, args.mission)
