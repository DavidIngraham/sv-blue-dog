"""Author native command-timing decisions and independent boundary scenarios.

All SysML source construction uses the pinned editor. This preserves the existing
simulation clock policy; it does not claim installed scheduling, command authority,
durable restart, transport latency or measured achieved-heading evidence.
"""

import json

from authoring import package
from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model

POLICY = "BlueDogCommandScheduling"
INPUTS = {
    "seconds": ("Real", "0"),
    "earliestEndSeconds": ("Real", "0"),
    "pendingPresent": ("Boolean", "false"),
    "pendingAppliedSeconds": ("Real", "0"),
    "pendingTurnRequested": ("Boolean", "false"),
    "dynamicEnabled": ("Boolean", "false"),
    "dynamicTurning": ("Boolean", "false"),
    "tracePresent": ("Boolean", "false"),
    "traceStatus": ("String", '""'),
    "traceCompletionKnown": ("Boolean", "false"),
    "traceCompletionSeconds": ("Real", "0"),
    "latencySeconds": ("Real", "2"),
    "maneuverSeconds": ("Real", "15"),
}
OUTPUTS = {
    "busy": (
        "Boolean",
        "Busy(seconds,earliestEndSeconds,pendingPresent,dynamicEnabled,dynamicTurning)",
    ),
    "drifting": (
        "Boolean",
        "not dynamicEnabled and BeforeEnd(seconds,earliestEndSeconds)",
    ),
    "selectionAllowed": ("Boolean", "not busy"),
    "selectionAppliedSeconds": ("Real", "seconds+latencySeconds"),
    "deliveryDue": (
        "Boolean",
        "pendingPresent and seconds+numerics.clockToleranceSeconds >= pendingAppliedSeconds",
    ),
    "deliveredTurn": ("Boolean", "deliveryDue and pendingTurnRequested"),
    "replaceHeading": ("Boolean", "deliveryDue and not dynamicEnabled"),
    "maneuverEndSeconds": (
        "Real",
        "if deliveryDue ? pendingAppliedSeconds+(if pendingTurnRequested ? maneuverSeconds else 0) else earliestEndSeconds",
    ),
    "deliveryRequiresAchievedHeading": ("Boolean", "dynamicEnabled"),
    "deliveryStatus": ("String", 'if dynamicEnabled ? "active" else ""'),
    "advanceCompletes": (
        "Boolean",
        'dynamicEnabled and tracePresent and not busy and traceStatus != "interrupted" and traceStatus != "cancelled"',
    ),
    "completionStatus": ("String", '"completed"'),
    "completionSeconds": (
        "Real",
        "if traceCompletionKnown ? traceCompletionSeconds else seconds",
    ),
    "cancelDisposition": (
        "String",
        'if not dynamicEnabled ? "none" else if pendingPresent ? "cancelled" else if tracePresent and traceStatus != "completed" and traceStatus != "interrupted" and traceStatus != "cancelled" ? (if busy ? "interrupted" else "completed") else "none"',
    ),
    "cancelClearsState": ("Boolean", "true"),
    "cancelEndSeconds": ("Real", "seconds"),
    "boundaryKnown": (
        "Boolean",
        "earliestEndSeconds > seconds+numerics.clockToleranceSeconds or (pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds)",
    ),
    "boundarySeconds": (
        "Real",
        "if earliestEndSeconds > seconds+numerics.clockToleranceSeconds ? (if pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds ? (if pendingAppliedSeconds < earliestEndSeconds ? pendingAppliedSeconds else earliestEndSeconds) else earliestEndSeconds) else if pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds ? pendingAppliedSeconds else 0",
    ),
}


def production():
    """Create one cohesive behavior package through native authoring operations."""
    path = ROOT / "models/vehicle/behavior/command-scheduling.sysml"
    if path.exists():
        raise ValueError(f"Refusing to overwrite {path}")
    sources = (
        (str(path), ""),
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
    )
    editor = parse_model(sources, strict=True).edit()
    editor.add_package(
        "",
        POLICY,
        doc="Conceptual command scheduling with explicit pending delivery, maneuver lockout, achieved-heading observations and cancellation records. Inputs are one simulation's current state; all times are seconds. Configured latency and maneuver duration are hypotheses, not proof of the allocated deadline. Timing grants no actuation authority: supervisor permissions and consumer gates remain separate. State storage/trace serialization and numerical dynamics are external; no hardware concurrency, synchronized clocks, transport or durable restart is implemented by this action.",
    )
    editor.add_import(POLICY, "ScalarValues::*", visibility="private")
    editor.add_member(POLICY, "part", "numerics")
    editor.add_member(
        POLICY + "::numerics",
        "attribute",
        "clockToleranceSeconds",
        type="Real",
        value="1e-9",
        doc="Numerical boundary tolerance retained from the conceptual simulator; not a physical timing allowance.",
    )
    editor.add_member(POLICY, "part", "initialState")
    editor.add_member(
        POLICY + "::initialState",
        "attribute",
        "earliestEndSeconds",
        type="Real",
        value="0",
    )
    editor.add_member(
        POLICY + "::initialState",
        "attribute",
        "maneuverKind",
        type="String",
        value='"turn"',
    )
    editor.add_calc_def(
        POLICY,
        "BeforeEnd",
        inputs=[("seconds", "Real"), ("earliestEndSeconds", "Real")],
        return_type="Boolean",
        return_expression="seconds < earliestEndSeconds-numerics.clockToleranceSeconds",
    )
    editor.add_calc_def(
        POLICY,
        "Busy",
        inputs=[
            ("seconds", "Real"),
            ("earliestEndSeconds", "Real"),
            ("pendingPresent", "Boolean"),
            ("dynamicEnabled", "Boolean"),
            ("dynamicTurning", "Boolean"),
        ],
        return_type="Boolean",
        return_expression="pendingPresent or BeforeEnd(seconds,earliestEndSeconds) or (dynamicEnabled and dynamicTurning)",
    )
    owner = POLICY + "::Evaluate"
    editor.add_action_def(
        POLICY,
        "Evaluate",
        inputs=[(name, kind) for name, (kind, _) in INPUTS.items()],
        outputs=[(name, kind) for name, (kind, _) in OUTPUTS.items()],
        doc="Assess the current clock state for inspect/select/advance/cancel operations. Presence flags guard placeholder times. boundarySeconds is meaningful only when boundaryKnown; no finite substitute for infinity is claimed. Completion time retains the first recorded achieved completion. Cancellation of pending delivery takes precedence over an older trace. Cancelled/interrupted traces cannot become completed after restoration.",
    )
    editor.add_first(owner, "start")
    editor.add_then(owner, action="assess")
    for field, (_, expression) in OUTPUTS.items():
        editor.add_assign(owner + "::assess", field, expression, then=False)
    editor.add_then(owner, ref="done")
    editor.add_member(POLICY, "action", "scheduling", type=owner)
    editor.add_allocation(
        POLICY,
        POLICY + "::scheduling",
        "BlueDogArchitectureLogical::vessel.guidance",
        name="guidanceScheduling",
    )
    editor.add_comment(
        POLICY,
        "The command deadline motivates explicit scheduling. This conceptual latency model does not demonstrate the trigger-to-command deadline or physical transport performance.",
        name="deadlineBasis",
        about=[owner, "BlueDogRequirementsSafety::avoidanceCommandDeadline"],
    )
    editor.add_comment(
        POLICY,
        "Scheduling does not grant actuation permission. The independent consumer gate remains authoritative for application of sailing commands.",
        name="separateActuationPermission",
        about=[owner, "BlueDogBehavior::Contracts::SailingActuationGate"],
    )
    result = editor.apply()
    documents = {d.name: d.content for d in result.documents}
    if set(documents) != {str(path)}:
        raise ValueError(f"Unexpected documents: {list(documents)}")
    path.write_text(documents[str(path)], encoding="utf-8")
    print("Authored", path.relative_to(ROOT), flush=True)


def fixture(editor, root):
    """Declare explicit synthetic clock inputs and adapter transport observations."""
    editor.add_member(root, "part", "baseline")
    for name, (kind, value) in INPUTS.items():
        editor.add_member(
            root + "::baseline", "attribute", name, type=kind, value=value
        )
    for name, kind, value in (
        ("initialHeadingDeg", "Real", "90"),
        ("requestedHeadingDeg", "Real", "180"),
        ("selectedSeconds", "Real", "0"),
        ("maneuverKind", "String", '"turn"'),
        ("cancellationReason", "String", '"synthetic fault"'),
    ):
        editor.add_member(
            root + "::baseline", "attribute", name, type=kind, value=value
        )


def case(editor, root, name, operation, overrides, objectives):
    """Compose one native decision and an independent regression objective."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Command timing "
                + name
                + ": synthetic state and independent decision objectives; no physical scheduling evidence."
            )
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_member(
        owner,
        "attribute",
        "adapterOperation",
        type="String",
        value=json.dumps(operation),
    )
    editor.add_member(owner, "action", "actual", type=POLICY + "::Evaluate")
    for field in INPUTS:
        editor.add_member(
            owner + "::actual",
            "attribute",
            field,
            redefines=POLICY + "::Evaluate::" + field,
            direction="in",
            value=overrides.get(
                field, "BlueDogRegressionCommandFixtures::baseline." + field
            ),
        )
    editor.add_objective(owner, "expected")
    for expression in objectives:
        editor.add_requirement_constraint(owner + "::expected", "require", expression)
    return owner


def timing(editor, root):
    """Cover delivery, non-restart, release, non-turns and numerical boundaries."""
    pending = dict(
        pendingPresent="true", pendingAppliedSeconds="2", pendingTurnRequested="true"
    )
    for name, operation, values, checks in (
        (
            "emptyClock",
            "inspect",
            {},
            ["not actual.busy", "actual.selectionAllowed", "not actual.boundaryKnown"],
        ),
        (
            "selectFromRest",
            "select",
            {},
            ["actual.selectionAllowed", "actual.selectionAppliedSeconds == 2"],
        ),
        (
            "awaitDelivery",
            "advance",
            dict(seconds="1", **pending),
            [
                "actual.busy",
                "not actual.selectionAllowed",
                "not actual.deliveryDue",
                "not actual.replaceHeading",
                "actual.boundaryKnown and actual.boundarySeconds == 2",
            ],
        ),
        (
            "deliveryAtDeadline",
            "advance",
            dict(seconds="2", **pending),
            [
                "actual.deliveryDue and actual.deliveredTurn and actual.replaceHeading",
                "actual.maneuverEndSeconds == 17",
                "not actual.deliveryRequiresAchievedHeading",
            ],
        ),
        (
            "maneuverCannotRestart",
            "select",
            dict(seconds="3", earliestEndSeconds="17"),
            [
                "not actual.selectionAllowed and actual.drifting",
                "not actual.deliveredTurn",
                "actual.boundaryKnown and actual.boundarySeconds == 17",
                "(3..16)->ControlFunctions::forAll { in t : Integer; BlueDogCommandScheduling::Busy(t,17,false,false,false)#(1) }",
            ],
        ),
        (
            "releasedAtEnd",
            "inspect",
            dict(seconds="17", earliestEndSeconds="17"),
            [
                "not actual.busy and actual.selectionAllowed and not actual.drifting",
                "not actual.boundaryKnown",
            ],
        ),
        (
            "nonturnDelivery",
            "advance",
            {**pending, "seconds": "2", "pendingTurnRequested": "false"},
            [
                "actual.deliveryDue and not actual.deliveredTurn",
                "actual.maneuverEndSeconds == 2",
            ],
        ),
        (
            "beforeDeliveryTolerance",
            "inspect",
            dict(seconds="2-2e-9", **pending),
            ["not actual.deliveryDue", "actual.boundaryKnown"],
        ),
        (
            "insideDeliveryTolerance",
            "advance",
            dict(seconds="2-0.5e-9", **pending),
            ["actual.deliveryDue", "not actual.boundaryKnown"],
        ),
        (
            "beforeReleaseTolerance",
            "inspect",
            dict(seconds="17-2e-9", earliestEndSeconds="17"),
            ["actual.busy and actual.drifting", "actual.boundaryKnown"],
        ),
        (
            "insideReleaseTolerance",
            "inspect",
            dict(seconds="17-0.5e-9", earliestEndSeconds="17"),
            ["not actual.busy and not actual.drifting", "not actual.boundaryKnown"],
        ),
    ):
        case(editor, root, name, operation, values, checks)


def state(editor, root):
    """Cover achieved-heading completion, cancellation precedence and trace retention."""
    pending = dict(
        pendingPresent="true",
        pendingAppliedSeconds="2",
        pendingTurnRequested="true",
        dynamicEnabled="true",
    )
    active = dict(
        dynamicEnabled="true",
        tracePresent="true",
        traceStatus='"active"',
        earliestEndSeconds="17",
        seconds="18",
    )
    for name, operation, values, checks in (
        (
            "dynamicDeliveryKeepsHeading",
            "advance",
            dict(seconds="2", **pending),
            [
                "actual.deliveryDue and not actual.replaceHeading",
                "actual.deliveryRequiresAchievedHeading",
                'actual.deliveryStatus == "active"',
                "actual.maneuverEndSeconds == 17",
            ],
        ),
        (
            "turningBeyondMinimumTime",
            "inspect",
            dict(dynamicTurning="true", **active),
            [
                "actual.busy and not actual.selectionAllowed",
                "not actual.advanceCompletes",
                'actual.cancelDisposition == "interrupted"',
            ],
        ),
        (
            "achievedCompletion",
            "advance",
            active,
            [
                "not actual.busy and actual.advanceCompletes",
                "actual.completionSeconds == 18",
                'actual.completionStatus == "completed"',
            ],
        ),
        (
            "firstCompletionPersists",
            "advance",
            {
                **active,
                "seconds": "20",
                "traceStatus": '"completed"',
                "traceCompletionKnown": "true",
                "traceCompletionSeconds": "18",
            },
            [
                "actual.advanceCompletes",
                "actual.completionSeconds == 18",
                'actual.cancelDisposition == "none"',
            ],
        ),
        (
            "interruptedCannotComplete",
            "advance",
            {**active, "traceStatus": '"interrupted"'},
            ["not actual.advanceCompletes", 'actual.cancelDisposition == "none"'],
        ),
        (
            "cancelledCannotComplete",
            "advance",
            {**active, "traceStatus": '"cancelled"'},
            ["not actual.advanceCompletes", 'actual.cancelDisposition == "none"'],
        ),
        (
            "cancelPending",
            "cancel",
            dict(seconds="1", **pending),
            [
                'actual.cancelDisposition == "cancelled"',
                "not actual.deliveryDue",
                "actual.cancelClearsState and actual.cancelEndSeconds == 1",
            ],
        ),
        (
            "cancelAtDelivery",
            "cancel",
            dict(seconds="2", **pending),
            [
                'actual.cancelDisposition == "cancelled"',
                "actual.deliveryDue",
                "actual.cancelClearsState and actual.cancelEndSeconds == 2",
            ],
        ),
        (
            "cancelTurning",
            "cancel",
            dict(dynamicTurning="true", **active),
            ['actual.cancelDisposition == "interrupted"', "actual.cancelClearsState"],
        ),
        (
            "cancelAfterAchievement",
            "cancel",
            active,
            ['actual.cancelDisposition == "completed"', "actual.cancelClearsState"],
        ),
        (
            "cancelLegacyClock",
            "cancel",
            {**pending, "seconds": "1", "dynamicEnabled": "false"},
            ['actual.cancelDisposition == "none"', "actual.cancelClearsState"],
        ),
    ):
        case(editor, root, name, operation, values, checks)

    for name, now, later, values, disposition in (
        ("cancelBeforeDeliveryPersists", "1", "3", pending, "cancelled"),
        ("cancelAtDeliveryPersists", "2", "3", pending, "cancelled"),
        (
            "interruptionSurvivesRestoration",
            "18",
            "20",
            dict(dynamicTurning="true", **active),
            "interrupted",
        ),
    ):
        owner = case(
            editor,
            root,
            name,
            "cancel_then_advance",
            {**values, "seconds": now},
            [
                'actual.cancelDisposition == "' + disposition + '"',
                "actual.cancelClearsState",
                "not followOn.deliveryDue",
                "not followOn.busy",
                "not followOn.advanceCompletes",
            ],
        )
        editor.add_member(owner, "action", "followOn", type=POLICY + "::Evaluate")
        overrides = dict(
            seconds=later,
            earliestEndSeconds="actual.cancelEndSeconds",
            pendingPresent="not actual.cancelClearsState",
            pendingAppliedSeconds="actual.pendingAppliedSeconds",
            pendingTurnRequested="actual.pendingTurnRequested",
            dynamicEnabled="true",
            dynamicTurning="not actual.cancelClearsState and actual.dynamicTurning",
            tracePresent="true",
            traceStatus="actual.cancelDisposition",
        )
        for field in INPUTS:
            editor.add_member(
                owner + "::followOn",
                "attribute",
                field,
                redefines=POLICY + "::Evaluate::" + field,
                direction="in",
                value=overrides.get(
                    field, "BlueDogRegressionCommandFixtures::baseline." + field
                ),
            )
        for field, (kind, _) in OUTPUTS.items():
            editor.add_member(
                owner,
                "attribute",
                field,
                direction="out",
                type=kind,
                value="followOn." + field,
            )
        editor.add_member(
            owner,
            "attribute",
            "observedSeconds",
            direction="out",
            type="Real",
            value="followOn.seconds",
        )
        editor.add_member(
            owner,
            "attribute",
            "observedTurning",
            direction="out",
            type="Boolean",
            value="followOn.dynamicTurning",
        )
        editor.add_succession(
            owner, "actual", "followOn", name="cancelBeforeObservation"
        )


if __name__ == "__main__":
    production()
    package("command-fixtures.sysml", "BlueDogRegressionCommandFixtures", fixture)
    package("command-timing-cases.sysml", "BlueDogRegressionCommandTiming", timing)
    package("command-state-cases.sysml", "BlueDogRegressionCommandState", state)
