"""Measure native case discovery and Python changes against the migration baseline.

This read-only audit counts physical lines and test functions. It does not execute
cases or interpret engineering results. Write its JSON stdout to a review receipt
after validation; native query identities and source hashes identify the inputs.
"""

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path

from tests.native_regressions import discover_cases
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model


def main():
    """Print measured changes without conflating source size with validation."""
    baseline = json.loads(Path(__file__).with_name("baseline.json").read_text())
    previous = {row["path"]: row for row in baseline["files"]}
    paths = set(previous) | {
        "tests/test_model_regressions.py",
        "tests/test_model_regression_runner.py",
        "tests/native_regressions.py",
    }
    changes = []
    for name in sorted(paths):
        path = ROOT / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        old = previous.get(name, {})
        fingerprint = hashlib.sha256(text.encode()).hexdigest() if text else None
        if old.get("sha256") == fingerprint:
            continue
        row = dict(
            path=name,
            before=old.get("lines", 0),
            after=len(text.splitlines()),
            sha256=fingerprint,
        )
        if name.endswith(".py"):
            tests = {
                n.name
                for n in ast.parse(text).body
                if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
            }
            row["removedTestFunctions"] = sorted(set(old.get("tests", [])) - tests)
            row["addedTestFunctions"] = sorted(tests - set(old.get("tests", [])))
        changes.append(row)
    cases = discover_cases(load_model())
    python = [row for row in changes if row["path"].endswith(".py")]
    print(
        json.dumps(
            dict(
                basis=baseline["basis"],
                runtimeRevision=REVISION,
                modelHash=load_model().hash,
                nativeCases=len(cases),
                nativeFamilies=dict(
                    sorted(Counter(c.element.id.split("::")[3] for c in cases).items())
                ),
                pythonLinesRemoved=sum(r["before"] - r["after"] for r in python),
                removedPythonModules=[
                    r["path"] for r in python if r["before"] and not r["after"]
                ],
                changes=changes,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
