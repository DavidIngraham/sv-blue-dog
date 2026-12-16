"""Run paired persistent-monitoring screens and retain native analysis records.

Raw trajectories and a CSV summary are transport/inspection artifacts. OpenSysML
AnalysisRecords holds the assessment inputs, outputs and consistency objectives.
The exact dirty model snapshot, environment samples, source/driver fingerprints
and runtime revision accompany each campaign; none establishes physical validity.
Outputs are generated under build/analysis unless an explicit directory is given.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from sysml_python import execution_session

from ..evidence.records import source_hashes, validate
from ..generated import monitoring_opportunity, monitoring_power
from ..model.install import REVISION
from ..model.runtime import ROOT, analysis_values, load_model, source_files
from .engine import mission_inputs
from .monitoring import MonitoringWeather, simulate_monitoring

ASSESSMENT = "BlueDogMonitoringAnalysis::Assessment"
CONFIGURATION = "BlueDogMonitoringConfiguration::Inputs"
DRIVERS = (
    "tools/boat_analysis/mission/monitoring.py",
    "tools/boat_analysis/mission/monitoring_study.py",
    "tools/boat_analysis/mission/sailing_performance.py",
    "tools/boat_analysis/mission/engine.py",
    "tools/boat_analysis/mission/candidate.py",
    "tools/boat_analysis/environment/trajectories.py",
)


def modalities(model):
    """Read capability flags from the native typed concept register."""
    table = model.run_document_query("BlueDogMonitoringQueries::CapabilityRegister")
    return {
        row.element.id: {
            name: cell[0] for name, cell in zip(table.columns, row.cells, strict=True)
        }
        for row in table
    }


@execution_session()
def run(directory, *, quick=False, refinement=False):
    """Execute all four model concepts on paired histories and both scientific tasks.

    Normal runs cover both declared horizons and all three environment profiles.
    ``quick`` selects the first horizon and baseline only; ``refinement`` repeats
    that selection with the model's refined step. These selections are explicit
    in provenance, not changes to the physical configuration. Existing output
    directories are refused to preserve earlier evidence.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    model = load_model()
    c, passage = analysis_values(CONFIGURATION), mission_inputs()
    selected = modalities(model)
    hashes = source_hashes(DRIVERS)
    # Preserve dirty and untracked inputs, not only a commit that omits this study.
    (directory / "source-snapshot.json").write_text(
        json.dumps(
            {name: (ROOT / name).read_text(encoding="utf-8") for name in hashes}
        ),
        encoding="utf-8",
    )
    snapshot = [(str(p), p.read_text(encoding="utf-8")) for p in source_files()]
    (directory / "model-snapshot.json").write_text(
        json.dumps(snapshot), encoding="utf-8"
    )
    seed = int(c["seeds"][0])
    offset = c["weatherStartHours"][-1]
    horizons = c["horizonsHours"][:1] if quick or refinement else c["horizonsHours"]
    profiles = (
        ("baseline",) if quick or refinement else ("baseline", "calm_cloud", "faults")
    )
    step = c["refinedStepSeconds"] if refinement else c["stepSeconds"]
    records, rows = [], []
    run_index = 0
    for hours in horizons:
        for profile in profiles:
            weather = MonitoringWeather(
                passage["weather"], c, hours, seed, profile, offset
            )
            weather_rows = [
                vars(weather.at(t)) for t in range(0, int(hours * 3600), 3600)
            ]
            weather_name = f"weather-{hours:g}-{profile}.json"
            (directory / weather_name).write_text(
                json.dumps(weather_rows), encoding="utf-8"
            )
            for task in ("station", "transect"):
                for identity, modality in selected.items():
                    run_index += 1
                    facts = simulate_monitoring(
                        c, modality, passage, weather, task=task, hours=hours, step=step
                    )
                    name = f"run-{run_index:03d}"
                    (directory / (name + ".json")).write_text(
                        json.dumps(facts, allow_nan=False), encoding="utf-8"
                    )
                    bindings = {
                        key: facts[key]
                        for key in (
                            "horizonS",
                            "opportunityS",
                            "longestGapS",
                            "circuits",
                            "scheduledCircuits",
                            "motorWh",
                            "minimumWh",
                            "termination",
                        )
                    }
                    bindings["configuration"] = (
                        f"{identity}; {CONFIGURATION}; {task}; {profile}; seed={seed}; offsetHours={offset}; stepS={step}"
                    )
                    recording = model.record_run(
                        ASSESSMENT,
                        named_arguments=bindings,
                        into=f"MonitoringRun{run_index:03d}",
                    )
                    if recording.skipped or not recording.records:
                        raise RuntimeError(
                            "Native recording incomplete: " + str(recording.reasons)
                        )
                    records.append(recording.source)
                    row = dict(
                        run=name,
                        modality=identity.rsplit("::", 1)[1],
                        task=task,
                        profile=profile,
                        hours=hours,
                        stepS=step,
                        **bindings,
                    )
                    rows.append(row)
                    print(
                        f"{name} {row['modality']} {task} {profile} {hours:g} h: {facts['opportunityS'] / 3600:.2f} opportunity h; {facts['circuits']} circuits; {facts['termination']}",
                        flush=True,
                    )
    (directory / "records.sysml").write_text(
        "\n".join(records), encoding="utf-8", newline="\n"
    )
    # Re-parse native records with their exact input snapshot, never handwritten outcomes.
    from ..model.runtime import parse_model

    recorded = parse_model(
        tuple(snapshot) + ((str(directory / "records.sysml"), "\n".join(records)),),
        strict=True,
    )
    if recorded.diagnostics:
        raise RuntimeError("Recorded evidence did not reload cleanly")
    with (directory / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    validate(hashes)
    provenance = dict(
        configuration=CONFIGURATION,
        runtimeRevision=REVISION,
        numericalKernels=[
            monitoring_power.provenance(),
            monitoring_opportunity.provenance(),
        ],
        modelHash=model.hash,
        sourceHashes=hashes,
        seed=seed,
        weatherOffsetHours=offset,
        horizonsHours=horizons,
        profiles=profiles,
        stepSeconds=step,
        physicalEvidenceAccepted=False,
        scope="Synthetic kinematic observation opportunities; no scientific-data acceptance or current-vessel feasibility claim.",
        files={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.iterdir()
            if p.is_file()
        },
    )
    (directory / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return rows


def main():
    """Command-line entry point; refuse to overwrite an earlier campaign."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--refinement", action="store_true")
    args = parser.parse_args()
    run(args.output, quick=args.quick, refinement=args.refinement)


if __name__ == "__main__":
    main()
