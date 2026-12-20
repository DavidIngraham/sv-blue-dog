"""Independent BD02 acceptance checks for the real corridor and source masks."""

import struct
from zlib import crc32
import numpy as np
import pytest
import shapely as sh
from scipy import ndimage

from tools.boat_analysis.environment import region as r


def test_check_every_directory_entry():
    """Independently expand every run count, clearance bound and checksum."""
    data, meta = r.load_package()
    nx, ny = meta["tileShape"]
    cursor = 64 + nx * ny * 12
    clear = np.zeros(nx * ny, dtype=np.uint16)
    covered = 0
    present = 0
    for i in range(nx * ny):
        addr = 64 + 12 * i
        offset, n, low, check = struct.unpack_from("<IHHI", data, addr)
        if not offset:
            assert not (n or low or check)
            continue
        assert cursor == offset and 1 <= n <= 1024
        present += 1
        raw = data[offset : offset + n * 4]
        assert crc32(struct.pack("<I", i) + data[addr : addr + 8] + raw) == check
        total = 0
        actual = 65535
        for length, depth in struct.iter_unpack("<HH", raw):
            assert length and depth not in (65531, 65532)
            total += length
            if 0 < depth <= 65530:
                covered += length
                actual = min(actual, depth)
            else:
                actual = 0
        assert total == 1024 and actual == low
        clear[i] = low
        cursor += n * 4
    assert (
        cursor == len(data)
        and present == meta["present"]
        and covered == meta["depthCells"]
    )
    labels, _ = ndimage.label(clear.reshape(ny, nx) > 0)
    assert 0 < present < nx * ny and nx * ny > 100000 and covered > 6000000
    assert len(meta["sites"]) == 6
    for site in meta["sites"]:
        x, y = site["tile"]
        assert labels[y, x] == site["component"] == meta["sites"][0]["component"] > 0
        assert 0 < clear[y * nx + x] == site["coarseCm"] <= site["cellCm"]


def test_partial_cells_boundaries_and_overlays():
    """Use exact small shapes to expose corner touches and thin gaps in metres."""
    v = np.arange(1, 21, 2)
    outer = sh.box(0, 0, 20, 20)
    shallow = sh.box(9.9, 9.9, 10.1, 10.1)
    grid = r.raster({500: outer, 80: shallow}, v, v)
    assert not grid[0].any() and not grid[:, -1].any()
    assert (grid[4:6, 4:6] == 80).all()
    assert grid[2, 2] == 500
    for mask in (r.WEED, r.LAND, r.CLOSED, 0):
        block = r.raster({500: outer, mask: sh.Point(10, 10)}, v, v)
        assert (block[4:6, 4:6] == mask).all()
        assert block[2, 2] == 500
    split = r.raster({500: sh.box(0, 0, 10, 20), 140: sh.box(10, 0, 20, 20)}, v, v)
    assert list(split[4, 3:6]) == [500, 140, 140]
    gap = r.raster({500: outer.difference(sh.box(9.999, 0, 10.001, 20))}, v, v)
    assert not gap[4, 4:6].any()


def test_unchanged_image_cannot_be_relabelled():
    """Changing geography or validity in a sidecar cannot move an approved chart."""
    data, meta = r.load_package()
    spec, _ = r.inputs()
    for k, v in dict(
        bytes=len(data) - 1,
        origin=[0, 0],
        lower=[0, 0],
        reference=2,
        revision=9,
        tileShape=[4, 2],
        reach=9,
        valid_to=meta["valid_to"] + 3600,
        sites=[],
    ).items():
        with pytest.raises(ValueError):
            r.verify_metadata(data, meta | {k: v}, spec)
    with pytest.raises(ValueError):
        r.verify_metadata(data[:42], meta, spec)


def test_synthetic_encode_covers_mixed_and_absent_tile():
    """Exercise the compiler against a nonuniform tiny fragment independent of the retained image."""
    data = np.zeros((32, 96), dtype="<u2")
    data[:, :64] = 120
    data[3, 9] = r.CLOSED
    data[13, 38] = 30
    image, low, count = r.encode(
        data,
        r.LocalFrame(-121.4, 45.7),
        -100,
        -90,
        dict(reach=1, reference=2, valid_from=1, valid_to=2, revision=3),
    )
    assert low.tolist() == [[0, 30, 0]] and count == 2
    assert image[88:100] == bytes(12)
    for i in range(count):
        p, n, _, _ = struct.unpack_from("<IHHI", image, 64 + 12 * i)
        codes = [
            z
            for length, z in struct.iter_unpack("<HH", image[p : p + 4 * n])
            for _ in range(length)
        ]
        np.testing.assert_array_equal(codes, data[:, i * 32 : i * 32 + 32].ravel())
    with pytest.raises(ValueError):
        r.encode(data[:30], None, 0, 0, {})
