"""Shore compiler and independent verifier for the onboard BD02 reach.

Read the reviewed WGS84 ENC extract and the SC-01 simulation clock. Use the
same local metre frame as the regional viewer. Only the navigation cells go
to VC1. The independent relief and imagery never supply water depths.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
from zlib import crc32

import numpy as np
import shapely as sh
from shapely.geometry import shape
from scipy import ndimage

from .course import LocalFrame
from .reach import CLOSED, LAND, WEED
from ..model.runtime import ROOT, REVISION

FOLDER = ROOT / "evidence/course/hood-lyle"
SOURCE = FOLDER / "sources.json"
RUST = ROOT / "libraries/autonomy/src/columbia.rs"
HEADER = struct.Struct("<4sHHIIQQiiiiHHHHII")
ENTRY = struct.Struct("<IHHI")
SIDE, CELL = 32, 2
PITCH = SIDE * CELL
BLOCKED = {
    "RESARE",
    "LOKBSN",
    "OBSTRN",
    "UWTROC",
    "WRECKS",
    "BRIDGE",
    "DAMCON",
    "PONTON",
    "SLCONS",
    "UNSARE",
    "BCNLAT",
    "MORFAC",
    "BOYLAT",
}
# GEOS rounds buffer corners with 8 chords per quadrant. Inflate to enclose
# the entire 2 m square even midway along one chord. A tiny clearance avoids
# admitting touches on a corner. False closures are preferable at this scale.
HALF_DIAGONAL = CELL / math.sqrt(2) / math.cos(math.pi / 32) + 1e-4


def fingerprint(raw):
    """Hash text independently of platform checkout line endings."""
    return sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def settings(model):
    """Read the approved simulation identity from the pinned science model."""

    def value(name):
        return model.eval("BlueDogScience::bridgeToLyle." + name)

    if ROOT / value("sourceManifest") != SOURCE:
        raise ValueError("Wrong region source")
    return dict(
        reach=value("reachId"),
        reference=value("chartReference"),
        valid_from=value("validFromUtcS"),
        valid_to=value("validToUtcS"),
        revision=value("revision"),
    )


def inputs():
    """Verify the original ENC bytes before using any geometry."""
    spec = json.loads(SOURCE.read_bytes())
    raw = (ROOT / spec["chart"]["file"]).read_bytes()
    if fingerprint(raw) != spec["chart"]["sha256"]:
        raise ValueError("Unreviewed ENC revision")
    return spec, raw


def _layers(spec, raw, frame):
    extent = sh.box(*spec["bounds"])
    groups = defaultdict(list)
    cells = set()
    for row in json.loads(raw)["features"]:
        a = row["properties"]
        kind = a["object_class"]
        if kind not in BLOCKED | {"LNDARE", "COALNE", "DEPARE"}:
            continue
        if not row["geometry"]:
            raise ValueError("Missing navigation geometry")
        g = shape(row["geometry"])
        if not g.intersects(extent):
            continue
        if not g.is_valid:
            raise ValueError("Invalid navigation geometry")
        cells.add(a["source_cell"])
        if kind == "DEPARE":
            # Whole cm, lower end only. Drying and zero-depth areas are unknown.
            code = max(0, min(65530, math.floor(100 * (a.get("DRVAL1") or 0))))
        else:
            code = LAND if kind in ("LNDARE", "COALNE") else CLOSED
        groups[code].append(
            sh.transform(g.intersection(extent), frame.project, interleaved=False)
        )
    for obj in spec.get("navigationOverlays", []):
        # Overlay coordinates follow the same WGS84 convention as the ENC.
        g = shape(obj["geometry"])
        if not g.is_valid or not g.intersects(extent):
            raise ValueError("Unusable local exclusion")
        code = {"weed": WEED, "suspected": WEED, "closed": CLOSED, "land": LAND}[
            obj["kind"]
        ]
        groups[code].append(
            sh.transform(g.intersection(extent), frame.project, interleaved=False)
        )
    return {k: sh.union_all(v) for k, v in groups.items()}, sorted(cells)


def raster(layers, x, y):
    """Return a SW-origin depth grid, indexed [north,east], in centimetres.

    Unknown wins at coverage gaps. Buffer each positive band outwards, paint
    from deep to shallow, then trim to the eroded *union* of charted water.
    Thus crossings of surveyed depth contours retain the lesser depth.
    """

    def paint(g, target, code):
        if g.is_empty:
            return
        x1, y1, x2, y2 = g.bounds
        a, b = np.searchsorted(x, [x1, x2])
        c, d = np.searchsorted(y, [y1, y2])
        sh.prepare(g)
        for i in range(c, d, 256):
            j = min(d, i + 256)
            mask = sh.contains_xy(g, x[None, a:b], y[i:j, None])
            target[i:j, a:b][mask] = code

    depths = sorted((k for k in layers if 0 < k < CLOSED), reverse=True)
    if not depths:
        raise ValueError("No depth coverage")
    data = np.zeros((len(y), len(x)), dtype="<u2")
    wet = np.zeros_like(data, dtype=bool)
    whole = sh.union_all([layers[k] for k in depths])
    paint(sh.buffer(whole, -HALF_DIAGONAL), wet, True)
    for k in depths:
        paint(sh.buffer(layers[k], HALF_DIAGONAL), data, k)
    data[~wet] = 0
    for k in (0, CLOSED, WEED, LAND):
        if k in layers:
            paint(sh.buffer(layers[k], HALF_DIAGONAL), data, k)
    return data


def encode(data, frame, left, bottom, identity):
    """Encode a dense SW-first directory and row-major RLE runs per tile."""
    ny, nx = (n // SIDE for n in data.shape)
    if not (0 < nx <= 448 and 0 < ny <= 304 and data.shape == (ny * SIDE, nx * SIDE)):
        raise ValueError("Unrepresentable extent")
    body = bytearray(HEADER.size + ENTRY.size * nx * ny)
    coarse = np.zeros((ny, nx), dtype="<u2")
    present = 0
    for j in range(ny):
        band = (
            data[j * SIDE : (j + 1) * SIDE]
            .reshape(SIDE, nx, SIDE)
            .transpose(1, 0, 2)
            .reshape(nx, -1)
        )
        lo = band.min(1)
        hi = band.max(1)
        coarse[j] = np.where(hi < CLOSED, lo, 0)
        for i in np.flatnonzero(hi):
            row = band[i]
            if lo[i] == hi[i]:
                encoded = struct.pack("<HH", SIDE**2, int(lo[i]))
            else:
                starts = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1]
                runs = np.empty((len(starts), 2), dtype="<u2")
                runs[:, 0] = np.diff(starts, append=SIDE**2)
                runs[:, 1] = row[starts]
                encoded = runs.tobytes()
            ENTRY.pack_into(
                body,
                HEADER.size + (j * nx + int(i)) * ENTRY.size,
                len(body),
                len(encoded) // 4,
                int(coarse[j, i]),
                crc32(
                    struct.pack(
                        "<IIHH",
                        j * nx + int(i),
                        len(body),
                        len(encoded) // 4,
                        int(coarse[j, i]),
                    )
                    + encoded
                ),
            )
            body.extend(encoded)
            present += 1
    HEADER.pack_into(
        body,
        0,
        b"BD02",
        HEADER.size,
        0,
        identity["reach"],
        identity["reference"],
        identity["valid_from"],
        identity["valid_to"],
        round(frame.longitude * 1e7),
        round(frame.latitude * 1e7),
        left,
        bottom,
        nx,
        ny,
        SIDE,
        CELL,
        len(body),
        identity["revision"],
    )
    return bytes(body), coarse, present


def _binding(manifest):
    digest = ", ".join(str(b) for b in bytes.fromhex(manifest["sha256"]))
    return (
        "//! Generated by tools.boat_analysis.environment.region for the SC-01 offline chart.\n"
        f"pub const REVISION: u32 = {manifest['revision']};\n"
        f"pub const CRC32: u32 = {manifest['crc32']};\n"
        "#[rustfmt::skip]\n"
        f"pub const SHA256: [u8; 32] = [{digest}];\n"
    )


def build(folder, binding, model):
    """Generate a candidate package and explicit trust pin for joint review."""
    spec, raw = inputs()
    identity = settings(model)
    w, s, e, n = spec["bounds"]
    frame = LocalFrame(round((w + e) / 2, 7), round((s + n) / 2, 7))
    west, south = frame.project(w, s)
    east, north = frame.project(e, n)
    # Keep the six start points on fully covered planning tiles, clear of
    # mixed dry/wet tiles at Lyle. Integer cell phase leaves every original
    # two-metre sounding, clearance and exclusion unchanged.
    left = math.floor(west / PITCH) * PITCH
    bottom = math.floor((south - 20) / PITCH) * PITCH + 20
    x = np.arange(left + CELL / 2, math.ceil(east / PITCH) * PITCH, CELL)
    y = bottom + (np.arange(math.ceil((north - bottom) / PITCH) * SIDE) + 0.5) * CELL
    layers, cells = _layers(spec, raw, frame)
    print("Raster", len(x), len(y), cells, flush=True)
    data = raster(layers, x, y)
    package, coarse, count = encode(data, frame, left, bottom, identity)
    labels, _ = ndimage.label(coarse > 0)
    sites = []
    for site in spec["sites"]:
        px, py = frame.project(site["longitude"], site["latitude"])
        i, j = math.floor((px - left) / CELL), math.floor((py - bottom) / CELL)
        col, row = i // SIDE, j // SIDE
        sites.append(
            dict(
                name=site["name"],
                tile=[col, row],
                cellCm=int(data[j, i]),
                coarseCm=int(coarse[row, col]),
                component=int(labels[row, col]),
            )
        )
    if (
        not sites
        or not sites[0]["component"]
        or len({v["component"] for v in sites}) != 1
    ):
        raise ValueError(f"Disconnected regional chart sites: {sites}")
    manifest = identity | dict(
        format="BD02",
        sha256=sha256(package).hexdigest(),
        crc32=crc32(package),
        bytes=len(package),
        origin=[frame.longitude, frame.latitude],
        lower=[left, bottom],
        tileShape=list(reversed(coarse.shape)),
        tileSide=SIDE,
        cellM=CELL,
        present=count,
        depthCells=int(np.count_nonzero((data > 0) & (data < CLOSED))),
        sites=sites,
        sourceCells=cells,
        source=spec["chart"]["file"],
        sourceSha256=fingerprint(raw),
        inputsSha256=fingerprint(SOURCE.read_bytes()),
        runtime=REVISION,
        use="Simulation trial only. Lower bounds in cm. Zero or missing means unknown. No live stage or release authority.",
    )
    print(manifest, flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "columbia.bd02").write_bytes(package)
    (folder / "columbia.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    binding.write_text(_binding(manifest), encoding="utf8", newline="\n")


def load_package():
    """Load the exact reviewed bytes and manifest for one native or browser batch."""
    spec, _ = inputs()
    record = json.loads((FOLDER / "columbia.json").read_bytes())
    data = (FOLDER / "columbia.bd02").read_bytes()
    if (
        record["sha256"] != sha256(data).hexdigest()
        or record["crc32"] != crc32(data)
        or record["inputsSha256"] != fingerprint(SOURCE.read_bytes())
        or record["sourceSha256"] != spec["chart"]["sha256"]
        or RUST.read_text(encoding="utf8") != _binding(record)
    ):
        raise ValueError("Regional chart or trust pin is stale")
    verify_metadata(data, record, spec)
    return data, record


def verify_metadata(data, record, spec):
    """Reject a valid image paired with a stale frame, expiry or source set."""
    x, y = record["origin"]
    nx, ny = record["tileShape"]
    west, south, east, north = spec["bounds"]
    if (
        len(data) < HEADER.size
        or record["format"] != "BD02"
        or record["bytes"] != len(data)
        or record["runtime"] != REVISION
        or record["source"] != spec["chart"]["file"]
        or record["tileSide"] != SIDE
        or record["cellM"] != CELL
        or x != round((west + east) / 2, 7)
        or y != round((south + north) / 2, 7)
        or record["valid_to"] <= record["valid_from"]
        or [s["name"] for s in record["sites"]] != [s["name"] for s in spec["sites"]]
        or HEADER.unpack_from(data)
        != (
            b"BD02",
            HEADER.size,
            0,
            record["reach"],
            record["reference"],
            record["valid_from"],
            record["valid_to"],
            round(x * 1e7),
            round(y * 1e7),
            *record["lower"],
            nx,
            ny,
            SIDE,
            CELL,
            len(data),
            record["revision"],
        )
    ):
        raise ValueError("BD02 manifest and regional chart header differ")


if __name__ == "__main__":
    from sysml_python import execution_session
    from ..science import science_model

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with execution_session():
        build(
            args.out,
            RUST
            if args.out.resolve() == FOLDER.resolve()
            else args.out / "columbia.rs",
            science_model(),
        )
