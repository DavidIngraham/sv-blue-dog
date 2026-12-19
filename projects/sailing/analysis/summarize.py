"""Summarize paired development runs without turning observations into verdicts."""

from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, median

from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.mission.sailing_coverage import Visit, coverage
from tools.boat_analysis.model.runtime import ROOT, analysis_values
from tools.boat_analysis.sailing_loop import WORK, CRATE

HERE = Path(__file__).resolve().parent


def read(name):
    """Reject stale inputs or edited output bytes before combining diagnostics."""
    folder = WORK / name
    p = json.loads((folder / "provenance.json").read_text())
    validate(p["sources"])
    for file, expected in p["artifacts"].items():
        if hashlib.sha256((folder / file).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Changed artifact {file}")
    return json.loads((folder / "results.json").read_text()), p


def stats(rows):
    """Use all trials including failed and partial traversals."""
    metrics = [r["metrics"] for r in rows]
    close = [m["min_clearance_m"] for m in metrics if m["min_clearance_m"] is not None]
    drift = [m["post_request_drift_m"] for m in metrics if m["request_ms"] is not None]
    return dict(
        runs=len(metrics),
        outcomes=Counter(m["terminal"] for m in metrics),
        triggers=Counter(m["fault"] for m in metrics),
        crossings=len(close),
        least_clearance_m=min(close, default=None),
        near=sum(m["near"] for m in metrics),
        exclusion=sum(m["entered_exclusion"] for m in metrics),
        deck=sum(m["deck_contact"] for m in metrics),
        eligible=sum(m["eligible"] for m in metrics),
        attempts=sum(m["attempts"] for m in metrics),
        cells=sum(m["cells"] for m in metrics),
        possible=sum(m["total_cells"] for m in metrics),
        complete_coverage=sum(m["cells"] == m["total_cells"] for m in metrics),
        mean_cross_track_rms_m=mean(m["rms_cross_m"] for m in metrics),
        max_gap_s=max(m["longest_gap_ms"] for m in metrics) / 1000,
        median_gap_s=median(m["longest_gap_ms"] for m in metrics) / 1000,
        min_reserve_margin_wh=min(m["reserve_margin_wh"] for m in metrics),
        requests=len(drift),
        max_drift_m=max(drift, default=None),
        fallback=sum(m["fallback"] for m in metrics),
        median_host_mean_ns=median(r["host"]["mean_ns"] for r in rows),
        max_host_ns=max(r["host"]["max_ns"] for r in rows),
    )


def refinement(rows):
    """Compare end states only after checking the terminal event and time."""
    groups = defaultdict(dict)
    for r in rows:
        j = r["job"]
        groups[j["scenario"]["name"], j["policy"], j["seed"]][j["step_ms"]] = r[
            "metrics"
        ]
    checks = []
    for (name, policy, seed), g in groups.items():
        for step in (20, 10):
            a, b = g[step], g[step // 2]
            checks.append(
                dict(
                    name=name,
                    policy=policy,
                    seed=seed,
                    step_ms=step,
                    same_events=all(
                        a[k] == b[k]
                        for k in (
                            "terminal",
                            "time_ms",
                            "request_ms",
                            "fault",
                            "samples_ms",
                            "tacks",
                            "jibes",
                            "near",
                            "collision",
                            "eligible_cells",
                        )
                    ),
                    heading_deg=abs(
                        math.degrees(math.remainder(a["yaw"] - b["yaw"], math.tau))
                    ),
                    position_m=math.dist(a["position"], b["position"]),
                    rms_m=abs(a["rms_cross_m"] - b["rms_cross_m"]),
                    energy_wh=abs(a["used_wh"] - b["used_wh"]),
                )
            )
    return checks


def main():
    """Write inspection rows, grouped statistics and an input fingerprint manifest."""
    manifest = {}
    results = {}
    for name in ("held", "refine", "rough", "repeat"):
        rows, p = read(name)
        if manifest and any(
            manifest[k] != p[k]
            for k in ("sources", "runtime", "compiler", "executable")
        ):
            raise ValueError("Different source or toolchain")
        if not manifest:
            manifest = {
                k: p[k]
                for k in (
                    "configuration",
                    "flags",
                    "sources",
                    "runtime",
                    "compiler",
                    "executable",
                )
            }
        manifest[name] = p["artifacts"]
        results[name] = rows
    if results["rough"][0]["trace"] != results["repeat"][0]["trace"]:
        raise ValueError("Replay mismatch")
    held = results["held"]
    for a, b in zip(held[::2], held[1::2], strict=True):
        if (
            a["job"] | {"policy": "ensemble"} != b["job"]
            or a["job"]["policy"] != "line"
        ):
            raise ValueError("Unpaired policies")
    groups = defaultdict(list)
    for row in held:
        j = row["job"]
        for scope in ("all", j["scenario"]["name"]):
            groups[f"{scope}/{j['lift']}/{j['policy']}"].append(row)
    with (HERE / "trials.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = None
        for name in ("held", "refine"):
            for row in results[name]:
                j = row["job"]
                record = {
                    "suite": name,
                    "scenario": j["scenario"]["name"],
                    **{k: j[k] for k in ("seed", "step_ms", "policy", "lift", "drag")},
                    **{
                        k: v
                        for k, v in row["metrics"].items()
                        if not isinstance(v, list)
                    },
                    **row["host"],
                }
                if writer is None:
                    writer = csv.DictWriter(fp, fieldnames=record, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(record)
    schedule = analysis_values("BlueDogMonitoringConfiguration::Inputs")
    horizon = int(min(schedule["horizonsHours"]) * 3600000)
    revisit = int(schedule["revisitSeconds"] * 1000)
    single = coverage([Visit(0, results["rough"][0]["metrics"])], horizon, revisit)
    summary = dict(
        held={k: stats(v) for k, v in groups.items()},
        step_pairs=refinement(results["refine"]),
        trace_repeat=True,
        one_visit=single,
        horizon_ms=horizon,
        revisit_ms=revisit,
    )
    target = WORK / "target/thumbv8m.main-none-eabihf/release/u575"
    manifest["target"] = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in (target, WORK / "u575.map")
    }
    manifest["review"] = {
        f.relative_to(ROOT).as_posix(): digest(f)
        for f in (
            HERE / "summarize.py",
            HERE / "trials.csv",
            ROOT / "tools/boat_analysis/mission/sailing_coverage.py",
            ROOT / "projects/sailing/tests/test_sailing_loop.py",
            CRATE / "tests/authority.rs",
        )
    }
    for file, data in [("summary", summary), ("provenance", manifest)]:
        (HERE / (file + ".json")).write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
