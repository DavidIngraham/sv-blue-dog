"""Author native composition and controller cases from the reviewed Python tests.

This one-time migration uses Python AST only to read the existing transport
wiring. Native OpenSysML owns all model construction, typing and execution.
The original function is retained as immutable review provenance, not executed.
"""

import ast

from authoring import case, package
from navigation_migration import FIXTURES, notation
from tools.boat_analysis.model.runtime import ROOT, analysis_input_types, load_model

ROOT_PACKAGE = "BlueDogRegressionNavigationComposition"


def main():
    """Preserve the old cross-domain wiring and independent adverse expectations."""
    source = (
        ROOT / "reviews/test-ownership/original-navigation-composition.txt"
    ).read_text(encoding="utf-8")
    function = next(
        n
        for n in ast.parse(source).body
        if isinstance(n, ast.FunctionDef) and n.name == "compose_candidate"
    )
    mapping = {}
    shared = None
    for statement in function.body:
        if isinstance(statement, ast.Assign) and isinstance(
            statement.targets[0], ast.Name
        ):
            if statement.targets[0].id == "mapping":
                mapping.update(ast.literal_eval(statement.value))
            if statement.targets[0].id == "shared":
                shared = statement.value
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            call = statement.value
            if (
                isinstance(call.func, ast.Attribute)
                and ast.unparse(call.func) == "mapping.update"
            ):
                mapping.update(
                    {k.arg: ast.literal_eval(k.value) for k in call.keywords}
                )
    aliases = dict(
        core="Assess",
        channel="ChannelsAndTSS",
        visibility="RestrictedVisibility",
        lights="LightsAndShapes",
        signals="Signals",
        protocol="PassageProtocol",
        signal_result="Signals",
    )

    def expression(node):
        if isinstance(node, ast.Name):
            return aliases[node.id]
        if isinstance(node, ast.Subscript):
            key = ast.literal_eval(node.slice)
            if isinstance(node.value, ast.Name) and node.value.id in {
                "frames",
                "results",
            }:
                return key.rsplit("::", 1)[-1]
            return expression(node.value) + "." + key
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            return " or ".join(expression(v) for v in node.values)
        raise ValueError(ast.dump(node))

    assert mapping and shared is not None
    model = load_model()
    fixture_package = model.find(FIXTURES).property("ownedMember").elements
    fixtures = {}
    for element in fixture_package:
        if element.metaclass == "AnalysisCaseDefinition":
            production = model.eval(element.qualified_name + "::productionAnalysis")
            fixtures[production.rsplit("::", 1)[-1]] = production
    assert len(fixtures) == 14, fixtures
    schemas = {
        local: analysis_input_types(model, production)
        for local, production in fixtures.items()
    }
    observations = {local: set() for local in fixtures}
    shared_bindings = {k.arg: expression(k.value) for k in shared.keywords}
    candidate_observations = {
        "inSight": "RestrictedVisibility.inSight",
        "inOrNearRestricted": "RestrictedVisibility.inOrNearRestricted",
    }

    # These strings were authored from the Python AST above, not parsed from SysML.
    # Explicit output pins carry each node's supplied observations to other nodes.
    def expose_observations(value):
        for local, inputs in schemas.items():
            for field in inputs:
                reference = local + "." + field
                if value == reference:
                    observations[local].add(field)
                    return local + ".observed" + field[0].upper() + field[1:]
        return value

    for value in (*shared_bindings.values(), *candidate_observations.values()):
        expose_observations(value)
    from tests.native_edits import edit_sources
    from tools.boat_analysis.model.runtime import model_files
    from pathlib import Path

    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    additions = []
    for local, fields in observations.items():
        owner = FIXTURES + "::" + local
        existing = {c.name for c in model.get(name=owner).children()}
        for field in sorted(fields):
            name = "observed" + field[0].upper() + field[1:]
            if name not in existing:
                additions.append((owner, name, field, schemas[local][field]))
    if additions:

        def expose(editor):
            for owner, name, field, facts in additions:
                editor.add_member(
                    owner,
                    "attribute",
                    name,
                    direction="out",
                    type=facts.resolved_id or facts.types[0].id,
                    value=field,
                    doc="Supplied synthetic observation exposed for native cross-domain consistency checks.",
                )

        changed = edit_sources(sources, expose, owner=FIXTURES)
        original = dict(sources)
        for name, text in changed:
            if name in original and original[name] != text:
                Path(name).write_text(text, encoding="utf-8")

    scenarios = [
        ("nominal", {}, ["CandidateAssessment.candidateSupported"]),
        (
            "channelImpeding",
            {
                "ChannelsAndTSS": dict(
                    channel=True,
                    otherConfined=True,
                    crossingChannel=True,
                    crossingImpede=True,
                ),
                "Assess": dict(
                    channelContext="yes",
                    otherConfinedToChannel="yes",
                    crossingChannel="yes",
                    crossingWouldImpede="yes",
                ),
            },
            [
                "SnapshotConsistency.consistent",
                "not ChannelsAndTSS.channelSupported",
                "not CandidateAssessment.candidateSupported",
            ],
        ),
        (
            "inconsistentVisibility",
            {"Signals": dict(inSight=False)},
            [
                "not SnapshotConsistency.consistent",
                "not CandidateAssessment.candidateSupported",
            ],
        ),
        (
            "discardedRisk",
            {
                "Assess": dict(riskOfCollision="no"),
                "RestrictedVisibility": dict(risk="no"),
                "General": dict(
                    riskAssessment="no", approaching=True, bearingSteady=True
                ),
            },
            [
                "General.rule7RiskPresent",
                "not CandidateAssessment.candidateSupported",
            ],
        ),
        (
            "disconnectedPassage",
            {
                "Signals": dict(
                    powerPair=True,
                    underway=True,
                    meetingCrossing=True,
                    withinHalfMile=True,
                )
            },
            [
                "Signals.maneuverSignalRequired",
                "not SnapshotConsistency.passageAgrees",
                "not CandidateAssessment.candidateSupported",
            ],
        ),
        (
            "unevidencedCoreAgreement",
            {"Assess": dict(passageAgreement="portToPort")},
            ["not SnapshotConsistency.passageAgrees"],
        ),
        (
            "motorSailingWrongSignal",
            {
                "Assess": dict(ownKind="power"),
                "LightsAndShapes": dict(mode="sail", sailAlsoPowered=True),
                "Signals": dict(mode="sail"),
            },
            ["not SnapshotConsistency.modeAgrees"],
        ),
        (
            "motorSailingPoweredSignal",
            {
                "Assess": dict(ownKind="power"),
                "LightsAndShapes": dict(mode="sail", sailAlsoPowered=True),
                "Signals": dict(mode="power"),
            },
            ["SnapshotConsistency.modeAgrees"],
        ),
        (
            "failedLookout",
            {"General": dict(hearingLookout=False)},
            [
                "not General.assessmentSupported",
                "not CandidateAssessment.candidateSupported",
            ],
        ),
    ]

    variant_fields = {}
    for _, changes, _ in scenarios:
        for local, fields in changes.items():
            variant_fields.setdefault(local, set()).update(fields)
    nominal = {
        "RestrictedVisibility": dict(inSight=True, inOrNearRestricted=False),
        "Signals": dict(inSight=True),
        "General": dict(riskAssessment="yes"),
    }

    def parameter(local, field):
        return local[0].lower() + local[1:] + field[0].upper() + field[1:]

    def build(editor, root):
        definition = root + "::Composition"
        editor.add_member(
            root,
            "analysis def",
            "Composition",
            doc="Fully specified synthetic cross-domain snapshot. The native consistency and candidate assessments consume the same domain observations; no physical or complete compliance claim.",
        )
        editor.add_member(definition, "subject", "encounter")
        editor.add_metadata(
            definition, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        editor.add_member(
            definition,
            "attribute",
            "additionalApplicableClausesReviewed",
            direction="in",
            type="Boolean",
        )
        for local, fields in variant_fields.items():
            for field in sorted(fields):
                facts = schemas[local][field]
                default = nominal.get(local, {}).get(field)
                if default is None:
                    default = model.eval(FIXTURES + "::" + local + "::" + field)
                    if facts.resolved_kind == "enumDef":
                        default = default.literal_id.rsplit("::", 1)[-1]
                value = notation(default, facts)
                editor.add_member(
                    definition,
                    "attribute",
                    parameter(local, field),
                    type=facts.resolved_id or facts.types[0].id,
                    direction="in",
                    default=True,
                    value=value,
                )
        for local, production in fixtures.items():
            if local == "CandidateAssessment":
                continue
            target = definition + "::" + local
            editor.add_member(
                definition, "analysis", local, type=FIXTURES + "::" + local
            )
            editor.add_metadata(
                target, "BlueDogRegression::IntendedUse", name="scenarioUse"
            )
            editor.add_member(
                target,
                "subject",
                "encounter",
                redefines=[FIXTURES + "::" + local + "::encounter"],
                value=production.rsplit("::", 1)[0] + "::context",
            )
            bindings = {
                field: notation(value, schemas[local][field])
                for field, value in nominal.get(local, {}).items()
            }
            bindings.update(
                {
                    field: definition + "::" + parameter(local, field)
                    for field in variant_fields.get(local, ())
                }
            )
            for name, value in bindings.items():
                editor.add_member(
                    target,
                    "attribute",
                    name,
                    direction="in",
                    redefines=[FIXTURES + "::" + local + "::" + name],
                    value=value,
                )
        for local, bindings in (
            (
                "SnapshotConsistency",
                shared_bindings,
            ),
            (
                "CandidateAssessment",
                {
                    **{
                        k: name.rsplit("::", 1)[-1] + "." + output
                        for k, (name, output) in mapping.items()
                    },
                    "additionalApplicableClausesReviewed": "additionalApplicableClausesReviewed",
                    "factsConsistent": "SnapshotConsistency.consistent",
                    **candidate_observations,
                },
            ),
        ):
            production = "InlandExtended::" + local
            assert set(bindings) == set(analysis_input_types(model, production)), local
            target = definition + "::" + local
            editor.add_member(definition, "analysis", local, type=production)
            editor.add_metadata(
                target, "BlueDogRegression::IntendedUse", name="intendedUse"
            )
            editor.add_member(
                target,
                "subject",
                "encounter",
                redefines=[production + "::encounter"],
                value="InlandExtended::context",
            )
            for member in model.get(name=production).children():
                direction = member.metadata.get("direction")
                name = member.name
                if direction not in {"in", "out"} or name == "encounter":
                    continue
                if direction == "out":
                    editor.add_member(
                        target,
                        "attribute",
                        name,
                        direction=direction,
                        redefines=[production + "::" + name],
                    )
                    continue
                value = bindings[name]
                reference = value.split(".")
                value = expose_observations(value)
                if (
                    len(reference) == 2
                    and reference[0] in schemas
                    and reference[1] in schemas[reference[0]]
                ):
                    source_type = schemas[reference[0]][reference[1]]
                    target_type = analysis_input_types(model, production)[name]
                    if (
                        source_type.resolved_kind == "enumDef"
                        and source_type.resolved_id != target_type.resolved_id
                    ):
                        literals = [
                            c
                            for c in model.get(name=source_type.resolved_id).children()
                            if c.kind == "enumUsage"
                        ]
                        expressions = [
                            (literal.id, notation(literal.name, target_type))
                            for literal in literals
                        ]
                        converted = expressions[-1][1]
                        for literal, label in reversed(expressions[:-1]):
                            converted = (
                                f"if {value} == {literal} ? {label} else ({converted})"
                            )
                        value = converted
                # The outer assurance input must not self-reference the candidate input.
                if name == "additionalApplicableClausesReviewed":
                    value = definition + "::additionalApplicableClausesReviewed"
                editor.add_member(
                    target,
                    "attribute",
                    name,
                    direction="in",
                    redefines=[production + "::" + name],
                    value=value,
                )
        outputs = {
            c.removeprefix("not ").rsplit(".", 1)[-1]: c.removeprefix("not ")
            for _, _, checks in scenarios
            for c in checks
        }
        outputs["completeComplianceEstablished"] = (
            "CandidateAssessment.completeComplianceEstablished"
        )
        for name, expression in outputs.items():
            editor.add_member(
                definition,
                "attribute",
                name,
                direction="out",
                type="Boolean",
                value=expression,
            )
        for name, changes, checks in scenarios:
            checks = [
                (
                    "not assessment." + c.rsplit(".", 1)[-1]
                    if c.startswith("not ")
                    else "assessment." + c.rsplit(".", 1)[-1]
                )
                for c in checks
            ]
            checks.append("not assessment.completeComplianceEstablished")
            owner = case(
                editor,
                root,
                name,
                "Synthetic cross-domain navigation observation: " + name,
                checks,
            )
            target = owner + "::assessment"
            editor.add_member(owner, "analysis", "assessment", type=definition)
            editor.add_metadata(
                target, "BlueDogRegression::IntendedUse", name="scenarioUse"
            )
            editor.add_member(
                target,
                "subject",
                "encounter",
                redefines=[definition + "::encounter"],
                value="InlandExtended::context",
            )
            editor.add_member(
                target,
                "attribute",
                "additionalApplicableClausesReviewed",
                direction="in",
                redefines=[definition + "::additionalApplicableClausesReviewed"],
                value="true",
            )
            for local, values in changes.items():
                for field, value in values.items():
                    editor.add_member(
                        target,
                        "attribute",
                        parameter(local, field),
                        direction="in",
                        redefines=[definition + "::" + parameter(local, field)],
                        value=notation(value, schemas[local][field]),
                    )

    package("navigation/composition.sysml", ROOT_PACKAGE, build)


if __name__ == "__main__":
    main()
