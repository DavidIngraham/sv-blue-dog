"""Expose unjudged numerical surface observations to native analysis cases.

SysML owns the synthetic operating state, configuration references, requested
fields, prescribed response rows and acceptance objectives. This provider retains
polar interpolation, strip/cycle quadrature and rigid-body geometry. Record names
and values transport the existing providers' numeric mappings, in the requested
order or lexical order for a complete record. They define no new engineering
result types. The native caller records the exact source identity.
"""

import json
import sys

import numpy as np

from .native_tool import protocol_value, scenario_values
from ..model.external_tools import verified_snapshot


class PrescribedResponse:
    """Transport model-authored fixed response samples into the cycle integrator.

    Pose rows contain heave, pitch, roll, heave rate, pitch rate and roll rate in
    metres/radians/seconds. They are a declared synthetic response, independent
    of amplitude, speed and heading, not a hydrodynamic response solver. Phase,
    wave number and encounter frequency come from the native fixture. Sampling
    refuses a different period or row count; no interpolation is supplied here.
    """

    def __init__(self, values):
        self.policy = dict(settings=values["settings"], speeds=values["speeds"])
        self.meta = dict(cg=values["cgM"], draftM=values["draftM"])
        self.period = values["periodS"]
        self.error = values["meshError"]
        phases, poses = values["phaseRad"], values["poseValues"]
        wave_numbers, frequencies = values["waveNumberM"], values["encounterRadS"]
        if (
            not phases
            or len(poses) != 6 * len(phases)
            or not len(phases) == len(wave_numbers) == len(frequencies)
        ):
            raise ValueError(
                "Prescribed response requires aligned complete six-component poses"
            )
        self.rows = list(
            zip(
                np.asarray(poses).reshape(-1, 6),
                phases,
                wave_numbers,
                frequencies,
                strict=True,
            )
        )

    def mesh_error(self, *arguments):
        """Return the declared synthetic mesh observation, without a convergence claim."""
        return self.error

    def samples(self, amplitude, period, speed, direction, count):
        """Yield fresh pose arrays for the declared fixed response sampling contract."""
        if period != self.period or count != len(self.rows):
            raise ValueError(
                "Prescribed response period/count differs from native rows"
            )
        for pose, phase, wave_number, frequency in self.rows:
            yield pose.copy(), phase, wave_number, frequency


def operating_record(model, values, *, typed=False):
    """Run existing force providers with model-owned arrays or equivalent typed records.

    Vector order is the prepared Design, Parameters, OperatingState,
    MassProperties and HydroState contract. Polar inputs use named record fields.
    Current design values are never read from archived test results.
    """
    from sysml_python.records import from_array
    from tools.boat_analysis.generated import (
        Design,
        OperatingState,
        AeroCoefficients,
        MassProperties,
        HydroState,
    )
    from tools.boat_analysis.model.vessel import CoupledModel
    from tools.boat_analysis.model.surface import SurfaceOperation
    from tools.boat_analysis.model.wave_performance import WaveAveragedOperation

    vessel = CoupledModel()
    design, parameters, state, mass, hydro = (
        values[name]
        for name in ("design", "parameters", "operatingState", "mass", "hydro")
    )
    design_record = from_array(Design, design)
    state_record = from_array(OperatingState, state)
    aero = vessel.polar.evaluate(
        design_record.sail_AR, design_record.camber_scale, state_record.incidence_deg
    )
    if typed:
        design, state = design_record, state_record
        aero, mass, hydro = (
            from_array(kind, value)
            for kind, value in zip(
                (AeroCoefficients, MassProperties, HydroState),
                (aero, mass, hydro),
                strict=True,
            )
        )
    if values["operation"] == "legacy":
        return dict(
            vessel.operation(
                design=design,
                parameters=parameters,
                state=state,
                aero=aero,
                mass=mass,
                hydro=hydro,
            )
        )
    if values["operation"] == "surface":
        provider = SurfaceOperation(
            vessel.operating_contract,
            vessel.polar,
            values["windPolicy"],
            shear=values["shear"],
        )
        return provider.evaluate(
            design,
            parameters,
            state,
            aero,
            mass,
            hydro,
            motion=values["motion"] or None,
            motion_origin=values["motionOriginM"],
        )
    if values["operation"] == "wave":
        response = PrescribedResponse(
            scenario_values(model, values["responseConfiguration"])
        )
        provider = WaveAveragedOperation(
            vessel.operating_contract,
            vessel.polar,
            values["windPolicy"],
            response,
            values["waveHeightM"],
            values["wavePeriodS"],
            values["waveWindAngleRad"],
        )
        return provider.evaluate(design, parameters, state, aero, mass, hydro)
    raise ValueError("Unknown native numerical surface operation")


def observe_surface(model, identity, *, typed=False):
    """Evaluate one native fixture, returning numeric records and raw point heights.

    Empty requestedFields returns the complete numeric provider mapping in
    lexical order. Otherwise every requested field is mandatory. Heights are
    metres; the existing record field names retain their production SI contracts.
    motionCovered is empty when no prescribed-motion observation was requested.
    Cache/wake-history operations instead return aligned covered/speedMps columns,
    with wave-cache-only power and wake-only seen/active counts. Their force and
    point-motion columns remain empty, preserving absent observations explicitly.
    """
    values = scenario_values(model, identity)
    environment = dict(covered=[], speedMps=[], powerW=[], seenCount=[], wakeCount=[])
    if values["operation"] in {"calmCache", "waveCache", "wakeHistory"}:
        from .environment_records import observe_environment

        return dict(
            recordNames=[],
            recordValues=[],
            pointHeightsM=[],
            motionCovered=[],
            motionContact=[],
            **observe_environment(model, values),
        )
    heights, covered, contact = [], [], []
    if values["operation"] == "motion":
        from tools.boat_analysis.environment.motion import MotionResponse, point_motion

        columns = values["trains"]
        if len(columns) % 4:
            raise ValueError(
                "Wave trains require amplitude/wave-number/frequency/direction groups"
            )
        trains = [columns[i : i + 4] for i in range(0, len(columns), 4)]
        response = MotionResponse(values["motionPolicy"])
        record = response.clearance(trains, values["geometry"])
        covered = [record.pop("motionCovered")]
        contact = [record.pop("contactScreen")]
        heights = [
            float(point_motion(values["observationPointM"], pose)[0][2])
            for pose, _ in response.samples(trains)
        ]
    else:
        record = operating_record(model, values, typed=typed)
    names = values["requestedFields"] or sorted(record)
    if len(names) != len(set(names)):
        raise ValueError("Requested surface fields must be unique")
    return dict(
        recordNames=list(names),
        recordValues=[float(record[name]) for name in names],
        pointHeightsM=heights,
        motionCovered=covered,
        motionContact=contact,
        **environment,
    )


def run_surface(identity, snapshot, expected_model_hash):
    """Execute under the caller's exact snapshot and recheck provenance afterward."""
    model = verified_snapshot(snapshot, expected_model_hash)
    result = observe_surface(model, identity)
    verified_snapshot(snapshot, expected_model_hash)
    return dict(executedModelHash=model.hash, **result)


def main():
    """Handle one stock native tool request; failures provide no invented outputs."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogSurfaceNumerics"
            or request.get("uri") != "bluedog://surface/numerics"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native surface request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Surface scenario and snapshot identities must be unitless strings"
            )
        result = run_surface(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        reply = {
            "outputs": {name: protocol_value(value) for name, value in result.items()}
        }
        text = json.dumps(reply, allow_nan=False)
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
