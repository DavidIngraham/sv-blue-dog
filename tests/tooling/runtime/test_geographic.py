"""Geographic compilation and shore-to-controller boundary checks."""

from datetime import datetime, timezone
import json
import struct
import pytest
from shapely.geometry import box, mapping
from tools.boat_analysis.environment import levels, reach, deployment
from projects.vessel.assembly.analysis.headway import reciprocal


def transfer():
    """Return a synthetic gauge mapping, unrelated to field elevations."""
    return dict(
        agency="USGS",
        station="USGS-example",
        series="sample",
        valid_from=800,
        valid_to=1400,
        reference=11,
        reach=3,
        source_datum="local",
        chart_datum="chart",
        revision="trial",
        offset_m=-2.0,
        error_m=0.2,
        min_stage_m=-2,
        max_stage_m=2,
        ttl_s=50,
        allowed_status=["Approved"],
    )


def test_level_quality():
    """Reject invalid USGS readings without refreshing validity."""
    m = transfer()
    row = dict(
        monitoring_location_id=m["station"],
        parameter_code="00065",
        time_series_id=m["series"],
        time=datetime.fromtimestamp(1000, timezone.utc).isoformat(),
        value="10.0",
        unit_of_measure="ft",
        approval_status="Approved",
    )

    def feed(now, **kwargs):
        return levels.normalize(m, dict(features=[dict(properties=row | kwargs)]), now)[
            "level"
        ]

    assert feed(1000)["stage"] == pytest.approx(1.048)
    assert feed(1049)["expires"] == 1050
    for t in (999, 1050):
        with pytest.raises(ValueError):
            feed(t)
    for bad in (
        dict(unit_of_measure="in"),
        dict(approval_status="Provisional"),
        dict(qualifier="ice"),
        dict(value="nan"),
        dict(parameter_code="00060"),
        dict(time_series_id="unknown"),
        dict(time="1970-01-01T00:16:40"),
    ):
        with pytest.raises(ValueError):
            feed(1000, **bad)


def test_cwms():
    """Use CWMS epoch milliseconds and reject unapproved quality flags."""
    m = transfer() | dict(
        agency="USACE",
        office="test",
        station="A",
        series="A.Elev.Inst.1Hour.0.obs",
        allowed_quality=[1],
    )
    payload = {
        "office-id": "test",
        "name": m["series"],
        "units": "m",
        "values": [[990000, 3.0, 1], [1000000, 2.25, 1]],
    }
    assert levels.normalize(m, payload, 1001)["level"]["stage"] == 0.25
    payload["values"][-1][-1] = 3
    with pytest.raises(ValueError):
        levels.normalize(m, payload, 1001)
    with pytest.raises(ValueError):
        levels.normalize(m, payload | {"office-id": "wrong"}, 1001)


def test_chart_compiler(tmp_path):
    """Check depth rounding, conservative overlaps and missing coverage."""
    frame = reach.LocalFrame()

    def feature(k, x, y, u, v, z=None):
        return dict(
            properties=dict(object_class=k, DRVAL1=z),
            geometry=mapping(box(*frame.unproject(x, y), *frame.unproject(u, v))),
        )

    enc = tmp_path / "fixture.geojson"
    enc.write_text(
        json.dumps(
            dict(
                features=[
                    feature("DEPARE", -10, -10, 10, 10, 2.789),
                    feature("LNDARE", 3, 3, 6, 6),
                    feature("UNSARE", -7, -7, -4, -4),
                ]
            )
        )
    )
    review = dict(
        longitude=frame.longitude,
        latitude=frame.latitude,
        reach=3,
        reference=11,
        valid_to=2000,
        datum="fixture",
        survey="trial",
        reviewer="test",
        rights="synthetic",
        usace_xyz_m=[[0, 0, 0.421], [30, 30, 2]],
        overlays=[dict(kind="weed", geometry=mapping(box(-7, 4, -6, 6)))],
    )
    out = tmp_path / "chart.bin"
    info = reach.compile_chart(enc, review, out)
    data = out.read_bytes()
    assert len(data) == 6168 and info["wet_cells"] > 0
    policy = dict(start=1000, duration=900, reach=3, reference=11, valid_to=2000)
    reading = dict(
        level=dict(
            reach=3, reference=11, observed=1001, expires=1060, stage=1, error=0.1
        )
    )

    def bind(delay):
        return deployment.install(
            out,
            info,
            policy,
            [(delay, reading)],
            truth=[],
            actual_stage=0.0,
            actual_fall=0.0,
        )

    with pytest.raises(ValueError):
        bind(999)
    assert bind(3000)["levels"] == [[3000, reading["level"]]]
    out.write_bytes(data[:-1])
    with pytest.raises(ValueError):
        bind(3000)

    def value(x, y):
        return struct.unpack_from(
            "<H", data, 20 + 2 * reach.tile_index((x + 32) // 2, (y + 48) // 2)
        )[0]

    assert value(0, 0) == 42 and value(0, -4) == 278
    assert value(4, 4) == reach.LAND and value(-6, -6) == reach.CLOSED
    assert value(-7, 4) == reach.WEED and value(30, 30) == 0
    with pytest.raises(ValueError):
        reach.compile_chart(enc, review | dict(datum=None), out)


def test_return_transforms_and_forecast():
    """Preserve chart coordinates and exclude future knowledge from forecasts."""
    chart = dict(
        policy=dict(flow=[1, 2], start=1000, duration=900),
        truth=[[10, 2, 15, 4, 1, 0]],
        levels=[[0, {}], [5000, {}]],
        actual_stage=1.0,
        actual_fall=0.36,
    )
    home = reciprocal(chart, 55, 2000)
    assert home["truth"] == [[40, -4, 45, -2, 1, 0]]
    assert home["policy"] == dict(home_from=55, flow=[-1, -2], start=1002, duration=898)
    assert home["levels"][1][0] == 3000
    probe = reciprocal(chart, 55, 0, True)
    assert probe["truth"] == [] and probe["levels"] == [[0, {}]]


def test_release_needs_chart_and_energy():
    """A positive geographic decision still needs reserve beyond both allowances."""
    from projects.vessel.assembly.analysis import passage

    job = dict(
        scenario=dict(name="fixture", seconds=60, fault="None"), reach={}, seed=2
    )
    cases = [("test", job)]
    config = dict(initial=5.0, reserve=2.0)
    settings = dict(planningPackW=1.0, homeLimitS=60, assumedReady=True)
    decision = dict(permitted=True, decision=dict(outward_wh=1.0, return_wh=2.0))
    assert not passage.release(cases, config, settings)[0]
    assert not passage.release(cases, config, settings, geographic={id(job): decision})[
        0
    ]
    config["initial"] += 0.1
    released, _ = passage.release(
        cases, config, settings, geographic={id(job): decision}
    )
    assert released[0][1]["leg"]["return_wh"] == 2.0


def test_gorge_survey_and_reference_cases():
    """The same chart survives truth perturbation and stress inputs stay separate."""
    from projects.vessel.assembly.analysis import gorge
    from math import hypot

    cases = gorge.maps(dict(policy=dict(valid_to=1800003600), levels=[[0, {}]]))
    for site in ["Hatchery", "Gorge"]:
        clean, offset = [cases[site + " " + suffix] for suffix in ["ENC", "offset"]]
        assert (
            clean["package"] == offset["package"] and clean["truth"] != offset["truth"]
        )
        assert any(r[5] == 2 for r in clean["truth"])
        assert any(r[5] == 0 for r in clean["truth"])
    assert cases["Hatchery ENC"]["checksum"] != cases["Gorge ENC"]["checksum"]
    assert cases["Gorge weeds"]["truth"][-1][-1] == 3
    for name in gorge.DATES:
        w = gorge.weather(name)
        assert 0 < hypot(w["hs"], w["jonswap"]["swell"]["hs"]) < 0.6
    for name in gorge.STRESS:
        w = gorge.weather(name)
        assert 0.6 < w["hs"] <= 0.16 * w["period"] ** 2
        assert w["jonswap"]["stress_spread_deg"] > 0
        assert w["jonswap"]["swell"] is None


def test_prototype_deck_clearance():
    """Check all reopened PV2 roots against actual coplanar K1 triangles in mm."""
    import numpy as np
    import shapely
    from projects.vessel.assembly.analysis import prototype

    index = json.loads(prototype.INDEX.read_text())
    prototype.check(index["geometry"], index["pv"])
    mesh = json.loads(prototype.MESH.read_text())
    xyz, faces = mesh["roots"]["K1"]
    vertices = np.array(xyz).reshape(-1, 3) / 100
    triangles = vertices[np.array(faces).reshape(-1, 3)]
    plane = index["boundsMm"]["PV2"][2]
    deck = triangles[(triangles[:, :, 2] == plane).all(axis=1)]
    surface = shapely.union_all(shapely.polygons(deck[:, :, :2]))
    sections = [shapely.box(*(np.array(row) * 1000)) for row in index["sections"]]
    assert len(sections) == 12
    panels = shapely.union_all(sections)
    assert surface.covers(panels)
    assert panels.distance(surface.boundary) >= 4
    assert panels.area == pytest.approx(index["pv"]["deckM2"] * 1e6)
    assert mesh["mast"][0] == 1000 * index["geometry"]["mast"]
