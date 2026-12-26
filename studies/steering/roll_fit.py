"""Fit roll coefficients without an intercept and score on distinct fleet starts.

Run with the JSON from roll_observer.mjs. Each sample represents a trailing
300 ms window. Overlapping windows share observations, so counts describe
output availability and error, not independent statistical trials.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear


def main(path: Path):
    """Print model coefficients, an empirical deadband and withheld errors in N m."""
    data = json.loads(path.read_bytes())
    rows = [(r, s) for r in data["runs"] for s in r["samples"]]
    x = np.array([s["features"] for _, s in rows])
    y = np.array([s["actual"] for _, s in rows])
    split = np.array([r["split"] for r, _ in rows])
    fit = split == "fit"
    check = split == "check"
    # Positive inertia, righting and damping. A submerged lateral reaction
    # below the CG contributes positive roll, so subtract it from net torque.
    result = lsq_linear(
        x[fit],
        y[fit],
        bounds=(
            [0, 0, -np.inf, 0, -np.inf] + [-np.inf] * 3,
            [1, np.inf, np.inf, np.inf, 0] + [np.inf] * 3,
        ),
    )
    assert result.success
    coeff = result.x.round(4)
    pred = x @ coeff
    err = abs(pred - y)
    heel = x[:, 1] * np.linalg.lstsq(x[fit, 1:2], y[fit], rcond=None)[0][0]
    band = np.ceil(10 * np.quantile(err[split == "threshold"], 0.99)) / 10
    print("coefficients", coeff, "band", band)
    # Use the runtime interference flag. Sampling the trace every 100 ms
    # cannot reconstruct the internal 50 ms correction history.
    limited = np.array([s["wave_limited"] for _, s in rows])
    indicated = np.array([s["resolved"] for _, s in rows])
    np.testing.assert_array_equal(indicated, ~limited & (abs(pred) > band))
    print(
        "samples, zero, heel, MAE, P95, max, above band, indicated, wrong sign, actual under 1 Nm"
    )
    for label, mask in [
        ("fresh", split == "fresh"),
        ("fresh zero wind", (split == "fresh") & [r["speed"] == 0 for r, _ in rows]),
        ("challenge", split == "challenge"),
        ("fit", fit),
        ("threshold", split == "threshold"),
        ("check", check),
        ("Swell", check & [r["sea"] == "Swell" for r, _ in rows]),
        ("zero wind", check & [r["speed"] == 0 for r, _ in rows]),
        ("lab", check & [not r["installed"].endswith("BLANK") for r, _ in rows]),
    ]:
        resolved = mask & indicated
        print(
            label,
            mask.sum(),
            np.round(
                [
                    abs(y[mask]).mean(),
                    abs(heel[mask] - y[mask]).mean(),
                    err[mask].mean(),
                    np.quantile(err[mask], 0.95),
                    err[mask].max(),
                ],
                3,
            ),
            (mask & (abs(pred) > band)).sum(),
            resolved.sum(),
            (resolved & (pred * y <= 0)).sum(),
            (resolved & (abs(y) < 1)).sum(),
        )
    np.testing.assert_allclose([s["moment_nm"] for _, s in rows], pred, atol=1e-4)
    assert band == data["policy"]["deadbandNm"]
    assert err[check].mean() < abs(heel[check] - y[check]).mean()
    assert np.any(indicated & check)
    # Regression for the observed wave reversal with the imposed wind off.
    incident = (split == "challenge") & [
        r["name"] == "Memaloose Island" and r["draw"] == 16 for r, _ in rows
    ]
    assert np.any(incident & (abs(pred) > band))
    assert not np.any(incident & indicated)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
