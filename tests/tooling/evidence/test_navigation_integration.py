"""Source provenance for navigation; engineering scenarios execute in SysML."""


def test_replay_hashes_include_native_decisions():
    """Recorded source identities must include the executed policy definitions."""
    from tools.boat_analysis.evidence.records import source_hashes

    hashes = source_hashes([])
    assert "models/libraries/navigation/inland-pair.sysml" in hashes
    assert "models/vehicle/behavior/mission-policy.sysml" in hashes
