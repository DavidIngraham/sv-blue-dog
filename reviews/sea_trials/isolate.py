"""Separate upwind guidance and installation effects in uncharted control replays.

The eight out-batch jobs and four forecast probe jobs retain their awarded
synthetic leg budgets, with no geographic or physical release. Each diagnostic
changes one factor at a time. The archived solver is optional and used only for
comparison against historical controls. None of these rows count as voyages.
"""

from copy import deepcopy
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from projects.hull.analysis import head_schedule
from . import voyages as v
from . import upwind as u


def prepare():
    """Build offline host sensitivities in an isolated copy of the candidate.

    Change only the healthy-channel trigger age using the checked head binding.
    The 200 ms capture grid gives 400, 600 and 800 ms first requests. Retry
    gap, channel expiry, authority and the shared sliding cap stay invariant.
    """
    root = v.WORK / "wind-comparison"
    root.mkdir(parents=True, exist_ok=True)
    timing = head_schedule.checked()
    source = root / "src"
    shutil.copytree(v.SOURCES / "src", source, dirs_exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copyfile(v.SOURCES / name, root / name)
    with (root / "Cargo.toml").open("a", encoding="utf-8") as cargo_manifest:
        cargo_manifest.write("\n[workspace]\n")
    tags = {}
    for n in (2, 3, 4):
        trigger = n * timing["minGapMs"] - timing["deliveryMs"]
        trial = timing | {"triggerAgeMs": trigger}
        path = source / "river/head_schedule.rs"
        path.write_text(head_schedule.source(trial), encoding="utf-8")
        # Invoking Cargo from here never writes the shared simulation target.
        cargo = "cargo build --locked --offline --release --bin river"
        if sys.platform == "win32":
            command = [
                "wsl.exe",
                "-d",
                "Ubuntu-24.04",
                "--exec",
                "bash",
                "-c",
                'source "$HOME/.cargo/env" && export CARGO_TARGET_DIR="$HOME/.cache/bluedog/sea-trials" && '
                + cargo
                + ' && cp "$CARGO_TARGET_DIR/release/river" river',
            ]
            result = root / "river"
        else:
            command = cargo.split() + ["--target-dir", "target"]
            result = root / "target/release/river"
        subprocess.run(command, cwd=root, check=True)
        target = v.WORK / f"request-{trigger}"
        shutil.copyfile(result, target)
        if sys.platform != "win32":
            target.chmod(0o755)
        tags[trigger] = {"sha": v.digest(target), "binding": v.digest(path)}
    v._store(
        root / "identity.json",
        dict(sensitivity=tags, active=timing, sources=v._sources()),
    )


def read(result, reference):
    """Fail closed if a solver input differs from the named arm of upwind.json."""
    group, filename = reference.split("/")
    path = u.WORK / reference
    if v.digest(path) != result[group]["logs"][filename]:
        raise ValueError("Rebuild upwind comparisons first")
    return json.loads(path.read_bytes())


def variants(job):
    """Keep the instrument installed while withdrawing its trim requests."""
    quiet = deepcopy(job)
    p = quiet["survey"]
    p["mission"] = False
    yield "no survey route correction", deepcopy(quiet)
    p["beat"]["sample"] = False
    yield "no survey or settling burst", quiet
    fixed = deepcopy(job)
    fixed["sea"]["adaptive"] = False
    yield "periodic requests under same rolling cap", fixed


def outcome(q):
    """Compact metrics for independent diagnosis. Wind attempts include rejected frames."""
    m = q["metrics"]
    e = m["integrated"]
    return {
        "seed": q["job"]["seed"],
        "terminal": m["terminal"],
        "timeMs": m["time_ms"],
        "fault": m["fault"],
        "near": m["closest_goal_m"],
        "position": m["position"][:2],
        "tacks": m["tacks"],
        "cross": m["max_cross_m"],
        "trip": m["worm"]["tripped"] or m["helm_drive"]["tripped"],
        "attempts": e["attempted"],
        "estimates": m["sea"]["wind"]["scores"]["accepted"],
        "readings": e["valid"],
        "grossWh": sum(
            e[k + "_wh"] for k in ("drive", "service", "pump", "lab", "radio")
        ),
        "netWh": m["used_wh"],
    }


def compare(current, others):
    """Re-evaluate timing comparisons against exactly the same synthetic inputs."""
    path = v.DIR / "upwind.json"
    study = json.loads(path.read_bytes())
    if v.digest(current) != study["installed"]["solver"]:
        raise ValueError("Expected the previously scored solver")
    inputs = read(study, "installed/out-batch.json")
    original = inputs["jobs"]
    released = read(study, "installed/home-forecast.json")
    forecast = released["probes"]["jobs"][:4]
    if [j["seed"] for j in forecast] != list(range(14501, 14505)):
        raise ValueError("Return ensemble changed")
    arms = {}
    for job in original:
        for key, probe in variants(job):
            arms.setdefault(key, []).append(probe)
    out = {
        "passages": v.digest(path),
        "source": v.digest(Path(__file__)),
        "controls": {},
        "timing": {},
    }

    def compute(exe, requests):
        return list(map(outcome, v.solve(exe, inputs | dict(workers=8), requests)))

    for key, jobs in arms.items():
        out["controls"][key] = compute(current, jobs)
    for exe in [current, *others]:
        arm = out["timing"][exe.name] = {"sha256": v.digest(exe)}
        rows = compute(exe, original + forecast)
        arm["approach"] = rows[:8]
        arm["homeForecast"] = rows[8:]
    for name, row in out["controls"].items():
        print(name, [r["terminal"] for r in row], sum(r["readings"] for r in row))
    for key, rows in out["timing"].items():
        print(
            key,
            sum(row["readings"] for row in rows["approach"]),
            [r["terminal"] for r in rows["homeForecast"]],
        )
    v._store(v.WORK / "diagnostics.json", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("current", type=Path, nargs="?")
    parser.add_argument("others", nargs="*", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare()
    elif args.current:
        compare(args.current, args.others)
    else:
        parser.error("Use --prepare or supply the host candidate")
