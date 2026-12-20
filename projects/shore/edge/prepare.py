"""Build a proposed local restriction against a fully checked BD02 base.

Use the pinned trial region and retained simulation clock. An administrator
reviews the output independently before provisioning a pin. This program never
signs, installs, opens water or modifies the checked-in reference package.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from zlib import crc32

import numpy as np
import shapely as sh
from shapely.geometry import shape
from sysml_python import execution_session

from tools.boat_analysis.environment import region as bd
from tools.boat_analysis.science import science_model


def grid(data, nx, ny):
    """Decode SW-first centimetres and verify address, length, codes and CRC."""
    start = bd.HEADER.size + nx * ny * bd.ENTRY.size
    body = np.zeros((ny * bd.SIDE, nx * bd.SIDE), dtype="<u2")
    for tile in range(nx * ny):
        entry = bd.ENTRY.unpack_from(data, bd.HEADER.size + tile * bd.ENTRY.size)
        if not any(entry):
            continue
        offset, count, coarse, check = entry
        if not 0 < count <= 1024 or offset != start:
            raise ValueError("Noncontiguous tile directory")
        raw = data[offset : offset + 4 * count]
        if (
            len(raw) != count * 4
            or crc32(struct.pack("<IIHH", tile, offset, count, coarse) + raw) != check
        ):
            raise ValueError("Invalid tile payload")
        pairs = np.frombuffer(raw, dtype="<u2").reshape(-1, 2)
        lengths, codes = pairs.T
        if (
            lengths.sum() != 1024
            or not lengths.min()
            or ((codes > 65530) & (codes < bd.CLOSED)).any()
        ):
            raise ValueError("Invalid tile run")
        if coarse != (int(codes.min()) if codes.max() < bd.CLOSED else 0):
            raise ValueError("Bad tile summary")
        y, x = divmod(tile, nx)
        body[y * 32 : y * 32 + 32, x * 32 : x * 32 + 32] = np.repeat(
            codes, lengths
        ).reshape(32, 32)
        start += 4 * count
    if start != len(data):
        raise ValueError("Unreferenced bytes")
    return body


def restrict(body, frame, lower, overlay, bounds):
    """Intersect finite WGS84 polygons with known charted water only.

    Inflate the exclusion to cover every touched square. Never change dry,
    unknown, previously closed or previously vegetated cells to water.
    """
    if overlay.get("type") != "FeatureCollection" or not overlay.get("features"):
        raise ValueError("Expected a nonempty WGS84 FeatureCollection")
    left, bottom = lower
    rows = []
    for feature in overlay["features"]:
        p = feature["properties"]
        kind = p["kind"]
        geom = shape(feature["geometry"])
        if (
            kind not in ("weed", "closed", "suspected")
            or not isinstance(p.get("source"), str)
            or not p["source"].strip()
            or geom.geom_type not in ("Polygon", "MultiPolygon")
            or geom.is_empty
            or not geom.is_valid
            or geom.has_z
            or not sh.box(*bounds).covers(geom)
        ):
            raise ValueError("Bad exclusion or missing provenance")
        exclusion = sh.buffer(
            sh.transform(geom, frame.project, interleaved=False), bd.HALF_DIAGONAL
        )
        x0, y0, x1, y1 = exclusion.bounds
        x = left + bd.CELL * (np.arange(body.shape[1]) + 0.5)
        y = bottom + bd.CELL * (np.arange(body.shape[0]) + 0.5)
        i = np.flatnonzero((x >= x0) & (x <= x1))
        j = np.flatnonzero((y >= y0) & (y <= y1))
        if not len(i) or not len(j) or len(i) * len(j) > 4_000_000:
            raise ValueError("Expected a local restriction")
        section = body[j[0] : j[-1] + 1, i[0] : i[-1] + 1]
        mask = (
            sh.intersects_xy(exclusion, x[i][None, :], y[j][:, None])
            & (section > 0)
            & (section < bd.CLOSED)
        )
        if not mask.any():
            raise ValueError("No charted water in exclusion")
        section[mask] = bd.CLOSED if kind == "closed" else bd.WEED
        rows.append(dict(kind=kind, cells=int(mask.sum()), source=p["source"]))
    return rows


@execution_session()
def prepare(out, revision, valid_from, valid_to, overlay):
    """Return a proposed pin without granting authorization or extending survey validity."""
    data, base = bd.load_package()
    spec, _ = bd.inputs()
    identity = bd.settings(science_model())
    if any(base[k] != v for k, v in identity.items()):
        raise ValueError("Checked-in package differs from model")
    if not (
        base["revision"] < revision <= 2**32 - 1
        and base["valid_from"] <= valid_from < valid_to <= base["valid_to"]
    ):
        raise ValueError("Revision must increase within reviewed trial validity")
    proposed = identity | dict(
        revision=revision, valid_from=valid_from, valid_to=valid_to
    )
    frame = bd.LocalFrame(*base["origin"])
    features = json.loads(overlay.read_bytes())
    a = grid(data, *base["tileShape"])
    edits = restrict(a, frame, base["lower"], features, spec["bounds"])
    package, _, _ = bd.encode(a, frame, *base["lower"], proposed)
    del a
    source = dict(
        source=base["sourceSha256"],
        inputs=base["inputsSha256"],
        base=base["sha256"],
        runtime=bd.REVISION,
        overlay=features,
        edits=edits,
        producer=bd.fingerprint(Path(__file__).read_bytes()),
    )
    record = (
        json.dumps(source, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"
    )
    pin = dict(
        sha256=sha256(package).hexdigest(),
        crc32=crc32(package),
        bytes=len(package),
        reach_id=base["reach"],
        datum=base["reference"],
        revision=revision,
        valid_from=valid_from,
        valid_to=valid_to,
        source_sha256=sha256(record).hexdigest(),
    )
    out.mkdir(parents=True, exist_ok=True)
    name = out / pin["sha256"]
    for suffix, content in (
        (".bd02", package),
        (".provenance.json", record),
        (".json", json.dumps(pin, sort_keys=True, indent=2).encode() + b"\n"),
    ):
        target = name.with_suffix(suffix)
        if target.exists() and target.read_bytes() != content:
            raise ValueError("Review files already exist with different provenance")
        target.write_bytes(content)
    return pin


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--revision", required=True, type=int)
    parser.add_argument("--valid-from", required=True, type=int)
    parser.add_argument("--valid-to", required=True, type=int)
    parser.add_argument("--overlay", required=True, type=Path)
    print(json.dumps(prepare(**vars(parser.parse_args())), indent=2))
