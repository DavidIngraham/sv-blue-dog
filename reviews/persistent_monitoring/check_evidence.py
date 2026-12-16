"""Check retained monitoring artifacts and native assessment verdicts.

This verifies recorded file/source identity and asks pinned OpenSysML to read its
own AnalysisRecords. It does not reinterpret the trajectories or accept physical
feasibility or scientific data quality. Run with ``python -m
reviews.persistent_monitoring.check_evidence <campaign directories>``.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import parse_model


def check(directory):
    """Reject altered artifacts, incomplete native records or physical acceptance."""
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
        actual = hashlib.sha256(
            sources[name].replace("\r\n", "\n").encode()
        ).hexdigest()
        assert actual == expected, name
    with (directory / "summary.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows
    packages = ["MonitoringRun" + row["run"].split("-")[1] for row in rows]
    names = "(" + ",".join(json.dumps(name) for name in packages) + ")"
    snapshot = json.loads((directory / "model-snapshot.json").read_text())
    model = parse_model(
        tuple((name, content) for name, content in snapshot)
        + (
            (
                str(directory / "records.sysml"),
                (directory / "records.sysml").read_text(),
            ),
        ),
        strict=True,
    )
    assert not model.diagnostics
    table = model.run_document_query(
        inline_query=f"""Project(
          source = WhereType(source = WhereType(
            source = Descendants(source = Named(qualifiedName = {names})),
            type = "PartUsage", exact = true), type = "AnalysisRecords::AnalysisRun"),
          columns = (Column(name = "Objective", path = "objective"),
                     Column(name = "Physical acceptance", path = "physicalEvidenceAccepted")))"""
    )
    assert len(table.rows) == len(rows)
    assert all(row.cells == (("satisfied",), (False,)) for row in table), table
    return {
        "directory": str(directory),
        "records": len(rows),
        "artifactHashesVerified": len(provenance["files"]),
        "sourceHashesVerified": len(sources),
        "nativeTransportObjectivesSatisfied": True,
        "physicalEvidenceAccepted": False,
        "recordedModelHash": model.hash,
        "runtimeRevision": REVISION,
    }


def main():
    """Print the verification receipt for each explicitly named retained campaign."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps([check(directory) for directory in args.directories], indent=2))


if __name__ == "__main__":
    main()
