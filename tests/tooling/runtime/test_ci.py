"""Check path selection and that scheduled benchmarks complete the inventory."""

import json
import re

import pytest
from tools import ci, testing


@pytest.mark.parametrize(
    "path", ["docs/architecture.md", "projects/sailing/replay/live.jsx"]
)
def test_public_changes_build_the_site(path):
    """Require a tested site artifact for article or browser edits."""
    assert ci.plan([path]) == {"suite": "fast", "site": True, "hardware": False}


def test_hardware_checks_do_not_publish():
    """Keep prototype checks independent while honoring a mixed documentation edit."""
    assert ci.plan(["projects/flow_stand/firmware/src/main.cpp"]) == {
        "suite": "fast",
        "site": False,
        "hardware": True,
    }
    assert ci.plan(["projects/servo/cad/S1/foo", "docs/energy.md"]) == {
        "suite": "fast",
        "site": True,
        "hardware": True,
    }


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["docs/archive/article.md"],
        ["models/science/solar.sysml"],
        ["libraries/sysml-python/src.py"],
        ["deleted", "docs/page.md"],
        ["projects/sailing/src/lib.rs", "projects/wind/firmware/wind.c"],
        ["tools/testing.py"],
    ],
)
def test_unknown_and_shared_changes_require_regression(paths):
    """Fail closed for deletions, invalid comparisons and shared dependencies."""
    assert ci.plan(paths) == {"suite": "regression", "site": True, "hardware": True}
    assert ci.plan(paths, complete=True)["suite"] == "acceptance"


def test_no_module_dropped():
    """Require every project test and exact coverage by the two scheduled groups."""
    inventory = testing.inventory()
    benchmarks = json.loads((testing.ROOT / "tools/test-suites.json").read_text())[
        "benchmarks"
    ]
    regular = set(testing.partition(inventory, benchmarks, "regression"))
    scheduled = set(testing.partition(inventory, benchmarks, "benchmarks"))
    assert regular.isdisjoint(scheduled)
    assert regular | scheduled == set(inventory)
    assert all((testing.ROOT / path).is_file() for path in inventory)
    with pytest.raises(ValueError):
        testing.partition(inventory, ["renamed.py"], "regression")
    project_tests = {
        f.relative_to(testing.ROOT).as_posix()
        for f in (testing.ROOT / "projects").glob("*/tests/**/test_*.py")
    }
    assert project_tests and project_tests <= regular


def test_local_kicad_tables_resolve():
    """Shared and board-local symbols and footprints must survive directory changes."""
    root = testing.ROOT / "projects"
    checked = []
    for table in root.glob("*/cad/**/*-lib-table"):
        for path in re.findall(
            r'\$\{KIPRJMOD\}/([^"]+)', table.read_text(encoding="utf8")
        ):
            target = (table.parent / path).resolve()
            assert target.is_relative_to(testing.ROOT) and target.exists(), (
                table,
                path,
            )
            checked.append(target)
    assert testing.ROOT / "libraries/kicad/BlueDog.pretty" in checked
