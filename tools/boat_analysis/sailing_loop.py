"""Run the Rust sailing loop against live NR-01 model bindings.

The adapter owns configuration, artifact identity and study design. The Rust
executable advances virtual time and controls the craft without Python callbacks.
"""

import argparse
import base64
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
CRATE = ROOT / "projects/sailing"
WORK = ROOT / "build/analysis/sailing-loop"
SCENARIOS = (
    "straight",
    "beat",
    "rough",
    "crossing",
    "stuck",
    "dropout",
    "combined",
    "reserve",
    "blind",
    "traffic_loss",
    "jibe",
    "rest",
    "step",
    "opposed",
)
CONFIG = "BlueDogSailingLoop::Inputs"
SPECTRUM = "BlueDogSailingLoop::Spectrum"
MASS = "BlueDogAnalysisConfigurationMass::NR01"
POWER = "BlueDogUpwind::Power"
UPWIND_WING = ROOT / "projects/sailing/analysis/predictive-selection.json"


def arguments(parser):
    """Expose a single trace, paired batch, or a saved batch replay."""
    parser.add_argument(
        "scenario",
        choices=(*SCENARIOS, "batch", "refine", "optimize", "airfoil", "codesign"),
        nargs="?",
        default="straight",
    )
    parser.add_argument("--seed", type=int, default=6521)
    parser.add_argument(
        "--wing", type=Path, help="frozen coupled wing selection for a new trial"
    )
    parser.add_argument(
        "--panels", type=Path, help="recheck and reuse an existing codesign polars.json"
    )
    parser.add_argument(
        "--camber",
        type=float,
        help="CAD wing camber multiplier from SectionTrial (0.5 to 1.5 in 0.1 steps)",
    )
    parser.add_argument(
        "--section-stress",
        action="store_true",
        help="use the adverse aerodynamic policy with --camber",
    )
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument(
        "--policy",
        choices=("line", "ensemble", "upwind", "predictive", "economy"),
        default="line",
    )
    parser.add_argument(
        "--drive-rate",
        type=float,
        help="Loaded wing shaft speed limit in rad/s for a v2 installation",
    )
    parser.add_argument(
        "--solar",
        action="store_true",
        help="Include experimental deck strips, wiring demand and direct beam shadows",
    )
    parser.add_argument(
        "--sun-azimuth", type=float, help="Bearing clockwise from north, degrees"
    )
    parser.add_argument("--sun-elevation", type=float, help="Degrees above horizon")
    parser.add_argument(
        "--irradiance", type=float, help="Direct normal irradiance in W/m²"
    )
    parser.add_argument("--step-ms", type=int, choices=(5, 10, 20), default=20)
    parser.add_argument(
        "--browser",
        action="store_true",
        help="build an offline live WebAssembly sailing laboratory",
    )
    parser.add_argument(
        "--swell", action="store_true", help="superimpose an independent JONSWAP swell"
    )
    parser.add_argument(
        "--legacy-waves",
        action="store_true",
        help="reproduce the archived four-frequency study",
    )
    parser.add_argument("--gamma", type=float, help="wind-sea peak enhancement (1..7)")
    parser.add_argument(
        "--bins",
        type=int,
        choices=(16, 32, 64),
        help="intrinsic frequency bins per system",
    )
    parser.add_argument(
        "--replay",
        action="store_true",
        help="bundle interactive offline HTML for a single run",
    )
    parser.add_argument(
        "--repeat",
        type=Path,
        help="reuse saved batch.json jobs with matching live inputs",
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--allocation-study",
        action="store_true",
        help="allow conditional layout search on allocated equipment",
    )
    parser.add_argument(
        "--rig", type=Path, help="use an optimize selection.json bound to NR-01"
    )
    parser.add_argument(
        "--job-index",
        type=int,
        help="zero-based saved batch row for --repeat --browser",
    )
    parser.add_argument(
        "--held-out",
        action="store_true",
        help="shift weather and fault schedule, use disjoint seed range",
    )
    parser.add_argument(
        "--bracket",
        action="store_true",
        help="pair nominal with weaker lift and higher drag",
    )
    parser.add_argument(
        "--scenario-file",
        type=Path,
        help="replace the single synthetic scenario with a v1 JSON object",
    )


def scenario(name, c, held=False):
    """Declare synthetic ENU conditions. The study route is eastbound."""
    beat = name in ("beat", "stuck", "combined", "opposed")
    rough = name == "rough"
    crossing = name in ("crossing", "blind")
    wind = [-5.5, 0.0, 0.0] if beat else [0.0, -4.6, 0.0]
    if name == "jibe":
        wind = [4.5, -1.0, 0.0]
    if held:
        wind = [wind[0] + 0.35, wind[1] * 1.12 + 0.45, 0.0]
    actor = None
    if crossing:
        actor = dict(
            start=[21.0, -19.0 if not held else -17.0, 0.0],
            velocity=[0.0, 1.0, 0.0],
            radius=1.4,
            **{"class": "Boat"},
        )
    fault = {
        "stuck": "Stuck",
        "dropout": "Dropout",
        "combined": "Combined",
        "reserve": "Reserve",
        "traffic_loss": "ScanLoss",
    }.get(name, "None")
    return dict(
        name=name,
        seconds=360 if beat else 150,
        end=55.0,
        bank=90.0,
        permit=80.0,
        margin=2.0,
        heading=1.04
        if beat
        else (-0.92 if name == "jibe" else (0.27 if name == "step" else 0.0)),
        launch_speed=0.0 if name == "rest" else 0.85,
        launch_trim=-0.7 if beat else (0.0 if name == "rest" else 1.15),
        wind=wind,
        current=[
            0.25 if name == "opposed" else (-0.10 if beat else -0.16),
            0.07 if held else 0.0,
            0.0,
        ],
        gust=(0.42 if rough else (0.0 if name == "step" else 0.10))
        + (0.06 if held else 0.0),
        hs=(0.23 if rough else 0.0) + (0.045 if held else 0.0),
        period=2.4 if held else 2.8,
        direction=1.4 if held else 0.82,
        actor=actor,
        fault=fault,
        onset=12.0 if held else 7.0,
        visibility=0.0 if name == "blind" else c["visibility"],
        false_alarm=0.0 if name == "blind" else c["falseAlarm"],
        latency=c["latencyMs"],
        range=c["rangeM"],
        noise=1.0,
    )


def spectrum():
    """Resolve the provisional spectral grid and optional swell from SysML."""
    from .model.runtime import analysis_values

    return analysis_values(SPECTRUM)


def sea_state(w, swell=False, gamma=None):
    """Build the additive v1 JONSWAP extension. Missing on archived legacy jobs."""
    return dict(
        lower=w["lowerRatio"],
        upper=w["upperRatio"],
        directions=w["directions"],
        exponent=w["exponent"],
        gamma=w["gamma"] if gamma is None else gamma,
        swell=dict(
            hs=w["swellHeight"],
            period=w["swellPeriod"],
            direction=w["swellDirection"],
            gamma=w["gamma"],
            exponent=w["exponent"],
        )
        if swell
        else None,
    )


def power_budget(args):
    """Resolve bus assumptions from native SysML. Solar is a separate sensitivity."""
    from .model.runtime import analysis_values

    power = analysis_values(POWER) | dict(version=1, solar=args.solar)
    for key, value, lo, hi in (
        ("sunAzimuth", args.sun_azimuth, 0, 360),
        ("sunElevation", args.sun_elevation, -90, 90),
        ("irradiance", args.irradiance, 0, 1500),
    ):
        if value is not None:
            if not args.solar or not lo <= value <= hi:
                raise ValueError(f"Use --solar and set {key} in [{lo},{hi}]")
            power[key] = value
    return power


def check_options(args):
    """Protect saved jobs and distinct study protocols against ignored overrides."""
    changes = (
        args.solar
        or args.policy in ("upwind", "predictive", "economy")
        or any(
            x is not None
            for x in (
                args.drive_rate,
                args.sun_azimuth,
                args.sun_elevation,
                args.irradiance,
            )
        )
    )
    if changes and (
        args.repeat
        or args.legacy_waves
        or args.scenario in ("codesign", "optimize", "airfoil")
    ):
        raise ValueError("Use a new JONSWAP voyage for power and upwind settings")
    if args.policy in ("upwind", "predictive", "economy") and not args.wing:
        args.wing = UPWIND_WING
    if args.drive_rate is not None and not args.wing:
        raise ValueError("Choose a wing installation for --drive-rate")


def jobs(args, c, water=None):
    """Cross models with weather seeds, never sample calibration as weather."""
    from .optimization import rig, section

    check_options(args)
    if args.section_stress and args.camber is None and not args.wing:
        raise ValueError("Choose --camber with --section-stress")
    if args.camber is not None and (args.repeat or args.legacy_waves):
        raise ValueError("Saved and archived jobs preserve their wing")

    if args.rig and (args.repeat or args.legacy_waves):
        raise ValueError("Saved and archived jobs preserve their rig")
    single = args.scenario not in ("batch", "refine")
    if args.browser and (not single or args.replay):
        raise ValueError("Use --browser with one starting scenario")
    if args.job_index is not None and not (args.repeat and args.browser):
        raise ValueError("Select a row with --browser --repeat")
    if args.repeat and (args.bins or args.scenario_file):
        raise ValueError("Repeats preserve the saved job and grid")
    if args.gamma is not None and not 1 <= args.gamma <= 7:
        raise ValueError("Expected gamma in [1, 7]")
    if args.legacy_waves and (
        args.browser or args.swell or args.gamma is not None or args.bins
    ):
        raise ValueError(
            "Legacy waves require the archived fixed grid and native runner"
        )
    if (args.repeat or args.scenario_file) and (
        args.swell or args.gamma is not None or args.legacy_waves
    ):
        raise ValueError(
            "Set JONSWAP in the saved input, or select a built-in scenario"
        )
    if args.repeat:
        batch = json.loads(args.repeat.read_text())
        if batch["config"] != c or batch["schema"] != 1:
            raise ValueError("Saved configuration differs from the current model")
        if args.browser:
            index = args.job_index
            if index is None and len(batch["jobs"]) == 1:
                index = 0
            if index is None or not 0 <= index < len(batch["jobs"]):
                raise ValueError("Choose a valid --job-index from the saved batch")
            job = batch["jobs"][index]
            if not job["scenario"].get("jonswap") or not 0 <= job["seed"] < 2**53:
                raise ValueError(
                    "Browser jobs need JONSWAP inputs and an exact JavaScript integer seed"
                )
            return [job | dict(trace=True)]
        return batch["jobs"]
    if not single and (args.replay or args.scenario_file):
        raise ValueError("Select one scenario for replay or custom inputs")
    if not 1 <= args.count <= 1000 or single and args.count != 1:
        raise ValueError("Use batch for multiple seeds (1..1000)")
    if single and args.bracket:
        raise ValueError("Use batch for parameter brackets")
    if not 0 <= args.seed <= 2**32 - 1001 or args.step_ms > round(
        1000 * c["plantStep"]
    ):
        raise ValueError("Unsupported seed or plant step")
    w = water or spectrum()
    layout = {} if args.legacy_waves else dict(rig=rig.resolve(c, args.rig))
    if args.wing:
        from .optimization.wing import voyage_layout

        layout = voyage_layout(args.wing, c, args.section_stress)
        if args.drive_rate is not None:
            if not 0 < args.drive_rate <= c["sailRate"]:
                raise ValueError("Loaded shaft rate outside modeled bounds")
            layout["section"]["installation"]["rate"] = args.drive_rate
    if not args.legacy_waves:
        layout["power"] = power_budget(args)
    if args.camber is not None:
        choices = {p["scale"]: p for p in section.profiles(c, args.section_stress)}
        if args.camber not in choices:
            raise ValueError("Choose a modeled camber multiplier")
        layout["section"] = choices[args.camber]
    cases = (
        (args.scenario,)
        if single
        else (
            ("straight", "step", "beat", "rough", "crossing", "opposed")
            if args.scenario == "refine"
            else SCENARIOS
        )
    )
    cohort = args.seed + (2**32 if args.held_out else 0)
    result = []
    for name in cases:
        s = (
            json.loads(args.scenario_file.read_text())
            if args.scenario_file
            else scenario(name, c, args.held_out)
        )
        if not args.scenario_file and not args.legacy_waves:
            s["jonswap"] = sea_state(w, args.swell, args.gamma)
        if args.browser and not s.get("jonswap"):
            raise ValueError("A live custom scenario needs the jonswap extension")
        for seed in range(cohort, cohort + args.count):
            for lift, drag in (
                [(1.0, 1.0), (0.75, 1.25)] if args.bracket else [(1.0, 1.0)]
            ):
                for step in (
                    (20, 10, 5) if args.scenario == "refine" else (args.step_ms,)
                ):
                    for policy in (
                        (args.policy,)
                        if single or args.policy in ("upwind", "predictive", "economy")
                        else ("line", "ensemble")
                    ):
                        result.append(
                            dict(
                                scenario=s,
                                seed=seed,
                                policy=policy,
                                step_ms=step,
                                bins=(args.bins or w["frequencies"])
                                if "jonswap" in s
                                else 4,
                                lift=lift,
                                drag=drag,
                                trace=single,
                                **layout,
                            )
                        )
    return result


def configuration():
    """Require native applicability, feasibility of mass accounting and named CG order."""
    from .model.runtime import analysis_values

    c = analysis_values(CONFIG)
    mass = analysis_values(MASS)
    if not mass["geometryApplicable"] or mass["totalMassKg"] != mass["properties"][0]:
        raise ValueError("NR-01 geometry or mass identity failed")
    return c | dict(mass=mass["totalMassKg"], cg=mass["properties"][10:13])


def invoke(*command, data=None):
    """Execute one local build/tool using rustup on Linux or Ubuntu WSL."""
    prefix = []
    if os.name == "nt":
        prefix = [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'source ~/.cargo/env && exec "$@"',
            "blue",
        ]
    return subprocess.run(
        [*prefix, *command], cwd=CRATE, input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def build():
    """Build the release runner and return its crate-relative path."""
    invoke("cargo", "build", "--release", "--locked", "--bin", "river")
    return "../../build/analysis/sailing-loop/target/release/river"


def execute(binary, batch):
    """Return ordered diagnostics. Only the timing block uses a wall clock."""
    return json.loads(invoke(binary, data=json.dumps(batch, allow_nan=False).encode()))


def write(path, obj):
    """Write strict portable JSON, keeping step history compact."""
    path.write_text(
        json.dumps(obj, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )


def bundle_html(out, entry, payload, title):
    """Inline the locked browser code and JSON so a local file needs no server."""
    bundle = invoke(
        "./replay/node_modules/.bin/esbuild",
        f"replay/{entry}.jsx",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
    ).decode()
    css = (
        CRATE / ("replay/style.css" if entry == "view" else "replay/live.css")
    ).read_text(encoding="utf-8")

    def logo(path):
        # Embed owner artwork so saved local replays work offline and by subpath.
        svg = (ROOT / "brand" / path).read_bytes()
        return "data:image/svg+xml;base64," + base64.b64encode(svg).decode("ascii")

    data = json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    out.write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<link rel="icon" type="image/svg+xml" href="{logo("blue-dog-small-on-blue.svg")}">'
        f'<meta name="blue-dog-mark" content="{logo("ink/blue-dog-small-white.svg")}">'
        f'<title>SV Blue Dog · {title}</title><style>{css}</style><main id="app"></main>'
        f'<script type="application/json" id="data">{data}</script><script>{bundle}</script>',
        encoding="utf-8",
    )


def wing_pivot():
    """Return the chordwise mast fraction used by the current NR-01 geometry."""
    from .model.runtime import load_model

    fraction = float(
        load_model().eval("BlueDogConfigurationNR01::design.mast_fraction")
    )
    if not 0 < fraction < 1:
        raise ValueError("Invalid chordwise mast fraction")
    return fraction


def wasm():
    """Compile the same river binary with a memory-only step adapter."""
    invoke(
        "cargo",
        "build",
        "--release",
        "--locked",
        "--bin",
        "river",
        "--target",
        "wasm32-unknown-unknown",
    )
    return (WORK / "target/wasm32-unknown-unknown/release/river.wasm").read_bytes()


def browser(out, batch, water, args, identity):
    """Export inputs and code only. The local browser computes the trajectory."""
    from .optimization import rig, section

    binary = wasm()
    job = batch["jobs"][0]
    adjustable = job.get("rig") and not job.get("section", {}).get("installation")
    presets = {
        n: scenario(n, batch["config"], args.held_out)
        | dict(jonswap=sea_state(water, args.swell, args.gamma))
        for n in SCENARIOS
    }
    presets[job["scenario"]["name"]] = job["scenario"]
    digest = hashlib.sha256(binary).hexdigest()
    bundle_html(
        out / "sail.html",
        "live",
        dict(
            batch=batch,
            baselineRig=rig.resolve(batch["config"]) if adjustable else None,
            stations=rig.station_controls(batch["config"]) if adjustable else {},
            sections=section.profiles(
                batch["config"], job.get("section", {}).get("stress", False)
            )
            if adjustable
            else [],
            wingStudy=json.loads(args.wing.read_text())["sealedScreen"]
            if args.wing
            else None,
            pivot=wing_pivot(),
            presets=presets,
            swell=sea_state(water, True)["swell"],
            wasm=base64.b64encode(binary).decode(),
            provenance=identity | dict(executable=digest),
        ),
        "River trials",
    )
    return digest


def run(args):
    """Preserve inputs, native/driver fingerprints, clock-independent diagnostics and traces."""
    from .evidence.records import source_hashes, validate
    from .model.install import REVISION
    from .optimization import installation, rig, section

    if not 1 <= args.workers <= 32:
        raise ValueError("Expected 1..32 workers")
    out = args.output or WORK / time.strftime("%Y%m%d-%H%M%S")
    sources = [
        *sorted((CRATE / "src").rglob("*.rs")),
        CRATE / "Cargo.toml",
        CRATE / "Cargo.lock",
        CRATE / ".cargo/config.toml",
        CRATE / "memory.x",
        Path(__file__),
        Path(rig.__file__),
        Path(installation.__file__),
        *section.sources(),
        Path(__file__).with_name("cli.py"),
        *sorted(p for p in (CRATE / "replay").glob("*") if p.is_file()),
    ]
    check_options(args)
    if args.wing and (
        args.scenario in ("codesign", "optimize", "airfoil")
        or args.camber is not None
        or args.rig
        or args.repeat
        or args.legacy_waves
    ):
        raise ValueError("Use --wing alone for a new JONSWAP trial")
    if args.panels and args.scenario != "codesign":
        raise ValueError("Use --panels only with codesign")
    if args.scenario == "codesign" or args.wing:
        from .optimization import wing

        sources.extend(wing.sources())
        if args.wing:
            sources.append(args.wing.resolve())
    hashes = source_hashes(sources)
    c = configuration()
    water = spectrum()
    identity = dict(
        configuration=[CONFIG, MASS, SPECTRUM, rig.TRIAL, section.TRIAL],
        runtime=REVISION,
        sources=hashes,
        compiler=invoke("rustc", "-Vv").decode(),
        flags="cargo build --release --locked --bin river",
    )
    if args.scenario == "codesign":
        return wing.optimize(args, c, water, out, identity)
    if args.scenario == "optimize":
        if args.camber is not None or args.section_stress:
            raise ValueError(
                "Use airfoil to vary section, optimize for the original rig comparison"
            )
        return rig.optimize(args, c, water, out, identity)
    if args.scenario == "airfoil":
        return section.optimize(args, c, water, out, identity)
    if not args.repeat and not args.legacy_waves:
        identity["configuration"].append(POWER)
    batch = dict(schema=1, config=c, jobs=jobs(args, c, water), workers=args.workers)
    if args.browser:
        batch["workers"] = 1
        out.mkdir(exist_ok=False, parents=True)
        identity["flags"] += " --target wasm32-unknown-unknown"
        digest = browser(out, batch, water, args, identity)
        validate(hashes)
        write(out / "batch.json", batch)
        write(
            out / "provenance.json",
            identity
            | dict(
                executable=digest,
                artifacts={
                    p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in out.iterdir()
                },
            ),
        )
        print((out / "sail.html").resolve())
        return
    if args.replay and (len(batch["jobs"]) != 1 or not batch["jobs"][0]["trace"]):
        raise ValueError("Replay needs one traced job")
    binary = build()
    out.mkdir(exist_ok=False, parents=True)
    write(out / "batch.json", batch)
    start = time.monotonic()
    rows = execute(binary, batch)
    seconds = time.monotonic() - start
    if args.repeat:
        prior = args.repeat.with_name("results.json")
        if prior.exists():
            old = json.loads(prior.read_text())
            if any(
                [r[key] for r in rows] != [r[key] for r in old]
                for key in ("job", "metrics", "trace")
            ):
                raise ValueError("Repeat differs from recorded jobs, metrics or trace")
    if args.replay:
        bundle_html(
            out / "replay.html",
            "view",
            dict(
                row=rows[0],
                config=rig.display(c, rows[0]["job"].get("rig")),
                pivot=rows[0]["job"].get("rig", {}).get("pivot", wing_pivot()),
            ),
            "sailing replay",
        )
    validate(hashes)
    write(out / "results.json", rows)
    write(
        out / "provenance.json",
        dict(
            **identity,
            executable=hashlib.sha256((CRATE / binary).read_bytes()).hexdigest(),
            elapsed_seconds=seconds,
            artifacts={
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in out.iterdir()
            },
        ),
    )
    print(out.resolve(), dict(Counter(r["metrics"]["terminal"] for r in rows)))
    if len(rows) == 1:
        print(rows[0]["metrics"])
