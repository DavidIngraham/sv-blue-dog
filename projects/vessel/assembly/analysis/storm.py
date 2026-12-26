"""SC-01 rough-water stress and recovery experiment, never a mission release.

Inputs come from the pinned SC-01 model and unchanged installed calibration.
One group is an ordered set of runs with the same forcing seeds. Retain all
stops, including incomplete exposure and motion trips after an earlier fault.
"""

from hashlib import sha256
from pathlib import Path
from math import degrees
import json

from sysml_python import execution_session
from . import sea_trial, integrated as sim, geographic, prototype, storm_cad

OUT = "storm"
BINARY = "../../build/analysis/storm-target/release/river"
FIELDS = """straightM centerXM toeM shellGapM foamDensity mountKg normalCd axialCd airCd invertedDeg""".split()
STATIONS = """referenceSpanM reefSpanM radiusNarrowM radiusSmallM radiusMediumM radiusLargeM inboardM spacingM padLengthM padHeightM exposureS extendedS""".split()
CASES = ["Hatchery sets", *geographic.gorge.STRESS]
CONFIRMATION = list(range(4201, 4209))
TRAINING = list(range(4101, 4105))


def configuration(model):
    """Read storm trials directly from the scoped science manifest."""
    return {
        k: model.eval("BlueDogScienceHull::stormTrial." + k) for k in FIELDS + STATIONS
    }


def trial(values, radius):
    """Translate one model-bound shoulder size into paired native inputs."""
    return {k: values[k] for k in FIELDS} | dict(
        radiusM=values[radius] if radius else 0.0,
        verticalM=values[radius] if radius else 0.0,
        retained=[1.0, 1.0],
        incident=1.0,
    )


def fit(model):
    """Bind production datum, provisional capsule and selected span."""
    p = configuration(model)
    keys = "spanM sailM2 deployedBeamM acousticHeightM radiusM verticalM".split()
    selected = {k: model.eval("BlueDogScienceHull::stormCandidate." + k) for k in keys}
    return p | {k: selected[k] for k in ("radiusM", "verticalM")}, selected


@execution_session()
def export():
    """Regenerate and reopen the distinct storm trial using the pinned model."""
    model = sim.science.science_model()
    params, c = fit(model)
    prototype.build(output=prototype.OUT / OUT, span_m=c["spanM"], shoulders=params)
    browser(model)


def browser_sources():
    """Return authoritative generator and exchange inputs for packaged replay."""
    return [
        Path(__file__).resolve(),
        Path(storm_cad.__file__).resolve(),
        Path(prototype.__file__).resolve(),
        prototype.RIGS,
    ]


def browser(model):
    """Verify the reimported CAD and return the movable rig and fixed flotation."""
    params, c = fit(model)
    index, surfaces = prototype.load_case(OUT)
    bounds = index["boundsMm"]
    if (
        params != index["shoulders"]["parameters"]
        or index["runtime"] != sim.science.REVISION
        or abs(index["geometry"]["sail"] - c["sailM2"]) > 1e-9
        or abs((bounds["Wing"][5] - bounds["K1"][5]) * 0.001 - c["spanM"]) > 1e-5
        or abs(
            (bounds["PortFloat"][4] - bounds["StarboardFloat"][1]) * 0.001
            - c["deployedBeamM"]
        )
        > 1e-5
        or abs((surfaces["face"] + 14.5) * 0.001 - c["acousticHeightM"]) > 1e-8
        or max(bounds[k][5] for k in storm_cad.NAMES) >= bounds["PV2"][2]
        or min(bounds["PortFloat"][1], -bounds["StarboardFloat"][4]) <= bounds["K1"][4]
    ):
        raise ValueError("Storm fit and science model disagree")
    t = trial(params, "radiusM") | dict(verticalM=c["verticalM"])
    keys = ["Wing", "W1G", "Spar", *storm_cad.NAMES]
    return dict(
        spanM=c["spanM"],
        trial=t,
        rig=dict(
            face=surfaces["face"],
            roots={k: surfaces["roots"][k] for k in keys},
            fixed=list(storm_cad.NAMES),
        ),
    )


@execution_session()
def setup(workers=8):
    """Generate fresh, fully bound jobs before selecting any hardware variant."""
    q, spec, maps = sea_trial.inputs()
    params = configuration(sim.science.science_model())
    courses = {
        k: sea_trial.course(q, maps, k)
        for k in [*CASES, "Gorge breeze", "upwind", "clear", "weeds", "restart"]
    }
    return dict(
        base=courses, values=params, spec=spec, batch=q[1] | dict(workers=workers)
    )


def job(
    data,
    course,
    seed,
    *,
    radius="",
    flat=False,
    reef=False,
    old=False,
    start="Established",
    passive=False,
    flood=0.0,
    side=1.0,
    fine=False,
    step=10,
    duration=None,
    loss=False,
    incident=1.0,
    foam=1.0,
    drag=1.0,
    sealed=None,
):
    """Create one single-leg exposure. A passive launch has neither supply nor pump."""
    p = data["values"]
    j = sea_trial.arm(data["base"][course], data["spec"], "full", "selective", seed)
    span = p["reefSpanM" if reef else "referenceSpanM"]
    j = sea_trial.trade.apply(j, ("trial", dict(spanM=span), "longer"))
    j["sea"].update(start=start, fine=fine)
    j["step_ms"] = step
    if duration is not None or course in CASES:
        j["scenario"]["seconds"] = int(duration or p["exposureS"])
    if passive:
        volume = j["ingress"]["main"]
        j["ingress"].update(
            unpowered=True,
            initial_m3=flood
            * volume["length"]
            * volume["width"]
            * (volume["roof"] - volume["floor"]),
        )
        j["scenario"]["launch_speed"] = 0.0
    if sealed is not None:
        j["sea"]["sealedFraction"] = sealed
    if not old:
        storm = trial(p, radius)
        if flat:
            storm["verticalM"] = p["radiusSmallM"]
        if loss:
            storm["retained"][0] = 0.0
        storm.update(
            invertedDeg=side * p["invertedDeg"],
            incident=incident,
            foamDensity=foam * p["foamDensity"],
            normalCd=p["normalCd"] * drag,
            axialCd=p["axialCd"] * drag,
        )
        j["sea"]["storm"] = storm
    return j


def row(result):
    """Preserve original faults and exposure duration alongside physical outcomes."""
    m = result["metrics"]
    r = sea_trial.row(result)
    d = m["domain"]
    s = d.get("storm", {})
    return dict(
        seed=r["seed"],
        terminal=r["terminal"],
        fault=r["fault"],
        seconds=r["seconds"],
        tilt=r["peak"],
        knock=r["knock"],
        invert=r["invert"],
        recovery=r["recovery"],
        hazard=r["hazard"],
        collision=r["collision"],
        exclusion=r["exclusion"],
        stop=r["stop"],
        peakSpeed=d["peak_speed"],
        maxRate=d["max_rate"],
        unsupportedMs=r["outside"],
        submergedMs=m["sea"]["submerged_ms"],
        stall=r["wing"]["reason"] == "stall",
        valid=r["valid"],
        wh=r["wh"],
        solarWh=r["solarWh"],
        driveWh=r["driveWh"],
        progress=r["progress"],
        reserve=r["reserve"],
        waterKg=m["ingress"]["water_kg"],
        pumpWh=m["integrated"]["pump_wh"],
        motionTicks=m["helm"]["grants"],
        endTilt=degrees(s["final_tilt_rad"]) if s else None,
        **s,
    )


def evaluate(data, course, options, seeds, binary=BINARY):
    """Execute an ordered native batch and reconcile jobs, seed order and pack."""
    jobs = [
        job(data, course, seed, **opt) for opt in options.values() for seed in seeds
    ]
    results = sim.loop.execute(binary, data["batch"] | dict(jobs=jobs))
    if len(results) != len(jobs):
        raise ValueError("Missing native results")
    groups = {}
    for i, key in enumerate(options):
        rows = [row(x) for x in results[i * len(seeds) : (i + 1) * len(seeds)]]
        if [r["seed"] for r in rows] != list(seeds):
            raise ValueError("Mismatched seed order")
        groups[key] = rows
        print(
            course,
            key,
            "knock",
            sum(r["knock"] is not None for r in rows),
            "peak",
            round(max(r["tilt"] for r in rows), 1),
            "end",
            [round(r["endTilt"] or 0) for r in rows],
            "stop",
            sum(r["stop"] is not None for r in rows),
            "abort",
            sum(r["fault"] != "None" for r in rows),
            flush=True,
        )
    return groups


def screen_options():
    """Cross constant-chord rig length with three additional reserve volumes."""
    return (
        {"reference": dict(old=True)}
        | {
            str(wing) + "-" + label: dict(reef=wing == 720, radius=key, flat=True)
            for wing in [960, 720]
            for label, key in (("flat", "radiusLargeM"), ("narrow", "radiusNarrowM"))
        }
        | {
            str(wing) + "-" + size: dict(reef=wing == 720, radius=radius)
            for wing in [960, 720]
            for size, radius in [
                ("bare", ""),
                ("small", "radiusSmallM"),
                ("medium", "radiusMediumM"),
                ("large", "radiusLargeM"),
            ]
        }
    )


def screen(path):
    """Run matched screening with archived conventional forcing and fresh model."""
    path.mkdir(exist_ok=False, parents=True)
    data = setup()
    sim.loop.write(path / "setup.json", data)
    for k in [
        "Hatchery classic",
        "Hatchery extreme",
        "Hatchery sets",
        "Hatchery marginal",
    ]:
        sim.loop.write(
            path / (k + ".json"), evaluate(data, k, screen_options(), TRAINING)
        )


def build_native(path):
    """Compile once and record the actual Cargo dependency set and native hash."""
    from shlex import split
    from tools.boat_analysis.evidence.records import digest

    crate = sim.loop.CRATE
    binary = (crate / BINARY).resolve()
    files = [
        crate / "Cargo.toml",
        crate / "Cargo.lock",
        *sorted((crate / "src").rglob("*.rs")),
    ]
    # Avoid mixing a rolling source checkout and a parallel long-running
    # comparison. Preserve this run's exact native inputs under its work root.
    snapshot = path.resolve() / "source"
    snapshot.mkdir(parents=True)
    hashes = {}
    for f in files:
        k = f.relative_to(sim.ROOT).as_posix()
        target = snapshot / k
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(f.read_bytes())
        hashes[k] = digest(target)
    sim.validate(hashes)
    manifest_path = snapshot / "projects/simulation/Cargo.toml"
    # Like the source crate, the snapshot is outside the workspace.
    with manifest_path.open("ab") as stream:
        stream.write(b"\n[workspace]\n")
    manifest = "../../.." + manifest_path.relative_to(sim.ROOT).as_posix()
    sim.loop.invoke(
        "cargo",
        "build",
        "--release",
        "--locked",
        "--bin",
        "river",
        "--manifest-path",
        manifest,
        "--target-dir",
        "../../build/analysis/storm-target",
    )
    dep = binary.with_suffix(".d").read_text().split(": ", 1)[1].splitlines()[0]
    sources = {
        "projects/simulation/" + f.split("/projects/simulation/", 1)[1] for f in split(dep)
    }
    sources.update({"projects/simulation/Cargo.toml", "projects/simulation/Cargo.lock"})
    recorded = {k: hashes[k] for k in sorted(sources)}
    result = dict(
        binary=sha256(binary.read_bytes()).hexdigest(),
        sources=recorded,
        standaloneManifest=digest(manifest_path),
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
    )
    sim.loop.write(path / "native.json", result)
    print("Frozen native binary", result["binary"], len(recorded), "sources")


if __name__ == "__main__":
    import sys

    screen(Path(sys.argv[1]))
