"""SC-01 H1 bare-cell layouts, charger input voltage and chronological solar sensitivity."""

from types import SimpleNamespace
from pathlib import Path
import hashlib
import json

import numpy as np
from . import solar


def design():
    """Read PD1 and deck geometry from the same native model as the weather replay."""
    p, c, record = solar.inputs()
    model = solar.science_model()
    values = {}
    for name, keys in [
        (
            "BlueDogScienceSolar::cutStudy",
            "lengthM widthM count narrowWidthM narrowCount cellV cellW cellG gapM hotFraction bypassV blockingV",
        ),
        ("BlueDogScience::vessel.deckSolar", "perSide sectionLengthM sectionWidthM"),
        (
            "BlueDogScience::vessel.core.pd1.solarCharger",
            "minimumInputV maximumInputV protectedPack.highVoltage",
        ),
    ]:
        for k in keys.split():
            values[k.split(".")[-1]] = float(model.eval(name + "." + k))
    for k in ("perSide", "count", "narrowCount"):
        values[k] = int(values[k])
    record["files"][Path(__file__).name] = hashlib.sha256(
        Path(__file__).read_bytes()
    ).hexdigest()
    return p, c, SimpleNamespace(**values), record


def layout(d, narrow=False):
    """Center lengthwise cells in each section. Return SI dimensions and STC arithmetic."""
    n, width = (d.narrowCount, d.narrowWidthM) if narrow else (d.count, d.widthM)
    end = (d.sectionLengthM - d.lengthM) / 2
    edge = (d.sectionWidthM - n * width - (n - 1) * d.gapM) / 2
    if min(end, edge) <= 0 or n % 4:
        raise ValueError("No space for a perimeter seal or incomplete bypass group")
    return dict(
        cells=n,
        widthM=width,
        endM=end,
        edgeM=edge,
        sectionV=n * d.cellV,
        arrayW=2 * d.perSide * n * d.cellW * width / d.widthM,
    )


def irradiance(p, c, d, w, fit, tack, resolution):
    """Return hourly W/m² by side, section aft to forward, and cell inboard to outboard."""
    g = solar.geometry(p, c)
    nx, ny = 8 * resolution, 2 * resolution
    x = (
        c.deckCenterX
        - c.deckLength / 2
        + np.arange(d.perSide)[:, None] * d.sectionLengthM
        + fit["endM"]
        + d.lengthM * (np.arange(nx) + 0.5) / nx
        - p["mast"]
    )
    y = (
        c.innerY
        + fit["edgeM"]
        + np.arange(fit["cells"])[:, None] * (fit["widthM"] + d.gapM)
        + fit["widthM"] * (np.arange(ny) + 0.5) / ny
    )
    X, Y = np.meshgrid(x.ravel(), np.r_[y.ravel(), -y.ravel()], indexing="ij")
    trim = tack * np.deg2rad(c.trimDeg)
    angle = w.wind + tack * np.deg2rad(c.headingDeg) - trim - w.az
    u = (X * np.cos(trim) + Y * np.sin(trim)).ravel()
    v = (Y * np.cos(trim) - X * np.sin(trim)).ravel()
    light = np.broadcast_to(
        (w.direct + w.diffuse)[:, None, None, None],
        (len(w.up), 2, d.perSide, fit["cells"]),
    ).copy()
    indices = np.flatnonzero((w.direct > 0) & (w.up > 0))
    for start in range(0, len(indices), 128):
        i = indices[start : start + 128]
        r = g["spanM"] * np.sqrt(np.maximum(0, 1 - w.up[i] ** 2)) / w.up[i]
        a, b = solar.shadows(
            u, v, (r * np.cos(angle[i]))[:, None], (r * np.sin(angle[i]))[:, None], c, g
        )
        shade = (
            (a | b)
            .reshape(len(i), d.perSide, nx, 2, fit["cells"], ny)
            .mean(axis=(2, 5))
            .swapaxes(1, 2)
        )
        light[i] -= w.direct[i, None, None, None] * shade
    return light


def power(light, d, fit, links, voltage, split=False):
    """Return W at available peak steps, gross of conversion. Link adjacent sections on each side.

    Give four series cells one bypass. At each common voltage use the strongest
    remaining groups per string. Reject steps outside PD1's input range. No
    extrapolation of I-V curves below cutoff or across tracker transients.
    """
    if d.perSide % links or not np.isfinite(light).all() or np.any(light < 0):
        raise ValueError("Invalid section grouping or illumination")
    groups = fit["cells"] * links // 4
    weakest = light.reshape(len(light), 2, d.perSide // links, groups, 4).min(axis=-1)
    amps = (
        np.sort(weakest, axis=-1)[..., ::-1]
        * d.cellW
        / d.cellV
        * fit["widthM"]
        / d.widthM
        / 1000
    )
    k = np.arange(1, groups + 1)
    volts = 4 * k * d.cellV * voltage - (groups - k) * d.bypassV - d.blockingV
    allowed = (volts >= d.minimumInputV) & (volts <= d.maximumInputV)
    watts = amps.sum(axis=2) * np.where(allowed, volts, 0)
    return watts.max(axis=2).sum(axis=1) if split else watts.sum(axis=1).max(axis=1)


def main():
    """Write nominal, hot and lower-production cases with the model and driver fingerprints."""
    p, c, d, record = design()
    dates, w = solar.weather()
    results = {}
    for narrow in (False, True):
        fit = layout(d, narrow)
        for resolution in (1, 2):
            outputs = {}
            for tack in (-1, 1):
                light = irradiance(p, c, d, w, fit, tack, resolution)
                for links in (1,) if narrow else (1, 2, d.perSide):
                    for split in (False, True):
                        for label, voltage in [("rated", 1), ("hot", d.hotFraction)]:
                            key = f"{links * fit['cells']}S{2 * d.perSide // links}P/{1 + int(split)}/{label}"
                            watts = power(light, d, fit, links, voltage, split)
                            outputs[key] = (
                                outputs.get(key, 0)
                                + watts * c.derating * c.conversion / 2
                            )
            for key, watts in outputs.items():
                channels = int(key.split("/")[1])
                results[f"{resolution}/{key}"] = dict(
                    base=solar.run(c, dates, w, channels, watts),
                    lower=solar.run(c, dates, w, channels, watts, scale=c.lossFactor),
                )
    report = dict(
        provenance=record,
        inputs=vars(d),
        stock=layout(d),
        custom=layout(d, True),
        cases=results,
    )
    solar.OUT.mkdir(parents=True, exist_ok=True)
    (solar.OUT / "deck-cells.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(report["stock"], report["custom"])
    for key, v in results.items():
        a = v["base"]["JJA"]
        print(
            key,
            round(a["meanDailyPVWh"], 2),
            a["clear"],
            round(a["worstWh"], 1),
            v["lower"]["JJA"]["clear"],
            v["base"]["all"]["clear"],
        )


if __name__ == "__main__":
    main()
