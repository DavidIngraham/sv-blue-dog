"""Author shared requirement queries and independent native presentation contracts.

The model owns scope, identities, relationships, statements and scenario order.
Python publication checks compare rendered cells/nodes with native observations.
This generator emits source text only; the pinned native batch editor parses,
executes candidate cases and writes the model documents.
"""

import hashlib
import json
from pathlib import Path

from requirement_query_migration import project

ROOT = Path(__file__).resolve().parents[2]
QUERIES = "BlueDogRequirementDocuments"
CHECKS = "BlueDogRegressionRequirementPresentation"
SCENARIOS = CHECKS + "Scenarios"


def count(expression):
    """Declare native sequence cardinality."""
    return f"({expression})->SequenceFunctions::size()"


def query(name, expression, purpose=None, inputs=""):
    """Declare a native query with optional discoverable Boolean objectives."""
    metadata = (
        ""
        if purpose is None
        else f"""metadata regression : BlueDogRegression::Case {{ purpose = {json.dumps(purpose)}; }}
metadata intendedUse : BlueDogRegression::IntendedUse;"""
    )
    return f"calc def {name} :> Query {{ {metadata}\n{inputs}\n{expression}\n}}"


def package(name, declarations):
    """Keep semantic responsibilities in cohesive model-owned packages."""
    return (
        f"package {name} {{\nprivate import DocumentQueries::*;\nprivate import ScalarValues::*;\n"
        + "\n".join(declarations)
        + "\n}\n"
    )


def shared_queries():
    """Own the same native records used by checks and publication aliases."""
    expressions = {
        "RequirementDefinitions": 'WhereType(source = BlueDogAudit::GoverningElements(), type = "RequirementDefinition")',
        "Requirements": 'Project(source = RequirementDefinitions(), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Status", path = "workStatus.status"), Column(name = "Statement", path = "documentation")))',
        "Derivations": """Project(source = WhereType(source = BlueDogAudit::GoverningElements(), type = "ConnectionUsage"), columns = (
Column(name = "Original", cell = { in row : KerML::Kernel::Connector; WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
Column(name = "Derived", cell = { in row : KerML::Kernel::Connector; WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
Column(name = "Status", path = "workStatus.status"), Column(name = "Rationale", path = "rationale.text")))""",
        "UseCaseLinks": """Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogMission::UseCases")), type = "UseCaseUsage"), properties = ("name", "documentation"), columns = (Column(name = "Requirement", cell = { in row : SysML::UseCaseUsage; row.objectiveRequirement.ownedSubsetting.subsettedFeature })))""",
        "SatisfactionLinks": """Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirements", "BlueDogRequirementsStructure", "BlueDogRequirementsEnvironment", "BlueDogRequirementsOperation", "BlueDogRequirementsHandling", "BlueDogRequirementsSafety", "BlueDogRequirementsCommunications", "BlueDogRequirementsSurvival", "BlueDogRequirementsEnergy", "BlueDogRequirementsPerformance", "BlueDogRequirementsWind"))), type = "RequirementUsage"), properties = ("name"), columns = (Column(name = "Design element", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1) })))""",
        "RationaleRows": 'Project(source = WhereMetadata(source = RequirementDefinitions(), metadata = "ModelingMetadata::Rationale"), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", path = "rationale.text")))',
        "IssueRows": 'Project(source = WhereMetadata(source = RequirementDefinitions(), metadata = "ModelingMetadata::Issue"), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", path = "issue.text")))',
        "VerificationSpecifications": """Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogVerificationRequirements", "BlueDogAnalysisReliability", "BlueDogVerificationChallenge"))), type = "VerificationCaseDefinition"), properties = ("shortName", "name", "documentation"), columns = (Column(name = "Verifies", cell = { in row : SysML::VerificationCaseDefinition; RelatedElements(source = row, relationshipKind = "verification", direction = "outgoing", maxDepth = 1) })))""",
    }
    for name, comment in (("Conditions", "conditions"), ("Notes", "notes")):
        expressions[name] = (
            f'''WhereText(source = Project(source = RequirementDefinitions(), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", cell = {{ in row : KerML::Root::Element; row.ownedElement->ControlFunctions::select {{ in e : KerML::Root::Element; e.declaredName == "{comment}" }}->ControlFunctions::collect {{ in c : KerML::Root::Comment; c.body }} }}))), columns = ("Text"), operator = "!=", value = "")'''
        )
    return {
        name: expression.replace(" metadata = ", " 'metadata' = ")
        for name, expression in expressions.items()
    }


def requirement_cases():
    """Preserve independent scope expectations previously embedded in pytest."""
    definitions = QUERIES + "::RequirementDefinitions()"
    requirements = QUERIES + "::Requirements()"
    declarations = []
    catalog = {"Reviewed definitions": count(definitions) + " == 257"}
    for identity in ("M-001", "C-000", "E-009", "T-001"):
        catalog[identity] = (
            count(
                f'WhereFeature(source = {definitions}, feature = "shortName", operator = "==", value = "{identity}")'
            )
            + " == 1"
        )
    declarations.append(
        query(
            "registerScope",
            project(
                'Named(qualifiedName = "BlueDogRequirements")',
                "KerML::Root::Element",
                catalog,
            ),
            "The reviewed register contains 257 distinct definitions and the required mission, challenge, environment and traceability identities.",
        )
    )
    declarations.append(
        query(
            "definitionStatus",
            project(
                definitions,
                "KerML::Root::Element",
                {
                    "Open model work": count(
                        'WhereFeature(source = row, feature = "workStatus.status", operator = "==", value = "ModelingMetadata::StatusKind::open")'
                    )
                    + " == 1",
                    "Nonempty ID": 'row.declaredShortName != ""',
                },
            ),
            "Every declared requirement definition remains open model work, independent of physical verification.",
        )
    )
    concise = "^[[:space:]]*[^[:space:]]+([[:space:]]+[^[:space:]]+){0,44}[[:space:]]*$"
    word_filter = f'WhereText(source = {requirements}, columns = ("Statement"), operator = "matches", value = "{concise}")'
    notes_filter = f'WhereText(source = {requirements}, columns = ("Statement"), operator = "matches", value = "Verification uses|Aggregate requirement|Shared verification context")'
    declarations.append(
        query(
            "statementSeparation",
            project(
                'Named(qualifiedName = "BlueDogRequirements")',
                "KerML::Root::Element",
                {
                    "Concise statements": count(word_filter)
                    + " == "
                    + count(definitions),
                    "Supporting prose kept separate": count(notes_filter) + " == 0",
                },
            ),
            "Statements have at most 45 whitespace-delimited words; supporting explanations remain in their own model records.",
        )
    )
    for name, requirement in (
        ("prepare", "BlueDogRequirements::transportability"),
        ("sailGorge", "BlueDogRequirements::roundTrip"),
        ("sailOcean", "BlueDogGoals::hawaiiVoyage"),
        ("monitor", "BlueDogRequirements::telemetryEquipment"),
        ("recover", "BlueDogRequirements::emergencyControl"),
        ("maintain", "BlueDogRequirements::serviceability"),
        ("avoidTraffic", "BlueDogRequirements::trafficSafety"),
        ("presentNavigationSignals", "BlueDogRequirements::navigationConspicuity"),
    ):
        objective = "row.objectiveRequirement.ownedSubsetting.subsettedFeature"
        declarations.append(
            query(
                name + "Objective",
                project(
                    f'Named(qualifiedName = "BlueDogMission::UseCases::{name}")',
                    "SysML::UseCaseUsage",
                    {
                        "One objective": count(objective) + " == 1",
                        "Reviewed requirement": f'{objective}->ControlFunctions::collect {{ in e : KerML::Core::Feature; e.qualifiedName }} == "{requirement}"',
                    },
                ),
                "The use case retains its independently reviewed mission requirement objective.",
            )
        )
    for name, subject in (
        ("recoveryPropulsion", "BlueDogArchitecture::MissionContext::boat"),
        ("commandIntegrity", "BlueDogArchitecture::Communications::commandGateway"),
    ):
        related = 'RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1)'
        declarations.append(
            query(
                name + "Subject",
                project(
                    f'Named(qualifiedName = "BlueDogRequirements::{name}")',
                    "SysML::RequirementUsage",
                    {
                        "Reviewed satisfaction subject": f'{related}->ControlFunctions::collect {{ in e : KerML::Root::Element; e.qualifiedName }} == "{subject}"'
                    },
                ),
                "Candidate satisfaction assertions preserve their declared architecture subjects without claiming verification.",
            )
        )
    deferred = [
        "BlueDogRequirements::regulatoryClassification",
        *(
            "BlueDogRequirementsEnvironment::" + n
            for n in (
                "oceanEnvironment",
                "oceanWind",
                "oceanWaves",
                "oceanCurrent",
                "oceanSurvivalWind",
                "oceanSurvivalWaves",
                "saltwaterExposure",
            )
        ),
        *(
            "BlueDogRequirementsEnergy::" + n
            for n in ("sustainedEnergyFeasibility", "repeatableCycleBalance")
        ),
    ]
    declarations.append(
        query(
            "unclaimedSatisfaction",
            project(
                "Named(qualifiedName = ("
                + ",".join(json.dumps(n) for n in deferred)
                + "))",
                "SysML::RequirementUsage",
                {
                    "No satisfaction assertion": count(
                        'RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1)'
                    )
                    + " == 0"
                },
            ),
            "Regulatory classification and deferred ocean/endurance obligations retain no candidate satisfaction claim.",
        )
    )
    context = {}
    for phrase in (
        "1800 scheduled one-second epochs",
        "20 flexible branched stems",
        "600 seconds",
    ):
        context[phrase] = (
            count(
                f'WhereText(source = {QUERIES}::Conditions(), columns = ("Text"), operator = "matches", value = "{phrase}")'
            )
            + " != 0"
        )
    context["Vegetation verification identity"] = (
        count(
            f'WhereFeature(source = {QUERIES}::VerificationSpecifications(), feature = "shortName", operator = "==", value = "V-N-053")'
        )
        + " == 1"
    )
    declarations.append(
        query(
            "qualificationContext",
            project(
                'Named(qualifiedName = "BlueDogRequirements")',
                "KerML::Root::Element",
                context,
            ),
            "Qualification sampling, vegetation density and telemetry freshness remain normative conditions, with the declared vegetation verification identity.",
        )
    )
    verification = 'RelatedElements(source = row, relationshipKind = "verification", direction = "outgoing", maxDepth = 1)'
    declarations.append(
        query(
            "vegetationObjectives",
            project(
                'Named(qualifiedName = "BlueDogVerificationRequirements::SubmergedWeedPassageVerification")',
                "SysML::VerificationCaseDefinition",
                {
                    name: count(
                        f'WhereFeature(source = {verification}, feature = "declaredName", operator = "==", value = "{name}")'
                    )
                    + " == 1"
                    for name in ("weedPassageSpeed", "weedPassageSteering")
                },
            ),
            "The vegetation procedure retains both speed and steering objectives.",
        )
    )
    original = "WhereMetadata(source = row.ownedEndFeature, 'metadata' = \"RequirementDerivation::OriginalRequirementMetadata\")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature.declaredName }"
    no_status = (
        count(
            "WhereMetadata(source = row, 'metadata' = \"ModelingMetadata::StatusInfo\")"
        )
        + " == 0"
    )
    open_status = (
        count(
            'WhereFeature(source = row, feature = "workStatus.status", operator = "==", value = "ModelingMetadata::StatusKind::open")'
        )
        + " == 1"
    )
    status = f'((({original}) == "structuralIntegrity") and ({no_status})) or ((({original}) != "structuralIntegrity") and ({open_status}))'
    declarations.append(
        query(
            "derivationStatus",
            project(
                'WhereType(source = BlueDogAudit::GoverningElements(), type = "ConnectionUsage")',
                "KerML::Kernel::Connector",
                {"Declared relationship status": status},
            ),
            "Construction derivations have no invented status; other reviewed derivations retain their open status.",
        )
    )
    return package(CHECKS, declarations)


def scenario_cases():
    """Check mission participants and exact declared action order natively."""
    scenarios = {
        "normal": (
            "NormalSailing",
            (
                ("observe", "ObserveWind"),
                ("select", "SelectSailingCommand"),
                ("actuate", "ApplySailingCommand"),
            ),
        ),
        "traffic": (
            "TrafficEncounter",
            (
                ("observe", "ObserveTraffic"),
                ("navigate", "ObserveNavigation"),
                ("assess", "AssessEncounter"),
                ("select", "SelectAvoidanceManeuver"),
                ("execute", "ExecuteAndReassess"),
            ),
        ),
        "recovery": (
            "AbortAndRecover",
            tuple(
                zip(
                    (
                        "abort",
                        "signal",
                        "navigate",
                        "observe",
                        "boundary",
                        "reserve",
                        "plan",
                        "recover",
                        "persist",
                        "actuate",
                        "record",
                    ),
                    (
                        "LatchAbort",
                        "RecordAndSignalAbort",
                        "ObserveNavigation",
                        "ObserveTraffic",
                        "AssessRecoveryBoundary",
                        "ObserveReserve",
                        "SelectReachableShore",
                        "RecoverAndReassess",
                        "PersistRecoveryAuthorization",
                        "ApplyRecoveryCommand",
                        "RecordRecoveryOutcome",
                    ),
                    strict=True,
                )
            ),
        ),
    }
    declarations = [
        "part def Scenario { attribute viewName : String; attribute behaviorName : String; }"
    ]
    for label, (name, steps) in scenarios.items():
        behavior = "BlueDogMethod::Scenarios::" + name
        declarations.append(
            f'part {label} : Scenario {{ attribute :>> viewName = "Page_architecture_{label}::scenario"; attribute :>> behaviorName = "{behavior}"; }}'
        )
        descendants = (
            f'Descendants(source = Named(qualifiedName = "{behavior}"), maxDepth = 1)'
        )
        actions = (
            f'WhereType(source = {descendants}, type = "ActionUsage", exact = true)'
        )
        edges = f'WhereType(source = {descendants}, type = "SuccessionAsUsage", exact = true)'
        predicates = {
            "Action count": count(actions) + f" == {len(steps)}",
            "Succession count": count(edges) + f" == {len(steps) - 1}",
        }
        for step, definition in steps:
            typed = f'RelatedElements(source = Named(qualifiedName = "{behavior}::{step}"), relationshipKind = "typing", direction = "outgoing", maxDepth = 1)'
            predicates[step + " definition"] = (
                f'{typed}->ControlFunctions::collect {{ in e : KerML::Root::Element; e.qualifiedName }} == "BlueDogMethod::Scenarios::{definition}"'
            )
        for (left, _), (right, _) in zip(steps, steps[1:]):
            selected = f'{edges}->ControlFunctions::select {{ in edge : KerML::Kernel::Connector; edge.sourceFeature.declaredName == "{left}" and (edge.targetFeature->ControlFunctions::collect {{ in e : KerML::Core::Feature; e.declaredName }}) == "{right}" }}'
            predicates[left + " before " + right] = count(selected) + " == 1"
        declarations.append(
            query(
                label + "Order",
                project(
                    f'Named(qualifiedName = "{behavior}")',
                    "KerML::Root::Element",
                    predicates,
                ),
                "The descriptive scenario retains its reviewed action definitions and explicit control order; this does not establish implemented hardware behavior.",
            )
        )
    declarations.append(
        query(
            "Scenarios",
            f'Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = "{SCENARIOS}")), type = "PartUsage", exact = true), type = "{SCENARIOS}::Scenario"), columns = (Column(name = "View", path = "viewName"), Column(name = "Behavior", path = "behaviorName")))',
        )
    )
    operations = 'Named(qualifiedName = ("BlueDogMission::UseCases::sailGorge", "BlueDogMission::UseCases::avoidTraffic"))'
    declarations.append(
        query(
            "Operations",
            f'Project(source = {operations}, columns = (Column(name = "Objective", cell = {{ in row : SysML::UseCaseUsage; row.objectiveRequirement.declaredName }}), Column(name = "Actors", cell = {{ in row : SysML::UseCaseUsage; RelatedElements(source = row.actorParameter, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) }})))',
        )
    )
    declarations.append(
        query(
            "trafficParticipant",
            project(
                'Named(qualifiedName = "BlueDogMission::UseCases::avoidTraffic")',
                "SysML::UseCaseUsage",
                {
                    "External vessel actor": count(
                        'WhereFeature(source = RelatedElements(source = row.actorParameter, relationshipKind = "typing", direction = "outgoing", maxDepth = 1), feature = "qualifiedName", operator = "==", value = "BlueDogArchitecture::OtherVessel")'
                    )
                    + " == 1"
                },
            ),
            "The traffic use case retains its external-vessel participant.",
        )
    )
    participants = 'WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogArchitecture::MissionContext"), maxDepth = 1), type = "PartUsage", exact = true)'
    declarations.append(
        query(
            "Participants",
            "Project(source = "
            + participants
            + ', columns = (Column(name = "Definition", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) })))',
        )
    )
    predicates = {"Five participants": count(participants) + " == 5"}
    for member, definition in (
        ("boat", "Boat"),
        ("operator", "Operator"),
        ("shoreSupport", "ShoreSupport"),
        ("environment", "Environment"),
        ("traffic", "OtherVessel"),
    ):
        typed = f'RelatedElements(source = Named(qualifiedName = "BlueDogArchitecture::MissionContext::{member}"), relationshipKind = "typing", direction = "outgoing", maxDepth = 1)'
        predicates[member] = (
            count(
                f'WhereFeature(source = {typed}, feature = "qualifiedName", operator = "==", value = "BlueDogArchitecture::{definition}")'
            )
            + " == 1"
        )
    declarations.append(
        query(
            "missionParticipants",
            project(
                'Named(qualifiedName = "BlueDogArchitecture::MissionContext")',
                "KerML::Root::Element",
                predicates,
            ),
            "The mission context retains boat, operator, shore support, environment and external traffic roles.",
        )
    )
    return package(SCENARIOS, declarations)


def main():
    """Emit native candidate documents and guarded publication-alias replacements."""
    expressions = shared_queries()
    documents = {
        "models/vehicle/verification/requirement-document-queries.sysml": package(
            QUERIES,
            [query(name, expression) for name, expression in expressions.items()],
        ),
        "models/vehicle/verification/regression/requirement-presentation.sysml": requirement_cases(),
        "models/vehicle/verification/regression/scenario-presentation.sysml": scenario_cases(),
    }
    (ROOT / "build/analysis/requirement-presentation-documents.json").write_text(
        json.dumps(documents, indent=2) + "\n", encoding="utf-8"
    )
    from tools.boat_analysis.model.install import REVISION, RELEASE

    payload = dict(
        revision=REVISION,
        release=RELEASE,
        sourceHash=hashlib.sha256(
            (ROOT / "tools/publishing/reference.sysml")
            .read_text(encoding="utf-8")
            .encode()
        ).hexdigest(),
        snippets={
            "BlueDogDocuments::"
            + name: f"calc def {name} :> DocumentQueries::Query {{ {QUERIES}::{name}() }}"
            for name in expressions
        },
    )
    (ROOT / "build/analysis/requirement-presentation-aliases.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print("Prepared three native packages and ten publication aliases")


if __name__ == "__main__":
    main()
