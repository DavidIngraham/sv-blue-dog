"""No instrument data are used in the dropout reducer tests."""

import pytest

from projects.vessel.actuation.servo.analysis import backdrive as bd


def fixture():
    """Artificial signed coast following a falling edge at 2 ms."""
    meta = dict.fromkeys(bd.META, "test") | dict(
        raw_capture_sha256="0" * 64,
        kind="synthetic",
        limits=dict(phaseLimitA=0.55),
        max_gap_s=0.001,
    )
    rows = [
        dict.fromkeys(bd.FIELDS, 0)
        | dict(
            time_s=i / 1000,
            permit=int(i < 2),
            enabled=int(i < 2),
            shorted=int(i < 2),
            bus_v=12,
            bus_a=0.25,
            angle_rad=-0.1 * i,
            speed_rad_s=-100,
        )
        for i in range(5)
    ]
    return rows, meta


def test_signed_coast_and_faults():
    """Preserve direction-independent peaks and flag a post-cut short."""
    rows, meta = fixture()
    result = bd.reduce_trace(rows, meta)
    assert result["preMeanW"] == 3
    assert result["observedDisableS"] == 0 and result["postBusRiseV"] == 0
    assert result["maxDriftRad"] == pytest.approx(0.3)
    assert result["peakCoastRadS"] == 100
    assert not result["hardwareAccepted"] and not result["shortedAfterCut"]
    rows[3].update(ic_a=-0.6, shorted=1)
    result = bd.reduce_trace(rows, meta)
    assert (
        result["overPhaseScreen"]
        and result["shortedAfterCut"]
        and result["inconsistentShort"]
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("time_s", 0.004),
        ("time_s", 0.001),
        ("permit", 1),
        ("bus_a", float("nan")),
        ("shorted", 2),
    ],
)
def test_invalid_capture(field, value):
    """Reject gaps, interleaved permission and invalid sensor levels."""
    rows, meta = fixture()
    rows[3][field] = value
    with pytest.raises(ValueError):
        bd.reduce_trace(rows, meta)


def test_missing_calibration_or_drop():
    """Require both instrument identity and a captured transition."""
    rows, meta = fixture()
    with pytest.raises(ValueError):
        bd.reduce_trace(rows, meta | dict(calibration=""))
    with pytest.raises(ValueError):
        bd.reduce_trace(rows[:2], meta)
    del rows[0]["bus_v"]
    with pytest.raises(ValueError):
        bd.reduce_trace(rows, meta)
