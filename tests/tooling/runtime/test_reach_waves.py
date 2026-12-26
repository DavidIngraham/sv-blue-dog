"""SC-01 software regressions for the six offline incoming spectra. No sea-state validation."""

import gzip
import json
import math
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pytest
import shapely as sh

from projects.vessel.assembly.analysis import gorge, hood_lyle, reach_waves as waves
from tools.boat_analysis import science
from tools.boat_analysis.environment.course import LocalFrame


@pytest.fixture(scope="module")
def region():
    """One native read and one full-ENC index for all independent perturbations."""
    model = science.science_model()
    config = waves.configuration(model)
    spec = hood_lyle.read_spec(config["manifest"])
    w, s, e, n = spec["bounds"]
    frame = LocalFrame((w + e) / 2, (s + n) / 2)
    channel = waves.Channel(frame, config["source"])
    records = {
        name: waves.history(name, config["hours"])
        for name in ("Gorge breeze", "Gorge blow")
    }
    sites = []
    for location in spec["sites"]:
        x, y = frame.project(location["longitude"], location["latitude"])
        depth = next(
            z for z, band in channel.layers.items() if sh.contains_xy(band, x, y)
        )
        site = dict(name=location["name"], x=x, y=y, depth=depth)
        site["weather"] = waves.weather(channel, site, config, records)
        sites.append(site)
    return SimpleNamespace(
        frame=frame,
        west=w,
        channel=channel,
        sites=sites,
        config=config,
        records=records,
        source=waves.provenance(model, config, records),
    )


def test_reference_and_inputs(region):
    """Keep reference controls, current forcing and single-site fixtures distinct."""
    proof = region.source
    assert proof["runtime"] == science.REVISION
    assert proof["configuration"]["candidate"] == "SC-01-PV2-960"
    assert (
        proof["reference"]["sha256"]
        == "3f28e23758db2719e5e1b2da877ddb18e16b2f3055c214fdd32c78c7051346dc"
    )
    assert proof["reference"]["url"].endswith("index-CFMXxsyn.js")
    for path in [waves.SOURCE, gorge.ENC, gorge.station(2023), gorge.station(2024)]:
        data = path.read_bytes()
        if path.suffix != ".gz":
            data = data.replace(b"\r\n", b"\n")
        assert (
            proof["sha256"][path.relative_to(waves.ROOT).as_posix()]
            == sha256(data).hexdigest()
        )
    for key, tp, skew in [
        ("Hatchery marginal", 2.9, 1.0),
        ("Hatchery classic", 3.2, 1.3),
        ("Hatchery extreme", 3.6, 1.5),
    ]:
        row = gorge.weather(key)
        assert row == gorge.stress(key)
        assert row["period"] == tp
        assert row["jonswap"]["swell"] is None
        assert (row["jonswap"]["sharp"], row["jonswap"]["skew"]) == (1.25, skew)
    assert gorge.weather("Hatchery sets")["jonswap"]["swell"][
        "period"
    ] == pytest.approx(2.89, abs=0.01)
    assert gorge.weather("Gorge breeze")["jonswap"]["swell"]["period"] == pytest.approx(
        2.42, abs=0.01
    )


def test_ordinary_cases(region):
    """Exercise every fragment before it reaches the strictly typed solver."""
    assert len(region.sites) == 6
    for site in region.sites:
        table = site["weather"]
        assert set(table) == {
            "Gorge breeze",
            "Gorge blow",
            "Gorge",
            "Swell",
            "Dry calm",
            "Light",
        }
        json.dumps(site, allow_nan=False)
        for name, row in table.items():
            meta = site["development"]["trials"][name]
            assert meta["active"] and not meta.get("excludedBins", 0)
            assert set(row) == {
                "wind",
                "current",
                "hs",
                "period",
                "direction",
                "jonswap",
            }
            j = row["jonswap"]
            assert "stress_spread_deg" not in j and j["depth"] == site["depth"]
            remote = j["swell"]
            assert 1 <= row["period"] <= 15 and 1 <= remote["period"] <= 15
            if name in ("Dry calm", "Light", "Swell"):
                assert meta["periodModel"] == "fetch"
                assert meta["sourcePeakS"] == meta["generation"]["periodS"]
            else:
                assert meta["periodModel"] == "reference"
                assert row["period"] < remote["period"]
            assert 0 < math.hypot(row["hs"], remote["hs"]) <= 0.6
            assert meta["periodFloor"] == (meta["local"]["periodS"] < 1)
            shape = gorge.incoming(meta["reference"])
            for field in ("gamma", "spread_deg", "lower", "upper", "sharp", "skew"):
                assert remote[field] == shape[field]
        for name, h, s in [("Dry calm", 0.03, 0.02), ("Light", 0.08, 0.05)]:
            row = table[name]
            assert (row["wind"][0], row["hs"], row["jonswap"]["swell"]["hs"]) == (
                3,
                h,
                s,
            )
        assert (
            table["Dry calm"]["jonswap"]["swell"]["period"]
            == table["Light"]["jonswap"]["swell"]["period"]
        )
        arrival = site["development"]["trials"]["Swell"]
        assert table["Swell"]["jonswap"]["swell"]["hs"] == arrival["hsM"]
    assert [
        s["weather"]["Swell"]["jonswap"]["swell"]["period"] for s in region.sites
    ] == pytest.approx([1.885, 1.659, 1.634, 1.353, 1.382, 1.344], abs=0.003)
    assert [
        s["weather"]["Gorge breeze"]["jonswap"]["swell"]["period"] for s in region.sites
    ] == pytest.approx([2.198, 2.120, 2.022, 2.017, 1.880, 2.249], abs=0.003)


def test_corridor_stays_wet_beyond_display_crop(region):
    """Skipping an island by connecting only endpoints is an explicit failure."""
    for site in region.sites:
        d = site["development"]
        assert region.frame.unproject(*d["startEN"])[0] < region.west
        assert d["sourceFetchM"] == pytest.approx(7965, abs=2)
        path = np.array(d["corridorEN"])
        assert sh.covers(region.channel.water, sh.LineString(path))
        assert np.allclose(path[-1], [site["x"], site["y"]])
        assert d["distanceM"] == pytest.approx(sh.LineString(path).length)
        assert len(d["bearingsDeg"]) == len(d["fetchM"]) == 61
        with pytest.raises(ValueError, match="Blocked corridor"):
            region.channel.profile(path[[0, -1]])
    assert region.sites[-1]["development"]["distanceM"] > 21000


def test_older_wind_and_duration_change_arrivals(region):
    """An unchanged light atmosphere and fixed Hs must retain memory in Tp."""
    case = "Gorge breeze"
    end, w = region.records[case]
    reduced = w.copy()
    reduced[1] *= 0.5
    site = region.sites[0].copy()
    old = site["weather"]["Dry calm"]
    new = waves.weather(
        region.channel, site, region.config, region.records | {case: (end, reduced)}
    )["Dry calm"]
    a, b = [q["jonswap"]["swell"] for q in (old, new)]
    assert old["wind"] == new["wind"] and a["hs"] == b["hs"]
    # The dominant Hood River group was released in the modified hour.
    lag = region.sites[0]["development"]["trials"]["Dry calm"]["transport"]["travelS"]
    assert 3600 < lag < 7200
    assert (a["period"], b["period"]) == pytest.approx((1.444, 1.391), abs=0.003)
    # The same perturbation is too recent for the dominant group at Lyle.
    far = region.sites[-1]
    later = waves.weather(
        region.channel,
        far.copy(),
        region.config,
        region.records | {case: (end, reduced)},
    )
    assert (
        later["Dry calm"]["jonswap"]["swell"]
        == far["weather"]["Dry calm"]["jonswap"]["swell"]
    )
    short = waves.growth([7.0, -7.0, 7.0], 8000)
    long = waves.growth([7.0] * 6, 8000)
    assert short["durationS"] == 3600
    assert short["periodS"] < long["periodS"] and short["fetchM"] < long["fetchM"]
    assert waves.growth([7.0, -7.0, 7.0], 8000, 3600)["hsM"] == 0


def test_history_absence_and_reversal(region, monkeypatch, tmp_path):
    """No filling a gap with another hour, no peak from zero incident energy."""
    file = tmp_path / "wind.gz"
    file.write_bytes(gzip.compress(b"2024 06 16 23 0 0 0 270 67\n"))
    monkeypatch.setattr(gorge, "station", lambda year: file)
    with pytest.raises(ValueError, match="Missing station wind"):
        waves.history("Gorge breeze", 2)
    with pytest.raises(ValueError, match="cover travel"):
        waves.growth([7.0], 1000, 3600)
    with pytest.raises(ValueError, match="finite wind"):
        waves.growth([7.0, math.nan], 1000)
    # Force the full history away from the incoming reach. No active band
    # and no arbitrary fallback period, even where the grid is in range.
    channel = region.channel
    winds = -np.ones((10, 2))
    frequencies = np.linspace(0.2, 1.0, 9)
    times = straight(region, frequencies, 0.0)
    evidence = waves.spectral_transfer(
        winds,
        channel.west[channel.source],
        channel.directions[channel.source],
        "Hatchery marginal",
        frequencies,
        times,
    )
    assert (
        evidence["hsM"] == 0
        and not evidence["active"]
        and evidence["transport"] is None
    )


def straight(region, frequencies, flow):
    """Synthetic straight, deep one-kilometre section with no shoaling."""
    return waves.transport(
        np.array([[0.0, 0.0], [1000.0, 0.0]]),
        np.array([50.0]),
        np.array([[1000.0]]),
        0.0,
        50.0,
        50.0,
        frequencies,
        flow,
        region.config["gravity"],
    )


def test_group_speed_and_current(region):
    """Separate the group clock, opposing-current blocking and slow-bin cutoff."""
    ref = straight(region, [1 / 3.2], 0.0)
    assert ref["periodS"][0] == pytest.approx(3.2)
    assert ref["travelS"][0] == pytest.approx(400.44, abs=0.1)
    assert ref["shoal"][0] == pytest.approx(1.0)
    assert straight(region, [1 / 3.2], -0.24)["travelS"][0] > ref["travelS"][0]
    with pytest.raises(ValueError, match="blocked"):
        straight(region, [1.0], -1.0)
    site = region.sites[-1].copy()
    waves.weather(
        region.channel, site, region.config | dict(flow=-0.24), region.records
    )
    peak = site["development"]["trials"]["Gorge breeze"]
    assert 0 < peak["excludedBins"] < site["development"]["intervals"]
    assert peak["coveredToHz"] < 1


def test_sampling_sensitivity(region):
    """Record local numerical variation, without implying physical accuracy."""
    for original in region.sites:
        fine = waves.weather(
            region.channel,
            original.copy(),
            region.config,
            region.records,
            intervals=640,
        )
        for name in ("Swell", "Dry calm"):
            base = original["weather"][name]["jonswap"]["swell"]
            observed = fine[name]["jonswap"]["swell"]
            assert abs(observed["period"] - base["period"]) < 0.04
            assert abs(observed["hs"] - base["hs"]) < 0.002
    site = region.sites[-1].copy()
    ref = site["weather"]["Gorge breeze"]["jonswap"]["swell"]
    for grid, options in [
        (region.channel, dict(intervals=640)),
        (region.channel, dict(step=250, spacing=25)),
        (waves.Channel(region.frame, region.config["source"], step_deg=1), {}),
    ]:
        row = waves.weather(grid, site, region.config, region.records, **options)[
            "Gorge breeze"
        ]
        observed = row["jonswap"]["swell"]
        assert abs(observed["period"] - ref["period"]) < 0.04
        assert abs(observed["hs"] - ref["hs"]) < 0.002
