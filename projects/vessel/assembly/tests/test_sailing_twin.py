"""Negative controls for the H1 architecture and virtual evidence boundary."""

import copy
import json

import pytest

from projects.vessel.assembly.analysis import twin
from tools.boat_analysis import sailing_loop as loop, science


def test_native_subjects_and_mismatched_units():
    """Resolve inherited occurrences and reject removed or incompatible implementations."""
    model = science.science_model()
    registry = json.loads(loop.invoke(loop.build(), "bindings"))
    catalog = twin.inventory(model, registry)
    assert {row["code"] for row in catalog["requirements"]} == {
        f"SC-{number:03d}" for number in range(1, 38)
    }
    service = [row for row in catalog["requirements"] if row["code"] >= "SC-033"]
    for row in service:
        assert row["owners"]
        assert "V-" + row["code"] in {c["code"] for c in row["checks"]}
        # These work definitions do not commission the lab or run an H1 probe.
        assert not row["probes"]
    parts = {p["path"]: p for p in catalog["parts"]}
    assert parts["chassis.pumpSpace"]["key"] is None
    for role in ("cellular", "localRadio"):
        endpoint = parts[f"rotatingMast.gateway.{role}"]
        assert endpoint["key"] is None and endpoint["dimensions"]["functional"] == "S"
    assert parts["wingDrive.sealedCase"]["id"] == parts["navigation.sealedCase"]["id"]
    assert parts["core.vc1"]["key"] == "controller"
    assert parts["leakMonitor"]["key"] == "monitor"
    assert [
        f["owners"]
        for f in catalog["functions"]
        if f["path"] == "ingressResponse.detectWater"
    ] == [["vessel.leakMonitor"]]
    assert all(p["dimensions"]["functional"] != "?" for p in parts.values())
    with pytest.raises(ValueError, match="Unknown implementation"):
        twin.inventory(model, [r for r in registry if r["key"] != "controller"])
    wrong = copy.deepcopy(registry)
    next(x for x in wrong if x["key"] == "controller")["signals"][
        "supervisor.enabled"
    ] = "W"
    with pytest.raises(ValueError, match="unit mismatch"):
        twin.inventory(model, wrong)
    with pytest.raises(KeyError):
        twin.reconcile(catalog, {})


def test_insufficient_evidence():
    """A powered response without a retained interval or an observed alarm cannot pass."""
    state = dict(
        confirmed_ms=6100,
        requested_ms=6100,
        gap_ms=6100,
        missed_slots=9,
        post_gap_samples=0,
        delivered_ms=6100,
        restarted=False,
        water_kg=5.3,
    )
    metrics = dict(
        ingress=state,
        time_ms=24000,
        fault="Ingress",
        samples_ms=[2000, 4000, 6000],
        retrieval_requests=1,
    )
    assert all(twin.assess("Leak", metrics, {}, 24).values())
    for failed in (
        dict(gap_ms=None),
        dict(confirmed_ms=None),
        dict(delivered_ms=None),
        dict(post_gap_samples=1),
        dict(requested_ms=6200),
    ):
        assert not all(
            twin.assess("Leak", metrics | dict(ingress=state | failed), {}, 24).values()
        )
    assert not all(
        twin.assess("Leak", metrics | dict(samples_ms=[2000, 6100]), {}, 24).values()
    )
    assert not all(twin.assess("Restart", metrics, {}, 24).values())
    assert not all(twin.assess("Link", metrics, {}, 24).values())
