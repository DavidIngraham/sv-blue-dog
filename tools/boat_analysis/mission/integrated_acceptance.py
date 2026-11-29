"""Observed facts supplied to the native integrated-candidate requirement."""

from ..model.runtime import analysis_outputs, load_model, scalar_calculation


def _screen(name, *arguments, model=None):
    """Execute a native recorded-observation screen with freshly bound facts."""
    return scalar_calculation(
        model if model is not None else load_model(),
        "BlueDogAnalysisIntegratedCandidate::" + name,
        arguments=list(arguments),
    )


def safe(row, *, model=None):
    """Classify a recorded mission using terminal, coverage, and collision facts."""
    consequence = row["consequence_summary"]
    return _screen(
        "RecordedMissionSafe",
        row["outcome"],
        consequence.get("termination", ""),
        row["outside_performance_coverage_seconds"],
        consequence.get("collision", False),
        consequence.get("clearance_violated", False),
        consequence.get("truthClearanceViolated", False),
        model=model,
    )


def recovered(row, *, model=None):
    """Require both the safety screen and arrival at the assessed recovery approach."""
    return _screen(
        "RecordedRecoverySupported",
        safe(row, model=model),
        row["recovery_summary"]["outcome"],
        model=model,
    )


def _encounter(row, *, model=None):
    """Bind optional recovery output from an otherwise complete mission record."""
    return _screen(
        "RecordedEncounterSupported",
        safe(row, model=model),
        row["outcome"],
        row.get("recovery_summary", {}).get("outcome", ""),
        model=model,
    )


def assess(report):
    """Supply observed simulation facts to the native virtual-closure requirement.

    Return facts and the native verdict with physicalQualification explicitly false;
    this check does not substitute synthetic outcomes for field evidence."""
    candidate = report["sizing"]
    p = candidate["allocation"]
    model = load_model()
    coverage = analysis_outputs(model, "BlueDogAnalysisIntegratedCandidate::Inputs")
    nominal = [r for r in report["missions"] if r["case"] == "clear"]
    encounters = [r for r in report["missions"] if r["case"] != "clear"]
    rows = report["missions"] + report["casualties"]
    timing = [t for r in rows for t in r["timing_trace"]]
    paired = {
        (r["case"], r["seed"], r["night"])
        for r in report["missions"]
        if "windMps" not in r
    }
    expected = {
        (case, int(seed), night)
        for case in coverage["missionCaseNames"]
        for seed in p["seeds"]
        for night in (False, True)
    }
    complete = expected <= paired and {
        r["windMps"] for r in nominal if "windMps" in r
    } == set(candidate["inputs"]["performance"]["winds"])
    casualties = set(coverage["casualtyCaseNames"])
    refinement = report.get("refinement", [])
    refined = {r["case"] for r in refinement} == set(
        coverage["refinementCaseNames"]
    ) and all(
        _encounter(r, model=model)
        and any(
            base["case"] == r["case"]
            and base["seed"] == r["seed"]
            and base["night"] == r["night"]
            and base["outcome"] == r["outcome"]
            for base in report["missions"]
        )
        for r in refinement
    )
    facts = dict(
        sizingPass=bool(
            candidate["replay"]["profileSampledStaticScreensPass"]
            and all(candidate["inputs"]["performance"]["validWinds"])
        ),
        nominalPass=complete
        and all(
            _screen(
                "RecordedNominalSupported",
                safe(r, model=model),
                r["outcome"],
                model=model,
            )
            for r in nominal
        ),
        encountersPass=complete and all(_encounter(r, model=model) for r in encounters),
        recoveryPass=casualties == {r["case"] for r in report["casualties"]}
        and all(recovered(r, model=model) for r in report["casualties"]),
        energyPass=bool(report["recoveryCoverage"]["passed"])
        and all(
            _screen(
                "RecordedEnergySupported",
                r["minimum_energy_wh"],
                r["energy_summary"]["recoveryStoredWh"],
                model=model,
            )
            for r in rows
        ),
        timingPass=refined
        and _screen(
            "RecordedTimingsSupported",
            [t["selectedSeconds"] for t in timing],
            [t["appliedSeconds"] for t in timing],
            [t["maneuverCompleteSeconds"] for t in timing],
            [t["turn"] for t in timing],
            p["commandLatencySeconds"],
            p["maneuverSeconds"],
            model=model,
        ),
        assumptionsRecorded=bool(
            report["assumptions"] and report["physicalEvidenceNeeds"]
        ),
    )
    verdict = model.verify_requirement(
        "BlueDogAnalysisIntegratedCandidate::VirtualClosure", named_arguments=facts
    )
    if load_model().hash != model.hash:
        raise ValueError(
            "Model sources changed while assessing recorded integration facts"
        )
    return dict(
        facts=facts,
        virtualClosure=bool(verdict.holds),
        physicalQualification=False,
        scope="Allocated candidate in the declared synthetic reach and static nominal Gorge passage screen; no field qualification or complete charted-course recovery coverage.",
    )
