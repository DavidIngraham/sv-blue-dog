# R1 steering and debris trial

I would build the **swept blade with a covered stock** for the instrumented 960 mm article. The [SolidCraft assembly](R1.sc), [STEP export](R1.step) and [purchasing and process list](BOM.csv) describe one installation shared with the interchangeable wing. This choice removes a 64 mm exposed length of shaft and gives a loose stem a path toward the toe. It introduces two rubbing seals, a narrower rotating gap and a greater swept width. No shedding rate or safe operating speed is established.

## What can still catch?

The [Stellar surfski manual](https://www.stellarkayaks.com/uploads_stellar/StellarKayaksSurfskiManual.pdf#page=6) shows a close leading deflector. Epic sells a [deflector](https://epickayaks.com/products/weed-deflector) and a [raked rudder](https://epickayaks.com/products/weedless-rudder). These are mechanism precedents only. A ski has different draft, shaft exposure and steering loads. R1 keeps the original 110 mm chord, 200 mm span and 12 mm maximum thickness. Its root advances 29 mm ahead of the stock, then the leading edge retreats 19.8 mm over the first 110 mm down and another 34.2 mm over the last 90 mm.

| Paired geometry | Loose stem in horizontal flow | Remaining capture and control risk |
|---|---|---|
| Central stock, square plate | Vertical edge has no sliding component | Shaft wrap and root pocket. Compact sweep |
| Swept blade only | Ideal downward slide for friction below 0.18 then 0.38 at neutral helm | Exposed stock still traps a loop. Pressure center moves aft |
| R1 | Same edge with a fixed guide, sealed carrier and overlapping circular shields | Thin line can enter either 1.5 mm gap. The guide can collect a mat. Higher seal friction |

Those numbers divide the flow component down the edge by the normal component for a single straight stem. At 0.52 rad helm they fall to 0.156 and 0.324. At that helm and 10 degrees upward flow the upper component reverses. Wrapped line, root balls, reverse travel, the upstream keel wake, bank reeds, flexible mats and blade damage defeat this idealization. Keep the chart exclusion and retained-weed cases in force. Do not repeatedly drive a blocked actuator to clear it.

## Assembly and inspection

Coordinates below are millimetres in K1, x forward and z up. The stock axis is x = −520, y = 0. [The model](../../../../../../../models/science/hull.sysml) controls the installation dimensions. R1 includes only the lower bearing. The upper carrier, bearing, clamp, positive axial retention and drive belong to the [S1 helm cartridge](../../../../../actuation/servo/cad/README.md). The lower seal stack cannot retain the rudder axially.

1. Cut two 166 by 201 blanks from 6 mm birch. Mill the two ruled facets of each cheek from the supplied solid. Finish to 5.9 mm maximum per cheek including protection. Fixture the half-round pockets before closing. A 10.4 mm diameter blind socket 101 mm deep receives 100 mm of shaft in a 0.2 mm radial bed. The faces have only 0.8 mm wall at the thinnest bore section. Reject veneer breakout and dry seams. Prove the conditioned root and split resistance on full sockets.
2. Turn the 95 mm G10 gland and all coaxial seats in one setup. The dry relief is 20 mm in diameter from z = −70 to −7. Its 5 mm wall and 7 mm shoulder retain support behind the bearing. From the wet end bore 12 H7 to 25 mm deep and 20 H8 to 15 mm deep. Break entry edges to the supplier's lead-in drawing, clean chips and dry fit with a gauge mandrel. Bond the fixed shield at z = −99 to −96. Keep the 0.2 mm bedding concentric.
3. In the production hull use the single 32 mm penetration and the C1 datum. Bond the 30 mm carrier in the 1 mm radial annulus. Keep adhesive clear of the seats. Fill the guide-to-hull seam continuously after fitting, including the aft corner at the penetration. The sampled K1 bedding gap is 0.94 to 1.31 mm. External fairing, penetration fillets and their as-built mass remain fit-dependent. Radius exposed arrises within the envelope. Avoid a forward step, knot or hook.
4. From below press the [H370 bushing](https://www.igus.com/plastic-bearings/resources/iglide-material-h370) against the 12 mm shoulder at z = −77 with a stepped mandrel. Gauge the installed bore against the finished shaft in the wet state. Press the two SKF seals with their primary lips toward the wet side at z = −101 to −94 and −94 to −87. Support the cases and fill only the specified grease spaces. Confirm that the seal maker accepts the actual oscillation, lubricant, pressure, temperature, journal roughness and hardness. Neither an unground rod nor an unqualified coating can be assumed to meet [SKF counterface requirements](https://www.skf.com/se/products/industrial-seals/power-transmission-seals/radial-shaft-seals/technical-specification). The CAD rings are installation envelopes. Both seals share the same journal and contamination exposure.
5. Bond the shaft, rotor cup and blade in a common fixture. The 222 mm stock runs from z = −205 to +17. Keep the upper journal free of glue. Protect the lips during upward insertion. Fit the upper journal, align the neutral clamp with the blade, then set axial restraint on the dry side. Keep the thrust keeper and both clamps in place until supported. The 64 mm stationary and rotating discs have 1.5 mm nominal axial clearance. The 34 mm cup pilot clears the housing by 2 mm radially and 1.5 mm at its floor. Verify no contact with measured runout, wet swelling, debris and thrust in both directions at every helm. Disconnect and remove dry-side retention to withdraw the rotor downward for seal service.

Bodies R1-03, both R1-04 cheeks, R1-06, R1-10, R1-11 and R1-13 rotate together. The fixed R1-05 guide stays with the housing. The complete circular envelope covers the forward blade root by at least 2.39 mm through the helm range. A conservative swept box reaches x = −655.14 to −490.38 and y = ±73.08 versus ±33.33 originally. The blade clears the sampled outer K1 by over 55 mm. K1 tessellation at 0.20 and 0.08 mm chord tolerance changed the bare-shaft gap by 0.050 mm and minimum blade separation by 0.220 mm. These nominal checks exclude drive strain, dynamic bending, ice, beaching and retrieval tackle.

## Steering and strength

The [paired calculation](../../../../analysis/rudder_trade.py) keeps the [sailing force law](../../../../../../simulation/src/river/plant.rs), clipped lift, equal speed and equal weed on all arms. It separately integrates the signed lever at assumed pressure stations over the wet span. The installed simulator retains its earlier hinge model. R1 estimates below are a sensitivity study. They give no extra authority to VC1.

| Pressure and immersion at 12 degrees, clean | Original demand at 1.5 m/s | R1 at 1.5 m/s | R1 at 2 m/s |
|---|---:|---:|---:|
| 25% chord, all wet | 0.554 Nm | 0.414 Nm | 0.737 Nm |
| 35% chord, all wet | 0.333 Nm | 0.636 Nm | 1.131 Nm |
| 25% chord, lower half wet | 0.277 Nm | 0.339 Nm | 0.602 Nm |

At quarter chord the full-wet signed lever moves from +27.50 to −20.55 mm. A 25% reduction in magnitude comes with a reversal of hinge sense. The same-pressure yaw estimate changes from 9.74 to 10.71 Nm at 1.5 m/s. Full retained weed leaves only 40% modeled foil authority, adds 13.5 N of drag and up to 0.18 Nm motion resistance, reducing the R1 yaw estimate to 4.69 Nm. No release is assumed. A 0.05 Nm seal-drag sensitivity pushes the clean 2 m/s result above the 0.75 Nm governor. With the gross limiter and reflected gearbox drag, the 99.021∶1 helm has 0.556 Nm of net breakaway in this test. Keep the S1 current limits, thermal derating, stall protection and independent inhibit. Check the hinge sign, center of pressure, seal breakaway and turn radius on both tacks before changing control gains.

A simple mitigation is to remove any hinge feed-forward that assumes the old direction, preserve position feedback and screen both pressure stations before each move. The [torque screen](../../../../analysis/rudder_trade.py) uses the [S1 temperature roll-off](../../../../../actuation/servo/firmware/src/lib.rs), lower transmission efficiency and the extra 0.05 Nm sensitivity. At 1.5 m/s and 40 °C it rejects 12 degrees (−0.080 Nm) but leaves 0.196 Nm at 6 degrees in clean water. At 55 °C even 6 degrees is short by 0.042 Nm. At 60 °C demand is inhibited. A smaller angle is useful only if the reachable turn and return still clear the waterway. The [existing drive model](../../../../../../simulation/src/river/worm.rs) requires three counts of progress from a fixed anchor when its health monitor is fitted. A direction reversal cannot reset that timer. Preserve the latched no-progress or temperature trip, drop torque on lost permission, and require local clearance and fresh authorization. A hold request cannot force a stalled shaft back to center. The pressure screen is analytical and still needs measured inflow, wet seal torque and opposite-side proof before integration into motion commands.

The [structural screen](../../../../../../../models/science/hull.sysml) calls for conditioned resistance at 1.5 times yield demand, twice ductile ultimate demand and three times brittle demand. At 3 m/s, full helm, full immersion and quarter chord, a point load of 82.1 N at midspan calls for at least 156 MPa yield and 208 MPa ultimate in the solid stock. Moving the upper bearing to z = 0 shortens support spacing from 177 to 82 mm. The lower journal reaction increases from 139 to 205 N, requiring at least 6.16 MPa conditioned bearing resistance. A 193 GPa elastic shaft estimate gives 0.90 mm motion at the load and 0.057 mm at the wet lip. A doubled impact doubles those elastic estimates and requires at least 312 MPa conditioned yield. Prove runout and seal life before relying on the shortened support. This intentionally includes a load above drive capability. It omits impact, partial-span loading eccentricity, seal displacement, unsupported peel and cyclic damage. No material or life margin closes from this calculation.

The 16 modeled bodies total 411.40 g, of which 291.71 g rotate. The blade and socket adhesive account for 131.81 g. A dry-side relief removed 24.5 g without cutting the seat shoulders. The solid shaft weighs 139.49 g. A 6 or 8 mm bore would save 50.2 or 89.3 g but increases bending stress 15% or 69% before allowing for an end plug or clamp ovalization. Keep solid stock. R1 alone exceeds the early 320 g steering allowance by 91.40 g before drive hardware. Reconcile the complete assembly by component, avoiding a second charge for items already in the control.

## Drag and steering sensitivity

A [sectional flow calculation](../../../../analysis/rudder_flow.py) slices the actual solids. A two-dimensional laminar lattice Boltzmann solver uses nine velocities per cell, a 110 mm reference Reynolds number of 120, fixed inlet and side populations, an extrapolated exit and bounce-back walls. It averages momentum transfer over the final three of six chord transit times, with four adjacent windows. Blank masks gave zero force. The rectangular reference resolves 6 or 8 cells across its thickness.

| Cell width | Neutral blade drag change | Guarded carrier / bare stock drag | 12 degree blade lift change |
|---|---:|---:|---:|
| 2.0 mm | −8.3% | 2.30 | −22.5% |
| 1.5 mm | −9.6% | 2.11 | −14.7% |

Extending those two horizontal cuts uniformly over the blade and old shaft spans suggests roughly 8–10% more total drag at neutral. At 12 degrees even the order changes between grids. This omits both discs. Reynolds number, incident turbulence, free surface, hull interference and vegetation differ markedly on the river. Do not substitute these coefficients into the mission model. A separate projected-width screen applying assumed equal drag coefficients of 0.4 to 1.2 to the extra 0.00153 square metres gives 0.69 to 2.07 N at 1.5 m/s or 1.03 to 3.10 W of tow power. Electrical demand and sailing speed require a coupled measurement.

## How to decide

Run [V-SC-017](../../../../../../../models/science/requirements.sysml) with the control, sweep alone and full assembly on the same hull. Agree maximum retained wet mass, helm tracking error, recovery time, leakage, tow force and sample obstruction before trials. Randomize order within matched blocks of speed, heel, turn direction, seed location and vegetation class. Include a clean pass before and after each block, hard-over stops, an uphill encounter and interrupted reverse motion. Use contained synthetic line and representative permitted vegetation. Recover all test media. Record handed torque, current, angular travel, load-cell drag, synchronized video, retained debris and water ingress including aborted runs. Abort on unexpected contact, leakage or control loss. Maintain recovery control and independent isolation. Inspect for progressive lip and journal damage and repeat with damaged or missing guide. A common worn shaft or jam can defeat both seals. Keep ingress response, exclusion masks and retrieval independent.

From the repository root with pinned OpenSysML, SolidCraft CLI and a C++17 compiler on PATH, run the following. The first command rebuilds the single current pair of CAD files after checking constrained profiles, interference and STEP volumes. The remaining screens write only below `build/analysis/rudder`, including model and source digests, numerical inputs and the paired cases.

```sh
uv run python -m projects.vessel.assembly.analysis.rudder
uv run python -m projects.vessel.assembly.analysis.rudder_trade
uv run python -m projects.vessel.assembly.analysis.rudder_flow
uv run python -m pytest -q projects/vessel/assembly/tests/test_rudder.py
```
