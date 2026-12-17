"""Author model-owned synthetic recovery fixtures and scalar reference scenarios."""

from authoring import case, package


def main():
    """Keep the synthetic refuge distinct from any reviewed real pickup site."""

    def build(editor, root):
        inputs = root + "::Inputs"
        editor.add_member(
            root,
            "analysis",
            "Inputs",
            doc="Synthetic test water rectangle and pickup point, not an approved refuge or a measured propulsion capability. SI units; capability ordering follows speed, motor power, essential power, uncertainty, arrival allowance, capsized speed and capsized motor power.",
        )
        editor.add_metadata(
            inputs, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        fields = {
            "waterBoundsM": ("[4]", "(-1500,-500,500,500)"),
            "sitePositionM": ("[2]", "(0,400)"),
            "capability": ("[7]", "(2,50,8,1.2,2,1,60)"),
            "segmentDistanceM": (None, "300"),
            "segmentUnit": ("[2]", "(1,0)"),
            "compensableCurrentMps": ("[2]", "(-0.4,1.2)"),
            "adverseCurrentMps": ("[2]", "(-2,0)"),
            "crossCurrentMps": ("[2]", "(0,2)"),
        }
        for name, (multiplicity, value) in fields.items():
            editor.add_member(
                inputs,
                "attribute",
                name,
                type="Real",
                direction="out",
                multiplicity=multiplicity + " ordered nonunique"
                if multiplicity
                else None,
                value=value,
            )
        for name, value in {
            "siteName": '"synthetic pickup"',
            "accessReference": '"synthetic access case"',
            "approachReference": '"synthetic approach case"',
        }.items():
            editor.add_member(
                inputs, "attribute", name, type="String", direction="out", value=value
            )
        for name, current, checks in [
            (
                "compensableCurrent",
                "compensableCurrentMps",
                [
                    "actual#(1) == 1",
                    "Near(actual#(2), 1.2, 1e-12, 1e-6)",
                    "Near(actual#(3), 250, 1e-12, 1e-6)",
                    "Near(actual#(4), 1.2*58*250/3600, 1e-12, 1e-6)",
                ],
            ),
            ("adverseCurrentAtAuthority", "adverseCurrentMps", ["actual#(1) == 0"]),
            ("crossCurrentAtAuthority", "crossCurrentMps", ["actual#(1) == 0"]),
        ]:
            owner = case(
                editor,
                root,
                name,
                "Synthetic segment current compensation and protected energy: " + name,
                checks,
            )
            expression = (
                "MarineRecoveryCalculations::Segment((Inputs.segmentDistanceM,Inputs.capability#(1),Inputs."
                + current
                + "#(1),-Inputs."
                + current
                + "#(2),Inputs.capability#(2),Inputs.capability#(3),Inputs.capability#(4)))"
            )
            editor.add_member(
                owner,
                "attribute",
                "actual",
                type="Real",
                multiplicity="[4] ordered nonunique",
                value=expression,
            )

    package(
        "recovery-integration-fixtures.sysml",
        "BlueDogRegressionRecoveryIntegration",
        build,
    )


if __name__ == "__main__":
    main()
