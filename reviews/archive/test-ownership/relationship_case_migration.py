"""Author native coverage and relationship expectations, without Python verdicts."""

from authoring import package
from requirement_query_migration import query, project
from structure_query_migration import intersection, relationship

ROOT = "BlueDogRegressionRelationships"


def count(expression):
    """Spell the pinned query engine's native collection-size operation."""
    return expression + "->SequenceFunctions::size()"


def check(editor, root, name, source, predicates, purpose):
    """Declare a discoverable native Boolean query over an explicit subject."""
    query(
        editor, root, name, project(source, "KerML::Root::Element", predicates), purpose
    )


def links(kind, source, target):
    """Select native dependencies by both resolved endpoint identities."""
    pool = "GoverningRefinements" if kind == "refinement" else "GoverningDesignBasis"
    return (
        f"BlueDogAudit::{pool}()->ControlFunctions::select {{ in link : KerML::Root::Dependency; "
        f'(link.client->ControlFunctions::select {{ in e : KerML::Root::Element; e.qualifiedName == "{source}" }}->SequenceFunctions::size() != 0) and '
        f'(link.supplier->ControlFunctions::select {{ in e : KerML::Root::Element; e.qualifiedName == "{target}" }}->SequenceFunctions::size() != 0) }}'
    )


def build(editor, root):
    """Own the reviewed requirement scope and independent relationship distinctions."""
    editor.add_import(root, "DocumentQueries::*", visibility="private")
    anchor = 'Named(qualifiedName = "BlueDog")'
    query(
        editor,
        root,
        "governingCoverage",
        "BlueDogAudit::CoverageChecks()",
        "Every governing requirement has a type, and every current obligation has a declared verification objective. These are plans, not executed evidence.",
    )
    query(
        editor,
        root,
        "derivationStructure",
        "BlueDogAudit::DerivationChecks()",
        "Each derivation has one original and nonempty distinct requirement ends; selected allocations are not inferred implications.",
    )
    check(
        editor,
        root,
        "reviewedScope",
        anchor,
        {
            "Governing requirements": count("BlueDogAudit::Requirements()") + " == 257",
            "Current obligations": count("BlueDogAudit::CurrentRequirements()")
            + " == 245",
            "Current design requirements": count(
                "BlueDogAudit::CurrentDesignRequirements()"
            )
            + " == 243",
            "Current study objectives": count(
                "BlueDogAudit::CurrentStudyRequirements()"
            )
            + " == 2",
            "Future obligations": count("BlueDogAudit::DeferredRequirements()")
            + " == 12",
            "Declared derivations": count("BlueDogAudit::DerivationRelationships()")
            + " == 67",
            "Future scope includes undeveloped verification": count(
                'WhereRelated(source = BlueDogAudit::DeferredRequirements(), relationshipKind = "verification", direction = "incoming", maxDepth = 1, exists = false)'
            )
            + " != 0",
        },
        "Preserve the independently reviewed current/future and design/study scope, without interpreting future applicability as a verification verdict.",
    )
    study_ids = (
        relationship("row", "typing")
        + "->ControlFunctions::collect { in t : KerML::Root::Element; t.declaredShortName }"
    )
    check(
        editor,
        root,
        "studyIdentities",
        "BlueDogAudit::StudyRequirements()",
        {
            "Declared study identity": f'({study_ids} == "L-101") or ({study_ids} == "L-102")',
        },
        "L-101 and L-102 remain study objectives rather than design obligations.",
    )
    challenge = 'Descendants(source = Named(qualifiedName = "GorgeChallenge"))'
    query(
        editor,
        root,
        "challengeIndependence",
        project(
            f'WhereType(source = {challenge}, type = "Dependency")',
            "KerML::Root::Dependency",
            {
                "Internal clients": count(
                    f"Except(source = row.client, exclude = {challenge})"
                )
                + " == 0",
                "Internal suppliers": count(
                    f"Except(source = row.supplier, exclude = {challenge})"
                )
                + " == 0",
            },
        ),
        "Challenge-owned dependencies remain wholly independent of Blue Dog design elements.",
    )
    boat = f'Except(source = Except(source = BlueDogAudit::GoverningElements(), exclude = {challenge}), exclude = Descendants(source = Named(qualifiedName = "BlueDogGoals")))'
    adopted = (
        "BlueDogAudit::GoverningDependencies()->ControlFunctions::select { in link : KerML::Root::Dependency; ("
        + count(intersection("link.client", boat))
        + " != 0) and ("
        + count(intersection("link.supplier", challenge))
        + " != 0) }"
    )
    check(
        editor,
        root,
        "challengeAdoption",
        anchor,
        {"Explicit boat adoption": count(adopted) + " != 0"},
        "Blue Dog requirements explicitly adopt the independently owned challenge.",
    )

    refinements = [
        (
            "course",
            "BlueDogRequirements::roundTrip",
            "GorgeChallenge::courseCompletion",
        ),
        (
            "observation",
            "BlueDogRequirements::communications",
            "GorgeChallenge::liveObservation",
        ),
        *(
            (
                name,
                "BlueDogRequirementsEnergy::" + name + "Criterion",
                "BlueDogRequirementsEnergy::" + name[0].lower() + name[1:],
            )
            for name in (
                "SustainedReserveProtection",
                "RepeatableCycleBalance",
                "PeakSupplyCapability",
                "HarvestCampaignCoverage",
            )
        ),
        (
            "duration",
            "BlueDogRequirementsPerformance::PassageDurationCriterion",
            "BlueDogRequirementsPerformance::passageDuration",
        ),
        (
            "energyCadence",
            "BlueDogRequirementsOperation::energyEstimateCadence",
            "BlueDogRequirements::energyAwareness",
        ),
        (
            "traffic",
            "BlueDogRequirements::trafficSafety",
            "GorgeChallenge::trafficCoexistence",
        ),
        (
            "weeds",
            "BlueDogRequirementsEnvironment::submergedWeedPassage",
            "BlueDogRequirementsWind::vegetationResilience",
        ),
    ]
    for name, source, target in refinements:
        check(
            editor,
            root,
            "refinement" + name,
            f'Named(qualifiedName = "{source}")',
            {
                "Refinement exists": count(links("refinement", source, target))
                + " != 0",
                "No plain dependency duplicate": count(
                    links("dependency", source, target)
                )
                + " == 0",
            },
            f"{source} refines {target}; refinement is distinct from a supporting design dependency.",
        )
    dependencies = [
        *(
            (
                name,
                "BlueDogRequirementsPerformance::" + name + "Criterion",
                "BlueDogRequirementsPerformance::" + target,
            )
            for name, target in (
                ("LegProgress", "legProgress"),
                ("MissionReliability", "missionSuccessProbability"),
                ("FailureRate", "failureRateBudget"),
            )
        ),
        (
            "recovery",
            "BlueDogRequirements::recoveryPropulsion",
            "GorgeChallenge::autonomousShoreRecovery",
        ),
        *(
            (name, "BlueDogRequirements::" + name, "BlueDog::DesignIntent")
            for name in ("transportability", "desktopManufacture", "serviceability")
        ),
        (
            "endurance",
            "BlueDogRequirements::multiDayEndurance",
            "BlueDogRequirements::roundTrip",
        ),
    ]
    for name, source, target in dependencies:
        check(
            editor,
            root,
            "dependency" + name,
            f'Named(qualifiedName = "{source}")',
            {
                "Design basis exists": count(links("dependency", source, target))
                + " != 0",
                "No refinement claim": count(links("refinement", source, target))
                + " == 0",
            },
            f"{source} depends on {target}; a provisional basis does not assert refinement or derivation.",
        )
    forbidden = [
        (
            "cadence",
            "BlueDogRequirements::energyAwareness",
            "BlueDogRequirementsOperation::energyEstimateCadence",
        ),
        (
            "traffic",
            "GorgeChallenge::trafficCoexistence",
            "BlueDogRequirements::trafficSafety",
        ),
        (
            "signals",
            "GorgeChallenge::navigationRules",
            "BlueDogRequirements::navigationConspicuity",
        ),
        (
            "logging",
            "BlueDogRequirements::resetRecovery",
            "BlueDogRequirementsOperation::logInterruptionDurability",
        ),
        (
            "sailingMission",
            "GorgeChallenge::sailingPropulsion",
            "BlueDogRequirements::roundTrip",
        ),
        (
            "oceanEnergy",
            "BlueDogGoals::hawaiiVoyage",
            "BlueDogRequirementsEnergy::sustainedEnergyFeasibility",
        ),
    ]
    for name, source, target in forbidden:
        selected = (
            relationship("row", "derivation")
            + f'->ControlFunctions::select {{ in e : KerML::Root::Element; e.qualifiedName == "{target}" }}'
        )
        check(
            editor,
            root,
            "noDerivation" + name,
            f'Named(qualifiedName = "{source}")',
            {"No entailed allocation": count(selected) + " == 0"},
            f"{source} does not logically entail {target}.",
        )
    for name in ("transportability", "desktopManufacture", "serviceability"):
        check(
            editor,
            root,
            "ownerConstraint" + name,
            f'Named(qualifiedName = "BlueDogRequirements::{name}")',
            {
                "Not mission-derived": count(
                    relationship("row", "derivation", "incoming")
                )
                + " == 0"
            },
            "Owner design constraints have their independent design-intent basis.",
        )
    for name, source in (
        ("CruiseReliability", "BlueDogAnalysisReliability::CruiseReliability"),
        (
            "EnergyReadiness",
            "BlueDogRequirementsEnergy::EnergyEvidenceReadinessCriterion",
        ),
    ):
        check(
            editor,
            root,
            "studyNotRefinement" + name,
            f'Named(qualifiedName = "{source}")',
            {
                "No formal refinement": count(relationship("row", "refinement"))
                + " == 0"
            },
            "A comparison study or readiness assessment is not a formal requirement refinement.",
        )
    check(
        editor,
        root,
        "enduranceNotOcean",
        anchor,
        {
            "No ocean basis": count(
                links(
                    "dependency",
                    "BlueDogRequirements::multiDayEndurance",
                    "BlueDogGoals::hawaiiVoyage",
                )
            )
            + " == 0"
        },
        "The current endurance obligation has its river-mission basis, not an inferred ocean-goal basis.",
    )


if __name__ == "__main__":
    package("relationship-cases.sysml", ROOT, build)
