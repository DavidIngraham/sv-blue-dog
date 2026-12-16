"""Paired wave/apparent-wind operating maps and persistent dock-cycle studies.

Each result retains its native OpenSysML AnalysisResult report and input bindings.
Raw diagnostics, exact model/driver sources and native kernel identities accompany it.
No physical probability, flux value or installed-vessel qualification is inferred.
"""

import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np
from sysml_python import execution_session

from ..environment.trajectories import Weather
from ..evidence.records import source_hashes, validate
from ..generated import (
    monitoring_aero,
    monitoring_balance,
    monitoring_dispersion,
    monitoring_lateral,
    monitoring_propeller_retention,
    impedance_term,
    wave_screen,
)
from ..model.install import REVISION
from ..model.runtime import ROOT, analysis_values, load_model, source_files
from ..studies.runner import _native_report
from .dock_monitoring import simulate_docked
from .dock_study import concepts
from .engine import mission_inputs
from .monitoring_study import DRIVERS
from .wave_monitoring import WavePropulsion

CONFIGURATION = "BlueDogWaveMonitoringConfiguration::Inputs"
OPERATING_FIELDS = (
    "waterSpeedMps",
    "groundProgressMps",
    "requestedSpeedMps",
    "motorW",
    "sailN",
    "motorN",
    "maximumTiltRad",
    "maximumAccelerationMps2",
    "minimumHullClearanceM",
    "propellerRetention",
    "modelCovered",
    "observationEligible",
    "forceResidualN",
)
CYCLE_FIELDS = (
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
SOURCES = (
    *DRIVERS,
    "tools/boat_analysis/mission/dock_monitoring.py",
    "tools/boat_analysis/mission/dock_study.py",
    "tools/boat_analysis/mission/wave_monitoring.py",
    "tools/boat_analysis/mission/wave_monitoring_study.py",
    "tools/boat_analysis/mission/wave_monitoring_plot.py",
    "tools/boat_analysis/environment/motion.py",
    "tools/boat_analysis/environment/surface.py",
    "reviews/dock_monitoring/run_campaign.py",
    "reviews/wave_monitoring/run_campaign.py",
    "tools/boat_analysis/studies/runner.py",
)


def configuration():
    """Read all common and extended study values from the native model."""
    return (
        analysis_values("BlueDogMonitoringConfiguration::Inputs")
        | analysis_values("BlueDogDockConfiguration::Inputs")
        | analysis_values(CONFIGURATION)
    )


class ConstantWaveEnvironment:
    """A repeatable mechanism experiment, not a seasonal weather realization.

    Solar is disabled so shore-energy accounting is transparent. Charger and
    capture remain available; prior dock fault campaigns retain their own scope.
    """

    def __init__(self, wind, bearing, current, height, period, wave_to):
        self.state = Weather(bearing, wind, current, 0)
        self.trains = [(height, period, wave_to)] if height else []

    def at(self, seconds):
        """Return immutable constant environmental magnitudes."""
        return self.state

    def waves(self, seconds):
        """Return local wave height, earth-frame period and propagation bearing."""
        return self.trains

    def charger_available(self, seconds):
        """The shore supply remains available in this mechanism experiment."""
        return True

    def latch_available(self, seconds):
        """The latch remains available; modeled pose/weather limits still apply."""
        return True

    def sensor_available(self, seconds):
        """Presence is true; wave-motion eligibility is assessed separately."""
        return True


def cases(c, mode):
    """Yield model-owned factors with explicit quadrature/sensitivity variants."""
    if mode == "map":
        winds = [
            (w, b)
            for w in c["windSpeedsMps"]
            for b in (c["windFromDegrees"][:1] if w == 0 else c["windFromDegrees"])
        ]
        seas = [
            (h, p)
            for h in c["waveHeightsM"]
            for p in (c["wavePeriodsS"][-1:] if h == 0 else c["wavePeriodsS"])
        ]
        variants = [("nominal", {})]
    else:
        winds = [
            (w, b) for w in c["windSpeedsMps"][1:] for b in c["windFromDegrees"][:2]
        ]
        seas = [(c["waveHeightsM"][2], p) for p in c["wavePeriodsS"][1:]]
        variants = [("nominal", {})]
        if mode == "refinement":
            variants = [("phase_refined", {"phases": int(c["refinedPhaseCount"])})]
        elif mode == "sensitivity":
            variants = [("motion_off", {"motion_enabled": False})]
            for name, key in (
                ("response_scale", "responseScales"),
                ("damping_scale", "dampingScales"),
                ("aero_scale", "aeroScales"),
            ):
                variants.extend(
                    (f"{name}_{value:g}", {name: value})
                    for value in c[key]
                    if value != 1
                )
            variants.extend(
                (f"rig_drag_{value:g}", {"rig_drag_factor": value})
                for value in c["rigDragFactors"]
                if value != c["rigDragFactors"][1]
            )
    for (wind, bearing), (height, period), (
        variant,
        options,
    ), task, current in itertools.product(
        winds,
        seas,
        variants,
        ("upriver", "downriver", "station"),
        c["currentSpeedsMps"],
    ):
        yield (
            dict(
                windMps=wind,
                windFromDeg=bearing,
                waveHeightM=height,
                wavePeriodS=period,
                variant=variant,
                task=task,
                currentMps=current,
            ),
            options,
        )


@execution_session()
def run(directory, *, mode="map", limit=None):
    """Write a new evidence campaign; refuse overwrites and stale source identity."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    c, model = configuration(), load_model()
    selected = concepts(model)
    hashes = source_hashes(SOURCES)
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
    rows = []

    def record(facts, metadata, assessment, fields):
        name = f"run-{len(rows) + 1:03d}"
        identity = f"{CONFIGURATION}; " + json.dumps(metadata, sort_keys=True)
        bindings = {key: facts[key] for key in fields} | {"configuration": identity}
        result = model.run_analysis(assessment, named_arguments=bindings)
        if result.diagnostics or not result.verdicts or not result.satisfied:
            raise RuntimeError("Native assessment did not pass: " + str(result))
        report = _native_report(result)
        report.pop("instances")
        (directory / (name + ".json")).write_text(
            json.dumps(
                dict(
                    metadata=metadata,
                    facts=facts,
                    assessment=assessment,
                    bindings=bindings,
                    nativeAssessment=report,
                ),
                allow_nan=False,
            ),
            encoding="utf-8",
        )
        rows.append(dict(run=name, **metadata, **bindings))
        print(
            name,
            metadata,
            {
                k: facts[k]
                for k in (
                    "motorW",
                    "modelCovered",
                    "observationEligible",
                    "circuits",
                    "termination",
                )
                if k in facts
            },
            flush=True,
        )

    if mode in ("cycles", "cycle_refinement"):
        passage = mission_inputs()
        # All values are members of the native sweep. Straight reach makes the
        # two travel directions explicit; no tacking or wind-routing optimizer.
        scenarios = np.asarray(c["cycleCases"]).reshape(-1, 4).tolist()
        if mode == "cycle_refinement":
            scenarios = scenarios[1:3]
        step = (
            c["refinedStepSeconds"]
            if mode == "cycle_refinement"
            else c["cycleStepSeconds"]
        )
        for wind, bearing, height, period in scenarios:
            env = ConstantWaveEnvironment(
                wind, bearing, c["cycleCurrentMps"], height, period, c["waveToDegrees"]
            )
            for task in ("transect", "station"):
                for identity, concept in selected.items():
                    solver = WavePropulsion(c)
                    facts = simulate_docked(
                        c,
                        concept,
                        passage,
                        env,
                        task=task,
                        hours=c["cycleHours"],
                        step=step,
                        propulsion=solver,
                    )
                    metadata = dict(
                        modality=identity.rsplit("::", 1)[1],
                        task=task,
                        windMps=wind,
                        windFromDeg=bearing,
                        waveHeightM=height,
                        wavePeriodS=period,
                        variant=mode,
                        hours=c["cycleHours"],
                        stepS=step,
                        currentMps=c["cycleCurrentMps"],
                    )
                    record(
                        facts, metadata, "BlueDogDockAnalysis::Assessment", CYCLE_FIELDS
                    )
    else:
        for index, (case, options) in enumerate(cases(c, mode)):
            if limit is not None and index >= limit:
                break
            solver = WavePropulsion(
                c, **{k: v for k, v in options.items() if k != "rig_drag_factor"}
            )
            heading = math.pi if case["task"] == "downriver" else 0.0
            desired = 0 if case["task"] == "station" else c["surveySpeedMps"]
            current = np.array([-case["currentMps"], 0.0])
            requested = desired - float(
                current @ [math.cos(heading), math.sin(heading)]
            )
            state = Weather(case["windFromDeg"], case["windMps"], case["currentMps"], 0)
            trains = [(case["waveHeightM"], case["wavePeriodS"], c["waveToDegrees"])]
            for identity, concept in selected.items():
                rig = (
                    options.get("rig_drag_factor", concept["rigDragFactor"])
                    if concept["sail"]
                    else concept["rigDragFactor"]
                )
                facts = solver.solve(
                    requested,
                    heading,
                    state,
                    current,
                    trains,
                    concept["sail"],
                    rig,
                )
                if (
                    mode == "map"
                    and case["waveHeightM"] == 0.8
                    and case["wavePeriodS"] == 5
                    and case["windMps"] == 8
                    and case["windFromDeg"] == 270
                    and case["currentMps"] == 0.8
                ):
                    facts["phaseSamples"] = solver.at_speed(
                        facts["waterSpeedMps"],
                        heading,
                        state.wind_mps,
                        state.wind_from_deg,
                        current,
                        trains,
                        concept["sail"],
                        rig,
                        trace=True,
                    )["phaseSamples"]
                record(
                    facts,
                    case | dict(modality=identity.rsplit("::", 1)[1], **options),
                    "BlueDogWaveMonitoringAnalysis::Assessment",
                    OPERATING_FIELDS,
                )
    if not rows:
        raise ValueError("Empty campaign")
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (directory / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    validate(hashes)
    if mode == "map" and limit is None:
        from .wave_monitoring_plot import comparison_plot

        comparison_plot(rows, directory)
    provenance = dict(
        configuration=CONFIGURATION,
        runtimeRevision=REVISION,
        modelHash=model.hash,
        sourceHashes=hashes,
        mode=mode,
        assessmentTransport="OpenSysML AnalysisResult; replay each saved binding against model-snapshot.json",
        limit=limit,
        physicalEvidenceAccepted=False,
        scope="Paired regular-wave mechanism sensitivity; uncalibrated response/aero/immersion. No probability, physical selection or accepted science data.",
        numericalKernels=[
            k.provenance()
            for k in (
                monitoring_aero,
                monitoring_balance,
                monitoring_dispersion,
                monitoring_lateral,
                monitoring_propeller_retention,
                impedance_term,
                wave_screen,
            )
        ],
        files={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.iterdir()
            if p.is_file()
        },
    )
    (directory / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    return rows


def main():
    """Run map, phase refinement, parameter sensitivity or persistent cycles."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--mode",
        choices=("map", "refinement", "sensitivity", "cycles", "cycle_refinement"),
        default="map",
    )
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    run(args.output, mode=args.mode, limit=args.limit)


if __name__ == "__main__":
    main()
