"""Run native relationship and analysis-use completeness objectives."""

from tests.native_diagnostics import assert_model_diagnostics
from tools.boat_analysis.model.credibility_audit import native_credibility_audit
from tools.boat_analysis.model.architecture_audit import native_architecture_audit
from tools.boat_analysis.model.runtime import model_files
import pytest
from tools.boat_analysis.model.audit import native_audit
from tools.boat_analysis.model.configuration_audit import native_configuration_audit
from tools.boat_analysis.model.decision_audit import native_decision_audit
from tools.boat_analysis.model.safety_audit import native_safety_audit
from tools.boat_analysis.model.verification_audit import native_verification_audit


def test_native_use_inventory_covers_definitions_and_configured_usages():
    """Require the model-owned analysis-use checks to produce no findings."""
    r = native_credibility_audit()
    assert not r["errors"]
    assert_model_diagnostics(r["diagnostics"])


def test_scenarios_responsibilities_and_exchanges_have_native_correspondences():
    """Execute native ownership and candidate allocation consistency checks."""
    report = native_architecture_audit(
        tuple((str(p), p.read_text()) for p in model_files())
    )
    assert_model_diagnostics(report["diagnostics"])
    assert not report["errors"]


@pytest.mark.parametrize(
    "audit",
    [
        native_audit,
        native_configuration_audit,
        native_decision_audit,
        native_safety_audit,
        native_verification_audit,
    ],
    ids=lambda audit: audit.__module__.rsplit(".", 1)[-1],
)
def test_native_model_consistency(audit):
    """Require complete native findings; this does not accept physical evidence."""
    report = audit()
    assert_model_diagnostics(report["diagnostics"])
    assert not report["errors"], report["errors"]
