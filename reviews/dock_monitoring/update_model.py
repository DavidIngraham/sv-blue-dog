"""Apply the dock-study scope updates through the pinned native model editor.

Run from the repository root. Source-preserving native edits update only the
declared values; all returned document paths must remain inside the checkout.
"""

import json
from pathlib import Path

from tools.boat_analysis.model.runtime import ROOT, connection, source_files


def main():
    """Update the mission direction and the complementary challenge comparison."""
    values = {
        "models/missions/persistent-monitoring.sysml": (
            "BlueDogPersistentMonitoring::mission::ownerDirection",
            "Owner direction, 11 December 2026: compare persistent river monitoring, including dock-supported electric and simultaneous motor-sailing with waves and charging cycles.",
        ),
        "models/analyses/persistent-monitoring.sysml": (
            "BlueDogMonitoringAnalysis::challengeDirection::alternatives",
            "Compare sail-only, hybrid, solar-electric and fixed stations. BlueDogDockConfiguration adds a separate shore-powered dock study with simultaneous sail/motor force, directional waves and explicit capture/charge cycles; the original undocked screen retains its assumptions.",
        ),
    }
    for source, (target, value) in values.items():
        paths = (ROOT / source, *(p for p in source_files() if p != ROOT / source))
        model = connection().parse_sources(
            [(str(p), p.read_text(encoding="utf-8")) for p in paths], strict=True
        )
        edit = model.edit()
        edit.set_value(target, json.dumps(value))
        result = edit.apply()
        for document in result.documents:
            path = Path(document.name).resolve()
            if not path.is_relative_to(ROOT):
                raise ValueError(
                    "Native edit returned a document outside this checkout"
                )
            path.write_text(document.content, encoding="utf-8", newline="\n")
            print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
