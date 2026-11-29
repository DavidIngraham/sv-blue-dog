"""Transport native environmental fixtures to numerical providers and mission runs.

SysML owns cache nodes, query sequences, prescribed observations and objectives.
This module reshapes aligned columns; interpolation, geometry and numerical wave
evaluation remain in their existing providers. Returned observations carry no
engineering verdict. Speeds use m/s, coordinates metres, times seconds, power W.
"""

from types import SimpleNamespace

import numpy as np


def wave_cache_from_columns(values):
    """Decode model-owned cache nodes without generating or extrapolating a node.

    Parallel node columns describe wind, significant height, period, relative wave
    direction, power and support. Counts partition flattened x/y velocity pairs.
    Every node currently requires the five points consumed by WavePerformance.
    Missing/extra fields, repeated keys or incomplete columns fail explicitly.
    """
    fields = ("windMps", "heightM", "periodS", "directionDeg", "powerW", "supported")
    if set(values) != {*fields, "velocityNodeCounts", "velocityXYMps", "scope"}:
        raise ValueError("Wave cache requires complete native node/hull/scope columns")
    counts, xy = values["velocityNodeCounts"], values["velocityXYMps"]
    if any(type(n) is not int or n != 5 for n in counts) or len(xy) != 2 * sum(counts):
        raise ValueError("Wave cache requires complete five-point velocity hulls")
    nodes, offset, keys = [], 0, set()
    for wind, height, period, direction, power, supported, count in zip(
        *(values[name] for name in fields), counts, strict=True
    ):
        key = (wind, height, period, direction)
        if key in keys or type(supported) is not bool:
            raise ValueError("Wave cache requires unique nodes and Boolean support")
        keys.add(key)
        coordinates = xy[offset : offset + 2 * count]
        offset += 2 * count
        nodes.append(
            dict(
                wind=wind,
                height=height,
                period=period,
                direction=direction,
                powerW=power,
                supported=supported,
                velocities=list(zip(coordinates[::2], coordinates[1::2], strict=True)),
            )
        )
    return dict(nodes=nodes, scope=values["scope"])


class PrescribedSurface:
    """Supply fixed model-authored observations, explicitly without wave dynamics.

    Components are flat height/period/propagation-degree triples. Seen actor indices
    are bookkeeping identities. Each evaluation returns fresh diagnostic mappings
    and the prescribed output speed with the requested scalar/array shape. This
    deliberate provider hypothesis can expose consumer wiring errors; it is not a
    physical wave model and never evaluates acceptance.
    """

    def __init__(self, values):
        from tools.boat_analysis.generated import wave_screen

        values = dict(values)
        components = values.pop("componentValues")
        if len(components) % 3:
            raise ValueError("Prescribed surface components require complete triples")
        self.components = [components[i : i + 3] for i in range(0, len(components), 3)]
        self.seen = set(values.pop("seenActorIndices"))
        self.output_speed = values.pop("outputSpeedMps")
        if set(values) != {
            "significantHeightM",
            "addedResistanceN",
            "speedRetention",
            "contactScreen",
            "covered",
        }:
            raise ValueError(
                "Prescribed surface requires exactly the declared diagnostics"
            )
        self.record = values
        self.diagnostics = []
        self.kernel = wave_screen

    def update(self, seconds, position, current):
        """Retain the declared constant components across mission observations."""

    def evaluate(self, wind, headings, speeds, *, motion_diagnostics=False):
        """Return fresh prescribed diagnostics and preserve the consumer's speed shape."""
        values = np.asarray(speeds, dtype=float)
        self.diagnostics = [self.record.copy() for _ in range(values.size)]
        return np.full_like(values, self.output_speed)


def configured_wake(model, values):
    """Construct a fresh numerical wake history from native weather/actor columns."""
    from .native_tool import scenario_values, traffic_from_columns
    from ..environment.surface import WaveEffects
    from ..environment.trajectories import Weather

    columns = values["weatherValues"]
    if len(columns) % 4:
        raise ValueError("Weather requires complete wind/current/solar rows")
    weather = SimpleNamespace(
        rows=[Weather(*columns[i : i + 4]) for i in range(0, len(columns), 4)]
    )
    traffic = traffic_from_columns(values.copy())
    inputs = {
        "surfaceEnvironment": scenario_values(model, values["surfaceConfiguration"])
    }
    return WaveEffects(inputs, weather, traffic)


def observe_environment(model, values):
    """Query existing cache or wake providers in native order with fresh state.

    Coverage and speed contain one value per query. Wave-cache power preserves
    the provider's raw current value and is usable only for covered queries.
    Power is absent for calm-cache/wake queries; actor counts are wake-only.
    """
    from .native_tool import scenario_values, performance_from_columns
    from .candidate import Performance
    from .wave_performance import WavePerformance

    result = dict(covered=[], speedMps=[], powerW=[], seenCount=[], wakeCount=[])
    operation = values["operation"]
    if operation == "wakeHistory":
        provider = configured_wake(model, values)
        positions, currents, times = (
            values["positionXYM"],
            values["currentXYMps"],
            values["querySeconds"],
        )
        if len(positions) != 2 * len(times) or len(currents) != 2 * len(times):
            raise ValueError("Wake positions and currents must align with query times")
        rows = zip(
            times,
            values["queryWindMps"],
            values["queryHeadingDeg"],
            values["querySpeedMps"],
            strict=True,
        )
        for index, (seconds, wind, heading, speed) in enumerate(rows):
            provider.update(
                seconds,
                positions[2 * index : 2 * index + 2],
                currents[2 * index : 2 * index + 2],
            )
            result["speedMps"].append(float(provider.evaluate(wind, heading, speed)))
            result["covered"].append(bool(provider.diagnostics[0]["covered"]))
            result["seenCount"].append(len(provider.seen))
            result["wakeCount"].append(len(provider.wakes))
        return result
    cache = scenario_values(model, values["cacheConfiguration"])
    if operation == "calmCache":
        provider = Performance(performance_from_columns(cache))
        for wind, heading in zip(
            values["queryWindMps"], values["queryHeadingDeg"], strict=True
        ):
            result["covered"].append(bool(provider.covered(wind)))
            result["speedMps"].append(float(provider.speeds(wind, heading)))
    elif operation == "waveCache":
        provider = WavePerformance(wave_cache_from_columns(cache))
        for wind, height, period, direction, heading in zip(
            *(
                values[name]
                for name in (
                    "queryWindMps",
                    "queryHeightM",
                    "queryPeriodS",
                    "queryDirectionDeg",
                    "queryHeadingDeg",
                )
            ),
            strict=True,
        ):
            result["covered"].append(
                bool(provider.set_condition(wind, height, period, direction))
            )
            result["speedMps"].append(float(provider.speeds(wind, heading)))
            result["powerW"].append(float(provider.power))
    else:
        raise ValueError("Unknown native environmental operation")
    return result


def surface_columns(summary):
    """Transport optional mission summaries and sparse clearance observations.

    An absent summary produces empty columns, not zero-valued observations.
    Clearance indices are one-based into the returned sample columns. Present
    summaries must include all required aggregate fields and sample timestamps.
    """
    fields = (
        "maximumSignificantHeightM",
        "maximumAddedResistanceN",
        "minimumSpeedRetention",
    )
    outputs = {
        "surface_" + field: [summary[field]] if summary else [] for field in fields
    }
    samples = summary["samples"] if summary else []
    outputs["surface_sampleSeconds"] = [row["seconds"] for row in samples]
    outputs["surface_sampleSpeedRetention"] = [row["speedRetention"] for row in samples]
    selected = [
        (i, row) for i, row in enumerate(samples, 1) if "minimumWingClearanceM" in row
    ]
    outputs["surface_clearanceSampleIndices"] = [i for i, _ in selected]
    outputs["surface_sampleWingClearanceM"] = [
        row["minimumWingClearanceM"] for _, row in selected
    ]
    return outputs
