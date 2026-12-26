# Comparing W1F and the Portable Mini in the short lane

**18 December 2026 · [Interactive flow maps](Head-flow.html) · [Numerical cases and fingerprints](Head-flow.json)**

I would compare the heads at matched yaw and independently measured approach speed. A single side-by-side scale factor would hide the effects of the central post and narrow gap. The instruments occupy the same station in separate runs. The calculation estimates what the moving air contributes to travel time. Neither instrument's calibration, dropout logic or indicated reading is simulated.

## What the air does

At 1 m/s the coarser of the two main grids gives almost the same **average** axial flow as the empty lane for W1F, yet the central post casts a slow wake across one side of the sensing square. The faster air on either side hides that deficit in an average. The Mini estimate has a much larger post relative to the opening. Its wake covers more of the paths. A wind direction that puts one path behind the post can give a very different comparison from one that puts the wake between paths.

The table samples the same mid-gap annulus for each head, 8–16 mm from the axis. The first two columns give the spatial mean and spatial standard deviation of axial velocity as percentages of the approach speed. The empty control gives 100% and zero. The last two columns give the range of **virtual** speed divided by approach speed across 19 path orientations. These are distinct quantities. Spatial variation is not turbulence intensity.

| Approach | W1F mean / SD | Mini mean / SD | W1F path speed | Mini path speed |
|---|---:|---:|---:|---:|
| 0.10 m/s | 108 / 20% | 75 / 36% | 86–96% | 55–66% |
| 0.20 m/s | 107 / 24% | 88 / 43% | 88–100% | 64–80% |
| 0.50 m/s | 104 / 31% | 94 / 49% | 88–104% | 73–91% |
| 1.00 m/s | 103 / 33% | 96 / 52% | 87–106% | 76–100% |
| 2.00 m/s | 102 / 33% | 98 / 54% | 87–108% | 78–107% |

At 1 m/s the virtual W1F minus Mini speed is about +0.06 m/s at 0°, +0.21 at 30° and +0.11 at 45°. The largest absolute difference in direction in that sweep is about 6°. On the finer mesh the speed differences at those three angles are +0.08, +0.20 and +0.10 m/s. Near equality at one angle does not establish agreement elsewhere. No offset should be subtracted from measured data on this evidence.

## What is known about the heads

- **W1F.** The [firmware profile](../../../vessel/sensors/wind/analysis/down/firmware_inputs.py) inherits the adjustable Rev E mechanical design. I used the [29 mm CAD envelope export](../../../vessel/sensors/wind/cad/basis/W1E/W1E-Fit.json) associated with the [STEP assembly](../../../vessel/sensors/wind/cad/basis/W1E/W1E-29.step), rather than the illustrative stand rendering. The solid model retains the 43 mm body, 42 × 2 mm reflector, 3 mm central tube, guide, ferrule and 16 mm roof post. I closed the housing and represented the fork, slit socket and transition by circular envelopes. I omitted the small sling, cable ties and seams.
- **Calypso.** Section 3.1 of the [Portable Mini manual](https://www.calypsoinstruments.com/web/content/68427) gives 43 mm diameter and 47 mm height. The side photograph shows a central support, unlike the old four-post illustration in the [roof guide](Roof.pdf). Scaling from that view gives a working estimate of a 10 mm gap, 9 mm post and 11 mm tripod-side cap. The larger housing fills the remaining height. The 42 mm tripod seat and 27 mm stem are included. The model omits rounding and face recesses. I varied gap and post independently over 8–12 and 7–11 mm, respectively. These are sensitivity cases, not manufacturing tolerances.
- **Height check.** The estimated base-to-gap centre distance is 16 mm. With the [existing hanger](README.md#swap-the-mini-and-w1f) the required stack is 32 minus that distance in mm. A 16 mm stack would exceed the supplied 15 mm by 1 mm. Measure the actual device before choosing shims. The calculation assumes both gaps are exactly centred. The example 8 mm shim in the illustration is not a measured fit.

## How to read the sweep

The envelope is axisymmetric. The solver runs once for each speed and geometry. The four adjacent transducer paths then rotate through the same field in 5° steps from 0° to 90°. The assumed pattern repeats every quarter turn. A real housing, an asymmetric sling or electronics timing can break this symmetry. Zero degrees aligns the first pair of parallel paths with the incoming flow. The Mini's actual acoustic orientation relative to its case mark is unknown.

I used four V-shaped rays from the lower transducer plane to the upper reflector and back, with 50 midpoint samples per leg. The virtual measurement integrates all three velocity components projected along each leg, divides by the horizontal chord, averages parallel pairs and rotates the vector back to tunnel axes. This is the first-order, low-Mach response corresponding to the [W1F reciprocal calculation](../../../vessel/sensors/wind/firmware/wind.c). Both virtual heads use a 30 mm transducer circle for a controlled comparison. Changing the assumed Mini radius from 15 to 12 or 17 mm moves its speed proxy by up to about 5 percentage points at 0.2 m/s. No Mini signal-processing details have been inferred.

## Numerical limits

The [3D finite-volume solver](../analysis/head_flow.cpp) advances staggered velocities with explicit advection and diffusion, an incremental pressure projection and no-slip solid surfaces. The assumed kinematic viscosity is 15 mm²/s. The 400 × 200 × 200 mm straight section has uniform inflow, slip walls, downstream pressure reference and a vertical symmetry plane. The calculation excludes the fan, bypass and [honeycomb wake](Light-flow.md) to isolate head interference. The comparison cannot predict their combined effect. Symmetry suppresses alternating lateral shedding. Grid and numerical diffusion also suppress wake structure. There is no resolved turbulence or physical validation.

The nominal half-domain uses 101 × 39 × 93 cells, locally 1 mm with stretching away from the station. Time steps correspond to 0.18 mm of inlet travel. I discarded 135 mm of initial travel, then averaged two 65 mm windows. Nominal final outlet flow differs from inlet by less than 0.8%. The empty control recovered unity speed and zero yaw. Only two short windows were compared. Their speed proxies differ by up to 8 percentage points for the Mini. The results do not establish statistically stationary wakes.

The original 20% upwind blend became unstable in some faster runs. I discarded failed outputs and used 55% and seven pressure sweeps for the nominal comparison. At 0.5 m/s the less diffusive six-sweep scheme changes Mini speed by up to 9.4 percentage points. The four Mini geometry cases use six sweeps, 20% upwind at 0.2 m/s and 55% at 1 m/s. Compare dimensions within the same column. The lower-speed sensitivity table uses different damping from the main chart.

The 1.5 mm coarse mesh and five sweeps changed Mini speed by up to 19 percentage points at 1 m/s. Refining from 1 to 0.8 mm with seven sweeps changed speed by up to 5.2 points for W1F and 4.3 for the Mini. W1F direction shifted up to 3.6°. The finer annular means at 1 m/s were 99% and 95%. The sign of a small mean offset is uncertain. A 3 mm tube spans only a few cells. Treat these estimates as test priorities.

## Bench sequence

1. Measure the Mini's clear gap, central post diameter and tripod face to gap centre. Check the two centre heights and clock marks after hanging. The [manufacturer datasheet](https://www.calypsoinstruments.com/web/content/68779) lists a 1 m/s threshold. Use an independent low-speed reference below that and treat 1 m/s as a boundary case.
2. Use a separately guarded air source. Check the empty lane and repeat at 2 m/s with the same independently monitored approach speed. Swap W1F, Mini, then W1F again at each mark. Record raw vectors, displayed vectors, availability and variation over time. A fixed fan command may give different flow when the heads are swapped.
3. Start with the wheel's 30° increments through a full turn. If possible offset the starting alignment by 15° and repeat to cover 15° and 45°. Compare the repeated quarters before combining them. A persistent angle-dependent mismatch needs separating from mounting error, transducer clocking and factory calibration.

## Reproduce

Use the repository environment with the current W1F profile and a C++20 compiler. The [case builder](../analysis/head_sweep.py) writes raw meshes and fields under the existing analysis directory. The [report driver](../analysis/head_report.py) checks the geometry masks, empty control and profile. The original trials used successive local builds with the upwind blend fixed, selected by speed and finally passed explicitly. The final driver supplies the listed settings for replay.

~~~powershell
$out = "build/analysis/flowstand/air"
New-Item -ItemType Directory -Force $out
g++ -O3 -march=native -std=c++20 projects/test_equipment/flow_stand/analysis/head_flow.cpp -o "$out/head_v3.exe"
uv run --no-sync python -m projects.test_equipment.flow_stand.analysis.head_sweep --all
uv run --no-sync python -m projects.test_equipment.flow_stand.analysis.head_report
~~~
