"""Author synthetic native sea-memory and wake-state regression scenarios."""

from authoring import case, package
from surface_execution_migration import POLICY


def action(editor, owner, name, kind, values):
    """Bind a production native action using only authored scenario inputs."""
    target = POLICY + "::" + kind
    editor.add_member(owner, "action", name, type=target)
    for field, value in values.items():
        editor.add_member(
            owner + "::" + name,
            "attribute",
            field,
            direction="in",
            redefines=target + "::" + field,
            value=value,
        )


def build(editor, root):
    """Declare persistent memory, empty inputs, exact event boundaries and replays."""
    base = dict(
        windSpeedMps="(8,8)",
        windFromDeg="(270,90)",
        fetchM="8000",
        growthHours="2",
        gravityMps2="9.80665",
        reportMinHeightM="0.00001",
    )
    sea_rows = [
        (
            "reversal",
            {},
            [
                "actual.admitted",
                "SequenceFunctions::size(actual.rowCounts) == 2",
                "actual.rowCounts#(1) == 1",
                "actual.rowCounts#(2) == 2",
                "actual.directionsDeg#(1) == 90",
                "actual.directionsDeg#(2) == 90",
                "actual.directionsDeg#(3) == 270",
                "actual.heightsM#(2) > 0 and actual.heightsM#(2) < actual.heightsM#(1)",
                "actual.heightsM#(3) > 0",
            ],
        ),
        (
            "constantDirection",
            {"windFromDeg": "(270,270)"},
            [
                "actual.admitted",
                "actual.rowCounts#(1) == 1 and actual.rowCounts#(2) == 1",
                "Near(actual.heightsM#(1),actual.heightsM#(2),1e-12,1e-12)",
            ],
        ),
        (
            "calm",
            {"windSpeedMps": "(0,0)"},
            [
                "actual.admitted",
                "actual.rowCounts#(1) == 0 and actual.rowCounts#(2) == 0",
                "SequenceFunctions::isEmpty(actual.heightsM)",
            ],
        ),
        (
            "emptyWeather",
            {"windSpeedMps": "()", "windFromDeg": "()"},
            [
                "actual.admitted",
                "SequenceFunctions::isEmpty(actual.rowCounts)",
                "SequenceFunctions::isEmpty(actual.heightsM)",
            ],
        ),
        (
            "misalignedWeather",
            {"windFromDeg": "(270)"},
            ["not actual.admitted", "SequenceFunctions::isEmpty(actual.rowCounts)"],
        ),
        (
            "invalidGrowth",
            {"growthHours": "0"},
            ["not actual.admitted", "SequenceFunctions::isEmpty(actual.rowCounts)"],
        ),
        (
            "hiddenComponentsPersist",
            {
                "windFromDeg": "(270,90,270)",
                "windSpeedMps": "(8,8,8)",
                "reportMinHeightM": "100",
            },
            [
                "actual.admitted",
                "SequenceFunctions::size(actual.rowCounts) == 3",
                "actual.rowCounts#(1) == 0 and actual.rowCounts#(2) == 0 and actual.rowCounts#(3) == 0",
                "SequenceFunctions::isEmpty(actual.heightsM)",
                "SequenceFunctions::size(actual.stateD) == 2",
                "actual.stateH#(1) > 0 and actual.stateH#(2) > 0",
            ],
        ),
    ]
    for name, overrides, checks in sea_rows:
        owner = case(
            editor,
            root,
            name,
            "Synthetic hourly sea memory, preserving the existing relaxation hypothesis; not measured environmental validation.",
            checks,
        )
        action(editor, owner, "actual", "SeaHistory", base | overrides)
    base = dict(
        actorNames='("recreational powerboat")',
        eligibleNames='("commercial tow","recreational powerboat","passenger vessel")',
        startSeconds="(0)",
        endSeconds="(200)",
        rangeM="(50)",
        seenBefore="(false)",
        activeBefore="(false)",
        expiryBefore="(0)",
        seconds="0",
        durationS="120",
        radiusM="300",
    )
    for name, overrides, expected in (
        ("wakeAtStart", {}, "true"),
        ("wakeAtEnd", {"seconds": "200"}, "true"),
        ("wakeAfterEnd", {"seconds": "201"}, "false"),
        ("wakeAtRadius", {"rangeM": "(300)"}, "true"),
        ("wakeOutsideRadius", {"rangeM": "(300.001)"}, "false"),
        ("wakeAtActorCenter", {"rangeM": "(0)"}, "false"),
        ("unpoweredActor", {"actorNames": '("sailing vessel")'}, "false"),
    ):
        owner = case(
            editor,
            root,
            name,
            "Synthetic one-shot wake eligibility at inclusive activity/range boundaries; no measured wake propagation claim.",
            [
                "actual.admitted",
                "actual.spawned#(1) == " + expected,
                "actual.activeNext#(1) == " + expected,
                "actual.seenNext#(1) == " + expected,
            ],
        )
        action(editor, owner, "actual", "WakeStep", base | overrides)
    for name, seconds, active in (
        ("wakeBeforeExpiry", "119", "true"),
        ("wakeAtExpiry", "120", "false"),
        ("wakeAfterExpiry", "121", "false"),
    ):
        owner = case(
            editor,
            root,
            name,
            "Native wake state persists across calls; an expired encounter cannot respawn while still nearby.",
            [
                "firstWake.admitted and actual.admitted",
                "firstWake.spawned#(1)",
                "firstWake.expiryNext#(1) == 120",
                "actual.seenNext#(1)",
                "not actual.spawned#(1)",
                "actual.activeNext#(1) == " + active,
                "actual.expiryNext#(1) == 120",
            ],
        )
        action(editor, owner, "firstWake", "WakeStep", base)
        action(
            editor,
            owner,
            "actual",
            "WakeStep",
            base
            | dict(
                seconds=seconds,
                seenBefore="firstWake.seenNext",
                activeBefore="firstWake.activeNext",
                expiryBefore="firstWake.expiryNext",
            ),
        )
    owner = case(
        editor,
        root,
        "misalignedActors",
        "Malformed actor columns must not truncate a wake observation.",
        ["not actual.admitted", "SequenceFunctions::isEmpty(actual.spawned)"],
    )
    action(editor, owner, "actual", "WakeStep", base | dict(rangeM="()"))
    empty_actors(editor, root)


def empty_actors(editor, root):
    """An empty actor set is a covered empty observation, not a phantom wake."""
    owner = case(
        editor,
        root,
        "emptyActors",
        "No nearby actors produces empty aligned wake-state observations.",
        [
            "actual.admitted",
            "SequenceFunctions::isEmpty(actual.seenNext)",
            "SequenceFunctions::isEmpty(actual.activeNext)",
            "SequenceFunctions::isEmpty(actual.spawned)",
        ],
    )
    action(
        editor,
        owner,
        "actual",
        "WakeStep",
        dict(
            actorNames="()",
            eligibleNames='("commercial tow","recreational powerboat","passenger vessel")',
            startSeconds="()",
            endSeconds="()",
            rangeM="()",
            seenBefore="()",
            activeBefore="()",
            expiryBefore="()",
            seconds="0",
            durationS="120",
            radiusM="300",
        ),
    )


if __name__ == "__main__":
    package("surface-state-cases.sysml", "BlueDogRegressionSurfaceState", build)
