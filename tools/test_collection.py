"""Test cost categories and machine-readable collection; no model loading."""

import json
import os
from pathlib import Path
import pytest


def pytest_configure(config):
    """Register the cost categories understood by the bounded test runner."""
    config.addinivalue_line(
        "markers", "publication: reads a fully rendered project site"
    )
    config.addinivalue_line("markers", "integration: requires a live native service")


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    """Mark tests that consume the rendered-site fixture, including indirect uses."""
    for item in items:
        if "rendered_site" in item.fixturenames:
            item.add_marker(pytest.mark.publication)


def pytest_collection_finish(session):
    """Write selected node IDs for the runner when collection output is requested."""
    output = os.environ.get("BLUEDOG_TEST_COLLECTION")
    if output:
        root = Path(__file__).resolve().parents[1]
        nodeids = [
            item.path.relative_to(root).as_posix()
            + "::"
            + item.nodeid.partition("::")[2]
            for item in session.items
        ]
        Path(output).write_text(json.dumps(nodeids, indent=2) + "\n")
