"""Run dock-supported comparisons with native AnalysisRecords and exact provenance.

Default: 40 paired cases (two horizons, five profiles, two tasks, two concepts).
Refinement repeats the 14-day baseline and adverse waves at half the step. Existing
output directories are refused; earlier undocked evidence is never overwritten.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from sysml_python import execution_session

from ..evidence.records import source_hashes, validate
from ..generated import (
    dock_capture,
    dock_power,
    dock_propulsion,
    dock_return,
    wave_screen,
    monitoring_opportunity,
)
from ..model.install import REVISION
from ..model.runtime import ROOT, analysis_values, load_model, parse_model, source_files
from .dock_monitoring import DockEnvironment, simulate_docked
from .engine import mission_inputs
from .monitoring_study import DRIVERS

CONFIGURATION = "BlueDogDockConfiguration::Inputs"
ASSESSMENT = "BlueDogDockAnalysis::Assessment"


def concepts(model):
    """Read identities and capability assumptions through the native query."""
    table = model.run_document_query("BlueDogDockVerification::Concepts")
    return {
        row.element.id: {
            name: cell[0] for name, cell in zip(table.columns, row.cells, strict=True)
        }
        for row in table
    }


@execution_session()
def run(directory, *, quick=False, refinement=False):
    """Save paired trajectories, native assessments and immutable source snapshots."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    model = load_model()
    c = analysis_values("BlueDogMonitoringConfiguration::Inputs") | analysis_values(
        CONFIGURATION
    )
    passage, selected = mission_inputs(), concepts(model)
    drivers = (
        *DRIVERS,
        "tools/boat_analysis/mission/dock_monitoring.py",
        "tools/boat_analysis/mission/dock_study.py",
        "tools/boat_analysis/environment/surface.py",
    )
    hashes = source_hashes(drivers)
    snapshot = [(str(p), p.read_text(encoding="utf-8")) for p in source_files()]
    (directory / "model-snapshot.json").write_text(
        json.dumps(snapshot), encoding="utf-8"
    )
    (directory / "source-snapshot.json").write_text(
        json.dumps(
            {name: (ROOT / name).read_text(encoding="utf-8") for name in hashes}
        ),
        encoding="utf-8",
    )
    horizons = c["horizonsHours"][:1] if quick or refinement else c["horizonsHours"]
    profiles = (
        ("baseline",)
        if quick
        else ("baseline", "adverse_waves")
        if refinement
        else ("baseline", "no_waves", "adverse_waves", "outages", "capture_fault")
    )
    step = c["refinedStepSeconds"] if refinement else c["stepSeconds"]
    seed = int(c["seeds"][0])
    records, rows = [], []
    for hours in horizons:
        for profile in profiles:
            environment = DockEnvironment(passage, c, hours, seed, profile)
            weather = [
                dict(
                    timeS=t,
                    **vars(environment.at(t)),
                    waves=environment.waves(t),
                    charger=environment.charger_available(t),
                    latch=environment.latch_available(t),
                )
                for t in range(0, int(hours * 3600), 3600)
            ]
            (directory / f"weather-{hours:g}-{profile}.json").write_text(
                json.dumps(weather), encoding="utf-8"
            )
            for task in ("station", "transect"):
                for identity, concept in selected.items():
                    facts = simulate_docked(
                        c,
                        concept,
                        passage,
                        environment,
                        task=task,
                        hours=hours,
                        step=step,
                    )
                    name = f"run-{len(rows) + 1:03d}"
                    (directory / (name + ".json")).write_text(
                        json.dumps(facts, allow_nan=False), encoding="utf-8"
                    )
                    bindings = {
                        k: facts[k]
                        for k in (
                            "horizonS",
                            "opportunityS",
                            "longestGapS",
                            "circuits",
                            "scheduledCircuits",
                            "motorWh",
                            "minimumWh",
                            "termination",
                            "gridWh",
                            "dockedS",
                            "successfulCaptures",
                            "failedCaptures",
                            "combinedThrustS",
                            "completedObservationCircuits",
                        )
                    }
                    bindings["configuration"] = (
                        f"{identity}; {CONFIGURATION}; {task}; {profile}; seed={seed}; stepS={step}"
                    )
                    recording = model.record_run(
                        ASSESSMENT,
                        named_arguments=bindings,
                        into=f"MonitoringRun{len(rows) + 1:03d}",
                    )
                    if recording.skipped or not recording.records:
                        raise RuntimeError(
                            "Native recording incomplete: " + str(recording.reasons)
                        )
                    records.append(recording.source)
                    rows.append(
                        dict(
                            run=name,
                            modality=identity.rsplit("::", 1)[1],
                            task=task,
                            profile=profile,
                            hours=hours,
                            stepS=step,
                            **bindings,
                        )
                    )
                    print(
                        f"{name} {rows[-1]['modality']} {task} {profile} {hours:g} h: {facts['circuits']} circuits; {facts['successfulCaptures']} captures; {facts['motorWh']:.1f} motor Wh; {facts['termination']}",
                        flush=True,
                    )
    (directory / "records.sysml").write_text(
        "\n".join(records), encoding="utf-8", newline="\n"
    )
    recorded = parse_model(
        tuple(snapshot) + ((str(directory / "records.sysml"), "\n".join(records)),),
        strict=True,
    )
    if recorded.diagnostics:
        raise RuntimeError("Native recorded model has diagnostics")
    with (directory / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    validate(hashes)
    provenance = dict(
        configuration=CONFIGURATION,
        runtimeRevision=REVISION,
        modelHash=model.hash,
        sourceHashes=hashes,
        seed=seed,
        weatherOffsetHours=c["weatherStartHours"][-1],
        horizonsHours=horizons,
        profiles=profiles,
        stepSeconds=step,
        physicalEvidenceAccepted=False,
        scope="Synthetic dock cycles and mean-force sensitivity; no scientific-data acceptance, local probability or installed-vessel qualification.",
        numericalKernels=[
            kernel.provenance()
            for kernel in (
                dock_capture,
                dock_power,
                dock_propulsion,
                dock_return,
                wave_screen,
                monitoring_opportunity,
            )
        ],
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
    """Run the requested campaign without overwriting retained evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--quick", action="store_true")
    options.add_argument("--refinement", action="store_true")
    args = parser.parse_args()
    run(args.output, quick=args.quick, refinement=args.refinement)


if __name__ == "__main__":
    main()
