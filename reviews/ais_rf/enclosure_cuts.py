"""Extract vertical elevation cuts from E1 far fields with the solver's h5py."""

from pathlib import Path
import json
import h5py
import numpy as np


def main():
    """Normalize each vertical component to its own horizon, in dB."""
    root = Path("build/analysis/ais/ethernet")
    cuts = {}
    for n in (54, 155, 171):
        folder = root / f"fdtd-{n}-8-base"
        with h5py.File(folder / "nf2ff.h5") as h:
            assert np.allclose(np.degrees(h["Mesh/theta"][:]), np.arange(0, 181, 5))
            assert np.allclose(np.degrees(h["Mesh/phi"][:]), np.arange(0, 360, 5))
            e = np.stack([abs(h[f"nf2ff/E_theta/FD/f{i}"][:]) for i in range(2)])
            cuts[n] = (20 * np.log10(np.maximum(e / e[:, 18:19, :], 1e-8))).tolist()
    (root / "elevation.json").write_text(json.dumps(cuts, allow_nan=False))


if __name__ == "__main__":
    main()
