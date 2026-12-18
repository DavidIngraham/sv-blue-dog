"""Shared native SysML runner; pytest retains each case in its test directory."""

import json
import os
import subprocess

import pytest

from tools.boat_analysis.model.install import binary_path
from tests.native_cases import MODELS, ROOT


@pytest.fixture(scope="session")
def native_model():
    """Share the immutable project model for calls that bind fresh inputs."""
    from tools.boat_analysis.model.runtime import load_model
    from tests.native_diagnostics import assert_model_diagnostics

    model = load_model(MODELS)
    assert_model_diagnostics([str(d) for d in model.diagnostics])
    return model


@pytest.fixture(scope="session")
def model_sources():
    """Snapshot project inputs once; case specializations never edit these files."""
    return tuple((str(path), path.read_text(encoding="utf-8")) for path in MODELS)


@pytest.fixture(scope="session")
def native_documents():
    """Expose the existing native publication and audit queries without rendering."""
    from tools.boat_analysis.model.runtime import ROOT, load_model

    return load_model(
        (
            *MODELS,
            ROOT / "tools/publishing/reference.sysml",
        )
    )


@pytest.fixture
def native_analysis(model_sources):
    """Run a test-only subject specialization, preserving native values and verdicts."""
    from tools.boat_analysis.model.runtime import parse_model, scalar_outputs
    from tests.native_diagnostics import assert_model_diagnostics

    def run(source, analysis, subject):
        model = parse_model((*model_sources, ("test-case.sysml", source)), strict=True)
        assert_model_diagnostics([str(d) for d in model.diagnostics])
        result = model.run_analysis(analysis, subject=subject)
        return result, scalar_outputs(model, analysis, result.outputs)

    return run


@pytest.fixture
def run_model(tmp_path):
    """Bind an isolated source file to the pinned CLI and preserve its JSON result."""

    def run(source, *arguments):
        path = tmp_path / "case.sysml"
        path.write_text(source, encoding="utf-8")
        # Keep the combined checkout below the Windows CreateProcess limit.
        files = [p.relative_to(ROOT) if p.is_relative_to(ROOT) else p for p in MODELS]
        result = subprocess.run(
            [str(binary_path()), *map(str, files), str(path), *arguments, "-json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        try:
            report = json.loads(result.stdout)
        except json.JSONDecodeError:
            pytest.fail(
                f"Native CLI returned no JSON report (exit {result.returncode}):\n{result.stdout}\n{result.stderr}"
            )
        return result.returncode, report

    return run


@pytest.fixture(scope="session")
def rendered_site(tmp_path_factory):
    """Reuse the run artifact when provided; otherwise build one temporary site."""
    if run := os.environ.get("BLUEDOG_TEST_RUN"):
        from tools.test_artifacts import shared_site

        return shared_site(run)
    from tools.publishing.build import build
    from tools.boat_analysis.model.runtime import ROOT

    output = tmp_path_factory.mktemp("published-site")
    build(ROOT / "docs", output, include_archive=True)
    return output
