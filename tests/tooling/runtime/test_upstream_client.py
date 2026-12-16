"""Native typed execution must preserve values, failure verdicts and source edits."""

from fractions import Fraction
import os

import pytest

from tools.boat_analysis.model.runtime import (
    analysis_values,
    load_model,
    numerical_value,
    record_analyses,
)


def test_cli_shortens_local_sources_without_changing_input_identity(monkeypatch):
    """Keep checkout batches short while preserving external inputs and CLI options."""
    from types import SimpleNamespace
    from tools.boat_analysis.model import runtime, external_tools

    local = runtime.ROOT / "models" / "science" / "mission.sysml"
    external = runtime.ROOT.parent / "external model.sysml"
    monkeypatch.setattr(runtime, "source_files", lambda models: (local, external))
    monkeypatch.setattr(external_tools, "tool_environment", lambda: {})
    calls = []

    def run(command, **options):
        calls.append((command, options))
        return SimpleNamespace(returncode=0, stdout="native output")

    monkeypatch.setattr(runtime.subprocess, "run", run)
    assert runtime.native("-validate", "-json", commands="query\n") == "native output"
    command, options = calls[0]
    assert options["cwd"] == runtime.ROOT
    assert options["input"] == "query\n"
    assert command[1:] == [
        str(local.relative_to(runtime.ROOT)),
        str(external),
        "-validate",
        "-json",
    ]
    assert options["cwd"] / command[1] == local


@pytest.mark.parametrize("mismatch", ["service_revision", "client_release"])
def test_private_service_rejects_an_identity_outside_the_pin(monkeypatch, mismatch):
    """Reject a mismatched client or service before opening a connection."""
    import opensysml
    from tools.boat_analysis.model import runtime
    from tools.boat_analysis.model.install import RELEASE, REVISION

    revision = "0" * 40 if mismatch == "service_revision" else REVISION
    monkeypatch.setattr(
        runtime.subprocess,
        "check_output",
        lambda *a, **k: f"sysml-grpc version {RELEASE}\ncommit: {revision}\n",
    )
    if mismatch == "client_release":
        monkeypatch.setattr(opensysml, "__version__", "0.0.0")
    # Bypass the cache without closing or replacing another fixture's service.
    with pytest.raises(RuntimeError, match="differs from pin"):
        runtime.connection.__wrapped__()


@pytest.mark.parametrize(
    "case,subject,field",
    [
        (
            "BlueDogAnalysisEnergy::SustainedOperation",
            "BlueDogConfigurationExamples::Energy::campaign",
            "modeledEnergyFeasible",
        ),
        (
            "BlueDogAnalysisReliability::CruiseReliability",
            "BlueDogConfigurationExamples::Reliability::gorgeIllustration",
            "modeledFeasible",
        ),
        (
            "BlueDogAnalysisSailing::PolarDemandAndHullScreen",
            "BlueDogConfigurationExamples::Sailing::upstreamHeadwind",
            "modeledFeasible",
        ),
        (
            "BlueDogAnalysisRecoveryPropulsionTrade::RecoverySizing",
            "BlueDogAnalysisRecoveryPropulsionTrade::waterExample",
            "energyFits",
        ),
    ],
)
def test_typed_analysis_and_cli_agree_on_example_objective(
    native_model, run_model, case, subject, field
):
    """Preserve native output values and success status through the CLI boundary."""
    # Keep a small CLI contract sample after the boundary suites migrate to RPCs.
    from tools.boat_analysis.model.runtime import scalar_outputs
    from tests.native_cases import scalar_display

    result = native_model.run_analysis(case, subject=subject)
    assert result.verdicts and all(verdict.evaluated for verdict in result.verdicts)
    expected = scalar_outputs(native_model, case, result.outputs)[field]
    code, report = run_model(
        "package ParityProbe {}",
        "-instantiate",
        subject,
        "-analysis",
        f"{case} {subject}",
    )
    assert (code == 0) == result.satisfied
    values = {entry["name"]: entry["value"] for entry in report["checks"][0]["values"]}
    assert scalar_display(values[field]) == str(expected).lower()


def test_typed_inconclusive_verification_matches_nonpassing_cli(run_model):
    """A synthetic inconclusive result preserves the CLI's nonpassing status."""
    from tests.native_cases import scalar_display
    from tools.boat_analysis.model.runtime import parse_model

    source = """package ParityProbe {
        verification def Unfinished {
            return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
        }
    }"""
    case = "ParityProbe::Unfinished"
    model = parse_model((("verification-parity.sysml", source),), strict=True)
    result = model.run_analysis(case)
    assert [verdict.kind for verdict in result.verifications] == ["inconclusive"]
    code, report = run_model(source, "-analysis", case)
    assert code != 0
    values = {entry["name"]: entry["value"] for entry in report["checks"][0]["values"]}
    assert scalar_display(values["verdict"]) == "VerdictKind::inconclusive"


def test_typed_analysis_preserves_strings_and_reloads_edits(tmp_path):
    """Reload same-size source changes even when timestamps have not advanced."""
    source = tmp_path / "typed.sysml"
    text = """package Typed {
        analysis sample {
            out text : ScalarValues::String = "1/3 is a label";
            out value : ScalarValues::Real = 2.5;
        }
    }"""
    source.write_text(text)
    assert analysis_values("Typed::sample", (source,)) == {
        "text": "1/3 is a label",
        "value": 2.5,
    }
    before = source.stat()
    assert load_model((source,)) is load_model((source,))
    source.write_text(text.replace("2.5", "4.5"))
    os.utime(source, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert analysis_values("Typed::sample", (source,))["value"] == 4.5


def test_failed_analysis_is_not_accepted_as_input(tmp_path):
    """Keep a failed native objective from supplying downstream numerical inputs."""
    source = tmp_path / "failed.sysml"
    source.write_text(
        "package Failed { analysis sample { out value : ScalarValues::Real = 2; assert constraint { value < 0 } } }"
    )
    with pytest.raises(ValueError, match="did not satisfy"):
        analysis_values("Failed::sample", (source,))


def test_numerical_boundary_converts_rationals_without_rewriting_text():
    """Convert exact numbers at the numerical boundary while preserving labels."""
    assert numerical_value({"ratio": Fraction(1, 3), "text": "1/3"}) == {
        "ratio": 1 / 3,
        "text": "1/3",
    }
    with pytest.raises(TypeError):
        numerical_value(object())


def test_mission_classifier_accepts_numpy_booleans_and_rejects_truthy_strings():
    """Accept numerical Boolean scalars without coercing non-Boolean strings."""
    import numpy as np
    from tools.boat_analysis.mission.engine import evaluate_outcome

    facts = [False] * 8
    assert evaluate_outcome(*map(np.bool_, facts)) == evaluate_outcome(*facts)
    with pytest.raises(TypeError, match="Boolean"):
        evaluate_outcome("false", *facts[1:])


def test_native_analysis_records_reload_with_case_and_output(tmp_path):
    """Round-trip native records with their captured source and runtime identity."""
    source = tmp_path / "record.sysml"
    dependency = tmp_path / "values.sysml"
    dependency.write_text(
        "package Values { attribute answer : ScalarValues::Real = 42; }"
    )
    text = "package Recorded { analysis sample { out reading : ScalarValues::Real = Values::answer; } }"
    source.write_text(text)
    output = record_analyses(
        ["Recorded::sample"], tmp_path / "evidence.sysml", (source, dependency)
    )
    assert source.read_text() == text
    model = load_model((output,))
    record = model.instantiate("BlueDogRecordedEvidence::sample_run1")
    assert record.caseName == "Recorded::sample"
    assert record.reading == [42]
    import json, hashlib
    from tools.boat_analysis.model.install import REVISION, binary_path

    provenance = json.loads(output.with_suffix(".sysml.provenance.json").read_text())
    assert provenance["runtimeRevision"] == REVISION
    assert (
        provenance["recordedModelSha256"]
        == hashlib.sha256(output.read_bytes()).hexdigest()
    )
    assert (
        provenance["sourceHashes"][str(source)]
        == hashlib.sha256(source.read_bytes()).hexdigest()
    )
    assert (
        provenance["executableSha256"]
        == hashlib.sha256(binary_path("sysml-grpc").read_bytes()).hexdigest()
    )
    assert provenance["modelHash"] == load_model((source, dependency)).hash
    with pytest.raises(ValueError, match="overwrite"):
        record_analyses(["Recorded::sample"], source, (source,))


def test_missing_record_does_not_replace_existing_evidence(tmp_path):
    """Preserve previous evidence when native recording produces no requested run."""
    source = tmp_path / "input.sysml"
    source.write_text(
        "package Sample { analysis valid { out x : ScalarValues::Real = 1; } }"
    )
    output = tmp_path / "evidence.sysml"
    output.write_text("previous evidence")
    with pytest.raises(RuntimeError, match="did not record"):
        record_analyses(["Sample::missing"], output, (source,))
    assert output.read_text() == "previous evidence"


def test_partial_record_batch_preserves_previous_snapshot_and_companion(tmp_path):
    """Reject a partially recorded batch before replacing evidence or provenance."""
    source = tmp_path / "input.sysml"
    source.write_text(
        "package Partial { analysis good { out x : ScalarValues::Real = 1; } }"
    )
    output = tmp_path / "evidence.sysml"
    companion = output.with_suffix(".sysml.provenance.json")
    output.write_text("previous evidence")
    companion.write_text("previous provenance")
    with pytest.raises(RuntimeError, match="did not record Partial::missing"):
        record_analyses(["Partial::good", "Partial::missing"], output, (source,))
    assert output.read_text() == "previous evidence"
    assert companion.read_text() == "previous provenance"


def test_record_provenance_identifies_captured_input_when_file_changes(
    tmp_path, monkeypatch
):
    """Fingerprint the executed snapshot when a source changes during recording."""
    import hashlib
    import json

    source = tmp_path / "input.sysml"
    original = (
        "package Snapshot { analysis sample { out x : ScalarValues::Real = 42; } }"
    )
    source.write_text(original, encoding="utf-8")
    model = load_model((source,))
    record = type(model).record_run

    def change_after_execution(self, *args, **kwargs):
        result = record(self, *args, **kwargs)
        source.write_text(original.replace("42", "43"), encoding="utf-8")
        return result

    monkeypatch.setattr(type(model), "record_run", change_after_execution)
    output = record_analyses(
        ["Snapshot::sample"], tmp_path / "evidence.sysml", (source,)
    )
    assert load_model((output,)).instantiate(
        "BlueDogRecordedEvidence::sample_run1"
    ).x == [42]
    provenance = json.loads(output.with_suffix(".sysml.provenance.json").read_text())
    assert (
        provenance["sourceHashes"][str(source)]
        == hashlib.sha256(original.encode()).hexdigest()
    )
    assert provenance["modelHash"] == model.hash


def test_repeated_record_requests_keep_distinct_native_run_identities(tmp_path):
    """Preserve separate run identities for repeated requests of the same case."""
    source = tmp_path / "input.sysml"
    source.write_text(
        "package Repeated { analysis sample { out x : ScalarValues::Real = 42; } }"
    )
    output = record_analyses(
        ["Repeated::sample", "Repeated::sample"], tmp_path / "evidence.sysml", (source,)
    )
    model = load_model((output,))
    for suffix in ("run1", "run2"):
        assert model.instantiate("BlueDogRecordedEvidence::sample_" + suffix).x == [42]


def test_native_records_distinguish_runs_from_nested_verdicts_and_unrelated_parts(
    tmp_path,
):
    """Keep recorded subjects and verdicts distinct from unrelated authored parts."""
    source = tmp_path / "subject.sysml"
    source.write_text("""package SubjectCases {
        part vessel { attribute capacity : ScalarValues::Real = 42; }
        analysis passing {
            subject candidate = vessel;
            out reading : ScalarValues::Real = candidate.capacity;
            assert constraint positive { reading > 0 }
        }
        analysis failing {
            subject candidate = vessel;
            out reading : ScalarValues::Real = candidate.capacity;
            assert constraint insufficient { reading < 0 }
        }
    }
    package BlueDogRecordedEvidence {
        part unrelated { attribute caseName : ScalarValues::String = "NotAnAnalysis::case"; }
    }""")
    output = record_analyses(
        ["SubjectCases::passing", "SubjectCases::failing"],
        tmp_path / "evidence.sysml",
        (source,),
    )
    model = load_model((output,))
    passing = model.instantiate("BlueDogRecordedEvidence::passing_run1")
    failing = model.instantiate("BlueDogRecordedEvidence::failing_run1")
    assert passing.caseName == "SubjectCases::passing"
    assert failing.caseName == "SubjectCases::failing"
    assert passing.subjectName == failing.subjectName == "SubjectCases::vessel"
    assert (
        model.instantiate("BlueDogRecordedEvidence::passing_run1::verdict1").status
        == "satisfied"
    )
    assert (
        model.instantiate("BlueDogRecordedEvidence::failing_run1::verdict1").status
        == "not satisfied"
    )
    assert (
        model.instantiate("BlueDogRecordedEvidence::unrelated").caseName
        == "NotAnAnalysis::case"
    )
