"""Decode immutable study records into native-observation projection bindings.

This module copies observations and preserves missing samples. It does not
evaluate engineering margins, residual tolerances, qualification or readiness.
The bindings serve native authoring and archive-to-model transport checks; SysML
owns all screening expressions and independent expectations.
"""

from dataclasses import dataclass
import hashlib

from .records import ROOT, BASELINE, CURRENT, AERODYNAMIC_REFERENCE, run_record
from .continuation import compatible_stages


@dataclass(frozen=True)
class Projection:
    """One immutable source and its named scalar/column observation bindings.

    Node paths are relative native part names. Values are unmodified JSON
    scalars, homogeneous columns, or None for an absent optional observation.
    Source digests identify archived bytes, independently of current model inputs.
    """

    name: str
    namespace: str
    source: str
    sha256: str
    nodes: dict


def projection(name, namespace, directory, filename, nodes):
    """Attach immutable record provenance to decoded observation columns."""
    path = directory / filename
    return Projection(
        name,
        namespace,
        path.relative_to(ROOT).as_posix(),
        hashlib.sha256(path.read_bytes()).hexdigest(),
        nodes,
    )


def curve_columns(curve):
    """Preserve all sample angles and the sparse successful/failed observations."""
    points = curve["points"]
    successful = [point for point in points if "failure" not in point]
    return {
        "heels": [point["heel_deg"] for point in points],
        "failedHeels": [point["heel_deg"] for point in points if "failure" in point],
        "successfulHeels": [point["heel_deg"] for point in successful],
        "massResiduals": [point["mass_residual_kg"] for point in successful],
        "pitchTorques": [point["pitch_torque_Nm"] for point in successful],
        "failedEquilibria": curve["failedEquilibria"],
        "minimumInteriorRestoring": curve["minimumInteriorRestoring_Nm"],
    }


def replay_projection(label, directory):
    """Decode replay scenarios and curves without applying their acceptance rules."""
    name = "coupled-sizing-replay.json"
    raw = run_record(directory, name)
    nodes = {
        "record": {
            "qualified": raw["qualified"],
            "scenarioNames": [r["scenario"] for r in raw["scenarios"]],
        }
    }
    for index, scenario in enumerate(raw["scenarios"]):
        key = f"scenario{index}"
        cases = scenario["cases"]
        relaxed = [row for row in cases if not row["energyConstraintsEnforced"]]
        nodes[key] = {
            "name": scenario["scenario"],
            "qualified": scenario["qualified"],
            "caseIndices": list(range(len(cases))),
            "curveIndices": list(range(len(scenario["recovery"]))),
            "energyConstraintsEnforced": [
                r["energyConstraintsEnforced"] for r in cases
            ],
            "constrainedAttemptFeasible": [
                r["energyConstrainedAttempt"]["screenFeasible"] for r in relaxed
            ],
            "constrainedAttemptMargins": [
                r["energyConstrainedAttempt"].get("minimumEnergyMargin")
                for r in relaxed
            ],
            "sampledStaticScreensPass": scenario["sampledStaticScreensPass"],
            "numericallyBalanced": scenario["numericallyBalanced"],
            "minimumOperatingMargin": scenario["minimumOperatingMargin"],
            "structuralMargins": list(scenario["structure"].values()),
            "route": scenario["route"],
            "westerlyRoute": scenario["westerlyRoute"],
        }
        for ci, curve in enumerate(scenario["recovery"]):
            nodes[f"{key}/curve{ci}"] = curve_columns(curve)
    return projection(
        f"{label.lower()}-replay-observations",
        f"BlueDogEvidence{label}ReplayObservations",
        directory,
        name,
        nodes,
    )


def recovery_projection(label, directory):
    """Decode ingress curves, keeping density, trim and state with each sample set."""
    name = "coupled-recovery.json"
    raw = run_record(directory, name)
    nodes = {
        "record": {
            "qualified": raw["qualified"],
            "caseIndices": list(range(len(raw["cases"]))),
        }
    }
    for index, curve in enumerate(raw["cases"]):
        nodes[f"curve{index}"] = {
            **curve_columns(curve),
            "density": curve["density_kg_m3"],
            "trim": curve["mast_trim_deg"],
            "wingState": curve["wing_state"],
            "retainedWater": curve["retained_water_kg"],
        }
    return projection(
        f"{label.lower()}-recovery-observations",
        f"BlueDogEvidence{label}RecoveryObservations",
        directory,
        name,
        nodes,
    )


def diagnostic_projection(label, directory):
    """Decode pitch-search coverage and roots; empty diagnostics stay empty."""
    name = "coupled-pitch-diagnostic.json"
    raw = run_record(directory, name)
    nodes = {
        "record": {
            "qualified": raw["qualified"],
            "pitchRange": raw["pitchRange_deg"],
            "caseIndices": list(range(len(raw["cases"]))),
        }
    }
    nodes["record"].update(
        diagnosticDensities=[row["density_kg_m3"] for row in raw["cases"]],
        diagnosticTrims=[row["mast_trim_deg"] for row in raw["cases"]],
        diagnosticHeels=[row["heel_deg"] for row in raw["cases"]],
        diagnosticStates=[row.get("wing_state", "") for row in raw["cases"]],
    )
    for index, row in enumerate(raw["cases"]):
        nodes[f"sample{index}"] = {
            "density": row["density_kg_m3"],
            "trim": row["mast_trim_deg"],
            "heel": row["heel_deg"],
            "wingState": row.get("wing_state"),
            "massResiduals": [r["mass_residual_kg"] for r in row["roots"]],
            "pitchTorques": [r["pitch_torque_Nm"] for r in row["roots"]],
        }
    return projection(
        f"{label.lower()}-pitch-observations",
        f"BlueDogEvidence{label}PitchObservations",
        directory,
        name,
        nodes,
    )


def search_projection(label, directory):
    """Decode optimizer observations; bounds and feasibility remain unevaluated."""
    name = "coupled-sizing-search.json"
    raw = run_record(directory, name)
    fields = {
        "qualified": raw["qualified"],
        "coarseFeasible": raw["coarseFeasible"],
        "maximumResidual": raw["maxEquilibriumResidual"],
        "minimumMargin": raw["minimumMargin"],
        "route": raw["route"],
        "westerlyRoute": raw["westerlyRoute"],
        "designNames": list(raw["design"]),
        "designValues": list(raw["design"].values()),
        "stateIndices": list(range(len(raw["stateRows"]))),
        "scope": raw["scope"],
    }
    for output, source in {
        "budgetPerPhase": "budgetPerPhase",
        "seed": "seedNormalizedDesignAndStates",
        "initial": "feasibilityInitialNormalizedDesignAndStates",
        "resumed": "resumed",
        "routeProfile": "routeProfile",
        "requiresEastProgress": "requiresEastProgress",
        "energyConstraintScope": "energyConstraintScope",
    }.items():
        if source in raw:
            fields[output] = raw[source]
    nodes = {"record": fields}
    for index, (field, bounds) in enumerate(raw.get("designBounds", {}).items()):
        nodes[f"bound{index}"] = {
            "name": field,
            "lower": bounds[0],
            "upper": bounds[1],
            "value": raw["design"][field],
        }
    for index, state in enumerate(raw["stateRows"]):
        nodes[f"state{index}"] = {"values": state}
    return projection(
        f"{label.lower()}-search-observations",
        f"BlueDogEvidence{label}SearchObservations",
        directory,
        name,
        nodes,
    )


def continuation_projection(label, archive):
    """Preserve recorded stages and compatible lineage without re-solving."""
    directory = ROOT / "evidence/runs" / archive
    name = "sizing-continuation.json"
    raw = run_record(directory, name)
    nodes = {
        "record": {
            key: raw[key]
            for key in (
                "qualified",
                "completed",
                "targetReached",
                "smallestFeasibleLengthM",
                "smallestFeasibleZ",
            )
            if key in raw
        }
    }
    for index, stage in enumerate(compatible_stages(directory)):
        nodes[f"stage{index}"] = {
            key: stage[key]
            for key in (
                "lengthM",
                "feasible",
                "maxEquilibriumResidual",
                "minimumMargin",
            )
        }
    nodes["record"]["stageNames"] = [key for key in nodes if key.startswith("stage")]
    if raw.get("seedRestoration"):
        nodes["record"]["seedRestorationFeasible"] = raw["seedRestoration"]["feasible"]
    return projection(
        f"{label.lower()}-continuation-observations",
        f"BlueDogEvidence{label}ContinuationObservations",
        directory,
        name,
        nodes,
    )


def navigation_projection():
    """Copy archived navigation outcomes and summaries without reclassifying them."""
    directory = ROOT / "evidence/runs/2026-10-17-navigation-integration"
    name = "navigation-integration.json"
    raw = run_record(directory, name)
    nodes = {
        "record": {
            "resized": raw["resized"],
            "completeComplianceEstablished": raw["completeComplianceEstablished"],
            "sameBaselineOutcome": [
                r["sameOutcome"] for r in raw["baselineArchiveChecks"]
            ],
        }
    }
    for mode, summary in raw["summary"].items():
        rows = [r for r in raw["runs"] if r["mode"] == mode]
        nodes[mode] = {
            "outcomes": [r["outcome"] for r in rows],
            "causes": [r["cause"] for r in rows],
            "groups": [r["group"] for r in rows],
            "changedSelections": summary["changedSelections"],
            "outcomeNames": list(summary["outcomes"]),
            "outcomeCounts": list(summary["outcomes"].values()),
            "nominalNames": list(summary["nominalOutcomes"]),
            "nominalCounts": list(summary["nominalOutcomes"].values()),
        }
    return projection(
        "navigation-campaign-observations",
        "BlueDogEvidenceNavigationCampaignObservations",
        directory,
        name,
        nodes,
    )


def srr_projection():
    """Preserve the historical desktop replay, including its nonqualification flags."""
    directory = ROOT / "evidence/runs/2026-10-13-srr-readiness"
    name = "srr-readiness.json"
    raw = run_record(directory, name)
    replay = raw["refinedReplay"]
    nodes = {
        "record": {key: raw[key] for key in ("srrApproved", "physicalQualification")},
        "replay": {
            key: replay[key]
            for key in (
                "numericallyBalanced",
                "profileSampledStaticScreensPass",
                "qualified",
            )
        },
        "concept": dict(replay["concept"]),
        "course": {
            key: raw["course"][key]
            for key in (
                "gateClear",
                "pathsClear",
                "bothLegsUseSelectedSpan",
                "avoidUnassessedSpans",
            )
        },
    }
    return projection(
        "srr-replay-observations",
        "BlueDogEvidenceSRRReplayObservations",
        directory,
        name,
        nodes,
    )


def convergence_projection():
    """Copy coefficient samples and recorded differences without recomputing them."""
    name = "wing-convergence.json"
    raw = run_record(AERODYNAMIC_REFERENCE, name)
    nodes = {
        "record": {
            "validated": raw["validated"],
            "tolerances": raw["settings"]["absoluteTolerance"],
            "caseIndices": list(range(len(raw["cases"]))),
        }
    }
    for index, row in enumerate(raw["cases"]):
        nodes[f"sample{index}"] = {
            "reverseChord": row["reverseChord"],
            "beta": row["beta_deg"],
            **row["values"],
        }
    for index, row in enumerate(raw["comparisons"]):
        nodes[f"comparison{index}"] = {
            "reverseChord": row["reverseChord"],
            "beta": row["beta_deg"],
            "comparison": row["comparison"],
            "passesScreen": row["passesScreen"],
            "recordedDifferences": list(row["maxAbsoluteDifference"].values()),
        }
    return projection(
        "convergence-observations",
        "BlueDogEvidenceConvergenceObservations",
        AERODYNAMIC_REFERENCE,
        name,
        nodes,
    )


def projections():
    """Yield the retained study observations selected for native model validation."""
    for label, directory in (("Baseline", BASELINE), ("Bingen", CURRENT)):
        for builder in (
            search_projection,
            replay_projection,
            recovery_projection,
            diagnostic_projection,
        ):
            yield builder(label, directory)
    for label, directory in (
        ("Original", "2026-10-12-continuation"),
        ("Restored", "2026-10-12-appendage-credibility"),
        ("Finite", "2026-10-12-finite-passage"),
    ):
        yield continuation_projection(label, directory)
    yield navigation_projection()
    yield srr_projection()
    yield convergence_projection()
