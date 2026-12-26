"""Bind SC-01 navigation samples, delays and dropout intervals for the river solver."""

MEMS = "BlueDogScienceSimulation::Sensors"
DRIVE_ENERGY = "BlueDogScienceSimulation::DriveEnergy"


def navigation_inputs(mode="mems", gap_ms=None):
    """Bind a new V2 observation profile or select the V1 compatibility path.

    The model owns the nominal transport and error distribution. An optional
    (start, duration) in integer milliseconds withholds just the IMU packets.
    Controller tuning and estimated state are never simulation inputs.
    """
    from .model.runtime import analysis_values

    if mode == "legacy" and gap_ms is None:
        return dict(navigation=mode)
    if mode != "mems":
        raise ValueError("Expected mems or legacy without MEMS overrides")
    return dict(navigation=mode, sensor=_with_gap(analysis_values(MEMS), gap_ms))


def _with_gap(profile, gap_ms):
    if gap_ms is not None:
        start, duration = gap_ms
        if (
            type(start) is not int
            or type(duration) is not int
            or start < 0
            or duration <= 0
            or start + duration > 2**32 - 1
        ):
            raise ValueError(
                "Specify a nonnegative IMU gap start and positive duration in ms"
            )
        profile = profile | dict(imuGapStartMs=start, imuGapDurationMs=duration)
    return profile
