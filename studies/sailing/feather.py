"""Generate an offline S1 comparison and interactive tuning simulator from the validated study."""

import argparse
import json
from pathlib import Path

from sysml_python import execution_session

from projects.vessel.assembly.analysis import beat, feather, integrated as sim


@execution_session()
def run(root):
    """Check the native study, rebuild the matching WASM experiments and plot the cut histories."""

    def read(name):
        return json.loads((root / (name + ".json")).read_bytes())

    info = read("provenance")
    sim.validate(info["sources"])
    if not read("complete")["validated"]:
        raise ValueError("Incomplete study")
    binary = sim.loop.build()
    if sim.hull_study.digest(sim.loop.CRATE / binary) != info["binary"]:
        raise ValueError("Different solver")
    html = Path(__file__).with_suffix(".html")
    info["sources"].update(
        sim.fingerprints(
            Path(__file__),
            html,
            *(
                x
                for x in (sim.loop.CRATE / "replay").iterdir()
                if x.suffix in (".jsx", ".mjs", ".css", ".json")
            ),
        )
    )
    q = sim.candidate()
    p = info["parameters"]
    seed = feather.TRAIN[0]
    options = {}
    selection = read("selection")["selected"]
    for key, j in beat.corrections(sim.scene(q, "upwind", seed), p):
        if read("train-" + key)["template"] != j:
            raise ValueError("Changed " + key)
        w = j["worm"]
        name = f"{w['wakeBandRad'] * 1000:g} mrad / {w['planetary'].get('correctionTauS', w['positionTauS']) * 1000:g} ms"
        options[key] = dict(
            worm=w, motor=j["integrated"]["motor"], beat=j["survey"]["beat"], label=name
        )
    wire = sim.coverage(
        sim.science.science_model(), binary, q[1], q[2]["straight"], False
    )
    wire["driveTrials"] = options
    sim.studio(root, q, seed, info, False, wire)
    data = dict(
        coast=read("coast"),
        cuts={case: read("cuts-" + case)["rows"] for case in ("clear", "upwind")},
        table=read("summary"),
        selected=selection,
        labels={k: v["label"] for k, v in options.items()},
        missions={
            n: read("mission-" + n) for n in dict.fromkeys(["dynamic", selection])
        },
    )
    sim.validate(info["sources"])
    sim.loop.write(root / "report-inputs.json", info)
    (root / "results.html").write_text(
        html.read_text(encoding="utf8").replace(
            "/*DATA*/", json.dumps(data, allow_nan=False).replace("<", r"\u003c")
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    run(cli.parse_args().root)
