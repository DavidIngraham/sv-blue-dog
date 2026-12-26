# Did the lighter tunnel compromise the flow?

**18 December 2026 · Short roof lane · Design comparison**

I would keep the [lightweight project](PLA-Light.md) for bring-up. The shorter grid gives weaker direction control at the lowest speed tested. Both models predict smaller periodic speed variations behind it. Neither establishes the uniformity of the complete tunnel. For a draft-prone room and tests near 0.10 m/s, keep the [36 mm inlet](projects/22-grid.3mf) as a fallback. It fits the same lane. The linked single-part project uses PETG. For the PLA version use plate 5 of the [compact project](FlowStand-P1S-PLA-Compact.3mf).

## What changed at the sensor station?

The [earlier pressure and potential-flow study](Airflow.md) represents a longer conditioned tunnel. It prescribes residual crossflow and cannot resolve individual inlet cells. Here I compare the short carton at matched incoming mean speed, with the sensor station 206 mm downstream of the grid face. The shorter grid leaves 184 mm to mix instead of 170 mm. Shorter passages give the air less time to develop both a straight flow direction and a strongly peaked velocity profile.

Each pair below goes from **36 mm to 22 mm**. The angle column uses an imposed 20 mm/s transverse draft **before** the inlet. The last two columns use axial incidence and molecular mixing. Peak means the largest absolute deviation from the mean over one repeating pattern. These are separate sensitivity tests, not components to add.

| Mean speed | Peak local angle in slot model | Peak local axial ripple in hex model | Peak axial ripple averaged along one reflected path |
|---|---:|---:|---:|
| 0.10 m/s | 0.316° → 0.518° | 0.74% → 0.44% | 0.22% → 0.13% |
| 0.20 m/s | 0.227° → 0.266° | 8.74% → 6.03% | 2.60% → 1.79% |
| 0.30 m/s | 0.187° → 0.200° | 18.22% → 13.29% | 5.50% → 3.99% |
| 0.50 m/s | 0.137° → 0.143° | 28.56% → 21.91% | 9.39% → 7.14% |

**The relative trend is more useful than those percentages.** At 0.10 m/s with a gentler 5 mm/s inlet draft, peak slot angle changes from 0.101° to 0.139°. At 0.50 m/s the angle difference is smaller than the numerical sensitivity. The two models disagree on absolute ripple. For example, at 0.20 m/s the aligned slot model gives 5.44% and 3.85%. Doubling only the downstream diffusivity in the hex model drops the corresponding path peaks to 0.19% and 0.11%. This is an illustrative mixing change, not a measured turbulence model.

### Other geometry

I checked the two fused grille sections against the original STL inside the 174 mm bore. The difference in blocked area by symmetric difference is below 0.1 mm² per grille at 1.5 mm from the print bed. Each section is about 67.6% open. The shorter outside rim could still change the seal. The four spreader ports retain 6,400 mm² total area. In the existing four-port potential model, shifting the discharge plane from 301.20 to 300.76 mm with ±20% left/right extraction imbalance changes peak speed variation by about 0.001 percentage point and peak angle by about 0.001°. This isolates distance only. Plate bow, edge losses, the shorter guide tabs, seam leakage, fan vibration and speed at a given throttle remain unmeasured.

## How I checked the calculations

- [Slot solver](../analysis/cell_flow.cpp) uses regularized D2Q9 lattice Boltzmann flow in a 256 mm long periodic strip. I imposed velocity 16 mm ahead of the grid, used halfway bounce-back walls, and copied the interior state at the outlet 34 mm past the station. Air kinematic viscosity is assumed to be 15 mm²/s. The grid wall rounds to 0.50 mm on both meshes. A periodic slot exaggerates spanwise coherence and cannot represent three-dimensional turning.
- The main runs used 32 nodes per pitch, lattice speed 0.065 and 2.5 domain transits. At 0.10, 0.20 and 0.50 m/s I repeated them at 64 nodes and 2.05 transits and separately at lattice speed 0.045. Refinement changed peak angle by less than 0.023° and peak axial ripple by less than 0.16 percentage point. The last two 0.35-transit mean velocity profiles differed by less than 0.001% of inlet speed. Station mean speed stayed within 0.6% of the inlet. The empty periodic strip preserved the imposed 5.71° direction at 0.20 m/s. An initial unstable unregularized formulation was discarded.
- [Hex calculation and checks](../analysis/light_flow.py) march axial momentum in a periodic pair of 16 mm pitch hexagons with 0.55 mm nominal walls. I used uniform mean advection, zero velocity in the discretized walls, a uniform pressure correction for constant flux and free Fourier diffusion after exit. At 64, 96 and 128 samples per pitch the trend persisted. The 96 to 128 change in peak ripple was below 0.24 percentage point. The two-leg path average uses the [Rev F simulator geometry](../../../vessel/sensors/wind/analysis/down/waveform.py), 29 mm vertical gap and 21.2 mm horizontal span. I varied the path alignment relative to the cells and sampled yaw every 15° from 0° through 75°, freezing the wake at the station. It estimates spatial averaging only. It does not predict indicated wind speed, direction error or Calypso response.
- These are empty, periodic interior models. Neither resolves the carton edges, room turbulence, real print roughness, head and reflector blockage or rotating blades. No full-lane 2% or 1° claim follows. A residual draft already present at the sensor is different from the upstream draft tested here.

## First bench comparison

Seal the seams and check the spreader stays flat. Use an independently guarded air source and leave the printed PLA fan unpowered. Compare the open frame and short grid first. If needed, repeat with the longer grid. Match measured centre speed, starting at 0.2 and 0.5 m/s, then try 0.1 m/s only with a reference that resolves it. Traverse the empty lane at the centre and ±40 mm horizontally and vertically, then repeat a central line in 2 mm increments over 32 mm. The coarse grid alone can miss the cell pattern. Log mean speed, direction and fluctuations in repeated blocks, reverse the order, then check each head in the same position. Use the Mini for relative comparisons within its useful range. Keep the long grid only if the angular improvement exceeds repeat scatter and matters for the test.

## Reproduction

From the repository root with the local C++20 compiler, current Rev F profile and generated CAD available, run the following in PowerShell. The [comparison output](Light-flow.json) contains the processed cases, station profiles, runtime and source fingerprints. Fresh runs write to `build/analysis/flowstand/air/light.json`.

~~~powershell
$out = "build/analysis/flowstand/air"
New-Item -ItemType Directory -Force $out
g++ -O3 -march=native -std=c++20 -fopenmp projects/test_equipment/flow_stand/analysis/cell_flow.cpp -o "$out/cell_reg.exe"
uv run --no-sync --with networkx --with pyamg==5.3.0 python -m projects.test_equipment.flow_stand.analysis.light_flow
~~~
