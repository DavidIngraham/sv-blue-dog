"""One-time native authoring of the existing navigation regression observations.

Read the two maintained JSON scenario catalogs, preserve every supplied fact and
expectation, and use native type facts and editor operations to author independent
SysML packages. Multi-step histories bind the preceding native nextMemory output;
Python does not calculate navigation state or rule outcomes. Existing target files
are never overwritten. The receipt maps each source scenario to its native case.
Run only before retiring the original catalogs; this is a migration tool, not a
second execution path or an engineering-policy implementation.
"""

import hashlib
import json
from pathlib import Path
import re

from authoring import case, package
from tools.boat_analysis.model.runtime import ROOT, analysis_input_types, load_model

HERE = Path(__file__).resolve().parent
FIXTURES = "BlueDogRegressionNavigationFixtures"


def notation(value, facts):
    """Encode a source literal using its upstream-resolved native type."""
    if facts.resolved_kind == "enumDef":
        return facts.resolved_id + "::" + value
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def main():
    """Author bounded packages and record a complete source-scenario mapping."""
    directory = HERE / "original-navigation-catalogs"
    sources = [directory / "cases.json", directory / "extended-cases.json"]
    core = json.loads(sources[0].read_text(encoding="utf-8"))
    core["analysis"] = "InlandNavigationExperiment::Assess"
    suites = [core, *json.loads(sources[1].read_text(encoding="utf-8"))["suites"]]
    model = load_model()
    schemas = {}
    parameters = {}
    for suite in suites:
        name = suite["analysis"]
        inputs = analysis_input_types(model, name)
        assert set(inputs) == set(suite["base"]), name
        outputs = {
            member.name: member.type_facts
            for member in model.get(name=name).children()
            if member.metadata.get("direction") == "out"
        }
        subjects = model.find(name).property("subjectParameter").elements
        assert len(subjects) == 1, name
        schemas[name] = inputs, outputs, subjects[0].qualified_name
        parameters[name] = [
            member
            for member in model.get(name=name).children()
            if member.metadata.get("direction") in {"in", "out"}
            and member.id != subjects[0].qualified_name
        ]

    def fixture_definitions(editor, root):
        for suite in suites:
            source = suite["analysis"]
            local = source.rsplit("::", 1)[-1]
            target = root + "::" + local
            inputs, _, subject = schemas[source]
            editor.add_member(
                root,
                "analysis def",
                local,
                specializes=[source],
                doc="Fully specified synthetic assessed facts migrated from the navigation experiment; no operational defaults or legal qualification.",
            )
            editor.add_member(target, "subject", "encounter", redefines=[subject])
            editor.add_metadata(
                target, "BlueDogRegression::IntendedUse", name="intendedUse"
            )
            editor.add_member(
                target,
                "attribute",
                "productionAnalysis",
                type="ScalarValues::String",
                value=json.dumps(source),
            )
            # Preserve the native parameter order, including interspersed outputs.
            # The pin checks inherited parameter positions as well as explicit
            # redefinitions. Output bindings inherit their production expressions.
            for member in parameters[source]:
                field = member.name
                direction = member.metadata["direction"]
                binding = (
                    {
                        "default": True,
                        "value": notation(suite["base"][field], inputs[field]),
                    }
                    if direction == "in"
                    else {}
                )
                editor.add_member(
                    target,
                    "attribute",
                    field,
                    direction=direction,
                    redefines=[source + "::" + field],
                    **binding,
                )

    package("navigation/fixtures.sysml", FIXTURES, fixture_definitions)
    mappings = []
    for suite in suites:
        source = suite["analysis"]
        local = source.rsplit("::", 1)[-1]
        inputs, outputs, _ = schemas[source]
        for offset in range(0, len(suite["cases"]), 25):
            group = suite["cases"][offset : offset + 25]
            root = "BlueDogRegressionNavigation" + local + str(offset // 25 + 1)

            def scenarios(editor, root):
                for index, scenario in enumerate(group, offset + 1):
                    identifier = "case" + str(index).zfill(3)
                    steps = scenario.get("steps", [scenario])
                    checks = []
                    for step_index, step in enumerate(steps, 1):
                        for field, expected in step["expect"].items():
                            checks.append(
                                f"step{step_index}.{field} == {notation(expected, outputs[field])}"
                            )
                        checks.append(
                            f"not step{step_index}.completeComplianceEstablished"
                        )
                    owner = case(
                        editor,
                        root,
                        identifier,
                        scenario["name"]
                        + "; synthetic rule interpretation only, not accepted navigation compliance.",
                        checks,
                    )
                    for step_index, step in enumerate(steps, 1):
                        target = owner + f"::step{step_index}"
                        fixture = FIXTURES + "::" + local
                        editor.add_member(
                            owner, "analysis", f"step{step_index}", type=fixture
                        )
                        editor.add_member(
                            target,
                            "subject",
                            "encounter",
                            redefines=[fixture + "::encounter"],
                            value=source.rsplit("::", 1)[0] + "::context",
                        )
                        supplied = {
                            **scenario.get("shared", {}),
                            **step.get("inputs", {}),
                        }
                        if "previousMemory" in suite[
                            "base"
                        ] and "previousMemory" not in step.get("inputs", {}):
                            supplied.pop("previousMemory", None)
                            if step_index > 1:
                                editor.add_member(
                                    target,
                                    "attribute",
                                    "previousMemory",
                                    direction="in",
                                    redefines=[fixture + "::previousMemory"],
                                    value=f"step{step_index - 1}.nextMemory",
                                )
                        for field, value in supplied.items():
                            editor.add_member(
                                target,
                                "attribute",
                                field,
                                direction="in",
                                redefines=[fixture + "::" + field],
                                value=notation(value, inputs[field]),
                            )
                    mappings.append(
                        {
                            "analysis": source,
                            "scenario": scenario["name"],
                            "steps": len(steps),
                            "nativeCase": owner,
                        }
                    )

            filename = (
                "navigation/"
                + re.sub(r"(?<!^)(?=[A-Z])", "-", local).lower()
                + f"-{offset // 25 + 1}.sysml"
            )
            package(filename, root, scenarios)
    assert len(mappings) == sum(len(suite["cases"]) for suite in suites)
    receipt = {
        "sourceHashes": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sources
        },
        "cases": mappings,
    }
    (HERE / "navigation-migration.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Authored {len(mappings)} native navigation cases")


if __name__ == "__main__":
    main()
