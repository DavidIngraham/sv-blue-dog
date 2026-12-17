"""Verify that the native weather-subject rename preserves all scenario outputs.

The original source snapshot is supplied explicitly from the review artifact;
both versions are evaluated by the pinned native runtime. This comparison checks
the semantic rename only, not engineering feasibility or physical validation.
"""

import argparse
import hashlib
import json
from pathlib import Path

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_snapshot,
    parse_model,
)


def main():
    """Compare all six configured weather analyses against the supplied old source."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    current = load_model()
    source = model_snapshot(current)
    path = str(ROOT / "models/analyses/weather.sysml")
    original = args.before.read_text(encoding="utf-8")
    assert dict(source)[path] != original, (
        "A parity check requires distinct source inputs"
    )
    previous = parse_model(
        tuple((name, original if name == path else text) for name, text in source),
        strict=True,
    )
    names = [
        "primary",
        "construction",
        "aerodynamic",
        "hydrodynamic",
        "energy",
        "combined",
    ]
    for name in names:
        identity = "BlueDogAnalysisWeather::" + name
        before = previous.run_analysis(identity)
        after = current.run_analysis(identity)
        assert before and after, identity
        assert before.outputs == after.outputs, identity
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            dict(
                runtimeRevision=REVISION,
                beforeModelHash=previous.hash,
                afterModelHash=current.hash,
                beforeWeatherSha256=hashlib.sha256(original.encode()).hexdigest(),
                afterWeatherSha256=hashlib.sha256(
                    dict(source)[path].encode()
                ).hexdigest(),
                equalOutputCases=["BlueDogAnalysisWeather::" + name for name in names],
                scope="Native subject-rename output parity; not physical acceptance.",
            ),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Six native weather analyses preserve every output after the subject rename")


if __name__ == "__main__":
    main()
