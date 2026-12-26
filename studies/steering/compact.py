"""Couple compact H1 hydrostatics, simulated drive duty and PV2 service windows.

Run with uv run python -m studies.steering.compact [prepare|solar|score].
Files under build/analysis/codesign are screening data, never operational fits.
"""

import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
from scipy.interpolate import PchipInterpolator
from sysml_python import execution_session
from projects.vessel.assembly.analysis import endurance as e, righting, sea_geometry
from tools.boat_analysis.geometry import science_hull as h, chassis
from tools.boat_analysis.hull_study import tick_config

OUT = Path("build/analysis/codesign/loft")
FLEET = (
    Path(sys.argv[2])
    if __name__ == "__main__" and len(sys.argv) > 2
    else OUT.parent / "publication/fleet"
)


def digest(data):
    """Hash a canonical, finite JSON configuration."""
    return sha256(
        json.dumps(data, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def save(name, data):
    """Write a transient study product, failing on nonfinite results."""
    (OUT / name).write_text(
        json.dumps(data, allow_nan=False, indent=2), encoding="utf8"
    )


def skin(p, r):
    """Return kg, first moments and diagonal inertias about construction origin."""
    st = np.array(r["stationsM"])
    xyz, a = h.skin(PchipInterpolator(st[:, 0], st[:, 1:]), 8)
    xyz = np.vstack((xyz, [-p["arm"], 0, p["driveZ"]]))
    masses = np.r_[a * p["skinKgM2"], p["steeringKg"]]
    return (
        masses.sum(),
        masses @ xyz,
        masses @ (np.sum(xyz**2, axis=1)[:, None] - xyz**2),
    )


def displacement(p, r, fit, step=0.003):
    """Voxelize intact loft, symmetrically grouping port and starboard for Sea.hull.

    Use the same grouping algorithm as the CAD control with ten longitudinal
    and six transverse bins. No buoyancy credit for steering hardware.
    """
    st = np.array(r["stationsM"])
    lines = PchipInterpolator(st[:, 0], st[:, 1:])
    x = np.arange(-p["length"] / 2 + step / 2, p["length"] / 2, step)
    y = np.arange(step / 2, p["beam"] / 2, step)
    t, w = h.plan(np.linspace(0, 5, 4097)).T
    chunks = []
    for z in np.arange(st[0, 0] + step / 2, st[-1, 0], step):
        a, b, width = lines(z)
        half = np.interp(x, a + (b - a) * t, w * width / 2, left=0, right=0)
        i, j = np.nonzero(y[None, :] < half[:, None])
        chunks.append(np.column_stack((x[i], y[j], np.full(len(i), z))))
    # Translate the bin origin only, then return to construction coordinates.
    offset = np.array([p["length"] / 2 - 0.66, -0.19, 0.0])
    cells = sea_geometry.group(
        np.concatenate(chunks) + offset, step, [p["length"] / 10, p["beam"] / 6, 0.045]
    )
    cells[:, :3] -= offset
    cells = np.vstack((cells, cells * [1, -1, 1, 1, 1, 1, 1]))
    a = np.deg2rad(fit["pitchDeg"])
    n = np.array([-np.sin(a), 0, np.cos(a)])
    extent = np.linalg.norm(cells[:, 4:] * n, axis=1)
    wet = np.clip(0.5 + (fit["waterlineM"] - cells[:, :3] @ n) / extent, 0, 1)
    volume = cells[:, 3].sum()
    mass = cells[:, 3] @ wet * p["waterDensity"]
    if abs(volume / r["enclosedM3"] - 1) > 0.01 or abs(mass / fit["massKg"] - 1) > 0.02:
        raise ValueError((volume, r["enclosedM3"], mass, fit["massKg"]))
    return cells.round(12).tolist(), float(mass - fit["massKg"])


def equilibrium(p, r, c, load, delta):
    """Transfer the installed ledger by mass moments, solve free trim and small-angle stiffness."""
    mass = load["massKg"]
    cg = np.array(load["cgM"])

    def cross(v):
        return v @ v - v * v

    dm, first, second = delta
    new = mass + dm
    centre = (mass * cg + first) / new
    k2 = (mass * (np.square(load["inertiaRadiiM"]) + cross(cg)) + second) / new - cross(
        centre
    )
    body = righting.Body(
        righting.surfaces(dict(inputs=p, chassis=c, geometry=r), 7)["intact"]
    )
    cases = [
        righting.attitude(body, new / p["waterDensity"], centre, x)
        for x in (0, -2, 2, 20)
    ]
    level, port, star, heel = cases
    fit = load | dict(
        identity="COMPACT-STUDY",
        massKg=new,
        cgM=centre.tolist(),
        inertiaRadiiM=np.sqrt(k2).tolist(),
        waterlineM=level["levelM"],
        pitchDeg=level["pitchDeg"],
    )
    gm = (star["gzM"] - port["gzM"]) / np.deg2rad(4)
    if gm <= 0 or min(k2) <= 0:
        raise ValueError("Unstable or invalid compact fit")
    return fit, gm, heel["gzM"]


def positions(p, c, d, q):
    """Optimize common lane position on the spline then place each mirrored pair outboard."""
    x, y = h.plan(np.linspace(0, 5, 4097)).T

    def widths(cx):
        edges = cx + (np.arange(d.perSide + 1) - d.perSide / 2) * d.sectionLengthM
        widths = np.interp(
            edges, (x - 0.5) * p["length"], y * p["beam"] / 2, left=0, right=0
        )
        return np.minimum(widths[1:], widths[:-1]) - d.sectionWidthM - q.edgeM

    cx = max(
        np.arange(-p["length"] / 2, p["length"] / 2, q.stepM),
        key=lambda x: min(widths(x)),
    )
    inner = c.innerY + np.floor((widths(cx) - c.innerY) / q.stepM) * q.stepM
    return dict(
        centerM=round(float(cx), 6),
        innerM=inner.round(6).tolist(),
        fits=bool(min(inner) >= c.innerY),
        edgeM=float(q.edgeM + min(widths(cx) - c.innerY)),
    )


def prepare(model, cfg):
    """Bind deck, pilot and hull variants to the same live configuration."""
    base, record = h.baseline()
    c = chassis.inputs()
    keys = "maxLengthM armM sweptRadiusM deepSteps beamSteps peakW meanW wingW helmW holdW edgeM stepM"
    q = NS(
        **{k: model.eval("BlueDogGorgeWaves::compactStudy." + k) for k in keys.split()}
    )
    file = FLEET / "sim/cartridge.json"
    cart = json.loads(file.read_bytes())
    pilot = cart["stability"]
    for k, v in pilot.items():
        if v != model.eval("BlueDogGorgeWaves::stabilityTrial." + k):
            raise ValueError(k)
    load = next(iter(cart["jobs"].values()))["sea"]["installed"]
    if load["identity"] != "SC-01-PV2-960" or cart["meta"]["runtime"] != e.REVISION:
        raise ValueError("Different parent or runtime")
    parent = h.evaluate(base)
    old = skin(base, parent)
    _, gm, _ = equilibrium(base, parent, c, load, (0, 0, 0))
    aux = pilot["loadW"] + pilot["auxiliaryW"]
    demand = e.duty(cfg, "scheduled")
    power = {k: vars(q)[k] for k in "peakW meanW wingW helmW holdW".split()} | dict(
        floorW=cfg.budget.enabledFloorW,
        hotelW=cfg.geo.sailingW + aux + cfg.duty.payloadW,
        recoveryWh=demand["protectedWaitWh"] + aux * cfg.screen.assistedPickupHours,
    )
    candidates = []
    for i in range(q.beamSteps + 1):
        p = base | dict(
            length=q.maxLengthM,
            beam=round(base["beam"] + i * base["beamStep"], 6),
            arm=q.armM,
        )
        if p["arm"] + q.sweptRadiusM > p["length"] / 2:
            raise ValueError("Swept length exceeded")
        r = h.evaluate(p)
        delta = [a - b for a, b in zip(skin(p, r), old, strict=True)]
        fit, g, gz = equilibrium(p, r, c, load, delta)
        cells, error = displacement(p, r, fit)
        pv = positions(p, cfg.duty, cfg.cells, q)
        for deep in (False, True):
            span = p["rudderSpan"] + (q.deepSteps * p["spanStep"] if deep else 0)
            shape = p | dict(rudderSpan=span)
            if span > p["span"]:
                raise ValueError("Rudder exceeds keel")
            key = digest([shape, fit, pv, record, cells])
            t = tick_config(shape, r, key)
            patch = {
                k: t[k]
                for k in "length beam arm rudderSpan depth deck keel keelX mass cg inertiaRadii waterplane loft".split()
            }
            name = f"B{round(1000 * p['beam'])}R{round(span * 1000)}"
            candidates.append(
                dict(
                    name=name,
                    cells=cells,
                    massErrorKg=error,
                    config=patch,
                    installed=fit | dict(ledgerSha256=key),
                    deck=pv,
                    gmM=g,
                    gz20M=gz,
                    stiffness=pilot["rollStiffnessNm"]
                    * g
                    * fit["massKg"]
                    / (gm * load["massKg"]),
                    margins=r["margins"],
                )
            )
    files = [
        Path(__file__),
        Path(h.__file__),
        Path(sea_geometry.__file__),
        Path(righting.__file__),
        Path(chassis.__file__),
        Path("tools/boat_analysis/hull_study.py"),
        Path("projects/simulation/src/river/underbody.rs"),
    ]
    sources = e.sources() | {
        str(f.resolve().relative_to(e.ROOT).as_posix()): e.source(f) for f in files
    }
    save(
        "grid.json",
        dict(
            parent=load,
            cartridge=sha256(file.read_bytes()).hexdigest(),
            runtime=e.REVISION,
            sources=sources,
            policy=vars(q),
            power=power,
            auxW=aux,
            candidates=candidates,
        ),
    )


def energy(cfg, grid, solar, name, drive):
    """Charge active drive work during every sortie, retaining normal idle outside it.

    Replace the 1 W allocation inside sailing demand, leave the full hour's
    cost before sunlight and reserve at least the original recovery energy.
    The floor case changes only idle hours without a visit.
    """
    scheduled = e.duty(cfg, "scheduled")
    aux = grid["auxW"]
    shift = drive - cfg.budget.actuatorW
    interval = scheduled["route"]["totalS"] / 3600
    cost = solar["cost"]
    slots = np.arange(len(cost)) % cfg.screen.dutyGapHours == 0
    result = {}
    for key in ["six", "sixHot", "twelve", "hot", "eight", "floor", "aged"]:
        panel = "six" if key in ("floor", "aged") else key
        case = {"floor": "idling", "aged": "aged"}.get(key, "rated")
        series = e.spans(cfg, solar[name + panel], cost, "scheduled", case)
        series["demand"] += aux + slots * shift * interval
        series["capacity"] -= (aux + max(0, shift)) * cfg.screen.assistedPickupHours
        margins, _ = e.first_limit(**series, days=cfg.target.targetDays)
        masks = e.masks(cfg.dates[: len(margins)])
        result[key] = dict(
            netWhDay=float((series["generation"] - cost).mean() * 24),
            loadWhDay=float((series["demand"] - cost).mean() * 24),
            capacityWh=series["capacity"],
            clear=int((margins > 0).sum()),
            starts=len(margins),
            seasons={
                k: [int((margins[m] > 0).sum()), int(m.sum())] for k, m in masks.items()
            },
        )
    return result


def metrics(rows):
    """Pool electrical work by elapsed seconds. Count failures and right-censored runs separately."""
    if not rows or len({(r["site"], r["draw"]) for r in rows}) != len(rows):
        raise ValueError("Missing or repeated site")

    def total(k):
        return sum(r[k] for r in rows)

    if any(r["trip"] for r in rows):
        raise ValueError("Electrical trip, reject study")
    return dict(
        n=len(rows),
        finish=sum(r["terminal"] == "finish" for r in rows),
        stops={
            k: sum(r["terminal"] == k for r in rows)
            for k in sorted({r["terminal"] for r in rows})
        },
        eastM=total("east"),
        seconds=total("ms") / 1000,
        driveW=3600000 * total("driveWh") / total("ms"),
        samplePeakW=max(r["peakDriveW"] for r in rows),
        rmsDeg=round(float(np.mean([r["rms"] for r in rows])), 3),
        peakDeg=max(r["peak"] for r in rows),
        clips=total("clips"),
        active=total("active"),
        over=total("over"),
        minWet=min(r["minWet"] for r in rows),
    )


def score(cfg, grid):
    """Cross-check pairing, compute observed duty and retain non-dominated feasible alternatives."""
    solar = np.load(OUT / "solar.npz")
    if solar["grid"] != digest(grid["candidates"]):
        raise ValueError("Wrong geometry for weather")
    cfg.dates = solar["dates"]
    data = []
    sources = {}
    for f in sorted(OUT.glob("grid-*-*.json")):
        doc = json.loads(f.read_bytes())
        if doc["cartridge"] != grid["cartridge"] or doc["runtime"] != grid["runtime"]:
            raise ValueError(f)
        sources[f.name] = {k: doc[k] for k in ("driver", "solver", "engine")} | dict(
            sha256=e.source(f)
        )
        data.extend(doc["rows"])
    # A site needs both pilots, the same weather and exactly one realization.
    pairs = {}
    for r in data:
        key = (r["site"], r["draw"])
        stamp = digest([r[k] for k in ["seed", "wind", "local", "swell"]])
        if pairs.setdefault(key, stamp) != stamp:
            raise ValueError("Different weather in matched comparison")
    if len({(v["solver"], v["engine"], v["driver"]) for v in sources.values()}) != 1:
        raise ValueError("Mixed simulation binaries")
    draws = sorted({r["draw"] for r in data})
    if not draws or len(data) != len(grid["candidates"]) * len(draws) * 12:
        raise ValueError("Incomplete paired study")
    groups = {}
    for draw in [*draws, "combined"]:
        table = []
        for candidate in grid["candidates"]:
            name = candidate["name"]
            rows = [
                r
                for r in data
                if r["setup"]["name"] == name
                and (draw == "combined" or r["draw"] == draw)
            ]
            expected = 6 * (len(draws) if draw == "combined" else 1)
            if (
                len(rows) != 2 * expected
                or len({(r["site"], r["draw"]) for r in rows}) != expected
            ):
                raise ValueError("Incomplete matched draw")
            for enabled in [False, True]:
                selected = [r for r in rows if r["setup"]["constrained"] == enabled]
                m = metrics(selected)
                if m["n"] != expected:
                    raise ValueError("Unpaired modes")
                item = dict(
                    name=name,
                    budget=enabled,
                    massKg=candidate["installed"]["massKg"],
                    **m,
                )
                if candidate["deck"]["fits"]:
                    item["power"] = energy(
                        cfg, grid, solar, name.split("R")[0], m["driveW"]
                    )
                table.append(item)
        pool = [r for r in table if "power" in r and r["budget"]]

        def objectives(r):
            return np.array(
                [
                    r["finish"],
                    r["eastM"],
                    -r["rmsDeg"],
                    r["power"]["six"]["clear"],
                    -r["massKg"],
                ]
            )

        for row in pool:
            a = objectives(row)
            row["front"] = not any(
                np.all(objectives(b) >= a) and np.any(objectives(b) > a) for b in pool
            )
            row["target"] = (
                row["power"]["six"]["clear"] * 100
                >= cfg.target.deploymentPercent * row["power"]["six"]["starts"]
            )
        groups[draw] = table
    save(
        "score.json",
        dict(
            groups=groups,
            grid=digest(grid),
            solar=sha256((OUT / "solar.npz").read_bytes()).hexdigest(),
            inputs=sources,
            script=e.source(Path(__file__)),
            target=vars(cfg.target),
            schedule=e.duty(cfg, "scheduled"),
        ),
    )


def solar(cfg, grid, resolution=2):
    """Trace equal-tack hourly shadows and compare twelve inputs, eight and six paired strings."""
    dates, w = e.solar.weather()
    c, d = cfg.duty, cfg.cells
    fit = e.deck.layout(d, True)
    one = NS(**(vars(d) | dict(perSide=1)))
    result = {
        "cost": np.where(w.direct + w.diffuse > 0, c.awakeW + c.channelW, c.sleepW)
    }
    for row in grid["candidates"][::2]:
        deck = row["deck"]
        if not deck["fits"]:
            continue
        name = row.get("panelKey", row["name"].split("R")[0])
        p = cfg.boat | dict(
            length=row["config"]["length"],
            beam=row["config"]["beam"],
            sail=row.get("area", cfg.wing.sailM2),
            aspect=row.get("aspect", cfg.wing.aspect),
            mast=row["config"].get("mast", cfg.boat["mast"]),
        )
        centers = (
            deck["centerM"]
            + (np.arange(d.perSide) - (d.perSide - 1) / 2) * d.sectionLengthM
        )
        panels = [
            NS(
                **(
                    vars(c)
                    | dict(
                        deckLength=d.sectionLengthM,
                        deckCenterX=x,
                        innerY=y,
                        faceWidth=0,
                        faceSpan=0,
                    )
                )
            )
            for x, y in zip(centers, deck["innerM"], strict=True)
        ]
        if (
            min(e.solar.geometry(p, panel)["edgeM"] for panel in panels)
            < grid["policy"]["edgeM"] - 1e-9
        ):
            raise ValueError("Panel overhang")
        for tack in [-1, 1]:
            light = np.concatenate(
                [
                    e.deck.irradiance(p, panel, one, w, fit, tack, resolution)
                    for panel in panels
                ],
                axis=2,
            )
            for k, links, v in [
                ("twelve", 1, 1),
                ("hot", 1, d.hotFraction),
                ("six", 2, 1),
                ("sixHot", 2, d.hotFraction),
                ("eight", 1, 1),
            ]:
                if k == "eight":
                    light[:, :, [0, -1]] = 0
                key = name + k
                result[key] = (
                    result.get(key, 0)
                    + e.deck.power(light, d, fit, links, v)
                    * c.derating
                    * c.conversion
                    / 2
                )
        print(name, flush=True)
    np.savez_compressed(
        OUT / "solar.npz", **result, dates=dates, grid=digest(grid["candidates"])
    )


def main():
    """Run one stage with the pinned model and weather archive."""
    OUT.mkdir(exist_ok=True, parents=True)
    with execution_session():
        model = e.science_model()
        cfg = e.inputs(model)
        if sys.argv[1] == "prepare":
            prepare(model, cfg)
            return
        grid = json.loads((OUT / "grid.json").read_bytes())
        if sys.argv[1] == "solar":
            solar(cfg, grid)
        elif sys.argv[1] == "score":
            score(cfg, grid)
        else:
            raise ValueError("Unknown compact stage")


if __name__ == "__main__":
    main()
