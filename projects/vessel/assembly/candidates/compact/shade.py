"""Compare equal-area PV2 placements on the scheduled SC-01-PV2-960 service screen.

Run from the repository root with uv run python -m projects.vessel.assembly.candidates.compact.shade.
This writes a transient sensitivity report in build/analysis. No hardware,
voyage authorization or installed performance is inferred.
"""

import json
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
from sysml_python import execution_session

from projects.vessel.assembly.analysis import endurance as e


def _sources():
    paths = [Path(__file__).resolve(), Path(e.solar.hull.__file__).resolve()]
    return e.sources() | {p.relative_to(e.ROOT).as_posix(): e.source(p) for p in paths}


def _summary(cfg, weather, watts, trackers):
    """Score hourly converted W before clipping under the existing pre-credit test."""
    c = cfg.duty
    cost = np.where(
        weather.direct + weather.diffuse > 0,
        c.awakeW + trackers * c.channelW,
        trackers * c.sleepW,
    )
    series = e.spans(cfg, watts, cost, "scheduled", "rated")
    margins, _ = e.first_limit(**series, days=cfg.target.targetDays)
    days = (series["generation"] - cost).reshape(-1, 24).sum(axis=1)
    starts = e.masks(cfg.dates[: len(margins)])
    return {
        key: dict(
            availableWhDay=float(days[mask].mean()),
            starts=int(starts[key].sum()),
            clear=int((margins[starts[key]] > 0).sum()),
        )
        for key, mask in e.masks(cfg.dates).items()
    }


def _compare(cfg, weather, resolution):
    """Preserve panel order and polarities while moving mirrored pairs laterally.

    Coordinates are in metres. Each candidate uses the same full-sun hours,
    string cuts, wing, headings, load, controller limits and conversion losses.
    Counterfactual clear light removes both obstacles. No change to diffuse sky.
    """
    d = cfg.cells
    p = cfg.boat | dict(sail=cfg.wing.sailM2, aspect=cfg.wing.aspect)
    c = NS(**(vars(cfg.duty) | dict(faceSpan=0, faceWidth=0)))
    fit = e.deck.layout(d, True)
    g = e.solar.geometry(p, c)
    if not (
        np.isclose(g["spanM"], cfg.wing.spanM)
        and np.isclose(cfg.wing.spanM, 0.96)
        and d.perSide == 6
    ):
        raise ValueError("Expected the 960 mm rig and six mirrored pairs")
    centres = (
        c.deckCenterX + (np.arange(d.perSide) - (d.perSide - 1) / 2) * d.sectionLengthM
    )
    if not np.isclose(d.sectionLengthM * d.perSide, c.deckLength):
        raise ValueError("Sections do not span the deck lane")
    # Trial offsets only. A straight lane, two changes near the mast, or
    # five changes following the narrowing bow and stern at the same area.
    offsets = {
        "PV2": [c.innerY] * 6,
        "mastPairs": [c.innerY] * 3 + [0.085, 0.070, c.innerY],
        "stepped": [c.innerY, 0.065, 0.085, 0.085, 0.070, 0.045],
    }
    horizontal = weather.direct + weather.diffuse
    clear = np.broadcast_to(
        horizontal[:, None, None, None], (len(horizontal), 2, d.perSide, fit["cells"])
    )

    def power(light, split=False):
        return (
            e.deck.power(light, d, fit, 1, 1, split=split) * c.derating * c.conversion
        )

    unshaded = power(clear)
    cases = {"clear": _summary(cfg, weather, unshaded, 1)}
    # With zero shaft radius the foil still casts its full rectangular shadow.
    # This assigns overlap to the wing. It is a diagnostic, not a rig option.
    wing_only = NS(**(vars(c) | dict(shaftRadius=0)))
    foil = sum(
        power(e.deck.irradiance(p, wing_only, d, weather, fit, tack, resolution)) / 2
        for tack in (-1, 1)
    )
    cases["wingOnly"] = _summary(cfg, weather, foil, 1)
    for name, inner in offsets.items():
        panels = [
            NS(**(vars(c) | dict(deckLength=d.sectionLengthM, deckCenterX=x, innerY=y)))
            for x, y in zip(centres, inner, strict=True)
        ]
        edge = min(e.solar.geometry(p, panel)["edgeM"] for panel in panels)
        if edge < g["edgeM"] - 1e-8:
            raise ValueError("Reduced minimum clearance to bare deck edge")
        rated, separate = np.zeros((2, len(horizontal)))
        light_sum = np.zeros((2, d.perSide))
        fixed_tacks = {}
        one = NS(**(vars(d) | dict(perSide=1)))
        for tack in (-1, 1):
            light = np.concatenate(
                [
                    e.deck.irradiance(p, panel, one, weather, fit, tack, resolution)
                    for panel in panels
                ],
                axis=2,
            )
            if (light < 0).any() or (light > clear).any():
                raise ValueError("Invalid illuminated fraction")
            light_sum += light.mean(axis=3).sum(axis=0) / 2
            watts = power(light)
            fixed_tacks[str(tack)] = _summary(cfg, weather, watts, 1)
            rated += watts / 2
            separate += power(light, True) / 2
        if (rated > unshaded + 1e-9).any() or (rated > separate + 1e-9).any():
            raise ValueError("Power exceeds a matched upper bound")
        if name == "PV2":
            if (rated > foil + 1e-9).any() or (foil > unshaded + 1e-9).any():
                raise ValueError("Unexpected power after removing the shaft or foil")
            if resolution == 1:
                reference, _ = e.harvest(cfg, weather)
                np.testing.assert_allclose(rated, reference, rtol=1e-10, atol=1e-10)
        cases[name] = dict(
            innerM=inner,
            edgeM=float(edge),
            interceptedFraction=float(1 - light_sum.mean() / horizontal.sum()),
            interceptedByPair=(1 - light_sum.mean(axis=0) / horizontal.sum()).tolist(),
            shared=_summary(cfg, weather, rated, 1),
            perLane=_summary(cfg, weather, separate, 2),
            singleTack=fixed_tacks,
        )
    return dict(
        raysPerCell=[8 * resolution, 2 * resolution],
        centresM=centres.tolist(),
        cases=cases,
    )


@execution_session()
def run():
    """Bind current service inputs, verify parity and save both grids with source digests."""
    before = _sources()
    model = e.science_model()
    cfg = e.inputs(model)
    identity = model.eval("BlueDogScienceHull::productionFit.configurationId")
    if identity != "SC-01-PV2-960":
        raise ValueError(identity)
    cfg.dates, weather = e.solar.weather()
    report = dict(
        configuration=identity,
        runtime=e.REVISION,
        sources=before,
        boat=cfg.boat,
        target=vars(cfg.target),
        budget=vars(cfg.budget),
        screen=vars(cfg.screen),
        scheduled=e.duty(cfg, "scheduled"),
        wing=vars(cfg.wing),
        cells=vars(cfg.cells),
        solar=vars(cfg.duty),
        hours=len(weather.up),
        physical=False,
        approvedLaunch=False,
        grids=[_compare(cfg, weather, resolution) for resolution in (1, 2)],
    )
    if before != _sources():
        raise RuntimeError("Inputs changed during replay")
    path = e.ROOT / "build/analysis/sc01-layout-shade.json"
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(path)


if __name__ == "__main__":
    run()
