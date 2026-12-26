"""Reproduce the historical aerodynamic comparison from retained numerical evidence."""

import json
from tools.boat_analysis.evidence.aerodynamics import render


def test_gallery_assets_and_sample_provenance(tmp_path):
    """Regenerate the historical gallery and check every cited asset."""
    out = render(tmp_path)
    for name in ("reference-sweeps", "aspect-sweeps", "camber-sweeps", "reverse-sweeps", "induced-polars", "sections"):
        for suffix in (".svg", ".png"):
            assert (out / (name + suffix)).stat().st_size > 1000
    provenance = json.loads((out / "provenance.json").read_text())
    assert provenance["validated"] is False
    assert provenance["gridSamples"] > 0
