"""Bind mast prototypes to the verified IC-01 receiver input snapshot."""

import json
from .prepare import OUT, HERE, ROOT, REVISION, digest, native
from .simulate import load

MAST = OUT.parent / "mast"


def main():
    """Run pinned OpenSysML on the RF sources and the additional prototype package."""
    original, _ = load()
    cfg = json.loads((OUT / "configuration.json").read_text())
    model = HERE / "mast.sysml"
    files = [ROOT / p for p in cfg["sources"]] + [model]
    package = "BlueDogMastAntennaStudy::mastCoupons."
    expression = (
        f"(BlueDogRfScreen::revisionA.inputs, {package}straight, {package}parameters)"
    )
    data = json.loads(native("-e", expression, models=files).rsplit("  = ", 1)[1])
    if data[:10] != original[:10] or len(data) != 32:
        raise ValueError("Incompatible study snapshot")
    print(data)
    MAST.mkdir(parents=True, exist_ok=True)
    (MAST / "inputs.json").write_text(
        json.dumps(
            dict(
                values=data,
                revision=REVISION,
                model=digest(model),
                parent=digest(OUT / "configuration.json"),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
