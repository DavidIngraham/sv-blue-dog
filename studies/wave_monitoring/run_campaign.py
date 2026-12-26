"""Run the wave-monitoring CLI with the existing owned pinned service wrapper."""

from studies.dock_monitoring.run_campaign import main
import json
import sys
import time

if __name__ == "__main__":
    if sys.argv[1:] == ["--prepare"]:
        from tools.boat_analysis.evidence.records import source_hashes, validate
        from tools.boat_analysis.model.runtime import ROOT

        receipt = ROOT / "build/analysis/wave-preparation.json"
        receipt.parent.mkdir(parents=True, exist_ok=True)
        hashes = source_hashes(("studies/wave_monitoring/run_campaign.py",))
        started = time.monotonic()
        receipt.write_text(
            json.dumps({"status": "started", "sourceHashes": hashes}), encoding="utf-8"
        )
        sys.argv[1:] = ["prepare"]
        main("tools.boat_analysis.cli")
        validate(hashes)
        receipt.write_text(
            json.dumps(
                {
                    "status": "passed",
                    "seconds": time.monotonic() - started,
                    "sourceHashes": hashes,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    else:
        main("tools.boat_analysis.mission.wave_monitoring_study")
