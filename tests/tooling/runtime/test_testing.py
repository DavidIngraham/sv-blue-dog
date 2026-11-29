"""Fast checks for test isolation, artifact freshness, budgets and result coverage."""

import json
import os
from pathlib import Path
import sys
import time
import pytest
from tools import testing
from tools.test_artifacts import shared_site


def test_publication_is_built_once_per_run(tmp_path):
    calls = []

    def build(path):
        calls.append(path)
        path.mkdir()
        (path / "index.html").write_text("complete")

    first = shared_site(
        tmp_path / "run-one", identity=lambda: "source-one", builder=build
    )
    assert (
        shared_site(tmp_path / "run-one", identity=lambda: "source-one", builder=build)
        == first
    )
    shared_site(tmp_path / "run-two", identity=lambda: "source-one", builder=build)
    assert len(calls) == 2
    assert json.loads((tmp_path / "run-one/site.json").read_text())["builds"] == 1


def test_publication_rejects_input_changes_and_output_damage(tmp_path):
    def build(path):
        path.mkdir()
        (path / "index.html").write_text("complete")

    output = shared_site(tmp_path, identity=lambda: "initial", builder=build)
    with pytest.raises(ValueError, match="inputs changed"):
        shared_site(tmp_path, identity=lambda: "changed", builder=build)
    (output / "index.html").write_text("tampered")
    with pytest.raises(ValueError, match="output was modified"):
        shared_site(tmp_path, identity=lambda: "initial", builder=build)


def test_failed_build_is_not_repeated_by_each_module(tmp_path):
    calls = []

    def build(path):
        calls.append(path)
        raise RuntimeError("deliberate rendering error")

    with pytest.raises(RuntimeError, match="deliberate"):
        shared_site(tmp_path, identity=lambda: "initial", builder=build)
    with pytest.raises(ValueError, match="failed earlier"):
        shared_site(tmp_path, identity=lambda: "initial", builder=build)
    assert len(calls) == 1


def test_changes_during_build_are_not_accepted(tmp_path):
    identity = ["initial"]

    def build(path):
        path.mkdir()
        (path / "index.html").write_text("rendered from mixed inputs")
        identity[0] = "changed"

    with pytest.raises(ValueError, match="changed while building"):
        shared_site(tmp_path, identity=lambda: identity[0], builder=build)
    assert json.loads((tmp_path / "site.json").read_text())["status"] == "failed"


def test_timeout_terminates_owned_command(tmp_path):
    code = testing.run_command(
        [sys.executable, "-c", "import time; time.sleep(20)"],
        tmp_path / "timeout.log",
        dict(os.environ),
        0.1,
    )
    assert code == 124
    assert "time budget" in (tmp_path / "timeout.log").read_text()


def test_selector_keeps_node_and_rejects_escape(tmp_path):
    (tmp_path / "test_example.py").write_text("")
    assert testing.selectors(["test_example.py::test_one"], tmp_path) == [
        "test_example.py::test_one"
    ]
    with pytest.raises(ValueError, match="inside this checkout"):
        testing.selectors(["../outside.py"], tmp_path)
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError, match="No test modules"):
        testing.selectors(["empty"], tmp_path)


def test_run_records_incomplete_coverage_after_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(testing, "selectors", lambda values: values)
    calls = []

    def run(command, log, environment, timeout):
        calls.append(command)
        Path(log).write_text("deliberate failure")
        if "--collect-only" in command:
            Path(environment["BLUEDOG_TEST_COLLECTION"]).write_text(
                json.dumps(["tests/a.py::test_one", "tests/b.py::test_two"])
            )
            return 0
        xml = next(
            arg.split("=", 1)[1] for arg in command if arg.startswith("--junitxml=")
        )
        Path(xml).write_text(
            '<testsuites><testsuite tests="1" failures="1" errors="0" skipped="0"/></testsuites>'
        )
        return 1

    monkeypatch.setattr(testing, "run_command", run)
    assert testing.main(["tests/a.py", "tests/b.py", "--output", str(tmp_path)]) == 1
    summary = json.loads(
        (
            Path(json.loads((tmp_path / "latest.json").read_text())["run"])
            / "summary.json"
        ).read_text()
    )
    assert summary["status"] == "failed" and not summary["selectionComplete"]
    assert len(summary["modules"]) == 1 and summary["selectedTests"] == 2
    assert len(calls) == 2


def test_interrupt_is_explicit_and_keeps_partial_results(tmp_path, monkeypatch):
    monkeypatch.setattr(testing, "selectors", lambda values: values)

    def run(command, log, environment, timeout):
        if "--collect-only" in command:
            Path(environment["BLUEDOG_TEST_COLLECTION"]).write_text(
                json.dumps(["tests/a.py::test_one"])
            )
            return 0
        raise KeyboardInterrupt

    monkeypatch.setattr(testing, "run_command", run)
    assert testing.main(["tests/a.py", "--output", str(tmp_path)]) == 130
    run = Path(json.loads((tmp_path / "latest.json").read_text())["run"])
    summary = json.loads((run / "summary.json").read_text())
    assert summary["status"] == "interrupted" and not summary["selectionComplete"]
    assert summary["modules"][0]["status"] == "interrupted"


@pytest.mark.skipif(os.name == "nt", reason="POSIX process-group regression")
def test_timeout_also_stops_descendant_ignoring_termination(tmp_path):
    pid_file = tmp_path / "child.pid"
    child = (
        "import os,signal,time; from pathlib import Path; signal.signal(signal.SIGTERM,signal.SIG_IGN); Path("
        + repr(str(pid_file))
        + ").write_text(str(os.getpid())); time.sleep(30)"
    )
    parent = (
        "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',"
        + repr(child)
        + "]); time.sleep(30)"
    )
    assert (
        testing.run_command(
            [sys.executable, "-c", parent], tmp_path / "tree.log", dict(os.environ), 1
        )
        == 124
    )
    assert pid_file.exists(), "Descendant must have started before timeout"
    pid = int(pid_file.read_text())
    for _ in range(50):
        stat = Path(f"/proc/{pid}/stat")
        if not stat.exists() or stat.read_text().split()[2] == "Z":
            break
        time.sleep(0.01)
    else:
        pytest.fail("Timed-out command left a running descendant")
