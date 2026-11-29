"""Author native structural invariants using an identified geometry observation.

``--capture`` records the external geometry calculation for the selected model
configuration. Native scenarios retain that synthetic observation and perform all
load, strength, stiffness and fit calculations. The Python boundary separately
supplies freshly computed current geometry to the same native objectives.
"""

import argparse
import hashlib
import json

from authoring import package
from operation_migration import changed, vector
from tools.boat_analysis.model.runtime import ROOT, load_model

SNAPSHOT = ROOT / "build/analysis/test-ownership-structure-inputs.json"


def capture():
    """Record current geometry input vectors with their source identity, in SI."""
    from tools.boat_analysis.model.vessel import CoupledModel

    model = CoupledModel()
    design = model.c["referenceDesign"]
    _, mass, geometry, _ = model.configuration(design, 0)
    record = dict(
        design=design,
        parameters=model.parameters.tolist(),
        mass=list(mass.values()),
        geometry=geometry.tolist(),
        structure=model.operating_contract["structure"],
        modelHash=load_model().hash,
        sourceHashes={
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "tools/boat_analysis/model/vessel.py",
                "tools/boat_analysis/geometry/vessel.py",
                "tools/boat_analysis/geometry/laminate.py",
                "tools/boat_analysis/geometry/hull.py",
            )
        },
    )
    SNAPSHOT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print("Captured", SNAPSHOT, flush=True)


def main():
    """Author material, deck-area and finite-section sensitivity objectives."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    if args.capture:
        capture()
        return
    record = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

    def build(editor, root):
        editor.add_member(
            root,
            "part",
            "specimen",
            doc="Synthetic numerical structural specimen; external geometry and design values are supplied explicitly.",
        )
        inputs = root + "::Inputs"
        editor.add_member(
            root,
            "analysis",
            "Inputs",
            doc=(
                "Synthetic 2026-11-27 geometry observation for native structural regression, not current physical evidence. "
                "Captured configuration model hash "
                + record["modelHash"]
                + ". Geometry source fingerprints "
                + json.dumps(record["sourceHashes"], sort_keys=True)
            ),
        )
        editor.add_metadata(
            inputs, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        for name, size in (
            ("design", 29),
            ("parameters", 41),
            ("mass", 21),
            ("geometry", 60),
            ("structure", 12),
        ):
            assert len(record[name]) == size
            editor.add_member(
                inputs,
                "attribute",
                name,
                direction="out",
                type="Real",
                multiplicity=f"[{size}] ordered nonunique",
                value=vector(record[name]),
            )

        for name, checks, variants in (
            (
                "MaterialResponse",
                [
                    "nominal#(6) < 0",
                    "nominal#(2) > 0",
                    *[
                        f"Near(1-weak#({i}),2*(1-nominal#({i})),1e-12,1e-6)"
                        for i in (6, 7, 1, 4)
                    ],
                    *[f"weak#({i}) == nominal#({i})" for i in (11, 15, 18)],
                ],
                {"weak": {"parameters": changed("parameters", 41, {14: "0.5"})}},
            ),
            (
                "DeckArea",
                [
                    "Near(smaller#(18)+1,0.8*(nominal#(18)+1),1e-12,1e-6)",
                    "smaller#(11) == nominal#(11)",
                    "geometry#(52) < 3.141592653589793*design#(1)*design#(2)/4",
                ],
                {
                    "smaller": {
                        "geometry": changed("geometry", 60, {52: "geometry#(52)*0.8"})
                    }
                },
            ),
            (
                "FiniteSection",
                [
                    "Near(1-stiffer#(7),(1-nominal#(7))/2,1e-12,1e-6)",
                    "stiffer#(3) == nominal#(3)",
                    "Near(1-stronger#(3),(1-nominal#(3))/2,1e-12,1e-6)",
                    "stronger#(7) == nominal#(7)",
                ],
                {
                    "stiffer": {
                        "geometry": changed("geometry", 60, {57: "geometry#(57)*2"})
                    },
                    "stronger": {
                        "geometry": changed("geometry", 60, {58: "geometry#(58)*2"})
                    },
                },
            ),
        ):
            definition = root + "::" + name
            editor.add_member(
                root,
                "analysis def",
                name,
                doc="Native structural invariants accept externally supplied geometry; no numerical geometry algorithm is reproduced here.",
            )
            editor.add_member(definition, "subject", "specimen")
            editor.add_metadata(
                definition, "BlueDogRegression::IntendedUse", name="intendedUse"
            )
            fields = (
                ("design", 29),
                ("parameters", 41),
                ("mass", 21),
                ("geometry", 60),
                ("structure", 12),
                ("loads", 3),
            )
            for field, size in fields:
                editor.add_member(
                    definition,
                    "attribute",
                    field,
                    direction="in",
                    type="Real",
                    multiplicity=f"[{size}] ordered nonunique",
                    **(
                        {"default": True, "value": "(50,60,10)"}
                        if field == "loads"
                        else {}
                    ),
                )
            editor.add_member(
                definition,
                "attribute",
                "waterline",
                direction="in",
                type="Real",
                default=True,
                value="0",
            )
            for variant, overrides in {"nominal": {}, **variants}.items():
                values = [
                    overrides.get(field, field)
                    for field in (
                        "design",
                        "parameters",
                        "mass",
                        "geometry",
                        "structure",
                        "loads",
                        "waterline",
                    )
                ]
                editor.add_member(
                    definition,
                    "attribute",
                    variant,
                    direction="out",
                    type="Real",
                    multiplicity="[27] ordered nonunique",
                    value="MechanicsStructuresCalculations::DesignMargins("
                    + ",".join(values)
                    + ")",
                )
            editor.add_objective(definition, "expected")
            for check in checks:
                editor.add_requirement_constraint(
                    definition + "::expected", "require", check
                )
            usage = root + "::" + name[0].lower() + name[1:]
            editor.add_member(
                root, "analysis", name[0].lower() + name[1:], type=definition
            )
            editor.add_member(
                usage,
                "subject",
                "specimen",
                redefines=definition + "::specimen",
                value=root + "::specimen",
            )
            editor.add_metadata(
                usage,
                "BlueDogRegression::Case",
                {
                    "purpose": json.dumps(
                        "Synthetic structural "
                        + name
                        + " sensitivity; stiffness, strength and fit remain distinct, unqualified calculations."
                    )
                },
                name="regression",
            )
            editor.add_metadata(
                usage, "BlueDogRegression::IntendedUse", name="scenarioUse"
            )
            for field, size in fields:
                if field != "loads":
                    editor.add_member(
                        usage,
                        "attribute",
                        field,
                        direction="in",
                        redefines=definition + "::" + field,
                        value="Inputs." + field,
                    )

    package(
        "structural-sensitivity-cases.sysml",
        "BlueDogRegressionStructuralSensitivity",
        build,
    )


if __name__ == "__main__":
    main()
