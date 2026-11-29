"""Check immutable JSON-to-native observation transport, without engineering rules."""

from pathlib import Path

import pytest

from tools.boat_analysis.evidence.archive_observations import projections
from tools.boat_analysis.evidence.records import ROOT, verify_run_sources

pytestmark = pytest.mark.integration
PROJECTIONS = tuple(projections())
ARCHIVES = sorted({str(Path(record.source).parent) for record in PROJECTIONS})


@pytest.mark.parametrize("record", PROJECTIONS, ids=lambda record: record.name)
def test_native_observations_preserve_archived_values(native_model, record):
    """Compare native stored observations with manifest-validated source values.

    This verifies schema/serialization only. Native regression cases independently
    evaluate residual limits, sensitivity coverage, readiness and qualification.
    Empty optional observations must stay absent, never become zero defaults.
    """
    assert native_model.eval(record.namespace + "::sourceRecord") == record.source
    assert native_model.eval(record.namespace + "::sourceSha256") == record.sha256
    for node, fields in record.nodes.items():
        for name, expected in fields.items():
            identity = record.namespace + "::" + node.replace("/", ".") + "." + name
            if expected is None or expected == []:
                assert native_model.eval(f"{identity}->SequenceFunctions::size()") == 0
                continue
            actual = native_model.eval(identity)
            if isinstance(expected, list):
                actual = actual if isinstance(actual, list) else [actual]
                assert actual == expected, identity
                if isinstance(expected[0], bool):
                    assert all(isinstance(value, bool) for value in actual), identity
            elif isinstance(expected, bool):
                assert actual is expected, identity
            else:
                assert actual == expected, identity


@pytest.mark.parametrize("archive", ARCHIVES)
def test_archive_source_revisions_and_bytes_remain_reproducible(archive):
    """Check archived inputs against their own original revisions, not current HEAD."""
    assert verify_run_sources(ROOT / archive) > 0
