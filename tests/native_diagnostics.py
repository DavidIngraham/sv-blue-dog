"""Require clean diagnostics from the project's pinned native model runtime."""


def assert_model_diagnostics(diagnostics):
    """Reject every static diagnostic; the current model needs no warning allowlist."""
    assert not diagnostics, diagnostics
