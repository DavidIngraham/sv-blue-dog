"""Author shared management predicates and independent native review objectives."""

import argparse
import json

from authoring import package, case
from navigation_observation_migration import edit
from requirement_query_migration import query, project, feature_matches
from relationship_case_migration import count, check
from structure_query_migration import intersection

CONFIG = "BlueDogConfigurationDocuments"
SAFETY = "BlueDogSafetyDocuments"
CASES = "BlueDogRegressionManagement"


def present(field, source="row"):
    """Require one nonempty evaluated feature, preserving absent values."""
    return (
        count(
            f'WhereFeature(source = {source}, feature = "{field}", operator = "matches", value = "(?s).+")'
        )
        + " == 1"
    )


def configuration(editor):
    """Own configuration identities and accounting completeness in native queries."""
    query(
        editor,
        CONFIG,
        "ContextChecks",
        project(
            "Contexts()",
            "KerML::Root::Element",
            {
                "Complete context": " and ".join(
                    present(f)
                    for f in ("identifier", "role", "intendedUse", "revisionBasis")
                ),
            },
        ),
    )
    subjects = {
        "currentCandidate": "BlueDogConfigurationIC01::design",
        "retainedSizing": "BlueDogEvidenceSRRCurrent::candidate",
        "illustrativeLoads": "BlueDogConfigurationExamples::Energy::sailing",
    }
    selector = (
        '("'
        + '", "'.join("BlueDogConfigurationManagement::" + n for n in subjects)
        + '")'
    )
    query(
        editor,
        CONFIG,
        "SubjectChecks",
        project(
            f"Named(qualifiedName = {selector})",
            "KerML::Root::Element",
            {
                "Represented subject": " or ".join(
                    f'(row.declaredName == "{name}" and {feature_matches("representedSubject", "^" + target + "$", "matches")})'
                    for name, target in subjects.items()
                ),
            },
        ),
    )
    query(
        editor,
        CONFIG,
        "RequiredContexts",
        project(
            'Named(qualifiedName = "BlueDogConfigurationManagement")',
            "KerML::Root::Element",
            {
                name: count(
                    f'Named(qualifiedName = "BlueDogConfigurationManagement::{name}")'
                )
                + " == 1"
                for name in subjects
            },
        ),
    )
    query(
        editor,
        CONFIG,
        "InstallationChecks",
        project(
            "Installation()",
            "KerML::Root::Element",
            {
                "Planned design": feature_matches(
                    "design", "^BlueDogConfigurationIC01::design$", "matches"
                ),
                "Planned assembly": feature_matches(
                    "assembly", "^BlueDogArchitecturePhysical::ic01$", "matches"
                ),
            },
        ),
    )
    query(
        editor,
        CONFIG,
        "ScopeChecks",
        project(
            "Scopes()",
            "KerML::Root::Element",
            {
                "Configuration": feature_matches(
                    "configuration", "^BlueDogConfigurationIC01::design$", "matches"
                ),
                "Complete context": " and ".join(
                    present(f)
                    for f in (
                        "label",
                        "quantityKind",
                        "boundary",
                        "mode",
                        "ownerRole",
                        "basis",
                        "closureEvidenceNeeded",
                    )
                ),
                "Valid quantities": feature_matches("quantitiesValid", "true"),
            },
        ),
    )
    query(
        editor,
        CONFIG,
        "MissingRequiredQuantities",
        'WhereFeature(source = Scopes(), feature = "requiredQuantitiesPresent", operator = "==", value = "false")',
    )
    query(
        editor,
        CONFIG,
        "UnboundedPowerPeaks",
        'WhereFeature(source = Project(source = Scopes(), columns = (Column(name = "Unbounded", cell = { in row : BlueDogConfigurationManagement::ResourceScope; row.averagePowerAllocation->SequenceFunctions::size() != 0 and row.peakPowerBound->SequenceFunctions::size() == 0 }))), feature = "Unbounded", operator = "==", value = "true")',
    )


def safety(editor):
    """Use native dependency endpoints and types to classify hazard support."""
    query(
        editor,
        SAFETY,
        "HazardChecks",
        project(
            "Hazards()",
            "KerML::Root::Element",
            {
                "Complete context": feature_matches("contextIdentified", "true"),
                "Configuration": feature_matches(
                    "configuration", "^BlueDogConfigurationIC01::design$", "matches"
                ),
            },
        ),
    )
    links = "Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }"
    kinds = {
        "contributors": "FailureAnalysis::ReviewRow",
        "controls": "RequirementUsage",
        "verificationPlans": "VerificationCaseDefinition",
    }
    expressions = {}
    for name, kind in kinds.items():
        selected = f'WhereType(source = link.supplier, type = "{kind}")'
        if name == "contributors":
            selected = intersection(selected, "FailureModes()")
        expressions[name] = (
            links
            + f"->ControlFunctions::collect {{ in link : KerML::Root::Dependency; {selected} }}"
        )
    columns = ", ".join(
        f'Column(name = "{name}", cell = {{ in row : KerML::Root::Element; {expression} }})'
        for name, expression in expressions.items()
    )
    query(
        editor, SAFETY, "Support", f"Project(source = Hazards(), columns = ({columns}))"
    )
    query(
        editor,
        SAFETY,
        "SupportChecks",
        project(
            "Hazards()",
            "KerML::Root::Element",
            {
                name: count(expression) + " != 0"
                for name, expression in expressions.items()
            },
        ),
    )
    selected = intersection(
        'WhereType(source = link.client, type = "BlueDogAnalysisSafety::HazardRecord")',
        "Hazards()",
    )
    clients = (
        "Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.supplier->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }"
        + f"->ControlFunctions::collect {{ in link : KerML::Root::Dependency; {selected} }}"
    )
    query(
        editor,
        SAFETY,
        "CriticalCoverageChecks",
        project(
            'WhereFeature(source = FailureModes(), feature = "safetyCritical", operator = "==", value = "true")',
            "KerML::Root::Element",
            {
                "Mapped hazard": count(clients) + " != 0",
            },
        ),
    )


def review(
    editor, root, name, definition, subject_field, subject, expectations, purpose
):
    """Execute the production analysis directly with native independent objectives."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=definition)
    editor.add_member(
        owner,
        "subject",
        subject_field,
        redefines=definition + "::" + subject_field,
        value=subject,
    )
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {"purpose": json.dumps(purpose)},
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_objective(owner, "expected")
    for predicate in expectations:
        editor.add_requirement_constraint(owner + "::expected", "require", predicate)


def cases(editor, root):
    """Preserve reviewed catalogs, historical identity, and explicit open evidence."""
    editor.add_import(root, "DocumentQueries::*", visibility="private")
    for namespace, names in (
        (
            CONFIG,
            (
                "ContextChecks",
                "SubjectChecks",
                "RequiredContexts",
                "InstallationChecks",
                "ScopeChecks",
            ),
        ),
        (SAFETY, ("HazardChecks", "SupportChecks", "CriticalCoverageChecks")),
    ):
        for name in names:
            query(
                editor,
                root,
                name[0].lower() + name[1:],
                namespace + "::" + name + "()",
                "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition.",
            )
    check(
        editor,
        root,
        "configurationScope",
        'Named(qualifiedName = "BlueDogConfigurationManagement")',
        {
            "Contexts": count(CONFIG + "::Contexts()") + " == 12",
            "Accounting scopes": count(CONFIG + "::Scopes()") + " == 7",
            "Unknown required quantities": count(
                CONFIG + "::MissingRequiredQuantities()"
            )
            + " == 3",
            "Unbounded power peaks": count(CONFIG + "::UnboundedPowerPeaks()")
            + " == 2",
        },
        "The reviewed configuration inventory retains twelve contexts, seven accounts, three incomplete quantities and two unbounded power peaks.",
    )
    check(
        editor,
        root,
        "installationEvidenceOpen",
        CONFIG + "::Installation()",
        {
            field: count(
                f'WhereFeature(source = row, feature = "{field}", operator = "matches", value = "(?s).*")'
            )
            + " == 0"
            for field in (
                "articleId",
                "hardwareRevision",
                "softwareDataRevision",
                "procedureRevision",
                "reconciliationRecord",
            )
        },
        "No actual article or installation reconciliation records have been supplied.",
    )
    check(
        editor,
        root,
        "hazardEvidenceOpen",
        SAFETY + "::Dispositions()",
        {
            "Open disposition": feature_matches("closed", "false"),
            **{
                field: count(
                    f'WhereFeature(source = row, feature = "{field}", operator = "matches", value = "(?s).*")'
                )
                + " == 0"
                for field in (
                    "controlEvidenceRecord",
                    "acceptanceRecord",
                    "acceptanceAuthority",
                )
            },
        },
        "Each current hazard lacks control evidence, an acceptance record and an identified acceptance authority; no risk is accepted.",
    )
    check(
        editor,
        root,
        "historicalSubjects",
        'Named(qualifiedName = "BlueDogConfigurationManagement::bingenProjection")',
        {
            "Historical Bingen subject": feature_matches(
                "representedSubject",
                "^BlueDogEvidenceCurrentSizing::candidate$",
                "matches",
            ),
        },
        "The historical Bingen projection is a different subject from the retained 440 Wh replay and current IC-01.",
    )
    case(
        editor,
        root,
        "historicalEnergy",
        "Retained 440 Wh replay capacity and Bingen capacity remain distinct historical observations, never current design defaults.",
        [
            "BlueDogEvidenceSRRCurrent::candidate.batteryWh == 440",
            "BlueDogEvidenceCurrentSizing::candidate.battery_Wh != 440",
        ],
    )
    review(
        editor,
        root,
        "accountingReadiness",
        "BlueDogConfigurationManagement::AccountingReview",
        "account",
        "BlueDogConfigurationManagement::ic01",
        [
            "scopeCount == 7",
            "allScopesSameConfiguration",
            "not installationReconciled",
            "not resourceEvidenceReady",
            "not ready",
        ],
        "Current accounting scopes share IC-01 but missing installation and resource evidence prevent readiness.",
    )
    review(
        editor,
        root,
        "hazardReadiness",
        "BlueDogAnalysisSafety::SafetyReview",
        "assessment",
        "BlueDogAnalysisSafety::gorge",
        [
            "hazardCount == 6",
            "unresolvedHazardCount == 6",
            "not hazardRecordsClosed",
            "not fmeaReady",
            "not reviewReady",
            "not ready",
        ],
        "All six current hazard dispositions remain open; native execution grants no acceptance.",
    )
    review(
        editor,
        root,
        "failureReadiness",
        "FailureAnalysis::DesignFailureReview",
        "review",
        "BlueDogAnalysisSafetyDFMEA::starter",
        [
            "modeCount == 15",
            "safetyCriticalCount == 13",
            "unresolvedCriticalCount == 13",
            "openActionCount == 15",
            "not reviewReady",
        ],
        "The reviewed fifteen-mode failure inventory retains thirteen unresolved critical modes and fifteen open actions.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("configuration", "safety", "cases"))
    phase = parser.parse_args().phase
    if phase == "cases":
        package("management-cases.sysml", CASES, cases)
    else:
        edit(CONFIG if phase == "configuration" else SAFETY, globals()[phase])
