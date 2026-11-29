"""Write the pinned Python client's exact parse inputs for a desktop MCP probe.

Use the prepared Windows checkout and its locked native environment. Inline source
names and content are preserved exactly, including dependency sources outside the
MCP workspace; no source normalization or alternate parsing occurs here.
"""

import argparse
import hashlib
import json
from pathlib import Path

from tools.boat_analysis.model.external_tools import execution_arguments
from tools.boat_analysis.model.install import RELEASE, REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model, model_snapshot


def main():
    """Write a generated invocation context and report only its model identity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    model = load_model()
    context = dict(
        runtimeRevision=REVISION,
        serverVersion=RELEASE,
        workspace=str(ROOT / "models"),
        modelHash=model.hash,
        sources=[dict(path=name, text=text) for name, text in model_snapshot(model)],
        driverFingerprints={
            path.relative_to(ROOT).as_posix(): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for folder in ("tools/boat_analysis", "packages/sysml-python")
            for path in sorted((ROOT / folder).rglob("*.py"))
            if not {".venv", "generated", "__pycache__"}.intersection(path.parts)
        },
        namedArguments={
            name: dict(stringValue=value)
            for name, value in execution_arguments(model).items()
        },
    )
    args.output.write_text(json.dumps(context) + "\n", encoding="utf-8")
    print(model.hash)


if __name__ == "__main__":
    main()
