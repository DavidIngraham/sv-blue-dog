"""Put structural policy in native queries shared by audit and regression.

The pinned editor owns every model edit. Python only constructs authoring calls;
the native query engine owns type selection, relationships and set operations.
"""

import argparse
import json

from navigation_observation_migration import edit
from requirement_query_migration import query, project

ROOT = "BlueDogAudit"


def intersection(left, right):
    """Express intersection using the upstream query library's set difference."""
    return (
        f"Except(source = {left}, exclude = Except(source = {left}, exclude = {right}))"
    )


def relationship(source, kind, direction="outgoing", depth=1):
    """Build a native relationship query expression."""
    return f'RelatedElements(source = {source}, relationshipKind = "{kind}", direction = "{direction}", maxDepth = {depth})'


def extend(editor):
    """Expose exact requirement sets and native audit predicates."""
    query(
        editor,
        ROOT,
        "Requirements",
        'WhereType(source = GoverningElements(), type = "RequirementUsage", exact = true)',
    )
    query(
        editor,
        ROOT,
        "Definitions",
        'WhereType(source = GoverningElements(), type = "RequirementDefinition", exact = true)',
    )
    query(
        editor,
        ROOT,
        "DeferredRequirements",
        intersection(
            "Requirements()", relationship("Deferred()", "typing", "incoming")
        ),
    )
    query(
        editor,
        ROOT,
        "CurrentRequirements",
        "Except(source = Requirements(), exclude = DeferredRequirements())",
    )
    query(
        editor,
        ROOT,
        "StudyRequirements",
        intersection(
            "Requirements()", relationship("StudyObjectives()", "typing", "incoming")
        ),
    )
    query(
        editor,
        ROOT,
        "CurrentStudyRequirements",
        intersection("CurrentRequirements()", "StudyRequirements()"),
    )
    query(
        editor,
        ROOT,
        "CurrentDesignRequirements",
        "Except(source = CurrentRequirements(), exclude = StudyRequirements())",
    )
    types = relationship("row", "typing")
    verifiers = relationship("row", "verification", "incoming")
    future = "Except(source = row, exclude = DeferredRequirements())->SequenceFunctions::size() == 0"
    study = "Except(source = row, exclude = StudyRequirements())->SequenceFunctions::size() == 0"
    query(
        editor,
        ROOT,
        "CoverageClassification",
        project(
            "Requirements()",
            "SysML::RequirementUsage",
            {
                "Future only": future,
                "Study objective": study,
            },
        ),
    )
    query(
        editor,
        ROOT,
        "CoverageChecks",
        project(
            "Requirements()",
            "SysML::RequirementUsage",
            {
                "Typed governing requirement": types
                + "->SequenceFunctions::size() != 0",
                "Current verification objective": f"({future}) or ({verifiers}->SequenceFunctions::size() != 0)",
            },
        ),
    )
    query(
        editor,
        ROOT,
        "RequirementIDs",
        'Project(source = Requirements(), columns = (Column(name = "IDs", cell = { in row : SysML::RequirementUsage; '
        + intersection("Definitions()", types)
        + "->ControlFunctions::collect { in definition : KerML::Root::Element; definition.declaredShortName } })))",
    )
    editor.delete(ROOT + "::Coverage")
    query(
        editor,
        ROOT,
        "Coverage",
        'Project(source = Requirements(), columns = (Column(name = "Requirement", path = "qualifiedName"), Column(name = "Definitions", cell = { in row : SysML::RequirementUsage; '
        + types
        + ' }), Column(name = "Verification", cell = { in row : SysML::RequirementUsage; '
        + verifiers
        + ' }), Column(name = "Satisfaction", cell = { in row : SysML::RequirementUsage; '
        + relationship("row", "satisfaction", "incoming")
        + " })))",
    )

    query(
        editor,
        ROOT,
        "DerivationRelationships",
        "WhereMetadata(source = GoverningElements(), 'metadata' = \"RequirementDerivation::DerivationMetadata\")",
    )
    original, derived = (
        f"WhereMetadata(source = row.ownedEndFeature, 'metadata' = \"RequirementDerivation::{metadata}\")->ControlFunctions::collect {{ in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }}"
        for metadata in ("OriginalRequirementMetadata", "DerivedRequirementMetadata")
    )
    query(
        editor,
        ROOT,
        "DerivationChecks",
        project(
            "DerivationRelationships()",
            "KerML::Kernel::Connector",
            {
                "Valid arity": f"({original}->SequenceFunctions::size() == 1) and ({derived}->SequenceFunctions::size() != 0)",
                "Requirement ends": f'(WhereType(source = {original}, type = "RequirementUsage", exact = true)->SequenceFunctions::size() == {original}->SequenceFunctions::size()) and (WhereType(source = {derived}, type = "RequirementUsage", exact = true)->SequenceFunctions::size() == {derived}->SequenceFunctions::size())',
                "Distinct ends": f"Except(source = {original}, exclude = {derived})->SequenceFunctions::size() == {original}->SequenceFunctions::size()",
            },
        ),
    )
    query(
        editor,
        ROOT,
        "GoverningDependencies",
        'WhereType(source = GoverningElements(), type = "Dependency")',
    )
    query(
        editor,
        ROOT,
        "GoverningRefinements",
        "WhereMetadata(source = GoverningDependencies(), 'metadata' = \"ModelingMetadata::Refinement\")",
    )
    query(
        editor,
        ROOT,
        "GoverningDesignBasis",
        "Except(source = GoverningDependencies(), exclude = GoverningRefinements())",
    )


def publication():
    """Generate native aliases; stage and apply with publication_query_edit.py."""
    from publication_query_edit import generate

    generate()


def impacts(*, replace_partial=False):
    """Move the audit's configured impact examples and expected reachability into SysML."""
    examples = (
        (
            "capsizeDerivation",
            "GorgeChallenge::capsizeRecovery",
            "derivation",
            "incoming",
        ),
        (
            "recoveryVerification",
            "BlueDogRequirements::recoveryEnergy",
            "verification",
            "incoming",
        ),
        (
            "qualificationVerification",
            "BlueDogRequirementsSurvival::capsizeQualificationRetention",
            "verification",
            "incoming",
        ),
        (
            "qualificationSatisfaction",
            "BlueDogRequirementsSurvival::capsizeQualificationRetention",
            "satisfaction",
            "incoming",
        ),
        (
            "emergencySatisfaction",
            "BlueDogRequirements::emergencyControl",
            "satisfaction",
            "incoming",
        ),
        (
            "supervisionAllocation",
            "BlueDogArchitectureLogical::LogicalVessel::supervision",
            "allocation",
            "outgoing",
        ),
    )

    def requests(editor):
        if replace_partial:
            editor.delete(ROOT + "::ImpactExamples")
            editor.delete(ROOT + "::ImpactRequests")
        editor.add_member(ROOT, "package", "ImpactExamples")
        for name, element, kind, direction in examples:
            owner = ROOT + "::ImpactExamples::" + name
            expression = 'Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 })))'
            query(
                editor,
                ROOT + "::ImpactExamples",
                name,
                expression,
                "This configured native impact query reaches a nonempty relationship context; it does not establish physical evidence.",
            )
            for field, value in (
                ("element", element),
                ("relationship", kind),
                ("direction", direction),
                ("depth", 2),
            ):
                editor.add_member(
                    owner,
                    "attribute",
                    field,
                    type="ScalarValues::Integer"
                    if field == "depth"
                    else "ScalarValues::String",
                    direction="in",
                    value=json.dumps(value),
                    default=True,
                )
        query(
            editor,
            ROOT,
            "ImpactRequests",
            'Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAudit::ImpactExamples")), type = "CalculationDefinition", exact = true), columns = (Column(name = "Element", path = "element"), Column(name = "Relationship", path = "relationship"), Column(name = "Direction", path = "direction"), Column(name = "Depth", path = "depth")))',
        )

    edit(ROOT, requests)
    if replace_partial:
        edit(ROOT, lambda editor: editor.delete(ROOT + "::ImpactRequest"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("structural", "publication", "impacts"))
    stage = parser.parse_args().stage
    if stage == "structural":
        edit(ROOT, extend)
    elif stage == "publication":
        publication()
    else:
        impacts()
