"""Retain completed wave campaigns and validation receipts without overwrites.

Copying preserves original evidence bytes. Source parity is checked against this
checkout; a module-docstring-only correction may be identified separately using
Python's standard AST, never by weakening a numerical or SysML identity check.
"""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil

from tools.boat_analysis.model.runtime import ROOT


def digest(data):
    """Hash exact bytes; callers normalize source line endings explicitly."""
    return hashlib.sha256(data).hexdigest()


def without_module_docstring(source):
    """Return Python syntax excluding only a leading literal module docstring."""
    tree = ast.parse(source)
    if ast.get_docstring(tree) is not None:
        tree.body = tree.body[1:]
    return ast.dump(tree, include_attributes=False)


def main():
    """Archive five complete campaigns, verify copied bytes and retain test receipts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_prefix", type=Path)
    parser.add_argument("test_directory", type=Path)
    args = parser.parse_args()
    review = ROOT / "reviews/wave_monitoring"
    modes = ("map", "refinement", "sensitivity", "cycles", "cycle_refinement")
    receipts = []
    for mode in modes:
        source = Path(f"{args.source_prefix}-{mode}")
        destination = (
            ROOT
            / "evidence/runs"
            / ("2026-12-12-wave-monitoring-" + mode.replace("_", "-"))
        )
        manifest = json.loads((source / "provenance.json").read_text())
        snapshots = json.loads((source / "source-snapshot.json").read_text())
        exceptions = []
        for name, expected in manifest["sourceHashes"].items():
            current = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            if digest(current) == expected:
                continue
            assert name == "tools/boat_analysis/mission/wave_monitoring_study.py", name
            assert without_module_docstring(
                current.decode()
            ) == without_module_docstring(snapshots[name]), name
            exceptions.append(
                dict(
                    path=name,
                    recorded=expected,
                    current=digest(current),
                    difference="Module docstring only; Python AST otherwise identical",
                )
            )
        shutil.copytree(source, destination)
        for name, expected in manifest["files"].items():
            assert digest((destination / name).read_bytes()) == expected, name
        shutil.copyfile(Path(f"{source}-checks.json"), review / f"{mode}-checks.json")
        receipts.append(
            dict(
                archive=str(destination.relative_to(ROOT)),
                artifactsVerified=len(manifest["files"]),
                sourcesChecked=len(manifest["sourceHashes"]),
                presentationOnlyDifferences=exceptions,
            )
        )
    for suffix in ("comparison", "timings"):
        shutil.copyfile(
            Path(f"{args.source_prefix}-{suffix}.json"), review / f"{suffix}.json"
        )
    for filename in ("wave-preparation.json", "wave-prepare.log"):
        shutil.copyfile(args.source_prefix.parent / filename, review / filename)
    shutil.copytree(args.test_directory, review / "focused-tests")
    test_sources = {
        name: (ROOT / name).read_text(encoding="utf-8")
        for name in (
            "tests/tooling/runtime/test_wave_monitoring.py",
            "tests/tooling/runtime/test_dock_monitoring.py",
            "tests/tooling/runtime/test_monitoring.py",
        )
    }
    (review / "test-source-snapshot.json").write_text(
        json.dumps(test_sources, indent=2) + "\n"
    )
    (review / "retention.json").write_text(json.dumps(receipts, indent=2) + "\n")
    print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    main()
