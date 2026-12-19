"""Offline N1 synthetic payload modulation for host tests and integrated replay."""

import numpy as np
from scipy.ndimage import gaussian_filter1d


def modulate(payload, channel, corrupt=False):
    """Return the 125 kHz complex baseband fixture and original payload."""
    crc = 65535
    for value in payload:
        crc ^= value
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    fcs = (crc ^ 65535 ^ int(corrupt)).to_bytes(2, "little")
    body = "".join(f"{x:08b}"[::-1] for x in payload + fcs).replace("11111", "111110")
    bits = "01" * 12 + "01111110" + body + "01111110"
    levels = 1.0 - 2 * (np.cumsum(np.array(list(bits)) == "0") % 2)
    shaped = gaussian_filter1d(
        np.repeat(levels, 32),
        32 * np.sqrt(np.log(2)) / (2 * np.pi * 0.4),
        mode="nearest",
    )
    phase = np.cumsum(shaped) * np.pi / 64
    t = np.arange(6500) / 125000
    u = (t - (0.0023 if channel else 0.001)) * 9600
    signal = np.exp(
        1j
        * (
            np.interp(u * 32, np.arange(len(phase)), phase)
            + 2 * np.pi * (-12500, 37500)[channel] * t
        )
    )
    return signal * np.clip(np.minimum(u, len(bits) + 1 - u), 0, 1) * 8500, payload
