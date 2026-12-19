# How much more sunlight can the existing hull collect?

**Trial 105 · NR-01 electrical sensitivity** · [Inputs and controller study](upwind.md) · [Reproduction](solar_opportunities.py) · [Numerical results](solar_opportunities.json)

I would first widen the two deck strips from 50 to **75 mm each**. Keeping the same 500 mm length and 160 mm centre lane gave 3.92 W instead of 2.59 W at the bus in the southern 45° case, about **51% more**. The extra panel mass allowance is just 50 g. The nearest corner has about 18 mm of clearance to the modeled deck boundary. Fittings, access and the wing sweep still need a physical check.

## What to try next

1. **Widen in place to 0.075 m².** Make full-size paper templates first. A 25 mm outward shift at the original area gained only 0.04 W under the same sun. That small difference could be sensitive to shadow discretization.
2. **Try 0.10 m² if a 100 mm centre lane is sufficient.** This roughly doubled gross collection to 5.23 W. An assumed improvement in cell efficiency from 20% to 24% would add another 1.05 W at fixed area and 85% conversion efficiency. This is a sensitivity, with no supplier or packaging claim.
3. **Treat 0.13 m² as a tight layout test.** It gave the largest harvest, 6.77 W, but leaves only 60 mm between the strips. I would first check clearance for mast base, wiring, access hatches, instruments, camera sight lines and recovery handling. A larger conformal array would need new geometry and string layout.

| Two identical strips, mm each | Total m² | Centre lane mm | Min edge mm | Added kg | South 45° W | East 45° W | West 45° W | South 12° W | Net Wh in illustrative day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 500 × 50, reference | 0.050 | 160 | 41.7 | 0.30 | 2.59 | 1.44 | 3.02 | 0.75 | 10.8 |
| 500 × 50, shifted | 0.050 | 210 | 17.7 | 0.30 | 2.64 | 1.53 | 3.04 | 0.77 | 11.0 |
| 500 × 75 | 0.075 | 160 | 17.7 | 0.35 | 3.92 | 2.23 | 4.54 | 1.14 | 18.7 |
| 600 × 83.33 | 0.100 | 100 | 22.7 | 0.40 | 5.23 | 3.11 | 5.67 | 1.53 | 26.6 |
| 600 × 108.33 | 0.130 | 60 | 18.0 | 0.46 | 6.77 | 4.04 | 7.30 | 1.98 | 35.8 |
| 600 × 83.33, higher efficiency | 0.100 | 100 | 22.7 | 0.40 | 6.28 | 3.73 | 6.81 | 1.84 | 32.9 |

The sun stays fixed in each run at 600 W/m² direct normal irradiance. The columns are independent conditions. All trips head generally east. A different route can change the shadow pattern. Watts are the time-weighted electrical harvest after conversion and geometric wing and mast shadow, before solar electronics. The illustrative day multiplies the southern 45° harvest by six hours and deducts 0.20 W for 24 hours, all on the equipment bus. This is an arithmetic comparison. A real day has changing solar angle, local weather and changing duties. At 12° instead, six hours at the reference output would leave **−0.27 Wh** after overhead. Check night quiescent current and the ability to sleep the charge electronics without interrupting essential services.

## Why deck area is the limit

The [sizing mesh](../../../tools/boat_analysis/geometry/hull.py) gives 0.336 m² of bare deck. The [60% panel allowance](../../../models/configurations/common.sysml) gives 0.202 m². That scalar limit omits the shape of the deck. With the current fullness exponent of two, full width at the end of a centred strip of length L is 0.42 × (1 − (L / 1.2)²) m. Even with zero centre lane and no edge clearance the largest rectangle is about 0.194 m², at L = 0.693 m. The [0.20 m² IC-03 comparison](../../../models/archive/gorge/ic03.sysml) would require segmentation or another arrangement. Keeping a centre lane reduces usable area further. The Rust input checks cover beam and length. This study also checks all four outer corners against the tapered deck mesh.

Even an unobstructed 0.20 m² array facing 1,000 W/m² squarely for six hours at the modeled 17% combined efficiency gives only 204 Wh before support costs. Continuing this sample's average 29.29 W load for 24 hours would need about 703 Wh at the bus. For persistence I would study payload duty and safe lower-power operation alongside collection. Preserve [low-energy navigation and collision response](../../../models/vehicle/requirements/operation.sysml), [reserve and peak capability with no harvest](../../../models/vehicle/requirements/energy.sysml) and [team retrieval](../../../models/archive/gorge/nr01.sysml). No bank reduction, daily balance, installation or mission credit follows.

Added mass uses the [panel allowance](../../../models/libraries/mechanics/mass.sysml) of 2 kg/m² plus IC-03's provisional 0.20 kg support. This mass was **not** added to the dynamics. The 20.37 kg trial already fails the sealed pitch recovery screen. Recheck mass, centre of gravity, trim, freeboard, stability, sealed recovery and safe handling before installing hardware. An elevated or wing-mounted array would also require checking new inertia, drag, stiffness, cable movement and drive loads.

## How to reproduce and challenge this result

The [study](upwind-study.json) identifies the model files, native runtime and exact Rust binary. Use its saved 1.45 rad/s batch and results under `build/analysis/sailing-loop/loaded`, plus its matching prebuilt `river` executable. From the prepared project root run the following with a fresh output directory.

```sh
uv run python -m projects.sailing.analysis.solar_opportunities --output build/analysis/sailing-loop/solar-opportunities/replay
```

I used the first two validation seeds, 137439030575 and 137439030576, crossing six normal navigation scenarios with mirrored lateral conditions and both aerodynamic brackets. The 48 runs represent 1.171 elapsed boat-hours per layout and sun position. Across 1,152 reruns the script checked identical terminal, fault, position, time, cell count, eligible count and hazard flags against no solar, and reconciled battery energy. The 0.05 m² result differs from the earlier 2.42 W because this sample uses the faster drive and excludes fault holds. The matching native model supplies the hull family and coverage assumption. The original [Rust meter](../src/river/power.rs) uses 128 rays every 100 ms and the realized attitude and wing orientation. The 10 ms plant integration is unchanged. No independent ray-grid convergence or physical calibration has been demonstrated.

I would compare the 50 and 75 mm widths on a bench with the real rotating wing. Log panel and bus voltage/current, reference irradiance, shaft angle and deck attitude. Sweep both tacks and low sun, including patchy shade. Compare separate strings with a common connection including electronics overhead. Check whether wiring mismatch, bypass behavior, wetting and other fittings diminish the modeled 1.33 W gain. Repeat with a different sun angle before considering a deck installation.
