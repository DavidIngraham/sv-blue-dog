# C1 bonded chassis · H1 hull

[Print geometry](C1.sc) · [Fit and removal study](C1-fit.sc) · [STEP solids](C1.step) · [System model](../../../../../models/science/chassis.sysml)

## Regenerate

After the normal model preparation run the following in a fresh output directory.

```sh
uv run python -m tools.boat_analysis.cli hull --grid --cad --chassis --ticks straight rough beat --output build/analysis/SC-01/closure/H1
uv run python -m projects.vessel.assembly.analysis.chassis build/analysis/SC-01/closure/H1
```

The second command uses the sailing replay dependencies to create a local Chassis.html in the run's parent. The first writes the inputs, C1 command files, native CAD, STEP, a view mesh, chassis.json with individual part dimensions, mass and centres, and a provenance manifest. Omit the tick argument and scenarios for geometry alone.

## Work from the same datum

Coordinates in SolidCraft are millimetres, x forward, y port and z up. Overlay the [H1 exterior](../H1/H1.sc) at the origin as a reference surface. It is a filled displacement body. Keep it out of the print set and mass total. The C1 fit model includes three colored reference bodies. Their material mass has no physical meaning.

* End, steering and bow barriers sit at x = −575, −380 and +275 mm. Bond the paired solid webs at the centreline. The lower floors at −155, +45 and +205 mm support the rail breaks. The two rails are centred at y = ±65 mm. The longest part is 223.8 mm. Print planning must still address orientation, bed margins, seam reinforcement and joint clearance.
* The bearing bridges and sleeves locate the rudder and mast axes. The bearing housings count against their drive kits. The two short stock bearers count against printed structure. The pump saddle has aligned mounting holes. The 4 mm diameter, 7 mm deep blind rail pilots are coupon dimensions only. Confirm insert geometry against the selected hardware.
* The pump bay is centred at x = −255, y = +105 mm. The shelf top is z = +35 mm. Reserve 120 × 60 × 65 mm plus the straight lift path through the deck. The 155 × 64 mm dry tray lifts from z −70 mm. [F1](../F1/README.md) has its own port-side extraction path. Use its combined fit assembly to check both. The actual hatch, latches, connectors, bends, hoses and pump hardware are still open. Keep the hull blank.
* Change offsets in the model, then regenerate. The native parameters support local changes to gauges, rails, bearings, shelf and envelopes. Beam scales transverse outline points. Station moves and changes to hull shape or inset require new section samples. The sampling allowance is axis-aligned. Final joints need a measured inward offset and bond land.

## Close the keel before fitting the lab

![Longitudinal section and backed seam](../../../../../docs/figures/c1-closure.png)

1. Fit the retained ballast into the toe with an independent load path. Prepare the inner skin and keep the assembly accessible from above. Check the real inward offset and bonding surfaces around the full perimeter, especially the fine forward end. The cap outline uses the waterline at the underside, a 3 mm transverse inset from the **outer** loft and a truncated tip. That inset includes the shell. It is not a prescribed glue thickness. Fit local lands or adjust the contour to avoid an unsupported bridge over a gap.
2. Print the three lids and two straps flat. Dry-fit on a flat jig at x = −99.59 and +52.81 mm joint centres. Each 30.6 × 3 mm underside strap gives 15 mm overlap per side. Maintain a 0.6 mm filled butt seam and 0.6 mm adhesive layer under the panels. Bond the straps across the width. Both printed thicknesses are 3 mm. Assemble before deck installation. No blind insert, drain or temporary fastener penetrates the lid.
3. Bond the assembly to the shell with the top at z = −171 mm. Fill the edges and strap ends, form a continuous radiused fillet and carry glass across both seams and at least 25 mm up the prepared inside walls. The top finish allocation is 1 mm. The 5 mm remaining to the original gross envelope must cover actual tolerances. F1 stays 5 mm above the top of the wall reinforcement. Keep the lab's separate sampling path above the cell and independently sealed. Do not use the cap as the ballast restraint or the lab floor.
4. Inspect the laminate, check for leakage after representative ballast loads and immersion, then install the removable lab. Verify again after a swap. No adhesion system, glass schedule, fillet radius or test pressure is qualified. Use representative printed PET-G and glass coupons to select these and weigh the finished joints.

The CAD solids describe the print stock and bond gaps. Adhesive and glass are specified here and in the [system model](../../../../../models/science/chassis.sysml). They are outside the STEP solids. The closure consumes 146.6 g of the print account. The inner glass and adhesive belong in the 250 g bonding allocation shared with the rest of C1. For the [passive stability analysis](../../analysis/C1.md), the cell must remain sealed all the way to this boundary.

## What the checks establish

The generator checks each sketch, the fit assembly for interference, native body count, printable bounds and STEP volumes. It perturbs bulkhead thickness by 10 percent and verifies the volume response. It checks tessellated vertices against numerical hull sections. This does not prove continuous clearance, adhesion or watertight joints. Use the native or STEP bodies for detail work. A mesh quality warning on the rudder bridge affects only the display export.

The mass book counts the printed structure and drive housings inside their allocated groups. The modelled PET-G geometry is incomplete. The remaining frame allowance must still cover the cradle, coamings, trunk and joint details. Before printing a complete set, verify the insert pads, loaded bridge fasteners, skin interfaces and passive buoyancy. See the [flood screen](../../../../../docs/structures-and-recovery.md#what-stays-bonded) and [water trials](../../../../../docs/validation-plan.md#what-happens-if-the-main-bay-floods).
