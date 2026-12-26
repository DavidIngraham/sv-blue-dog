"""Offline Gorge chart and station-wind sensitivities for the native and WASM labs."""

import gzip
import json
import math
import struct
from functools import lru_cache
from pathlib import Path
from itertools import groupby
from shapely import transform, Point, LineString
from shapely.geometry import shape
from tools.boat_analysis.environment import reach
from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.evidence.records import digest

ENC = ROOT / "evidence/course/2026-10-11/chart-features.geojson"
FRAME = reach.LocalFrame(-121.68278438338253, 45.69478481571193)
# 115 m south of the Washington State Parks Spring Creek Hatchery marker.
HATCH = reach.LocalFrame(-121.55808258057, 45.72271684969672)
DATES = {
    "Hatchery sets": (2021, 7, 20, 4),
    "Gorge breeze": (2024, 6, 16, 23),
    "Gorge blow": (2023, 8, 12, 2),
}


# Published nominal controls, not measured data. See the comparison in
# docs/simulation-studies.md for source, convention and limits.
STRESS = {
    "Hatchery marginal": (9.3, 0.6, 0.95, 2.9, 2.5, 20, 0.80, 1.50),
    "Hatchery classic": (12.9, 0.85, 1.30, 3.2, 3.0, 17, 0.78, 1.45),
    "Hatchery extreme": (17.0, 1.3, 1.65, 3.6, 3.3, 15, 0.80, 1.35),
}
REFERENCE = {
    "url": "https://usedwatersports.com/downwind-sim/hood-river/assets/index-CFMXxsyn.js",
    "sha256": "3f28e23758db2719e5e1b2da877ddb18e16b2f3055c214fdd32c78c7051346dc",
}
SKEW = {"Hatchery marginal": 1.0, "Hatchery classic": 1.3, "Hatchery extreme": 1.5}


def incoming(name):
    """Published peak, directional width and shape, independent of trial height."""
    _, _, _, tp, gamma, sd, lo, hi = STRESS[name]
    return dict(
        period=tp,
        gamma=gamma,
        spread_deg=sd,
        lower=lo,
        upper=hi,
        sharp=1.25,
        skew=SKEW[name],
    )


def stress(name):
    """Single-train simulator benchmark. Positive reference cross-axis points south."""
    wind, current, hs = STRESS[name][:3]
    band = incoming(name)
    return dict(
        wind=[wind, 0, 0],
        current=[-current, 0, 0],
        hs=hs,
        period=band.pop("period"),
        direction=math.radians(-4),
        gust=0.0,
        jonswap=dict(
            stress_spread_deg=band.pop("spread_deg"),
            exponent=0,
            directions=1,
            swell=None,
            **band,
        ),
    )


def station(year):
    """NOAA ISD-Lite hourly winds, KDLS on the eastern side of the Gorge."""
    return ROOT / f"evidence/weather/2015-2024/726988-24219-{year}.gz"


def sources():
    """Pin both input series, projection, classifier and shoreline geometry."""
    return [
        Path(__file__),
        ENC,
        Path(reach.__file__),
        Path(reach.__file__).with_name("course.py"),
        *[station(t[0]) for t in DATES.values()],
    ]


@lru_cache
def forcing():
    """Estimate sector waves from consecutive west winds, with independent phases.

    The central 270 degree corridor sustains longer waves. Allocate half its
    variance to that system and a quarter to each flanking ray. This angular
    weighting, the uniform current and the station transfer are sensitivities.
    """

    def shoreline(frame):
        return [
            transform(shape(f["geometry"]), frame.project, interleaved=False)
            for f in json.loads(ENC.read_bytes())["features"]
            if f["geometry"] and f["properties"]["object_class"] in ("LNDARE", "COALNE")
        ]

    def fetch(bearing, land):
        d = math.radians(bearing)
        ray = LineString([(0, 0), (12000 * math.sin(d), 12000 * math.cos(d))])
        return min(
            Point(0, 0).distance(ray.intersection(g)) for g in land if g.intersects(ray)
        )

    land = shoreline(FRAME)
    rays = [fetch(d, land) for d in [260, 270, 280]]
    bank = shoreline(HATCH)
    hatch = [fetch(d, bank) for d in [240, 250, 260]]
    out = {}
    for name, date in DATES.items():
        rows = {
            tuple(r[:4]): r[7:9]
            for line in gzip.decompress(station(date[0]).read_bytes()).splitlines()
            if (r := list(map(int, line.split())))
        }
        before = rows[date[:3] + (date[3] - 1,)]
        now = rows[date]
        if now[0] != 270 or before[0] != 270 or min(now[1], before[1]) <= 0:
            raise ValueError("Missing sustained west wind")

        def wave(speed, distance, exponent):
            g = 9.81
            x = g * distance / speed**2
            return dict(
                hs=0.0016 * math.sqrt(x / 2) * speed**2 / g,
                period=0.286 * x ** (1 / 3) * speed / g,
                direction=0.0,
                gamma=3.3,
                exponent=exponent,
            )

        aggressive = name == "Hatchery sets"
        paths = hatch if aggressive else rays
        chop = wave(now[1] / 10, (paths[0] + paths[2]) / 2, 6)
        swell = wave(before[1] / 10, paths[1], 30)
        if aggressive:
            # Narrow peak supports longer sets along the channel. Short waves
            # arrive obliquely. The angling and concentration are trial values.
            swell.update(direction=math.radians(20), gamma=5.5)
            chop.update(direction=math.radians(10))
        out[name] = dict(
            utc="%04d-%02d-%02d %02d:00" % date,
            previous=before[1] / 10,
            wind=[now[1] / 10, 0, 0],
            hs=chop["hs"],
            period=chop["period"],
            direction=chop["direction"],
            current=[-0.38, -0.12, 0] if aggressive else [-0.18, 0, 0],
            jonswap=dict(
                gamma=3.3,
                exponent=6,
                lower=0.55,
                upper=2.6,
                directions=7,
                swell=swell,
                depth=5.4 if aggressive else 3.6,
            ),
        )
    return dict(
        latitude=FRAME.latitude,
        longitude=FRAME.longitude,
        fetch=rays,
        hatcheryFetch=hatch,
        weather=out,
        stress={k: stress(k) for k in STRESS},
        reference=REFERENCE.copy(),
        sha256={f.name: digest(f) for f in sources()},
    )


def weather(name):
    """Return only Rust scenario fields."""
    if name in STRESS:
        return stress(name)
    return {
        k: v
        for k, v in forcing()["weather"][name].items()
        if k not in ("utc", "previous")
    }


@lru_cache
def chart(expiry, site=2, frame=None):
    """Compile retained ENC depth minima. Zero lower bounds remain unknown."""
    frame = frame or (HATCH if site == 3 else FRAME)
    return reach.compile_chart(
        ENC,
        dict(
            latitude=frame.latitude,
            longitude=frame.longitude,
            datum="ENC relative only",
            survey="2026-10-11 extract",
            rights="NOAA ENC simulation",
            reach=site,
            reference=site,
            valid_to=expiry,
            reviewer="automated simulation fixture only",
        ),
        None,
    )[0]


def local_map(base, site, frame=None):
    """Build an independent scoring raster and the original BD01 controller package."""
    package = chart(base["policy"]["valid_to"], site, frame)
    cells = struct.unpack_from("<3072H", package, 20)
    objects = []
    for j in range(48):
        i = 0
        for code, run in groupby(cells[reach.tile_index(i, j)] for i in range(64)):
            end = i + len(list(run))
            kind = {reach.LAND: 2, reach.CLOSED: 4, reach.WEED: 3}.get(code, 0)
            if code:
                objects.append(
                    [
                        i * 2 - 32,
                        j * 2 - 48,
                        end * 2 - 32,
                        j * 2 - 46,
                        0 if kind else code / 100,
                        kind,
                    ]
                )
            i = end
    trial = base | dict(
        package=list(package),
        checksum=int.from_bytes(package[-4:], "little"),
        policy=base["policy"] | dict(reach=site, reference=site),
        levels=[[0, base["levels"][0][1] | dict(reach=site, reference=site)]],
    )
    return trial | dict(truth=objects)


def maps(base, site=2):
    """Independent scoring perturbations in metres. Never expose truth to navigation."""
    trial = local_map(base, site)
    objects = trial["truth"]
    shifted = [
        [x - 3, y + 2, u - 3, v + 2, max(0, z - 0.25), k]
        for x, y, u, v, z, k in objects
    ]
    if site == 3:
        return {
            "Hatchery ENC": trial | dict(truth=objects),
            "Hatchery offset": trial | dict(truth=shifted, actual_stage=-0.15),
        }
    return maps(base, 3) | {
        "Gorge ENC": trial | dict(truth=objects),
        "Gorge offset": trial | dict(truth=shifted, actual_stage=-0.15),
        "Gorge weeds": trial
        | dict(truth=[*shifted, [19, -3, 27, 3, 0, 3]], actual_stage=-0.15),
    }
