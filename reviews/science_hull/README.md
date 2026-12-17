# Inspect the SC-01 H1 hull family

The [outer hull](../../cad/hull/H1/README.md) is an editable SolidCraft parent. These checks compare the selected load, the independent CAD loft and the simulator's reduced geometry. All outputs are local studies. They are unsuitable for authorizing manufacture or deployment.

## Reproduce the paired comparison

Start with the repository's prepared model and the [sailing replay dependencies](../../packages/sailing/README.md). The examples use new run directories. On Windows the viewer uses the sailing package's WSL installation of esbuild and Three.js.

```sh
uv run python -m tools.boat_analysis.cli hull --grid --cad --ticks straight rough beat --output build/analysis/SC-01/loft/H1
uv run python -m tools.boat_analysis.cli hull --index -1 -1 1 --cad --ticks straight rough beat --output build/analysis/SC-01/loft/H1-light
uv run python -m tools.boat_analysis.cli hull --step-ms 5 --ticks straight rough beat --output build/analysis/SC-01/loft/H1-fine
uv run python -m reviews.science_hull.check build/analysis/SC-01/loft/H1 --chord 0.18 > build/analysis/SC-01/loft/H1-static.json
uv run python -m reviews.science_hull.check build/analysis/SC-01/loft/H1-light --chord 0.18 > build/analysis/SC-01/loft/H1-light-static.json
uv run python -m reviews.science_hull.explore build/analysis/SC-01/loft/H1 build/analysis/SC-01/loft/Explore.html --compare build/analysis/SC-01/loft/H1-light
```

Open Explore.html locally. Choose values or load a row from the results. The viewer displays the numerical surface and shows a command for the chosen point. It never runs a solver or edits the model. Negative ballast room excludes a point from the tick comparison. For an alternate parent, rerun the grid and check the lightest passing index before reusing the light-hull command.

## Interpret the files

* Check the fingerprint in candidate.json against the loft in batch.json. The completion manifest provenance.json records source, executable and artifact hashes. Two timesteps of the same shape should share a candidate fingerprint.
* Compare static righting arms in metres at fixed trim. The CAD check finds the submerged centre by clipping the rotated mesh to a horizontal plane. The second estimate integrates the simulator's transverse strips in flat water. It checks the input representation independently of the Rust time integration. The longitudinal offset is a residual at constrained pitch. Free pitch may change the equilibrium significantly.
* At exactly 90 degrees a column has no vertical extent. The independent mesh still yields a lever. The static comparison leaves the second value empty. The runtime regularizes near-horizontal columns. Do not use it for an inversion decision.
* Compare terminal reason, completion time, peak tilt and tracking using the same seed. The [study discussion](../../docs/simulation-studies.md#what-does-the-hull-change) distinguishes numerical sensitivity from measurement.
