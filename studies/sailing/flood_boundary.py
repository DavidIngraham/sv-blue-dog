"""Check the residual flooded freeboard near complete submersion.

Run after production CAD to supply measured socket and sleeve envelopes.
This sensitivity only varies chord length and mass/CG. The end bulkheads,
blind cups and flooded core are treated identically to the service screen.
"""

import hashlib
import json
from pathlib import Path
import numpy as np

from projects.vessel.assembly.analysis import production as cad, service_audit, righting


def sensitivity(p):
    """Return multiple-start trim, emerged volume and waterplane area in SI and mm."""
    link = cad.OUT / "Checks.json"
    report = json.loads(link.read_bytes())
    q = report["cases"]["SC01"]["withProvision"]
    if (
        report["runtime"] != p["runtime"]
        or p["configurationId"] != report["configuration"]
    ):
        raise ValueError("Prepare the vessel assembly before checking exposure")
    loads = {
        "installed": (q["massKg"], q["cgMm"]),
        "minus188gAtCg": (q["massKg"] - 0.188, q["cgMm"]),
        "plus100gAtCg": (q["massKg"] + 0.100, q["cgMm"]),
        "plus350gAtCg": (q["massKg"] + 0.350, q["cgMm"]),
        # Before the continuous transfer rings were added. This is only
        # a local sensitivity at the exact previous ledger point.
        "previous": (
            25.4041156419696,
            [-81.9552639053378, 0.561435121883064, -79.291958369647],
        ),
    }
    out = dict(
        runtime=p["runtime"],
        ledgerSha256=hashlib.sha256(link.read_bytes()).hexdigest(),
        previousSha256="fdbd4ea8a3992a6d1672c3e174b0842c72e338859b17bfb4407bf53a715b2c4d",
        tool=report["tool"],
        cases=[],
    )
    cells = ("Afterpeak", "Steering", "Bow", "Sealed blade", "Ballast shoe")
    for step in (0.37, 0.27, 0.11):
        segments, capacity = service_audit.cells(p, step)
        void = service_audit.sockets()
        body = righting.Body(*(segments[k] for k in cells), void)
        reference = sum(capacity[k] for k in cells) + 1000 * righting.Body(void).volume
        for label, (mass, xyz) in loads.items():
            if step != 0.27 and label != "installed":
                continue
            target = mass / p["waterDensity"]
            row = dict(
                load=label,
                massKg=mass,
                cgMm=xyz,
                chordMm=step,
                excessL=1000 * (body.volume - target),
                nativeL=reference,
                meshL=1000 * body.volume,
            )
            out["cases"].append(row)
            if body.volume > target:
                roots = righting.equilibria(
                    body, target, np.array(xyz) * 0.001, list(righting.starts())
                )
                stable = [r for r in roots if r["stable"]]
                row["stable"] = stable
                if stable:
                    route = stable[0]
                    up = np.array(route["up"])
                    wet = body.plane(up)[0]
                    level = route["levelM"]
                    row.update(
                        sternMm=float(up @ [-660, 0, 125] - 1000 * level),
                        steeringMm=float(
                            up @ [-563.5, -45 * np.sign(up[1]), 125] - 1000 * level
                        ),
                        bowMm=float(up @ [660, 0, 125] - 1000 * level),
                        waterplaneM2=float(
                            (wet(level + 0.0001) - wet(level - 0.0001)) / 0.0002
                        ),
                    )
            print(step, label, row.get("sternMm"), row.get("waterplaneM2"), flush=True)
    out["implementation"] = {
        f.name: hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for f in (Path(__file__), Path(service_audit.__file__), Path(righting.__file__))
    }
    cad.sim.loop.write(cad.WORK / "Exposure.json", out)
    return out


if __name__ == "__main__":
    sensitivity(cad.setup())
