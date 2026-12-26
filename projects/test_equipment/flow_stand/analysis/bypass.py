"""Screen the single 6030 with parallel room inlets and a removable lane plate."""

from pathlib import Path
import json
from importlib.metadata import version

import numpy as np
from scipy.optimize import brentq

from .airflow import APC, CASES, GEM, LANE, ROOT, REVISION, load, point
from .air_field import CAD, OUT, digest, metrics


def split(
    rpm, opening, beta, plate=True, name=GEM, case="middle", port_cd=0.62, plate_cd=0.62
):
    """Return mean lane speed and branch flows for equal side openings in mm."""
    if not 0 <= opening <= 120 or not (0 < port_cd <= 1 and 0 < plate_cd <= 1):
        raise ValueError("invalid side slot or discharge coefficient")
    # Static depression in a mixed buffer includes loss of lane kinetic head.
    # With a plate use the orifice discharge term in place of free discharge.
    k = CASES[case][5] + 3.2 / 16
    k += (LANE / (4 * 0.04**2 * plate_cd)) ** 2 if plate else 1
    lane = LANE / np.sqrt(k)
    ports = 2 * 0.14 * opening / 1000 * port_cd
    effective = (LANE / (lane + ports)) ** 2
    result = point(name, rpm, 1, case, beta, equivalent_lane_k=effective)
    total = result["mps"] * LANE
    speed = total / (lane + ports)
    u = speed * lane / LANE
    assert abs(u * LANE + speed * ports - total) < 1e-10
    return dict(
        mps=u,
        bypass_lps=1000 * speed * ports,
        total_lps=1000 * total,
        capped=bool(result["capped"]),
    )


def plate_field(skew, modes, distance):
    """Unit mean velocity perturbation at distance in mm in a straight square duct.

    Integrate cosine modes over four 40 mm square ports on 100 mm pitch.
    Right and left columns draw 1 +/- skew. Return 3x3 samples, [axial,y,z].
    """
    y, z = np.meshgrid([60, 100, 140], [60, 100, 140])
    field = np.zeros((3, 3, 3))

    def projection(i, imbalance):
        k = i * np.pi / 200
        return (
            (1 + (i > 0))
            * np.sinc(i * 0.1)
            * ((1 - imbalance) * np.cos(k * 50) + (1 + imbalance) * np.cos(k * 150))
            / 2
        )

    for i in range(modes + 1):
        for j in range(modes + 1):
            if i + j == 0:
                continue
            r = np.hypot(i, j)
            a = (
                projection(i, skew)
                * projection(j, 0)
                * np.exp(-np.pi * r * distance / 200)
            )
            u, v = i * np.pi * y / 200, j * np.pi * z / 200
            field[:, :, 0] += a * np.cos(u) * np.cos(v)
            field[:, :, 1] -= a * i / r * np.sin(u) * np.cos(v)
            field[:, :, 2] -= a * j / r * np.cos(u) * np.sin(v)
    return field


def screen(grid, u, draft, loss=0.25):
    """Worst metrics over both signs of inlet pressure gradient and transverse drift.

    draft in m/s sets both dynamic pressure contrast amplitude and residual
    crossflow at the station. These independent imposed disturbances are unmeasured.
    """
    results = []
    for sign in (-1, 1):
        f = grid * u
        square = f[:, :, 0] ** 2 + sign * np.array([-1, 0, 1]) * (
            draft**2 + loss * u * u / 16
        )
        if square.min() <= 0:
            raise ValueError("outside forward flow assumption")
        f[:, :, 0] = np.sqrt(square)
        f[:, :, 1] += np.copysign(draft, f[:, :, 1])
        results.append(metrics(f))
    return {k: max(row[k] for row in results) for k in results[0]}


def study():
    """Check design fingerprints, sweep flow split and find conditional speed floors."""
    load()
    geometry = json.loads((CAD / "geometry.json").read_text())
    fields = json.loads((OUT / "fields.json").read_text())
    base = Path(__file__).parent
    if (
        geometry["source"] != digest(base / "stand_parts.py")
        or fields["source"] != digest(base / "air_field.py")
        or fields["geometry"] != digest(CAD / "geometry.json")
    ):
        raise ValueError("regenerate geometry and baseline fields")
    beta = geometry["checks"]["grille_open_fraction"]
    paths = [
        base / f
        for f in (
            "bypass.py",
            "airflow.py",
            "air_field.py",
            "stand_guide.py",
        )
    ] + [
        ROOT / "projects/vessel/sensors/wind/analysis/down/firmware_inputs.py",
        CAD / "geometry.json",
        OUT / "fields.json",
        ROOT / "build/analysis/w1f/profile.json",
    ]
    report = dict(
        runtime=REVISION,
        hashes={str(f.relative_to(ROOT)): digest(f) for f in paths},
        apc=APC,
        versions={k: version(k) for k in ("numpy", "scipy", "pyamg")},
        flows=[],
        quality=[],
    )
    for rpm in (4000, 6000, 8000):
        for plate in (False, True):
            for opening in (0, 30, 60, 90, 120):
                if opening == 0 and not plate:
                    row = point(GEM, rpm, 1, "middle", beta)
                    central = dict(mps=row["mps"], capped=row["capped"])
                    variants = [
                        point(name, rpm, 1, case, beta)["mps"]
                        for case in CASES
                        for name in [GEM, *APC]
                    ]
                else:
                    central = split(rpm, opening, beta, plate)
                    variants = [
                        split(rpm, opening, beta, plate, name, case, a, b)["mps"]
                        for case in CASES
                        for name in [GEM, *APC]
                        for a in (0.5, 0.75)
                        for b in (0.5, 0.75)
                    ]
                report["flows"].append(
                    dict(
                        rpm=rpm,
                        plate=plate,
                        mm=opening,
                        low=min(variants),
                        high=max(variants),
                        **central,
                    )
                )
                if opening == 120 or plate:
                    print(
                        rpm,
                        plate,
                        opening,
                        *(
                            round(x, 3)
                            for x in (central["mps"], min(variants), max(variants))
                        ),
                        central["capped"],
                    )
    for distance, skew, defect in [
        (200, 0.1, "centred"),
        (300, 0, "centred"),
        (300, 0.1, "centred"),
        (300, 0.2, "centred"),
        (300, 0.1, "leak"),
        (300, 0.1, "bow"),
    ]:
        delta = plate_field(skew, 12, distance)
        assert np.max(abs(delta - plate_field(skew, 6, distance))) < 1e-8
        original = np.array(fields["5mm-1"][defect]["grid"])
        grids = (original + delta, original + plate_field(-skew, 12, distance))

        def worst(u, d):
            pair = [screen(grid, u, d) for grid in grids]
            return {k: max(s[k] for s in pair) for k in pair[0]}

        def margin(u, d):
            s = worst(u, d)
            return max(s["peak_pct"] / 2, s["max_angle_deg"]) - 1

        floors = {}
        for d in (0.002, 0.005, 0.01, 0.02):
            floors[str(d)] = (
                brentq(margin, 2 * d, 10, args=(d,)) if margin(10, d) < 0 else None
            )
        print(distance, skew, defect, worst(1, 0), floors)
        report["quality"].append(
            dict(
                distance_mm=distance,
                skew=skew,
                defect=defect,
                floors_mps=floors,
                at_5mm_s={
                    str(u): worst(u, 0.005)
                    for u in (0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 1)
                },
            )
        )
    return report


if __name__ == "__main__":
    (OUT / "bypass.json").write_text(json.dumps(study(), indent=2))
