"""Prepare, solve and replay the model through one repository command."""

import argparse


def main():
    """Dispatch repository preparation, analysis, study, and evidence commands.

    Subcommands load their implementation lazily so help and unrelated utilities
    do not start native services or expensive numerical dependencies."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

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
    install_parser = commands.add_parser("install")
    install_parser.add_argument(
        "--source", help="Local OpenSysML Git checkout for an unpublished revision"
    )
    commands.add_parser(
        "passage", help="Compare SC-01 access to the reach and protected return"
    )
    for name in ("validate", "prepare", "audit"):
        commands.add_parser(
            name, help=f"{name.capitalize()} the SC-01 model and studies"
        )
    commands.add_parser("evidence-check")
    commands.add_parser("numerics", help="Generate current native numerical adapters")
    args = parser.parse_args()
    if args.command in ("prepare", "validate", "audit"):
        from .science import science_files, main as science
        from .model.runtime import validate

        validate(science_files())
        validate()
        print("SC-01 model validation passed. Physical qualification remains open.")
        if args.command != "validate":
            science()
        return
    if args.command == "numerics":
        from sysml_python import Project
        from .model.install import ROOT, binary_path

        Project(ROOT / "pyproject.toml", executable=binary_path()).prepare()
    elif args.command == "passage":
        from .science import self_deployment

        self_deployment()
    elif args.command == "science":
        from .science import main as science

        science()
    elif args.command == "hull":
        from .hull_study import run as study_hull

        study_hull(args)
    elif args.command == "install":
        from .model.install import main as install

        install(args.source)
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


if __name__ == "__main__":
    main()
