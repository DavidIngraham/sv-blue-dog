# SC-01 experimental shoulder floats

[Trial definition](../../models/science/hull.sysml) · [Numerical inputs](../../projects/vessel/assembly/analysis/fixtures/sea/load-cases.json) · [Current hardware](../../projects/vessel/assembly/candidates/reference/cad/README.md) · [Attempt records](storm.csv) · [Righting arms](righting.csv) · [Source digests and summaries](storm.json)

## What helps after the first breaking set?

The 960 mm control remains the ordinary upwind configuration. The storm experiment combines a 720 mm wing with two rounded closed-cell floats on four hull-contoured saddle envelopes. The PV2 lanes, ballast shoe and W1G acoustic path stay in place. Each 690 mm float has a 50 × 70 mm elliptical section and 1.851 L of displacement. The pair takes the beam to 488 mm and adds 370 g including a 240 g allowance for mounting. The upper surface clears the deck by 62 mm. A strap over the panels would invalidate the electrical comparison.

Wider tubes offered more initial stability but resisted recovery after inversion. The 130 mm round pair stayed upside down on all eight 25 s passive starts. Even the flattened 130 × 70 mm pair left one run near 168°. With no retained wing air, a 70 mm round pair reversed the calculated restoring moment around 165°. The 50 × 70 mm pair increased the righting arm at 20° from 15.9 to 28.5 mm relative to the bare 720 mm wing. The signed arm pointed back toward level through sampled angles up to ±178° with 0%, 50% and 100% wing air. The arm at 178° with no air was just 2.24 mm. Trim, water retention, loose equipment or a seal change could erase this margin.

## What the matched trials show

Knockdowns out of eight runs per weather setting, seeds 4201–4208, 25 s per attempt. The three experimental columns share the same hydrodynamics. The original control ends some attempts at the 15 s retrieval wait after a fault, so it has less exposure.

| Weather | Original 960 | Revised 960 | Revised 720 | Revised 720 with shoulders |
| --- | ---: | ---: | ---: | ---: |
| Hatchery sets | 7 | 5 | 1 | 1 |
| Marginal | 4 | 2 | 0 | 0 |
| Classic | 5 | 8 | 5 | 1 |
| Extreme | 8 | 8 | 6 | 3 |

Every marginal, classic and extreme run with shoulders tripped the operating-domain protection. No stress run earned a valid observation. Starting feathered reduced knockdowns in the sets case to zero but increased wing stalls from one to four. The motion model can continue reporting the free response after a trip. The pilot stays inhibited. None of these exposures establishes safe departure, successful return, or physical survivability.

On the first four confirmation seeds, halving the step from 10 to 5 ms changed individual peak tilt by up to 1.44°. Refining both the time step and the wet-volume quadrature moved a peak by 4.39°. Knockdown counts stayed the same in those checks. Removing incident pressure-gradient forcing changed some peaks by more than 12°. Losing one float increased extreme knockdowns from two to three. Extending classic exposures to 60 s produced one additional knockdown. The unpowered, full main-bay case retained 44.09 kg of water and knocked down in all eight classic and extreme attempts. No pump was credited. In the lighter clear case the flooded boat could finish nearly level with barely any freeboard.

## How to reproduce and interpret the checks

Use `uv run python -m studies.sailing.storm build/analysis/storm-new` from the project root with an unused output directory and a prepared model. The frozen comparison loads the measured triangles and original source hashes. The manufacturing fit requires its own weight and righting check. The paired experiment records 608 individual attempts across the fit screen, confirmation, physics sensitivities, ordinary service and passive recovery. Angles in the attempt file are degrees unless marked as radians, event timestamps and persistence are milliseconds. Null event times indicate no observed event. The service checks are short single-leg samples. Vegetation contact, restart safety faults and early stops remain charged even where a raw sample counter advanced.

The [native implementation](../../projects/simulation/src/river/storm.rs) uses water-relative velocity in the hydrodynamic momentum balance, diagonal submerged added inertia and distributed wave acceleration. [Marine craft equations](https://www.fossen.biz/html/marineCraftModel.html) and [WEC-Sim's hydrodynamic formulation](https://wec-sim.github.io/WEC-Sim/dev/developer/advanced_features.html) give the basis for these approximations. The sea field, wetting and drag remain uncalibrated. This model omits resolved breakers, full radiation and diffraction, pressure impulses, trapped air evolution and structural deflection. The righting check independently clips the reimported surfaces at static trim. It excludes extra displacement of fasteners and saddles. Root bending is aerodynamic only. Rail reaction is an applied-load estimate. Both are sampled at 50 ms boundaries and can miss impact peaks.

The saddles describe contact surfaces only. The narrow gap alongside K1 is a snag and debris risk. Existing weed exposure exercises the current fouling model, which lacks a separate rail entanglement law. Require pull-off and fatigue tests, a loaded inversion test from both sides, a foam damage and water absorption test, and an instrumented wave encounter before considering a field fit. No retention, flotation, weed clearance or self-righting qualification follows from these simulations.
