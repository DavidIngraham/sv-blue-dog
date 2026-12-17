"""Author reviewed mass bookkeeping and remaining operation invariants natively.

The original geometry worksheet is a frozen synthetic observation, identified by
its archive hash. Current material/parameter policies are explicitly bound in the
model. Python performs one-time authoring, not calculation or acceptance.
"""

import hashlib
import json

from authoring import case, package
from operation_migration import changed, vector
from tools.boat_analysis.evidence.records import BASELINE, baseline_record
from tools.boat_analysis.model.runtime import analysis_values


def main():
    """Create bounded native packages preserving each original assertion."""
    record = baseline_record("coupled-mass-reference.json")
    digest = hashlib.sha256(
        (BASELINE / "coupled-mass-reference.json").read_bytes()
    ).hexdigest()
    current = analysis_values("BlueDogAnalysisSizing::Inputs")
    design = [record["design"][n] for n in current["designNames"]]
    geometry = [
        v for n in ("hull", "wing", "keel", "rudder") for v in record["geometry"][n]
    ] + record["ballastCentroid"]
    legacy_parameters = [
        record["parameters"].get(n, 0) for n in current["parameterNames"]
    ]

    def build(editor, root):
        inputs = root + "::Inputs"
        editor.add_member(
            root,
            "analysis",
            "Inputs",
            doc=(
                "Synthetic geometry retained from evidence/runs/2026-10-10-coupled/"
                "coupled-mass-reference.json SHA256 "
                + digest
                + ". This worksheet is not the current vessel. "
                "Non-legacy cases deliberately apply current parameter and material policy to this fixed geometry."
            ),
        )
        editor.add_metadata(
            inputs, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        for name, value, size in (
            ("design", vector(design), 29),
            ("geometry", vector(geometry), 51),
            ("parameters", "BlueDogAnalysisSizing::Inputs.parameterValues", 41),
            ("material", "BlueDogAnalysisSizing::Inputs.materialValues", 10),
            ("legacyParameters", vector(legacy_parameters), 41),
            ("legacyExpected", vector(record["mass"].values()), 21),
        ):
            editor.add_member(
                inputs,
                "attribute",
                name,
                direction="out",
                type="Real",
                multiplicity=f"[{size}] ordered nonunique",
                value=value,
            )
        editor.add_member(
            inputs,
            "attribute",
            "sourceArchiveSha256",
            type="String",
            direction="out",
            value=json.dumps(digest),
        )

        def mass(owner, name, d="Inputs.design", p="Inputs.parameters"):
            editor.add_member(
                owner,
                "attribute",
                name,
                type="Real",
                multiplicity="[21] ordered nonunique",
                value=f"MechanicsMassCalculations::MassProperties({d},{p},Inputs.material,Inputs.geometry)",
            )

        def scenario(
            name, purpose, checks, *, d="Inputs.design", p="Inputs.parameters"
        ):
            owner = case(editor, root, name, purpose, checks)
            # Outputs make the complete native vector binding available for the
            # compiled-adapter transport check without a second Python case table.
            for field, value, size in (
                ("design", d, 29),
                ("parameters", p, 41),
                ("material", "Inputs.material", 10),
                ("geometry", "Inputs.geometry", 51),
            ):
                editor.add_member(
                    owner,
                    "attribute",
                    field,
                    type="Real",
                    direction="out",
                    multiplicity=f"[{size}] ordered nonunique",
                    value=value,
                )
            editor.add_member(
                owner,
                "attribute",
                "actual",
                type="Real",
                direction="out",
                multiplicity="[21] ordered nonunique",
                value="MechanicsMassCalculations::MassProperties(design,parameters,material,geometry)",
            )
            mass(owner, "baseline")
            return owner

        scenario(
            "legacyReference",
            "Retained original material accounting agrees with the archived independent worksheet; no physical qualification.",
            [
                f"Near(actual#({i}), Inputs.legacyExpected#({i}), 1e-12, 1e-11)"
                for i in range(1, 22)
            ],
            p="Inputs.legacyParameters",
        )
        scenario(
            "removeElevatedEquipment",
            "Removing elevated equipment changes mass and vertical first moment by its modeled contribution.",
            [
                "Near(baseline#(1)-actual#(1), Inputs.parameters#(39), 1e-12, 1e-6)",
                "Near(baseline#(13)*baseline#(1)-actual#(13)*actual#(1), Inputs.parameters#(39)*(Inputs.design#(4)+Inputs.parameters#(41)), 1e-12, 1e-6)",
            ],
            p=changed("Inputs.parameters", 41, {39: "0"}),
        )
        scenario(
            "relocateElevatedEquipment",
            "Relocation preserves mass and changes longitudinal and vertical moments by the supplied offsets.",
            [
                "Near(actual#(1),baseline#(1),1e-12,1e-6)",
                "Near(actual#(11)*actual#(1)-baseline#(11)*baseline#(1),Inputs.parameters#(39)*0.2*Inputs.design#(1),1e-12,1e-6)",
                "Near(actual#(13)*actual#(1)-baseline#(13)*baseline#(1),Inputs.parameters#(39)*0.4,1e-12,1e-6)",
            ],
            p=changed(
                "Inputs.parameters",
                41,
                {40: "Inputs.parameters#(40)+0.2", 41: "Inputs.parameters#(41)+0.4"},
            ),
        )
        scenario(
            "ballastIncrement",
            "An additional kilogram of ballast acts at the supplied ballast centroid.",
            [
                "Near(actual#(1)-baseline#(1),1,1e-12,1e-6)",
                "Near(actual#(13)*actual#(1)-baseline#(13)*baseline#(1),Inputs.geometry#(51),1e-12,1e-6)",
            ],
            d=changed("Inputs.design", 29, {16: "Inputs.design#(16)+1"}),
        )
        scenario(
            "wingGlassIncrement",
            "Wing dry-glass surface allocation includes its declared resin mass.",
            [
                "Near(actual#(1)-baseline#(1),Inputs.geometry#(13)*0.1*(1+Inputs.parameters#(1)),1e-12,1e-6)"
            ],
            d=changed("Inputs.design", 29, {22: "Inputs.design#(22)+0.1"}),
        )
        scenario(
            "batteryIncrement",
            "A battery capacity increment equal to specific energy adds one kilogram at its declared installation centroid.",
            [
                "Near(actual#(1)-baseline#(1),1,1e-12,1e-6)",
                "Near(actual#(13)*actual#(1)-baseline#(13)*baseline#(1),-Inputs.design#(3)+(Inputs.design#(3)+Inputs.design#(4))*Inputs.design#(28),1e-12,1e-6)",
            ],
            d=changed(
                "Inputs.design", 29, {17: "Inputs.design#(17)+Inputs.parameters#(13)"}
            ),
        )
        scenario(
            "totalMassAccounting",
            "The body, equipment, drive, storage and ballast accounts close to total mass.",
            [
                "Near(actual#(1),"
                + "+".join(f"actual#({i})" for i in range(2, 11))
                + "+Inputs.design#(16),1e-12,1e-6)"
            ],
        )

    package("mass-bookkeeping-cases.sysml", "BlueDogRegressionMassBookkeeping", build)

    def operation(editor, root):
        editor.add_import(
            root, "BlueDogRegressionOperationReferences::Inputs", visibility="private"
        )

        def result(
            owner,
            name,
            d="Inputs.design",
            p="Inputs.parameters",
            s="Inputs.operatingState",
            h="Inputs.hydro",
        ):
            editor.add_member(
                owner,
                "attribute",
                name,
                type="Real",
                multiplicity="[*] ordered nonunique",
                value=f"MarineSailingCalculations::Evaluate({d},{p},Inputs.environment,{s},Inputs.aero,Inputs.mass,{h})",
            )

        owner = case(
            editor,
            root,
            "hullResistanceForceBalance",
            "Residuary resistance scaling enters both hull drag and total resistance, and an out-of-domain prismatic coefficient remains visible.",
            [
                "Near(increased#(42)-baseline#(42),0.3*bare#(1),1e-12,1e-6)",
                "Near(increased#(26)-baseline#(26),0.3*bare#(1),1e-12,1e-6)",
                "outside#(54) < 0",
            ],
        )
        result(owner, "baseline")
        result(owner, "increased", p=changed("Inputs.parameters", 41, {25: "1.3"}))
        result(
            owner,
            "outside",
            p=changed("Inputs.parameters", 41, {25: "1.3"}),
            h=changed("Inputs.hydro", 12, {11: "0.65"}),
        )
        editor.add_member(
            owner,
            "attribute",
            "bare",
            type="Real",
            multiplicity="[21] ordered nonunique",
            value="MarineResistanceCalculations::Evaluate("
            + vector([f"Inputs.hydro#({i})" for i in range(4, 13)])
            + ",Inputs.operatingState#(4),Inputs.parameters#(32),Inputs.parameters#(35))",
        )
        owner = case(
            editor,
            root,
            "waterlinePreservesHardwareLevers",
            "Changing loaded waterline length changes drag without translating the installed hardware lever arms.",
            [
                "Near(changed#(3),baseline#(3),1e-12,1e-6)",
                "not Near(changed#(42),baseline#(42),1e-12,1e-6)",
            ],
        )
        d = changed("Inputs.design", 29, {10: "0.1"})
        s = changed("Inputs.operatingState", 9, {5: "45", 7: "0", 8: "3"})
        result(owner, "baseline", d=d, s=s)
        result(
            owner,
            "changed",
            d=d,
            s=s,
            h=changed("Inputs.hydro", 12, {4: "Inputs.hydro#(4)*0.9"}),
        )

    package(
        "operation-force-cases.sysml", "BlueDogRegressionOperationForces", operation
    )


if __name__ == "__main__":
    main()
