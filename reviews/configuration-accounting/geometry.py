"""Export external CAD integration inputs for native candidate mass accounting.

This uses the native configuration and external geometry functions directly.
It does not require generated numerical kernels. This is geometry evidence:
SysML evaluates current design/material/equipment mass from these SI metrics.
The recorded shape vector and source digests identify the geometry's applicability.
"""

import json
import numpy as np
from tools.boat_analysis.model.runtime import ROOT, analysis_values, load_model
from tools.boat_analysis.geometry.vessel import build_geometry, ballast_geometry
from tools.boat_analysis.geometry.hull import deck_area
from tools.boat_analysis.evidence.records import source_hashes


def main():
    """Write the external geometry receipt at zero wing trim for native projection."""
    inputs = analysis_values("BlueDogAnalysisIntegratedCandidate::Inputs")
    design = inputs["designValues"]
    values = dict(zip(inputs["designNames"], design, strict=True))
    sizing = analysis_values("BlueDogAnalysisSizing::Inputs")
    parameters = dict(
        zip(sizing["parameterNames"], sizing["parameterValues"], strict=True)
    )
    bodies, vectors, _ = build_geometry(values, 16)
    _, center = ballast_geometry(
        values["ballast_kg"] / parameters["ballastDensity"],
        -values["bottom_depth_m"] - values["keel_span_m"],
        16,
    )
    # The coupled geometry convention reflects the wing about its chord at zero trim.
    vectors["wing"][2] *= -1
    vectors["wing"][6] *= -1
    geometry = np.r_[np.concatenate(list(vectors.values())), center]
    record = dict(
        configuration=inputs["identifier"],
        modelHash=load_model().hash,
        design=design,
        geometry=geometry[:51].tolist(),
        deckAreaM2=float(deck_area(bodies["hull"])),
        trimRad=0,
        resolution=16,
        sourceHashes=source_hashes(
            [
                str(p.relative_to(ROOT)).replace("\\", "/")
                for p in (ROOT / "tools/boat_analysis/geometry").glob("*.py")
            ]
            + ["tools/boat_analysis/model/vessel.py", __file__]
        ),
    )
    destination = ROOT / "build/analysis/configuration-accounting/geometry.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(record, indent=2) + "\n")
    print(destination)


if __name__ == "__main__":
    main()
