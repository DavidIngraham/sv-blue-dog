"""Run the Rust sailing loop against native SC-01 study inputs.

The adapter owns configuration, artifact identity and study design. The Rust
executable advances virtual time and controls the craft without Python callbacks.
"""

import base64
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CRATE = ROOT / "projects/simulation"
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
CONFIG = "BlueDogScienceSimulation::Controller"
SPECTRUM = "BlueDogScienceSimulation::Spectrum"
POWER = "BlueDogScienceSimulation::Power"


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


def solver_sources():
    """Track the river simulator and its host-only W1G firmware dependency."""
    head = ROOT / "projects/vessel/sensors/wind/firmware"
    return [
        *sorted((CRATE / "src").rglob("*.rs")),
        *sorted((ROOT / "libraries/autonomy/src").rglob("*.rs")),
        ROOT / "Cargo.toml",
        head / "Cargo.toml",
        *(head / "src" / name for name in ("lib.rs", "dsp.rs", "wire.rs")),
    ]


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
