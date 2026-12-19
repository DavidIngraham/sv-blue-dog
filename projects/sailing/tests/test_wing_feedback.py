"""Exercise the trial 105 evidence path through the real CLI and pinned model.

Synthetic observations isolate boundary and failure semantics. A separate small
paired voyage checks what the Rust simulator actually hands to the same model.
Neither fixture represents measured actuator performance.
"""

import hashlib
import json
import sys

import pytest

from tools.boat_analysis import cli, wing_feedback
from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.model.runtime import (
    REVISION,
    analysis_values,
    load_model,
    model_files,
    numerical_value,
    scalar_outputs,
)
from tools.boat_analysis.sailing_loop import write

pytestmark = pytest.mark.integration

CASE = "BlueDogWingFeedback::Assessment"
DESIGN = "BlueDogWingFeedback::Candidate"


@pytest.fixture(scope="module")
def study_model():
    """Exercise the live sailing model and require clean study diagnostics."""
    model = load_model()
    diagnostics = [str(d) for d in model.diagnostics if "wing-feedback.sysml" in str(d)]
    assert not diagnostics, diagnostics
    return model


def observation(**changes):
    """Use a one-hour trial and a two-hour reference with known bus energy."""
    return (
        dict(
            candidateId="NR-01-W105",
            block="ordinary",
            complete=True,
            supported=True,
            attempts=24,
            upwindAttempts=10,
            upwindFinishes=9,
            lostLocations=0,
            newHazards=0,
            torqueViolations=0,
            retrievalExpected=0,
            retrievalPreserved=0,
            stuckAttempts=0,
            stuckWithoutRetrieval=0,
            elapsedS=3600,
            wingWh=0.5,
            rudderWh=0.4,
            upwindElapsedS=1800,
            upwindWingWh=0.2,
            upwindRudderWh=0.2,
            referenceS=7200,
            referenceWingWh=2,
            referenceRudderWh=2,
        )
        | changes
    )


def native(model, inputs):
    """Keep the native case verdict distinct from successful calculation."""
    result = model.run_analysis(CASE, named_arguments=inputs)
    (verdict,) = [v for v in result.verifications if not v.subcase]
    assert verdict.case_id == CASE
    outputs = scalar_outputs(model, CASE, result.outputs)
    assert outputs["physicalEvidenceAccepted"] is False
    return verdict.kind, outputs


def test_experimental_context_preserves_the_design_register(study_model):
    """Keep the new study distinguishable from the pre-existing design rows."""
    baseline = study_model.run_document_query("BlueDogConfigurationDocuments::Contexts")
    extended = study_model.run_document_query("BlueDogWingFeedback::Contexts")
    records = {r.element.id: r.cells for r in extended}
    assert len(records) == len(list(baseline)) + 1
    for row in baseline:
        assert records[row.element.id] == row.cells
    (trial,) = [r for r in extended if r.cells[0][0] == "NR-01-W105"]
    assert trial.element.id == "BlueDogWingFeedback::context105"
    assert all(trial.cells)


def test_exposure_and_budget_boundaries(study_model):
    """The 90% boundary is inclusive and 1 W is a strict upper limit."""
    verdict, out = native(study_model, observation())
    assert verdict == "pass" and out["passes"] and out["admissible"]
    assert out["upwindFraction"] == pytest.approx(0.9)
    assert out["upwindW"] == pytest.approx(0.8)
    assert out["combinedW"] == pytest.approx(0.9)
    assert out["referenceW"] == pytest.approx(2)
    assert out["sensitivityApplicable"]
    assert out["allowanceW"] == pytest.approx(0.35)
    assert out["sensitivityHours"] == 55
    assert out["deltaBusWh"] == pytest.approx(30.25)
    assert out["dailyDeltaBusWh"] == pytest.approx(13.2)
    verdict, out = native(study_model, observation(rudderWh=0.5))
    assert verdict == "fail" and out["powerOK"] is False
    assert out["completionOK"] is True
    verdict, out = native(study_model, observation(upwindWingWh=0.3))
    assert verdict == "fail" and out["powerOK"]
    assert not out["upwindPowerOK"]


@pytest.mark.parametrize(
    "change,failed",
    [
        (dict(upwindFinishes=8), "completionOK"),
        (dict(lostLocations=1), "coverageOK"),
        (dict(newHazards=1), "hazardsOK"),
        (dict(torqueViolations=1), "torqueOK"),
    ],
)
def test_traffic_cannot_borrow_a_navigation_pass(study_model, change, failed):
    """A failed paired comparison stays visible even with spare power."""
    challenge = observation(block="traffic", **change)
    verdict, out = native(study_model, challenge)
    assert verdict == "fail" and out["admissible"] and out["powerOK"]
    assert not out[failed] and not out["passes"]
    assert native(study_model, observation())[0] == "pass"


@pytest.mark.parametrize(
    "change",
    [
        dict(complete=False),
        dict(supported=False),
        dict(candidateId="NR-01"),
        dict(block="pooled"),
        dict(elapsedS=0),
        dict(referenceS=0),
        dict(wingWh=-0.1),
        dict(upwindFinishes=11),
        dict(upwindAttempts=0, upwindFinishes=0),
        dict(upwindElapsedS=0),
        dict(upwindWingWh=0.51),
        dict(lostLocations=25),
        dict(stuckAttempts=1),
    ],
)
def test_unusable_evidence_is_inconclusive(study_model, change):
    """Invalid or unsupported observations cannot clear the screen."""
    verdict, out = native(study_model, observation(**change))
    assert verdict == "inconclusive"
    assert not out["admissible"] and not out["passes"]
    assert not out["sensitivityApplicable"]


@pytest.mark.parametrize("missing", ["wingWh", "upwindFinishes", "supported"])
def test_missing_observations_cannot_default_to_zero(study_model, missing):
    """A native verification reports unbound inputs as an error verdict."""
    inputs = observation()
    del inputs[missing]
    result = study_model.run_analysis(CASE, named_arguments=inputs)
    (verdict,) = result.verifications
    assert verdict.kind == "error" and "unbound parameter" in verdict.detail
    assert missing in verdict.detail and "passes" not in result.outputs


def test_fault_trial_cannot_claim_a_low_power_navigation_pass(study_model):
    """Exercise missing jam detection independently of lost-fix retrieval."""
    fault = observation(
        block="fault",
        attempts=16,
        upwindAttempts=0,
        upwindFinishes=0,
        upwindElapsedS=0,
        upwindWingWh=0,
        upwindRudderWh=0,
        retrievalExpected=12,
        retrievalPreserved=12,
        stuckAttempts=4,
        wingWh=4,
    )
    verdict, out = native(study_model, fault)
    assert verdict == "pass" and out["recoveryOK"]
    for key in ("power", "completion", "coverage", "sensitivity"):
        assert not out[key + "Applicable"]
    assert not out["powerOK"] and not out["coverageOK"] and not out["completionOK"]
    for loss in [dict(stuckWithoutRetrieval=1), dict(retrievalPreserved=11)]:
        verdict, out = native(study_model, fault | loss)
        assert verdict == "fail" and not out["recoveryOK"]
    assert native(study_model, fault | dict(stuckAttempts=3))[0] == "inconclusive"


def command(*args):
    """Exercise the public parser in process, sharing the read-only model."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(sys, "argv", ["blue-dog", "wing-feedback", *map(str, args)])
        cli.main()


@pytest.fixture(scope="module")
def voyage(tmp_path_factory):
    """Run a real pair on each demonstration condition only once."""
    folder = tmp_path_factory.mktemp("wing-feedback") / "run"
    command("--count", 1, "--seed", 943157, "--workers", 4, "--output", folder)
    return folder


def read(path):
    """Decode a retained JSON document without changing the original."""
    return json.loads(path.read_bytes())


def test_candidate_is_the_actual_voyage_installation(voyage):
    """Reference and candidate use the same boat, observations and actuation."""
    design = analysis_values(DESIGN)
    report = read(voyage / "assessment.json")
    assert report["candidate"] == design
    assert design["candidateId"] == "NR-01-W105" and design["trial"] == 105
    batch = read(voyage / "batch.json")
    assert batch["config"]["identity"] == design["identity"] == "NR-01"
    jobs = batch["jobs"]
    assert len(jobs) == 120
    assert [r["job"] for r in read(voyage / "results.json")] == jobs
    for reference, candidate in zip(jobs[::2], jobs[1::2], strict=True):
        assert reference["policy"] == design["reference"] == "predictive"
        assert candidate["policy"] == design["policy"] == "economy"
        assert reference | {"policy": candidate["policy"]} == candidate
        # This experiment changes the actuator policy only. The paired MEMS
        # study separately changes the observations and estimator.
        assert candidate["navigation"] == "legacy" and "sensor" not in candidate
        assert candidate["step_ms"] == design["stepMs"] == 10
        assert candidate["power"]["solar"] is design["solar"] is False
        assert candidate["rig"]["mast"] == pytest.approx(design["mast"])
        assert candidate["rig"]["pivot"] == design["pivot"] == 0.5
        installation = candidate["section"]["installation"]
        assert installation["rate"] == design["rate"] == 1.45
        for k in ("mass", "cg", "rating", "neutralRad", "shaftY"):
            assert installation[k] == pytest.approx(design[k])


def test_recorded_inputs_reproduce_native_verdict(voyage, study_model, tmp_path):
    """Check the source chain and independently resubmit each recorded block."""
    manifest = read(voyage / "manifest.json")
    assert manifest["runtime"] == REVISION
    validate(manifest["sources"])
    assert manifest["modelHash"] == study_model.hash
    assert manifest["nativeOperation"] == CASE
    for filename in (
        "batch.json",
        "index.json",
        "results.json",
        "assessment.json",
        "records.sysml",
    ):
        digest = hashlib.sha256((voyage / filename).read_bytes()).hexdigest()
        assert digest == manifest["artifacts"][filename]
    report = read(voyage / "assessment.json")
    assert report["runId"] == manifest["runId"]
    blocks = report["blocks"]
    assert set(blocks) == {"ordinary", "traffic", "fault"}
    index = read(voyage / "index.json")
    results = read(voyage / "results.json")
    recorded = load_model((*model_files(), voyage / "records.sysml"))
    assert len({row["record"] for row in blocks.values()}) == 3
    for block, n in [("ordinary", 24), ("traffic", 20), ("fault", 16)]:
        row = blocks[block]
        assert manifest["recordNames"][block] == row["record"]
        assert recorded.instantiate(row["record"]).caseName == CASE
        inputs = row["inputs"]
        assert inputs["block"] == block
        assert inputs["attempts"] == row["reference"]["n"] == row["candidate"]["n"] == n
        pairs = [p for p in index if p["block"] == block]
        assert len(pairs) == n
        for role in ("reference", "candidate"):
            metrics = [results[p[role]]["metrics"] for p in pairs]
            assert row[role]["elapsedS"] == sum(m["time_ms"] for m in metrics) / 1000
            for motor in ("wing", "rudder"):
                total = sum(m["power"]["wh"][motor] for m in metrics)
                assert row[role][motor + "Wh"] == pytest.approx(total)
        verdict, outputs = native(study_model, inputs)
        assert row["verdict"] == verdict
        for key, value in outputs.items():
            assert row["outputs"][key] == numerical_value(
                getattr(value, "literal_id", value)
            )
    assert blocks["fault"]["inputs"]["stuckAttempts"] == 4
    assert blocks["fault"]["inputs"]["retrievalExpected"] == 12
    other = tmp_path / "recheck"
    command("--reassess", voyage, "--output", other)
    assert read(other / "manifest.json")["runId"] == manifest["runId"]
    assert read(other / "assessment.json")["blocks"] == blocks
    assert read(voyage / "manifest.json") == manifest
    assert read(other / "results.json") == read(voyage / "results.json")
    assert (other / "records.sysml").read_bytes() == (
        voyage / "records.sysml"
    ).read_bytes()


def test_early_retrieval_cannot_prove_fault_response(voyage, study_model):
    """A request before injection makes that fault comparison inconclusive."""
    index = read(voyage / "index.json")
    results = read(voyage / "results.json")
    pair = next(p for p in index if p["block"] == "fault")
    results[pair["candidate"]]["metrics"].update(request_ms=0, retrieval_requests=1)
    name = read(voyage / "manifest.json")["recordNames"]["fault"]
    row = wing_feedback._assess(
        study_model, "fault", "NR-01-W105", index, results, [], prior_record=name
    )
    assert row["verdict"] == "inconclusive" and not row["inputs"]["complete"]


@pytest.mark.parametrize(
    "defect",
    [
        "stale-driver",
        "missing-source",
        "wrong-case",
        "broken-digest",
        "wrong-records",
        "missing-meter",
        "wrong-rate",
    ],
)
def test_reassessment_rejects_bad_evidence(voyage, tmp_path, defect):
    """Exercise corrupted files and internally consistent but inapplicable jobs."""
    source = tmp_path / "bad-record"
    source.mkdir()
    for path in voyage.iterdir():
        if path.is_file():
            (source / path.name).write_bytes(path.read_bytes())
    manifest = read(source / "manifest.json")
    if defect in {"stale-driver", "missing-source"}:
        driver = "tools/boat_analysis/wing_feedback.py"
        assert driver in manifest["sources"]
        if defect == "stale-driver":
            manifest["sources"][driver] = "0" * 64
        else:
            del manifest["sources"][driver]
    elif defect == "wrong-case":
        manifest["nativeOperation"] = DESIGN
    elif defect == "broken-digest":
        manifest["artifacts"]["results.json"] = "0" * 64
    elif defect == "wrong-records":
        records = source / "records.sysml"
        records.write_bytes(b"")
        manifest["artifacts"]["records.sysml"] = hashlib.sha256(
            records.read_bytes()
        ).hexdigest()
    else:
        # Recalculate file hashes to get past byte integrity checks. Both
        # members of a pair still agree with each other in the wrong-rate case.
        rows = read(source / "results.json")
        if defect == "missing-meter":
            del rows[1]["metrics"]["power"]["wh"]["wing"]
        else:
            batch = read(source / "batch.json")
            for i in (0, 1):
                batch["jobs"][i]["section"]["installation"]["rate"] = 0.25
                rows[i]["job"] = batch["jobs"][i]
            write(source / "batch.json", batch)
        write(source / "results.json", rows)
        for name in ["batch.json", "results.json"]:
            manifest["artifacts"][name] = hashlib.sha256(
                (source / name).read_bytes()
            ).hexdigest()
    write(source / "manifest.json", manifest)
    output = tmp_path / "rejected"
    with pytest.raises(ValueError):
        command("--reassess", source, "--output", output)
    assert not (output / "assessment.json").exists()
