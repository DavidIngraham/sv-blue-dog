# SC-01 H1 outer hull

[SolidCraft parent](H1.sc) · [STEP exchange](H1.step) · [Lines drawing](../../../../../docs/figures/science-hull.png) · [Study results](../../../../../docs/simulation-studies.md#what-does-the-hull-change)

The [C1 chassis](../C1/README.md) shares these coordinates. Add `--chassis` for separate printed and fit assemblies. The loaded study uses C1 mass even when CAD generation is omitted.

## Regenerate one hull

From the repository root, after the normal model preparation, use a fresh output directory for each run. The native CAD export needs SolidCraft CLI (checked with 0.58.0). The tick path uses the same Rust release runner as the sailing studies.

```sh
uv run python -m tools.boat_analysis.cli hull --grid --cad --ticks straight rough beat
uv run python -m tools.boat_analysis.cli hull --index -1 -1 1 --cad --ticks straight rough beat
uv run python -m tools.boat_analysis.cli hull --step-ms 5 --ticks straight rough beat
```

The first command screens all 27 shapes and exports the centre. The second evaluates the lightest shape that cleared this grid. The third repeats the centre with a smaller timestep. Each writes under `build/analysis/SC-01`. Use `--output` to name a new directory. Omit `--cad` or `--ticks` when those tools are unnecessary.

## Change the design

1. The [SysML parent](../../../../../models/science/hull.sysml) owns dimensions in metres, masses in kilograms, and grid steps. The sail budget supplies the equipment and lab subtotal. At the study boundary, `--index` adds −1, 0 or +1 step to beam, span and sweep respectively. Use [evaluate](../../../../../tools/boat_analysis/geometry/science_hull.py) directly for continuous studies from the live baseline. Keep negative margins in search results. The tick adapter refuses them.
2. `candidate.json` records inputs, coordinates, loaded properties, the native source snapshot hashes and the candidate fingerprint. The same selection drives `lines.png`, the optional CAD command file and the tick batch. The output manifest binds the exact files to that fingerprint. The numerical surface uses shape-preserving cubic interpolation between the 13 spline waterlines. The CAD kernel lofts through the same stations. Check section shape as well as volume before tooling.
3. In SolidCraft, x points forward, y to port and z up. The origin is halfway along the boat on the construction plane. Dimensions are millimetres. The named parameters are Length, Beam, Deck, Depth, Span, Aft, RootChord, RootWidth, ToeWidth and Sweep. Setback follows Span and Sweep. A local CAD edit explores a shape. Transfer an accepted change to SysML and regenerate both downstream paths before comparing it. Keep detail work in a separate design so regeneration preserves it.
4. The [tick adapter](../../../../../tools/boat_analysis/hull_study.py) shifts heights to the loaded waterline. `batch.json` and `results.json` provide the exact inputs and tick traces. The solver samples wave height in four regions and integrates 64 buoyancy columns per band. Loads use lumped equipment, rig and ballast and a distributed skin. Small-angle stability and coarse projected keel loads are screening approximations. SC-01 does not inherit NR-01 retrieval eligibility. The legacy controller, MEMS transport, synthetic weather and force coefficients remain experiment inputs.

## Independent heel check

Run `uv run python -m projects.vessel.assembly.analysis.check <run-directory> --chord 0.18` on an output containing CAD. The check compares the numerical columns to the saved solid tessellated at the indicated chord tolerance in mm. It rotates the closed mesh about the fore-and-aft axis, solves immersion at fixed trim and reports the transverse lever and residual longitudinal offset. The comparison uses the study loading and a closed deck. At 90° the column result is left undefined.

## Manufacturing boundary

This closed body is the finished external volume. SolidCraft's homogeneous solid mass has no role in the installed mass account. The parent includes no cavity, laminate, sole insert, deck hatch, mast bearing, rudder bearing, steering foil or sensor openings. The guide box in the drawing is a reservation for bench access. Develop separate inward skin offsets, supports, joints, hardware and flushing paths once the laminate, lead-throughs and instrument are measured. Reconcile the resulting as-built mass distribution and wetted shape before relying on predictions.
