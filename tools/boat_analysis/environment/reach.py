"""Compile reviewed local ENU data into fixed BD01 tiles for VC1 and the twin."""

import math
import struct
import json
from pathlib import Path
from hashlib import sha256

from shapely import box, transform, unary_union
from shapely.geometry import shape

from .course import LocalFrame

LAND, WEED, CLOSED = 65535, 65534, 65533


def tile_index(i, j):
    """Index in 8 by 8 tiles, west to east then south to north."""
    return (j // 8 * 8 + i // 8) * 64 + j % 8 * 8 + i % 8


def pack(cells, reach, reference, valid_to):
    """Encode depth in whole cm rounded down. Zero is unknown. Checksum detects corruption only."""
    body = struct.pack("<4sIIQ3072H", b"BD01", reach, reference, valid_to, *cells)
    checksum = 2166136261
    for b in body:
        checksum = ((checksum ^ b) * 16777619) & 0xFFFFFFFF
    return body + struct.pack("<I", checksum)


def compile_chart(enc, review, out):
    """Build a 128 by 96 m ENU window. Require review metadata and full cell coverage.

    ENC GeoJSON must use WGS84 and metre DRVAL1 values. Supplementary polygons
    are local metres. XYZ soundings must already be registered to the approved
    horizontal and vertical references. They can only reduce chart depths.
    """
    for key in (
        "longitude",
        "latitude",
        "datum",
        "survey",
        "rights",
        "reach",
        "reference",
        "valid_to",
        "reviewer",
    ):
        if not review.get(key):
            raise ValueError("missing review field " + key)
    frame = LocalFrame(review["longitude"], review["latitude"])
    layers = []
    boundary = box(-32, -48, 96, 48)
    raw = Path(enc).read_bytes()
    for f in json.loads(raw)["features"]:
        if not f["geometry"]:
            continue
        a = f["properties"]
        k = a["object_class"]
        z = a.get("DRVAL1")
        if k == "DEPARE":
            code = 0 if z is None else max(0, min(65530, math.floor(z * 100)))
        elif k in ("LNDARE", "COALNE"):
            code = LAND
        elif k in (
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
        ):
            code = CLOSED
        else:
            continue
        geom = transform(shape(f["geometry"]), frame.project, interleaved=False)
        if geom.intersects(boundary):
            if not geom.is_valid:
                raise ValueError("invalid geometry")
            layers.append((geom, code))
    for f in review.get("overlays", []):
        layers.append(
            (
                shape(f["geometry"]),
                {"weed": WEED, "suspected": WEED, "closed": CLOSED, "land": LAND}[
                    f["kind"]
                ],
            )
        )
    water = unary_union([g for g, c in layers if 0 < c < CLOSED])
    cells = [0] * 3072
    for i in range(64):
        for j in range(48):
            x, y = i * 2 - 32, j * 2 - 48
            cell = box(x, y, x + 2, y + 2)
            values = [c for g, c in layers if g.intersects(cell)]
            if values:
                if max(values) >= CLOSED:
                    code = max(values)
                elif water.covers(cell):
                    code = min(values)
                else:
                    code = 0
                cells[tile_index(i, j)] = code
    for x, y, d in review.get("usace_xyz_m", []):
        if -32 <= x < 96 and -48 <= y < 48:
            k = tile_index(math.floor((x + 32) / 2), math.floor((y + 48) / 2))
            if cells[k] < CLOSED:
                cells[k] = min(cells[k], max(0, math.floor(100 * d)))
    data = pack(cells, review["reach"], review["reference"], review["valid_to"])
    manifest = dict(
        review=review,
        source_sha256=sha256(raw).hexdigest(),
        package_sha256=sha256(data).hexdigest(),
        checksum=int.from_bytes(data[-4:], "little"),
        wet_cells=sum(0 < c < CLOSED for c in cells),
    )
    if out is None:
        return data, manifest
    out = Path(out)
    out.write_bytes(data)
    out.with_suffix(".json").write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    import sys

    print(
        compile_chart(
            sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), sys.argv[3]
        )
    )
