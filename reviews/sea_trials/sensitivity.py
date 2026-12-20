"""Read-only six-second decision observer and acoustic-film sensitivities.

Patch only a host copy, never the production controller, browser solver, or
frozen cohort. A fresh navigation journal tests a proposed passive corridor.
No additional actuation is permitted. The active release still latches and
the unmodified trajectories are compared with the diagnostic record.
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys

from . import cross_site as cross
from . import voyages as v

OBSERVER = Path(__file__).with_name("passive.rs")
WORK = cross.CROSS / "review-only"
TRIAL = cross.CROSS / "observer"


def substitute(path, old, new):
    """Fail on a stale or ambiguous local diagnostic patch."""
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise ValueError(path, old)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def prepare():
    """Make a detached, independently fingerprinted native observer."""
    frozen = json.loads(v.MANIFEST.read_bytes())
    if frozen["sources"] != v._sources():
        raise ValueError("Expected the registered reference")
    WORK.mkdir(parents=True, exist_ok=True)
    source = WORK / "src"
    shutil.copytree(v.SOURCES / "src", source, dirs_exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copyfile(v.SOURCES / name, WORK / name)
    with (WORK / "Cargo.toml").open("a", encoding="utf-8") as f:
        f.write("\n[workspace]\n")
    for name, fun in (
        ("geography", "inhibited"),
        ("observation", "attitude_fresh"),
        ("observation", "outside_tilt"),
    ):
        substitute(
            source / (name + ".rs"), "pub(crate) fn " + fun + "(", "pub fn " + fun + "("
        )
    substitute(source / "lib.rs", "\nfn timely_scan(", "\npub fn timely_scan(")
    substitute(source / "observation.rs", "pub(crate) denied: bool", "pub denied: bool")
    modules = source / "river"
    with (modules / "reach.rs").open("a", encoding="utf-8", newline="\n") as f:
        f.write("\n" + OBSERVER.read_text(encoding="utf-8"))
    # Perturb only the film contribution to multipath echoes and dropout.
    # Wavelength, packet schedule, random draws, weather, receiver blanking,
    # actuator and approval logic all retain their actual inputs.
    substitute(
        modules / "integrated.rs",
        "let wet = a.carry.wet;",
        """let wet = a.carry.wet * match plant.world.scenario.name.as_str() {
                    "film-25" => 0.25,
                    "film-00" | "raw-00" => 0.,
                    _ => 1.,
                };""",
    )
    substitute(
        modules / "integrated.rs",
        "|| disagree && a.trial.sensor != sea::Sensor::Corrected",
        '|| disagree && (a.trial.sensor != sea::Sensor::Corrected || plant.world.scenario.name.starts_with("raw-"))',
    )
    observer = modules / "sortie.rs"
    substitute(
        observer,
        "struct Sample {",
        """struct Sample {
    #[serde(skip_serializing_if = "Option::is_none")]
    audit: Option<Value>,
    bill: Option<[f64;8]>,""",
    )
    substitute(
        observer,
        "    Sample {\n        ms: now,",
        """    Sample {
        audit: s.passive_screen(),
        bill: s.io.equipment.as_ref().map(|e|[e.service_wh,e.drive_wh,e.radio_wh,e.pump_wh,e.lab_wh,e.solar_wh,e.dissipation_wh,e.rejected_wh]),
        ms: now,""",
    )
    substitute(
        observer,
        """            result["screen"] = json!(screen);
            if r.drift {""",
        """            result["screen"] = json!(screen);
            // A refused dispatch remains refused. For an already-inhibited
            // launch, finish the six-second observation without committing.
            if let Some(at) = sim.stats.abort {
                while sim.elapsed < at + 6000 && sim.terminal.is_none() {
                    assert!(sim.ctrl.record.lost || sim.ctrl.record.abort != Fault::None);
                    assert!(!sim.io.output.enabled(sim.elapsed,1));
                    sim.advance();
                    sim.io.log.clear();
                    if sim.elapsed%100==0 {
                        points.push(sample(&sim,"refused"));
                    }
                }
            }
            result["observer_only"] = json!(points);
            if r.drift {""",
    )
    cargo = "cargo build --locked --offline --release --bin river"
    if sys.platform == "win32":
        cmd = [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'source "$HOME/.cargo/env" && export CARGO_TARGET_DIR="$HOME/.cache/bluedog/passive-host" && '
            + cargo
            + ' && cp "$CARGO_TARGET_DIR/release/river" river',
        ]
        host = WORK / "river"
    else:
        cmd = cargo.split() + ["--target-dir", "target"]
        host = WORK / "target/release/river"
    subprocess.run(cmd, cwd=WORK, check=True)
    shutil.copyfile(host, TRIAL)
    if sys.platform != "win32":
        TRIAL.chmod(0o755)
    meta = dict(
        observer=v.digest(TRIAL),
        active=frozen["rustSha256"],
        compiler=frozen["compiler"],
        diagnosticOnly=True,
        probes={
            p.name: v.digest(p)
            for p in (Path(__file__), OBSERVER, Path(cross.__file__))
        },
        host={
            str(p.relative_to(WORK).as_posix()): v.digest(p)
            for p in sorted(source.rglob("*.rs"))
        },
    )
    v._store(cross.CROSS / "observer.json", meta)
    print(meta["observer"])


if __name__ == "__main__":
    prepare()
