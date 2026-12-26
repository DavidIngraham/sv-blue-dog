"""Detect stale production assembly files, mass ledgers or procurement links."""

import csv
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
CAD = ROOT / "projects/vessel/assembly/candidates/reference/cad"


def test_sources():
    """Check linked native geometry byte-for-byte and portable text with LF."""
    index = json.loads((CAD / "Assembly-index.json").read_bytes())
    report = json.loads((CAD / "Checks.json").read_bytes())
    assert report["runtime"] == index["runtime"]
    for name, digest in index["sha256"].items():
        assert sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    for name, digest in report["inputs"].items():
        data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        assert sha256(data).hexdigest() == digest, name
    for section in ("parts", "stormParts"):
        assert set(index[section]) <= set(index["sha256"])


def test_mass_and_installation():
    """Both assemblies must have a closed ledger and one of each installed option."""
    index = json.loads((CAD / "Assembly-index.json").read_bytes())
    report = json.loads((CAD / "Checks.json").read_bytes())
    with (CAD / "Weight.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    for case, section, wing, count in [
        ("SC01", "parts", "Rig960", 1033),
        ("SC01-storm", "stormParts", "Rig720", 1043),
    ]:
        parts = index[section]
        roles = [p["role"] for p in parts.values()]
        assert len(roles) == len(set(roles))
        assert {"Radio", "Station", "R1", "W1G-Stock", "PV2-Lanes", wing} <= set(roles)
        assert {"Drive-Wing", "Drive-Rudder", "Service", "Access"} <= set(roles)
        assert "Transmission" not in roles
        assert ("Shoulders" in roles) == (wing == "Rig720")
        assert len({"Rig960", "Rig720"} & set(roles)) == 1
        bodies = [b for e in parts.values() for b in e["bodies"]]
        assert len(bodies) == count
        assert all(
            b["density"] > 0 and b["material"] and b["massG"] > 0 for b in bodies
        )
        items = [r for r in rows if r["Configuration"] == case]
        assert len(items) == count
        check = report["checks"][case]
        assert check == index["checks"][case]
        assert check["checked"] == count
        assert (
            check["count"] == check["skipped_pairs"] == check["pairs_not_checked"] == 0
        )
        total = sum(float(r["g"]) for r in items)
        assert total == pytest.approx(check["massG"], abs=0.004)
        loads = report["cases"][case]
        assert total == pytest.approx(loads["modeled"]["massKg"] * 1000, abs=0.004)
        groups = loads["groups"]
        booked = sum(a["modeledG"] + a["holdG"] for a in groups.values())
        assert booked == pytest.approx(loads["withProvision"]["massKg"] * 1000)
        assert groups["rig"]["holdG"] >= loads["additionalFinishG"]
        assert loads["withProvision"]["clearance"][-1]["panelAftLowMm"] > 0
        assert loads["inertia"]["massKg"] == pytest.approx(booked / 1000)
        assert loads["inertia"]["meshResolvedKg"] > 15
        for low, measured, high in zip(
            loads["inertia"]["localShapeLowerKgM2"],
            loads["inertia"]["inertiaKgM2"],
            loads["inertia"]["localShapeUpperKgM2"],
            strict=True,
        ):
            assert 0 < low <= measured <= high
        assert groups["telemetry"]["modeledG"] + groups["telemetry"][
            "holdG"
        ] == pytest.approx(100)
        tower = next(entry for entry in parts.values() if entry["name"] == "Radio")
        assert tower["translateMm"] == [0, 0, 608 if wing == "Rig960" else 488]


def test_procurement():
    """Keep supplier references and local subassembly links usable."""
    with (CAD / "BOM.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len({r["id"] for r in rows}) == len(rows)
    for row in rows:
        assert len(row) == 11 and all(row.values()) and None not in row
        source = row["source"]
        assert source.startswith("https://") or (CAD / source).is_file()
        if row["disposition"] == "candidate":
            assert row["part"] and row["maker"] != "Unselected"
    assert {
        "FOAM-0204",
        "SSCHS-M3-8",
        "SSCHS-M3-10",
        "INR-21700-P45B",
        "SARA-R510S-01B",
        "RAK3172-T US915",
    } <= {r["part"] for r in rows}
    with (ROOT / "projects/vessel/actuation/servo/cad/BOM.csv").open(encoding="utf-8") as stream:
        kits = list(csv.DictReader(stream))
    assert {"FIT1034", "61908-2RS1", "61808-2RS1", "ATO-H2042-12S"} <= {
        k["part"] for k in kits
    }
    assert not any("belt" in r["item"].lower() for r in rows)


def test_loaded_support_and_damage_modes():
    """Keep all access gauges and the distinction between flotation and retrieval."""
    run = json.loads((CAD / "Service-checks.json").read_bytes())
    assert not run["release"]
    assert len(run["facings"]["rings"]) == 4
    assert run["facings"]["addedG"] == pytest.approx(201.4, abs=0.1)
    assert run["facings"]["optionalShimsG"] == pytest.approx(3.072)
    for file, digest in run["source"].items():
        assert (
            sha256((ROOT / file).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            == digest
        ), file
    f = run["fit"]
    for key in ("toolFit", "withdrawal"):
        assert f[key]["interferences"] == 0 and f[key]["bodies"] == f[key]["checked"]
    assert f["toolDiameterMm"] == 10 and f["cassettePerSide"] == 9
    assert (
        len(f["lids"]) == 8
        and sum(row["captiveM3"] for row in f["lids"].values()) == 54
    )
    for key in ("Rig960", "Rig720"):
        q = run["support"][key]
        nominal = q["service"]["seats"]["upper"]["broadside"]
        assert nominal["nominalTravelMm"] > nominal["shimmedTravelMm"]
        survival = q["survival"]["seats"]["upper"]
        assert survival["cornerAngleDeg"] == 45
        assert (
            survival["broadside"]["stressMPa"]
            < survival["broadside"]["unclosedStressMPa"]
        )
        assert survival["broadside"]["shearRatio"] > 3
        assert survival["wetBondTenPercentLostRatio"] > 3
        assert survival["forwardLeadRecess"]["matchedSeatsRatio"] > 3
    upper = run["support"]["Rig960"]
    assert upper["service"]["unsupportedModulusCase"]
    assert upper["survival"]["seats"]["upper"]["wetBondTwentyPercentLostRatio"] < 3
    assert (
        upper["survival"]["seats"]["upper"]["broadside"]["unfacedPeakShearMPa"] > 20 / 3
    )
    for case in run["flotation"].values():
        q = case["states"]
        assert q["main"]["surplusL"] - q["mainBare"]["surplusL"] == pytest.approx(
            3.246576
        )
        assert (
            q["mainBare"]["freeboardMm"]["stern"]
            < 0
            < q["main"]["freeboardMm"]["stern"]
        )
        assert q["mainUptake"]["surplusL"] < q["main"]["surplusL"]
        for side in ("Port", "Starboard"):
            assert q["mainOnly" + side]["freeboardMm"]["aftPanelLow"] < 0
        for fault in ("Steering", "Sealed blade", "Bow"):
            assert q["mainAnd" + fault]["outcome"] == "insufficient total volume"
            assert q["singleLost" + fault]["outcome"] == "upright equilibrium found"
        for label in ("intact", "main", "mainSealedWing", "drySealedWing"):
            assert q[label]["searchStarts"] == 42
            assert all(len(curve) == 13 for curve in q[label]["curve"].values())
