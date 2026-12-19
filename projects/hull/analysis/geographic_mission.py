"""Exercise the separate SC-006 release and reciprocal course on geographic jobs."""

import argparse
import json
from pathlib import Path

from sysml_python import execution_session

from . import integrated as sim


@execution_session()
def run(folder, out, cases, seed):
    """Replay selected templates with fresh forecasts and no implicit sailing permission."""
    source = json.loads((folder / "inputs.json").read_text())
    if seed not in source["seeds"] or len(cases) != len(set(cases)):
        raise ValueError("expected one known seed and distinct cases")
    out.mkdir(parents=True, exist_ok=False)
    cfg = source["config"]
    settings = sim.passage.settings()
    binary = sim.loop.build()
    batch = dict(schema=1, config=cfg, jobs=[], workers=6)
    index = []
    for case in cases:
        job = json.loads((folder / (case + ".json")).read_text())["base"]
        job.update(reach=source["maps"][case], seed=seed)
        job["scenario"]["name"] = case
        job["survey"].update(
            approach=True,
            endpointEaseRad=settings["endpointEaseRad"],
            beatEaseRad=settings["beatEaseRad"],
        )
        index.append(("approach", job))
    sim.loop.write(
        out / "source.json",
        dict(
            configuration=source["configuration"],
            source_binary=source["binary"],
            runtime=sim.science.REVISION,
            settings=settings,
            executable=sim.hull_study.digest(sim.loop.CRATE / binary),
            sources=sim.fingerprints(Path(__file__).resolve()),
            hardwareAccepted=False,
        ),
    )
    accepted, rows = sim.run_legs(binary, batch, index, settings, out, "out")
    home = [
        ("approach", h)
        for (_, j), r in zip(accepted, rows, strict=True)
        if (h := sim.return_job(j, r, settings))
    ]
    _, back = sim.run_legs(binary, batch, home, settings, out, "home", True)
    print("Requested", cases)
    for name, group in (("out", rows), ("home", back)):
        print(
            name,
            [(r["job"]["scenario"]["name"], r["metrics"]["terminal"]) for r in group],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument(
        "--cases", nargs="+", default=["clear", "bar", "blocked", "adverse"]
    )
    args = parser.parse_args()
    run(args.input, args.output, args.cases, args.seed)
