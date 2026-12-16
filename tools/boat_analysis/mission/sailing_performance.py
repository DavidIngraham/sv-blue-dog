"""Shared conceptual polar interpolation for passage and monitoring execution."""

import numpy as np


def conceptual_speeds(inputs, wind_mps, relative_angles_deg):
    """Return through-water m/s from the named conceptual input polar.

    Angles are relative to the wind-from direction. This preserves the passage
    simulator's interpolation and speed cap; it is not a measured boat polar.
    Candidate-specific callers should supply the existing Performance provider.
    """
    return np.minimum(
        inputs["dimensions"][2],
        wind_mps
        * np.interp(
            np.abs(relative_angles_deg), inputs["angles"], inputs["speedRatios"]
        ),
    )
