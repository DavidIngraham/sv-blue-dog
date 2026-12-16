"""Summarize recorded paired values and numerical refinements, without physics.

This is an inspection aid over native-record transport tables, not a new verdict
engine. Coverage/eligibility come directly from each recorded analysis. The JSON
retains comparison inputs and continuous differences rather than ranking hardware.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def read(directory):
    """Read a completed campaign only after verifying its summary-file digest."""
    directory = Path(directory)
    manifest = json.loads((directory / "provenance.json").read_text())
    data = (directory / "summary.csv").read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["files"]["summary.csv"]:
        raise ValueError("Modified summary: " + str(directory))
    with (directory / "summary.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for key, value in row.items():
            if value in ("True", "False"):
                row[key] = value == "True"
            elif (
                key
                not in (
                    "run",
                    "configuration",
                    "task",
                    "modality",
                    "variant",
                    "termination",
                )
                and value
            ):
                try:
                    row[key] = float(value)
                except ValueError:
                    pass
    return rows


def key(row, *, variant=True):
    """Identity shared by paired architectures and, optionally, sensitivity cases."""
    fields = (
        "task",
        "windMps",
        "windFromDeg",
        "currentMps",
        "waveHeightM",
        "wavePeriodS",
    )
    return tuple(row[f] for f in fields) + ((row["variant"],) if variant else ())


def pairs(rows):
    """Pair architectures by exact experiment identity; reject absent counterparts."""
    groups = {}
    for row in rows:
        groups.setdefault(key(row), {})[row["modality"]] = row
    return [(group["electric"], group["motorSailing"]) for group in groups.values()]


def operating_summary(rows):
    """Report counts and selected continuous paired values, with eligibility flags."""
    joined = pairs(rows)
    examples = []
    for e, s in joined:
        if (
            e["waveHeightM"] == 0.8
            and e["wavePeriodS"] == 5
            and e["windFromDeg"] in (270, 225)
        ):
            examples.append(
                {
                    "case": key(e),
                    "electric": {
                        k: e[k]
                        for k in (
                            "groundProgressMps",
                            "motorW",
                            "modelCovered",
                            "observationEligible",
                            "maximumTiltRad",
                        )
                    },
                    "motorSailing": {
                        k: s[k]
                        for k in (
                            "groundProgressMps",
                            "motorW",
                            "sailN",
                            "motorN",
                            "modelCovered",
                            "observationEligible",
                            "maximumTiltRad",
                        )
                    },
                }
            )
    return dict(
        runs=len(rows),
        pairs=len(joined),
        bothModelCovered=sum(
            e["modelCovered"] and s["modelCovered"] for e, s in joined
        ),
        bothObservationEligible=sum(
            e["observationEligible"] and s["observationEligible"] for e, s in joined
        ),
        electricOnlyObservationEligible=sum(
            e["observationEligible"] and not s["observationEligible"] for e, s in joined
        ),
        sailOnlyObservationEligible=sum(
            s["observationEligible"] and not e["observationEligible"] for e, s in joined
        ),
        examples=examples,
    )


def refinement(base, fine, metrics, flags):
    """Report absolute/relative changes and classification changes at identical cases."""
    indexed = {(key(r, variant=False), r["modality"]): r for r in base}
    changes = {metric: [] for metric in metrics}
    flags_changed = []
    for row in fine:
        previous = indexed[(key(row, variant=False), row["modality"])]
        for metric in metrics:
            delta = row[metric] - previous[metric]
            changes[metric].append(
                dict(
                    case=key(row, variant=False),
                    modality=row["modality"],
                    absolute=delta,
                    relative=delta / previous[metric]
                    if abs(previous[metric]) >= 1
                    else None,
                )
            )
        for flag in flags:
            if row[flag] != previous[flag]:
                flags_changed.append(
                    dict(
                        case=key(row, variant=False),
                        modality=row["modality"],
                        flag=flag,
                        previous=previous[flag],
                        refined=row[flag],
                    )
                )
    return dict(
        compared=len(fine),
        flagChanges=flags_changed,
        metrics={
            m: dict(
                maximumAbsolute=max(values, key=lambda r: abs(r["absolute"])),
                maximumRelative=max(
                    (r for r in values if r["relative"] is not None),
                    key=lambda r: abs(r["relative"]),
                    default=None,
                ),
            )
            for m, values in changes.items()
        },
    )


def main():
    """Write a reproducible inspection summary for the five explicit campaigns."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("map", "refinement", "sensitivity", "cycles", "cycle-refinement"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base, fine, sensitivity, cycles, cycle_fine = [
        read(p)
        for p in (
            args.map,
            args.refinement,
            args.sensitivity,
            args.cycles,
            args.cycle_refinement,
        )
    ]
    report = dict(
        operating=operating_summary(base),
        phaseRefinement=refinement(
            base,
            fine,
            ("motorW", "groundProgressMps", "maximumTiltRad", "propellerRetention"),
            ("modelCovered", "observationEligible"),
        ),
        sensitivity=operating_summary(sensitivity),
        cycles=cycles,
        cycleRefinement=refinement(
            cycles,
            cycle_fine,
            ("motorWh", "gridWh", "opportunityS", "longestGapS"),
            (
                "circuits",
                "completedObservationCircuits",
                "successfulCaptures",
                "termination",
            ),
        ),
        sourceSha256=hashlib.sha256(
            Path(__file__).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
