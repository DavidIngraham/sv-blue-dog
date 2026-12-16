"""Reconcile the native sea-state runs with the offline Chrome export.

Run after the commands in browser.md. Only clock-free simulation results are
required to repeat across native worker counts. Browser comparisons use SI
tolerances and preserve all scheduled dispatch, capture and packet arrival times.
"""

from hashlib import sha256
import json
import math
from pathlib import Path

from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.sailing_loop import WORK

from .summarize import read, refinement, stats


def load(path):
    """Read one saved artifact, failing on missing inputs."""
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(path):
    """Identify the exact bytes used in this software review."""
    return sha256(path.read_bytes()).hexdigest()


def summary():
    """Verify batch and browser pairing and summarize the named development runs."""
    rows, multi = read("sea4")
    serial, single = read("sea1")
    half, finer = read("sea10")
    steps, refined = read("sea-refine")
    replay, native = read("from-browser")
    live = WORK / "live"
    wasm = load(live / "provenance.json")
    validate(wasm["sources"])
    for file, expected in wasm["artifacts"].items():
        if fingerprint(live / file) != expected:
            raise ValueError(f"Browser bundle changed at {file}")
    if any(
        p["sources"] != multi["sources"] or p["runtime"] != multi["runtime"]
        for p in [single, refined, native, wasm, finer]
    ):
        raise ValueError("Different source or model snapshots")
    if len(rows) != 336 or any(
        a[k] != b[k]
        for a, b in zip(rows, serial, strict=True)
        for k in ("job", "metrics", "trace")
    ):
        raise ValueError("Native repeat mismatch")
    report = load(live / "trace.json")
    reference = replay[0]
    if (
        report["provenance"] != {k: v for k, v in wasm.items() if k != "artifacts"}
        or report["job"] != reference["job"]
    ):
        raise ValueError("Different browser inputs")
    if any(
        report["metrics"][k] != reference["metrics"][k]
        for k in [
            "fault",
            "request_ms",
            "time_ms",
            "terminal",
            "samples_ms",
            "collision",
            "retrieval_requests",
        ]
    ):
        raise ValueError("Browser event mismatch")
    frames = list(
        zip(report["trace"]["frames"], reference["trace"]["frames"], strict=True)
    )
    packets = list(
        zip(report["trace"]["received"], reference["trace"]["received"], strict=True)
    )
    if any(
        a["ns"] != b["ns"] or a["command"]["mode"] != b["command"]["mode"]
        for a, b in frames
    ) or any(
        a[k] != b[k]
        for a, b in packets
        for k in ["channel", "capture", "received", "sequence"]
    ):
        raise ValueError("Browser clock mismatch")
    error = max(math.dist(a["p"], b["p"]) for a, b in frames)
    if not error < 0.01:
        raise ValueError("Cross-target position divergence")
    checks = refinement(steps)
    changes = []
    for i, (coarse, fine) in enumerate(zip(rows, half, strict=True)):
        if (coarse["job"] | dict(step_ms=10)) != fine["job"]:
            raise ValueError("Unpaired time-step variants")
        keys = [
            "terminal",
            "time_ms",
            "fault",
            "samples_ms",
            "eligible_cells",
            "request_ms",
            "near",
            "collision",
            "deck_contact",
        ]
        changed = [
            key for key in keys if coarse["metrics"][key] != fine["metrics"][key]
        ]
        if changed:
            changes.append(
                dict(row=i, scenario=fine["job"]["scenario"]["name"], changed=changed)
            )
    return dict(
        runtime=multi["runtime"],
        compiler=multi["compiler"],
        sources=multi["sources"],
        native=multi["executable"],
        wasm=wasm["executable"],
        inputs={
            name: info["artifacts"]
            for name, info in [
                ("live", wasm),
                ("sea1", single),
                ("sea4", multi),
                ("sea10", finer),
                ("refine", refined),
                ("export", native),
            ]
        },
        browser=dict(
            trace=fingerprint(live / "trace.json"),
            frames=len(frames),
            packets=len(packets),
            peak_position_difference_m=error,
            terminal=report["metrics"]["terminal"],
        ),
        throughput=dict(
            single_s=single["elapsed_seconds"],
            four_s=multi["elapsed_seconds"],
            simulated_s=sum(row["metrics"]["time_ms"] for row in rows) / 1000,
        ),
        population=stats(rows),
        half_step=stats(half),
        sensitivity=changes,
        nominal_rough={
            policy: stats(
                [
                    row
                    for row in rows
                    if row["job"]["scenario"]["name"] == "rough"
                    and row["job"]["lift"] == 1
                    and row["job"]["policy"] == policy
                ]
            )
            for policy in ["line", "ensemble"]
        },
        contacts={
            case: stats([row for row in rows if row["job"]["scenario"]["name"] == case])
            for case in ["blind", "crossing"]
        },
        convergence=checks,
    )


if __name__ == "__main__":
    result = summary()
    path = Path(__file__).with_name("browser-results.json")
    path.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(result["throughput"], result["browser"], result["population"])
    for dt in (20, 10):
        group = [r for r in result["convergence"] if r["step_ms"] == dt]
        print(
            dt,
            sum(r["same_events"] for r in group),
            max(r["position_m"] for r in group),
            max(r["heading_deg"] for r in group),
        )
