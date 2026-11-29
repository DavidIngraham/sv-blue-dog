"""Replace repeated whole-model traversal with native per-requirement queries.

Generate declarations with the pinned semantic editor, then reuse its language
server ranges and buffer validation to replace referenced query declarations.
The query engine still owns classification and relationship predicates.
"""

import argparse
import asyncio
import hashlib
import json

import publication_query_edit as replacement
from requirement_query_migration import project, query


def declarations(group):
    """Return native expressions and optional regression purposes to author."""
    if group == "adoption":
        expression = project(
            'Named(qualifiedName = "BlueDog")',
            "KerML::Root::Element",
            {
                "Explicit boat adoption": 'BlueDogAudit::GoverningDependencies()->ControlFunctions::select { in link : KerML::Root::Dependency; (WhereFeature(source = link.client, \'feature\' = "qualifiedName", operator = "matches", value = "^BlueDogRequirements")->SequenceFunctions::size() != 0) and (WhereFeature(source = link.supplier, \'feature\' = "qualifiedName", operator = "matches", value = "^GorgeChallenge::")->SequenceFunctions::size() != 0) }->SequenceFunctions::size() != 0'
            },
        )
        return {
            "BlueDogRegressionRelationships::challengeAdoption": (
                expression,
                "Blue Dog requirements explicitly adopt the independently owned challenge.",
            )
        }
    types = 'RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1)'
    future = f"""WhereFeature(source = Project(source = WhereMetadata(source = {types}, 'metadata' = "BlueDogMission::Scope::Applicability"), columns = (Column(name = "Mission", path = "BlueDogMission::Scope::Applicability::mission"))), 'feature' = "Mission", operator = "matches", value = "future(Ocean|Endurance)$")->SequenceFunctions::size() != 0"""
    study = f"""WhereMetadata(source = {types}, 'metadata' = "BlueDogRequirementsBasis::StudyObjective")->SequenceFunctions::size() != 0"""
    classification = "CoverageClassification()"

    def classified(source, column, value):
        return f'''WhereFeature(source = {source}, 'feature' = "{column}", operator = "==", value = "{str(value).lower()}")'''

    expressions = {
        "CoverageClassification": project(
            "Requirements()",
            "SysML::RequirementUsage",
            {"Future only": future, "Study objective": study},
        ),
        "DeferredRequirements": classified(classification, "Future only", True),
        "CurrentRequirements": classified(classification, "Future only", False),
        "StudyRequirements": classified(classification, "Study objective", True),
        "CurrentStudyRequirements": classified(
            "CurrentRequirements()", "Study objective", True
        ),
        "CurrentDesignRequirements": classified(
            "CurrentRequirements()", "Study objective", False
        ),
        "CoverageChecks": project(
            "Requirements()",
            "SysML::RequirementUsage",
            {
                "Typed governing requirement": types
                + "->SequenceFunctions::size() != 0",
                "Current verification objective": f'({future}) or (RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1)->SequenceFunctions::size() != 0)',
            },
        ),
        "RequirementIDs": project(
            "Requirements()",
            "SysML::RequirementUsage",
            {
                "IDs": f'WhereType(source = {types}, type = "RequirementDefinition", exact = true)->ControlFunctions::collect {{ in definition : KerML::Root::Element; definition.declaredShortName }}',
            },
        ),
    }
    return {
        "BlueDogAudit::" + name: (expression, None)
        for name, expression in expressions.items()
    }


def generate(group):
    """Produce native-authored replacement declarations and source guard."""
    from tools.boat_analysis.model.runtime import model_files, parse_model
    from tools.boat_analysis.model.install import REVISION, RELEASE

    path = str(replacement.CANDIDATE)
    model = parse_model(
        (
            (
                path,
                "private import DocumentQueries::*; private import BlueDogAudit::*;",
            ),
            *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
        ),
        strict=True,
    )
    snippets = {}
    for identity, (expression, purpose) in declarations(group).items():
        name = identity.rsplit("::", 1)[-1]
        editor = model.edit()
        query(editor, "", name, expression)
        if purpose:
            editor.add_metadata(
                name,
                "BlueDogRegression::Case",
                {"purpose": json.dumps(purpose)},
                name="regression",
            )
            editor.add_metadata(
                name, "BlueDogRegression::IntendedUse", name="intendedUse"
            )
        result = editor.apply()
        text = next(d.content for d in result.documents if d.name == path)
        prefix = "private import DocumentQueries::*; private import BlueDogAudit::*;"
        assert text.startswith(prefix)
        snippets[identity] = text[len(prefix) :].strip()
    original = replacement.SOURCE.read_text(encoding="utf-8")
    replacement.PAYLOAD.write_text(
        json.dumps(
            dict(
                revision=REVISION,
                release=RELEASE,
                sourceHash=hashlib.sha256(original.encode()).hexdigest(),
                snippets=snippets,
            ),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Generated", len(snippets), "local query declarations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=("coverage", "adoption"))
    parser.add_argument("stage", choices=("generate", "stage", "apply"))
    args = parser.parse_args()
    relative = (
        "models/vehicle/verification/structure-queries.sysml"
        if args.group == "coverage"
        else "models/vehicle/verification/regression/relationship-cases.sysml"
    )
    replacement.SOURCE = replacement.ROOT / relative
    replacement.PAYLOAD = (
        replacement.ROOT / f"build/analysis/local-{args.group}-query-edit.json"
    )
    replacement.CANDIDATE = (
        replacement.ROOT / f"build/analysis/local-{args.group}-query-candidate.sysml"
    )
    if args.stage == "generate":
        generate(args.group)
    elif args.stage == "stage":
        asyncio.run(replacement.stage())
    else:
        replacement.apply()
