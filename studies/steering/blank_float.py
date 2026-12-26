"""Apply the native SC-01 damage screen to the K1 blank loading.

Rebuild isolated displacement partitions in a private work directory. No
flotation credit for an optical probe, filled bore, nominal closure, functioning
bilge pump or assumed rescue. The same one-piece displacement envelope, sockets,
wing closure alternatives, water uptake and coupled losses govern both fits.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from projects.vessel.assembly.analysis import (
    production as cad,
    production_load as loads,
    sea_trials as kit,
    service_audit as damage,
    righting,
)
from . import voyages as v

BASE = v.WORK / "flotation"


def summary(report):
    """Keep compact comparison data and all limiting cases, including sink cases."""
    out = {}
    for label, state in report["states"].items():
        row = {k: i for k, i in state.items() if k not in ("curve", "equilibria")}
        row["stableTiltsDeg"] = [
            q["tiltDeg"] for q in state.get("equilibria", []) if q["stable"]
        ]
        out[label] = row
    return out


def run(refresh_support=False):
    """Require agreement with the loaded volume audit before using the blank mass."""
    old = cad.WORK, cad.STAGE
    cad.WORK = BASE
    cad.STAGE = BASE / "staged"
    BASE.mkdir(parents=True, exist_ok=True)
    try:
        spec = cad.setup()
        report = json.loads((cad.OUT / "Service-checks.json").read_bytes())
        legacy = report["flotation"]["SC01"]
        for name, digest in report["source"].items():
            # Only a refreshed spar analysis with identical engineering
            # consequences can reuse the prior, closed service gauges.
            if (
                refresh_support
                and name
                == (cad.OUT / "structural.json").relative_to(cad.ROOT).as_posix()
            ):
                continue
            if (
                v.digest(cad.ROOT / name) != digest
                and loads._digest(cad.ROOT / name) != digest
            ):
                raise ValueError("Stale reference: " + name)
        part = json.loads(kit.EVIDENCE.read_bytes())
        kit.draft_floor(part["profile"]["identity"])
        cad.sim.loop.write(BASE / "Backbone-measured.json", cad.measure(cad.FRAME))
        if refresh_support:
            target = cad.OUT / "Service-checks.json"
            previous = target.read_bytes()
            (BASE / (v.digest(target) + ".json")).write_bytes(previous)
            frame = json.loads((cad.OUT / "structural.json").read_bytes())
            if (
                damage.support(spec, frame) != report["support"]
                or damage.facings() != report["facings"]
                or damage.seals(spec) != report["pressure"]
            ):
                raise ValueError("Review changed strength before reusing access gauges")
            damage.run(spec, report["fit"])
            current = json.loads(target.read_bytes())
            if any(current[k] != value for k, value in report.items() if k != "source"):
                target.write_bytes(previous)
                raise ValueError("Review changed structural or hydro results")
            legacy = current["flotation"]["SC01"]
            print(
                "Independent structural and damage rerun matched in all fields.",
                flush=True,
            )
        shells, volumes = damage.cells(spec, 0.27)
        prior = legacy["nominalL"]
        if prior.keys() != volumes.keys() or not all(
            np.isclose(prior[k], val, rtol=0, atol=1e-5) for k, val in volumes.items()
        ):
            raise ValueError("Changed displacement cuts")
        artifacts = [
            Path(__file__),
            kit.EVIDENCE,
            kit.PART,
            cad.FRAME,
            cad.K1,
            cad.OUT / "Service-checks.json",
            Path(righting.__file__),
            Path(damage.__file__),
            Path(cad.__file__),
        ]
        full = json.loads((cad.OUT / "Checks.json").read_bytes())["cases"]["SC01"]
        control = damage.flooding(spec, shells, volumes, full["withProvision"])
        data = dict(
            runtime=spec["runtime"],
            physical=False,
            inputs={
                path.relative_to(v.ROOT).as_posix(): v.digest(path)
                for path in artifacts
            },
            nominalL=volumes,
            loaded=summary(control),
            scope="Flotation only. Independent mast analyses excluded.",
            variants={},
        )
        for q in part["cases"]:
            result = damage.flooding(spec, shells, volumes, q)
            key = str(round(1000 * q["closureKg"]))
            data["variants"][key] = summary(result)
            v._store(BASE / (key + ".json"), result)
        v._store(v.DIR / "blank-float.json", data)
    finally:
        cad.WORK, cad.STAGE = old


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-support", action="store_true")
    run(parser.parse_args().refresh_support)
