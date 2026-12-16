"""Pair native sailing jobs and submit their measurements to OpenSysML.

The controller is the standard Rust production source in both arms. This
adapter owns study scheduling and evidence integrity. The candidate, operating
allowances, engineering criteria and verification verdicts belong to SysML.
"""

import argparse
import hashlib
import math
from datetime import datetime, timezone
from pathlib import Path

from sysml_python import execution_session

from reviews.sailing_loop import avoidance_challenge as traffic

from . import sailing_loop as loop
from .evidence.records import source_hashes, validate
from .model.install import REVISION
from .model.runtime import (
    ROOT,
    analysis_values,
    load_model,
    numerical_value,
    scalar_outputs,
)
from .optimization import installation, rig, section, wing

CANDIDATE = "BlueDogWingFeedback::Candidate"
ASSESSMENT = "BlueDogWingFeedback::Assessment"
SCREEN = "BlueDogActuatorEnergy::Screen"
BLOCKS = ("ordinary", "traffic", "fault")
TERMINALS = {
    "collision",
    "shore",
    "outside_model",
    "empty",
    "finish",
    "false_finish",
    "await_team",
    "timeout",
    "no_start",
}
ARTIFACTS = (
    "batch.json",
    "index.json",
    "results.json",
    "assessment.json",
    "records.sysml",
)


def _inputs():
    """Resolve the candidate against both signed polar brackets and mass roll-up."""
    candidate = analysis_values(CANDIDATE)
    config = loop.configuration()
    gate = installation.require_installation(
        "NR01", allocation_study=True, parameters=analysis_values(rig.TRIAL)
    )
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = parser.parse_args(["beat", "--step-ms", str(candidate["stepMs"])])
    args.solar = candidate["solar"]
    power = loop.power_budget(args)
    selection = traffic.read(loop.UPWIND_WING)
    if (
        candidate["identity"] != config["identity"]
        or candidate["trial"] != selection["id"]
        or candidate["panelHash"] != selection["panelHash"]
        or candidate["powerSource"] != loop.POWER
        or (candidate["reference"], candidate["policy"]) != ("predictive", "economy")
        or not 0 < candidate["rate"] <= config["sailRate"]
        or candidate["controlMs"] != config["controlMs"]
    ):
        raise ValueError("Mismatched wing candidate, controller or power source")
    profiles = []
    for stress in (False, True):
        # selected() checks the archived signature, source hashes, live geometry
        # and search grid. Only the experimental loaded rate overrides the archive.
        selected = wing.selected(loop.UPWIND_WING, config, stress)
        layout, profile = selected["rig"], selected["section"]
        inst = profile["installation"]
        if profile["stress"] != stress:
            raise ValueError("Aerodynamic bracket does not match the selected wing")
        for source, names in (
            (power, ("driverW", "noLoadW", "transmission")),
            (layout, ("mast", "keelX", "arm", "pivot")),
            (profile, ("scale", "thickness")),
            (
                inst,
                (
                    "pivot",
                    "neutralRad",
                    "shaftY",
                    "shift",
                    "friction",
                    "edgeRadius",
                    "glass",
                    "mass",
                    "rating",
                ),
            ),
        ):
            for name in names:
                _check(name, candidate[name], source[name])
        _check("torqueNm", candidate["rating"], layout["torqueNm"])
        _check("cgX", candidate["cg"][0], layout["cgX"])
        for expected, actual in zip(candidate["cg"], inst["cg"], strict=True):
            _check("cg", expected, actual)
        profiles.append(
            profile | dict(installation=inst | dict(rate=candidate["rate"]))
        )
    binding = dict(
        candidate=candidate,
        installation=gate,
        selection=selection["signature"],
        screen=analysis_values(SCREEN),
    )
    return binding, config, args, power, layout, profiles


def _check(name, expected, actual):
    # Permit float conversion of SI literals only, not design tolerances.
    if not math.isclose(expected, actual, rel_tol=0, abs_tol=1e-10):
        raise ValueError(f"Candidate {name} differs from the signed installation")


def _cases(config, args, layout, profiles):
    """Reuse held-out route shapes, contact variants and both mirrored headings.

    The independent campaign seeds replace the template seed below. The traffic
    block adds swell and reduced visibility with ordinary transport latency.
    Faults start during a reach so unsuccessful turns cannot censor the injection.
    """
    water = loop.spectrum()
    for job in section.trials(args, config, water, layout, {"wing": profiles}):
        s = job["scenario"]
        if s["fault"] != "None":
            continue
        name = s["name"]
        yield "ordinary", name, job
        if name == "straight":
            for fault in ("Stuck", "Dropout", "ScanLoss", "Combined"):
                yield "fault", fault, job | dict(scenario=s | dict(fault=fault))
        if name in ("beat", "crossing"):
            scene = s | dict(visibility=0.65, jonswap=loop.sea_state(water, True))
            if name == "beat":
                sign = 1 if s["heading"] >= 0 else -1
                actor = {
                    "class": "Boat",
                    "radius": 1.4,
                    "start": [8.0, 24.0 * sign, 0.0],
                    "velocity": [0.0, -sign, 0.0],
                }
                yield (
                    "traffic",
                    "intercept",
                    job | dict(scenario=scene | dict(actor=actor)),
                )
            else:
                yield "traffic", "crossing", job | dict(scenario=scene)
                for label, override in traffic.variants(job | dict(scenario=scene), s):
                    if label in ("head_on", "overtaken", "drifting_debris"):
                        yield "traffic", label, job | dict(scenario=scene | override)


def _schedule(settings):
    """Construct matched jobs in reference/candidate order with an explicit index."""
    seed, count, workers = (settings[k] for k in ("seed", "count", "workers"))
    if (
        not 1 <= count <= 1000
        or not 1 <= workers <= 32
        or not 0 <= seed <= 2**53 - 3 * count
    ):
        raise ValueError(
            "Expected 1..1000 seeds, 1..32 workers and exact browser seed integers"
        )
    binding, config, args, power, layout, profiles = _inputs()
    c = binding["candidate"]
    templates = list(_cases(config, args, layout, profiles))
    jobs, index = [], []
    for i in range(count):
        for block, label, template in templates:
            draw = seed + 3 * i + BLOCKS.index(block)
            # Hold the original V1 observation suite fixed when comparing
            # actuator policies. The MEMS study changes navigation separately.
            base = template | dict(seed=draw, power=power, navigation="legacy")
            index.append(
                dict(
                    block=block,
                    case=label,
                    seed=draw,
                    reference=len(jobs),
                    candidate=len(jobs) + 1,
                )
            )
            jobs.extend(base | dict(policy=c[role]) for role in ("reference", "policy"))
    return binding, dict(schema=1, config=config, jobs=jobs, workers=workers), index


def _measure(rows, base, pairs):
    """Aggregate electrical work and spatial/temporal mission observations.

    The mean gap uses the planned time horizon including the tail after arrival.
    The airfoil support fraction is descriptive, including maneuver samples.
    """
    summary = traffic.score(range(len(rows)), rows, base)
    metrics = [r["metrics"] for r in rows]
    summary["newHazards"] = [pairs[i]["candidate"] for i in summary["newHazards"]]
    summary["lostCellIDs"] = {
        str(pair["candidate"]): sorted(lost)
        for pair, m, r in zip(pairs, metrics, base, strict=True)
        if (lost := set(r["metrics"]["eligible_cells"]) - set(m["eligible_cells"]))
    }
    upwind = [r["metrics"] for r in rows if r["job"]["scenario"]["name"] == "beat"]
    return summary | dict(
        elapsedS=sum(m["time_ms"] for m in metrics) / 1000,
        wingWh=math.fsum(m["power"]["wh"]["wing"] for m in metrics),
        rudderWh=math.fsum(m["power"]["wh"]["rudder"] for m in metrics),
        wingMovingS=math.fsum(m["power"]["wing_moving_s"] for m in metrics),
        peakTorqueNm=max(m["helm"]["peak_mast_nm"] for m in metrics),
        torqueViolations=sum(m["helm"]["over_torque"] > 0 for m in metrics),
        upwindAttempts=len(upwind),
        upwindFinishes=sum(m["terminal"] == "finish" for m in upwind),
        upwindElapsedS=sum(m["time_ms"] for m in upwind) / 1000,
        upwindWingWh=math.fsum(m["power"]["wh"]["wing"] for m in upwind),
        upwindRudderWh=math.fsum(m["power"]["wh"]["rudder"] for m in upwind),
        polarSupportedTicks=sum(m["section"]["supported"] for m in metrics),
        polarTicks=sum(m["section"]["ticks"] for m in metrics),
    )


def _assess(model, block, candidate_id, index, rows, records, prior_record=None):
    """Submit counts and raw energy sums. Retain the native verification result."""
    pairs = [pair for pair in index if pair["block"] == block]
    ref = [rows[pair["reference"]] for pair in pairs]
    subject = [rows[pair["candidate"]] for pair in pairs]
    a = _measure(ref, ref, pairs)
    b = _measure(subject, ref, pairs)
    stuck = [r["metrics"] for r in subject if r["job"]["scenario"]["fault"] == "Stuck"]
    lost = [
        r["metrics"]
        for r in subject
        if r["job"]["scenario"]["fault"] in ("Dropout", "ScanLoss", "Combined")
    ]
    # A retrieval already in progress when the fault is injected cannot
    # demonstrate fault response. Keep the case, mark the block incomplete.
    exposed = all(
        r["metrics"]["time_ms"] > 1000 * r["job"]["scenario"]["onset"]
        and (
            r["metrics"]["request_ms"] is None
            or r["metrics"]["request_ms"] >= 1000 * r["job"]["scenario"]["onset"]
        )
        for r in (*ref, *subject)
        if r["job"]["scenario"]["fault"] != "None"
    )
    inputs = dict(
        candidateId=candidate_id,
        block=block,
        complete=exposed,
        supported=all("outside_model" not in m["terminal"] for m in (a, b)),
        attempts=b["n"],
        upwindAttempts=b["upwindAttempts"],
        upwindFinishes=b["upwindFinishes"],
        upwindElapsedS=b["upwindElapsedS"],
        upwindWingWh=b["upwindWingWh"],
        upwindRudderWh=b["upwindRudderWh"],
        lostLocations=b["lostCells"],
        newHazards=len(b["newHazards"]),
        retrievalExpected=len(lost),
        retrievalPreserved=sum(m["retrieval_requests"] for m in lost),
        stuckAttempts=len(stuck),
        stuckWithoutRetrieval=sum(not m["retrieval_requests"] for m in stuck),
        torqueViolations=b["torqueViolations"],
        elapsedS=b["elapsedS"],
        wingWh=b["wingWh"],
        rudderWh=b["rudderWh"],
        referenceS=a["elapsedS"],
        referenceWingWh=a["wingWh"],
        referenceRudderWh=a["rudderWh"],
    )
    if prior_record is None:
        recording = model.record_run(
            ASSESSMENT, named_arguments=inputs, into="BlueDogWing" + block.title()
        )
        run = recording.run
        if (
            run is None
            or recording.skipped
            or len(recording.records) != 1
            or not recording.source
        ):
            raise ValueError(f"Missing native record for {block}: {recording.reasons}")
        records.append(recording.source)
        record = recording.records[0]
    else:
        # Retain the original OpenSysML runAt timestamp. Evaluate the same
        # case again without creating a second record claiming a fresh trial.
        run = model.run_analysis(ASSESSMENT, named_arguments=inputs)
        record = prior_record
    outputs = scalar_outputs(model, ASSESSMENT, run.outputs)
    main = [v for v in run.verifications if not v.subcase]
    if len(main) != 1 or main[0].kind == "error":
        raise ValueError(f"Missing or erroneous OpenSysML verdict for {block}: {run}")
    return dict(
        inputs=inputs,
        outputs=numerical_value(
            {k: getattr(v, "literal_id", v) for k, v in outputs.items()}
        ),
        verdict=main[0].kind,
        record=record,
        detail=main[0].detail,
        case=main[0].case_id,
        objectives=[v.explain() for v in run.verdicts],
        diagnostics=[
            dict(severity=d.severity, code=d.code, message=d.message)
            for d in run.diagnostics
        ],
        reference=a,
        candidate=b,
    )


def _sources():
    """Include every current model file as well as all selected installation inputs."""
    selection = traffic.read(loop.UPWIND_WING)
    return source_hashes(
        [
            *selection["sources"],
            loop.UPWIND_WING,
            Path(__file__),
            Path(__file__).with_name("cli.py"),
            Path(loop.__file__),
            Path(traffic.__file__),
            Path(installation.__file__),
            Path(section.__file__),
            Path(wing.__file__),
            *sorted((loop.CRATE / "src").rglob("*.rs")),
            loop.CRATE / "Cargo.toml",
            loop.CRATE / "Cargo.lock",
            loop.CRATE / ".cargo/config.toml",
        ]
    )


def _check_rows(rows, batch):
    """Reject missing, reordered and malformed records before any block assessment."""
    jobs = batch["jobs"]
    c = batch["config"]
    if len(rows) != len(jobs):
        raise ValueError("Incomplete sailing results")
    for i, (row, job) in enumerate(zip(rows, jobs, strict=True)):
        m = row["metrics"]
        elapsed = m["time_ms"]
        if (
            row["job"] != job
            or m["terminal"] not in TERMINALS
            or type(elapsed) is not int
            or not 0 < elapsed <= job["scenario"]["seconds"] * 1000
            or elapsed % job["step_ms"]
        ):
            raise ValueError(f"Missing terminal data or mismatched sailing job {i}")
        stamps = m["samples_ms"]
        cells = m["eligible_cells"]
        ticks = 1 + elapsed // c["controlMs"]
        helm = m["helm"]
        if (
            m["cells"] != len(cells)
            or cells != sorted(set(cells))
            or any(not 0 <= k < m["total_cells"] for k in cells)
            or not m["cells"] <= m["eligible"] == len(stamps) <= m["attempts"]
            or stamps != sorted(set(stamps))
            or any(
                not 0 <= t <= elapsed or t % (1000 * c["samplePeriodS"]) for t in stamps
            )
            or m["section"]["ticks"] != ticks
            or row["host"]["ticks"] != ticks
            or not 0 <= m["section"]["supported"] <= ticks
            or not 0 <= helm["over_torque"] <= ticks
            or bool(helm["over_torque"])
            != (helm["peak_mast_nm"] > job["rig"]["torqueNm"])
            or not 0 <= m["power"]["wing_moving_s"] <= elapsed / 1000 + 1e-8
            or m["collision"] != (m["terminal"] == "collision")
            or m["retrieval_requests"] != int(m["request_ms"] is not None)
            or (m["request_ms"] is not None and not 0 <= m["request_ms"] <= elapsed)
            or any(
                type(m[name]) is not bool
                for name in ("near", "collision", "entered_exclusion")
            )
            or m["retrieval_requests"] not in (0, 1)
            or any(
                type(value) not in (int, float) or not math.isfinite(value) or value < 0
                for value in (
                    m["power"]["wh"]["wing"],
                    m["power"]["wh"]["rudder"],
                    helm["peak_mast_nm"],
                )
            )
        ):
            raise ValueError(f"Invalid measurements for job {i}")


def _manifest(folder):
    """Read only the known file set. Reassessment never follows an artifact path from JSON."""
    manifest = traffic.read(folder / "manifest.json")
    artifacts = manifest["artifacts"]
    if (
        manifest["runtime"] != REVISION
        or set(artifacts) != set(ARTIFACTS)
        or any(not isinstance(v, str) or len(v) != 64 for v in artifacts.values())
    ):
        raise ValueError("Runtime revision or evidence set differs")
    if (
        traffic.sha(folder / "records.sysml") != artifacts["records.sysml"]
        or manifest["recordsHash"] != artifacts["records.sysml"]
    ):
        raise ValueError("Changed OpenSysML records")
    return manifest, {
        name: traffic.read(folder / name, artifacts[name])
        for name in ARTIFACTS
        if name.endswith(".json")
    }


def _fresh(out, batch, index):
    """Preserve scheduled inputs even if simulation or assessment is interrupted."""
    binary = loop.build()
    path = (loop.CRATE / binary).resolve()
    build = dict(
        compiler=loop.invoke("rustc", "-Vv").decode(),
        flags="cargo build --release --locked --bin river",
        sha256=traffic.sha(path),
    )
    out.mkdir(exist_ok=False, parents=True)
    loop.write(out / "batch.json", batch)
    loop.write(out / "index.json", index)
    rows = loop.execute(binary, batch)
    if traffic.sha(path) != build["sha256"]:
        raise ValueError("Sailing executable changed during the run")
    loop.write(out / "results.json", rows)
    return rows, build


@execution_session()
def run(args):
    """Execute or reassess a validation study in a fresh directory.

    Reassessment uses saved Rust observations, re-resolves the complete
    ordered study, then reevaluates native criteria without rebuilding Rust.
    Corrupted evidence raises ValueError. An engineering failure remains a
    successful computation with an explicit native fail verdict.
    """
    try:
        return _run(args)
    except (KeyError, TypeError, FileNotFoundError) as error:
        raise ValueError(f"Invalid or missing wing feedback input: {error}") from error


def _run(args):
    out = (
        Path(args.output)
        if args.output
        else loop.WORK
        / "wing-feedback"
        / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    )
    if out.resolve().is_relative_to((ROOT / "models").resolve()):
        raise ValueError("Store wing feedback separately from the model")
    sources = _sources()
    model = load_model()
    previous = None
    if args.reassess:
        if any(v is not None for v in (args.seed, args.count, args.workers)):
            raise ValueError("Reassessment preserves recorded scheduling and seeds")
        previous, data = _manifest(Path(args.reassess))
        if previous["sources"] != sources or previous["modelHash"] != model.hash:
            raise ValueError("Stale or incomplete model and driver identity")
        settings = previous["settings"]
    else:
        settings = dict(
            seed=args.seed if args.seed is not None else 2**37 + 7426973,
            count=args.count if args.count is not None else 1,
            workers=args.workers if args.workers is not None else 4,
        )
    binding, batch, index = _schedule(settings)
    if previous:
        if data["batch.json"] != batch or data["index.json"] != index:
            raise ValueError("Recorded jobs differ from the live candidate or study")
        rows, build = data["results.json"], previous["build"]
    else:
        rows, build = _fresh(out, batch, index)
    _check_rows(rows, batch)
    identity = dict(
        candidate=CANDIDATE,
        nativeOperation=ASSESSMENT,
        configuration=[loop.CONFIG, loop.MASS, loop.POWER, loop.SPECTRUM, SCREEN],
        runtime=REVISION,
        modelHash=model.hash,
        selection=binding["selection"],
        sources=sources,
        settings=settings,
        build=build,
        batchHash=wing.signature(batch),
        measurementsHash=wing.signature([r["metrics"] for r in rows]),
    )
    if previous and any(previous[k] != value for k, value in identity.items()):
        raise ValueError("Run identity changed")
    records = []
    report = binding | dict(
        blocks={
            name: _assess(
                model,
                name,
                binding["candidate"]["candidateId"],
                index,
                rows,
                records,
                previous["recordNames"][name] if previous else None,
            )
            for name in BLOCKS
        },
    )
    validate(sources)
    source = (
        (Path(args.reassess) / "records.sysml").read_bytes()
        if previous
        else "\n".join(records).encode("utf-8")
    )
    identity.update(
        recordsHash=hashlib.sha256(source).hexdigest(),
        recordNames={n: b["record"] for n, b in report["blocks"].items()},
    )
    run_id = report["runId"] = wing.signature(identity)
    if previous:
        if report != data["assessment.json"] or run_id != previous["runId"]:
            raise ValueError("Native reassessment or measured observations changed")
        out.mkdir(exist_ok=False, parents=True)
        for key in ("batch.json", "index.json", "results.json"):
            loop.write(out / key, data[key])
    (out / "records.sysml").write_bytes(source)
    loop.write(out / "assessment.json", report)
    loop.write(
        out / "manifest.json",
        identity
        | dict(
            runId=run_id,
            reassessment=bool(previous),
            artifacts={name: traffic.sha(out / name) for name in ARTIFACTS},
        ),
    )
    _display(report)
    print(out.resolve())
    return report


def _display(report):
    c, targets = report["candidate"], report["screen"]
    print(
        f"{c['candidateId']} | {c['reference']} vs {c['policy']} | {c['rate']} rad/s | virtual only"
    )
    for name, case in report["blocks"].items():
        m, values = case["inputs"], case["outputs"]
        detail = "insufficient evidence"
        if values["powerApplicable"]:
            detail = (
                f"drives {values['referenceW']:.4f} -> {values['combinedW']:.4f} W (target < {targets['combinedBusW']} W)"
                f" | upwind {values['upwindW']:.4f} W, {m['upwindFinishes']}/{m['upwindAttempts']} (target >= {targets['finishFraction']:.0%})"
                f" | {values['dailyDeltaBusWh']:+.2f} Wh/day vs allowance if sustained"
            )
        elif name == "fault":
            detail = (
                f"retrieval on input loss {m['retrievalPreserved']}/{m['retrievalExpected']}"
                f" | jam-only trials without retrieval {m['stuckWithoutRetrieval']}/{m['stuckAttempts']}"
            )
        print(
            f"{name} {case['verdict']} | {detail} | pairs losing locations {m['lostLocations']}/{m['attempts']}"
            f" | pairs with new hazards {m['newHazards']} | trials over torque rating {m['torqueViolations']}"
        )
