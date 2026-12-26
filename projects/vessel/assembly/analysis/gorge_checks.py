"""SC-01 CAD righting, refinement, head waveform and fault cross-checks.

Consumes an immutable sea_trial setup. Writes only diagnostic evidence. Use
the same installed chemistry, controller interlocks, chart and model revision.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from sysml_python import execution_session
from . import sea_trial, sea_geometry, righting, integrated as sim, prototype, head_flow


class Weighted:
    """Superpose signed closed displacement meshes at a common waterplane."""

    def __init__(self, hull, wing, fraction):
        self.parts = (hull, wing)
        self.fraction = fraction

    def plane(self, up):
        """Return volume and first moments with fractional rig sealing."""
        (a, l, h), (b, m, n) = [part.plane(up) for part in self.parts]

        def wet(z, moments=False):
            w = self.fraction
            if moments:
                va, ma = a(z, True)
                vb, mb = b(z, True)
                return va + w * vb, ma + w * mb
            return a(z) + w * b(z)

        return wet, min(l, m), max(h, n)


def righting_sweep(c, trial, folder=None):
    """Independent triangle clipping of CAD, fixed fore-aft chord, no waves."""
    hull = righting.Body(*(sea_geometry.surface(k) for k in ("K1", "Rudder", "Stock")))
    roots = json.loads(((folder or prototype.CONTROL) / "surface.json").read_text())[
        "roots"
    ]

    def surface(key):
        v, i = roots[key]
        return (np.reshape(v, (-1, 3)) * 1e-5)[np.reshape(i, (-1, 3))]

    wing = righting.Body(surface("Wing"), surface("W1G"))
    span = trial["installedSpanM"] if folder is None else trial["intermediateSpanM"]
    ratio = span / trial["installedSpanM"]
    z0 = trial["rigDatumM"]
    tip = sea_geometry.moments("W1G")[1][2] + span - trial["installedSpanM"]
    remainder = trial["rigMassKg"] - trial["tipKg"]
    cg = np.array(c["cg"])
    cg[2] += (
        0.125
        - c["deck"]
        + (trial["tipKg"] * (tip - z0) + remainder * (z0 - 0.125) * (ratio - 1))
        / c["mass"]
    )
    results = {}
    for fraction in [0.0, trial["sealedFraction"], 1.0]:
        body = Weighted(hull, wing, fraction)
        rows = []
        prev = None
        for roll in range(0, 181, 10):
            try:
                prev = righting.attitude(body, c["mass"] / c["rho"], cg, roll, prev)
                rows.append(prev)
            except ValueError:
                prev = None
                rows.append(dict(rollDeg=roll, stablePitch=False))
        results[str(fraction)] = rows
    return dict(
        mass=c["mass"],
        cg=cg.tolist(),
        hull=hull.volume,
        rig=wing.volume,
        angles=results,
    )


def validate_geometry(out, t):
    """Read back the STEP roots and verify tip and spar travel together."""
    inventory = {}
    for name in ["short", "intermediate"]:
        span = t[name + "SpanM"]
        folder = out / name
        prototype.build(output=folder, span_m=span)
        index = json.loads((folder / prototype.INDEX.name).read_text())
        b = index["boundsMm"]
        ref = json.loads(prototype.INDEX.read_text())["boundsMm"]
        for key in ref:
            z = (span - t["installedSpanM"]) * 1000
            expected = ref[key].copy()
            if key in ("Wing", "Spar", "W1G"):
                expected[5] += z
            if key == "W1G":
                expected[2] += z
            np.testing.assert_allclose(b[key], expected, atol=0.01)
        mesh = json.loads((folder / prototype.MESH.name).read_text())
        v, i = mesh["roots"]["Wing"]
        tri = (np.reshape(v, (-1, 3)) * 1e-5)[np.reshape(i, (-1, 3))]
        vol = np.linalg.det(tri).sum() / 6
        np.testing.assert_allclose(
            vol,
            sea_geometry.moments("Wing")[0]
            * (span - 0.006)
            / (t["installedSpanM"] - 0.006),
            rtol=1e-5,
        )
        inventory[name] = dict(index=index, wingM3=vol)
    return inventory


def waveform_check(out):
    """Inject the eight independent CFD delays before ADC and stock C DSP."""
    from projects.vessel.sensors.wind.analysis.down import waveform, firmware_inputs
    from tools.boat_analysis.model.runtime import load_model
    import os, subprocess

    model = load_model()
    cfg = {
        k: model.eval("BlueDogConfigurationUltrasonicWindW1C::candidate." + k)
        for k in firmware_inputs.FIELDS
    }
    cfg.update(
        {
            k: model.eval("BlueDogConfigurationUltrasonicWindW1E::compact." + k)
            for k in ("mountingCircleM", "gapM")
        }
    )
    exe = out / "w1g.exe"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-O2",
            "-std=c11",
            firmware_inputs.SRC / "wind.c",
            firmware_inputs.SRC / "replay.c",
            "-lm",
            "-o",
            exe,
        ],
        check=True,
    )
    make = waveform.waveform(cfg, np.random.default_rng(4201))
    frames = [(0, 0, make(amp=0)), (1, 0, make())]

    def distorted(projections, wet):
        # Generate each packed lane separately, keeping the shared transducer
        # mismatch and calibration. The axial speed includes both reflected
        # legs. Keep its local squared speed in the common time term.
        raw = np.empty((4, 1024, 2), dtype="<u2")
        for i, (axis, speed) in enumerate(zip(waveform.AXES, projections, strict=True)):
            signal = make(
                xy=axis * speed, scatter=0.08 if wet else 0, amp=220 if wet else 400
            )
            lane = np.frombuffer(signal, dtype="<u2").reshape(raw.shape)
            raw[i // 2, :, i % 2] = lane[i // 2, :, i % 2]
        return raw.tobytes()

    labels = []
    data = json.loads(Path(head_flow.__file__).with_suffix(".json").read_text())
    for r in data["rows"][1:]:
        for speed in [2, 5, 10, 15, 20]:
            a, b, c, d = np.asarray(r["pair"]) * speed
            for wet in (False, True):
                raw = distorted([a, c, -a, d, -b, -d, b, -c], wet)
                frames.append((2, 0, raw))
                labels.append(dict(case=r["case"], mps=speed, wet=wet))
    rows, key = waveform.replay(exe, frames)
    for tag, r in zip(labels, rows[2:], strict=True):
        tag.update(
            status=int(r["status"]),
            pairError=float(r["disagree"]),
            est=r["xy"].tolist(),
        )
    return dict(
        stimulus=key,
        source=firmware_inputs.digest(firmware_inputs.SRC / "wind.c"),
        fixture=firmware_inputs.digest(Path(waveform.__file__)),
        rows=labels,
    )


def convergence(out, setup, binary):
    """Vary time step and CAD quadrature separately on matched water phases."""
    blocks = {}
    for name in [
        "clear",
        "upwind",
        "Gorge breeze",
        "Hatchery sets",
        "Hatchery classic",
    ]:
        for dx, dt in [(False, 10), (True, 10), (False, 5), (True, 5)]:
            group = []
            for seed in (4201, 4202, 4203, 4204):
                j = sea_trial.arm(
                    setup["base"][name],
                    setup["trial"],
                    "full",
                    "selective",
                    seed,
                    dict(fine=dx),
                )
                j["step_ms"] = dt
                j["scenario"]["seconds"] = 12
                group.append(j)
            blocks[f"{name}/{int(dx)}/{dt}"] = group
    for start in ("Drift", "Established", "Feather", "Inverted"):
        for f in (0.0, 0.5, 1.0):
            jobs = []
            for seed in (4201, 4202):
                j = sea_trial.arm(
                    setup["base"]["Hatchery classic"],
                    setup["trial"],
                    "full",
                    "selective",
                    seed,
                    dict(start=start, sealedFraction=f),
                )
                j["scenario"]["seconds"] = 25
                jobs.append(j)
            blocks[f"{start}/{f}"] = jobs
    sea_trial.evaluate(out, binary, setup["batch"], "refinement", blocks)


@execution_session()
def run(out):
    """Verify provenance before reusing any campaign configuration."""
    provenance = json.loads((out / "provenance.json").read_text())
    sim.validate(provenance["sources"])
    setup = json.loads((out / "setup.json").read_text())
    binary = "../../build/analysis/sailing-loop/target/release/river"
    if sim.hull_study.digest(sim.loop.CRATE / binary) != provenance["binary"]:
        raise ValueError("Binary changed")
    folder = out / "checks"
    folder.mkdir(exist_ok=True)
    sim.loop.write(folder / "geometry.json", validate_geometry(folder, setup["trial"]))
    sim.loop.write(folder / "adc.json", waveform_check(folder))
    sim.loop.write(
        folder / "righting.json",
        righting_sweep(setup["batch"]["config"], setup["trial"]),
    )
    sim.loop.write(
        folder / "righting960.json",
        righting_sweep(
            setup["batch"]["config"], setup["trial"], folder / "intermediate"
        ),
    )
    convergence(folder, setup, binary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
