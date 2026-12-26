# Blue Dog • Saddle and rudder sketch estimates

SC-01-PV2-960 with K1, S1 and R1. The perspective drawings explore form. Use the dimensioned sections for the proposed interfaces. No part or manufacturing configuration has been released.

[Four-cell cutaway](sc01-saddle-cutaway.png) · [Saddle sections](sc01-saddle-cells.svg) · [Rudder exterior](sc01-rudder-perspective.png) · [Steering sections](sc01-rudder-study.svg)

## Can four cells replace the inserts?

I would retain the existing foam as the comparison article until the new saddle has been weighed, loaded, leak-tested and flooded. The volume check uses five adjacent boxes per side. They are proposed limits for a sketch, with no hull clipping, manufacturing offsets or clearance checks. Dimensions are in vessel millimetres, x forward, y port and z up. Mirror the y limits for starboard.

| Region on each side | x | Distance from centreline | z | Gross L |
|---|---:|---:|---:|---:|
| Aft shoulder | −185 to −50 | 44 to 144 | −18 to 104 | 1.647 |
| Aft neck | −50 to −20 | 44 to 70 | −18 to 100 | 0.092 |
| Forward inner wall | −20 to 144 | 50 to 70 | −30 to 100 | 0.426 |
| Below battery | −20 to 144 | 70 to 132 | −30 to −10 | 0.203 |
| Forward end | 144 to 210 | 50 to 124 | −24 to 100 | 0.606 |

The sum before rounding is 5.948832 L. At a hypothetical uniform 84.05% use of those boxes, each aft cell excludes about 1.46 L and each forward cell 1.04 L. Losing one aft cell leaves about 3.54 L. Losing one forward cell leaves 3.96 L. Both estimates conservatively discard the flooded cell completely. Count only the immersed, water-excluding volume once, then account for the complete installed mass and centre of gravity. Internal air, outside displacement and existing foam cannot be added together in the same space.

The old four foam shapes occupy 3.247 L farther aft. Removing them moves support forward. Even with equal litres the stern could sink lower. The difference between 3.54 and 3.247 L is only about 0.29 kg of freshwater displacement at full immersion. An extra 0.10 m² of 2 mm PETG alone weighs 0.254 kg at the model's 1,270 kg/m³. Weigh the new structure against the replaced structure and foam, including caps, ports, bonds and laminate.

## Build sequence to evaluate

1. Split the former at x −20 and along the centreline. Each half-width fore shell spans 230 mm in x and each aft shell 165 mm before flanges. The 250 mm print limit still needs a check with laps, supports, brim and orientation. Use four shells plus four closures for access to the internal walls. Turn the air cells away from bearing lands and bolt holes.
2. Inspect the shells open. Keep sparse infill local to unsupported surfaces. Fit one independently sealed test port per cell, accessible after integration. Close each shell on a continuous rebated land and verify isolation before bonding the dry steps between shells.
3. Fixture both mast journals and both root keys. Carry continuous glass around the mast collar, across the split, around the lab opening to both keel roots and out onto the hull sides. Leave no bare butt joint carrying mast loads. Keep the lab liner, drive and K1 blade individually removable. Test PETG, adhesive, glass and the proposed Smooth-On finish together on wet, flexed coupons. Keep finish off precision seats and prepared bond faces.
4. Leave open water paths along the outside of the cells to the low point under the trunk. Provide a cleanout from the pump bay alongside the trunk. The sealed lab floor blocks direct access from above. Prove that the strainer can be lifted clear. The dashed line in plan is a possible suction route below the equipment. Keep it outside the air cells, clear of the leak strip and around the aft key. Preserve the 120 × 60 × 65 pump reserve, with no live branch or discharge hole.
5. Load both bearing planes in both directions and obliquely with keel reactions. Measure alignment, pressure integrity and permanent movement after wet cycling and impact. Repeat the unpowered main-bay flood trial with each cell failed in turn, a common joint failure, retained wing water and inversion. Measure stern freeboard, list and retrieval access. If stern support is short, retain independent aft foam.

## Earlier comparison only • projecting guide

The [current stern sketch](stern.md) replaces the projecting guide and shield below with a recessed rotating disk and revised hull lines. The earlier steering dimensions and print count apply only to this comparison.

Contour the fixed fairing around the existing Ø30 gland and retain the Ø32 hull opening. At z −76 the proposed section extends 70 mm aft and 50 mm forward of the shaft, with 36 mm maximum width. Its extra width and wetted area could offset any drag reduction. Keep the widest Ø64 section local to the shield. Blend the nose to the hull with no lip or forward fastener. Keep the taper above the blade throughout rotation. The isolated section in the perspective is illustrative.

The Ø64 circular guard extends 32 − √(29² + 6²) = 2.39 mm beyond the conservative forward blade corner. That margin is independent of angle for a concentric rigid assembly. It does not represent a running gap. Check the separate 1.5 mm axial gaps and 2 mm radial pilot clearance with load, runout, swelling and thrust reversal. Preserve both seals, positive shaft retention, independent sensing, stops and downward removal. Check the raised board shelf with both M4 screws, an 8 mm driver envelope and the 18 mm turning head. The 16 to 3 count covers printed PA12 bodies in the dry S1 helm only. The new fixed fairing is a separate fabrication.

Compare the current R1 and this fairing on the same blade first. Hold the drive and current limits fixed. Record clean tow force, side load, angle error, current, hinge torque, line wrap, retained mass and leakage at neutral and both locks, with heel, rising flow, turns and reverse. Inspect both seal lips. A cleaner wake cannot establish steering torque margin. Preserve stall shutdown and local clearance before restart.

## Basis

[Installed layout and flood cases](../reference/cad/README.md) · [K1 interfaces](../../cad/K1/README.md) · [R1 geometry and limits](../reference/cad/Rudder/README.md) · [S1 service sequence](../../../actuation/servo/cad/README.md) · [SC-017, 018, 019 and 028](../../../../../models/science/requirements.sysml)

The two SVG metadata blocks retain the native model hash, runtime revision, source fingerprints and dimensions used in the sketches. The layout uses the recorded SC-01 assembly envelopes. No new CAD, structural solver, flow solver or flood equilibrium was run.
