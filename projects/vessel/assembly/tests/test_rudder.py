"""Independent software checks for the R1 design and paired pressure comparison."""

import csv
import math

import numpy as np
import pytest

from projects.vessel.assembly.analysis.rudder import FOLDER, LABELS, validate
from projects.vessel.assembly.analysis.rudder_trade import (
    ARMS,
    MOVING,
    friction_limit,
    helm_margin,
    hull_z,
    lever,
    load,
    support,
)

# Frozen regression specimen, deliberately separate from the live design load.
P = dict(
    span=200,
    chord=110,
    rootLeadMm=29,
    kneeDepthMm=110,
    kneeSetbackMm=19.8,
    tipSetbackMm=54,
    waterDensity=1000,
    ratingNm=0.75,
    helmRad=0.52,
    stockX=-520,
    stockDiameterMm=10,
    stockTopMm=112,
    lowerJournalMm=-82,
    upperJournalMm=95,
    bladeTop=-105,
    stockKgM3=8000,
    embedMm=100,
    stockPocketMm=101,
    stockBoreMm=10.4,
    housingDiameterMm=30,
    hullHoleMm=32,
    sleeveTopMm=-7,
    guardDiameterMm=64,
    guardGapMm=1.5,
    bladeThicknessMm=12,
)
S = dict(
    minC=0.0,
    derateC=50.0,
    stopC=60.0,
    frictionNm=0.02,
    foilLimit=0.8,
    efficiency=0.8,
    broadside=1.1,
    weedAreaM2=0.012,
    torqueNm=0.792,
    reducedNm=0.64,
    commandA=0.45,
    ratedA=0.40,
    rippleA=0.081,
    motorDragNm=0,
    helmRatio=60,
    helmSealTrialNm=0.05,
    stageEta=0.94,
    lowerEfficiency=0.65,
    planetStartFactor=1,
    yieldRatio=1.5,
    ultimateRatio=2,
    brittleRatio=3,
)


def test_signed_load_arm():
    """Compare strip integrals across the knee and both sides of the stock."""
    assert lever(P, "reference", 1, 0.25) == pytest.approx(27.5)
    assert lever(P, "swept", 1, 0.25) == pytest.approx(-20.55)
    assert lever(P, "guarded", 0.5, 0.25) == pytest.approx(-33.60)
    assert abs(lever(P, "swept", 1, 0.35)) > abs(lever(P, "reference", 1, 0.35))
    for arm, wet, cp in [("absent", 1, 0.25), ("guarded", 0, 0.25), ("swept", 1, 1.1)]:
        with pytest.raises(ValueError):
            lever(P, arm, wet, cp)


def test_sweep_can_lose_downward_component():
    """Exercise adverse flow and the full helm against the sliding condition."""
    assert friction_limit(0, 0, 0) == 0
    assert friction_limit(0.18, 0, 0) == pytest.approx(0.18)
    assert friction_limit(0.18, 0.52, math.radians(10)) < 0
    assert friction_limit(0.38, 0.52, math.radians(10)) > 0
    assert friction_limit(0.38, math.pi, 0) < 0


def test_guard_torque_limits_and_weed():
    """Expose a nominal pass lost to seal drag and keep identical fouling."""
    angle = math.radians(12)
    clean = load(P, S, "guarded", 2, angle)
    assert clean["nominalMarginNm"] > 0 > clean["reducedMarginNm"]
    assert load(P, S, "guarded", 2, angle, extra_seal_nm=0.05)["nominalMarginNm"] < 0
    assert clean["hingeNm"] < 0 < load(P, S, "reference", 2, angle)["hingeNm"]
    assert clean["yawNm"] == pytest.approx(-load(P, S, "guarded", 2, -angle)["yawNm"])
    for arm in ARMS:
        fouled = load(P, S, arm, 2, angle, weed=1)
        assert fouled["liftN"] == pytest.approx(0.4 * clean["liftN"])
        assert fouled["weedDragN"] == pytest.approx(24)
        assert fouled["demandNm"] - abs(fouled["hingeNm"]) == pytest.approx(0.18)
    with pytest.raises(ValueError):
        load(P, S, "guarded", 2, 0.53)
    with pytest.raises(ValueError):
        load(P, S, "guarded", 2, 0.52, extra_seal_nm=math.nan)


def test_unsupported_stock_relief():
    """A bored stock saves mass but increases the required wet strength."""
    a, b = (support(P, S, 50, 0.75, d) for d in (0, 8))
    assert a["lowerReactionN"] - a["upperReactionN"] == pytest.approx(50)
    assert a["upperReactionN"] * 177 == pytest.approx(123 * 50)
    direct = support(P | dict(upperJournalMm=0, stockTopMm=17), S, 50, 0.75)
    assert direct["upperReactionN"] == pytest.approx(75)
    assert direct["lowerReactionN"] == pytest.approx(125)
    with pytest.raises(ValueError):
        support(P | dict(upperJournalMm=-82), S, 50, 0.75)
    assert b["stockG"] / a["stockG"] == pytest.approx(0.36)
    assert b["minYieldMPa"] / a["minYieldMPa"] == pytest.approx(1 / (1 - 0.8**4))
    with pytest.raises(ValueError):
        support(P, S, 50, 0.75, 10)


def test_first_crossing_and_no_data():
    """Use the lower surface and refuse coordinates outside the K1 footprint."""
    tri = np.array([[0, 0, 0], [1, 0, 1], [0, 1, 0]], dtype=float)
    shell = np.array([tri, tri + [0, 0, -2]])
    assert hull_z(shell, 0.125, 0.125) == pytest.approx(-1.875)
    with pytest.raises(ValueError):
        hull_z(shell, 1, 1)


def test_installation_contract():
    """Check the seat constraints and trace every body to its purchase item."""
    validate(P)
    for change in (
        dict(stockPocketMm=100),
        dict(guardDiameterMm=58),
        dict(stockBoreMm=12),
        dict(housingDiameterMm=32),
        dict(guardGapMm=0),
        dict(helmRad=float("nan")),
    ):
        with pytest.raises(ValueError):
            validate(P | change)
    assert {LABELS[i][:5] for i in MOVING} == {
        "R1-03",
        "R1-04",
        "R1-06",
        "R1-10",
        "R1-11",
        "R1-13",
    }
    for name in ("R1.sc", "R1.step"):
        assert (FOLDER / name).stat().st_size > 1000
    with (FOLDER / "BOM.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["id"] for row in rows} == {f"AH-{i:02d}" for i in range(1, 11)}
    assert all(
        row["source"].startswith("https://")
        and row["part"]
        and row["maker"]
        and row["open"]
        and int(row["quantity"]) > 0
        for row in rows
    )
    assert all(any(label[:5] in row["cad"] for row in rows) for label in LABELS)


def test_reduced_drive_screen():
    """Pressure uncertainty and a warmer motor can each veto a nominal move."""

    def margin(angle=6, temp=40, **kw):
        return helm_margin(P, S, 1.5, math.radians(angle), temp, 1.0, 0.0, **kw)

    assert margin(12) < 0 < margin()
    assert margin(-6) == pytest.approx(margin())
    assert margin(temp=55) < 0
    assert margin(temp=60) is None
    assert margin(temp=None) is None
    assert margin(current_ok=False) is None
    assert margin(progress=False) is None
