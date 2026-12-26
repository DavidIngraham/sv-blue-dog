"""Bind the explicit W1G transaction to the native and browser sailing kernel.

The timing source references the Rev C candidate, Rev F active estimate and
SC-01. This requires the complete model. Consumers only need the checked
artifact. Preserve the older 32 byte figure in the original gorge controls.
"""

import json

from tools.boat_analysis.model.runtime import ROOT, REVISION, native, native_value
from .production_load import _digest

EVIDENCE = ROOT / "studies/steering/head-fit.json"
RUST = ROOT / "projects/simulation/src/river/head_schedule.rs"
FIELDS = """originJ originBytes requestBytes replyBytes transactionS extraWireS planningWakeS measuredWakeAvailable
measuredIdleAvailable wakeJ serialIncrementA attemptJ acquisitionS processingS wallS plannedIdleW
allocationW activeLimit budgetIntervalMs minGapMs deliveryMs slowDeliveryMs missedDeliveryMs triggerAgeMs planW
wakeRoomS vesselProvisionW""".split()
MODEL_FILES = (
    "models/analyses/installed-head-trial.sysml",
    "models/configurations/ultrasonic-wind-w1c.sysml",
    "models/analyses/ultrasonic-wind-w1c.sysml",
    "models/science/endurance.sysml",
    "models/science/hull.sysml",
    "models/science/budget.sysml",
    "models/vehicle/requirements/wind.sysml",
    "projects/vessel/sensors/wind/firmware/src/wire.rs",
    "projects/vessel/sensors/wind/analysis/down/benchmark.py",
)


def inputs():
    """Return normalized checksums for the timing and command source set."""
    return {key: _digest(ROOT / key) for key in MODEL_FILES}


def evaluate():
    """Evaluate original and installed timings together in the pinned CLI."""
    terms = ",".join("BlueDogInstalledHeadTrial::reply." + k for k in FIELDS)
    payload = native("-e", "(" + terms + ")")
    raw = native_value(payload.rsplit("  = ", 1)[1])
    data = dict(zip(FIELDS, raw, strict=True))
    if (
        data["planW"] > data["allocationW"]
        or data["wakeRoomS"] < 0
        or data["activeLimit"] < 1
    ):
        raise ValueError("Attempt cap or serial guard exceeds screening allowance")
    return dict(runtime=REVISION, inputs=inputs(), physical=False, timing=data)


def source(timing):
    """Keep the compiled route and scoring adapters on exactly the same costs."""
    lines = [
        "// Generated from BlueDogInstalledHeadTrial::reply by projects.vessel.assembly.analysis.head_schedule."
    ]
    for name, key, ty in (
        ("REPLY_J", "attemptJ", "f64"),
        ("ATTEMPTS", "activeLimit", "usize"),
        ("WINDOW_MS", "budgetIntervalMs", "u64"),
        ("MIN_GAP_MS", "minGapMs", "u64"),
        ("NOMINAL_MS", "deliveryMs", "u64"),
        ("SLOW_MS", "slowDeliveryMs", "u64"),
        ("LATE_MS", "missedDeliveryMs", "u64"),
        ("TRIGGER_MS", "triggerAgeMs", "u64"),
    ):
        if name in ("SLOW_MS", "LATE_MS"):
            lines.append('#[cfg(not(target_arch = "wasm32"))]')
        lines.append(f"pub const {name}: {ty} = {timing[key]};")
    return "\n".join(lines) + "\n"


def checked():
    """Fail closed on a stale timing source, calculation or host binding."""
    record = json.loads(EVIDENCE.read_bytes())
    if (
        record["runtime"] != REVISION
        or record["inputs"] != inputs()
        or RUST.read_text(encoding="utf-8") != source(record["timing"])
    ):
        raise ValueError("W1G timing inputs changed; regenerate head_schedule")
    return record["timing"]


if __name__ == "__main__":
    result = evaluate()
    EVIDENCE.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    RUST.write_text(source(result["timing"]), encoding="utf-8")
    print(result["timing"])
