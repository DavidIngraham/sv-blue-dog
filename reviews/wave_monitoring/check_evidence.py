"""Verify archived bytes and replay every wave-campaign native assessment.

The native model owns objectives and verdicts. This checker compares saved native
outputs and statuses with a fresh execution on the exact archived model, without
recomputing physics or translating its verdicts into a separate result scheme.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import parse_model
from tools.boat_analysis.studies.runner import _native_report


def check(directory):
    """Reject modified evidence, source mismatches or non-reproducible verdicts."""
    directory = Path(directory)
    provenance = json.loads((directory / "provenance.json").read_text())
    assert provenance["runtimeRevision"] == REVISION
    assert provenance["physicalEvidenceAccepted"] is False
    for name, expected in provenance["files"].items():
        assert (
            hashlib.sha256((directory / name).read_bytes()).hexdigest() == expected
        ), name
    sources = json.loads((directory / "source-snapshot.json").read_text())
    for name, expected in provenance["sourceHashes"].items():
        assert (
            hashlib.sha256(sources[name].replace("\r\n", "\n").encode()).hexdigest()
            == expected
        ), name
    snapshot = json.loads((directory / "model-snapshot.json").read_text())
    model = parse_model(tuple(tuple(row) for row in snapshot), strict=True)
    with (directory / "summary.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows
    for row in rows:
        raw = json.loads((directory / (row["run"] + ".json")).read_text())
        result = model.run_analysis(raw["assessment"], named_arguments=raw["bindings"])
        assert not result.diagnostics and result.verdicts and result.satisfied, row[
            "run"
        ]
        actual, saved = _native_report(result), raw["nativeAssessment"]
        assert actual["outputs"] == saved["outputs"], row["run"]
        assert actual["outputs"]["physicalEvidenceAccepted"] is False
        # Instance identifiers belong to one service execution, not the archive.
        fields = ("status", "kind", "element", "error", "condition")
        assert [[v.get(f) for f in fields] for v in actual["verdicts"]] == [
            [v.get(f) for f in fields] for v in saved["verdicts"]
        ], row["run"]
    return dict(
        directory=str(directory),
        assessments=len(rows),
        artifactHashesVerified=len(provenance["files"]),
        sourceHashesVerified=len(sources),
        nativeReplayPassed=True,
        physicalEvidenceAccepted=False,
        runtimeRevision=REVISION,
    )


def main():
    """Print native replay and artifact-integrity receipts for named campaigns."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([check(directory) for directory in args.directories], indent=2))


if __name__ == "__main__":
    main()
