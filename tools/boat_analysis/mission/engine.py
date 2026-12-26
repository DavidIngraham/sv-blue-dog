"""Shared transport assumptions for synthetic monitoring comparisons."""

import numpy as np

from ..model.runtime import analysis_values


def mission_inputs():
    """Return the monitoring reference weather and conceptual polar."""
    return analysis_values("BlueDogMonitoringConfiguration::ReferenceConditions")


def direction(route, distance):
    """Return a local unit tangent along the reference route at a distance in metres."""
    a = route.interpolate(max(0, distance - 5))
    b = route.interpolate(min(route.length, distance + 5))
    vector = np.array(b.coords[0]) - a.coords[0]
    return vector / np.linalg.norm(vector)
