"""Author native sea memory and wake lifecycle without duplicating wave equations.

The pinned editor owns all model syntax. State arrays preserve hourly component
order, including sub-threshold components retained internally for later growth.
Only reported observations are filtered. Geometry remains external.
"""

import argparse

from opensysml.edit import Body

from navigation_observation_migration import edit

from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model

POLICY = "BlueDogSurfaceExecution"


def assignments(rows):
    """Build an explicitly ordered native assignment body."""
    body = Body()
    for index, (name, value) in enumerate(rows):
        body.add_assign(name, value, then=index > 0)
    return body


def member(editor, owner, name, kind="Real", direction=None, many=False):
    """Declare a scalar or ordered native state/parameter column."""
    editor.add_member(
        owner,
        "attribute",
        name,
        type=kind,
        direction=direction,
        multiplicity="[*] ordered nonunique" if many else None,
    )


def sea(editor, root):
    """Execute the complete hourly sea recurrence natively, preserving old trains."""
    owner = root + "::SeaHistory"
    editor.add_member(
        root,
        "action def",
        "SeaHistory",
        doc="Hourly directional sea memory for an explicitly supplied weather history. Wind-from angles become propagation angles in degrees; heights/fetch are metres, periods seconds and growth time hours. All historical directions persist internally, including unreported small components. Outputs use rowCounts to partition the flat component columns by hour. Empty weather is an empty history. This is the existing uncalibrated relaxation hypothesis, not a measured spectrum.",
    )
    for name in ("windSpeedMps", "windFromDeg"):
        member(editor, owner, name, direction="in", many=True)
    for name in ("fetchM", "growthHours", "gravityMps2", "reportMinHeightM"):
        member(editor, owner, name, direction="in")
    member(editor, owner, "admitted", "Boolean", "out")
    member(editor, owner, "rowCounts", "Integer", "out", True)
    for name in ("heightsM", "periodsS", "directionsDeg"):
        member(editor, owner, name, direction="out", many=True)
    for name in ("stateH", "stateT", "stateD", "nextH", "nextT", "target"):
        member(editor, owner, name, many=True)
    for name in ("direction", "decay", "componentH", "componentT"):
        member(editor, owner, name)
    member(editor, owner, "matched", "Boolean")
    member(editor, owner, "rowCount", "Integer")
    editor.add_first(owner, "start")
    editor.add_then(owner, action="initialize")
    initial = [
        (
            "admitted",
            "fetchM > 0 and growthHours > 0 and SequenceFunctions::size(windSpeedMps) == SequenceFunctions::size(windFromDeg)",
        ),
        *[
            (name, "()")
            for name in (
                "stateH",
                "stateT",
                "stateD",
                "rowCounts",
                "heightsM",
                "periodsS",
                "directionsDeg",
            )
        ],
    ]
    for i, (name, expression) in enumerate(initial):
        editor.add_assign(owner + "::initialize", name, expression, then=i > 0)
    history = assignments([("decay", "OpenSysMLMathFunctions::exp(-1/growthHours)")])
    row = assignments(
        [
            ("direction", "((windFromDeg#(hour)+180)%360+360)%360"),
            (
                "target",
                "MarineSurfaceCalculations::FetchSea((windSpeedMps#(hour),fetchM,gravityMps2))",
            ),
            ("nextH", "()"),
            ("nextT", "()"),
            ("matched", "false"),
        ]
    )
    row.add_if(
        "hour == 1",
        assignments(
            [
                ("stateD", "(direction)"),
                ("stateH", "(target#(1))"),
                ("stateT", "(target#(2))"),
            ]
        ),
        then=True,
    )
    component = assignments(
        [
            ("componentH", "stateH#(component)*RealFunctions::sqrt(decay)"),
            ("componentT", "stateT#(component)"),
        ]
    )
    component.add_if(
        "stateD#(component) == direction",
        assignments(
            [
                (
                    "componentH",
                    "RealFunctions::sqrt(componentH*componentH+(1-decay)*target#(1)*target#(1))",
                ),
                ("componentT", "target#(2)"),
                ("matched", "true"),
            ]
        ),
        then=True,
    )
    component.add_assign("nextH", "(nextH,componentH)", then=True)
    component.add_assign("nextT", "(nextT,componentT)", then=True)
    row.add_for(
        "component",
        "1..SequenceFunctions::size(stateD)",
        component,
        type="Integer",
        then=True,
    )
    row.add_if(
        "not matched",
        assignments(
            [
                ("stateD", "(stateD,direction)"),
                (
                    "nextH",
                    "(nextH,RealFunctions::sqrt((1-decay)*target#(1)*target#(1)))",
                ),
                ("nextT", "(nextT,target#(2))"),
            ]
        ),
        then=True,
    )
    for name, value in (("stateH", "nextH"), ("stateT", "nextT"), ("rowCount", "0")):
        row.add_assign(name, value, then=True)
    report = Body()
    report.add_if(
        "stateH#(component) > reportMinHeightM",
        assignments(
            [
                ("heightsM", "(heightsM,stateH#(component))"),
                ("periodsS", "(periodsS,stateT#(component))"),
                ("directionsDeg", "(directionsDeg,stateD#(component))"),
                ("rowCount", "rowCount+1"),
            ]
        ),
        then=False,
    )
    row.add_for(
        "component",
        "1..SequenceFunctions::size(stateD)",
        report,
        type="Integer",
        then=True,
    )
    row.add_assign("rowCounts", "(rowCounts,rowCount)", then=True)
    history.add_for(
        "hour",
        "1..SequenceFunctions::size(windSpeedMps)",
        row,
        type="Integer",
        then=True,
    )
    editor.add_if(owner, "admitted", history)
    editor.add_then(owner, ref="done")


def wakes(editor, root):
    """Own one-shot eligibility and strict expiry; geometry supplies radial distance."""
    owner = root + "::WakeStep"
    editor.add_member(
        root,
        "action def",
        "WakeStep",
        doc="One observation of all nearby actors. Positions and radial propagation are external geometry. Native policy owns eligible classes, inclusive actor activity, one-shot creation, expiry and remembered encounter state. Array order is actor order; absent old expiry uses zero only behind activeBefore=false. Expiry is strict: a wake ending now is no longer active. No Kelvin wake or measured disturbance envelope is implied.",
    )
    for name, kind in (
        ("actorNames", "String"),
        ("eligibleNames", "String"),
        ("startSeconds", "Real"),
        ("endSeconds", "Real"),
        ("rangeM", "Real"),
        ("seenBefore", "Boolean"),
        ("activeBefore", "Boolean"),
        ("expiryBefore", "Real"),
    ):
        member(editor, owner, name, kind, "in", True)
    for name in ("seconds", "durationS", "radiusM"):
        member(editor, owner, name, direction="in")
    member(editor, owner, "admitted", "Boolean", "out")
    for name, kind in (
        ("seenNext", "Boolean"),
        ("activeNext", "Boolean"),
        ("spawned", "Boolean"),
        ("expiryNext", "Real"),
    ):
        member(editor, owner, name, kind, "out", True)
    member(editor, owner, "created", "Boolean")
    member(editor, owner, "expiry")
    editor.add_first(owner, "start")
    editor.add_then(owner, action="initialize")
    aligned = " and ".join(
        "SequenceFunctions::size(" + name + ") == SequenceFunctions::size(actorNames)"
        for name in (
            "startSeconds",
            "endSeconds",
            "rangeM",
            "seenBefore",
            "activeBefore",
            "expiryBefore",
        )
    )
    for i, (name, expression) in enumerate(
        [
            ("admitted", aligned),
            *(
                (name, "()")
                for name in ("seenNext", "activeNext", "spawned", "expiryNext")
            ),
        ]
    ):
        editor.add_assign(owner + "::initialize", name, expression, then=i > 0)
    actor = assignments(
        [
            (
                "created",
                "not seenBefore#(index) and SequenceFunctions::includes(eligibleNames,actorNames#(index)) and startSeconds#(index) <= seconds and seconds <= endSeconds#(index) and rangeM#(index) > 0 and rangeM#(index) <= radiusM",
            ),
            ("expiry", "if created ? seconds+durationS else expiryBefore#(index)"),
            ("seenNext", "(seenNext,seenBefore#(index) or created)"),
            (
                "activeNext",
                "(activeNext,(activeBefore#(index) or created) and expiry > seconds)",
            ),
            ("spawned", "(spawned,created)"),
            ("expiryNext", "(expiryNext,expiry)"),
        ]
    )
    admitted = Body()
    admitted.add_for(
        "index",
        "1..SequenceFunctions::size(actorNames)",
        actor,
        type="Integer",
        then=False,
    )
    editor.add_if(owner, "admitted", admitted)
    editor.add_then(owner, ref="done")


def main():
    """Create one production package through the pinned editor, without overwriting."""
    path = ROOT / "models/analyses/surface-execution.sysml"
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
        doc="Executable memory and wake lifecycle for the synthetic surface-environment study. Sea height/period physics reuse MarineSurfaceCalculations. Numerical geometry, strip integration and hydrodynamic response remain external. No installed or environmental validation is implied.",
    )
    editor.add_import(POLICY, "ScalarValues::*", visibility="private")
    sea(editor, POLICY)
    wakes(editor, POLICY)
    result = editor.apply()
    documents = {d.name: d.content for d in result.documents}
    assert set(documents) == {str(path)}, documents.keys()
    path.write_text(documents[str(path)], encoding="utf-8")
    print("Authored", path.relative_to(ROOT))


def settings(editor):
    """Name the existing environmental constants and wake-class policy in SysML."""
    root = "BlueDogAnalysisSurfaceEnvironment"
    for name, kind, value, many in (
        ("gravityMps2", "Real", "9.80665", False),
        ("reportMinSeaHeightM", "Real", "0.00001", False),
        (
            "wakeActorNames",
            "String",
            '("commercial tow","recreational powerboat","passenger vessel")',
            True,
        ),
    ):
        for owner, direction, expression in (
            (root + "::policy", None, value),
            (root + "::Inputs", "out", "policy." + name),
        ):
            editor.add_member(
                owner,
                "attribute",
                name,
                type=kind,
                direction=direction,
                value=expression,
                multiplicity="[*] ordered nonunique" if many else None,
            )
    editor.add_comment(
        root,
        "SeaHistory executes the existing hourly relaxation with persistent directional components. reportMinSeaHeightM filters reported observations only; smaller internal components are retained. WakeStep owns one-shot creation, powered actor classes, inclusive activity/radius and strict expiry. These are synthetic study hypotheses, not measured environmental evidence.",
        name="executionScope",
        about=[
            "BlueDogSurfaceExecution::SeaHistory",
            "BlueDogSurfaceExecution::WakeStep",
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", action="store_true")
    if parser.parse_args().settings:
        edit("BlueDogAnalysisSurfaceEnvironment", settings)
    else:
        main()
