"""Source and runtime provenance for native execution suites."""

import hashlib
import json
import pytest
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model, source_files


@pytest.fixture(scope="module", autouse=True)
def native_run_provenance(record_testsuite_property):
    """Attach source and runtime identity to the individually named JUnit cases."""
    drivers = {
        ROOT / "tests/model/test_contracts.py",
        ROOT / "tests/tooling/analysis/test_native_benchmarks.py",
        ROOT / "tests/native_provenance.py",
        ROOT / "tests/native_regressions.py",
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
        *(
            path
            for folder in ("tools/boat_analysis", "libraries/sysml-python")
            for path in (ROOT / folder).rglob("*.py")
            if not {".venv", "generated", "__pycache__"}.intersection(path.parts)
        ),
    }
    record_testsuite_property("runtimeRevision", REVISION)
    record_testsuite_property("modelHash", load_model().hash)
    record_testsuite_property(
        "driverHashes",
        json.dumps(
            {
                path.relative_to(ROOT).as_posix(): hashlib.sha256(
                    path.read_text(encoding="utf-8").encode()
                ).hexdigest()
                for path in sorted(drivers)
            },
            sort_keys=True,
        ),
    )
    record_testsuite_property(
        "sourceHashes",
        json.dumps(
            {
                str(path.relative_to(ROOT)): hashlib.sha256(
                    path.read_text(encoding="utf-8").encode()
                ).hexdigest()
                for path in source_files()
            },
            sort_keys=True,
        ),
    )
