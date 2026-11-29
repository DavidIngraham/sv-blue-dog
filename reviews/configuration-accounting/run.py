"""Record native configuration accounting and a bounded hull-domain preflight.

Run after model preparation. No operating optimization is performed: the prior
state supplies only a probe pose for geometry-domain checks, not new sailing
performance. Native energy objectives use their model-owned study conditions.
"""

import json
import time

import numpy as np

from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    analysis_values,
    load_model,
    numerical_value,
    scalar_outputs,
)
from tools.boat_analysis.model.vessel import CoupledModel


def main():
    """Save exact inputs, native results and domain findings without accepting hardware."""
    started = time.monotonic()
    model = load_model()
    archive = ROOT / "evidence/runs/2026-11-29-avoidance-budget/battery1450.json"
    prior = json.loads(archive.read_text(encoding="utf-8"))
    sources = [
        "reviews/configuration-accounting/run.py",
        "reviews/configuration-accounting/geometry.py",
        "evidence/runs/2026-11-29-configuration-accounting/geometry.json",
        str(archive.relative_to(ROOT)),
        *[
            p.relative_to(ROOT).as_posix()
            for folder in ("geometry", "model", "mission")
            for p in (ROOT / "tools/boat_analysis" / folder).glob("*.py")
        ],
    ]
    hashes = source_hashes(sources)
    analyses = {}
    for package, cases in (
        ("BlueDogAnalysisConfigurationMass", ("IC01", "IC03")),
        ("BlueDogAnalysisConfigurationEnergy", ("IC01", "IC03Sun", "IC03NoHarvest")),
    ):
        for case in cases:
            name = package + "::" + case
            result = model.run_analysis(name)
            analyses[name] = dict(
                satisfied=result.satisfied,
                outputs=numerical_value(scalar_outputs(model, name, result.outputs)),
                verdicts=[v.explain() for v in result.verdicts],
                diagnostics=[str(d) for d in result.diagnostics],
            )
            print(name, result.satisfied, flush=True)
    preflight = {}
    for name in ("Inputs", "SolarInputs", "SolarNoHarvestInputs"):
        inputs = analysis_values("BlueDogAnalysisIntegratedCandidate::" + name)
        if name == "SolarNoHarvestInputs":
            # Same hardware as SolarInputs; preserve its explicit weather binding.
            preflight[name] = dict(inputs=inputs, hardwarePreflight="SolarInputs")
            continue
        coupled = CoupledModel()
        for key, value in zip(
            inputs["parameterNames"], inputs["parameterValues"], strict=True
        ):
            coupled.parameters[coupled.c["parameterNames"].index(key)] = value
        state = prior["replay"]["cases"][0]["state"]
        actual = coupled.at_state(inputs["designValues"], state, resolution=16)
        geometry_domains = {
            key: float(value)
            for key, value in actual.items()
            if key.startswith("delftDomain")
            and int(key.removeprefix("delftDomain")) >= 6
        }
        _, mass, geometry, _ = coupled.configuration(
            inputs["designValues"], 0, resolution=16
        )
        external = json.loads(
            (
                ROOT / "evidence/runs/2026-11-29-configuration-accounting/geometry.json"
            ).read_text(encoding="utf-8")
        )
        geometry_matches = bool(
            np.allclose(geometry[:51], external["geometry"], rtol=1e-12, atol=1e-12)
        )
        if not geometry_matches:
            raise ValueError(
                "Current CAD integration no longer matches the native geometry projection"
            )
        preflight[name] = dict(
            inputs=inputs,
            probeState=state,
            geometryDomains=geometry_domains,
            withinGeometryDomain=all(value >= 0 for value in geometry_domains.values()),
            mass=mass,
            externalGeometryRevalidated=geometry_matches,
        )
        print(name, "domain17", geometry_domains["delftDomain17"], flush=True)
    validate(hashes)
    output = ROOT / "build/analysis/configuration-accounting/results.json"
    output.write_text(
        json.dumps(
            dict(
                modelHash=model.hash,
                runtimeRevision=REVISION,
                sourceHashes=hashes,
                analyses=analyses,
                preflight=preflight,
                elapsedSeconds=time.monotonic() - started,
                physicalQualification=False,
                scope="Current mass and conditional energy accounting; geometry-domain preflight only, no new operating solve or voyage evidence",
            ),
            indent=2,
            allow_nan=False,
            default=lambda value: (
                value.tolist() if isinstance(value, np.ndarray) else value.item()
            ),
        )
        + "\n",
        encoding="utf-8",
    )
    print(output, flush=True)


if __name__ == "__main__":
    main()
