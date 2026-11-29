"""Author shared native verification-plan queries and independent execution cases."""

import argparse

from authoring import case, package
from requirement_query_migration import query, project, feature_matches
from relationship_case_migration import count, check
from structure_query_migration import relationship

QUERIES = "BlueDogVerificationQueries"
CASES = "BlueDogRegressionVerificationPlans"
ROOTS = '("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogAnalysisEnergy", "BlueDogAnalysisReliability")'
PLANNED = '("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning")'


def scoped(editor, name, expression):
    """Allow audit callers to bind every native project root, including new files."""
    query(editor, QUERIES, name, expression)
    editor.add_member(
        QUERIES + "::" + name,
        "attribute",
        "roots",
        type="String",
        multiplicity="[1..*] ordered",
        direction="in",
        value=ROOTS,
        default=True,
    )


def plans(editor, root):
    """Model structural plan predicates separately from physical acceptance."""
    editor.add_import(root, "DocumentQueries::*", visibility="private")
    editor.add_documentation(
        root,
        "Native inventories and structural predicates for verification plans. Root bindings support complete project discovery. A method tag or declared result is not execution, physical evidence or an acceptance decision.",
        replace=True,
    )
    scoped(
        editor,
        "Definitions",
        'WhereType(source = Descendants(source = Named(qualifiedName = roots)), type = "VerificationCaseDefinition", exact = true)',
    )
    scoped(
        editor,
        "Plans",
        'Project(source = Definitions(roots = roots), columns = (Column(name = "Case", path = "name"), Column(name = "Planned methods", path = "VerificationCases::VerificationMethod::kind"), Column(name = "Objectives", cell = { in row : SysML::VerificationCaseDefinition; '
        + relationship("row", "verification")
        + " })))",
    )
    methods = 'WhereType(source = row.ownedElement, type = "VerificationCases::VerificationMethod")'
    allowed = f'WhereFeature(source = {methods}, feature = "kind", operator = "matches", value = "(^|::)(inspect|analyze|demo|test)$")'
    scoped(
        editor,
        "PlanChecks",
        project(
            "Definitions(roots = roots)",
            "SysML::VerificationCaseDefinition",
            {
                "Planned method": count(methods) + " != 0",
                "Supported planned methods": count(allowed) + " == " + count(methods),
                "Verification objective": count(relationship("row", "verification"))
                + " != 0",
            },
        ),
    )
    query(
        editor,
        root,
        "PlannedDefinitions",
        f'WhereType(source = Descendants(source = Named(qualifiedName = {PLANNED})), type = "VerificationCaseDefinition", exact = true)',
    )
    query(
        editor,
        root,
        "PlannedVerdicts",
        'Project(source = PlannedDefinitions(), columns = (Column(name = "Case", path = "name"), Column(name = "Declared plan result", path = "verdict")))',
    )
    query(
        editor,
        root,
        "PlannedVerdictChecks",
        project(
            "PlannedDefinitions()",
            "KerML::Root::Element",
            {
                "Inconclusive plan": feature_matches(
                    "verdict", "(^|::)inconclusive$", "matches"
                ),
            },
        ),
    )
    query(
        editor,
        root,
        "IntegrationPlans",
        'Named(qualifiedName = ("BlueDogVerificationPlanning::interfaceBench", "BlueDogVerificationPlanning::recoveryUseTrial"))',
    )
    query(
        editor,
        root,
        "IntegrationConfigurations",
        'Project(source = IntegrationPlans(), columns = (Column(name = "Plan", path = "name"), Column(name = "Planned design", path = "plannedDesign"), Column(name = "Planned assembly", path = "plannedAssembly"), Column(name = "Purpose", path = "purpose"), Column(name = "Actual article", path = "articleIdentity"), Column(name = "Released procedure", path = "procedureIdentity"), Column(name = "Instruments", path = "instrumentConfiguration")))',
    )
    query(
        editor,
        root,
        "IntegrationChecks",
        project(
            "IntegrationPlans()",
            "KerML::Root::Element",
            {
                "Planned IC-01 design": feature_matches(
                    "plannedDesign", "^BlueDogConfigurationIC01::design$", "matches"
                ),
                "Planned IC-01 assembly": feature_matches(
                    "plannedAssembly", "^BlueDogArchitecturePhysical::ic01$", "matches"
                ),
            },
        ),
    )


def cases(editor, root):
    """Retain independent reviewed scope, method choices and inconclusive executions."""
    editor.add_import(root, "DocumentQueries::*", visibility="private")
    for name, target, purpose in (
        (
            "definedObjectives",
            "PlanChecks",
            "Every reviewed verification definition declares supported methods and a verification objective.",
        ),
        (
            "plannedVerdicts",
            "PlannedVerdictChecks",
            "All declared physical plan results remain inconclusive; numerical eligibility cannot accept evidence.",
        ),
        (
            "integrationSubjects",
            "IntegrationChecks",
            "Integration/use plans identify IC-01 design and assembly, not a historical replay subject.",
        ),
    ):
        query(editor, root, name, QUERIES + "::" + target + "()", purpose)
    check(
        editor,
        root,
        "reviewedScope",
        'Named(qualifiedName = "BlueDogVerificationPlanning")',
        {
            "Verification definitions": count(QUERIES + "::Definitions()") + " == 100",
            "Declared physical plans": count(QUERIES + "::PlannedDefinitions()")
            + " == 97",
            "Integration plans": count(QUERIES + "::IntegrationPlans()") + " == 2",
        },
        "The reviewed scope has 100 verification definitions, 97 declared physical-plan results and two integration/use configurations.",
    )
    check(
        editor,
        root,
        "missingPhysicalEvidence",
        QUERIES + "::IntegrationPlans()",
        {
            field: count(
                f'WhereFeature(source = row, feature = "{field}", operator = "matches", value = "(?s).*")'
            )
            + " == 0"
            for field in (
                "articleIdentity",
                "procedureIdentity",
                "instrumentConfiguration",
            )
        },
        "Actual test article, released procedure and instrument identity remain absent from the current integration/use plans.",
    )
    for name, definition, kinds in (
        (
            "construction",
            "BlueDogVerificationRequirements::ConstructionArchitectureVerification",
            ("inspect",),
        ),
        (
            "reserve",
            "BlueDogVerificationRequirements::SustainedReserveProtectionVerification",
            ("analyze",),
        ),
        (
            "humanRecovery",
            "BlueDogVerificationPlanning::HumanRecoveryUseValidation",
            ("test", "demo"),
        ),
        ("energy", "BlueDogAnalysisEnergy::SustainedEnergyVerification", ("analyze",)),
    ):
        methods = 'WhereType(source = row.ownedElement, type = "VerificationCases::VerificationMethod")'
        query(
            editor,
            root,
            "method" + name,
            project(
                f'Named(qualifiedName = "{definition}")',
                "SysML::VerificationCaseDefinition",
                {
                    "Declared method count": count(methods) + " == " + str(len(kinds)),
                    **{
                        kind: count(
                            f'WhereFeature(source = {methods}, feature = "kind", operator = "matches", value = "(^|::){kind}$")'
                        )
                        + " == 1"
                        for kind in kinds
                    },
                },
            ),
            f"{definition} retains its declared assessment methods.",
        )
    definitions = [
        "BlueDogVerificationRequirements::EnergyAwarenessVerification",
        "BlueDogVerificationChallenge::PassageQualificationVerification",
        *(
            "BlueDogVerificationRequirements::" + name
            for name in (
                "CapsizeResilienceVerification",
                "VegetationResilienceVerification",
                "MissionPerformanceAssessmentVerification",
                "ReliabilityEvidenceVerification",
                "PeakSupplyCapabilityVerification",
                "ConstructionArchitectureVerification",
            )
        ),
    ]
    for definition in definitions:
        owner = case(
            editor,
            root,
            "execute" + definition.rsplit("::", 1)[-1],
            "Execute the declared verification plan without physical evidence; the resulting verdict remains inconclusive.",
            ["actual.verdict == VerificationCases::VerdictKind::inconclusive"],
        )
        editor.add_member(owner, "verification", "actual", type=definition)
    case(
        editor,
        root,
        "eligibilityIsNotAcceptance",
        "Even complete numerical eligibility does not accept the retained nominal evidence record.",
        [
            "BlueDogVerificationPlanning::EvidenceEligibleForAcceptance(true, true, true, true, true, true, true, true, true, true, true)",
            "not BlueDogEvidenceCurrentSizing::nominal.evidenceAccepted",
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("queries", "cases"))
    if parser.parse_args().stage == "queries":
        package("planning-queries.sysml", QUERIES, plans, folder="vehicle/verification")
    else:
        package("verification-plan-cases.sysml", CASES, cases)
