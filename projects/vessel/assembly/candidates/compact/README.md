# Blue Dog • What to carry into the next hull layout

**SC-038 applies to the complete installed sweep.** The [compact fit](compact-fit.md), [S1 cartridges](cartridges.md) and [recessed steering disk](stern.md) are complementary proposals. The dimensional and sealing checks are still open. See the [common pilot comparison](../../../../../studies/steering/moments.md) for the latest steering evidence.

[**Flush rudder and hull**](stern.md) · [Load paths](s1-mounts-cartridge.svg) · [Seals and wiring](s1-seals-cartridge.svg) · [S1 cartridge sketches](cartridges.md) · [Both drives](s1-iso-cartridge.svg)

Use the five-print proposal and the recessed rotating disk for the next packaging check. The previous external guide and fixed shield remain as comparisons only. Keep the earlier saddle and cell intent.

**Start with the [compact hull packaging study](compact-fit.md)** for the 1.20 m overall limit and fixed-area wing. The sketches and solar replay below use the 1.32 m comparison boat. Carry their design intent forward and recheck their dimensions on the compact boat.

**25 December 2026 · SC-01-PV2-960 · Owner direction for sketches.** Keep the [current assembly](../reference/cad/README.md) as the comparison. Resolve the service interval, loads, solar area and access together before fixing the mast station, hatch cuts, battery position or saddle dimensions. These studies leave the model, CAD and manufacturing release unchanged.

## Mechanical intent

* **Wing and keel.** Carry both mast bearing reactions through one curved, glass-reinforced printed saddle around the isolated lab, into both keel roots and out to the hull skin. Blend the load paths with radii. Retain hard bearing lands and a removable drive and K1 blade. The [wing housing](s1-wing-dfm.svg) shows how to consolidate board mounts and housing into three proposed prints. The [saddle plan](sc01-saddle-layout.svg) sets the structural direction wherever the earlier standalone mount differs.
* **Flood survival and access.** Pursue the [four independently sealed cells](sc01-saddle-cells.svg) in the [saddle cutaway](sc01-saddle-cutaway.png). Use sparse infill locally, continuous skins, bonded closures and accessible leak checks. Evaluate Smooth-On on wet, flexed coupons. The 5 L ambition still needs measured mass, displacement, failed-cell trim and recovery trials. Retain independent aft foam as the fallback. Keep lift paths for batteries, electronics and lab, open drains to the leak sensor and a cleanable pickup route to the empty pump bay. No active pumping credit.
* **Steering.** Bring the [blade directly out of the hull](stern.svg). Center the 110 mm root on a trial Ø120 disk rigidly attached to the stock and blade. Keep serviceable seals, positive retention, stops, sensing and removal from below. Check hinge direction, rubbing, weeds and leakage at both locks, under load and in reverse. **Deferred** · Revisit [stern performance and stock angle](stern.md#stern-performance-and-stock-angle) before fixing the aft hull lines. Compare the two horizontal disk heights with an inclined disk following the rise of the stern.

The [sketch notes](sc01-sketch-notes.md) specify the comparison articles, fabrication ideas, uncertainties and proof tests. The perspectives show form. Dimensions are trial envelopes.

## Does the sail cost enough sunlight to redesign the deck?

**Keep PV2 as the control and mock up a second removable cassette shape.** The [earlier search](../../analysis/coverage_trade.py) screened 225 fits with two straight lanes on the 1,200 mm parent wing. It sampled every 37th hour and replayed finalists. It could not choose a different offset at each station. The [prototype selection](../../../../../docs/energy.md) also kept the mast at +105 mm for structural and sailing reasons.

![Light blocked by the wing and shaft over the six pairs of panels, current and proposed](pv2-shade.svg)

I compared the 960 mm wing, twelve unchanged [PV2 sections](../../cad/PV2/README.md), one tracker, scheduled 63.76 Wh/day duty and the same full starting pack. Values below use 16 × 4 rays per cell. Daily energy includes conversion, the 20 W cap and controller draw, before spill at full charge. Each 14-day start must stay above the protected energy boundary throughout. The starts overlap.

| Layout or diagnostic | Mean Wh/day | Jun–Aug Wh/day | Dec–Feb Wh/day | Starts clearing energy / 1,083 | Winter / 258 |
|---|---:|---:|---:|---:|---:|
| Straight PV2 | 64.03 | 110.22 | 22.96 | 658 | 6 |
| Move pairs 4 and 5 outboard | 66.01 | 113.99 | 23.55 | 672 | 12 |
| Move five pairs outboard | 66.32 | 114.38 | 23.74 | 672 | 12 |
| PV2 with all rig shadows removed | 84.51 | 146.91 | 30.09 | 760 | 66 |

All four clear 276 of 276 summer starts. Removing just the shaft shadow gives 64.11 Wh/day, assigning overlapping shadows to the wing. The rig intercepts 18.0% of incident energy and costs 24.2% of available electrical energy. A partially lit series string can lose more current than the shaded area suggests. A second tracker separating the lanes gives 63.73 Wh/day after its extra draw. Assuming one wind-relative tack all the time gives 62.71 or 65.34 Wh/day on PV2. None of these cases measures sailing performance.

The six pair centres run aft to forward at −445, −315, −185, −55, +75 and +205 mm. Measure each inner edge from the centreline. PV2 uses 37 mm everywhere. The two-pair trial uses 37, 37, 37, 85, 70 and 37 mm. The five-pair trial uses 37, 65, 85, 85, 70 and 45 mm. All retain the same 6.23 mm minimum to the bare H1 outline. The foremost pair still loses a third of its light in the two-pair trial. Try changing the shape or orientation of those cells next. Outboard placement increases exposure to immersion at heel. Check actual freeboard, bridges, wiring, deck seals and hatch withdrawal with the revised saddle.

## What to size first

1. Define the intended reach and deployment months for the [14-day service target](../../../../../models/science/endurance.sysml). Even the impossible clear-deck case falls short of 90% across this entire record. A weather start is neither a field deployment nor evidence of valid samples. Preserve [protected return](../../../../../models/science/requirements.sysml) with no future solar credit.
2. Meter lab warm-up, radio and both actuators through holding and sailing. The [service study](../../../../../studies/steering/physical-baseline.md) finds 815 starts at the assumed lower actuator idle draw versus 659 on its normal grid. Prove holding and backdrive before banking that saving. Recalculate pack, solar area, mass, trim and flooded freeboard together.
3. Obtain measured hot and shaded curves for the unquoted cuts. The [solar model](../../../../../models/science/solar.sysml) gives 4.60 V with one group bypassed and 3.85 V at 85% cell voltage, below the 4.2 V tracker floor at that step. A full string may still operate at reduced current. Resolve twelve fused and reverse-blocked inputs against [PD1 Rev D](../../../power/distribution/cad/README.md)'s eight. Test moving shade on a full-size deck mock-up at measured heading, trim and heel with pack-side logging before freezing mounts.

## Reproduction

Run `uv run --frozen python -m projects.vessel.assembly.candidates.compact.shade` from the repository root. The [paired replay](shade.py) records inputs, source hashes and runtime in `build/analysis/sc01-layout-shade.json`. OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`. Report SHA-256 `ab5ffd9e8aa01087b5cf0cd8cd5ce8e90247f0a04c362fad17c0e0b540249fcd`.

The 8 × 2 grid matches the [service calculation](../../analysis/endurance.py) hour by hour and clears 659 starts, including seven in winter. Refinement changes the baseline by one start and leaves both alternatives at 672. The [2022–24 weather proxy](../../analysis/solar.md) supplies 26,304 hours, equal time on headings ±60° from the wind and a ±35° wing setting relative to the boat. The upright rectangular wing and cylindrical shaft block direct light only. The replay omits hull motion, banks, spray, actual course and tracker transients. This is a sizing sensitivity. It grants no mission, structural or physical verification credit.
