"""One-time native authoring of capsize/righting and interacting navigation faults."""

import json

from authoring import package
from mission_tool_migration import scenario


def disturbances(rows, **overrides):
    """Spell ordered event columns in native notation; no simulator policy is computed."""
    columns = ("eventSeconds", "eventKinds", "eventDurationS", "eventSafetyConfirmed")
    return {
        **{
            name: "(" + ",".join(json.dumps(value) for value in values) + ")"
            for name, values in zip(columns, zip(*rows, strict=True), strict=True)
        },
        **overrides,
    }


def build(editor, root):
    """Preserve original schedules and objectives as distinct native scenarios."""
    for name, kind in (
        ("motorUseSurvivesRighting", "motor_use"),
        ("interventionSurvivesRighting", "operator_intervention"),
        ("safetyLossSurvivesRighting", "safety_capability_loss"),
        ("powerLossSurvivesRighting", "power_loss"),
    ):
        scenario(
            editor,
            root,
            name,
            disturbances(
                [
                    (0, "capsize", 0, True),
                    (10, kind, 0, False),
                    (25, "unassisted_righting", 0, True),
                ]
            ),
            ['outcome == "disqualified"'],
        )
    scenario(
        editor,
        root,
        "rightingWithoutSafety",
        disturbances(
            [
                (0, "capsize", 0, True),
                (25, "unassisted_righting", 0, False),
            ]
        ),
        ['outcome == "disqualified"'],
    )
    scenario(
        editor,
        root,
        "navigationLossDuringCapsize",
        disturbances(
            [
                (0, "communications_loss", 60, False),
                (0, "capsize", 0, True),
                (5, "navigation_loss", 30, False),
            ],
            saveEvery="1",
        ),
        [
            'outcome == "disqualified"',
            'cause == "required_safety_unconfirmed"',
            'SequenceFunctions::includes(event_kinds, "abort_alert_queued")',
            "SequenceFunctions::size(crossing_seconds) == 0",
        ],
    )
    for unsafe_first in (False, True):
        unsafe = (0, "navigation_loss", 30, False)
        safe = (0, "navigation_loss", 5, True)
        scenario(
            editor,
            root,
            "unsafeNavigationFirst" if unsafe_first else "safeNavigationFirst",
            disturbances([unsafe, safe] if unsafe_first else [safe, unsafe]),
            [
                'outcome == "disqualified"',
                'cause == "required_safety_unconfirmed"',
                "SequenceFunctions::includes(cycle_abort_latched, true)",
            ],
        )


if __name__ == "__main__":
    package("mission-fault-cases.sysml", "BlueDogRegressionMissionFaults", build)
