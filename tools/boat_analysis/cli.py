"""Prepare, solve and replay the model through one repository command."""

import argparse
import importlib


def main():
    """Dispatch repository preparation, analysis, study, and evidence commands.

    Subcommands load their implementation lazily so help and unrelated utilities
    do not start native services or expensive numerical dependencies."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    from .sailing_navigation import arguments

    commands.add_parser("science", help="Run SC-01, the active science mission")
    hull = commands.add_parser("hull", help="Screen and export an SC-01 H1 hull")
    hull.add_argument(
        "--index",
        type=int,
        choices=(-1, 0, 1),
        nargs=3,
        default=(0, 0, 0),
        metavar=("BEAM", "SPAN", "SWEEP"),
    )
    hull.add_argument("--grid", action="store_true")
    hull.add_argument("--cad", action="store_true")
    hull.add_argument(
        "--chassis",
        action="store_true",
        help="Export C1 printed parts and pump/lab fit study in SolidCraft",
    )
    hull.add_argument(
        "--ticks", nargs="+", choices=("straight", "rough", "beat", "step", "rest")
    )
    hull.add_argument("--step-ms", type=int, choices=(5, 10, 20), default=10)
    hull.add_argument("--seed", type=int, default=6521)
    hull.add_argument("--output")
    arguments(
        commands.add_parser("sail", help="Replay the NR-01 reference control loop")
    )
    feedback = commands.add_parser(
        "wing-feedback",
        help="Assess the V1 navigation wing-actuator comparison in OpenSysML",
    )
    feedback.add_argument(
        "--count", type=int, help="Weather seeds per block (default 1)"
    )
    feedback.add_argument(
        "--seed", type=int, help="First of three disjoint seed streams"
    )
    feedback.add_argument("--workers", type=int, help="Rust workers (default 4)")
    feedback.add_argument("--output", help="New evidence directory")
    feedback.add_argument(
        "--reassess",
        help="Check a previous wing-feedback directory without rerunning physics",
    )
    install_parser = commands.add_parser("install")
    install_parser.add_argument(
        "--source", help="Local OpenSysML Git checkout for an unpublished revision"
    )
    commands.add_parser(
        "passage", help="Compare SC-01 access to the reach and protected return"
    )
    for name in ("validate", "prepare", "audit"):
        command = commands.add_parser(
            name,
            help=f"{name.capitalize()} SC-01 (default) or the combined study workspace",
        )
        command.add_argument(
            "--scope",
            choices=("science", "combined"),
            default="science",
            help="Use combined for archived numerical exports or the historical resistance audit",
        )
    for name in ("recovery", "pitch", "evidence-check"):
        commands.add_parser(name)
    record = commands.add_parser(
        "record", help="Execute cases into native AnalysisRecords evidence"
    )
    record.add_argument("--case", action="append", required=True, dest="cases")
    record.add_argument("--output", required=True)
    study = commands.add_parser(
        "study", help="Validate and execute a declarative native-analysis study"
    )
    study.add_argument("config", nargs="?", help="YAML study configuration")
    study.add_argument(
        "--schema", action="store_true", help="Print the versioned JSON Schema"
    )
    study.add_argument(
        "--output", help="Write the orchestration report or schema as JSON"
    )
    solve = commands.add_parser("solve")
    solve.add_argument("--budget", type=int, default=40)
    solve.add_argument("--resume", action="store_true")
    solve.add_argument("--resolution", type=int, default=12)
    solve.add_argument(
        "--route-profile", choices=["challenge", "all-season"], default="challenge"
    )
    continuation = commands.add_parser("continue-sizing")
    continuation.add_argument("--target", type=float, default=1.2)
    continuation.add_argument("--step", type=float, default=0.2)
    continuation.add_argument("--minimum-step", type=float, default=0.025)
    continuation.add_argument("--budget", type=int, default=60)
    continuation.add_argument("--extensions", type=int, default=2)
    continuation.add_argument("--seed-run", default="2026-10-12-appendage-credibility")
    for search_parser in (solve, continuation):
        search_parser.add_argument(
            "--allocation-study",
            action="store_true",
            help="Allow conditional sizing with open installation records",
        )
    operating = commands.add_parser("operating")
    operating.add_argument("--budget", type=int, default=70)
    replay = commands.add_parser("replay")
    replay.add_argument("--budget", type=int, default=35)
    replay.add_argument("--workers", type=int, default=3)
    replay.add_argument(
        "--scenarios",
        nargs="+",
        default=[
            "nominal",
            "construction",
            "aerodynamic",
            "hydrodynamic",
            "energy",
            "combined",
        ],
    )
    args = parser.parse_args()
    if args.command in ("prepare", "validate", "audit") and args.scope == "science":
        from .science import science_files, main as science
        from .model.runtime import validate

        validate(science_files())
        print("SC-01 model validation passed. Physical qualification remains open.")
        if args.command != "validate":
            science()
        return
    if args.command == "passage":
        from .science import self_deployment

        self_deployment()
    elif args.command == "science":
        from .science import main as science

        science()
    elif args.command == "hull":
        from .hull_study import run as study_hull

        study_hull(args)
    elif args.command == "sail":
        from .sailing_navigation import run

        run(args)
    elif args.command == "wing-feedback":
        from .wing_feedback import run

        run(args)
    elif args.command == "install":
        from .model.install import main as install

        install(args.source)
    elif args.command == "validate":
        from .model.runtime import validate

        validate()
        print("Model validation passed; this is not physical verification.")
    elif args.command == "record":
        from .model.runtime import record_analyses

        print(record_analyses(args.cases, args.output))
    elif args.command == "study":
        import json
        from pathlib import Path
        from .studies.config import StudyConfig
        from .studies.runner import run_study, StudyExecutionError, StudyObjectivesError

        failed = None
        if args.schema:
            report = StudyConfig.model_json_schema()
        else:
            if args.config is None:
                parser.error("study requires a YAML configuration or --schema")
            try:
                report = run_study(args.config)
            except (StudyExecutionError, StudyObjectivesError) as error:
                report = error.report
                failed = str(error)
            except (ValueError, OSError) as error:
                parser.error(str(error))
        rendered = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.output:
            output = Path(args.output).resolve()
            from .model.runtime import model_files

            protected = {path.resolve() for path in model_files()}
            if args.config:
                protected.add(Path(args.config).resolve())
            if output in protected:
                parser.error(
                    "Study output must not overwrite its configuration or an input model"
                )
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered, encoding="utf-8")
            print(output)
        else:
            print(rendered, end="")
        if failed is not None:
            import sys

            print(failed, file=sys.stderr)
            raise SystemExit(1)
    elif args.command == "prepare":
        from .model.runtime import ROOT, validate

        (ROOT / ".tools").mkdir(exist_ok=True)
        validate()
        from sysml_python import Project
        from .model.install import binary_path

        Project(ROOT / "pyproject.toml", executable=binary_path()).prepare()
        from .model.preparation import prepare_mass, prepare_operating

        prepare_mass()
        print("Prepared mass reference evidence", flush=True)
        prepare_operating()
        print("Prepared operating reference evidence", flush=True)
        for name in ("hydrostatics", "resistance", "uncertainty"):
            importlib.import_module(f"tools.boat_analysis.model.{name}").prepare()
            print(f"Prepared {name}", flush=True)
    elif args.command == "solve":
        from .optimization.search import run

        run(
            args.budget,
            args.resume,
            args.resolution,
            args.route_profile,
            allocation_study=args.allocation_study,
        )
    elif args.command == "continue-sizing":
        from .optimization.continuation import run

        run(
            args.target,
            args.step,
            args.minimum_step,
            args.budget,
            args.extensions,
            args.seed_run,
            allocation_study=args.allocation_study,
        )
    elif args.command == "operating":
        from .optimization.operating import run

        run(args.budget)
    elif args.command == "replay":
        from .optimization.replay import run

        run(args.scenarios, args.budget, args.workers)
    elif args.command == "evidence-check":
        from .evidence.records import verify_run_sources
        from .model.runtime import ROOT
        import json

        # Aerodynamic evidence has its own schema and validator.
        manifests = [
            p
            for p in (ROOT / "evidence/runs").glob("*/manifest.json")
            if {"files", "sourceRevision"} <= json.loads(p.read_text()).keys()
        ]
        count = sum(verify_run_sources(p.parent) for p in manifests)
        print(f"Verified {count} archived source hashes.")
    else:
        module = {
            "recovery": "recovery",
            "pitch": "pitch",
            "audit": "resistance_audit",
        }[args.command]
        importlib.import_module(f"tools.boat_analysis.optimization.{module}").run()


if __name__ == "__main__":
    main()
