"""Recompute one current NR-01-W105 voyage after the shared-electronics revision.

This is a deliberately narrow experiment. Reconstruct an admitted physical
option and the 35 ms challenger from live SysML. The old hashes below are
checks against recorded inputs, never an alternative source of live settings.
Only the identified equipment-account delta is within this review's scope.
"""

from hashlib import sha256
import argparse
import json
from pathlib import Path
import math

from sysml_python import execution_session

from tools.boat_analysis import (
    sailing_loop as loop,
    sailing_navigation as nav,
    wing_feedback as feedback,
)
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.evidence.records import digest, source_hashes, validate
from tools.boat_analysis.optimization import installation, rig, section, wing, wing_grid

HERE = Path(__file__).resolve().parent
# Predecessors: signed predictive selection and the assembly-replay manifest
# and batch from the 35 ms challenger. Hash ordered JSON through wing.signature.
SIGNED = "3903b0fea888f0de06c0fcd0ffdfad582dada99257a897e8a2fe5f5d65668afc"
ORIGINAL_JOB = "580cb667a9e8eb82775cff51c797a3dc2ea5fe46309deb77b3bc4de05ff9b7a7"
ORIGINAL_SOURCES = "1c99af5650631e0fe97aff419fba909794e8a8e39590b774863944b8748c071b"
LIVE_SOURCES = "c7d36ecae876619eca2ffe0e8e181a056788ffd0f0f7905bc4c3cbbfdd8dc798"
# The four additions to the sailing source inventory since the signed
# wing archive which changed again in the shared-equipment revision.
AIS = {
    "models/analyses/ais.sysml": "bef4f03f7a37a594d112aa17c45f45adc5337f2f5a8bebe2d28516ad50037154",
    "models/configurations/ais.sysml": "0a29f271a15fd5f81006136016a4037b4a734e7c6e71d3c440f1678b47079e84",
    "models/vehicle/requirements/ais.sysml": "8d1765c393f2a975070cd026e0b370f4c315c8deb6069ab6863b0e53427eff94",
    "models/vehicle/verification/ais.sysml": "dbd8463b9ee8c09728411a312f7d57491f8253ccb4439af5e3d3652726ad8e8b",
}
CONFIG = dict(
    reserve=52.9213950617284, load=29.904243827160492, hold=22.050581275720166
)
PREVIOUS_W = 17.045819444444444
PREVIOUS_POWER = dict(perceptionW=6.555555555555555, servicesW=4.934708333333333)
CURRENT_POWER = dict(perceptionW=6.055555555555557, servicesW=4.934708333333331)
MODEL_HASH = "77cdecc52b99158be466662813b232dae6a9d6420e74cc984a155f092a786d06"


def check(matched, subject):
    """Reject a mismatched enrollment even under python -O."""
    if not matched:
        raise ValueError("Unverified current W105 trial: " + subject)


def sources(original, live):
    """Authenticate both source inventories, including the seven signed file changes."""
    check(wing.signature(live) == LIVE_SOURCES, "live source revision")
    before = {k: original.get(k, h) for k, h in live.items()} | AIS
    check(wing.signature(before) == ORIGINAL_SOURCES, "original source revision")
    changes = {
        k: dict(before=v, current=live[k]) for k, v in before.items() if live[k] != v
    }
    check(len(changes) == 11, "unexpected source change")
    validate({k: v for k, v in original.items() if k not in changes})
    return changes


def same_option(current, recorded):
    """Compare W105 exactly except for roundoff in resolved forces and moments.

    Linux and Windows trigonometric libraries differ by up to 1.78e-15 N
    on the signed grid. Allow 1e-14 N or N m only after the live screen
    has made its choices. Never round inputs, limits or returned results.
    """
    if current.keys() != recorded.keys() or any(
        current[k] != recorded[k] for k in current if k != "points"
    ):
        return False
    if len(current["points"]) != len(recorded["points"]):
        return False
    loads = {"driveN", "sideN", "shaftNm", "designNm"}
    for point, reference in zip(current["points"], recorded["points"], strict=True):
        if point.keys() != reference.keys():
            return False
        for key, value in point.items():
            expected = reference[key]
            if value == expected:
                continue
            if key not in ("limited", "free") or value is None or expected is None:
                return False
            if value.keys() != expected.keys():
                return False
            for field, actual in value.items():
                if field in loads:
                    if not math.isclose(
                        actual, expected[field], rel_tol=0, abs_tol=1e-14
                    ):
                        return False
                elif actual != expected[field]:
                    return False
    return True


def current_option(c, old, trial, candidate):
    """Rebuild the mass-shifted layout, then solve the static and structural grid anew."""
    check(c == old["config"] | CONFIG, "NR-01 configuration")
    mass = analysis_values(loop.MASS)["properties"]
    station = json.loads((HERE / "rig-selection.json").read_text())
    check(
        rig.fingerprint(old["config"], trial | dict(electronicsW=PREVIOUS_W), mass)
        == station["binding"],
        "historical rig inputs and mass properties",
    )
    layouts, _ = rig.layouts(c, trial, mass)
    layout = layouts[station["id"]]
    check(layout == station["rig"], "admitted station")
    search = analysis_values(wing_grid.SEARCH)
    panels = json.loads((HERE / "crescent-polars.json").read_text())
    wing_grid.validate(panels, wing_grid.plan())
    check(
        search == old["inputs"]
        and wing.signature(panels) == old["panelHash"] == candidate["panelHash"],
        "current panel plan and search grid",
    )
    rows, options, _, _ = wing.scan(
        c,
        search,
        analysis_values(section.TRIAL),
        layout | dict(pivot=search["pivot"]),
        panels,
    )
    index = candidate["trial"]
    check(
        index == old["id"] and index in options and not rows[index]["rejected"],
        "W105 structural and aerodynamic screening",
    )
    option = options[index] | dict(slowRate=search["driveRate"])
    check(
        same_option(option, old["option"]) and old["sealedScreen"] is False,
        "full installation, polar tables, trim and recovery scope",
    )
    limited = rows[index]["limited"]
    return dict(
        schema=1,
        id=index,
        config=c,
        inputs=search,
        panelHash=wing.signature(panels),
        option=option,
        sealedScreen=False,
        allPositive=limited["positive"] == limited["cases"],
    ), rows[index]


def drive():
    """Reconstruct only the catalog matched arm; exclude all stress variants."""
    hardware = nav.worm_assemblies()
    bounds = nav.worm_limits()
    (base,) = (
        p
        for spec, p in nav.worm_grid()
        if spec["motor"] == "3268G018BX4"
        and spec["quotient"] == 34
        and p["ratio"] == 108
    )
    p = base | dict(positionTauS=0.24, speedTauS=0.035, wakeBandRad=0.012, sleepMs=10)
    nav._check_worm(p, hardware, bounds)
    return p


def reviewed_job(job):
    """Match every other job field to the original 35 ms configuration.

    The previous values exist only in the hash comparison. Never substitute
    them in the power meter or in the serialized input.
    """
    check(job["power"] == job["power"] | CURRENT_POWER, "live power fields")
    old = job | dict(power=job["power"] | PREVIOUS_POWER)
    check(
        wing.signature(old) == ORIGINAL_JOB,
        "scenario, control, physics, sensors, drive or policy",
    )
    return {
        k: dict(before=v, current=job["power"][k])
        for k, v in PREVIOUS_POWER.items()
        if job["power"][k] != v
    }


@execution_session()
def run(out):
    """Check the new equipment scope, materialize a new --wing file, and run a single V2 job twice."""
    old = json.loads(loop.UPWIND_WING.read_text())
    signed = old.pop("signature")
    check(signed == SIGNED == wing.signature(old), "original W105 signature")
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    args = parser.parse_args(
        [
            "beat",
            "--policy",
            "economy",
            "--drive-rate",
            "1.45",
            "--seed",
            "851640",
            "--swell",
            "--step-ms",
            "10",
            "--wing",
            str(loop.UPWIND_WING),
            "--replay",
        ]
    )
    live = nav._inputs(args) | source_hashes([Path(wing.__file__).with_name("worm.py")])
    delta = sources(old["sources"], live)
    inputs = live | source_hashes(
        [
            Path(__file__),
            Path(feedback.__file__),
            HERE / "crescent-polars.json",
            HERE / "rig-selection.json",
            HERE / "crescent-selection.json",
        ]
    )
    c = loop.configuration()
    candidate = analysis_values(feedback.CANDIDATE)
    check(
        wing.signature(candidate)
        == "efe978d04976cff4dd3032e807a3c80069d9fa0e1d536c04675c95f56d54491d",
        "SysML W105 installation and policy",
    )
    trial = analysis_values(rig.TRIAL)
    gate = installation.require_installation(
        "NR01", allocation_study=True, parameters=trial
    )
    check(
        gate["modelHash"] == MODEL_HASH and trial["electronicsW"] == 16.545819444444444,
        "active model and equipment allocation",
    )
    current, screen = current_option(c, old, trial, candidate)
    current["sources"] = inputs
    current["signature"] = wing.signature(current)
    out.mkdir(parents=True, exist_ok=False)
    args.wing = out / "wing.json"
    loop.write(args.wing, current)
    for adverse in (False, True):
        wing.selected(args.wing, c, adverse)
    water = loop.spectrum()
    (base,) = nav.jobs(args, c, water)
    job = base | dict(worm=drive(), dynamic_power=nav.dynamic_power_inputs())
    changed_power = reviewed_job(job)
    batch = dict(schema=1, config=c, jobs=[job], workers=1)
    loop.write(out / "batch.json", batch)
    identity = dict(
        scope="Current NR-01-W105 V2 registration check only. No recovery or mission acceptance.",
        runtime=REVISION,
        modelHash=gate["modelHash"],
        predecessorModelHash="8fc9b17ed9e3490a3fed66c26cee380146658e6d8ce2263f9b42f4c9c1dc0345",
        configuration=[
            loop.CONFIG,
            loop.MASS,
            loop.POWER,
            rig.TRIAL,
            section.TRIAL,
            wing_grid.SEARCH,
            feedback.CANDIDATE,
            nav.MEMS,
            nav.FILTER,
            nav.STATE_POWER,
            nav.DRIVE_ENERGY,
            nav.WORM_ASSEMBLY,
            nav.WORM_ASSEMBLY_SEARCH,
            nav.WING_HEALTH,
        ],
        install=gate,
        candidate=candidate,
        liveWing=current["signature"],
        originalWing=SIGNED,
        originalJob=ORIGINAL_JOB,
        parentSources=ORIGINAL_SOURCES,
        liveSources=LIVE_SOURCES,
        sourceChanges=delta,
        configChanges={k: dict(before=old["config"][k], current=c[k]) for k in CONFIG},
        electronicsW=dict(before=PREVIOUS_W, current=trial["electronicsW"]),
        powerChanges=changed_power,
        rigStudy=rig.fingerprint(c, trial, analysis_values(loop.MASS)["properties"]),
        sources=inputs,
        health=analysis_values(nav.WING_HEALTH),
        installationRow=screen,
        compiler=loop.invoke("rustc", "-Vv").decode(),
    )
    native = nav._native(out, batch, args)
    identity.update(native)
    rows = json.loads((out / "results.json").read_text())
    repeated = loop.execute(loop.build(), json.loads((out / "batch.json").read_text()))
    check(
        len(repeated) == 1
        and all(repeated[0][k] == rows[0][k] for k in ("job", "trace", "metrics")),
        "headless repeat",
    )
    (record,) = rows
    trace, m = record["trace"], record["metrics"]
    check(
        trace["worm_profile"] == job["worm"]
        and trace["worm_health_profile"] == identity["health"]
        and trace["dynamic_power_profile"] == job["dynamic_power"],
        "executed profiles",
    )
    check(
        math.isclose(
            m["worm"]["busWh"], m["dynamic_power"]["wh"]["wing"], rel_tol=1e-10
        ),
        "wing bus ledger",
    )
    check(
        any(p["channel"] == identity["health"]["channel"] for p in trace["received"]),
        "delivered health",
    )
    identity["repeatIdentical"] = True
    identity["wasm"] = loop.browser(out, batch, water, args, identity)
    validate(inputs)
    identity["artifacts"] = {
        p.relative_to(out).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in out.rglob("*")
        if p.is_file()
    }
    loop.write(out / "provenance.json", identity)
    print("Verified current registered trial", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
