"""Remove test-only scopes from the analysis-use publication through OpenSysML.

This authoring operation does not execute analyses, tests, preparation or rendering.
The publication source is outside the desktop MCP's models workspace, so the
matching pinned Python client performs the edit and returns the changed document.
"""

import json
import re
from pathlib import Path

from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model


def main():
    """Edit the report binding, retaining its production analysis package scopes."""
    path = ROOT / "tools/publishing/reference.sysml"
    original = path.read_text(encoding="utf-8")
    line = next(line for line in original.splitlines() if "part uses : Table" in line)
    packages = re.findall(r'"([^"]+)"', line)
    kept = [name for name in packages if not name.startswith("BlueDogRegression")]
    sources = (
        (str(path), original),
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
    )
    editor = parse_model(sources, strict=True).edit()
    editor.set_value(
        "BlueDogAnalysisDocuments::UseRegister::uses::rows::packageNames",
        "(" + ", ".join(json.dumps(name) for name in kept) + ")",
    )
    result = editor.apply()
    documents = {document.name: document.content for document in result.documents}
    if set(documents) != {str(path)}:
        raise ValueError(f"Unexpected edited documents: {list(documents)}")
    backup = ROOT / "build/analysis/test-separation-publication-original.sysml"
    backup.write_text(original, encoding="utf-8")
    path.write_text(documents[str(path)], encoding="utf-8")
    receipt = {
        "status": "authoring only; not executed or rendered",
        "removedScopes": sorted(set(packages) - set(kept)),
    }
    (Path(__file__).parent / "publication-edit.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Edited publication binding: removed {len(packages) - len(kept)} test-only scopes."
    )


if __name__ == "__main__":
    main()
