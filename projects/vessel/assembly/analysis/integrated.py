"""Build and run the opt-in SC-01-I1 virtual boat, with no launch authority.

All installed coordinates are forward/port/up in metres about the loaded CG.
Keep the original single-leg H1 study and its archived inputs unchanged.
"""

import argparse
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from math import isclose, pi
from sysml_python import execution_session
from tools.boat_analysis import science, hull_study, sailing_loop as loop
from tools.boat_analysis.geometry import keel as joints, fairing, chassis
from tools.boat_analysis.model.runtime import ROOT, scalar_calculation
from tools.boat_analysis.evidence.records import digest, validate
from . import keel, solar, survey, passage, twin, immersion, headway, righting

CAD = ROOT / "projects/vessel/assembly/cad"
TRIAL = "BlueDogScienceHull::integratedTrial"
BUDGET = "BlueDogScienceBudget::"
SERVO = BUDGET + "servoHardware."
SOURCES = {
    "N1": "projects/vessel/sensors/ais/firmware/receiver.c",
    "W1G": "projects/vessel/sensors/wind/firmware/wind.c",
    "S1": "projects/vessel/actuation/servo/firmware/profile.h",
    "PD1": "projects/vessel/power/distribution/cad/README.md",
}
CASES = {
    "clear": (),
    "crossing": (),
    "overtake": (),
    "opposing": (),
    "two": (),
    "near-far": ("Interference",),
    "silent": ("Silence",),
    "restart": ("Receiver",),
    "mast": ("Mast",),
    "unreported": (),
    "lost-watch": ("Watch",),
    "compound": ("Watch", "Link", "Weather", "Recovery"),
    "upwind": (),
    "low-pack": (),
    "wind": ("Wind",),
    "compass": ("Bias",),
    "navigation": ("Nav",),
    "axis": ("Axis",),
    "brake": ("Brake",),
    "short": ("Short",),
    "host": ("Host",),
    "jam": (),
    "shade": ("Shadow",),
    "lab": ("Lab",),
    "calibration": ("Calibration",),
    "brownout": ("Brownout",),
    "lockout": ("Brownout", "FailedStart"),
    "leak-link": ("Link",),
    "link": ("Link",),
    "leak": (),
    "barrier": (),
    "stuck-dry": (),
    "pump": (),
    "blocked": ("PumpBlocked",),
    "dry-run": ("PumpDry",),
    "no-watch": ("Watch",),
}


def fingerprint(value):
    """Hash the canonical installation inputs independently of scenario order."""
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def cad_check(name, dims, field, hashes, files):
    """Reject mismatched SI/mm inputs and stale released STEP files."""
    folder = CAD / name
    record = json.loads((folder / "comparison.json").read_text())
    if any(record[field].get(k) != v for k, v in dims.items()):
        raise ValueError("Regenerate " + name + " CAD for this model")
    for path in files:
        if hull_study.digest(folder / path) != record[hashes][path]:
            raise ValueError("Changed STEP " + path)
    return record


TIP = ROOT / "projects/vessel/sensors/wind/cad/up/W1G-Tip.json"


def wind_head(model):
    """Bind W1G to the shared crescent root and verify upward head dimensions."""
    from projects.vessel.sensors.wind.analysis.up import masthead

    fit = json.loads(masthead.FIT.read_text())
    g = json.loads(TIP.read_text())
    for path in (
        TIP.with_suffix(".sc"),
        TIP.with_suffix(".step"),
        masthead.FIT,
        masthead.ENV,
    ):
        if masthead.digest(path) != g["sha256"][path.name]:
            raise ValueError("Stale W1G geometry " + path.name)
    dims = fit["dimensions"] | dict(
        windPostM=masthead.POST, windMirrorM=g["diameterMm"], windHeadM=48, windLidM=8
    )
    for key, value in dims.items():
        if not isclose(model.eval(TRIAL + "." + key) * 1000, value):
            raise ValueError("W1G size mismatch " + key)
    return dict(
        dimensions=dims, stations=fit["stations"][:1], configuration=g["configuration"]
    )


def web_head(model):
    """Use STEP surfaces for both labs, omitting array geometry on bare H1."""
    from . import prototype, pv2

    prototype.check(solar.inputs()[0], pv2.design(model))
    return wind_head(model) | dict(cad=json.loads(prototype.MESH.read_text()))


def install(model, pump=False, *, array=None):
    """Re-trim the vessel with K1 joints, solar and optional pump growth."""
    _, data = hull_study.candidate([0, 0, 0])
    p, c, r, d, _ = joints.inputs()
    k = cad_check(
        "K1",
        d,
        "dimensionsMmAndSI",
        "sha256",
        ["K1-frame.step", "K1.step", "K1-C1.step"],
    )
    f = fairing.inputs()[2]
    cad_check("F1", f, "dimensionsMm", "artifacts", ["F1.step", "F1-C1.step"])
    profile = {
        a.name: model.eval(TRIAL + "." + a.name)
        for a in model.get(TRIAL).members("attributeUsage")
    }
    for n in (
        "statusMs",
        "hostStartMs",
        "branchStartMs",
        "uploadMs",
        "radioDelayMs",
        "staleMs",
        "watchIntervalMs",
        "reportMs",
        "receiverRecoveryMs",
        "queueDepth",
    ):
        if int(profile[n]) != profile[n]:
            raise ValueError("Expected integral " + n)
        profile[n] = int(profile[n])
    bench = {
        k: model.eval("BlueDogPowerSupervisor::bench." + k)
        for k in "cellTripV cellReleaseV busTripV busReleaseV continuousLoadedS attemptLimit pollMs standbyInputW".split()
    }
    series = model.eval("BlueDogScience::trialPack.series")
    if (
        series != 4
        or profile["fullV"] != model.eval("BlueDogScience::trialPack.highVoltage")
        or profile["tripA"] > model.eval("BlueDogScience::trialPack.currentLimitA")
    ):
        raise ValueError("Incompatible pack or branch current")
    profile.update(
        tripV=max(bench["busTripV"], series * bench["cellTripV"]),
        releaseV=max(bench["busReleaseV"], series * bench["cellReleaseV"]),
        dwellMs=round(1000 * bench["continuousLoadedS"]),
        attemptLimit=bench["attemptLimit"],
        pollMs=bench["pollMs"],
        standbyInputW=bench["standbyInputW"],
    )
    profile["prequalified"] = supply(
        model,
        bench,
        profile["fullV"],
        series,
        bench["continuousLoadedS"],
        0,
        profile["simulatedLoadProof"],
    )
    for key, path in {
        "lab": "BlueDogWetLabs::habA.labId",
        "ais": "BlueDogAisConfiguration::n1.device",
        "motor": SERVO + "motorSku",
    }.items():
        if profile[key] != model.eval(path):
            raise ValueError("Review selection " + key)
    if (profile["keelVariant"], profile["windVariant"]) != ("K1", "W1G"):
        raise ValueError("Unsupported assembly")
    additions = []
    ledger = keel.load_case(p, c, r, d, "K1", k["cad"], installation=additions)
    if ledger["kgByItem"] != k["K1"]["kgByItem"]:
        raise ValueError("Changed K1 load calculation")
    pv = solar.inputs()[1]
    area = solar.geometry(p, pv)["deckM2"]
    efficiency = pv.efficiency * pv.derating * pv.conversion
    height = p["deck"]
    if array is not None:
        cad_check("PV2", array, "design", "sha256", ["PV2.sc", "PV2.step"])
        if profile["deckFraction"] != 1 or not isclose(area, array["deckM2"]):
            raise ValueError("PV2 requires two complete deck lanes")
        from . import prototype

        assembly = prototype.check(p, array)
        profile["panels"] = assembly["sections"]
        profile["wingBox"] = [
            v / 1000 - (p["mast"] if i in (0, 3) else p["deck"] if i in (2, 5) else 0)
            for i, v in enumerate(assembly["boundsMm"]["Wing"])
        ]
        profile["mastX"] = p["mast"]
        data["solar"] = array
        height += array["thicknessM"] / 2
        efficiency = array["effectiveW"] / (1000 * area)
    additions.extend(
        [
            (
                pv.laminateKgM2 * area * profile["deckFraction"],
                pv.deckCenterX,
                height,
            ),
            (pv.supportKg, 0, p["machineryZ"]),
        ]
    )
    if pump:
        additions.append(
            (
                p["pumpGrowthKg"],
                model.eval("BlueDogScience::ingressTrial.detectorX"),
                -p["depth"],
            )
        )
    loaded = hull_study.hull.evaluate(p, installation=additions)
    if not loaded["screened"]:
        raise ValueError(loaded["margins"])
    points = immersion.stations(chassis.sections(loaded), f, immersion.TRIAL)[0]
    face = (points[len(points) // 2] / 1000).tolist()
    face[2] -= loaded["waterlineM"]
    profile.update(
        probe=[x - y for x, y in zip(face, loaded["cgM"], strict=True)],
        probeArea=(f["opticSide"] / 1000) ** 2,
        capacityWh=p["usableWh"],
        aisW=model.eval("BlueDogAisConfiguration::n1.allocatedRailW"),
        deckArea=area,
        efficiency=efficiency,
        limitW=pv.limitW,
        awakeW=pv.awakeW + pv.channelW,
        sleepW=pv.sleepW,
        pump=pump,
        events=[],
        transmitting=[True, True],
    )
    for prefix, names in [
        (
            BUDGET + "inputs.",
            "controlW navigationW journalW windW radioActiveW radioIdleW payloadW conversion",
        ),
        (
            SERVO,
            "voltageLimitV uvV derateC stopC commandA phaseLimitA",
        ),
    ]:
        profile.update({n: model.eval(prefix + n) for n in names.split()})
    # I1 is the frozen 180/60 control arm. Fit the sourced drives explicitly
    # after selecting PV2's planetary correction, before outbound and return.
    profile.update(
        wingRatio=model.eval(SERVO + "controlWingRatio"),
        helmRatio=model.eval(SERVO + "controlHelmRatio"),
    )
    data.update(
        geometry=loaded,
        configuration=profile["version"],
        loads=additions,
        installation=profile,
        cad={
            str(x.relative_to(ROOT)): hull_study.digest(x)
            for x in [
                CAD / "K1/comparison.json",
                CAD / "F1/comparison.json",
                TIP,
                *(
                    [
                        CAD / "PV2/comparison.json",
                        prototype.INDEX,
                        prototype.RIGS,
                        prototype.MESH,
                    ]
                    if array
                    else []
                ),
                *(ROOT / s for s in SOURCES.values()),
            ]
        },
    )
    data["fingerprint"] = fingerprint(data)
    return data


def drives(model, job, p):
    """Use the FIT1034 phase convention and S1 low-side limits. Keep the
    existing gearbox friction, rotor inertia and servo-loop time surrogates."""

    def h(key):
        return model.eval(SERVO + key)

    for axis, ratio in [("worm", "wingRatio"), ("helm_drive", "helmRatio")]:
        motor = job[axis]
        motor.update(
            railV=p["voltageLimitV"],
            ratio=p[ratio],
            torqueNmPerA=h("kt"),
            resistanceOhm=h("phaseOhm"),
            inductanceH=h("phaseH"),
            polePairs=int(h("polePairs")),
            currentLimitA=p["phaseLimitA"],
            maxC=p["stopC"],
            pregearEfficiency=h("trialEfficiency"),
            standbyW=model.eval(BUDGET + "nominalFeed.standbyPairMW") / 2000,
            activeW=model.eval(BUDGET + "nominalFeed.pairW") / 2,
        )
        motor["v2"].update(
            mosfetOhm=h("fetOhm"),
            shuntOhm=h("shuntOhm"),
            chokeH=0,
            chokeOhm=0,
            switchHz=h("pwmHz"),
            rippleFraction=1,
            monitorJ=0,
        )


def candidate(pump=False, *, array=None):
    """Return a shared H1 batch configuration and per-course installed jobs."""
    m = science.science_model()
    data = install(m, pump, array=array)
    batch, blocks = survey.jobs(data, False)
    head = wind_head(m)
    cases, _, _ = twin.scenarios(m, data, batch["config"])
    bases = {}
    for block in ["swell-pass", "swell-fault"]:
        for label, j in blocks[block]:
            name = j["scenario"]["name"]
            if (
                label != "selective"
                or name not in ("straight", "crossing", "beat")
                or name in bases
            ):
                continue
            base = deepcopy(j)
            profile = data["installation"] | dict(fingerprint=data["fingerprint"])
            base.update(integrated=profile, ingress=cases["Dry"])
            drives(m, base, profile)
            bases[name] = base
    section = bases["beat"]["section"]
    mount = section["installation"]
    chord = 1000 * (batch["config"]["sail"] / batch["config"]["aspect"]) ** 0.5
    profile = [
        [
            chord * (x - mount["pivot"]),
            chord * (a - mount["shaftY"]),
            chord * (b - mount["shaftY"]),
        ]
        for x, a, b in section["shape"]
    ]
    if any(
        not isclose(x, y, abs_tol=1e-6)
        for row, saved in zip(profile, head["stations"][0]["points"], strict=True)
        for x, y in zip(row, saved, strict=True)
    ):
        raise ValueError("W1G transition does not fit this wing")
    return data, batch | dict(jobs=[]), bases, cases


def scene(inputs, name, seed, trace=False):
    """Pair identical weather realizations. Hardware fault times are elapsed ms."""
    data, _, bases, bays = inputs
    course = (
        "straight"
        if name
        in (
            "clear",
            "leak",
            "barrier",
            "stuck-dry",
            "pump",
            "blocked",
            "dry-run",
            "lab",
            "calibration",
            "shade",
        )
        else "beat"
        if name == "upwind"
        else "crossing"
    )
    job = deepcopy(bases[course])
    p = job["integrated"]
    if p["pump"] != (name in ("pump", "blocked", "dry-run")):
        raise ValueError("Wrong pump fit")
    job.update(seed=seed, trace=trace)
    s = job["scenario"]
    s["name"] = name
    if name == "upwind":
        s["actor"] = deepcopy(bases["crossing"]["scenario"]["actor"])
    if name == "overtake":
        s["actor"].update(start=[-22, 1, 0], velocity=[2, 0, 0])
    if name == "opposing":
        s["actor"].update(start=[46, 0, 0], velocity=[-1, 0, 0])
    if name in ("two", "near-far"):
        job["traffic"] = dict(
            second=s["actor"] | dict(start=[26, 23, 0], velocity=[0, -1.2, 0])
        )
    if name in ("unreported", "lost-watch", "compound"):
        p["transmitting"][0] = False
    if name in ("leak", "barrier", "stuck-dry", "pump", "blocked", "dry-run"):
        job["ingress"] = bays["StuckDry" if name == "stuck-dry" else "Leak"].copy()
        if name == "barrier":
            job["ingress"]["transfer_mm2"] = bays["Barrier"]["transfer_mm2"]
    if name == "low-pack":
        s["fault"] = "Reserve"
    if name == "jam":
        s.update(fault="Stuck", onset=8)
    if name == "leak-link":
        job["ingress"] = bays["Leak"].copy()
    for fault in CASES[name]:
        start = 0 if name in ("no-watch", "near-far", "blocked", "dry-run") else 8000
        if name == "leak-link":
            start = 3000
        end = (
            11000
            if fault in ("Mast", "Receiver", "Host", "Brownout") or name == "leak-link"
            else s["seconds"] * 1000
        )
        p["events"].append(dict(fault=fault, start=start, end=end))
    return job


def supply(model, bench, volts, series, elapsed, failures, loaded):
    """Evaluate a balanced-cell bench supply proof with current SysML limits."""
    return scalar_calculation(
        model,
        "BlueDogConfigurationInstalledStorage::SupplyQualified",
        arguments=[
            False,
            True,
            True,
            False,
            False,
            volts / series,
            volts,
            bench["cellTripV"],
            bench["cellReleaseV"],
            bench["busTripV"],
            bench["busReleaseV"],
            elapsed,
            bench["continuousLoadedS"],
            loaded,
            failures,
            bench["attemptLimit"],
        ],
    )


def return_job(job, result, settings):
    """Reorient the same reach after arrival. Maintain pack, clock, target
    trajectories, remaining faults, thermal state and the lab backlog.
    Re-trim and reacquire contacts on the home course. No virtual servicing."""
    m = result["metrics"]
    e = m["integrated"]
    if m["terminal"] != "finish" or m["entered_exclusion"] or e["inhibit"]:
        return None
    rev = deepcopy(job)
    if "sea" in rev:
        rev["sea"]["carry"] = deepcopy(m["sea"]["carry"])
    if "reach" in job:
        rev["reach"] = headway.reciprocal(
            job["reach"], job["scenario"]["end"], m["time_ms"]
        )
    start = m["time_ms"]
    rev["ingress"].update(
        initial_m3=m["ingress"]["main_m3"],
        onset_ms=max(0, rev["ingress"]["onset_ms"] - start),
    )
    s = passage.home_course(rev["scenario"], settings)
    for actor in (s["actor"], rev.get("traffic", {}).get("second")):
        if actor:
            actor["start"] = [
                origin - x - v * start / 1000
                for origin, x, v in zip(
                    [s["end"], 0, 0], actor["start"], actor["velocity"], strict=True
                )
            ]
            actor["velocity"] = [-v for v in actor["velocity"]]
    p = rev["integrated"]
    p.update(
        carry=e["carry"],
        sunBearingRad=p["sunBearingRad"] + pi,
        events=[
            evt | dict(start=max(0, evt["start"] - start), end=evt["end"] - start)
            for evt in p["events"]
            if evt["end"] > start
        ],
    )
    p.pop("replay", None)
    rev["survey"].update(home=True)
    rev.pop("leg")
    rev.update(
        scenario=s,
        arrival=(job["leg"]["start_wh"] - m["used_wh"], start),
        seed=job["seed"] + 2000,
    )
    return rev


def verify_energy(m):
    """Close the pack ledger in Wh including charge clipping and internal losses."""
    e = m["integrated"]
    used = (
        sum(
            e[n + "_wh"]
            for n in (
                "drive",
                "service",
                "radio",
                "lab",
                "pump",
                "dissipation",
                "rejected",
            )
        )
        - e["solar_wh"]
    )
    if not isclose(used, m["used_wh"], abs_tol=1e-7):
        raise ValueError(f"Unbalanced integrated account {used} vs {m['used_wh']}")
    if (
        len(e["journal"]) != m["eligible"]
        or e["valid"] + e["rejected"] != m["eligible"]
    ):
        raise ValueError("Unaccounted lab opportunity")


def lab_decision(
    model,
    reading,
    *,
    commissioned=False,
    reference=False,
    accepted=False,
    first=True,
    installation=1,
    reported=1,
    ordered=True,
    matched=True,
):
    """Evaluate native record and reference gates. A synthetic sample alone
    carries no commissioning, matched-reference or quality acceptance."""
    valid = reading["valid"]
    return scalar_calculation(
        model,
        "BlueDogWetLabs::CreditLabWindow",
        arguments=[
            commissioned,
            installation,
            reported,
            matched,
            ordered,
            valid,
            True,
            first,
            valid,
            valid,
            valid,
            matched,
            reference,
            accepted,
        ],
    )


def coverage(model, binary, batch, base, pump):
    """Check installed signals against a real Rust frame and live SysML occurrences.

    This supplementary inventory does not upgrade the baseline or certify a
    requirement. A linked challenge can still end in failure or be withheld.
    """
    inventory = twin.inventory(model, json.loads(loop.invoke(binary, "bindings")))
    parts = {r["path"]: r["id"] for r in inventory["parts"]}
    bindings = {}
    for row in json.loads(loop.invoke(binary, "installed-bindings")):
        name = row["path"]
        if name == "chassis.pumpSpace" and not pump:
            continue
        if not set(row["faults"]) <= CASES.keys() or name in bindings:
            raise ValueError(name)
        bindings[name] = row | dict(subject=parts[name], scope="virtual approximation")
    links = {
        "SC-002": ["lost-watch", "compound", "unreported", "crossing"],
        "SC-004": ["calibration", "lab"],
        "SC-006": ["low-pack", "upwind"],
        "SC-009": ["brownout", "lockout"],
        "SC-010": ["link", "leak-link"],
        "SC-019": ["barrier"],
        "SC-020": ["stuck-dry", "leak", "leak-link"],
    }
    if pump:
        links = {"SC-020": ["pump", "blocked", "dry-run"]}
    requirements = [
        r | dict(challenges=links[r["code"]])
        for r in inventory["requirements"]
        if r["code"] in links
    ]
    if len(requirements) != len(links):
        raise ValueError("Changed SC-01 requirements")
    probe = base | dict(trace=True, scenario=base["scenario"] | dict(seconds=6))
    frame = loop.execute(binary, batch | dict(jobs=[probe]))[0]["trace"]["frames"][-1]
    twin.reconcile(dict(bindings=bindings), frame)
    return dict(
        candidate=base["integrated"]["fingerprint"],
        bindings=bindings,
        requirements=requirements,
        geographic=[
            r
            for r in inventory["requirements"]
            if r["code"] in {f"SC-{i:03d}" for i in range(21, 28)}
        ],
    )


def run_legs(binary, batch, index, settings, out, name, home=False):
    """Forecast without incident truth. Write rejected decisions even if no jobs run."""
    if not index:
        return [], []
    geographic = {}
    charted = [j for _, j in index if "reach" in j]
    if charted:
        jobs = [{k: v for k, v in j.items() if k != "arrival"} for j in charted]
        decisions = json.loads(
            loop.invoke(
                binary,
                "reach-release",
                data=json.dumps(batch | dict(jobs=jobs), allow_nan=False).encode(),
            )
        )
        for j, d in zip(charted, decisions, strict=True):
            geographic[id(j)] = d
        loop.write(out / (name + "-geography.json"), decisions)
    candidates = [
        (k, j) for k, j in index if "reach" not in j or geographic[id(j)]["permitted"]
    ]
    forecasts = headway.predict(binary, batch, candidates, settings, out, name, home)
    released, log = passage.release(
        index,
        batch["config"],
        settings,
        returning=home,
        forecasts=forecasts,
        geographic=geographic,
    )
    loop.write(out / (name + "-decisions.json"), log)
    if not released:
        return [], []
    payload = batch | dict(jobs=[j for _, j in released])
    loop.write(out / (name + "-batch.json"), payload)
    results = loop.execute(binary, payload)
    for r in results:
        verify_energy(r["metrics"])
    loop.write(out / (name + "-results.json"), results)
    return released, results


def firmware(index, out):
    """Provide decoded sensor observations only on actual runs."""
    from .sensor_replay import prepare

    if index:
        prepare(index, out)


def studio(out, inputs, seed, provenance, pump, wiring, *, blog_home=None, region=None):
    """Build local, unreleased single-leg experiments with the shared WASM solver."""
    from .geographic import scenes as reach_scenes

    _, batch, _, _ = inputs
    scenes = {
        k: scene(inputs, k, seed, True)
        for k in CASES
        if pump == (k in ("pump", "blocked", "dry-run"))
    }
    from . import gorge

    maps = reach_scenes(batch["config"])
    start = scenes["pump" if pump else "crossing"]
    if not pump and wiring.get("array"):
        for name in (*gorge.DATES, *gorge.STRESS):
            job = deepcopy(scenes["clear"])
            if name in gorge.STRESS:
                job["bins"] = 16
            job["scenario"].update(gorge.weather(name), name=name, end=50)
            job["reach"] = deepcopy(
                maps["Hatchery ENC" if name.startswith("Hatchery") else "Gorge ENC"]
            )
            job["reach"]["policy"]["flow"] = job["scenario"]["current"][:2]
            scenes[name] = job
        start = scenes["Gorge breeze"]
        if region is not None:
            from . import hood_lyle

            spec, initial, package = region
            atlas = hood_lyle.compile_atlas(spec, package)
            batch = batch | dict(regional=base64.b64encode(package[0]).decode("ascii"))
            start = hood_lyle.install(scenes, maps, atlas, initial)
            wiring = wiring | dict(atlas=atlas)
    binary = loop.wasm()
    identity = provenance | dict(
        configuration="SC-01-I1",
        executable=hashlib.sha256(binary).hexdigest(),
        firmwareReplay=False,
        mode="unreleased experiment",
    )
    loop.bundle_html(
        out / "sail.html",
        "live",
        dict(
            batch=batch | dict(workers=1, jobs=[start]),
            installedScenes=scenes,
            reaches=maps,
            gorge=gorge.forcing(),
            installedWiring=wiring,
            windHead=web_head(science.science_model()),
            presets={k: j["scenario"] for k, j in scenes.items()},
            blogHome=blog_home,
            coverage=None,
            baselineRig=None,
            stations={},
            sections=[],
            wingStudy=None,
            pivot=start["rig"]["pivot"],
            swell=start["scenario"]["jonswap"]["swell"],
            provenance=identity,
            wasm=base64.b64encode(binary).decode(),
        ),
        "SC-01 I1 encounter trials",
    )


@execution_session()
def run(
    out,
    names,
    seeds,
    *,
    trace=False,
    replay=False,
    trial=False,
    workers=4,
    browser=False,
):
    """Run paired SC-01 encounters. Trial mode leaves launch authority absent
    for isolated failure injection. Mission mode gates each leg independently."""
    out.mkdir(exist_ok=False, parents=True)
    binary = loop.build()
    m = science.science_model()
    settings = passage.settings()
    sources = fingerprints(
        *(
            p
            for p in (loop.CRATE / "replay").iterdir()
            if p.suffix in (".jsx", ".mjs", ".json", ".css")
        )
    )
    info = dict(
        runtime=science.REVISION,
        sources=sources,
        binary=hull_study.digest(loop.CRATE / binary),
        compiler=loop.invoke("rustc", "-Vv").decode(),
        mode="unreleased experiment" if trial else "virtual mission",
        hardwareAccepted=False,
        firmwareReplay=replay,
    )
    summary = []
    for pump in (False, True):
        selected = [
            name for name in names if pump == (name in ("pump", "blocked", "dry-run"))
        ]
        if not selected:
            continue
        group = out / ("pump" if pump else "standard")
        group.mkdir()
        data, batch, _, _ = q = candidate(pump)
        batch.update(workers=workers)
        loop.write(group / "candidate.json", data)
        wiring = coverage(m, binary, batch, q[2]["straight"], pump)
        loop.write(group / "coverage.json", wiring)
        if browser:
            studio(group, q, seeds[0], info, pump, wiring)
        index = [
            ("approach", scene(q, name, seed, trace))
            for name in selected
            for seed in seeds
        ]
        if replay:
            firmware(index, group)
        if trial:
            payload = batch | dict(jobs=[j for _, j in index])
            loop.write(group / "trial-batch.json", payload)
            results = loop.execute(binary, payload)
            for row in results:
                verify_energy(row["metrics"])
            loop.write(group / "trial-results.json", results)
            arms = [("trial", results)]
        else:
            for _, j in index:
                j["survey"].update(
                    approach=True,
                    endpointEaseRad=settings["endpointEaseRad"],
                    beatEaseRad=settings["beatEaseRad"],
                )
            released, rows = run_legs(binary, batch, index, settings, group, "out")
            back = [
                ("approach", h)
                for (_, j), row in zip(released, rows, strict=True)
                if (h := return_job(j, row, settings))
            ]
            if replay:
                firmware(back, group)
            _, returns = run_legs(binary, batch, back, settings, group, "home", True)
            arms = [("out", rows), ("home", returns)]
        summary.extend(summarize(m, arms, trial, group))
    validate(sources)
    loop.write(out / "summary.json", dict(provenance=info, results=summary))
    for row in summary:
        print(
            row["case"], row["seed"], row["leg"], row["terminal"], row.get("fault", "")
        )


def fingerprints(*extra):
    """Hash candidate source inputs plus the drivers specific to this run."""
    from . import prototype

    return survey.fingerprints(
        TIP,
        ROOT / "projects/vessel/sensors/wind/analysis/up/masthead.py",
        TIP.with_suffix(".step"),
        prototype.INDEX,
        prototype.RIGS,
        prototype.MESH,
        *extra,
        *[
            Path(x.__file__)
            for x in (keel, solar, twin, immersion, joints, fairing, righting)
        ],
        Path(__file__).resolve(),
        *sorted(CAD.glob("*/comparison.json")),
        *sorted(CAD.glob("K1/*.step")),
        *sorted(CAD.glob("F1/*.step")),
        *(ROOT / s for s in SOURCES.values()),
        ROOT / "projects/vessel/sensors/ais/analysis/baseband.py",
        *sorted(Path(__file__).parent.glob("sensor_replay.*")),
        *[
            f
            for project in ("ais", "wind")
            for f in (ROOT / "projects" / project / "firmware").glob("*")
            if f.suffix in (".c", ".h", ".py")
        ],
        *(
            ROOT / "projects/vessel/sensors/wind/analysis/down" / f
            for f in ("waveform.py", "firmware_inputs.py")
        ),
    )


def summarize(m, arms, trial, group):
    """Collect per-leg outcomes and withheld jobs."""
    summary = []
    credit = {flag: lab_decision(m, {"valid": flag}) for flag in (True, False)}
    for leg, rows in arms:
        for row in rows:
            j = row["job"]
            met = row["metrics"]
            e = met["integrated"]
            summary.append(
                dict(
                    leg=leg,
                    case=j["scenario"]["name"],
                    seed=j["seed"],
                    terminal=met["terminal"],
                    fault=met["fault"],
                    usedWh=met["used_wh"],
                    clearanceM=met["min_clearance_m"],
                    reports=e["reports"],
                    valid=e["valid"],
                    gaps=met["attempts"] - e["valid"],
                    credit=sum(credit[r["valid"]] for r in e["journal"]),
                    waterKg=met["ingress"]["water_kg"],
                    reserveWh=met["reserve_margin_wh"],
                )
            )
    if not trial:
        for phase in ("out", "home"):
            f = group / (phase + "-decisions.json")
            if f.exists():
                summary.extend(
                    dict(
                        leg=phase,
                        case=x["course"],
                        seed=x["seed"],
                        terminal="withheld",
                    )
                    for x in json.loads(f.read_text())
                    if not x["permitted"]
                )

    return summary


def main():
    """Write an auditable set of native jobs, decisions, results and source hashes."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    cli.add_argument("--seed", type=int, default=6521)
    cli.add_argument("--count", type=int, default=1)
    cli.add_argument("--workers", type=int, default=4)
    cli.add_argument("--trace", action="store_true")
    cli.add_argument("--firmware", action="store_true")
    cli.add_argument(
        "--studio",
        action="store_true",
        help="Also build an offline, statistical single-leg lab per fit",
    )
    cli.add_argument(
        "--trial",
        action="store_true",
        help="Failure injection only, no mission authorization",
    )
    a = cli.parse_args()
    if (
        not 1 <= a.workers <= 32
        or not 1 <= a.count <= 10000
        or not 0 <= a.seed <= 2**32 - a.count - 2000
        or len(set(a.cases)) != len(a.cases)
    ):
        cli.error("Invalid worker, seed range or repeated case")
    run(
        a.output,
        a.cases,
        range(a.seed, a.seed + a.count),
        trace=a.trace,
        replay=a.firmware,
        trial=a.trial,
        workers=a.workers,
        browser=a.studio,
    )


if __name__ == "__main__":
    main()
