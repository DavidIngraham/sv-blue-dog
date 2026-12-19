"""Sweep SC-01 deck strings and mast stations against the retained Gorge weather."""

from types import SimpleNamespace as NS
import json
from pathlib import Path
from tools.boat_analysis.evidence.records import digest
import numpy as np
from sysml_python import execution_session
from . import deck_cells as cells, solar


@execution_session()
def main():
    """Screen evenly spaced daylight samples, then replay finalists for every hour."""
    p, c, d, record = cells.design()
    record["files"]["coverage_trade.py"] = digest(Path(__file__))
    dates, w = solar.weather()
    sample = NS(**{k: v[::37] for k, v in vars(w).items()})
    rows = []

    def evaluate(n, count, x, inner, width, length, mast, full=False):
        cfg = NS(
            **(
                vars(c)
                | dict(deckCenterX=x, deckLength=length, innerY=inner, deckWidth=width)
            )
        )
        dim = NS(
            **(
                vars(d)
                | dict(
                    perSide=n,
                    narrowCount=count,
                    sectionLengthM=length / n,
                    sectionWidthM=width,
                )
            )
        )
        boat = p | dict(mast=mast)
        try:
            g = solar.geometry(boat, cfg)
            fit = cells.layout(dim, True)
        except ValueError:
            return
        if g["edgeM"] < 0.004 or fit["edgeM"] < 0.002 or inner - c.shaftRadius < 0.005:
            return

        def output(weather, voltage):
            return (
                sum(
                    cells.power(
                        cells.irradiance(boat, cfg, dim, weather, fit, t, 1),
                        dim,
                        fit,
                        1,
                        voltage,
                    )
                    for t in (-1, 1)
                )
                * 0.5
                * c.derating
                * c.conversion
            )

        params = [n, count, x, inner, width, length, mast]
        if not full:
            rows.append(
                dict(
                    params=params,
                    screenWh=24 * float(output(sample, 1).mean()),
                    edge=g["edgeM"],
                )
            )
            return
        row = dict(
            params=params,
            peak=fit["arrayW"],
            loading=solar.loading(boat, cfg, g, 1, 0),
            edge=g["edgeM"],
        )
        rated = output(w, 1)
        hot = output(w, dim.hotFraction)
        for key, watts, scale, extra in [
            ("rated", rated, 1, 0),
            ("low", rated, c.lossFactor, 0),
            ("hot", hot, 1, 0),
            ("combined", hot, c.lossFactor, 0.45),
            ("standby", rated, 1, 0.45),
            ("assist", rated, 1, 0),
            (
                "doubleLab",
                rated,
                1,
                c.payloadW * c.windowsPerDay * c.secondsPerWindow / 86400,
            ),
        ]:
            row[key] = solar.run(
                cfg,
                dates,
                w,
                1,
                np.minimum(watts * scale, c.limitW),
                extra=extra,
                assist=key == "assist",
            )
        for label, series in [
            ("rated", rated),
            ("low", rated * c.lossFactor),
            ("hotLow", hot * c.lossFactor),
        ]:
            lo, hi = 0.0, 10.0
            for _ in range(15):
                mid = (lo + hi) / 2
                if (
                    solar.run(
                        cfg, dates, w, 1, np.minimum(series, c.limitW), extra=mid
                    )["JJA"]["worstWh"]
                    > 0
                ):
                    lo = mid
                else:
                    hi = mid
            row[label + "AdditionalWhDay"] = 24 * lo
        return row

    for n in range(4, 8):
        for count, width in [(12, 0.086), (16, 0.112)]:
            for x in np.arange(-14, -4) * 0.01:
                for inner in [0.037, 0.045, 0.055]:
                    for mast in [p["mast"] - 0.06, p["mast"], p["mast"] + 0.06]:
                        evaluate(n, count, float(x), inner, width, 0.130 * n, mast)
    finalists = [evaluate(4, 12, -0.1, 0.055, 0.09, 0.6, p["mast"], True)]
    for count in [12, 16]:
        for mast in sorted({r["params"][-1] for r in rows}):
            group = [
                r for r in rows if r["params"][1] == count and r["params"][-1] == mast
            ]
            if group:
                finalists.append(
                    evaluate(*max(group, key=lambda r: r["screenWh"])["params"], True)
                )
    solar.OUT.mkdir(exist_ok=True, parents=True)
    (solar.OUT / "coverage.json").write_text(
        json.dumps(
            dict(inputs=record, dailyWh=c.dailyWh, screen=rows, finalists=finalists),
            indent=2,
        )
    )
    for r in finalists:
        print(r["params"], r["peak"], r["rated"]["JJA"], r["low"]["JJA"])


if __name__ == "__main__":
    main()
