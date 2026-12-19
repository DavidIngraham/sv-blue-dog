"""Record, worker and archive transport for native integrated-candidate assessments.

Engineering scenarios, configurations and objectives live in the integrated
SysML regression packages. These checks preserve external record binding.
"""

import pytest


def test_recorded_consequence_fields_bind_without_reinterpreting_native_verdict(
    monkeypatch,
):
    """The adapter preserves record fields, optional flags and the native result."""
    from tools.boat_analysis.mission import integrated_acceptance as adapter

    calls = []
    marker = object()
    monkeypatch.setattr(adapter, "load_model", lambda: "model-handle")

    def calculate(model, name, *, arguments):
        calls.append((model, name, arguments))
        return marker

    monkeypatch.setattr(adapter, "scalar_calculation", calculate)
    row = dict(
        outcome="outcome-token",
        consequence_summary={},
        outside_performance_coverage_seconds=17,
    )
    assert adapter.safe(row) is marker
    assert calls[-1] == (
        "model-handle",
        "BlueDogAnalysisIntegratedCandidate::RecordedMissionSafe",
        ["outcome-token", "", 17, False, False, False],
    )
    row["consequence_summary"] = dict(
        termination="termination-token",
        collision=True,
        clearance_violated=True,
        truthClearanceViolated=True,
    )
    assert adapter.safe(row) is marker
    assert calls[-1][2] == ["outcome-token", "termination-token", 17, True, True, True]
    del row["outside_performance_coverage_seconds"]
    with pytest.raises(KeyError):
        adapter.safe(row)


def test_parallel_operating_worker_binds_the_complete_candidate(monkeypatch):
    """Each worker receives the complete parameter vector and a fresh model."""
    from tools.boat_analysis.model import vessel
    from tools.boat_analysis.optimization import replay

    seen = []

    class Model:
        def __init__(self):
            seen.append(self)

    monkeypatch.setattr(vessel, "CoupledModel", Model)
    monkeypatch.setattr(
        replay, "operating_case", lambda m, *args: (m.parameters.tolist(), args)
    )
    first = replay._operating_worker(([1, 2], [3], 5, True, -1, [4], 20))
    second = replay._operating_worker(([9, 8], [7], 8, False, 1, [6], 30))
    assert first == ([1, 2], ([3], 5, True, -1, [4], 20))
    assert second == ([9, 8], ([7], 8, False, 1, [6], 30))
    assert seen[0] is not seen[1]
