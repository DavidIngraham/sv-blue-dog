"""Offline reduction of synchronized S1 wing backdrive records. No hardware commands."""

import argparse
import csv
import hashlib
import json
from math import isfinite
from pathlib import Path

from sysml_python import execution_session
from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.model.runtime import REVISION

from . import fit1034

FIELDS = "time_s permit enabled shorted angle_rad speed_rad_s torque_nm bus_v bus_a ia_a ib_a ic_a winding_c stop_force_n".split()
META = "article gearbox firmware fixture operator utc calibration raw_capture_sha256".split()


def reduce_trace(rows, meta):
    """Summarize one commanded dropout. Channels share the same time base.

    Positive current is pack draw. Angles must be unwrapped. Integrate only
    pre-cut intervals with both endpoints permitted. Reject reordered, gapped
    or incomplete traces. Preserve unexpected drive activity as a finding.
    """
    if meta["kind"] not in ("synthetic", "physical") or any(
        not isinstance(meta.get(k), str) or not meta[k].strip() for k in META
    ):
        raise ValueError("Missing identification")
    if len(meta["raw_capture_sha256"]) != 64 or any(
        c not in "0123456789abcdef" for c in meta["raw_capture_sha256"]
    ):
        raise ValueError("Bad capture hash")
    if not isinstance(meta.get("max_gap_s"), (float, int)):
        raise ValueError("Missing sampling interval")
    max_gap = float(meta["max_gap_s"])
    if not isfinite(max_gap) or max_gap <= 0:
        raise ValueError("Bad sampling interval")
    x = []
    for row in rows:
        if set(row) != set(FIELDS) or None in row.values():
            raise ValueError("Incomplete or extra channels")
        x.append({k: float(row[k]) for k in FIELDS})
    if not x or any(not isfinite(v) for row in x for v in row.values()):
        raise ValueError("Missing or nonfinite samples")
    if any(row[k] not in (0, 1) for row in x for k in ("permit", "enabled", "shorted")):
        raise ValueError("Bad digital observation")
    if any(
        not 0 < b["time_s"] - a["time_s"] <= max_gap * (1 + 1e-9)
        for a, b in zip(x, x[1:])
    ):
        raise ValueError("Samples out of order or missing")
    cut = next((i for i, row in enumerate(x) if not row["permit"]), len(x))
    if cut < 2 or len(x) - cut < 2 or any(r["permit"] for r in x[cut:]):
        raise ValueError(
            "Expected one falling permission edge with pre and post samples"
        )
    before = x[:cut]
    after = x[cut:]

    def watts(r):
        return r["bus_v"] * r["bus_a"]

    joules = sum(
        (watts(a) + watts(b)) * 0.5 * (b["time_s"] - a["time_s"])
        for a, b in zip(before, before[1:])
    )
    peak = max(abs(r[k]) for r in x for k in ("ia_a", "ib_a", "ic_a"))
    return dict(
        kind=meta["kind"],
        hardwareAccepted=False,
        samples=len(x),
        timeToCutS=after[0]["time_s"] - x[0]["time_s"],
        postS=x[-1]["time_s"] - after[0]["time_s"],
        preMeanW=joules / (before[-1]["time_s"] - before[0]["time_s"]),
        preTorqueNm=sum(r["torque_nm"] for r in before) / len(before),
        maxDriftRad=max(abs(r["angle_rad"] - before[-1]["angle_rad"]) for r in after),
        peakCoastRadS=max(abs(r["speed_rad_s"]) for r in after),
        peakStopN=max(abs(r["stop_force_n"]) for r in after),
        peakPhaseA=peak,
        overPhaseScreen=peak > meta["limits"]["phaseLimitA"],
        peakBusV=max(r["bus_v"] for r in x),
        postBusRiseV=max(r["bus_v"] for r in after) - before[-1]["bus_v"],
        peakShortA=max(
            (abs(r[k]) for r in x if r["shorted"] for k in ("ia_a", "ib_a", "ic_a")),
            default=None,
        ),
        observedDisableS=next(
            (r["time_s"] - after[0]["time_s"] for r in after if not r["enabled"]), None
        ),
        peakWindingC=max(r["winding_c"] for r in x),
        enabledAfterCut=any(r["enabled"] for r in after),
        shortedAfterCut=any(r["shorted"] for r in after),
        inconsistentShort=any(r["shorted"] and not r["enabled"] for r in x),
    )


def manifest():
    """Bind the current model revision, board, instrument contract and reducer."""
    return dict(
        runtime=REVISION,
        limits=fit1034.read(),
        sources=source_hashes(
            [
                Path(__file__),
                Path(fit1034.__file__),
                Path(__file__).with_suffix(".md"),
                fit1034.PROFILE,
                fit1034.CHECKS,
            ]
        ),
    )


@execution_session()
def run(folder, prepare):
    """Create a blank trace packet or report diagnostics for one populated packet."""
    path = folder / "metadata.json"
    trace = folder / "dropout.csv"
    cfg = manifest()
    if prepare:
        folder.mkdir(parents=True, exist_ok=False)
        path.write_text(
            json.dumps(
                cfg | dict.fromkeys(META, "") | dict(kind="", max_gap_s=None), indent=2
            )
        )
        with trace.open("w", newline="") as f:
            csv.writer(f).writerow(FIELDS)
        return
    meta = json.loads(path.read_bytes())
    if any(meta[k] != v for k, v in cfg.items()):
        raise ValueError("Configuration mismatch")
    validate(cfg["sources"])
    with trace.open(newline="") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != FIELDS:
            raise ValueError("Unexpected capture schema")
        result = reduce_trace(rows, meta)
    hashes = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (path, trace)}
    print(
        json.dumps(
            result | dict(inputSHA256=hashes, runtime=REVISION),
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.prepare)
