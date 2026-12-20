"""Exercise the shortlisted wing on the gated passage and in the offline studio."""

import argparse
from pathlib import Path

from sysml_python import execution_session

from . import beat, integrated as sim, matched

LABELS = {
    "original": "Original worm · selective",
    "control-only": "Original worm · new controls",
    "gear-only": "Q16 · selective",
    "tack": "Q16 · tack assist",
    "sampling": "Q16 · sampling only",
    "combined": "Q16 · both assists",
    "limited": "Q16 · both + moving current cap",
    "compact": "Q21 · both + cap",
    "fast": "Q6 · backdrivable + cap",
    "wide": "Q16 · EC45 + cap",
    "high": "Q16 · EC32 + cap",
    "planet": "S1 · planetary + powered hold",
    "dynamic": "S1 · planetary + phase shorting and intermittent FOC",
    "braked": "S1 · planetary + spring brake",
    "hybrid": "S1 · planetary + worm",
    "legacy": "S1 · Q34 + both assists",
}


def trials(job, p):
    """Export just the changed profile fields so environmental controls stay live."""
    arms = dict(beat.cases(job, p, "upwind", False))
    return {
        k: dict(
            worm=arms[k]["worm"],
            motor=arms[k]["integrated"]["motor"],
            beat=arms[k]["survey"].get("beat"),
            label=label,
        )
        for k, label in LABELS.items()
    }


def mission(binary, q, p, settings, out, seeds, variant, *, physical=False):
    """Evaluate both sortie decisions, retaining denials and unreturned legs."""
    out.mkdir()
    batch = q[1] | dict(workers=12)
    index = []
    for seed in seeds:
        base = sim.scene(q, "upwind", seed)
        if variant.startswith("hold-"):
            j = dict(beat.corrections(base, p))[variant]
        else:
            j = dict(beat.cases(base, p, "upwind", False))[variant]
        if physical:
            from .solar_mission import fit_cartridges

            j = fit_cartridges(j, sim.science.science_model(), p)
        j["survey"].update(
            approach=True,
            endpointEaseRad=settings["endpointEaseRad"],
            beatEaseRad=settings["beatEaseRad"],
        )
        index.append(("approach", j))
    allowed, rows = sim.run_legs(binary, batch, index, settings, out, "out")
    back = [
        ("approach", h)
        for (_, j), r in zip(allowed, rows, strict=True)
        if (h := sim.return_job(j, r, settings))
    ]
    _, returns = sim.run_legs(binary, batch, back, settings, out, "home", True)
    home = {r["job"]["seed"] - 2000: r["metrics"] for r in returns}
    outbound = {r["job"]["seed"]: r["metrics"] for r in rows}
    table = []
    for seed in seeds:
        a = outbound.get(seed, {})
        b = home.get(seed, {})
        table.append(
            dict(
                seed=seed,
                out=a.get("terminal", "withheld"),
                fault=a.get("fault"),
                home=b.get(
                    "terminal",
                    "withheld" if a.get("terminal") == "finish" else "no arrival",
                ),
                valid=a.get("integrated", {}).get("valid", 0),
                credit=0
                if not a
                else sum(
                    sim.lab_decision(sim.science.science_model(), x)
                    for x in a["integrated"]["journal"]
                ),
                cells=a.get("integrated", {}).get("valid_cells", []),
                netWh=a.get("used_wh", 0) + b.get("used_wh", 0),
                exclusion=any(x.get("entered_exclusion", False) for x in (a, b)),
                collision=any(x.get("collision", False) for x in (a, b)),
            )
        )
    return table


@execution_session()
def run(out, seeds, variant):
    """Prepare both virtual fits, a browser fixture and mission outcomes."""
    out.mkdir(parents=True, exist_ok=False)
    model = sim.science.science_model()
    p = beat.settings(model)
    loop = sim.loop
    binary = loop.build()
    sources = sim.fingerprints(
        Path(__file__),
        Path(beat.__file__),
        Path(matched.__file__),
        *(
            x
            for x in (loop.CRATE / "replay").iterdir()
            if x.suffix in (".jsx", ".mjs", ".css", ".json")
        ),
    )
    info = dict(
        runtime=sim.science.REVISION,
        sources=sources,
        parameters=p,
        compiler=loop.invoke("rustc", "-Vv").decode(),
        binary=sim.hull_study.digest(loop.CRATE / binary),
        hardwareAccepted=False,
        mode="virtual mission",
        variant=variant,
    )
    settings = sim.passage.settings()
    for pump in (False, True):
        d = out / ("pump" if pump else "standard")
        d.mkdir()
        q = sim.candidate(pump)
        wire = sim.coverage(model, binary, q[1], q[2]["straight"], pump)
        if not pump:
            wire["driveTrials"] = trials(sim.scene(q, "upwind", seeds[0]), p)
            std = q
        sim.studio(d, q, seeds[0], info, pump, wire)
        names = ("blocked",) if pump else ("two", "upwind")
        result = loop.execute(
            binary, q[1] | dict(jobs=[sim.scene(q, n, seeds[0]) for n in names])
        )
        loop.write(d / "trial-results.json", result)
        loop.write(d / "candidate.json", q[0])
    rows = mission(binary, std, p, settings, out / "gated", seeds, variant)
    sim.validate(sources)
    loop.write(out / "summary.json", dict(provenance=info, rows=rows))
    print(
        "Arrivals",
        sum(x["out"] == "finish" for x in rows),
        "returns",
        sum(x["home"] == "finish" for x in rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--variant", choices=LABELS, default="combined")
    parser.add_argument("--count", type=int, default=24)
    a = parser.parse_args()
    if not 1 <= a.count <= 1000:
        parser.error("Bad count")
    run(a.output, range(6521, 6521 + a.count), a.variant)
