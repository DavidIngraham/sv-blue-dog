"""Build one traceable H1 candidate for screening, CAD and the full Rust controller loop."""

import hashlib
import json
import time
from pathlib import Path

from . import sailing_loop as loop, sailing_navigation as navigation
from .geometry import science_hull as hull, hull_cad, hull_drawing, chassis
from .evidence.records import source_hashes, validate
from .model.runtime import analysis_values, ROOT


def digest(path):
    """Hash an exact output file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tick_config(p, r, key):
    """Bind the vessel to the existing river experiment's environment and controller.

    Keep synthetic drag, added mass, damping, wind and control coefficients.
    Do not import NR-01 mass, rig, team eligibility, sailing reserve or power kit.
    """
    if not r["screened"]:
        raise ValueError("H1 installation has a negative margin")
    template = analysis_values(loop.CONFIG)
    return (
        template
        | {
            k: p[k]
            for k in (
                "length",
                "beam",
                "span",
                "sail",
                "aspect",
                "mast",
                "arm",
                "rudder",
                "rudderSpan",
            )
        }
        | dict(
            identity="SC-01-H1",
            team=False,
            deck=r["freeboardM"],
            depth=r["draftM"] - p["span"],
            keel=r["keelM2"],
            keelX=r["keelXM"],
            mass=r["massKg"],
            cg=r["cgM"],
            inertiaRadii=r["inertiaRadiiM"],
            waterplane=r["waterplaneM2"] / (p["length"] * p["beam"]),
            rho=p["waterDensity"],
            initial=p["usableWh"],
            reserve=p["reserveWh"],
            load=p["averageW"],
            hold=p["averageW"],
            loft=dict(
                bands=r["bands"], strips=r["strips"], keelZ=r["keelZM"], fingerprint=key
            ),
        )
    )


def ticks(args, p, r, key, out):
    """Run the native MEMS navigation stack in synthetic weather with mean sail demand."""
    config = tick_config(p, r, key)
    water = loop.spectrum()
    sensors = navigation.navigation_inputs()
    jobs = []
    if not 0 <= args.seed <= 2**32 - 1 or args.step_ms > round(
        config["plantStep"] * 1000
    ):
        raise ValueError("Unsupported seed or time step")
    for name in args.ticks:
        scenario = loop.scenario(name, config)
        scenario["jonswap"] = loop.sea_state(water)
        jobs.append(
            dict(
                scenario=scenario,
                seed=args.seed,
                policy="line",
                step_ms=args.step_ms,
                bins=water["frequencies"],
                lift=1.0,
                drag=1.0,
                trace=True,
                **sensors,
            )
        )
    batch = dict(schema=1, workers=1, config=config, jobs=jobs)
    loop.write(out / "batch.json", batch)
    binary = loop.build()
    rows = loop.execute(binary, batch)
    loop.write(out / "results.json", rows)
    return dict(
        configuration=[loop.CONFIG, loop.SPECTRUM, navigation.MEMS],
        compiler=loop.invoke("rustc", "-Vv").decode(),
        executable=digest(loop.CRATE / binary),
        terminal=[row["metrics"]["terminal"] for row in rows],
    )


def candidate(index):
    """Return the live installation and the fingerprint used by every H1 tick job."""
    base, native = hull.baseline()
    p = hull.variant(base, index)
    data = dict(
        chassis=chassis.inputs(),
        configuration="SC-01-H1",
        index=index,
        inputs=p,
        native=native,
        geometry=hull.evaluate(p),
    )
    key = hashlib.sha256(
        json.dumps(data, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    return base, dict(**data, fingerprint=key)


def run(args):
    """Export a new directory, refusing to mix candidates or reuse previous outputs."""
    out = (
        Path(args.output)
        if args.output
        else ROOT / "build/analysis/SC-01" / time.strftime("H1-%Y%m%d-%H%M%S")
    )
    drivers = [
        Path(__file__),
        Path(hull.__file__),
        Path(hull_cad.__file__),
        Path(chassis.__file__),
        Path(hull_drawing.__file__),
        Path(__file__).with_name("science.py"),
        Path(__file__).with_name("cli.py"),
    ]
    if args.ticks:
        drivers.extend(
            [
                Path(loop.__file__),
                Path(navigation.__file__),
                *sorted((loop.CRATE / "src").rglob("*.rs")),
                *(
                    loop.CRATE / f
                    for f in ("Cargo.lock", "Cargo.toml", ".cargo/config.toml")
                ),
            ]
        )
    hashes = source_hashes(drivers)
    base, data = candidate(args.index)
    p, r, c = data["inputs"], data["geometry"], data["chassis"]
    key, native = data["fingerprint"], data["native"]
    out.mkdir(parents=True, exist_ok=False)
    loop.write(out / "candidate.json", data)
    provenance = dict(fingerprint=key, sources=hashes, runtime=native["runtime"])
    hull_drawing.draw(out, p, r)
    if args.grid:
        grid = list(hull.grid(base))
        loop.write(out / "grid.json", grid)
        print(
            "Nonnegative screens", sum(row["screened"] for row in grid), "/", len(grid)
        )
    if args.chassis:
        report = chassis.build(p, c, r, out)
        provenance["chassis"] = {
            k: report[k]
            for k in (
                "version",
                "checkedBodies",
                "collisions",
                "modeledKg",
                "unmodeledAllowanceKg",
                "floodScreen",
            )
        }
        print("C1 printed and bearing parts kg", report["usedKg"])
    if args.cad:
        provenance["cad"] = hull_cad.build(p, out, r)
    if args.ticks:
        provenance["ticks"] = ticks(args, p, r, key, out)
        print("Tick outcomes", provenance["ticks"]["terminal"])
    validate(hashes)
    provenance["artifacts"] = {
        path.name: digest(path) for path in out.iterdir() if path.is_file()
    }
    loop.write(out / "provenance.json", provenance)
    print(out.resolve(), key)
    print("kg, draft m, screen margins", r["massKg"], r["draftM"], r["margins"])
