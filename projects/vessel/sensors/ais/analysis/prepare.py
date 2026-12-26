"""Export the configuration for the SC-01 reference RF study with the pinned OpenSysML CLI."""

import hashlib
import json
from pathlib import Path
import subprocess
from tools.boat_analysis.model.runtime import (
    ROOT,
    REVISION,
    model_files,
    source_files,
    native,
)
from tools.boat_analysis.model.install import binary_path

OUT = ROOT / "build/analysis/ais/rf"
HERE = Path(__file__).resolve().parent


def digest(path):
    """Hash exact input bytes, including changes outside Git history."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    """Evaluate named input vectors and record source identities before numerical use."""
    version = subprocess.check_output(
        [binary_path(), "--version"], stderr=subprocess.STDOUT, text=True
    )
    if REVISION not in version:
        raise RuntimeError(version)
    files = tuple(model_files()) + (HERE / "screen.sysml",)
    expression = (
        "(BlueDogRfScreen::revisionA.inputs, BlueDogRfScreen::revisionA.conditions)"
    )
    output = native("-e", expression, models=files)
    values = json.loads(output.rsplit("  = ", 1)[1])
    print(values)
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {str(p.relative_to(ROOT)): digest(p) for p in source_files(files)}
    (OUT / "configuration.json").write_text(
        json.dumps(
            dict(
                subject="BlueDogRfScreen::revisionA",
                revision=REVISION,
                excluded=None,
                sources=sources,
                values=values,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
