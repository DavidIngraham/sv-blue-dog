"""Probe the pinned public API against this checkout without changing its model.

Run with an installed matching OpenSysML Python client and pass the stock
sysml-grpc executable. The JSON is software capability evidence, not physical
verification. All model inputs are inline snapshots of the selected checkout;
the external runtime's installation directory supplies no boat model files.
"""

import argparse
import dataclasses
import hashlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def encode(value):
    """Serialize native result records without interpreting their verdicts."""
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    if type(value).__module__.startswith("opensysml"):
        names = set(getattr(value, "__dict__", {}))
        for cls in type(value).__mro__:
            names.update(getattr(cls, "__slots__", ()))
        names.update(
            name
            for name in (
                "holds",
                "evaluated",
                "error",
                "kind",
                "status",
                "condition",
                "element_id",
                "question",
                "engine",
                "strength",
                "bounds",
                "supported",
                "valid",
                "satisfied",
            )
            if isinstance(getattr(type(value), name, None), property)
        )
        fields = {
            name: getattr(value, name)
            for name in sorted(names)
            if not name.startswith("_")
        }
        if fields:
            return fields
    return str(value)


def main():
    """Record successful and failed probes, preserving actual runtime identity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    pin = json.loads((root / "tools/boat_analysis/model/opensysml.json").read_text())
    version = subprocess.check_output([str(args.binary), "-version"], text=True)
    if pin["commit"] not in version:
        raise SystemExit("Runtime does not report the pinned commit")
    os.environ["OPENSYSML_BINARY"] = str(args.binary)
    import opensysml

    if opensysml.__version__ != pin["version"].removeprefix("v"):
        raise SystemExit("Python client version differs from the pin")
    sys.path.insert(0, str(root))
    from tools.failure_analysis.library import files

    paths = [*sorted((root / "models").rglob("*.sysml")), *files()]
    paths += [
        root / "tools/publishing/reference.sysml",
        root / "tests/fixtures/shared-acceptance.sysml",
    ]
    sources = [(str(p), p.read_text(encoding="utf-8")) for p in paths]
    report = {
        "date": "2026-11-27",
        "checkout": str(root),
        "runtimeVersion": version,
        "runtimeSha256": hashlib.sha256(args.binary.read_bytes()).hexdigest(),
        "clientVersion": opensysml.__version__,
        "clientPath": opensysml.__file__,
        "sourceHashes": {
            str(p.relative_to(root)): hashlib.sha256(t.encode()).hexdigest()
            for p, (_, t) in zip(paths, sources)
        },
        "driverSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "probes": {},
    }

    def probe(name, call):
        started = time.monotonic()
        try:
            result = {"completed": True, "result": call()}
        except Exception as error:
            result = {
                "completed": False,
                "errorType": type(error).__name__,
                "error": str(error),
            }
        result["seconds"] = time.monotonic() - started
        report["probes"][name] = result
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, default=encode, indent=2) + "\n")
        print(
            name,
            "completed" if result["completed"] else result["errorType"],
            flush=True,
        )
        return result.get("result")

    with opensysml.connect(version=pin["version"]) as connection:
        report["serverInfo"] = encode(connection.server_info())
        report["engines"] = encode(connection.list_engines())
        report["signatures"] = {
            name: str(inspect.signature(getattr(opensysml.Model, name)))
            for name in (
                "query",
                "run_document_query",
                "calc",
                "run_analysis",
                "verify_requirement",
                "validate_instance",
                "self_check",
                "execute_action",
                "check_action",
                "check_state_machine",
                "run_sweep",
                "record_run",
                "compare_results",
            )
        }
        started = time.monotonic()
        model = connection.parse_sources(sources, strict=True)
        report["parseSeconds"] = time.monotonic() - started
        report["modelHash"] = model.hash
        report["diagnostics"] = [str(d) for d in model.diagnostics]
        print("Current checkout parsed", flush=True)
        probe(
            "native_coverage",
            lambda: model.run_document_query("BlueDogAudit::Coverage"),
        )
        probe(
            "native_derivations",
            lambda: model.run_document_query("BlueDogAudit::Derivations"),
        )
        probe(
            "energy_typed_analysis",
            lambda: model.run_analysis(
                "BlueDog::Analyses::Energy::SustainedOperation",
                subject="BlueDog::Configurations::Examples::Energy::campaign",
            ),
        )
        good = dict(
            creditedAllowablePa=20e6, qualifiedAllowablePa=25e6, evidenceAccepted=True
        )
        for name, inputs in (
            ("pass", good),
            ("missing", {}),
            ("fail", good | {"evidenceAccepted": False}),
            ("repeat_pass", good),
        ):
            probe(
                "requirement_" + name,
                lambda inputs=inputs: model.verify_requirement(
                    "SharedAcceptanceTests::WetCouponStrength", named_arguments=inputs
                ),
            )
        probe(
            "ordinary_attributes_as_arguments",
            lambda: model.verify_requirement(
                "BlueDog::Requirements::Structure::WetCouponStrength",
                named_arguments=good,
            ),
        )
        probe(
            "inherited_members",
            lambda: [
                {
                    "id": s.id,
                    "direction": s.metadata.get("direction"),
                    "inherited": getattr(s, "inherited", None),
                }
                for s in model["SharedAcceptanceTests::WetCouponStrength"].members(
                    inherited=True
                )
            ],
        )
        probe(
            "unsupported_property",
            lambda: model[
                "BlueDog::Verification::Requirements::ResetRecoveryVerification"
            ].property("objective"),
        )
        probe(
            "native_property",
            lambda: model["BlueDog::Analyses::Energy::SustainedOperation"].property(
                "subjectParameter"
            ),
        )
        probe(
            "planned_verification",
            lambda: model.run_analysis(
                "BlueDog::Verification::Requirements::EnergyAwarenessVerification"
            ),
        )
        probe(
            "parameterized_calculation",
            lambda: model.calc(
                "BlueDog::Architecture::Interfaces::ObservationUsable",
                [
                    True,
                    True,
                    True,
                    *[
                        model.eval(x, context_symbol_id="SI")
                        for x in ("9 [s]", "10 [s]", "1 [s]")
                    ],
                ],
            ),
        )
        sources_for_probe = """package Probe {
            private import ScalarValues::*;
            part def Vessel { attribute mass : Real = 5;
                assert constraint positive { mass > 0 }
            }
            part vessel : Vessel;
            analysis sample { out x : Real = 42; assert constraint { x > 0 } }
            action def Gate { in allowed : Boolean; out enabled : Boolean;
                assign enabled := allowed;
            }
        }"""
        tiny = connection.parse_sources(
            [("probe.sysml", sources_for_probe)], strict=True
        )
        probe(
            "whole_object_validation", lambda: tiny.validate_instance("Probe::vessel")
        )
        probe(
            "bounded_behavior_check",
            lambda: tiny.check_action(
                "Probe::Gate",
                inputs={"allowed": False},
                diverge=["enabled"],
                states=100,
                depth=20,
                timeout=5,
            ),
        )
        probe("reflective_self_check", lambda: tiny.self_check())
        recording = probe(
            "native_record_run",
            lambda: tiny.record_run("Probe::sample", into="ProbeRecords"),
        )
        if recording is not None:
            probe(
                "record_readback",
                lambda: (
                    connection.parse_sources(
                        [
                            ("probe.sysml", sources_for_probe),
                            *[(d.name, d.content) for d in recording.documents],
                        ],
                        strict=True,
                    )
                    .instantiate("ProbeRecords::sample_run1")
                    .features
                ),
            )
        probe(
            "source_preserving_edit",
            lambda: tiny.edit().set_value("Probe::Vessel::mass", "6").apply(),
        )
        rule_source = """package ProbeRules {
            private import SequenceFunctions::*;
            constraint def partDocumentation {
                in pd : SysML::PartDefinition;
                not pd.documentation->isEmpty()
            }
        }"""
        rules = connection.parse_sources(
            [("probe.sysml", sources_for_probe), ("rules.sysml", rule_source)],
            strict=True,
        )
        probe(
            "custom_reflective_rule", lambda: rules.self_check(packages=["ProbeRules"])
        )

    saved = json.loads(args.output.read_text())
    results = {
        name: row["result"] for name, row in saved["probes"].items() if row["completed"]
    }
    assert len(results) == len(saved["probes"])
    assert results["requirement_pass"]["holds"]
    assert results["requirement_repeat_pass"]["holds"]
    assert (
        results["requirement_fail"]["evaluated"]
        and not results["requirement_fail"]["holds"]
    )
    assert not results["requirement_missing"]["evaluated"]
    assert "unknown parameter" in results["ordinary_attributes_as_arguments"]["error"]
    assert results["planned_verification"]["verifications"] == [
        {"kind": "inconclusive"}
    ]
    assert results["unsupported_property"]["unsupported"]
    assert not results["native_property"]["unsupported"]
    assert results["whole_object_validation"]["valid"]
    assert results["bounded_behavior_check"]["verdict"] == "holds"
    assert not results["bounded_behavior_check"]["search"]["bounds_hit"]
    assert results["reflective_self_check"]["violations"] == 0
    assert results["custom_reflective_rule"]["violations"] == 1
    assert results["record_readback"]["caseName"] == "Probe::sample"
    assert results["record_readback"]["x"] == [42]
    saved["expectedOutcomesChecked"] = True
    args.output.write_text(json.dumps(saved, indent=2) + "\n")
    print("Expected probe outcomes checked", flush=True)


if __name__ == "__main__":
    main()
