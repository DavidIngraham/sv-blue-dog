"""Fast geometric, load-path and provenance regressions for the SC-01 rig."""

from pathlib import Path
import json
import numpy as np
import pytest
from projects.vessel.assembly.analysis import rig, rig_fea as fe

ROOT = rig.ROOT
FOLDER = ROOT / "projects/vessel/assembly/candidates/reference/cad"


def test_analytic_cantilever_overhang():
    """A tip force and torque resolve exactly, including simple-bearing rotation."""
    for n in (3, 5, 17):
        z = np.r_[0.0, np.linspace(0.1, 1.1, n)]
        case = fe.beam(
            z,
            ei=190.0,
            gj=110.0,
            supports=(0, 1),
            drive=1,
            distributed=np.zeros((len(z) - 1, 2)),
            points=[(len(z) - 1, 10.0, 4.0)],
        )
        assert case["lowerN"] == pytest.approx(100.0)
        assert case["upperN"] == pytest.approx(-110.0)
        assert case["momentNm"] == pytest.approx(10.0)
        assert case["tipM"] == pytest.approx(10 * 1.1 / (3 * 190))
        assert case["twistRad"] == pytest.approx(4 / 110)
        assert case["driveNm"] == pytest.approx(-4.0)
    with pytest.raises(ValueError):
        fe.beam(
            [0, 1, 1],
            ei=1,
            gj=1,
            supports=(0, 1),
            drive=0,
            distributed=[[0, 0], [0, 0]],
            points=[],
        )


def test_native_assembly_evidence():
    """Check raw stock, body inventory, local source revisions and payload accounting."""
    record = json.loads((FOLDER / "rig.json").read_bytes())
    data = record["configuration"]
    assert not record["hardwareAccepted"]
    assert record["runtime"] == rig.sim.science.REVISION
    for file, digest in record["sources"].items():
        assert digest == rig.fingerprint(ROOT / file), file
    assert data["radioCad"]["count"] == 37
    for name, g in record["geometry"].items():
        assert g["nativeSha256"] == rig.fingerprint(FOLDER / (name + ".sc"))
        assert g["stepSha256"] == rig.fingerprint(FOLDER / (name + ".step"))
        span = float(name[3:])
        assert (
            g["sketchDOF"] == [0] * (11 if span < 800 else 9)
            and g["stepMatched"]
            and g["edit"]["verified"]
        )
        assert not (g["unchecked"] or g["interferences"])
        assert len(g["parts"]) == (17 if span < 800 else 13)
        length = g["tubeCutMm"] * 0.001
        assert g["parts"]["Spar"]["kg"] + record["head"]["tubeKg"] == pytest.approx(
            data["material"]["linearKgM"] * length
        )
        visited = set()
        for key, item in rig.expected(data, span).items():
            group = {
                k: v
                for k, v in g["parts"].items()
                if k == key or k.startswith(key + " (")
            }
            volume = sum(x["volumeMm3"] for x in group.values())
            assert volume == pytest.approx(
                item["volume"], rel=5e-6 if key == "M1-L crossed sheets" else 1e-6
            )
            box = np.asarray([x["boundsMm"] for x in group.values()])
            assert np.r_[
                box[:, :3].min(axis=0), box[:, 3:].max(axis=0)
            ] == pytest.approx(item["bounds"], abs=0.001)
            visited.update(group)
        assert visited == set(g["parts"])
    with pytest.raises(ValueError):
        rig.expected(data, 900, skin=40.0)


def test_antenna_bends_and_impedance():
    """Tie the wire cut and software-only free-space observations to both drawings."""
    from projects.vessel.assembly.analysis import rig_rf as rf

    report = json.loads((FOLDER / "rig-rf.json").read_bytes())
    ledger = json.loads((FOLDER / "rig.json").read_bytes())
    geometry = ledger["geometry"]
    assert (
        report["runtime"] == rig.sim.science.REVISION and not report["hardwareAccepted"]
    )
    assert report["solverSha256"] == rf.SOLVER_SHA
    for file, digest in report["sources"].items():
        assert rig.fingerprint(ROOT / file) == digest
    assert set(geometry) == set(report["kits"])
    r = ledger["configuration"]["radioLayout"]
    for kit, arms in report["kits"].items():
        span = float(kit[3:])
        for (_, _, _, _, _, tail, _), (*_, straight, rev) in zip(
            rig.radio.feeds(r), rig.lattice.tip_runs(r, span), strict=True
        ):
            length = (
                tail
                + np.pi * r["armRadiusM"] / 2
                + rig.radio.ARM_END
                - r["armRadiusM"]
                + straight
            )
            if rev:
                length += np.pi * rig.lattice.FOLD_R + rev
            assert length == pytest.approx(r["armCutM"])
            assert bool(rev) == (span < 800)
        for result in arms:
            from hashlib import sha256

            channels = [q["channelMHz"] for q in result["rows"]]
            assert len(channels) == 2 and channels[0] < channels[1]
            sweep = f"2 0 0 {channels[0]} {channels[1] - channels[0]:.8f}"
            source = rf.antenna.deck(
                rf.wires(r, span, result["segmentMm"]),
                [0, 0, 0, 0, report["conductivitySm"]],
                sweep,
            )
            assert sha256(source.encode("ascii")).hexdigest() == result["deckSha256"]
            for x in result["rows"]:
                z = complex(x["realOhm"], x["imagOhm"])
                assert 0 < x["efficiencyPct"] <= 100
                assert x["lossTo50dB"] == pytest.approx(
                    -10 * np.log10(1 - abs((z - 50) / (z + 50)) ** 2)
                )
                assert (x["imagOhm"] < 0) == (span < 800)


def test_retained_sc028():
    """Exercise both spans, sleeve interference, reaction bounds and mesh convergence."""
    spec = json.loads((FOLDER / "rig.json").read_bytes())
    result = json.loads((FOLDER / "structural.json").read_bytes())
    assert not result["hardwareAccepted"] and result["qualificationGateChecked"]
    assert result["rigSha256"] == rig.fingerprint(FOLDER / "rig.json")
    p = result["inputs"]
    cases = fe.evaluate(spec["configuration"], spec["geometry"], spec["head"], p)
    for fixture, states in cases["rigs"].items():
        assert states["service lower"]["tipM"] > states["service upper"]["tipM"]
        for key, row in states.items():
            archived = result["rigs"][fixture][key]
            assert row["tipM"] == pytest.approx(archived["tipM"])
            assert row["analyticTwistRad"] == pytest.approx(row["twistRad"])
            assert row["forceN"] + row["upperN"] + row["lowerN"] == pytest.approx(
                0, abs=2e-5
            )
            assert len(row["meshes"]) == 3
            assert row["upperEnvelopeN"] >= abs(row["upperN"]) - 1e-6
            assert row["lowerEnvelopeN"] > abs(row["lowerN"])
            assert row["driveMeshN"] > 0
            assert row["forceN"] > row["driveMeshN"]
            assert all(
                abs(x["tipM"] - row["analyticTipM"]) < 2e-6 for x in row["meshes"]
            )
    long = cases["rigs"]["Rig960"]["service lower"]
    short = cases["rigs"]["Rig720"]["service lower"]
    sleeve = cases["rigs"]["Rig960 sleeve"]["service lower"]
    assert short["sagRatio"] < 1 < long["sagRatio"]
    radio = spec["configuration"]["radioCad"]
    for fixture in spec["geometry"]:
        bounded = cases["rigs"][fixture]["service lower"]
        raw = cases["rigs"][fixture + " radio CAD"]["service lower"]
        assert bounded["assembledKg"] - raw["assembledKg"] == pytest.approx(
            radio["contingencyKg"]
        )
        assert raw["momentNm"] < bounded["momentNm"]
        g = spec["geometry"][fixture]
        lo, hi = np.array(g["parts"]["Wing wrap"]["boundsMm"])[[2, 5]] * 0.001
        assert bounded["radioZ"] == pytest.approx((lo + hi) * 0.5 + radio["centerM"][2])
        assert bounded["assembledKg"] == pytest.approx(
            g["kg"]
            + spec["head"]["kg"]
            + spec["head"]["tubeKg"]
            + spec["configuration"]["material"]["extrasKg"]
            + spec["configuration"]["material"]["radioKg"]
        )
        # With inertial loads only, the upper support must balance the
        # first moment of every independently weighed body and the pinion.
        proof = fe.bending(
            spec["configuration"],
            g,
            spec["head"],
            p,
            modulus=p["upperModulusPa"],
            wind=0.0,
            acceleration=1.0,
            subdivisions=16,
        )
        mass_load = proof["assembledKg"] * p["gravity"]
        assert proof["forceN"] == pytest.approx(mass_load + proof["driveMeshN"])
        z0 = p["lowerBearingZ"]
        moment = mass_load * (proof["cgZM"] - z0) + proof["driveMeshN"] * (
            p["driveZ"] - z0
        )
        assert -proof["upperN"] * p["bearingPitchM"] == pytest.approx(moment, rel=3e-6)
    bad = spec["configuration"] | dict(
        radioLayout=spec["configuration"]["radioLayout"] | {"lteXM": 250.0}
    )
    with pytest.raises(ValueError):
        rig.expected(bad, 960)
    assert sleeve["tipM"] < long["tipM"] and sleeve["assembledKg"] > long["assembledKg"]
    assert len(cases["ballast"]["survival"]) == 4
    for key in cases["ballast"]["survival"]:
        assert key["nearN"] + key["farN"] == pytest.approx(
            p["ballast"]["kg"] * p["gravity"] * p["survivalG"]
        )
    with pytest.raises(ValueError, match="Sleeve"):
        fe.bending(
            spec["configuration"],
            spec["geometry"]["Rig720"],
            spec["head"],
            p,
            modulus=p["lowerModulusPa"],
            wind=12.0,
            acceleration=1.0,
            subdivisions=16,
            sleeve=True,
        )
