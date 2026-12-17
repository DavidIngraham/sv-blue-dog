"""Author native structural regression queries with the pinned model editor.

These checks concern model completeness and relationship semantics, not accepted
physical evidence. Counts preserve the reviewed catalog; typed query predicates
own field completeness and the explicit unaccepted status of open records.
"""

import json

from authoring import package

ROOT = "BlueDogRegressionRequirementQueries"


def query(editor, root, name, expression, purpose=None):
    """Declare a native query, optionally discoverable as a Boolean regression."""
    editor.add_member(
        root,
        "calc def",
        name,
        specializes="DocumentQueries::Query",
        expression=expression,
    )
    if purpose:
        owner = root + "::" + name
        editor.add_metadata(
            owner,
            "BlueDogRegression::Case",
            {"purpose": json.dumps(purpose)},
            name="regression",
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")


def project(source, kind, predicates):
    """Build native Boolean columns; the upstream query compiler interprets them."""
    columns = []
    for label, expression in predicates.items():
        parameter_kind = kind
        if isinstance(expression, tuple):
            parameter_kind, expression = expression
        columns.append(
            f'Column(name = "{label}", cell = {{ in row : {parameter_kind}; {expression} }})'
        )
    columns = ",\n".join(columns)
    return f"Project(source = {source}, columns = (\n{columns}))"


def build(editor, root):
    """Preserve direct objective identities and the reviewed closure catalogs."""
    editor.add_import(root, "DocumentQueries::*", visibility="private")
    editor.add_documentation(
        root,
        "Model-validation queries for direct verification/satisfaction links and open closure records. Boolean columns are native objectives. Catalog counts identify the reviewed scope, not completed procedures or accepted evidence. No vessel qualification is asserted.",
        replace=True,
    )
    targets = [
        *(
            (
                name,
                "GorgeChallenge::" + name,
                "verification",
                "BlueDogVerificationChallenge::NavigationRulesEntryAndAdjudicationVerification",
            )
            for name in (
                "navigationRuleApplicability",
                "navigationRuleBaseline",
                "navigationEntryEvidence",
                "operatorSafetyIntervention",
                "navigationAdjudication",
            )
        ),
        (
            "capsizeResilience",
            "BlueDogRequirements::capsizeResilience",
            "verification",
            "BlueDogVerificationRequirements::CapsizeResilienceVerification",
        ),
        (
            "vegetationResilience",
            "BlueDogRequirementsWind::vegetationResilience",
            "verification",
            "BlueDogVerificationRequirements::VegetationResilienceVerification",
        ),
        (
            "serviceability",
            "BlueDogRequirements::serviceability",
            "satisfaction",
            "BlueDogArchitecture::MissionContext::boat",
        ),
        (
            "wetElectricalIntegrity",
            "BlueDogRequirementsEnvironment::wetElectricalIntegrity",
            "satisfaction",
            "BlueDogArchitecture::MissionContext::boat",
        ),
    ]
    for name, source, kind, target in targets:
        related = f'RelatedElements(source = row, relationshipKind = "{kind}", direction = "incoming", maxDepth = 1)'
        query(
            editor,
            root,
            name,
            project(
                f'Named(qualifiedName = "{source}")',
                "SysML::RequirementUsage",
                {
                    "Exactly one direct relationship": related
                    + "->SequenceFunctions::size() == 1",
                    "Declared objective or subject": related
                    + f'->ControlFunctions::collect {{ in e : KerML::Root::Element; e.qualifiedName }} == "{target}"',
                },
            ),
            f"{source} has its declared direct {kind} relationship; this checks model traceability only.",
        )
    roots = '("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations")'
    for name, kind in (
        ("AllocationRecords", "AllocationDecision"),
        ("ProcessRecords", "ProcessObligation"),
    ):
        query(
            editor,
            root,
            name,
            f'WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = {roots})), type = "MetadataUsage"), type = "BlueDogRequirementsBasis::{kind}")',
        )
    query(
        editor,
        root,
        "DecisionRecords",
        'WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogDecisions::OpenQuestions")), type = "EngineeringDecisions::DecisionRecord")',
    )
    query(
        editor,
        root,
        "closureInventory",
        project(
            'Named(qualifiedName = "BlueDogRequirementsBasis")',
            "KerML::Root::Element",
            {
                "Reviewed allocation and procedure records": "AllocationRecords()->SequenceFunctions::size() == 80",
                "Reviewed process obligations": "ProcessRecords()->SequenceFunctions::size() == 13",
                "Reviewed open decisions": "DecisionRecords()->SequenceFunctions::size() == 6",
            },
        ),
        "The reviewed closure scope contains 80 allocation/procedure records, 13 process obligations and six open decisions.",
    )
    record_cases(editor, root)


def feature_matches(field, value, operator="=="):
    """Use native feature evaluation, including inherited metadata values."""
    return f'WhereFeature(source = row, feature = "{field}", operator = "{operator}", value = "{value}")->SequenceFunctions::size() == 1'


def record_cases(editor, root):
    """Check native feature values without treating absent meta-properties as values."""
    fields = (
        "source",
        "applicability",
        "valueJustification",
        "marginBasis",
        "evidenceNeeded",
        "owner",
        "closureAction",
    )
    query(
        editor,
        root,
        "allocationClosure",
        project(
            "AllocationRecords()",
            "KerML::Root::Element",
            {
                "Named record": ("KerML::Root::Element", 'row.declaredName != ""'),
                **{field: feature_matches(field, "", "!=") for field in fields},
                "Unaccepted": feature_matches("accepted", "false"),
            },
        ),
        "Each allocation and procedure choice identifies its basis, scope, evidence, owner and closure action; none is accepted.",
    )
    query(
        editor,
        root,
        "processClosure",
        project(
            "ProcessRecords()",
            "KerML::Root::Element",
            {
                "Named record": ("KerML::Root::Element", 'row.declaredName != ""'),
                **{
                    field: feature_matches(field, "", "!=")
                    for field in ("responsibleRole", "output", "acceptance")
                },
            },
        ),
        "Each process obligation has a responsible role, output and acceptance description.",
    )
    query(
        editor,
        root,
        "openDecisions",
        project(
            "DecisionRecords()",
            "KerML::Root::Element",
            {
                "Unaccepted": feature_matches("accepted", "false"),
            },
        ),
        "Open engineering decision records do not represent accepted evidence.",
    )


if __name__ == "__main__":
    package("requirement-queries.sysml", ROOT, build)
