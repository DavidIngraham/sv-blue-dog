"""Collect only the reproducible, inhibited lane B trial outputs.

Run begin before the measurements and collect afterwards from the repository
root. The checked snapshot binds model, firmware, test and compiler inputs on
both sides of the run. The trace contains no station files or credentials.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOG = ROOT / "build/analysis/sea-trials/rust"
PIN = ROOT / "tools/boat_analysis/model/opensysml.json"
SOURCES = [
    "Cargo.toml",
    "Cargo.lock",
    "projects/simulation/Cargo.*",
    "projects/simulation/memory.x",
    "projects/simulation/src/*.rs",
    "projects/simulation/src/river/head_schedule.rs",
    "projects/simulation/src/river/sensors.rs",
    "projects/simulation/src/river/integrated.rs",
    "projects/simulation/tests/board_clock.rs",
    "projects/vessel/sensors/ais/analysis/acquisition.py",
    "projects/vessel/sensors/ais/analysis/arm_probe.py",
    "projects/vessel/sensors/ais/analysis/prepare.py",
    "tools/peripherals/*.py",
    "tools/peripherals/*.sh",
    "projects/shore/backend/tests/smoke.py",
    "projects/vessel/assembly/analysis/sea_trials.py",
    "models/science/*.sysml",
    "models/analyses/installed-head-trial.sysml",
    "models/configurations/ultrasonic-wind-w1c.sysml",
    "models/analyses/ultrasonic-wind-w1c.sysml",
    "models/vehicle/requirements/wind.sysml",
    "models/vehicle/architecture/power-supervisor.sysml",
    "projects/vessel/sensors/wind/analysis/down/benchmark.py",
    "projects/vessel/assembly/analysis/head_schedule.py",
    "studies/steering/rehearsal.py",
    "studies/steering/duty.py",
    "studies/steering/duty-inputs.json",
    "studies/steering/head-fit.json",
    "studies/steering/wet-control.json",
    "studies/steering/wet_control.py",
    "studies/steering/first-freeze.json",
    "studies/steering/rust_evidence.py",
    "studies/steering/rust/loraburst.jsonl",
    "studies/steering/rust/n1-control.json",
    "studies/steering/rust/n1-prior-layout.json",
    "studies/steering/rust/n1-queued-control.json",
]
PACKAGES = [
    "libraries/boot",
    "projects/vessel/sensors/ais/firmware",
    "projects/vessel/avionics/controller/firmware",
    "projects/vessel/actuation/servo/firmware",
    "projects/vessel/sensors/wind/firmware",
    "projects/shore/gateway",
    "projects/shore/backend",
    "projects/shore/station",
    "tools/peripherals",
]


def sources():
    """Hash LF-normalized project text by repository-relative POSIX path."""
    paths = {PIN}
    for glob in SOURCES:
        matches = list(ROOT.glob(glob))
        if not matches:
            raise ValueError(f"missing source input: {glob}")
        paths.update(matches)
    for prefix in PACKAGES:
        root = ROOT / prefix
        for pattern in (
            "Cargo.*",
            "src/**/*.rs",
            "tests/**/*.rs",
            "*.c",
            "*.h",
            "*.x",
            "build.rs",
        ):
            paths.update(root.glob(pattern))
    return {
        p.relative_to(ROOT).as_posix(): sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in sorted(paths)
    }


def collect(stamp):
    """Fail on source drift, stale outputs or inconsistent image identities."""
    current = sources()
    if json.loads(stamp.read_text()) != current:
        raise ValueError("source changed during the trial")

    def recent(name):
        p = LOG / name
        if p.stat().st_mtime_ns < stamp.stat().st_mtime_ns:
            raise ValueError(f"stale evidence: {name}")
        return p.read_bytes()

    def image(name):
        return sha256(recent(name + ".bin")).hexdigest()

    gateway = json.loads(recent("gateway.json"))
    day = json.loads(recent("day-gateway.json"))
    digest = current["studies/steering/rust/loraburst.jsonl"]
    if gateway["source_sha256"] != digest or day["source_sha256"] != digest:
        raise ValueError("gateway capture mismatch")
    duty = json.loads(recent("duty.json"))
    plan = json.loads((HERE / "duty-inputs.json").read_text())
    if (
        duty["hardware_measured"]
        or duty["output"]
        or duty["runtime"] != plan["runtime"]
        or duty["runtime"] != json.loads(PIN.read_text())["commit"]
        or any(current[k] != v for k, v in plan["sources_lf"].items())
        or plan["unmatched_credit"]
        or len(duty["stops"]) != 3
        or not all(s["retry_inhibited"] for s in duty["stops"])
        or duty["blank"]["powered_s"]
        or duty["off"]["powered_s"]
        or any(
            row["service"]["accepted"] or row["service"]["qualified"]
            for row in (
                duty["continuous"],
                duty["scheduled"],
                duty["blank"],
                duty["off"],
                duty["interruptions"]["totals"],
                *(s["totals"] for s in duty["stops"]),
            )
        )
    ):
        raise ValueError("unbound duty replay, unexpected output or science credit")
    head = json.loads((HERE / "head-fit.json").read_text())
    original = json.loads((HERE / "first-freeze.json").read_text())
    timeline = json.loads((HERE / "wet-control.json").read_text())
    wet = json.loads(recent("wet.json"))
    if (
        head["physical"]
        or head["runtime"] != json.loads(PIN.read_text())["commit"]
        or any(current[k] != v for k, v in head["inputs"].items())
        or timeline["frozen"] != current["studies/steering/first-freeze.json"]
        or timeline["source"] != current["studies/steering/wet_control.py"]
        or timeline["solver"] != original["rustSha256"]
        or wet["solver"] != timeline["solver"]
        or wet["hardware_measured"]
        or [s["case"] for s in timeline["cases"]] != [s["case"] for s in wet["cases"]]
        or len(wet["inhibited_grants"]) != 5
        or any(trace["motion"] for trace in wet["inhibited_grants"])
    ):
        raise ValueError("unbound wind comparison or unexpected motion")
    links = json.loads(recent("mailbox-results.json"))
    links["vc1-dry"] = json.loads(recent("vc1-results.json"))
    for name, binary in [
        ("board", "u575"),
        ("region-bench", "u575-region"),
        ("vc1-dry", "vc1-dry"),
    ]:
        if links[name]["image_sha256"] != image(binary):
            raise ValueError(f"linked image mismatch: {name}")
    n1 = json.loads(recent("n1-counts.json"))
    if len(n1) != 18 or {c["code"] for c in n1.values()} != {image("n1-kernel")}:
        raise ValueError("rebuild N1 kernel and replay all acquisition fixtures")
    for key, row in json.loads((HERE / "rust/n1-control.json").read_text()).items():
        if any(row[field] != n1[key][field] for field in ("iq", "frames")):
            raise ValueError(f"unmatched N1 comparison: {key}")
    queued = json.loads(recent("n1-queue.json"))
    prior = json.loads((HERE / "rust/n1-queued-control.json").read_text())
    if (
        queued["image"] != image("n1-queued")
        or prior["control"] != current["studies/steering/rust/n1-prior-layout.json"]
        or queued["control"]
        != sha256(recent("n1-counts.json").replace(b"\r\n", b"\n")).hexdigest()
        or any(current[k] != v for k, v in queued["inputs"].items())
        or queued["producer_limit_exclusive"] != 150000
        or queued["peak_with_serial_drain"] >= queued["producer_limit_exclusive"]
        or queued["rows"].keys() != n1.keys()
        or prior["rows"].keys() != n1.keys()
    ):
        raise ValueError("N1 queued image, traces or instruction limit mismatch")
    for key, row in queued["rows"].items():
        old = prior["rows"][key]
        if (
            any(row[k] != old[k] for k in ("iq", "frames_sha256", "wire_bytes"))
            or row["iq"] != n1[key]["iq"]
            or row["frames_sha256"]
            != sha256("\n".join(n1[key]["frames"]).encode()).hexdigest()
        ):
            raise ValueError(f"queued N1 reports changed: {key}")
    run = json.loads(recent("rehearsal.log").splitlines()[-1])
    if run["outputs"] or run["synthetic"]["output"] or run["visible_tracks"]:
        raise ValueError("unexpected output or real-mode publication")
    qa = recent("peripherals.log").decode().splitlines()
    if not any("rustc 1." in line for line in qa) or any(
        "FAILED" in line for line in qa
    ):
        raise ValueError("missing or failed workspace log")
    result = {
        "fixture": "SC-01-PV2-960 inhibited host and emulated bench",
        "runtime": json.loads(PIN.read_text())["commit"],
        "rustc": next(line for line in qa if line.startswith("rustc 1.")),
        "rehearsal": run,
        "u575zi": links,
        "w1_image": image("w1"),
        "wet_diagnostics": wet,
        "payload_duty": duty,
        "n1": n1,
        "n1_queued": queued,
        "day": day,
        "sources_lf": current,
        "gateway_sha256": sha256(recent("gateway.json")).hexdigest(),
    }
    (LOG / "results.json").write_text(json.dumps(result, indent=2) + "\n", newline="\n")


def main():
    """Set a local snapshot or assemble disposable reports for review."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("begin", "collect"))
    LOG.mkdir(parents=True, exist_ok=True)
    stamp = LOG / "source-snapshot.json"
    if parser.parse_args().step == "begin":
        stamp.write_text(json.dumps(sources(), indent=2) + "\n", newline="\n")
    else:
        collect(stamp)


if __name__ == "__main__":
    main()
