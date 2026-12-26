"""Check path selection and that scheduled benchmarks complete the inventory."""

import json
import os
import re
import subprocess

import pytest
import yaml
from tools import ci, testing


def test_retired_repository_paths_stay_out_of_the_index():
    """Catch reintroduced roots without rejecting local recovery files or nested examples."""
    retired = (
        "examples/",
        "experiments/",
        "reviews/",
        "projects/ais/",
        "projects/boat_assembly/",
        "projects/flow_stand/",
        "projects/hull/",
        "projects/power_distribution/",
        "projects/power_supervisor/",
        "projects/sailing/",
        "projects/servo/",
        "projects/swd/",
        "projects/wind/",
    )
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *retired], cwd=ci.ROOT
    )
    paths = [os.fsdecode(name) for name in tracked.split(b"\0") if name]
    assert not paths, f"Use the owners in AGENTS.md for these retired paths: {paths[:10]}"


@pytest.mark.parametrize(
    "path", ["docs/architecture.md", "projects/simulation/replay/live.jsx"]
)
def test_public_changes_build_the_site(path):
    """Require a tested site artifact for article or browser edits."""
    assert ci.plan([path]) == {
        "suite": "fast",
        "site": True,
        "hardware": False,
        "peripherals": False,
        "shore": False,
        "native": False,
        "focused": "",
    }


def test_hardware_checks_do_not_publish():
    """Keep prototype checks independent while honoring a mixed documentation edit."""
    assert ci.plan(["projects/test_equipment/flow_stand/firmware/src/main.cpp"]) == {
        "suite": "fast",
        "site": False,
        "hardware": True,
        "peripherals": False,
        "shore": False,
        "native": False,
        "focused": "",
    }
    assert ci.plan(["projects/vessel/actuation/servo/cad/S1/foo", "docs/energy.md"]) == {
        "suite": "fast",
        "site": True,
        "hardware": True,
        "peripherals": False,
        "shore": False,
        "native": False,
        "focused": "",
    }


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["libraries/sysml-python/src.py"],
        ["deleted", "docs/page.md"],
        ["tools/testing.py"],
    ],
)
def test_unknown_and_shared_changes_run_all_release_checks(paths):
    """Keep missing history and unknown files bounded without skipping release checks."""
    release = ci.plan(paths)
    assert release["suite"] == "fast"
    assert release["site"] and release["hardware"] and release["native"]
    assert release["peripherals"] and release["shore"]
    assert set(release["focused"].split()) == {
        ci.WIND,
        ci.SOLAR,
        ci.TWIN,
        ci.SCIENCE,
        ci.REACH,
        ci.REGION,
        ci.RUDDER,
        ci.COMMAND_BOUNDARY,
        *ci.ENDURANCE,
        *ci.TRIAL_INPUTS,
    }


@pytest.mark.parametrize("mode", ["nightly", "complete"])
def test_scheduled_runs_cover_all_domains(mode):
    """Run the whole inventory even if the last push only touched a guide."""
    assert ci.plan(["README.md"], **{mode: True}) == dict(
        suite="acceptance",
        site=True,
        native=True,
        hardware=True,
        peripherals=True,
        shore=True,
        focused="",
    )


@pytest.mark.parametrize(
    "path,hardware,native,focused",
    [
        ("projects/vessel/sensors/wind/cad/down/W1F-Tip.step", True, False, {ci.WIND, ci.TWIN}),
        ("projects/vessel/actuation/servo/analysis/steering.py", True, False, {ci.TWIN}),
        ("projects/vessel/actuation/servo/cad/Inertia.json", True, False, {ci.TWIN}),
        (
            "projects/vessel/assembly/analysis/production_load.py",
            True,
            False,
            {ci.TWIN},
        ),
        (
            "projects/vessel/assembly/analysis/pv1.py",
            False,
            False,
            {ci.SCIENCE, ci.TWIN, ci.SOLAR},
        ),
        ("libraries/autonomy/src/lib.rs", False, True, {ci.TWIN, ci.COMMAND_BOUNDARY}),
        (
            "projects/simulation/src/river/integrated.rs",
            False,
            True,
            {ci.TWIN, ci.WIND, ci.SOLAR, ci.BEAT},
        ),
        (
            "models/science/hull.sysml",
            False,
            False,
            {ci.SCIENCE, ci.TWIN, ci.WIND, ci.SOLAR, ci.RIG, ci.BEAT, *ci.ENDURANCE},
        ),
    ],
)
def test_affected_release_checks(path, hardware, native, focused):
    """A single installed input must refresh Pages even without a documentation edit."""
    selected = ci.plan([path])
    assert selected["suite"] == "fast" and selected["site"]
    assert selected["hardware"] == hardware and selected["native"] == native
    assert selected["focused"].split() == sorted(focused)
    assert focused <= set(testing.inventory())


@pytest.mark.parametrize(
    "path",
    [
        "Cargo.toml",
        "Cargo.lock",
        "libraries/boot/src/lib.rs",
        "projects/vessel/sensors/wind/firmware/src/board.rs",
        "projects/vessel/sensors/ais/firmware/Cargo.toml",
        "projects/vessel/actuation/servo/firmware/src/lib.rs",
        "projects/vessel/avionics/controller/firmware/src/lib.rs",
        "tools/peripherals/check.sh",
    ],
)
def test_peripheral_firmware_is_independent_of_web(path):
    """Port checks should run without pulling in a public build or full regression."""
    selected = ci.plan([path])
    assert (
        selected["suite"] == "fast" and selected["hardware"] and selected["peripherals"]
    )
    assert not selected["site"] and not selected["native"]
    assert selected["focused"] == ""


@pytest.mark.parametrize(
    "path",
    [
        "projects/vessel/sensors/wind/firmware/Cargo.toml",
        "projects/vessel/sensors/wind/firmware/src/lib.rs",
        "projects/vessel/sensors/wind/firmware/src/dsp.rs",
        "projects/vessel/sensors/wind/firmware/src/wire.rs",
        "projects/simulation/src/river/wind_head.rs",
    ],
)
def test_wind_library_reaches_simulated_head(path):
    """Both sailing hosts and the packaged station exercise the shared estimator."""
    plan = ci.plan([path])
    assert plan["native"] and plan["peripherals"] and plan["site"] and plan["shore"]
    assert {ci.WIND, ci.TWIN, ci.COMMAND_BOUNDARY} <= set(plan["focused"].split())


def test_reach_and_firmware_overlap():
    """Rebuild for installed inputs and run only the affected target checks."""
    reach = ci.plan(["evidence/course/hood-lyle/sources.json"])
    assert reach["site"] and set(reach["focused"].split()) == {
        ci.REACH,
        ci.REGION,
        ci.COMMAND_BOUNDARY,
    }
    for target in [
        "tools/boat_analysis/environment/region.py",
        "libraries/autonomy/src/columbia.rs",
    ]:
        selected = ci.plan([target])
        assert {ci.REACH, ci.REGION} <= set(selected["focused"].split())
        assert selected["native"] == target.endswith(".rs")
    assert not reach["peripherals"]
    replay = ci.plan(["projects/vessel/sensors/wind/firmware/wind.c"])
    assert replay["peripherals"] and replay["site"]
    assert ci.WIND in replay["focused"].split()


@pytest.mark.parametrize(
    "path",
    [
        "projects/vessel/assembly/analysis/sea_trials.py",
        "projects/vessel/assembly/analysis/service_record.py",
        "models/science/mission.sysml",
        "models/science/endurance.sysml",
        "models/analyses/installed-head-trial.sysml",
        "studies/steering/blank-fit.json",
    ],
)
def test_endurance_inputs_reach_both_checks(path):
    """Keep vehicle capability and decision checks on the same approved model."""
    selected = ci.plan([path])
    assert selected["site"] and selected["suite"] == "fast"
    assert set(ci.ENDURANCE) <= set(selected["focused"].split())


def test_affected_hull_inputs():
    """Select current and retained trial fixtures before publishing a changed input."""
    for module, inputs in ci.TRIAL_INPUTS.items():
        assert module in testing.inventory()
        for path in (module, *inputs):
            assert module in ci.plan([path])["focused"].split(), path
    for report in ("rig.json", "rig-rf.json"):
        data = json.loads((ci.ROOT / "projects/vessel/assembly/candidates/reference/cad" / report).read_bytes())
        for source in data["sources"]:
            assert ci.RIG in ci.plan([source])["focused"].split(), source
    assert ci.plan(["models/science/budget.sysml"])["hardware"]
    assert ci.plan(["docs/energy.md"])["focused"] == ""


def test_mixed_release_does_not_trigger_overnight_work():
    """Combine model, Rust, wind hardware and UI edits once, independent of order."""
    paths = [
        "models/science/hull.sysml",
        "models/science/solar.sysml",
        "projects/simulation/src/river/integrated.rs",
        "projects/vessel/assembly/candidates/reference/cad/Rudder/R1.sc",
        "projects/vessel/sensors/wind/cad/down/W1F-Tip.sc",
        "projects/simulation/replay/live.jsx",
        "evidence/course/hood-lyle/sources.json",
        "Cargo.lock",
    ]
    assert ci.plan(paths) == ci.plan(reversed(paths)) == ci.plan([])


@pytest.fixture(scope="module")
def workflow():
    """Read the shipped Actions job definitions without coercing the on key."""
    return yaml.load(
        (ci.ROOT / ".github/workflows/model-pages.yml").read_text(encoding="utf8"),
        Loader=yaml.BaseLoader,
    )


@pytest.mark.parametrize(
    "history,expected",
    [
        ("schedule", "false"),
        ("workflow_dispatch", "false"),
        ("push", "true"),
        ("other_sha", "true"),
        ("empty", "true"),
        ("error", "true"),
    ],
)
def test_nightly_history(workflow, tmp_path, history, expected):
    """Execute the real preflight with a stub for GitHub's filtered history."""
    shell = "bash" if os.name != "nt" else "C:/Program Files/Git/bin/bash.exe"
    if os.name == "nt" and not (ci.ROOT / shell).is_file():
        pytest.skip("Git Bash unavailable")
    script = workflow["jobs"]["nightly"]["steps"][0]["run"]
    stub = """
gh() {
    echo "$2" >> requests
    if [[ "$HISTORY" == error ]]; then return 1; fi
    if [[ "$HISTORY" == other_sha ]]; then echo old; fi
    if [[ "$2" == *"&event=$HISTORY&"* ]]; then echo "$GITHUB_SHA"; fi
}
"""
    subprocess.run(
        [shell, "-eo", "pipefail", "-c", stub + script],
        check=True,
        cwd=tmp_path,
        env=dict(
            os.environ,
            HISTORY=history,
            GITHUB_SHA="current",
            GITHUB_REPOSITORY="owner/repo",
            GITHUB_REF_NAME="main",
            GITHUB_OUTPUT="result",
            GITHUB_STEP_SUMMARY="summary",
        ),
    )
    assert (tmp_path / "result").read_text().strip() == f"run={expected}"
    for url in (tmp_path / "requests").read_text().splitlines():
        assert "model-pages.yml/runs?branch=main&" in url
        assert "&head_sha=current&status=success&" in url


def test_pages_workflow_keeps_full_checks_off_pushes(workflow):
    """Protect the event boundary independently of the path planner."""
    jobs = workflow["jobs"]
    assert jobs["nightly"]["if"] == "github.event_name == 'schedule'"
    assert jobs["build"]["needs"] == "nightly"
    assert "github.event_name != 'schedule'" in jobs["build"]["if"]
    assert "needs.nightly.outputs.run == 'true'" in jobs["build"]["if"]
    assert "needs.build.result == 'success'" in jobs["deploy"]["if"]
    assert all("!cancelled()" in jobs[name]["if"] for name in ("build", "deploy"))
    assert workflow["on"]["schedule"] == [{"cron": "23 7 * * *"}]
    steps = workflow["jobs"]["build"]["steps"]
    plan = next(step["run"] for step in steps if step.get("id") == "plan")
    assert "schedule|workflow_dispatch) python3 -m tools.ci --complete ;;" in plan
    assert any("cli numerics" in s.get("run", "") for s in steps)
    for command in (
        "cli evidence-check",
        "uv build ",
        "uv run pytest libraries/",
        "--keep-going",
    ):
        step = next(s for s in steps if command in s.get("run", ""))
        assert (
            step["if"]
            == "github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'"
        )
    public = next(s for s in steps if "twin-check.mjs" in s.get("run", ""))
    assert public["if"] == "steps.plan.outputs.site == 'true'"
    assert "check_public_site" in public["run"]
    assert "projects/shore/web/tests/pages.mjs" in public["run"]
    assert "steps.plan.outputs.shore" in public["run"]
    assert (
        "pages.mjs build/site build/analysis/browser/pages/commands commands"
        in public["run"]
    )
    assert "projects/shore/web/tests/experiments.mjs" in public["run"]
    assert "twin-check.mjs build/analysis/shore/research" in public["run"]
    assert "build/site/solar.html" not in public["run"]
    assert any(
        "npm ci" in s.get("run", "")
        and "projects/shore/web" in s["run"]
        and s.get("if") == "steps.plan.outputs.site == 'true'"
        for s in steps
    )
    assert "hood-lyle-check.mjs" in public["run"]
    station = next(
        s for s in steps if "projects.shore.gateway.prepare" in s.get("run", "")
    )
    assert station["if"] == "steps.plan.outputs.shore == 'true'"
    assert "cargo test --locked" in station["run"]
    assert "projects/shore/backend/tests/smoke.py" in station["run"]
    assert "projects/shore/backend/tests/fleet.py" in station["run"]
    assert "web/tests/clock.mjs" in station["run"]
    assert "web/tests/service.mjs" in station["run"]
    assert "--target wasm32-unknown-unknown" in station["run"]
    assert "gateway station backend" in station["run"]
    assert "rustup target add wasm32-unknown-unknown" in station["run"]
    quick = next(s for s in steps if "web/tests/fleet.mjs" in s.get("run", ""))
    assert "steps.plan.outputs.suite == 'fast'" in quick["if"]
    assert "steps.plan.outputs.site == 'true'" in quick["if"]
    assert "steps.plan.outputs.shore == 'true'" in quick["if"]
    nightly = next(s for s in steps if "tools/shore/fleet.sh" in s.get("run", ""))
    assert "projects/shore/web/tests/static.mjs" in nightly["run"]
    assert "projects/shore/backend/tests/hosted.mjs" in nightly["run"]
    assert "projects/shore/web/tests/gateway.mjs" in nightly["run"]
    assert nightly["if"] == (
        "github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'"
    )
    boards = next(s for s in steps if "tools/peripherals/check.sh" in s.get("run", ""))
    assert boards["if"] == "steps.plan.outputs.peripherals == 'true'"
    assert "tools.peripherals.vc1_probe" in boards["run"]
    thumb = next(s for s in steps if "tools.peripherals.u575_probe" in s.get("run", ""))
    assert "tools/peripherals/mailbox.sh" in thumb["run"]
    assert "tools/peripherals/queue.sh" in thumb["run"]
    assert "tools.peripherals.queue_probe" in thumb["run"]
    assert "uv run --locked python -m studies.steering.duty" in thumb["run"]
    assert "steps.plan.outputs.suite == 'acceptance'" in thumb["if"]
    assert "studies.steering.rehearsal" in nightly["run"]
    assert "--test capacity -- --ignored" in nightly["run"]

    for target in (
        "thumbv6m-none-eabi",
        "thumbv7em-none-eabihf",
        "thumbv8m.main-none-eabihf",
    ):
        assert target in boards["run"]
    assert "github.event_name == 'push'" in workflow["jobs"]["deploy"]["if"]


def test_portability_shares_the_nightly_decision(workflow):
    """Run the matrix once per eligible night and include its result in acceptance."""
    job = workflow["jobs"]["portability"]
    assert job["needs"] == "nightly"
    assert job["uses"] == "./.github/workflows/runtime-portability.yml"
    assert "continue-on-error" not in job
    assert "github.event_name == 'schedule'" in job["if"]
    assert "needs.nightly.outputs.run == 'true'" in job["if"]
    assert (
        "!cancelled()" in job["if"]
        and "github.event_name == 'workflow_dispatch'" in job["if"]
    )
    assert "push" not in job["if"] and "pull_request" not in job["if"]
    runtime = yaml.load(
        (ci.ROOT / job["uses"]).read_text(encoding="utf8"), Loader=yaml.BaseLoader
    )
    assert set(runtime["on"]) == {
        "workflow_call",
        "push",
        "pull_request",
        "workflow_dispatch",
    }


def test_no_module_dropped():
    """Require every project test and exact coverage by regression plus benchmarks."""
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
        for f in (testing.ROOT / "projects").glob("**/tests/**/test_*.py")
    }
    assert project_tests and project_tests <= regular


def test_local_kicad_tables_resolve():
    """Shared and board-local symbols and footprints must survive directory changes."""
    root = testing.ROOT / "projects"
    checked = []
    for table in root.glob("**/cad/**/*-lib-table"):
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


@pytest.mark.parametrize(
    "path",
    [
        "projects/shore/gateway/src/lib.rs",
        "projects/shore/station/src/application.rs",
        "models/science/command-boundary.sysml",
        "models/vehicle/architecture/interfaces.sysml",
        ci.COMMAND_BOUNDARY,
        "tools/shore/fleet.sh",
        "projects/shore/web/tests/station.mjs",
    ],
)
def test_shared_station_inputs_build_both_demos(path):
    """Rebuild public clients on changes to their shared Rust or JS sources."""
    plan = ci.plan([path])
    assert plan["shore"] and plan["site"] and not plan["peripherals"]
    assert ci.COMMAND_BOUNDARY in plan["focused"].split()
    assert ci.COMMAND_BOUNDARY in testing.inventory()
    private = ci.plan(["projects/shore/backend/Cargo.toml"])
    assert private["shore"] and not private["site"]
    assert ci.COMMAND_BOUNDARY in private["focused"].split()
    assert ci.plan([path, "docs/architecture.md"])["site"]
    assert ci.plan(["libraries/autonomy/src/region.rs"])["shore"]
    assert ci.plan(["projects/simulation/src/river/loiter.rs"])["shore"]
    assert ci.plan(["models/science/updates.sysml"])["shore"]
    assert (
        ci.RUDDER in ci.plan(["projects/vessel/assembly/candidates/reference/cad/Rudder/R1.sc"])["focused"].split()
    )
    assert ci.RUDDER in testing.inventory()


@pytest.mark.parametrize(
    "path",
    [
        "libraries/autonomy/src/lib.rs",
        "projects/simulation/Cargo.toml",
        "projects/simulation/build.rs",
    ],
)
def test_vessel_firmware_tracks_sailing_inputs(path):
    """The inhibited U575 bench depends on the shared controller."""
    plan = ci.plan([path])
    assert plan["site"] and plan["peripherals"] and plan["native"]


def test_drive_release_scope(workflow):
    """Exercise the drive checks exactly once on a focused hardware change."""
    assert ci.SHAFTS in testing.inventory()
    steps = [s for job in workflow["jobs"].values() for s in job.get("steps", [])]
    matching = [s for s in steps if "projects/vessel/actuation/servo/tests" in s.get("run", "")]
    assert len(matching) == 1 and "hardware" in matching[0]["if"]
    plan = ci.plan([ci.SHAFTS])
    assert plan["site"] and plan["hardware"]
    assert plan["focused"] == ci.TWIN


def test_brand_changes_cover_public_and_station_artwork():
    """Keep the article, standalone simulator and local shoreline UI aligned."""
    plan = ci.plan(["brand/ink/blue-dog-small-white.svg"])
    assert plan["site"] and plan["shore"]
    assert not plan["hardware"] and not plan["peripherals"]
