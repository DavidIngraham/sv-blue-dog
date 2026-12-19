"""Bounded test feedback with isolated services and one publication build per run."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FILTERS = {
    "fast": "not integration and not publication",
    "model": "not publication",
    "tooling": "",
    "publication": "",
    "acceptance": "",
    "regression": "",
    "benchmarks": "",
    "focused": "",
}


def inventory(root=ROOT):
    """Return the unique test-module paths declared by the project's pytest config."""
    config = tomllib.loads((root / "pyproject.toml").read_text())
    modules = []
    for name in config["tool"]["pytest"]["ini_options"]["testpaths"]:
        path = root / name
        modules.extend(sorted(path.rglob("test_*.py")) if path.is_dir() else [path])
    if not modules or len(modules) != len(set(modules)):
        raise ValueError("Expected a nonempty, unique regression inventory")
    return [path.relative_to(root).as_posix() for path in modules]


def partition(modules, benchmarks, suite):
    """Split the full inventory without dropping new modules or hiding stale entries."""
    if not benchmarks or not set(benchmarks) <= set(modules):
        raise ValueError(
            "Benchmark list must match the configured acceptance inventory"
        )
    return [m for m in modules if (m in benchmarks) == (suite == "benchmarks")]


def selectors(values, root=ROOT):
    """Expand checkout-local files, directories, or node IDs into normalized selectors.

    Reject missing paths, paths outside the checkout, and empty directories so a
    mistyped selection cannot accidentally invoke pytest's default full inventory."""
    result = []
    for value in values:
        filename, *node = value.split("::", 1)
        path = (root / filename).resolve()
        if not path.is_relative_to(root.resolve()) or not path.exists():
            raise ValueError("Test selection must exist inside this checkout: " + value)
        paths = sorted(path.rglob("test_*.py")) if path.is_dir() else [path]
        if not paths:
            raise ValueError("No test modules found in selection: " + value)
        result.extend(
            p.relative_to(root).as_posix() + ("::" + node[0] if node else "")
            for p in paths
        )
    return list(dict.fromkeys(result))


def stop_process(process):
    """Terminate only the process tree created for this test command."""
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            process.kill()
    finally:
        if os.name != "nt":
            # A parent can exit before a descendant that ignores SIGTERM.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait()


def run_command(command, log_path, environment, timeout, *, cwd=ROOT):
    """Run an isolated subprocess tree and capture combined output in a log.

    Return its exit code, or 124 after the timeout in seconds. Cancellation and
    errors terminate the owned process tree before propagating to the caller."""
    options = (
        {"start_new_session": True}
        if os.name != "nt"
        else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    )
    with Path(log_path).open("w") as log:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            **options,
        )
        try:
            return process.wait(timeout=max(0.01, timeout))
        except subprocess.TimeoutExpired:
            stop_process(process)
            log.write("\nTest command exceeded its time budget.\n")
            return 124
        except BaseException:
            stop_process(process)
            raise


def junit_counts(path):
    """Sum test, failure, error, and skip counts from a JUnit report if present."""
    totals = dict(tests=0, failures=0, errors=0, skipped=0)
    if Path(path).exists():
        for suite in ET.parse(path).getroot().iter("testsuite"):
            for key in totals:
                totals[key] += int(suite.get(key, 0))
    return totals


def main(argv=None):
    """Run the selected suite within its time budget and return a process exit code.

    Each invocation owns a result directory and may share one verified site build.
    Interrupted or incomplete selections remain explicit in the saved summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        help="Files, directories or pytest node IDs for focused checks",
    )
    parser.add_argument("--suite", choices=tuple(k for k in FILTERS if k != "focused"))
    parser.add_argument(
        "--list",
        action="store_true",
        help="Collect and list the exact selected tests without running them",
    )
    parser.add_argument(
        "--budget-seconds",
        type=float,
        help="Total wall-clock limit, including collection and site building",
    )
    parser.add_argument(
        "--module-timeout",
        type=float,
        help="Override the configured per-module budget for this run",
    )
    parser.add_argument(
        "--keep-going",
        action="store_true",
        help="Collect further failures instead of stopping at the first",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "build/test-results")
    args = parser.parse_args(argv)
    suite = args.suite or ("focused" if args.paths else "fast")
    policy = json.loads((ROOT / "tools/test-suites.json").read_text())
    budget = (
        args.budget_seconds
        if args.budget_seconds is not None
        else policy["suiteBudgetsSeconds"][suite]
    )
    if budget <= 0 or (args.module_timeout is not None and args.module_timeout <= 0):
        parser.error("Time budgets must be positive")
    if args.paths:
        selected = args.paths
    elif suite == "fast":
        selected = policy["fast"]
    elif suite == "model":
        selected = ["tests/model"]
    elif suite == "tooling":
        selected = [
            *(path for path in inventory() if not path.startswith("tests/model/")),
            "libraries/sysml-python/tests",
            "libraries/opensysml-python-extensions/tests",
        ]
    elif suite == "publication":
        selected = ["tests/tooling/publishing"]
    elif suite in ("regression", "benchmarks"):
        selected = partition(inventory(), policy["benchmarks"], suite)
    else:
        selected = inventory()
    selected = selectors(selected)
    args.output.mkdir(parents=True, exist_ok=True)
    run = Path(
        tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=args.output)
    )
    (args.output / "latest.json").write_text(
        json.dumps({"run": str(run)}, indent=2) + "\n"
    )
    environment = dict(os.environ, BLUEDOG_TEST_RUN=str(run))
    from tools.boat_analysis.model.install import binary_path

    environment["OPENSYSML_BINARY"] = str(binary_path())
    environment.pop("BLUEDOG_TEST_COLLECTION", None)
    environment.setdefault("GOMEMLIMIT", "3GiB")
    environment.setdefault("GOGC", "50")
    marker = ["-m", FILTERS[suite]] if FILTERS[suite] else []
    started = time.monotonic()
    rows = []
    summary = dict(
        suite=suite,
        status="collecting",
        budgetSeconds=budget,
        selectedTests=0,
        modules=rows,
        publicationBuilds=0,
        selectionComplete=False,
    )
    current = None

    def save():
        summary["seconds"] = round(time.monotonic() - started, 3)
        site = run / "site.json"
        if site.exists():
            summary["publication"] = json.loads(site.read_text())
            summary["publicationBuilds"] = summary["publication"]["builds"]
        (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        (run / "results.json").write_text(json.dumps(rows, indent=2) + "\n")

    previous_handler = signal.signal(
        signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt())
    )
    save()
    try:
        collection = run / "collection.json"
        collect_environment = dict(environment, BLUEDOG_TEST_COLLECTION=str(collection))
        code = run_command(
            [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "tools.test_collection",
                *selected,
                "--collect-only",
                "-q",
                *marker,
            ],
            run / "collection.log",
            collect_environment,
            budget,
        )
        if code or not collection.exists():
            summary["status"] = (
                "budget-exceeded" if code == 124 else "collection-failed"
            )
            print((run / "collection.log").read_text()[-4000:], flush=True)
            return code or 1
        nodeids = json.loads(collection.read_text())
        modules = list(dict.fromkeys(node.split("::", 1)[0] for node in nodeids))
        summary.update(
            selectedTests=len(nodeids), selectedModules=len(modules), status="running"
        )
        print(
            f"{suite}: {len(nodeids)} tests in {len(modules)} modules; budget {budget:g}s; {run}",
            flush=True,
        )
        if args.list:
            print("\n".join(nodeids))
            summary["status"] = "collected"
            return 0
        for name in modules:
            remaining = budget - (time.monotonic() - started)
            if remaining <= 0:
                summary["status"] = "budget-exceeded"
                return 124
            slug = name.removesuffix(".py").replace("/", "__")
            log = run / (slug + ".log")
            xml = run / (slug + ".xml")
            targets = [
                target for target in selected if target.split("::", 1)[0] == name
            ]
            if not targets:
                raise ValueError(
                    "Collected module has no matching requested selector: " + name
                )
            module_budget = (
                args.module_timeout
                if args.module_timeout is not None
                else policy["moduleBudgetsSeconds"].get(name, 300)
            )
            current = dict(module=name, status="running", budgetSeconds=module_budget)
            rows.append(current)
            save()
            print("START " + name, flush=True)
            module_started = time.monotonic()
            command = [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "tools.test_collection",
                *targets,
                "-q",
                *marker,
                "--durations=30",
                "--junitxml=" + str(xml),
            ]
            if not args.keep_going:
                command.append("-x")
            code = run_command(command, log, environment, min(remaining, module_budget))
            current.update(
                exitCode=code,
                status="passed" if code == 0 else "failed",
                seconds=round(time.monotonic() - module_started, 3),
                **junit_counts(xml),
            )
            save()
            print(json.dumps(current), flush=True)
            if code:
                print(log.read_text()[-4000:], flush=True)
                if code == 124:
                    summary["status"] = "budget-exceeded"
                    return 124
                if not args.keep_going:
                    summary["status"] = "failed"
                    return code
        if (run / "site.json").exists():
            from tools.test_artifacts import shared_site

            shared_site(run)
        summary["selectionComplete"] = sum(row["tests"] for row in rows) == len(nodeids)
        summary["status"] = (
            "passed"
            if all(row["exitCode"] == 0 for row in rows)
            and summary["selectionComplete"]
            else "failed"
        )
        return int(summary["status"] != "passed")
    except KeyboardInterrupt:
        if current is not None and current["status"] == "running":
            current["status"] = "interrupted"
        summary["status"] = "interrupted"
        print("Stopped test run; partial results retained at " + str(run), flush=True)
        return 130
    except Exception as error:
        summary.update(status="failed", error=str(error))
        print(str(error), file=sys.stderr, flush=True)
        return 1
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        save()
        print(
            f"{summary['status']}: {summary['seconds']:.1f}s; {summary['publicationBuilds']} publication builds",
            flush=True,
        )


if __name__ == "__main__":
    raise SystemExit(main())
