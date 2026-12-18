"""Reproduce the N1 lean channel filter. Print integer half-taps in C order."""

import numpy as np
from scipy.signal import firwin


def coefficients():
    """Fit a 21-tap low-pass, padded to 33 taps for the existing group delay.

    The target is the response of a Kaiser prototype. Increase least-squares
    weights over the opposite channel at 50 kHz from the desired center.
    Constraints and frequencies here are software experiment settings.
    """
    f = np.linspace(0, 62500, 501)
    basis = np.cos(np.outer(f * 2 * np.pi / 125000, np.arange(17)))
    basis[:, 1:] *= 2
    target = basis @ firwin(33, 6000, fs=125000, window=("kaiser", 8))[16:]
    target[f >= 35000] = 0
    weights = np.interp(
        f,
        [0, 6000, 12000, 20000, 34000, 41000, 45000, 54000, 59000, 62500],
        [10, 10, 2, 2, 2, 10, 300, 300, 10, 5],
    )
    matrix = basis[:, :11] * weights[:, None]
    desired = target * weights * 32768
    q = np.rint(np.linalg.lstsq(matrix, desired, rcond=None)[0])
    # Minimize weighted residual along each coefficient after Q15 rounding.
    for _ in range(5):
        for j, column in enumerate(matrix.T):
            q[j] += np.rint(column @ (desired - matrix @ q) / (column @ column))
    taps = np.pad(np.r_[q[:0:-1], q], 6).astype(int)
    if np.abs(taps).sum() >= 34000:
        raise ValueError("FIR accumulator bound changed")
    return taps


if __name__ == "__main__":
    print(coefficients()[:17].tolist())
