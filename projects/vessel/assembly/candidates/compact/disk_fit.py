"""Screen a flush rudder disk against the compact study's unmodified loft.

Run with uv run python -m projects.vessel.assembly.candidates.compact.disk_fit. The JSON report goes to
build/analysis/hull_dfm. Coordinates are construction mm, x forward, z up.
This is an envelope comparison, not a new hull, trim or sealing calculation.
"""

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from sysml_python import execution_session

from projects.vessel.assembly.analysis import rudder_trade
from tools.boat_analysis.geometry import science_hull as hull
from tools.boat_analysis.science import science_model


def footprint(p, axis, radius, face, n):
    """Return parent skin heights and signed change in the circular prism.

    Use the compact study's waterline interpolation. At each elevation, the
    chord of the trial circle outside the old waterline is the added width.
    Integrate over x and z via midpoint strips. Subtract any preexisting hull
    below the proposed face. Ignore reliefs, seams and the surrounding blend.
    """
    table = 1000 * hull.stations(hull.dimensions(p))
    lines = PchipInterpolator(table[:, 0], table[:, 1:])
    u, v = hull.plan(np.linspace(0, 5, 4097)).T
    start, end = -1000 * p["depth"], 1000 * p["deck"]

    def height(x, y):
        def inside(z):
            a, b, width = lines(z)
            return min(
                x - a, b - x, np.interp(x, a + (b - a) * u, width * v / 2) - abs(y)
            )

        if inside(end) <= 0 or inside(start) >= 0:
            raise ValueError("Disk reaches outside the deck or overlaps the keel")
        # Handle a centreline point at the very end of the waterline.
        return brentq(inside, start, end)

    if not start <= face < end:
        raise ValueError("Screen assumes the disk is above or at the keel root")
    dx = 2 * radius / n
    x = -radius + dx * (np.arange(n) + 0.5)
    y = np.sqrt(radius**2 - x**2)
    dz = (end - start) / n
    volume = (start - face) * math.pi * radius**2
    for a, b, width in lines(start + (np.arange(n) + 0.5) * dz):
        old = np.interp(axis + x, a + (b - a) * u, width * v / 2, left=0, right=0)
        volume += 2 * dx * dz * np.maximum(y - old, 0).sum()
    return dict(
        centreZ=height(axis, 0),
        aftZ=height(axis - radius, 0),
        forwardZ=height(axis + radius, 0),
        sideZ=height(axis, radius),
        prismDeltaL=volume / 1e6,
    )


@execution_session()
def screen():
    """Bind the live R1 and compact configurations and test two face levels."""
    model = science_model()
    base, origin = hull.baseline()
    blade, limits, source = rudder_trade.setup()
    q = {
        k: model.eval("BlueDogGorgeWaves::compactStudy." + k)
        for k in ("maxLengthM", "armM", "sweptRadiusM", "beamSteps")
    }
    axis = -1000 * q["armM"]
    # Trial dimensions, independent of the installed R1 guard.
    radius, gap, thickness, back_gap, centre_floor = 60.0, 1.0, 4.0, 1.5, 1.5
    lead = blade["chord"] / 2
    centred = blade | dict(stockX=axis, rootLeadMm=lead)
    edge = math.hypot(lead, blade["bladeThicknessMm"] / 2)
    clipped = 2 * blade["rootLeadMm"]
    # Both fixed-chord cases use the existing swept-strip convention. A
    # clipped root needs a different pressure integration and is area-only.
    hinge = {}
    for name, foil in (("offset", blade | dict(stockX=axis)), ("centred", centred)):
        hinge[name] = [
            rudder_trade.load(
                foil, limits, "swept", speed, math.radians(12), wet=wet, cp=cp
            )
            for speed in (1.5, 2.0)
            for wet in (1.0, 0.5)
            for cp in (0.25, 0.35)
        ]
    if radius <= edge or centre_floor >= thickness:
        raise ValueError("Insufficient root coverage or no central relief")
    data = dict(
        runtime=origin["runtime"],
        sources=origin["sources"],
        compact=q,
        drivers={
            str(f): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in (
                Path(__file__),
                Path(hull.__file__),
                Path(rudder_trade.__file__),
                Path("projects/vessel/assembly/analysis/rudder.py"),
            )
        },
        r1=blade,
        hinge=hinge,
        clippedRootMm=clipped,
        clippedLossMm2=(blade["chord"] - clipped) * blade["kneeDepthMm"] / 2,
        centeredRootLeadMm=lead,
        tipBoxRadiusMm=math.hypot(
            lead + blade["tipSetbackMm"], blade["bladeThicknessMm"] / 2
        ),
        trialMm=dict(
            radius=radius,
            radialGap=gap,
            thickness=thickness,
            backGap=back_gap,
            centreFloor=centre_floor,
            stockX=axis,
        ),
        worstRootRadiusMm=edge,
        edgeReserveMm=radius - edge,
        aftRunMm=500 * q["maxLengthM"] + axis - radius - gap,
        parentSweepReserveMm=500 * q["maxLengthM"] + axis - 1000 * q["sweptRadiusM"],
        cases=[],
    )
    if source["runtime"] != origin["runtime"]:
        raise ValueError("Mixed model runtimes")
    for step in (q["beamSteps"], q["beamSteps"] - 1):
        p = base | dict(
            length=q["maxLengthM"],
            arm=q["armM"],
            beam=round(base["beam"] + step * base["beamStep"], 6),
        )
        for rise in (0, 20):
            face = blade["bladeTop"] + rise
            test = centred | dict(
                bladeTop=face,
                lowerJournalMm=blade["lowerJournalMm"] + rise,
            )
            force = rudder_trade.load(test, limits, "swept", 3.0, test["helmRad"])
            reaction = rudder_trade.support(
                test, limits, force["resultantN"], abs(force["hingeNm"])
            )
            coarse, fine = (footprint(p, axis, radius, face, n) for n in (250, 1000))
            data["cases"].append(
                dict(
                    beamMm=1000 * p["beam"],
                    faceZ=face,
                    roofZ=face + thickness + back_gap,
                    toeZ=face + centre_floor + back_gap,
                    lowerZ=test["lowerJournalMm"],
                    **fine,
                    offsetFootprint=footprint(p, axis, 86.0, face, 1000),
                    changeOnRefinementL=fine["prismDeltaL"] - coarse["prismDeltaL"],
                    force=force,
                    support=reaction,
                )
            )
    return data


if __name__ == "__main__":
    report = screen()
    out = Path("build/analysis/hull_dfm/disk-fit.json")
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for case in report["cases"]:
        print(
            case["beamMm"],
            case["faceZ"],
            case["centreZ"],
            case["aftZ"],
            case["forwardZ"],
            case["sideZ"],
            case["prismDeltaL"],
            case["changeOnRefinementL"],
            case["support"]["lowerReactionN"],
        )
