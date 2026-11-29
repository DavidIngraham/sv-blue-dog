"""Author native resistance references without reimplementing the model evaluator."""

import hashlib

from authoring import case, package
from tools.boat_analysis.evidence.records import BASELINE, baseline_record


def main():
    """Preserve the original published-row reference and scaling observations."""
    record = baseline_record("hull-resistance-audit.json")
    digest = hashlib.sha256(
        (BASELINE / "hull-resistance-audit.json").read_bytes()
    ).hexdigest()

    def build(editor, root):
        inputs = root + "::Inputs"
        editor.add_member(
            root,
            "analysis",
            "Inputs",
            doc="Synthetic resistance worksheet, not current hull design or physical qualification. Original reference: evidence/runs/2026-10-10-coupled/hull-resistance-audit.json SHA256 "
            + digest,
        )
        editor.add_metadata(
            inputs, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        values = {
            "hull": (
                "[9] ordered nonunique",
                "(" + ",".join(map(str, record["hull"])) + ")",
            ),
            "density": (None, str(record["density"])),
            "gravity": (None, str(record["gravity"])),
            "speeds": (
                "[5] ordered nonunique",
                "(0.15,0.4,0.425,0.6,0.65)->ControlFunctions::collect { in fn : Real; fn * (gravity * hull#(1))**0.5 }",
            ),
            "broadBeamM": (None, "1.7"),
            "highPrismaticCoefficient": (None, "0.67"),
        }
        for name, (multiplicity, value) in values.items():
            args = {"multiplicity": multiplicity} if multiplicity else {}
            editor.add_member(
                inputs,
                "attribute",
                name,
                direction="out",
                type="Real",
                value=value,
                **args,
            )

        # Explicit scalar calls keep the synthetic expected relationships independent.
        def result(owner, name, hull, speed, density="Inputs.density"):
            editor.add_member(
                owner,
                "attribute",
                name,
                type="Real",
                multiplicity="[21] ordered nonunique",
                value=f"MarineResistanceCalculations::Evaluate({hull}, {speed}, {density}, Inputs.gravity)",
            )

        owner = case(
            editor,
            root,
            "publishedCoefficientRow",
            "Independent Keuning/Katgert 2008 table 2, Fn 0.40 substitution from the original reference worksheet; no measured validation.",
            [
                "Near(actual#(2), expectedRatio, 1e-14, 1e-6)",
                "Near(actual#(1), expectedRatio * Inputs.density * Inputs.gravity * Inputs.hull#(4), 1e-12, 1e-6)",
            ],
        )
        h = "Inputs.hull"
        expected = f"-0.0064+{h}#(4)**(1.0/3.0)/{h}#(1)*(-0.4034*{h}#(6)/{h}#(1)-0.1250*{h}#(8)+0.0273*{h}#(4)**(2.0/3.0)/{h}#(5)-0.1341*{h}#(2)/{h}#(1)+0.3578*{h}#(6)/{h}#(7)+0.0045*{h}#(2)/{h}#(3)+0.1115*{h}#(9))"
        editor.add_member(
            owner, "attribute", "expectedRatio", type="Real", value=expected
        )
        result(owner, "actual", h, "Inputs.speeds#(2)")
        owner = case(
            editor,
            root,
            "froudeInterpolation",
            "Halfway Froude interpolation between 0.40 and 0.45.",
            ["Near(middle#(1), (lower#(1)+upper#(1))/2, 1e-12, 1e-12)"],
        )
        for name, fn in (("lower", 0.4), ("middle", 0.425), ("upper", 0.45)):
            result(owner, name, h, f"{fn} * (Inputs.gravity * Inputs.hull#(1))**0.5")
        owner = case(
            editor,
            root,
            "geometricSimilarity",
            "Twice the linear size, equal Froude number and eightfold displacement/residuary force.",
            ["Near(enlarged#(1), 8 * original#(1), 1e-12, 1e-6)"],
        )
        enlarged = (
            "("
            + ",".join(
                f"Inputs.hull#({i}) * {factor}"
                for i, factor in enumerate((2, 2, 2, 8, 4, 2, 2, 1, 1), 1)
            )
            + ")"
        )
        result(owner, "original", h, "Inputs.speeds#(2)")
        result(owner, "enlarged", enlarged, "Inputs.speeds#(2) * 2**0.5")
        owner = case(
            editor,
            root,
            "densityScaling",
            "Synthetic density scaling from 1000 to 1025 kg/m3.",
            ["Near(salt#(1), 1.025 * original#(1), 1e-12, 1e-6)"],
        )
        result(owner, "original", h, "Inputs.speeds#(2)")
        result(owner, "salt", h, "Inputs.speeds#(2)", "1025")
        owner = case(
            editor,
            root,
            "speedOutsideEvidenceDomain",
            "Fn 0.65 deliberately exceeds the implemented empirical coverage bound.",
            ["actual#(5) < 0"],
        )
        result(owner, "actual", h, "Inputs.speeds#(5)")

    package(
        "resistance-reference-cases.sysml",
        "BlueDogRegressionResistanceReferences",
        build,
    )


if __name__ == "__main__":
    main()
