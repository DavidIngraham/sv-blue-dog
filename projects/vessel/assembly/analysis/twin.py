"""Reconcile the H1 lab with the native SC-01 design and run virtual ingress probes."""

import json
import hashlib
from tools.boat_analysis import sailing_loop as loop, science
from . import righting

ROOT = "BlueDogScience::"
DIMS = (
    "physical",
    "functional",
    "power",
    "interfaces",
    "dynamics",
    "failure",
    "observability",
)
# Direct representations only. Never propagate parent's coverage to its children.
# I implemented, A approximation, S separate study, M missing, - inapplicable.
RATINGS = {
    "hull": ("IA-IAAI", "Strip loads and rigid motion. No local shell damage."),
    "compartments": (
        "AA-AAII",
        "Two equivalent spaces. Independent hydrostatic comparison.",
    ),
    "monitor": (
        "AAAIIAI",
        "Local contact. Power attributed inside the control allowance.",
    ),
    "ingress": (
        "-A-AIAI",
        "Request and journal only. Delivery is a link availability proxy.",
    ),
    "controller": ("AIAIAAI", "Host controller. Journal and reboot are virtual."),
    "wing": ("AIAIIAI", "Crescent and paired drive model. No structural failure."),
    "helm": ("AIAIIMI", "Loaded rudder drive. No independent helm jam injection."),
    "navigation": ("AIAIIAI", "Synthetic MEMS and GNSS with receiver timing."),
    "wind": ("AAAIAAI", "Synthetic apparent wind. No transducer dynamics."),
    "battery": ("AAIAAAI", "Pack energy only. No cell chemistry or thermal state."),
}
SPECIAL = {
    "deckSolar": (
        "SSSMMMM",
        "Separate deck fit and shading study. No deck generation credit in H1.",
    ),
    "core.pd1.solarCharger.protectedPack": (
        "AAIAAAI",
        "Reference to the trial pack. No second battery or independent charge path.",
    ),
    "chassis.pumpSpace": (
        "S------",
        "Reserved fit only. Pump unfitted, discharge closed.",
    ),
    "chassis.sump": ("AA-AAMI", "Equivalent contact location. No pickup or pump."),
    "compartments.mainBay": ("AA-AAII", "Main volume and heel-dependent level."),
    "compartments.steering": ("AA-AAII", "Optional barrier breach."),
    "compartments.ballastCell": (
        "SA-ASMS",
        "Sealed in motion. Failed closure in righting study.",
    ),
    "rotatingMast.ais": (
        "AAMAMMM",
        "Traffic proxy cannot establish N1 radio performance.",
    ),
    "instrument": (
        "AAMMMMM",
        "Payload allowance and opportunity gates only. No scientific credit.",
    ),
    "propulsionInterface": (
        "S------",
        "No powered assist in this sailing configuration.",
    ),
    "chassis.auxiliaryDriveMount": ("S------", "Reserved option only."),
    "core": (
        "AAMAMMM",
        "Controller represented separately. No integrated enclosure model.",
    ),
    "core.pd1": (
        "AAMMMMM",
        "Aggregate bus only. No branch isolation or overcurrent dynamics.",
    ),
    "core.pd1.ps1": (
        "AAMMMMM",
        "Reserve guard cannot stand in for the power supervisor.",
    ),
    "core.pd1.ps1.source": (
        "AAIAAAI",
        "Reference to the same trial pack. No second battery.",
    ),
    "rotatingMast": ("AAMAMMM", "Aggregate loading only. No coupler dynamics."),
    "rotatingMast.gateway": (
        "AAMMMMM",
        "Link loss experiment does not execute the gateway.",
    ),
    "rotatingMast.gateway.cellular": (
        "MSMSMSS",
        "Separate shore replay tests service interruptions. No measured LTE-M radio or power.",
    ),
    "rotatingMast.gateway.localRadio": (
        "MSMSMSS",
        "Separate local LoRa queue and framing trial. No fitted hardware or airtime evidence.",
    ),
    "instrument.controller": (
        "AMAMMMM",
        "No live payload service or product acceptance model.",
    ),
    "instrument.wettedAssembly": (
        "AMAMMMM",
        "Mass and energy allowances only. No measurement response.",
    ),
    "chassis.rudderBarrier": (
        "AA-AAII",
        "Equivalent steering transfer opening. No fracture mechanics.",
    ),
}
# Reviewed occurrence lists leave new model additions explicitly unassessed.
for branch in (
    "solarCharger",
    "solarCharger.branchProtection",
    "solarCharger.tracker",
    "solarCharger.chargeStage",
    "bank",
    "alwaysOnU1",
    "buck5V",
    "hostGate",
    "mastGate",
    "navBuckAndGate",
    "axisFeed",
    "driveLatch",
    "stopJ50",
    "escGateAndStop",
    "isolatedLab",
):
    SPECIAL["core.pd1." + branch] = (
        "MMMMMMM",
        "H1 does not resolve this PD1 circuit. Bus totals cannot verify switching or protection.",
    )
for drive in ("wingDrive", "rudderDrive"):
    for component in (
        "s1",
        "s1.localBuck",
        "s1.localLatch",
        "s1.bridge",
        "s1.localBrake",
    ):
        SPECIAL[drive + "." + component] = (
            "MMMMMMM",
            "The actuator model has no separate S1 electrical implementation or fault state.",
        )

for group, paths in (
    (
        "chassis",
        "portRail starboardRail transverseFrames aftBarrier bowBarrier keelBox keelBox.permanentCap keelBox.seamBackers keelBox.perimeterTabbing batteryCradle mastTube stockTube serviceHatch sensorBay",
    ),
    (
        "labCarrier",
        "seat boltedRetainer fairing fairing.closedCup fairing.perimeterFrame fairing.floorTies fairing.hardPoints fairing.sealedHeader fairing.witnessBlank dryConnectorBay sealedFeedthrough",
    ),
    ("instrument", "foot conformalFace sealedShoe"),
    ("compartments", "forepeak afterpeak labTrunk"),
):
    for part in paths.split():
        SPECIAL[group + "." + part] = (
            "SM-MMMM",
            "Separate geometry or fit study. No independent failure state in H1.",
        )
for group in ("chassis", "labCarrier"):
    SPECIAL[group] = (
        "SA-MMMM",
        "Geometry and aggregate installed loading. No structural dynamics.",
    )
for assembly in ("core", "wingDrive", "rudderDrive", "navigation"):
    for child in ("sealedCase", "mountingFeet", "connectorPanel"):
        SPECIAL[assembly + "." + child] = (
            "MM-MMMM",
            "No individual pod seal, joint or connector representation.",
        )


def endpoints(e):
    """Read connector chains and dependency ends from the upstream semantic model."""
    chains = [x.specializations for x in e.children() if x.kind == "connectorEnd"]
    if chains and all(chains):
        return [x[-1].declared for x in chains]
    return [
        v.qualified_name or v.id
        for prop in ("source", "target")
        for v in e.property(prop).values
    ]


def validate_contract(fields, implementation):
    """Check ordered SysML channel/unit pairs against typed Rust declarations."""
    names = fields["signals"].split()
    expected = dict(zip(names, fields["units"].split(), strict=True))
    if (
        not names
        or len(expected) != len(names)
        or expected != implementation["signals"]
    ):
        raise ValueError(f"Signal or unit mismatch for {fields['key']}")


def inventory(model, registry):
    """Return installed occurrences, function allocations and verification objectives."""
    implementations = {x["key"]: x for x in registry}
    if len(implementations) != len(registry):
        raise ValueError("Duplicate implementation")
    parts = []
    interfaces = []
    functions = []
    used = set()

    def binding(e):
        annotations = [
            facts
            for meta in e.annotating_metadata()
            if (facts := meta.facts()).type
            and facts.type.resolved_id == ROOT + "SimulationBinding"
        ]
        if not annotations:
            return None
        (annotation,) = annotations
        fields = {a.name: a.value for a in annotation.attributes}
        key = fields["key"]
        if key not in implementations or key not in RATINGS:
            raise ValueError(f"Unknown implementation {key}")
        validate_contract(fields, implementations[key])
        implementations[key]["subject"] = e.id
        used.add(key)
        return key

    def connection(e):
        ends = endpoints(e)
        status = {
            "chartInput": "Approximate",
            "stageInput": "Approximate",
            "routeCheck": "Approximate",
            "traverseGuard": "Approximate",
            "waterAlarm": "Approximate",
            "monitoredSpace": "Approximate",
            "observation": "Missing",
            "service": "Missing",
            "supervisor": "Missing",
        }.get(e.name, "Unassessed")
        interfaces.append(
            dict(id=e.id, name=e.name or e.kind, kind=e.kind, ends=ends, status=status)
        )

    def walk(e, path, parents):
        if e.id in parents:
            raise ValueError("Recursive part needs a finite scope")
        for x in e.connections(inherited=True):
            connection(x)
        for part in e.parts(inherited=True):
            name = path + part.name
            key = binding(part)
            code, note = (
                RATINGS[key]
                if key
                else SPECIAL.get(
                    name,
                    (
                        "???????",
                        "No direct binding. Review physical allocation and applicability.",
                    ),
                )
            )
            parts.append(
                dict(
                    path=name,
                    id=part.id,
                    key=key,
                    dimensions=dict(zip(DIMS, code, strict=True)),
                    note=note,
                )
            )
            walk(part, name + ".", parents | {e.id})

    walk(model.get(ROOT + "vessel"), "", set())
    package = model.get("BlueDogScience")
    allocations = []
    for e in package.children():
        if e.kind == "dependency":
            connection(e)
        if e.kind == "allocationUsage":
            allocations.append(dict(id=e.id, ends=endpoints(e)))
        if e.kind == "actionUsage":
            key = binding(e)
            for a in e.members("actionUsage", inherited=True):
                name = e.name + "." + a.name
                functions.append(
                    dict(
                        path=name,
                        id=a.id,
                        key=key if a.name != "arrangeRecovery" else None,
                        owners=[],
                    )
                )
    for f in functions:
        f["owners"] = [
            x["ends"][-1]
            for x in allocations
            if x["ends"] and x["ends"][0] == f["path"]
        ]
    if used != set(implementations):
        raise ValueError(f"Orphan implementations {set(implementations) - used}")

    def query(name):
        return model.run_document_query("BlueDogScienceRequirements::" + name)

    statements = {r.element.id: [c[0] for c in r.cells] for r in query("Register")}
    checks = {r.element.id: [c[0] for c in r.cells] for r in query("Procedures")}
    requirements = []
    for r in query("Coverage"):
        identity, procedures, owners = r.cells
        symbol = model.get(identity[0])
        code, text = statements[
            next(t.target_id for t in symbol.specializations if t.kind == "typing")
        ]
        if not procedures or not owners:
            raise ValueError(f"Incomplete trace {code}")
        probes = [
            k
            for v in procedures
            for meta in model.get(v.id).annotating_metadata()
            if meta.facts().type
            and meta.facts().type.resolved_id == ROOT + "VirtualProbes"
            for a in meta.facts().attributes
            if a.name == "cases"
            for k in a.value.split()
        ]
        requirements.append(
            dict(
                probes=probes,
                id=identity[0],
                code=code,
                text=text,
                owners=[x.id for x in owners],
                checks=[
                    dict(id=x.id, code=checks[x.id][0], text=checks[x.id][1])
                    for x in procedures
                ],
            )
        )
    return dict(
        parts=parts,
        functions=functions,
        allocations=allocations,
        interfaces=interfaces,
        requirements=requirements,
        bindings=implementations,
    )


def scenarios(model, data, config):
    """Derive equivalent capacities from the same H1 mesh as the independent righting screen."""
    if any(
        model.eval(ROOT + "vessel.chassis.pumpSpace." + key)
        for key in ("fitted", "dischargeOpen")
    ):
        raise ValueError("C1 pump assumption changed")

    def value(key):
        return model.eval(ROOT + "ingressTrial." + key)

    if value("watchW") > model.eval("BlueDogScienceBudget::inputs.controlW"):
        raise ValueError("Watch exceeds control allocation")
    mesh = righting.surfaces(data, 4)
    vol = {k: float(righting.Body(v).volume) for k, v in mesh.items()}
    main = vol["intact"] - vol["keel"] - vol["stern"] - vol["bow"]
    steering = vol["stern"] - vol["peak"]
    deck, base = config["deck"], -config["depth"]
    c = data["chassis"]

    def bay(x, y, v):
        return dict(
            center_x=(x + y) / 2,
            length=y - x,
            width=v / (y - x) / (deck - base),
            floor=base,
            roof=deck,
        )

    period = config["samplePeriodS"] * 1000
    trial = dict(
        main=bay(c["sternX"], c["bowX"], main),
        steering=bay(c["endX"], c["sternX"], steering),
        opening_mm2=value("openingMm2"),
        transfer_mm2=0,
        discharge=value("discharge"),
        opening_m=[value("detectorX"), 0, base],
        detector_m=[value("detectorX"), value("detectorY"), base],
        threshold_m=value("thresholdM"),
        release_m=value("releaseM"),
        confirmation_ms=value("confirmationMs"),
        watch_w=value("watchW"),
        onset_ms=period * value("onsetSlot"),
        detector="Normal",
        link_lost=False,
        unpowered=False,
        cycle_ms=None,
        restart_ms=None,
        initial_m3=0,
    )
    lost = vol["intact"] - main

    def reserve(v):
        return float(v * config["rho"] - config["mass"])

    passive = dict(
        unpowered=True, initial_m3=main * (-base) / (deck - base), onset_ms=0
    )
    cases = {
        "Dry": {},
        "Leak": {},
        "Disconnected": dict(detector="Disconnected"),
        "Link": dict(link_lost=True),
        "Restart": dict(
            cycle_ms=value("interruptSlot") * period,
            restart_ms=value("interruptSlot") * period + value("cycleMs"),
        ),
        "StuckDry": dict(detector="StuckDry"),
        "StuckWet": dict(detector="StuckWet", opening_mm2=0),
        "Passive": passive,
        "Barrier": passive | dict(transfer_mm2=value("transferMm2")),
    }
    cases["Dry"]["opening_mm2"] = 0
    return (
        {k: trial | v for k, v in cases.items()},
        dict(main=reserve(lost), barrier=reserve(lost - steering)),
        value("durationS"),
    )


def reconcile(catalog, frame):
    """Fail on stale telemetry, absent code, or incompatible signal types."""
    for b in catalog["bindings"].values():
        if not any((folder / b["source"]).is_file() for folder in (loop.CRATE / "src", loop.ROOT / "libraries/autonomy/src")):
            raise ValueError(b["source"])
        for path, unit in b["signals"].items():
            v = frame
            for k in path.split("."):
                v = v[int(k)] if isinstance(v, list) else v[k]
            if (
                unit == "bool"
                and type(v) is not bool
                or unit == "enum"
                and not isinstance(v, str)
                or unit not in ("bool", "enum")
                and type(v) not in (int, float)
            ):
                raise ValueError(f"Incompatible signal {path} ({unit})")


def build(data, batch, presets, out):
    """Execute controlled virtual probes and preserve inputs, terminal outcomes and provenance."""
    model = science.science_model()
    exe = loop.build()
    catalog = inventory(model, json.loads(loop.invoke(exe, "bindings")))
    cases, margins, duration = scenarios(model, data, batch["config"])
    scenario = presets["straight"] | dict(
        seconds=duration,
        hs=0,
        current=[0, 0, 0],
        wind=[0, 0, 0],
        gust=0,
        launch_speed=0,
        jonswap=presets["straight"]["jonswap"] | dict(swell=None),
    )
    speed = model.eval(ROOT + "ingressTrial.launchMps")
    profiles = {
        name: scenario | dict(launch_speed=0 if p["unpowered"] else speed)
        for name, p in cases.items()
    }
    base = batch["jobs"][0]
    if sorted(k for r in catalog["requirements"] for k in r["probes"]) != sorted(cases):
        raise ValueError("Virtual probes and SC-01 verification metadata differ")
    spec = batch | dict(
        workers=2,
        jobs=[
            base | dict(scenario=profiles[k], ingress=p, trace=k == "Leak")
            for k, p in cases.items()
        ],
    )
    loop.write(out / "ingress-jobs.json", spec)
    rows = loop.execute(exe, spec)
    results = {}
    for k, row in zip(cases, rows, strict=True):
        m = row["metrics"]
        if k == "Leak":
            frames = row["trace"]["frames"]
            reconcile(catalog, frames[-1])
        results[k] = m | dict(observations=assess(k, m, margins, duration))
        print(
            k,
            m["terminal"],
            m["fault"],
            m["ingress"]["confirmed_ms"],
            m["ingress"]["requested_ms"],
            round(m["ingress"]["water_kg"], 3),
            flush=True,
        )
    loop.write(out / "ingress-results.json", results)
    return catalog | dict(
        candidate=data["fingerprint"],
        seed=base["seed"],
        input_hash=hashlib.sha256((out / "ingress-jobs.json").read_bytes()).hexdigest(),
        results_hash=hashlib.sha256(
            (out / "ingress-results.json").read_bytes()
        ).hexdigest(),
        cases=cases,
        margins=margins,
        profiles=profiles,
        results=results,
        runner=hashlib.sha256((loop.CRATE / exe).read_bytes()).hexdigest(),
    )


def assess(name, m, margins, duration):
    """Report bounded probe observations, never a physical verification verdict."""
    x = m["ingress"]
    checks = {"Reached horizon": m["time_ms"] == duration * 1000}
    if name in {"Passive", "Barrier"}:
        barrier = name == "Barrier"
        return checks | {
            "No power or alarm": m["used_wh"] == 0
            and not m["retrieval_requests"]
            and not x["powered"],
            "Transfer matches barrier": (x["steering_m3"] > 0) == barrier,
            "Positive end freeboard": x["freeboard_m"] > 0,
            "Positive fully flooded capacity": margins["barrier" if barrier else "main"]
            > 0,
        }
    if name == "Dry":
        return checks | {
            "Dry control sampled": m["eligible"] > 0
            and x["water_kg"] == 0
            and m["retrieval_requests"] == 0
        }
    loss = name == "Disconnected"
    event = x["detector_loss_ms"] if loss else x["confirmed_ms"]
    return checks | {
        "Water present": x["water_kg"] > 0,
        "Active before alarm": event is not None
        and any(t < event for t in m["samples_ms"]),
        "Detector loss distinguished" if loss else "Water confirmed": (
            x["confirmed_ms"] is None and m["fault"] == "Detector"
        )
        if loss
        else x["confirmed_ms"] is not None and m["fault"] == "Ingress",
        "Request on same grant": event is not None
        and x["requested_ms"] == event
        and m["retrieval_requests"] == 1,
        "Gap retained": event is not None
        and x["gap_ms"] == event
        and x["missed_slots"] > 0
        and not x["post_gap_samples"]
        and all(t < event for t in m["samples_ms"]),
        "Delivery matches link": event is not None
        and (
            x["delivered_ms"] is None if name == "Link" else x["delivered_ms"] == event
        ),
        "Restart matches trial": x["restarted"] == (name == "Restart"),
    }
