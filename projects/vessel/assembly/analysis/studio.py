"""Build the standalone H1 sailing lab from the current SC-01 survey configuration."""

import argparse
import base64
import hashlib
from pathlib import Path

from sysml_python import execution_session
from tools.boat_analysis import hull_study, sailing_loop as loop
from tools.boat_analysis.evidence.records import validate
from . import survey, twin, righting, integrated, geographic


@execution_session()
def build(out, *, blog_home=None):
    """Package unapproved single-leg experiments, with no saved release or trajectory."""
    out.mkdir(parents=True, exist_ok=True)
    replay = loop.CRATE / "replay"
    sources = survey.fingerprints(
        Path(__file__).resolve(),
        Path(twin.__file__),
        Path(geographic.__file__),
        Path(geographic.reach.__file__),
        Path(righting.__file__),
        integrated.TIP,
        *geographic.gorge.sources(),
        *twin.science.science_files(),
        *(p for p in replay.iterdir() if p.suffix in {".css", ".mjs", ".jsx", ".json"}),
    )
    _, data = hull_study.candidate([0, 0, 0])
    batch, blocks = survey.jobs(data, False)
    presets = {}
    for block in ("swell-pass", "swell-fault"):
        for label, job in blocks[block]:
            if label == "selective":
                presets.setdefault(job["scenario"]["name"], job["scenario"])
    start = next(
        j
        for label, j in blocks["swell-pass"]
        if label == "selective" and j["scenario"]["name"] == "beat"
    )
    if "leg" in start:
        raise ValueError("Do not export a mission release")
    batch.update(workers=1, jobs=[start | dict(trace=True)])
    coverage = twin.build(data, batch, presets, out)
    binary = loop.wasm()
    identity = dict(
        configuration="SC-01 H1",
        runtime=data["native"]["runtime"],
        sources=sources,
        compiler=loop.invoke("rustc", "-Vv").decode(),
        executable=hashlib.sha256(binary).hexdigest(),
    )
    validate(sources)
    loop.write(out / "coverage.json", dict(coverage=coverage, provenance=identity))
    loop.bundle_html(
        out / "sail.html",
        "live",
        dict(
            batch=batch,
            coverage=coverage,
            gorge=geographic.gorge.forcing(),
            reaches=geographic.scenes(batch["config"]),
            windHead=integrated.web_head(twin.science.science_model()),
            blogHome=blog_home,
            baselineRig=None,
            stations={},
            sections=[],
            wingStudy=None,
            pivot=start["rig"]["pivot"],
            presets=presets,
            swell=start["scenario"]["jonswap"]["swell"],
            wasm=base64.b64encode(binary).decode(),
            provenance=identity,
        ),
        "H1 sailing lab",
    )
    loop.write(
        out / "provenance.json",
        identity | dict(html=hull_study.digest(out / "sail.html")),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=loop.WORK / "studio")
    build(parser.parse_args().output)
