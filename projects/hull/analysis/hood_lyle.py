"""Compile self-contained Lyle–Hood River chart trials and a visual terrain model.

The six presets share one continuous regional chart and local east/north frame.
Each has its own launch position, weather forcing and simulated level stream. The scenic mesh, aerial imagery and regional chart overlay are
web presentation data. Neither they nor their vertical alignment go to VC1.
"""

import argparse
import base64
from copy import deepcopy
from hashlib import sha256
import json
import struct
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay, cKDTree
import shapely as sh
from shapely.geometry import shape

from tools.boat_analysis.environment import reach, region as charts
from tools.boat_analysis.model.runtime import ROOT
from . import gorge

MANIFEST = ROOT / "evidence/course/hood-lyle/sources.json"


def _fingerprint(key, p):
    # The retained GeoJSON is a text checkout and may use CRLF on Windows.
    data = p.read_bytes()
    return sha256(data.replace(b"\r\n", b"\n") if key == "chart" else data).hexdigest()


def crop(dem):
    """Extract an exact USGS GeoTIFF window with a one-pixel interpolation apron.

    Run once using the identified source tile and the retained imagery response.
    This is a maintainer operation, never part of an offline site build.
    """
    from PIL import Image

    spec = json.loads(MANIFEST.read_bytes())
    d = spec["elevation"]
    if sha256(dem.read_bytes()).hexdigest() != d["sourceSha256"]:
        raise ValueError(
            "USGS source changed. Review the extent, CRS and cross-check before replacing it."
        )
    w, s, e, n = spec["bounds"]
    with Image.open(dem) as im:
        ts = im.tag_v2
        if ts[34737] != "NAD83|" or (1025, 0, 1, 1) not in tuple(
            zip(*[iter(ts[34735])] * 4)
        ):
            # GDAL uses a four-word GeoKeyDirectory header followed by four-word keys.
            raise ValueError("Expected NAD83 pixel-is-area raster")
        dx, dy, _ = ts[33550]
        _, _, _, left, top, _ = ts[33922]
        x = left + dx * (np.arange(im.width) + 0.5)
        y = top - dy * (np.arange(im.height) + 0.5)
        ix = (x >= w - dx) & (x <= e + dx)
        iy = (y >= s - dy) & (y <= n + dy)
        z = np.asarray(im)[np.ix_(iy, ix)]
        if not np.isfinite(z).all() or z.min() < 0 or z.max() > 2000:
            raise ValueError("Unexpected terrain elevations")
        np.savez_compressed(MANIFEST.with_name(d["file"]), x=x[ix], y=y[iy], z=z)
    for key in ("elevation", "imagery", "chart"):
        obj = spec[key]
        p = ROOT / obj["file"] if key == "chart" else MANIFEST.with_name(obj["file"])
        obj["sha256"] = _fingerprint(key, p)
    MANIFEST.write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )


def sources(spec):
    """Return the exact geographic inputs for publication provenance."""
    return [
        Path(__file__).resolve(),
        MANIFEST,
        gorge.ENC,
        *[MANIFEST.with_name(spec[key]["file"]) for key in ("imagery", "elevation")],
    ]


def read_spec(manifest):
    """Check the SysML-selected catalog and all local source bytes."""
    if (ROOT / manifest).resolve() != MANIFEST:
        raise ValueError("Unknown regional source package")
    spec = json.loads(MANIFEST.read_bytes())
    for key, p in zip(
        ("chart", "imagery", "elevation"), sources(spec)[2:], strict=True
    ):
        if (
            p.name != Path(spec[key]["file"]).name
            or _fingerprint(key, p) != spec[key]["sha256"]
        ):
            raise ValueError(f"Stale {key} input. Regenerate and review the reach.")
    return spec


def _project(geometry, frame):
    return sh.transform(geometry, frame.project, interleaved=False)


def _binary(data):
    return base64.b64encode(data).decode("ascii")


def _layers(spec):
    """Group chart depth bands, drying areas, marks and bridge footprints in map metres."""
    west, south, east, north = spec["bounds"]
    frame = reach.LocalFrame((west + east) / 2, (north + south) / 2)
    region = sh.box(west, south, east, north)
    layers = {}
    marks = []
    bridge = {}
    b = spec["chart"]["bridge"]
    for row in json.loads(gorge.ENC.read_bytes())["features"]:
        if not row["geometry"]:
            continue
        p = row["properties"]
        k = p["object_class"]
        if k not in (
            "DEPARE",
            "LNDARE",
            "FAIRWY",
            "BRIDGE",
            "BCNLAT",
            "BOYLAT",
            "OBSTRN",
        ):
            continue
        raw = shape(row["geometry"])
        if not raw.intersects(region):
            continue
        g = _project(raw.intersection(region), frame)
        if k == "DEPARE":
            if p.get("DRVAL2") == 0:
                key = "dry"
            else:
                z = p.get("DRVAL1") or 0
                key = (
                    "deep"
                    if z >= 5
                    else "channel"
                    if z >= 3
                    else "shoal"
                    if z > 0
                    else "unknown"
                )
        elif k == "LNDARE" and g.geom_type == "Polygon":
            key = "land"
        elif k == "FAIRWY":
            key = "fairway"
        elif (
            k == "BRIDGE" and p["source_cell"] == b["cell"] and p["RCID"] in b["parts"]
        ):
            # Midpoints of each pair of vertices across the narrow span edges.
            xy = sh.get_coordinates(g)[:-1]
            axis = xy[xy[:, 1].argmax()] - xy[xy[:, 1].argmin()]
            chain = xy @ (axis / np.linalg.norm(axis))
            ends = np.array(
                [
                    xy[chain < chain.min() + 4].mean(axis=0),
                    xy[chain > chain.max() - 4].mean(axis=0),
                ]
            )
            bridge[p["RCID"]] = ends.round(2).tolist()
            key = "bridge"
        elif k in ("BCNLAT", "BOYLAT", "OBSTRN"):
            marks.append([*np.round(g.centroid.coords[0], 1), k, p.get("OBJNAM") or k])
            continue
        else:
            continue
        layers.setdefault(key, []).append(g)
    shapes = {name: sh.union_all(groups) for name, groups in layers.items()}
    water = sh.union_all(
        [shapes[key] for key in ("deep", "channel", "shoal", "unknown")]
    )
    # The chart covers part of the DEM. Only the river perimeter is a coast.
    coast = water.boundary.intersection(_project(region, frame).buffer(-1))
    width, height = frame.project(east, north)
    chart = {}
    for key, layer in shapes.items():
        if key == "land":
            continue
        chart[key] = [
            [sh.get_coordinates(ring).round(1).tolist() for ring in sh.get_rings(poly)]
            for poly in sh.get_parts(layer.simplify(0.7))
            if poly.geom_type == "Polygon"
        ]
    return (
        frame,
        water,
        coast,
        shapes,
        dict(
            width=2 * width,
            height=2 * height,
            longitude=frame.longitude,
            latitude=frame.latitude,
            chart=chart,
            marks=marks,
            bridge=[bridge[k] for k in b["parts"]],
        ),
    )


def _terrain(spec, frame, water, coast, dry):
    """Sample the retained DEM and insert a finer line along the charted shoreline.

    XY are quantized in normalized atlas coordinates. Z is relative to a visual
    pool plane in decimetres. No elevation samples enter a depth package.
    """
    west, south, east, north = spec["bounds"]
    hx, hy = frame.project(east, north)
    with np.load(MANIFEST.with_name(spec["elevation"]["file"])) as data:
        u, v, z = data["x"], data["y"], data["z"]
    x, y = frame.project(u, v)
    rim = sh.get_coordinates(sh.segmentize(coast.simplify(1.0), 12))
    shore = cKDTree(rim)
    # Dense at the waterline, coarser in the distance. Sampling native DEM
    # posts avoids fabricating relief at finer-than-source scales.
    rows, cols = np.mgrid[: len(v) : 2, : len(u) : 2]
    grid = np.c_[x[cols.ravel()], y[rows.ravel()]]
    near = shore.query(grid, distance_upper_bound=850)[0]
    coarser = (rows.ravel() % 6 == 0) & (cols.ravel() % 6 == 0)
    grid = grid[(near < 850) | coarser]
    sh.prepare(water)
    grid = grid[~sh.contains_xy(water, *grid.T)]
    near = shore.query(grid)[0]
    zz = map_coordinates(
        z,
        [(y[0] - grid[:, 1]) / (y[0] - y[1]), (grid[:, 0] - x[0]) / (x[1] - x[0])],
        order=1,
        mode="nearest",
    )
    h = np.maximum(0.4, zz - spec["elevation"]["visualZeroM"]) * np.minimum(
        1.0, near / 22
    )
    sh.prepare(dry)
    h = np.where(sh.contains_xy(dry, *grid.T), np.minimum(h, 0.5), h)
    xyz = np.vstack((np.c_[rim, np.zeros(len(rim))], np.c_[grid, h]))
    # Quantize prior to triangulation to remove duplicate shoreline points.
    scale = [2 * hx, 2 * hy, 1]
    packed = np.clip(
        np.round((xyz / [2 * hx, 2 * hy, 1] + [0.5, 0.5, 0]) * [65535, 65535, 10]),
        0,
        65535,
    ).astype("<u2")
    packed = np.unique(packed, axis=0)
    xy = (packed[:, :2] / 65535 - 0.5) * scale[:2]
    tri = Delaunay(xy).simplices
    center = xy[tri].mean(axis=1)
    tri = tri[~sh.contains_xy(water, *center.T)]
    dtype = "<u2" if len(packed) < 65536 else "<u4"
    return dict(
        vertices=_binary(packed.tobytes()),
        indices=_binary(tri.astype(dtype).tobytes()),
        wide=dtype == "<u4",
    )


def _weather(site, shores):
    """Recalculate the three westward fetches, holding station wind and flow fixed."""
    origin = sh.Point(site["x"], site["y"])
    rays = []
    for angle in np.radians([260, 270, 280]):
        ray = sh.LineString(
            [
                origin.coords[0],
                (site["x"] + 12000 * np.sin(angle), site["y"] + 12000 * np.cos(angle)),
            ]
        )
        hit = ray.intersection(shores)
        if hit.is_empty:
            raise ValueError("Fetch outside chart")
        rays.append(origin.distance(hit))
    site["fetch"] = rays
    weather = {}
    base = gorge.forcing()["fetch"]
    for name in ("Gorge breeze", "Gorge blow"):
        row = deepcopy(gorge.weather(name))
        for component, ratio in (
            (row, (rays[0] + rays[2]) / (base[0] + base[2])),
            (row["jonswap"]["swell"], rays[1] / base[1]),
        ):
            component["hs"] *= ratio**0.5
            component["period"] *= ratio ** (1 / 3)
            if component["period"] < 1:
                raise ValueError(f"Fetch shorter than the supported spectrum {site}")
        row["jonswap"]["depth"] = site["depth"]
        weather[name] = row
    return weather


def cell_cm(data, meta, x, y):
    """Read a 2 m cell directly from the retained SW-first RLE package."""
    nx, ny = meta["tileShape"]
    i, j = (
        int((p - o) // meta["cellM"])
        for p, o in zip([x, y], meta["lower"], strict=True)
    )
    size = meta["tileSide"]
    if min(i, j) < 0 or i >= nx * size or j >= ny * size:
        raise ValueError("Outside the regional package")
    tile = i // size + nx * (j // size)
    offset, runs, _, _ = charts.ENTRY.unpack_from(
        data, charts.HEADER.size + tile * charts.ENTRY.size
    )
    index = i % size + size * (j % size)
    for k in range(runs):
        width, z = struct.unpack_from("<HH", data, offset + 4 * k)
        if index < width:
            return z
        index -= width
    return 0


def compile_atlas(spec, package=None):
    """Return offline 3D geometry, geographic overlays and site-relative trials."""
    data, meta = package or charts.load_package()
    frame, water, coast, layers, atlas = _layers(spec)
    if not np.allclose(
        meta["origin"], [frame.longitude, frame.latitude], rtol=0, atol=1e-8
    ):
        raise ValueError("Different horizontal chart and visual origins")
    sites = []
    for entry in spec["sites"]:
        x, y = frame.project(entry["longitude"], entry["latitude"])
        line = sh.LineString([(x, y), (x + 50, y)])
        if not water.contains(line) or layers["fairway"].intersects(line):
            raise ValueError("Review site " + entry["name"])
        depths = [cell_cm(data, meta, x + k, y) for k in range(51)]
        if min(depths) <= 0 or max(depths) >= reach.CLOSED:
            raise ValueError("Uncovered sampling line")
        site = entry | dict(
            x=x, y=y, depth=depths[0] / 100, minimum=min(depths) / 100, eastScale=1
        )
        site["weather"] = _weather(site, layers["land"])
        sites.append(site)
    x, y = frame.project(gorge.HATCH.longitude, gorge.HATCH.latitude)
    return atlas | dict(
        regional=meta,
        sites=sites,
        imagery="data:image/jpeg;base64,"
        + _binary(MANIFEST.with_name(spec["imagery"]["file"]).read_bytes()),
        mesh=_terrain(spec, frame, water, coast, layers["dry"]),
        hatchery=dict(
            name="Spring Creek Hatchery",
            id=3,
            latitude=gorge.HATCH.latitude,
            longitude=gorge.HATCH.longitude,
            x=x,
            y=y,
            eastScale=np.cos(np.radians(frame.latitude))
            / np.cos(np.radians(gorge.HATCH.latitude)),
        ),
        credit=spec["rights"]["credit"],
    )


def install(scenes, maps, atlas, initial):
    """Configure six selectable departures from the same continuous chart."""
    meta = atlas["regional"]
    for site in atlas["sites"]:
        job = deepcopy(scenes["clear"])
        j = site["name"]
        job["scenario"].update(
            deepcopy(site["weather"]["Gorge breeze"]), name=j, end=50
        )
        chart = deepcopy(maps["clear"])
        chart.update(
            region=dict(
                origin=[site["x"], site["y"]], target=[50, 0], revision=meta["revision"]
            ),
            checksum=meta["crc32"],
            truth=[],
            package=[],
        )
        ident = dict(reach=meta["reach"], reference=meta["reference"])
        for _, level in chart["levels"]:
            level.update(ident)
        chart["policy"].update(
            ident,
            flow=job["scenario"]["current"][:2],
            start=meta["valid_from"],
            valid_to=meta["valid_to"],
        )
        maps[j] = chart
        job["reach"] = deepcopy(chart)
        scenes[j] = job
    if initial not in {s["name"] for s in atlas["sites"]}:
        raise ValueError("The selected start is outside the reach")
    return scenes[initial]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crop", type=Path)
    args = parser.parse_args()
    if args.crop:
        crop(args.crop)
    for item in compile_atlas(read_spec(MANIFEST))["sites"]:
        print(item["name"], item["depth"], item["minimum"], np.round(item["fetch"]))
