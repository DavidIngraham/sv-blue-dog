"""Exercise the installed tip location and flow controls in the native simulator."""

from copy import deepcopy
from math import hypot
import subprocess
import pytest
from projects.vessel.assembly.analysis import integrated as sim


@pytest.mark.integration
def test_tip_flow():
    """Keep a single mount and isolate shear, walls, tip and failure with matched weather."""
    q = sim.candidate()
    exe = sim.loop.build()
    job = sim.scene(q, "clear", 4201, True)
    job["scenario"]["seconds"] = 12
    p = job["integrated"]
    assert p["windArmM"] == pytest.approx(
        p["windBlendM"] + p["windPlateM"] + p["acousticPathM"] / 2
    )
    zero = dict(windShear=0, windTipGain=0, windLayerM=0, windWakeGain=0)

    def case(**changes):
        j = deepcopy(job)
        j["integrated"].update(changes)
        return j

    def run(jobs):
        return sim.loop.execute(exe, q[1] | dict(jobs=jobs, workers=2))

    results = run(
        [
            case(**zero),
            job,
            case(**(zero | dict(windLayerM=p["windLayerM"]))),
            case(events=[dict(fault="Wind", start=2000, end=8000)]),
        ]
    )
    dry, nominal, wall, failed = [r["metrics"]["integrated"] for r in results]
    assert dry["wind_valid"] and nominal["wind_valid"]
    assert dry["wind_local_mps"] == pytest.approx(dry["wind_free_mps"])
    assert dry["wind_shear_ratio"] == 1 and dry["wind_tip_loss"] == 0
    assert nominal["wind_height_m"] > 1.1 and nominal["wind_shear_ratio"] > 1
    assert 0 < nominal["wind_tip_loss"] < p["windTipGain"]
    assert 0 < nominal["wind_wake_loss"] < p["windWakeGain"]
    assert hypot(*wall["wind_local_mps"]) == pytest.approx(
        hypot(*wall["wind_free_mps"]) * (1 - wall["wind_layer_loss"])
    )
    outage = [
        f["integrated"] for f in results[3]["trace"]["frames"] if 3e9 < f["ns"] < 7e9
    ]
    assert outage and all(not e["wind_valid"] for e in outage)
    assert failed["wind_valid"] and failed["rejected_wind"] > 0
    assert any(f["integrated"]["wind_valid"] for f in results[1]["trace"]["frames"])
    for bad in [case(windArmM=1), case(windLayerM=-0.001), case(windTipGain=1.1)]:
        with pytest.raises(subprocess.CalledProcessError):
            run([bad])
