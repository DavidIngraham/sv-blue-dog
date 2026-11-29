"""Author native operation invariants from the reviewed Python regression cases.

The original archived worksheet is an explicitly synthetic observation, never a
current design source. Native equations execute every scenario and assertion.
Python here only performs one-time authoring and literal conversion.
"""

import hashlib
import json

from authoring import case, package
from tools.boat_analysis.evidence.records import BASELINE, baseline_record


def vector(values):
    """Write an ordered numeric literal sequence for native editor input."""
    return "(" + ",".join(map(str, values)) + ")"


def changed(source, size, replacements):
    """Author explicit vector bindings with selected one-based fields replaced."""
    return (
        "("
        + ",".join(replacements.get(i, f"{source}#({i})") for i in range(1, size + 1))
        + ")"
    )


def main():
    """Preserve original torque, lift-credit, drive-power and route observations."""
    record = baseline_record("coupled-operation-audit.json")
    digest = hashlib.sha256(
        (BASELINE / "coupled-operation-audit.json").read_bytes()
    ).hexdigest()
    names = (
        "design",
        "parameters",
        "environment",
        "operatingState",
        "aero",
        "mass",
        "hydro",
    )
    values = dict(zip(names, record["inputs"], strict=True))
    values["parameters"] = [*values["parameters"], 0, 0, 0]
    assert len(values["parameters"]) == 41

    def build(editor, root):
        owner = root + "::Inputs"
        editor.add_member(
            root,
            "analysis",
            "Inputs",
            doc="Synthetic original operation worksheet. Preserves the 2026-10-10 configuration with zero elevated-equipment additions, not the current boat. Archive SHA256 "
            + digest,
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for name, value in values.items():
            editor.add_member(
                owner,
                "attribute",
                name,
                type="Real",
                direction="out",
                multiplicity=f"[{len(value)}] ordered nonunique",
                value=vector(value),
            )
        editor.add_member(
            owner,
            "attribute",
            "sourceArchiveSha256",
            type="String",
            direction="out",
            value=json.dumps(digest),
        )

        def result(target, name, **overrides):
            inputs = [overrides.get(n, "Inputs." + n) for n in names]
            editor.add_member(
                target,
                "attribute",
                name,
                type="Real",
                multiplicity="[*] ordered nonunique",
                value="MarineSailingCalculations::Evaluate(" + ",".join(inputs) + ")",
            )

        owner = case(
            editor,
            root,
            "directMomentIndependentOfLiftCredit",
            "Midchord mast reference separates direct moment from lift-credit scaling.",
            [
                "Near(lowerLift#(29), original#(29), 1e-12, 1e-6)",
                "not Near(lowerLift#(3), original#(3), 1e-12, 1e-6)",
            ],
        )
        design = changed("Inputs.design", 29, {9: "0.5"})
        result(owner, "original", design=design)
        result(
            owner,
            "lowerLift",
            design=design,
            parameters=changed(
                "Inputs.parameters", 41, {17: "Inputs.parameters#(17) * 0.5"}
            ),
        )
        owner = case(
            editor,
            root,
            "mastReferenceConservesYaw",
            "Moving the moment reference while translating the mast preserves total yaw, not local torque.",
            [
                "Near(shifted#(3), original#(3), 1e-12, 1e-6)",
                "not Near(shifted#(29), original#(29), 1e-12, 1e-6)",
            ],
        )
        result(owner, "original")
        result(
            owner,
            "shifted",
            design=changed(
                "Inputs.design",
                29,
                {
                    9: "Inputs.design#(9) + 0.12",
                    10: "Inputs.design#(10) - 0.12 * (Inputs.design#(5)/Inputs.design#(6))**0.5 / Inputs.design#(1)",
                },
            ),
        )
        owner = case(
            editor,
            root,
            "lockedDriveAndMotionEfficiency",
            "Locking removes holding power but does not eliminate energy required for commanded motion.",
            [
                "Near(powered#(31) - locked#(31), 2 * Inputs.parameters#(8), 1e-12, 1e-6)",
                "inefficient#(31) > locked#(31)",
            ],
        )
        result(owner, "locked")
        result(owner, "powered", parameters=changed("Inputs.parameters", 41, {6: "2"}))
        result(
            owner,
            "inefficient",
            parameters=changed(
                "Inputs.parameters", 41, {6: "0", 2: "Inputs.parameters#(2)/2"}
            ),
        )

        owner = case(
            editor,
            root,
            "invalidWingDuty",
            "The native operating precondition rejects an impossible full wing-duty fraction.",
            ["checks#(2) == 0"],
        )
        editor.add_member(
            owner,
            "attribute",
            "checks",
            type="Real",
            multiplicity="[5] ordered nonunique",
            value="MarineSailingCalculations::InputChecks("
            + changed("Inputs.parameters", 41, {8: "1"})
            + ", Inputs.operatingState, Inputs.hydro)",
        )

    package(
        "operation-reference-cases.sysml", "BlueDogRegressionOperationReferences", build
    )

    def routes(editor, root):
        def route(
            target,
            name,
            water,
            states,
            policy="BlueDogAnalysisOperating::Inputs.routeParameters",
        ):
            editor.add_member(
                target,
                "attribute",
                name,
                type="Real",
                multiplicity="[6] ordered nonunique",
                value=f"MarineCourseCalculations::Route({water}, {states}, {policy})",
            )

        states = []
        for windward in (True, False, True, False):
            angle = 45 if windward else 135
            states += [
                "2**0.5",
                str(angle),
                "0",
                "0",
                "0",
                "0",
                "3*2**0.5",
                str(-angle),
                "0",
                "0",
                "0",
                "0",
            ]
        owner = case(
            editor,
            root,
            "asymmetricTacksCancelCrosswind",
            "Asymmetric tack speeds require unequal dwell times to cancel crosswind displacement.",
            [
                "Near(actual#(4), 0.95*1.5+0.75, 1e-12, 1e-6)",
                "Near(actual#(5), 0.95*1.5-0.75, 1e-12, 1e-6)",
                "Near(actual#(6), BlueDogAnalysisOperating::Inputs.routeParameters#(4)/3600*(1/actual#(4)+1/actual#(5)), 1e-12, 1e-6)",
            ],
        )
        route(owner, "actual", "(1,3,1,3,1,3,1,3)", vector(states))
        states = []
        for windward in (True, False, True, False):
            angle = 45 if windward else 135
            speed = "2**0.5" if windward else "2*2**0.5"
            for tack in (1, -1):
                states += [speed, str(tack * angle), "0", "0", "0", "0"]
        owner = case(
            editor,
            root,
            "windDirectionSelectsUpstreamTack",
            "Easterly and westerly winds exchange the windward and leeward upstream roles.",
            [
                "Near(east#(4),0.95*2+0.75,1e-12,1e-6)",
                "Near(east#(5),0.95*1-0.75,1e-12,1e-6)",
                "Near(west#(4),0.95*1+0.75,1e-12,1e-6)",
                "Near(west#(5),0.95*2-0.75,1e-12,1e-6)",
                "east#(6) > west#(6)",
            ],
        )
        route(owner, "east", "(1,1,2,2,1,1,2,2)", vector(states))
        route(
            owner,
            "west",
            "(1,1,2,2,1,1,2,2)",
            vector(states),
            changed("BlueDogAnalysisOperating::Inputs.routeParameters", 7, {7: "0"}),
        )

    package("route-reference-cases.sysml", "BlueDogRegressionRouteReferences", routes)


if __name__ == "__main__":
    main()
