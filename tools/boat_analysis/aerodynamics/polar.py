"""Bounded interpolation of the saved OpenVSP inviscid response.

Returns CL, induced CD and pitching moment about midchord. Viscous drag,
stall limits and discrepancy factors belong to the engineering model, not
this adapter. The grid is not an experimentally validated polar.
"""

from tools.boat_analysis.evidence.records import (
    input_record,
    input_path,
    output_path,
    source_hashes,
)

import json
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.evidence.records import validate


class WingPolar:
    """Interpolate archived forward/reverse wing coefficients within their sampled domain."""

    def __init__(self):
        self.path = input_path("wing-polar-grid.json", purpose="reference")
        data = input_record("wing-polar-grid.json", purpose="reference")
        all_rows = [r for r in data["cases"] if r["camberScale"] > 0]
        if {r["cadSha256"] for r in all_rows} != {
            input_record("wing-geometry.json", purpose="reference")["sha256"]
        }:
            raise ValueError("Polar CAD provenance mismatch")
        self.interpolators = {}
        for reverse in [False, True]:
            rows = [r for r in all_rows if r["reverseChord"] == reverse]
            self.axes = [
                np.array(sorted({r[key] for r in rows}))
                for key in ["aspect", "camberScale"]
            ] + [np.array(rows[0]["values"]["Alpha"])]
            values = np.empty(tuple(len(a) for a in self.axes) + (3,))
            for i, ar in enumerate(self.axes[0]):
                for j, camber in enumerate(self.axes[1]):
                    matching = [
                        r
                        for r in rows
                        if r["aspect"] == ar and r["camberScale"] == camber
                    ]
                    if len(matching) != 1:
                        raise ValueError("Missing or duplicate polar cell")
                    row = matching[0]
                    if not np.array_equal(row["values"]["Alpha"], self.axes[2]):
                        raise ValueError("Inconsistent incidence grid")
                    values[i, j] = np.array(
                        [
                            row["values"][key][k]
                            for k in range(len(self.axes[2]))
                            for key in ["CLtot", "CDi", "CMytot"]
                        ]
                    ).reshape(-1, 3)
            if not np.isfinite(values).all() or np.min(values[:, :, :, 1]) < -1e-10:
                raise ValueError("Invalid aerodynamic response")
            self.interpolators[reverse] = RegularGridInterpolator(
                self.axes, values, bounds_error=True
            )

    def evaluate(self, aspect, camber, alpha_deg, reverse_flow=False):
        # Turning the original section end-for-end reverses chord and camber.
        # Reflect the positive-camber reversed-chord grid using alpha -> -alpha.
        """Return lift, induced-drag, and pitching-moment coefficients at a bounded sample.

        alpha_deg is incidence in degrees. Reverse flow changes the lookup incidence
        and coefficient signs; viscous drag and stall policy remain in the native model."""
        point = np.asarray(
            [aspect, camber, -alpha_deg if reverse_flow else alpha_deg], dtype=float
        )
        if not np.isfinite(point).all():
            raise ValueError("Nonfinite aerodynamic input")
        values = self.interpolators[reverse_flow](point[None])[0]
        return values * np.array([-1, 1, -1]) if reverse_flow else values
