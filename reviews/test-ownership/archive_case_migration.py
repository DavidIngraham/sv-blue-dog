"""Author native archive checks as one reviewed document batch.

Observations come from immutable evidence projections. All predicates below are
SysML expressions, evaluated by the pinned runtime, never Python test oracles.
"""

import json
from pathlib import Path

from tools.boat_analysis.evidence.archive_observations import projections

ROOT = Path(__file__).resolve().parents[2]
CHECKS = "BlueDogRegressionArchiveChecks"
DATA = {p.name: p for p in projections()}


def size(expression):
    """Spell native sequence cardinality without evaluating it in Python."""
    return f"({expression})->SequenceFunctions::size()"


def every(expression, predicate, kind="Real", variable="value"):
    """Bind a native universal predicate over a homogeneous observation column."""
    return f"({expression})->ControlFunctions::forAll {{ in {variable} : {kind}; {predicate} }}"


def selected_count(expression, predicate, kind="String", variable="value"):
    """Declare native selection and count for catalog/outcome coverage."""
    return size(
        f"({expression})->ControlFunctions::select {{ in {variable} : {kind}; {predicate} }}"
    )


def case(name, purpose, predicates, members="", base=""):
    """Declare a discoverable case with independent, nonempty native objectives."""
    assert predicates
    constraints = "\n".join(f"require constraint {{ {p} }}" for p in predicates)
    return f"""analysis {name}{" : " + base if base else ""} {{
metadata regression : BlueDogRegression::Case {{ purpose = {json.dumps(purpose)}; }}
metadata intendedUse : BlueDogRegression::IntendedUse;
{members}
objective expected {{ {constraints} }}
}}"""


def document(root, members):
    """Keep each engineering subject in a separate native OOSEM package."""
    return f"""package {root} {{
private import ScalarValues::*;
private import DocumentQueries::*;
private import BlueDogRegressionReferenceBenchmarks::Near;
private import {CHECKS}::*;
doc /* Native checks over immutable historical observations. These are model-validation cases, not current-design inputs, new solver runs or physical qualification evidence. */
{chr(10).join(members)}
}}
"""


def curve_predicate(curve):
    """Bind one archived curve to the shared native sampling/residual check."""
    return (
        "CurveConsistent("
        + ", ".join(
            curve + "." + f
            for f in (
                "heels",
                "successfulHeels",
                "failedHeels",
                "massResiduals",
                "pitchTorques",
                "failedEquilibria",
            )
        )
        + ")"
    )


def helpers():
    """Define common archived numerical screens, separate from current acceptance."""
    diagnostic_inputs = "\n".join(
        f"in {prefix}{field} : {kind} [*] ordered nonunique;"
        for prefix in ("failed", "diagnostic")
        for field, kind in (
            ("Densities", "Real"),
            ("Trims", "Real"),
            ("Heels", "Real"),
            ("States", "String"),
        )
    )
    dimensions = " and ".join(
        f"{size(prefix + field)} == {size(prefix + 'Heels')}"
        for prefix in ("failed", "diagnostic")
        for field in ("Densities", "Trims", "States")
    )
    correspondences = []
    for left, right in (("failed", "diagnostic"), ("diagnostic", "failed")):
        match = " and ".join(
            f"{left}{field}#(i) == {right}{field}#(j)"
            for field in ("Densities", "Trims", "Heels", "States")
        )
        count = selected_count(f"1..{size(right + 'Heels')}", match, "Integer", "j")
        correspondences.append(
            f"(if {size(left + 'Heels')} == 0 ? true else (if {size(right + 'Heels')} == 0 ? false else {every('1..' + size(left + 'Heels'), count + ' > 0', 'Integer', 'i')}))"
        )
    synthetic = []
    for name, arguments, expected in (
        ("matchingDiagnostic", '1000,90,45,"sealed",1000,90,45,"sealed"', True),
        ("missingDiagnostic", '1000,90,45,"sealed",(),(),(),()', False),
        ("wrongDiagnosticDensity", '1000,90,45,"sealed",1025,90,45,"sealed"', False),
        ("wrongDiagnosticHeel", '1000,90,45,"sealed",1000,90,46,"sealed"', False),
        (
            "wrongDiagnosticState",
            '1000,90,45,"sealed",1000,90,45,"full_water_retention"',
            False,
        ),
        ("unexpectedDiagnostic", '(),(),(),(),1000,90,45,"sealed"', False),
        ("misalignedDiagnostic", '1000,90,45,"sealed",(),90,45,"sealed"', False),
    ):
        synthetic.append(
            case(
                name,
                "Failed recovery samples and diagnostic records must correspond in medium, trim, heel and ingress state.",
                [f"PitchDiagnosticsComplete({arguments}) == {str(expected).lower()}"],
            )
        )
    return f"""package {CHECKS} {{
private import ScalarValues::*;
doc /* Historical solver-record consistency, using the independently reviewed residual bounds and 49-point recovery grids. These checks cannot qualify a vessel or establish physical validation. */
calc def CurveConsistent {{
in heels : Real [*] ordered nonunique;
in successfulHeels : Real [*] ordered nonunique;
in failedHeels : Real [*] ordered nonunique;
in massResiduals : Real [*] ordered nonunique;
in pitchTorques : Real [*] ordered nonunique;
in recordedFailures : Integer;
return consistent : Boolean;
{size("heels")} == 49 and {size("successfulHeels")} + {size("failedHeels")} == {size("heels")} and
{size("massResiduals")} == {size("successfulHeels")} and {size("pitchTorques")} == {size("successfulHeels")} and
recordedFailures == {size("failedHeels")} and
{every("massResiduals", "RealFunctions::abs(value) < 1e-5")} and
{every("pitchTorques", "RealFunctions::abs(value) < 1e-4")}
}}
calc def MarginsPass {{
in values : Real [*] ordered nonunique;
return pass : Boolean;
{every("values", "value >= -1e-4")}
}}
calc def MaximumDifference {{
in leftValues : Real [1..*] ordered nonunique;
in rightValues : Real [1..*] ordered nonunique;
return maximum : Real;
((1..{size("leftValues")})->ControlFunctions::collect {{ in i : Integer; RealFunctions::abs(leftValues#(i) - rightValues#(i)) }})
->ControlFunctions::reduce {{ in x : Real; in y : Real; NumericalFunctions::max(x,y) }}
}}
calc def PitchDiagnosticsComplete {{
{diagnostic_inputs}
return complete : Boolean;
if not ({dimensions}) ? false else ({" and ".join(correspondences)})
}}
{chr(10).join(synthetic)}
}}
"""


def search_cases(label):
    """Own search coverage, independent numerical bounds and current control domains."""
    data = DATA[label.lower() + "-search-observations"].namespace
    row = data + "::record"
    members = [
        case(
            "recordedSearch",
            "The retained search is an unqualified coarse numerical result with the reviewed design/state dimensions.",
            [
                f"not {row}.qualified",
                f"{row}.coarseFeasible",
                f"{size(row + '.designNames')} == 29",
                f"{size(row + '.stateIndices')} == 8",
                f"{row}.maximumResidual < 1e-4",
                f"{row}.minimumMargin >= -1e-4",
                *(
                    [
                        f"MarginsPass(({row}.route#(1), {row}.route#(2), {row}.route#(3)))"
                    ]
                    if label == "Baseline"
                    else []
                ),
                f"MarginsPass(({row}.westerlyRoute#(1), {row}.westerlyRoute#(2), {row}.westerlyRoute#(3)))",
            ],
        )
    ]
    disclosures = [("scope", "global optimum")]
    if label == "Bingen":
        disclosures.append(("energyConstraintScope", "finite storage/reserve"))
    columns = ",".join(
        f'Column(name = "{field}", cell = {{ in row : KerML::Root::Element; WhereFeature(source = row, feature = "{field}", operator = "matches", value = "{pattern}")->SequenceFunctions::size() == 1 }})'
        for field, pattern in disclosures
    )
    members.append(f'''calc def scopeDisclosure :> Query {{
metadata regression : BlueDogRegression::Case {{ purpose = "The retained search states its numerical scope without claiming a global optimum or replacing chronological storage analysis."; }}
metadata intendedUse : BlueDogRegression::IntendedUse;
Project(source = Named(qualifiedName = "{row}"), columns = ({columns}))
}}''')
    if label == "Bingen":
        bounds = []
        for index in range(29):
            bound = f"{data}::bound{index}"
            bounds += [
                f"{bound}.lower < {bound}.upper",
                f"{bound}.value >= {bound}.lower - 1e-9",
                f"{bound}.value <= {bound}.upper + 1e-9",
            ]
        members.append(
            case(
                "freeDesignBounds",
                "Every retained design coordinate lies inside its independently recorded free search interval.",
                bounds,
            )
        )
        members.append(
            case(
                "searchDomain",
                "The historical Bingen search uses the challenge profile and normalized initial/seed dimensions; daily energy balance is not an instantaneous constraint.",
                [
                    f"{row}.budgetPerPhase >= 40",
                    f"{size(row + '.seed')} == 77",
                    f"{size(row + '.initial')} == 77",
                    every(row + ".seed", "value >= 0 and value <= 1"),
                    f'{row}.routeProfile == "challenge"',
                    f"not {row}.requiresEastProgress",
                ],
            )
        )
        for index in range(8):
            state = f"{data}::state{index}.values"
            members.append(
                case(
                    f"controlDomain{index}",
                    "Recorded signed controls are interpreted in tack coordinates and checked against the native study-plan domain.",
                    [
                        f"{state}#(3) * tack >= BlueDogAnalysisOperating::Inputs.stateLower#(3) - 1e-8",
                        f"{state}#(3) * tack <= BlueDogAnalysisOperating::Inputs.stateUpper#(3) + 1e-8",
                        f"RealFunctions::abs({state}#(6)) <= BlueDogAnalysisOperating::Inputs.stateUpper#(6) + 1e-8",
                    ],
                    f"attribute tack : Real = if {state}#(2) > 0 ? 1 else -1;",
                )
            )
    return document("BlueDogRegressionArchive" + label + "Search", members)


def replay_cases(label):
    """Check full sensitivity coverage and the implication of claimed static passes."""
    data = DATA[label.lower() + "-replay-observations"].namespace
    names = data + "::record.scenarioNames"
    members = [
        case(
            "sensitivityCoverage",
            "The retained replay contains each of the six declared sensitivity subjects and remains unqualified.",
            [
                f"not {data}::record.qualified",
                f"{size(names)} == 6",
                *(
                    selected_count(names, f'value == "{name}"') + " == 1"
                    for name in (
                        "nominal",
                        "construction",
                        "aerodynamic",
                        "hydrodynamic",
                        "energy",
                        "combined",
                    )
                ),
            ],
        )
    ]
    for index in range(6):
        row = f"{data}::scenario{index}"
        predicates = [
            f"not {row}.qualified",
            f"{size(row + '.caseIndices')} == 8",
            f"{size(row + '.curveIndices')} == 4",
            f"{size(row + '.energyConstraintsEnforced')} == 8",
            every(row + ".constrainedAttemptFeasible", "not value", "Boolean"),
            f"{size(row + '.constrainedAttemptMargins')} == {size(row + '.constrainedAttemptFeasible')}",
        ]
        static = [
            f"{row}.numericallyBalanced",
            f"{row}.minimumOperatingMargin >= -1e-4",
            f"MarginsPass({row}.structuralMargins)",
            f"MarginsPass(({row}.route#(1),{row}.route#(2),{row}.route#(3)))",
            f"MarginsPass(({row}.westerlyRoute#(1),{row}.westerlyRoute#(2),{row}.westerlyRoute#(3)))",
        ]
        for ci in range(4):
            curve = row + f".curve{ci}"
            predicates.append(curve_predicate(curve))
            static += [
                f"{curve}.failedEquilibria == 0",
                f"{curve}.minimumInteriorRestoring > 0",
            ]
        predicates.append(
            f"if {row}.sampledStaticScreensPass ? ("
            + " and ".join(static)
            + ") else true"
        )
        if label == "Bingen":
            scenario = DATA["bingen-replay-observations"].nodes[f"scenario{index}"][
                "name"
            ]
            members.append(
                case(
                    f"review{index}",
                    "Direct native review execution preserves the recorded screening classification without accepting evidence.",
                    [
                        f"operatingScreensPass == BlueDogEvidenceCurrentSizing::{scenario}.operatingScreensPass",
                        "not evidenceAccepted",
                    ],
                    f"subject :>> scenario = BlueDogEvidenceCurrentSizing::{scenario};",
                    "BlueDogAnalysisSizing::Evidence::Review",
                )
            )
        members.append(
            case(
                f"scenario{index}",
                "Recorded operating/recovery samples preserve residual accuracy, diagnostic fallback and the necessary conditions of a claimed sampled static pass.",
                predicates,
            )
        )
    return document("BlueDogRegressionArchive" + label + "Replay", members)


def recovery_cases(label):
    """Own ingress coverage and the correspondence of retained failure diagnostics."""
    data = DATA[label.lower() + "-recovery-observations"].namespace
    diagnostic = DATA[label.lower() + "-pitch-observations"].namespace
    curves = [data + f"::curve{i}" for i in range(24)]
    densities = "(" + ",".join(c + ".density" for c in curves) + ")"
    trims = "(" + ",".join(c + ".trim" for c in curves) + ")"
    states = "(" + ",".join(c + ".wingState" for c in curves) + ")"
    members = [
        case(
            "ingressCoverage",
            "The retained ingress sensitivity covers both water media, four locked trim positions and all three ingress states without qualification.",
            [
                f"not {data}::record.qualified",
                f"{size(data + '::record.caseIndices')} == 24",
                *(
                    selected_count(densities, f"value == {v}", "Real") + " == 12"
                    for v in (1000, 1025)
                ),
                *(
                    selected_count(trims, f"value == {v}", "Real") + " == 6"
                    for v in (0, 90, 180, 270)
                ),
                *(
                    selected_count(states, f'value == "{v}"') + " == 8"
                    for v in (
                        "sealed",
                        "free_flooding_homogenized",
                        "full_water_retention",
                    )
                ),
            ],
        )
    ]
    for index, curve in enumerate(curves):
        members.append(
            case(
                f"curve{index}",
                "The archived recovery curve retains the reviewed grid and residual accuracy; only full water retention has positive retained water.",
                [
                    curve_predicate(curve),
                    f'if {curve}.wingState == "full_water_retention" ? {curve}.retainedWater > 0 else {curve}.retainedWater == 0',
                ],
            )
        )
    failed_columns = []
    for field in ("density", "trim", "heel", "wingState"):
        expressions = [
            c + ".failedHeels"
            if field == "heel"
            else f"({c}.failedHeels)->ControlFunctions::collect {{ in heel : Real; {c}.{field} }}"
            for c in curves
        ]
        failed_columns.append("(" + ",".join(expressions) + ")")
    diagnostic_columns = [
        diagnostic + "::record.diagnostic" + field
        for field in ("Densities", "Trims", "Heels", "States")
    ]
    diagnostic_columns[-1] = (
        f'({diagnostic_columns[-1]})->ControlFunctions::collect {{ in value : String; if value == "" ? "sealed" else value }}'
    )
    members.append(
        case(
            "retainedDiagnosticCoverage",
            "Every failed recovery sample has a matching diagnostic in medium, trim, heel and ingress state, with no unexpected diagnostics. Legacy unspecified ingress means sealed. The search covers the full declared pitch range.",
            [
                f"not {diagnostic}::record.qualified",
                f"{size(diagnostic + '::record.caseIndices')} == {size(diagnostic + '::record.diagnosticHeels')}",
                f"{diagnostic}::record.pitchRange == (-180,180)",
                "PitchDiagnosticsComplete("
                + ",".join(failed_columns + diagnostic_columns)
                + ")",
            ],
        )
    )
    return document("BlueDogRegressionArchive" + label + "Recovery", members)


def continuation_cases():
    """Preserve completed and interrupted histories without applying current geometry."""
    members = []
    for label, lengths in (
        ("Original", (2, 1.8, 1.6, 1.4, 1.2)),
        ("Finite", (2, 1.8, 1.6, 1.4)),
    ):
        data = DATA[label.lower() + "-continuation-observations"].namespace
        row = data + "::record"
        predicates = [
            f"not {row}.qualified",
            f"{size(row + '.stageNames')} == {len(lengths)}",
            f"Near({row}.smallestFeasibleLengthM,{lengths[-1]},1e-12,1e-6)",
            f"{'not ' if label == 'Finite' else ''}{row}.completed",
        ]
        if label == "Original":
            predicates.append(row + ".targetReached")
        for index, length in enumerate(lengths):
            stage = f"{data}::stage{index}"
            predicates += [
                f"Near({stage}.lengthM,{length},1e-12,1e-6)",
                stage + ".feasible",
                stage + ".maxEquilibriumResidual < 1e-4",
                stage + ".minimumMargin > -1e-4",
            ]
        members.append(
            case(
                label.lower() + "History",
                "Retained continuation stages preserve their own scope and completion status; an interrupted campaign does not prove global infeasibility.",
                predicates,
            )
        )
    data = DATA["restored-continuation-observations"].namespace
    members.append(
        case(
            "restoredHistory",
            "The historical geometry-restoration campaign reached its declared two-metre target; current-policy reassessment is a separate execution.",
            [
                f"{data}::record.targetReached",
                f"{data}::record.seedRestorationFeasible",
                f"Near({data}::record.smallestFeasibleLengthM,2,1e-12,1e-6)",
                f"not {data}::record.qualified",
            ],
        )
    )
    return document("BlueDogRegressionArchiveContinuation", members)


def navigation_cases():
    """Compute outcome counts and refusal distinctions from archived observations."""
    data = DATA["navigation-campaign-observations"].namespace
    members = [
        case(
            "frozenScope",
            "The navigation replay did not resize the vessel or establish complete compliance; baseline outcomes remain unchanged.",
            [
                f"not {data}::record.resized",
                f"not {data}::record.completeComplianceEstablished",
                every(data + "::record.sameBaselineOutcome", "value", "Boolean"),
                f"{size('(' + ','.join(data + '::' + m + '.outcomes' for m in ('baseline', 'unassessed', 'assessed')) + ')')} == 99",
            ],
        )
    ]
    for mode in ("baseline", "unassessed", "assessed"):
        row = data + "::" + mode
        predicates = [
            f"{size(row + '.outcomes')} == {size(row + '.causes')}",
            f"{size(row + '.outcomes')} == {size(row + '.groups')}",
            selected_count(row + ".outcomes", 'value == "safety_violation"') + " == 2",
            every(
                f"1..{size(row + '.outcomeNames')}",
                selected_count(row + ".outcomes", f"value == {row}.outcomeNames#(i)")
                + f" == {row}.outcomeCounts#(i)",
                "Integer",
                "i",
            ),
        ]
        for outcome, expected in (("qualified_completion", 10), ("disqualified", 8)):
            predicates += [
                selected_count(
                    f"1..{size(row + '.nominalNames')}",
                    f'{row}.nominalNames#(i) == "{outcome}" and {row}.nominalCounts#(i) == {expected}',
                    "Integer",
                    "i",
                )
                + " == 1"
            ]
        if mode != "baseline":
            refusal = '"navigation_obligation_unresolved_or_no_supported_candidate"'
            predicates += [
                f"{row}.changedSelections == 0",
                selected_count(row + ".causes", f"value == {refusal}") + " > 0",
                every(
                    f"1..{size(row + '.causes')}",
                    f'if {row}.causes#(i) == {refusal} ? {row}.outcomes#(i) == "disqualified" else true',
                    "Integer",
                    "i",
                ),
            ]
        members.append(
            case(
                mode + "Outcomes",
                "Native counts preserve nominal outcomes and adverse controls; unresolved-obligation refusal is distinct from a changed steering selection.",
                predicates,
            )
        )
    return document("BlueDogRegressionArchiveNavigation", members)


def convergence_cases():
    """Recompute differences and screening natively from retained coefficients."""
    record = DATA["convergence-observations"]
    data = record.namespace
    samples = [(k, v) for k, v in record.nodes.items() if k.startswith("sample")]
    members = [
        case(
            "sampleCoverage",
            "The unvalidated aerodynamic reference retains fifteen cases and sixty angle samples.",
            [
                f"not {data}::record.validated",
                f"{size(data + '::record.caseIndices')} == 15",
                f"{size('(' + ','.join(data + '::' + k + '.Alpha' for k, _ in samples) + ')')} == 60",
            ],
        )
    ]
    for key, values in record.nodes.items():
        if not key.startswith("comparison"):
            continue
        selected = [
            k
            for k, v in samples
            if v["reverseChord"] == values["reverseChord"]
            and v["beta"] == values["beta"]
        ]
        first, second = (1, 2) if values["comparison"] == "wake" else (3, 4)
        left, right = data + "::" + selected[first], data + "::" + selected[second]
        actual = (
            "("
            + ",".join(
                f"MaximumDifference({left}.{column},{right}.{column})"
                for column in ("CLtot", "CDi", "CMytot")
            )
            + ")"
        )
        predicates = [
            f"{size(left + '.Alpha')} > 0",
            f"{size(left + '.Alpha')} == {size(right + '.Alpha')}",
            *(
                f"Near(differences#({i}),{data}::{key}.recordedDifferences#({i}),1e-12,1e-6)"
                for i in (1, 2, 3)
            ),
            f"BlueDogAnalysisSizing::NumericalScreens::ConvergenceScreen(differences,{data}::record.tolerances) == {data}::{key}.passesScreen",
        ]
        members.append(
            case(
                key,
                "Native coefficient differencing feeds the existing numerical convergence screen; a numerical screen does not validate the aerodynamic model.",
                predicates,
                f"attribute differences : Real [3] ordered nonunique = {actual};",
            )
        )
    return document("BlueDogRegressionArchiveConvergence", members)


def srr_cases():
    """Use the production energy-margin calculation on the historical observations."""
    data = DATA["srr-replay-observations"].namespace
    return document(
        "BlueDogRegressionArchiveSRR",
        [
            case(
                "retainedDesktopEvidence",
                "The historical desktop replay has energy headroom and the recorded course/static screens, while approval and physical qualification remain false.",
                [
                    f"{data}::concept.departureWh > {data}::concept.requiredWh",
                    f"Near({data}::concept.voyageEnergyMargin, MarineConceptCalculations::VoyageEnergyMargin({data}::concept.departureWh,{data}::concept.requiredWh),1e-12,1e-6)",
                    f"{data}::replay.numericallyBalanced",
                    f"{data}::replay.profileSampledStaticScreensPass",
                    f"not {data}::replay.qualified",
                    f"not {data}::record.srrApproved",
                    f"not {data}::record.physicalQualification",
                    *(
                        f"{data}::course.{name}"
                        for name in (
                            "gateClear",
                            "pathsClear",
                            "bothLegsUseSelectedSpan",
                            "avoidUnassessedSpans",
                        )
                    ),
                ],
            )
        ],
    )


def main():
    """Emit one complete candidate batch for native parsing and editor-buffer writes."""
    folder = "models/vehicle/verification/regression/"
    documents = {folder + "archive-checks.sysml": helpers()}
    for label in ("Baseline", "Bingen"):
        for kind, build in (
            ("search", search_cases),
            ("replay", replay_cases),
            ("recovery", recovery_cases),
        ):
            documents[folder + f"archive-{label.lower()}-{kind}.sysml"] = build(label)
    for name, build in (
        ("continuation", continuation_cases),
        ("navigation", navigation_cases),
        ("convergence", convergence_cases),
        ("srr", srr_cases),
    ):
        documents[folder + f"archive-{name}.sysml"] = build()
    (ROOT / "build/analysis/archive-case-documents.json").write_text(
        json.dumps(documents, indent=2) + "\n", encoding="utf-8"
    )
    print("Prepared", len(documents), "native source documents")


if __name__ == "__main__":
    main()
