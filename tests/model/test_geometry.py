"""Check modeled course geometry against the independent chart geometry.

External spatial calculations remain Python-owned; all course values come from
the selected model configuration. These are model checks, not router unit tests.
"""

import json
import pytest
from shapely.geometry import shape
from shapely import transform, unary_union
from tools.boat_analysis.environment.course import LocalFrame, marker_gate
from tools.boat_analysis.model.runtime import analysis_values


def test_model_gate_segments_clear_charted_land_and_restrictions():
    values = analysis_values("BlueDogMission::Course::GateGeometry")
    from tools.boat_analysis.model.runtime import ROOT as root

    features = json.loads(
        (root / "evidence/course/2026-10-11/chart-features.geojson").read_text()
    )["features"]
    frame = LocalFrame()

    def collect(kind):
        return unary_union(
            [
                transform(shape(f["geometry"]), frame.project, interleaved=False)
                for f in features
                if f["properties"]["object_class"] == kind and f["geometry"]
            ]
        )

    land, restricted, depth = [collect(k) for k in ["LNDARE", "RESARE", "DEPARE"]]
    for key in ["westGate", "turnGate", "returnGate", "eastGate"]:
        gate = marker_gate(values[key], frame)
        assert not gate.intersects(land)
        assert not gate.intersects(restricted)
        assert depth.covers(gate)


def test_current_rounding_and_return_remain_chart_clear():
    from tools.boat_analysis.environment.routing import build, rounding_paths

    values, water, groups, gates, route = build()
    paths = rounding_paths(water, gates, route, values["routing"][4])
    assert all(water.covers(gate) for gate in gates.values())
    assert all(water.covers(path) for path in paths)
    assert sum(path.length for path in paths) == pytest.approx(
        2 * values["referenceLegLengthM"], abs=0.01
    )
    assert not paths[1].intersects(groups["ROUNDING_EXCLUSION"])
    assert not paths[2].intersects(groups["ROUNDING_EXCLUSION"])


def test_both_legs_use_the_selected_bridge_span():
    from tools.boat_analysis.environment.routing import build, rounding_paths

    values, water, groups, gates, route = build()
    paths = rounding_paths(water, gates, route, values["routing"][4])
    for path in (paths[0], paths[-1]):
        assert path.intersects(groups["SELECTED_BRIDGE_SPAN"])
        assert not path.intersects(groups["BRIDGE_EXCLUSIONS"])
