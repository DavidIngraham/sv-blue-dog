"""Read the fixed path diagnostics and report separate, non-additive sensitivities.

Each row is conditional on the nominal rotating-platform signal and original
clock. Pair differences are the larger of two absolute component differences,
in m/s. Windows have their actual original query times and are never resampled.
"""

import json
from pathlib import Path
from statistics import median

from . import acoustic as a, voyages as v


def _map_basis():
    """Compare the retained surface calculation with all 288 installed constants.

    The checksum of the earlier Python generator is preserved alongside
    today's source. Comparing its numerical output cannot establish that the
    generating flow run is reproducible or representative of the built head.
    """
    root = v.ROOT / "projects/vessel/assembly/analysis"
    archive = root / "head_flow.json"
    raw = json.loads(archive.read_bytes())
    table = v.ROOT / "libraries/autonomy/src/head_table.rs"
    constants = [
        row.strip()
        for row in table.read_text().splitlines()
        if row.strip().startswith("[")
    ]
    matching = [
        str([round(n, 6) for n in r["pair"] + r["rms"]]) + ","
        for r in raw["rows"][1:37]
    ]
    if len(constants) != 36 or constants != matching:
        raise ValueError("Different acoustic path table")
    actual = {
        p.name: v.digest(p)
        for p in (
            root / "head_flow.py",
            root / "head_flow.cpp",
            root / "fixtures/sea/surface.json",
        )
    }
    comparison = {k: value == actual[k] for k, value in raw["inputs"].items()}
    if not comparison["surface.json"] or not comparison["head_flow.cpp"]:
        raise ValueError("Unidentified flow inputs")
    rows = []
    for case in raw["rows"]:
        yaw, el, spacing, gap, empty = case["case"]
        if yaw not in (0, 90) or el != 0:
            continue
        x, y, z, w = case["pair"]
        delta = max(abs(x - y), abs(z - w))
        rows.append(
            dict(
                yawDeg=yaw,
                gapMm=gap,
                cellMm=spacing,
                empty=empty,
                maxDeltaPerMps=delta,
                thresholdMps=0.4 / delta if delta else None,
            )
        )
    return dict(
        archive=v.digest(archive),
        constants=v.digest(table),
        matchedScalars=288,
        original=raw["inputs"],
        current=actual,
        agreement=comparison,
        axial=rows,
    )


def _cell(rows):
    def actual(row):
        return row["stages"][-1]

    def fresh(row):
        return actual(row) <= 0.4

    high = [q for q in rows if not fresh(q)]
    eligible = [q for q in high if q["otherwiseReadable"]]
    good = [q for q in rows if fresh(q) and q["otherwiseReadable"]]
    if not rows:
        return {"n": 0}
    result = dict(
        n=len(rows),
        over=len(high),
        otherwiseClearButOver=len(eligible),
        underAndClear=len(good),
        medianRecordedMps=median(map(actual, rows)),
        stages={},
        leaveOneOut={},
    )
    for i, label in enumerate(a.STAGES):
        x = [p["stages"][i] for p in rows]
        result["stages"][label] = dict(
            medianMps=median(x), over=sum(q > 0.4 for q in x)
        )
    for i, label in enumerate(a.FACTORS):
        data = [p["alternatives"][i] for p in rows]
        offsets = [abs(p["alternatives"][i] - actual(p)) for p in rows]
        result["leaveOneOut"][label] = dict(
            over=sum(q > 0.4 for q in data),
            clearedThreshold=sum(q["alternatives"][i] <= 0.4 for q in eligible),
            newlyOver=sum(q["alternatives"][i] > 0.4 for q in good),
            medianChangeMps=median(offsets),
            peakChangeMps=max(offsets),
        )
    return result


def report():
    """Verify identities, three-per-second windows and every component before screening."""
    log = a._read(a.OUTPUT)
    if log["source"]["binary"] != v.digest(a.TRIAL) or log["source"][
        "script"
    ] != v.digest(Path(a.__file__)):
        raise ValueError("Changed diagnostic")
    cases = log["records"]
    if len(cases) != 104:
        raise ValueError("Incomplete sample pair")
    for case in cases:
        t = []
        for q in case["rows"]:
            at = q["ms"]
            if t and at - t[-1] < 200 or sum(at - u < 1000 for u in t) >= 3:
                raise ValueError("Invalid cadence")
            t.append(at)
            x, y, z, w = q["pathMps"]
            if max(abs(x - y), abs(z - w)) != q["stages"][-1]:
                raise ValueError("Differential did not reproduce")
            if len(q["alternatives"]) != len(a.FACTORS) or len(q["stages"]) != len(
                a.STAGES
            ):
                raise ValueError("Schema changed")
    groups = {}
    for profile in (*a.SCREENS, "wire"):
        selected = [case for case in cases if case["tag"] == profile]
        waves = [q for case in selected for q in case["rows"]]
        loss = [
            q
            for case in selected
            if case["requestMs"] is not None and case["lastGoodMs"] is not None
            for q in case["rows"]
            if case["lastGoodMs"] < q["ms"] < case["requestMs"]
        ]
        by_arm = {
            k: _cell(
                [
                    q
                    for case in selected
                    if case["case"]["profile"] == k
                    for q in case["rows"]
                ]
            )
            for k in ("platform", "science")
        }
        groups[profile] = dict(
            attempts=len(selected),
            all=_cell(waves),
            postSolution=_cell(loss),
            arms=by_arm,
        )
        print(profile, len(waves), groups[profile]["all"]["otherwiseClearButOver"])
    log.update(stages=a.STAGES, alternatives=a.FACTORS)
    summary_file = v.DIR / "paths.json.gz"
    v._store(summary_file, log)
    report = dict(
        pathMap=_map_basis(),
        source=log["source"],
        checkedScript=v.digest(Path(__file__)),
        shotsSha256=v.digest(summary_file),
        cutMps=0.4,
        numberOfTrajectories=len(cases),
        calibrated=False,
        aggregate=groups,
    )
    v._store(v.DIR / "path-effects.json", report)


if __name__ == "__main__":
    report()
