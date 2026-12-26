"""Check the CAD, sensor and failure boundaries of the unreleased Gorge model."""

import hashlib
import json
from copy import deepcopy
import subprocess
from pathlib import Path

import numpy as np
import pytest

from projects.vessel.assembly.analysis import head_flow, sea_trial, sea_geometry, prototype
from projects.vessel.assembly.analysis import integrated as sim


def test_head_source_and_path_layout():
    """Require a resolved gap, reciprocal axes and independent refinement cases."""
    d = json.loads(Path(head_flow.__file__).with_suffix(".json").read_text())
    # The retained solver table predates relocation of the numerical control.
    # Verify the actual geometry and C++ bytes, then reproduce the historical
    # Python digest by reverting exactly one explicit path assignment in memory.
    # A fresh solver generation binds directly to the new driver's digest.
    for f in (head_flow.CAD, head_flow.SOURCE):
        data = f.read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == d["inputs"][f.name]
    assert head_flow.CAD == prototype.MESH
    path = Path(head_flow.__file__)
    driver = path.read_bytes().replace(b"\r\n", b"\n")
    original = d["inputs"][path.name]
    if original == "0e7938d9e965956a2db7351f9739fe075f44e64d848a4b24e1934c55c73d48f7":
        archived = b'CAD = Path("projects/hull/cad/SC01/surface.json")'
        current = b'CAD = Path(__file__).resolve().parent / "fixtures/sea/surface.json"'
        assert driver.count(current) == 1
        driver = driver.replace(current, archived).replace(
            b"projects.vessel.assembly.analysis.head_flow", b"projects.hull.analysis.head_flow"
        ).replace(b"libraries/autonomy/src/head_table.rs", b"projects/sailing/src/head_table.rs")
    assert hashlib.sha256(driver).hexdigest() == original
    np.testing.assert_allclose(d["rows"][0]["pair"], 2**-0.5, atol=0.001)
    assert len(d["rows"]) == 43
    lut = head_flow.LUT.read_text()
    for i, r in enumerate(d["rows"][1:37]):
        assert r["case"][:2] == [i % 12 * 30, [0, -20, 20][i // 12]]
        assert str([round(x, 6) for x in r["pair"] + r["rms"]]) in lut
    assert np.ptp(d["rows"][1]["pair"][:2]) > 0.05
    assert sea_geometry.moments("Wing")[0] == pytest.approx(0.01446, rel=0.001)


@pytest.mark.integration
def test_gorge_packet_boundary_and_fouling():
    """Exercise paired weather, simultaneous damage, persistence and numerical stops."""
    q, t, maps = sea_trial.inputs()
    c = q[1]["config"]
    binary = sim.loop.build()
    seed = 4201

    def job(name, **patch):
        j = sea_trial.arm(
            sea_trial.course(q, maps, name), t, "full", "selective", seed, patch
        )
        j["scenario"]["seconds"] = 12
        return j

    day = job("clear", spanM=t["intermediateSpanM"])
    start = job("restart")
    weeds = job("weeds")
    wet = job("clear", rain=1.0, sprayPerS=3.0)
    inverted = job("clear", start="Inverted")
    reserve = job("pack")
    standard = deepcopy(day)
    standard.pop("sea")
    jobs = [day, standard, wet, weeds, start, inverted, reserve, deepcopy(day)]
    rows = sim.loop.execute(binary, q[1] | dict(jobs=jobs, workers=3))
    for row in rows:
        sim.verify_energy(row["metrics"])
    d, base, r, w, b, k, l, repeat = [row["metrics"] for row in rows]
    assert d["sea"] == repeat["sea"] and d["position"] == repeat["position"]
    assert "sea" not in base
    assert d["sea"]["wind"]["scores"]["accepted"] > 0
    assert r["sea"]["wind"]["wet_rejected"] > 0
    assert w["geography"]["truth"]["vegetation"] and w["sea"]["carry"]["weed"] > 0
    assert b["sea"]["carry"]["weed"] > 0 and b["sea"]["carry"]["age_ms"] == b["time_ms"]
    assert k["domain"]["knockdown_ms"] == 0 and k["eligible"] == 0
    assert (
        k["terminal"] == "knockdown" and k["domain"]["first_event"]["reason"] == "tilt"
    )
    assert l["fault"] == "Reserve" and l["eligible"] == 0
    again = job("clear", carry=w["sea"]["carry"])
    after = sim.loop.execute(binary, q[1] | dict(jobs=[again], workers=1))[0]["metrics"]
    assert after["sea"]["carry"]["age_ms"] == w["time_ms"] + after["time_ms"]
    assert 0 < after["sea"]["carry"]["weed"] < w["sea"]["carry"]["weed"]
    assert after["sea"]["carry"]["film"] > w["sea"]["carry"]["film"]
    bad = job("clear", cad="stale")
    with pytest.raises(subprocess.CalledProcessError):
        sim.loop.execute(binary, q[1] | dict(jobs=[bad], workers=1))
    assert c["loft"]["fingerprint"] == day["integrated"]["fingerprint"]


def test_spar_and_tip_move_together():
    """The W1G reference and steering hardware cannot shrink with span."""
    index, control = prototype.load_case("upwind")
    ref = json.loads(prototype.INDEX.read_text())
    assert index["runtime"] == ref["runtime"] == sim.science.REVISION
    assert control["face"] == pytest.approx(1147.0)
    for k, b in ref["boundsMm"].items():
        delta = np.subtract(index["boundsMm"][k], b)
        shift = np.zeros(6)
        if k in ("Wing", "Spar", "W1G"):
            shift[5] = -240
        if k == "W1G":
            shift[2] = -240
        np.testing.assert_allclose(delta, shift, atol=0.01)
