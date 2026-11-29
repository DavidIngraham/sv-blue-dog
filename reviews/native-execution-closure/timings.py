"""Compare retained native-benchmark JUnit receipts without rerunning checks."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

MODULE = "tests/tooling/analysis/test_native_benchmarks.py"
XML = "tests__tooling__analysis__test_native_benchmarks.xml"


def receipt(directory):
    """Read measured module/case times and the native source/runtime identities."""
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    module = next(row for row in summary["modules"] if row["module"] == MODULE)
    root = ET.parse(directory / XML)
    properties = {row.get("name"): row.get("value") for row in root.iter("property")}
    return dict(
        directory=str(directory),
        module=module,
        properties=properties,
        cases={
            row.get("name"): float(row.get("time")) for row in root.iter("testcase")
        },
    )


def compare(baseline, candidate):
    """Report observed changes, including changed inputs and nonmatching cases.

    This is a comparison of two runs, not a controlled repeated-trial estimate
    or an attribution of every timing change to one code edit.
    """
    before, after = receipt(baseline), receipt(candidate)
    left, right = before["cases"], after["cases"]
    changes = {}
    for key in ("sourceHashes", "driverHashes"):
        a = json.loads(before["properties"][key])
        b = json.loads(after["properties"][key])
        changes[key] = sorted(
            name for name in a.keys() | b.keys() if a.get(name) != b.get(name)
        )
    return dict(
        baseline=dict(path=str(baseline), **before["module"]),
        candidate=dict(path=str(candidate), **after["module"]),
        modelHashes=[r["properties"]["modelHash"] for r in (before, after)],
        runtimeRevisions=[r["properties"]["runtimeRevision"] for r in (before, after)],
        changedInputs=changes,
        addedCases=sorted(right.keys() - left.keys()),
        removedCases=sorted(left.keys() - right.keys()),
        moduleSecondsSaved=before["module"]["seconds"] - after["module"]["seconds"],
        observedReductionPercent=100
        * (1 - after["module"]["seconds"] / before["module"]["seconds"]),
        cases=[
            dict(
                name=name,
                beforeSeconds=left[name],
                afterSeconds=right[name],
                secondsSaved=left[name] - right[name],
            )
            for name in sorted(left.keys() & right.keys())
        ],
        interpretation="Single before/after observations with source changes disclosed; no causal or statistical confidence claim.",
    )


def main():
    """Write the comparison receipt under the review's generated output folder."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    result = compare(args.baseline, args.candidate)
    output = Path("build/analysis/native-execution-closure/benchmark-timings.json")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                key: result[key]
                for key in (
                    "moduleSecondsSaved",
                    "observedReductionPercent",
                    "addedCases",
                    "removedCases",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
