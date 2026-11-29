"""Register stock OpenSysML tools and bind a verified prepared source snapshot.

Manifests and invocation snapshots are generated under the user's private cache,
outside the model workspace. They contain transport configuration and native parse
inputs, never engineering defaults or acceptance decisions. Native tool calls use
the pinned object protocol and preserve its failure and result semantics.
"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from .install import REVISION

ROOT = Path(__file__).resolve().parents[3]

# Wire names mirror ToolVariable declarations. The native runtime checks every
# returned name and multiplicity; none of these entries defines an engineering value.
MISSION_VARIABLES = (
    "surface_maximumSignificantHeightM",
    "surface_maximumAddedResistanceN",
    "surface_minimumSpeedRetention",
    "surface_sampleSeconds",
    "surface_sampleSpeedRetention",
    "surface_clearanceSampleIndices",
    "surface_sampleWingClearanceM",
    "command_incomplete_schedule_indices",
    "command_incomplete_schedule_turn",
    "command_scheduled_indices",
    "command_scheduled_turn",
    "command_scheduled_applied_seconds",
    "command_scheduled_complete_seconds",
    "energy_mainStoredWh",
    "energy_recoveryStoredWh",
    "energy_recoveryInitialWh",
    "energy_recoveryStandbyW",
    "navigation_filtered_candidates",
    "maneuver_model",
    "maneuver_physical_validation",
    "maneuver_delta_deg",
    "maneuver_interval_seconds",
    "maneuver_speed_mps",
    "maneuver_turn_rate_deg_s",
    "maneuver_target_speed_mps",
    "command_record_indices",
    "command_status",
    "command_interrupted_indices",
    "command_interrupted_seconds",
    "command_interrupted_reasons",
    "command_completed_indices",
    "command_completed_seconds",
    "consequence_termination",
    "observation_sample_seconds",
    "overrideStoredEnergy",
    "storedEnergyWh",
    "recovery_position_m",
    "scenario",
    "expectedModelHash",
    "snapshot",
    "executedModelHash",
    "outcome",
    "cause",
    "elapsed_seconds",
    "minimum_energy_wh",
    "distance_m",
    "physically_validated",
    "outside_performance_coverage_seconds",
    "history_time_s",
    "history_x_m",
    "history_y_m",
    "history_energy_wh",
    "history_mode",
    "history_communications_available",
    "crossing_directions",
    "crossing_names",
    "crossing_seconds",
    "event_kinds",
    "cycle_seconds",
    "cycle_abort_latched",
    "cycle_sailing_permitted",
    "cycle_qualification_lost",
    "recovery_outcome",
    "cycle_capsized",
    "cycle_reserve_threatened",
    "cycle_gate_scoring_permitted",
    "cycle_mode",
    "exclusion_track_distances_m",
)


def registry_directory():
    """Return a checkout/interpreter-specific cache outside the workspace."""
    identity = hashlib.sha256(
        (str(ROOT.resolve()) + "\n" + sys.executable).encode()
    ).hexdigest()[:20]
    directory = Path.home() / ".cache/bluedog/opensysml-tools" / identity
    if directory.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Native tool registry must be outside the workspace")
    return directory


def _write_private(path, data):
    """Atomically create an owner-only generated artifact, reusing identical bytes."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != "nt":
        path.parent.chmod(0o700)
    if path.exists() and path.read_bytes() == data:
        if os.name != "nt":
            path.chmod(0o600)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        if os.name != "nt":
            temporary.chmod(0o600)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def tool_environment():
    """Prepare the project registry; respect an explicitly selected external registry.

    The service reads its registry only at startup. An existing OPENSYSML_TOOLS
    override is preserved and must contain the project's generated manifest if
    its caller wants to execute the mission tool. The timeout remains overridable.
    """
    directory = registry_directory()
    entry = dict(
        toolName="BlueDogMissionSimulator",
        version="1",
        executable=sys.executable,
        variables=list(MISSION_VARIABLES),
        invocation=tool_invocation("native_tool"),
    )
    _write_private(
        directory / "mission.json", (json.dumps(entry, indent=2) + "\n").encode()
    )
    for tool_name, module, variables in (
        (
            "BlueDogSurfaceNumerics",
            "surface_native_tool",
            (
                "recordNames",
                "recordValues",
                "pointHeightsM",
                "motionCovered",
                "motionContact",
                "covered",
                "speedMps",
                "powerW",
                "seenCount",
                "wakeCount",
            ),
        ),
        (
            "BlueDogMeasurements",
            "measurement_native_tool",
            (
                "averageBusW",
                "observedPeakBusW",
                "maximumPowerSampleGapS",
                "maximumObservedLatencyS",
                "latencyP95S",
                "targetPresentFrames",
                "missedFrames",
                "missFraction",
                "incrementalBusW",
                "remainingCandidateWh",
                "fixedPassageCapacityLowerBoundWh",
                "physicalQualification",
                "hardwareSelected",
                "evidenceType",
            ),
        ),
        (
            "BlueDogManeuverGeometry",
            "maneuver_native_tool",
            (
                "positionX",
                "positionY",
                "waterVelocityX",
                "waterVelocityY",
                "headingHistory",
                "turnRateHistory",
                "turningHistory",
                "completionSeconds",
                "contactCollision",
            ),
        ),
        (
            "BlueDogDriftIntegration",
            "recovery_native_tool",
            (
                "termination",
                "seconds",
                "energyWh",
                "positionM",
                "collision",
                "clearanceViolated",
                "energyExhausted",
            ),
        ),
        (
            "BlueDogRecoveryPlan",
            "recovery_native_tool",
            ("planExists", "seconds", "reserveWh"),
        ),
        (
            "BlueDogRecoveryIntegration",
            "recovery_native_tool",
            (
                "outcome",
                "destination",
                "seconds",
                "energyWh",
                "positionM",
                "collision",
                "clearanceViolated",
            ),
        ),
        (
            "BlueDogNavigationIntegration",
            "navigation_native_tool",
            (
                "contactCounts",
                "deliveredFactCounts",
                "deliveredFactNames",
                "deliveredFactValues",
                "allowed",
                "memory",
                "approvalCounts",
                "trackedApproval",
                "vesselStatusGaps",
                "traceCounts",
                "trajectoryClear",
                "directClear",
            ),
        ),
        (
            "BlueDogTrafficGeometry",
            "geometry_native_tool",
            ("collision", "safe", "forecastPenalty"),
        ),
        (
            "BlueDogObservations",
            "perception_native_tool",
            (
                "contactCounts",
                "contactClearanceM",
                "truthClearanceM",
                "nextBoundarySeconds",
                "sampleCounts",
                "providerClearanceAllowanceM",
                "contactNames",
                "contactActorIndices",
                "contactQuerySeconds",
                "contactXYM",
                "truthXYM",
                "contactBeamM",
                "traceSampleSeconds",
                "traceDeliverySeconds",
                "traceNames",
                "traceDistanceM",
            ),
        ),
    ):
        entry = dict(
            toolName=tool_name,
            version="1",
            executable=sys.executable,
            variables=[
                "scenario",
                "snapshot",
                "expectedModelHash",
                "executedModelHash",
                *variables,
            ],
            invocation=tool_invocation(module),
        )
        _write_private(
            directory / (tool_name + ".json"),
            (json.dumps(entry, indent=2) + "\n").encode(),
        )
    return {
        "OPENSYSML_TOOLS": os.environ.get("OPENSYSML_TOOLS", str(directory)),
        "OPENSYSML_TOOL_TIMEOUT": os.environ.get("OPENSYSML_TOOL_TIMEOUT", "180s"),
    }


def tool_invocation(module):
    """Declare the numerical entry point and Windows runtime/toolchain locations.

    Stock ToolExecution deliberately filters its child environment. Its default
    HOME/TMPDIR allowance does not cover Windows Python's USERPROFILE or the
    system, temporary and MSVC-discovery directories. Export only these named
    platform locations, never the caller's full environment or credentials.
    """
    environment = {}
    if os.name == "nt":
        for name in (
            "USERPROFILE",
            "SystemRoot",
            "TEMP",
            "TMP",
            "LOCALAPPDATA",
            "APPDATA",
            "ProgramFiles",
            "ProgramFiles(x86)",
            "ProgramW6432",
            "COMSPEC",
            "ProgramData",
        ):
            if name in os.environ:
                environment[name] = os.environ[name]
        # The pinned C exporter emits GNU C extensions, unsupported by MSVC.
        # An explicit compiler takes precedence over the private desktop setup.
        cached = (
            Path.home()
            / ".cache/bluedog/toolchains/w64devkit-2.10.0/w64devkit/bin/gcc.exe"
        )
        compiler = os.environ.get("CC") or shutil.which("gcc")
        if compiler or cached.is_file():
            environment["CC"] = compiler or str(cached)
            environment["PATH"] = (
                str(Path(environment["CC"]).parent)
                + os.pathsep
                + os.environ.get("PATH", "")
            )
    return dict(
        args=["-m", "tools.boat_analysis.mission." + module],
        cwd=str(ROOT),
        stdin="json",
        env=environment,
    )


def execution_arguments(model):
    """Bind the exact native parse snapshot as tool context, not scenario inputs.

    Only models parsed through the repository's native loader have a recorded
    snapshot. Counterfactual or stale snapshots remain identifiable; the tool
    rejects them when they differ from its prepared on-disk inputs.
    """
    from .runtime import model_snapshot

    snapshot = model_snapshot(model)
    record = dict(
        runtimeRevision=REVISION,
        modelHash=model.hash,
        sources=[dict(name=name, content=text) for name, text in snapshot],
    )
    data = (json.dumps(record, ensure_ascii=False) + "\n").encode()
    identity = hashlib.sha256(data).hexdigest()
    path = registry_directory() / "snapshots" / (identity + ".json")
    _write_private(path, data)
    return dict(executionModelHash=model.hash, executionSnapshot=str(path))


def verified_snapshot(path, expected_hash):
    """Require matching native revision, model hash and complete prepared sources.

    The external numerical adapters consume prepared on-disk contracts. Therefore
    an unsaved mutation or stale snapshot is an explicit error, never a reason to
    silently run the current disk model in place of the caller's model.
    """
    from .runtime import load_model, source_files

    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if (
        record.get("runtimeRevision") != REVISION
        or record.get("modelHash") != expected_hash
    ):
        raise ValueError("External execution snapshot identity differs from its caller")
    supplied = tuple((row["name"], row["content"]) for row in record["sources"])
    current = tuple((str(p), p.read_text(encoding="utf-8")) for p in source_files())
    if supplied != current:
        raise ValueError(
            "External execution requires the same prepared on-disk model snapshot; save and prepare the supplied model first"
        )
    model = load_model()
    if model.hash != expected_hash:
        raise ValueError("External execution native model hash differs from its caller")
    return model
