"""Native configuration applicability, accounting boundaries and meaningful negative controls."""

import pytest
from tools.boat_analysis.model.runtime import ROOT, model_files
from tools.boat_analysis.model.configuration_audit import native_configuration_audit
from tests.native_edits import set_values


@pytest.fixture(scope="module")
def sources():
    """Share immutable sources; every mutation receives its own model snapshot."""
    return tuple((str(p), p.read_text()) for p in model_files())


@pytest.fixture(scope="module")
def report(sources):
    """Share serialized native accounting results without accepting evidence."""
    return native_configuration_audit(sources)


def test_all_top_level_design_parameter_parts_have_context_and_no_acceptance(
    report, native_model
):
    """Preserve native query and analysis results at the report boundary."""
    from dataclasses import asdict
    from google.protobuf.json_format import MessageToDict
    from tools.boat_analysis.model.runtime import analysis_outputs

    for name, table in report["tables"].items():
        assert table == asdict(
            native_model.run_document_query("BlueDogConfigurationDocuments::" + name)
        )
    assert report["review"] == analysis_outputs(
        native_model,
        "BlueDogConfigurationManagement::AccountingReview",
        subject="BlueDogConfigurationManagement::ic01",
    )
    result = native_model.run_analysis("BlueDogConfigurationManagement::currentReview")
    assert report["verdicts"] == [
        MessageToDict(
            verdict._pb,
            preserving_proto_field_name=True,
            always_print_fields_with_no_presence=True,
        )
        for verdict in result.verdicts
    ]
    assert report["summary"]["configurationContexts"] == len(
        report["tables"]["Contexts"]["rows"]
    )
    assert report["summary"]["accountingScopes"] == len(
        report["tables"]["Scopes"]["rows"]
    )
    assert report["summary"]["topLevelDesignParameterParts"] == sum(
        row["topLevel"] for row in report["designOccurrences"]
    )
    assert report["openRequiredQuantities"] == [
        row.element.id
        for row in native_model.run_document_query(
            "BlueDogConfigurationDocuments::MissingRequiredQuantities"
        )
    ]
    assert {row["scope"] for row in report["unboundedPowerPeaks"]} == {
        row.element.id
        for row in native_model.run_document_query(
            "BlueDogConfigurationDocuments::UnboundedPowerPeaks"
        )
    }


@pytest.mark.parametrize(
    "target,value,error",
    [
        (
            "ResourceScope::configuration",
            "BlueDogEvidenceCurrentSizing::candidate",
            "C07 Native accounting consistency objective failed",
        ),
        (
            "ic01::recoveryEssentials::averagePowerAllocation",
            "-1 [W]",
            "C07 Invalid allocated quantity",
        ),
    ],
    ids=["mixed-configurations", "negative-quantity"],
)
def test_native_accounting_consistency_findings_are_reported(
    sources, target, value, error
):
    """Report native objectives for mixed configurations and invalid quantities."""
    mutant = set_values(sources, {"BlueDogConfigurationManagement::" + target: value})
    assert any(error in e for e in native_configuration_audit(mutant)["errors"])


def test_new_unclassified_top_level_design_is_detected(sources):
    """Discover an unclassified design added outside the existing catalog."""
    extra = "package ConfigurationTest { part candidate : MarineDesign::Design; }"
    assert (
        "C02 Unclassified top-level design/parameter part: ConfigurationTest::candidate"
        in native_configuration_audit(
            (*sources, (str(ROOT / "reviews/unclassified-test.sysml"), extra))
        )["errors"]
    )


def test_new_unclassified_design_in_deep_namespace_is_detected(sources):
    """Keep completeness discovery independent of organizational namespace depth."""
    extra = "package ConfigurationTest { package Nested { package Further { part candidate : MarineDesign::Design; } } }"
    error = "C02 Unclassified top-level design/parameter part: ConfigurationTest::Nested::Further::candidate"
    assert (
        error
        in native_configuration_audit(
            (*sources, (str(ROOT / "reviews/deep-configuration.sysml"), extra))
        )["errors"]
    )
