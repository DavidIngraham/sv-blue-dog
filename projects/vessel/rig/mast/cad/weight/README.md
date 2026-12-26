# How much rib material can the glassed wing spare?

**15 December 2026 · NR-01 reversible crescent, trial 105 · design sensitivity**

I would build the [M1-L joint samples](../light/README.md) alongside [M1-D](../crossing/README.md) before committing to a whole wing. [Inspect the solid sheets](../light/Explore.html). M1-L keeps the crossing pattern and all board seats. The 13 P1S projects need an estimated 966 g and 83 h 22 min, saving 333 g and about 28 h. This excludes the two samples. Neither design has physical strength or recovery evidence.

## What carries the load?

The 0.968 m span has a complete 0.4 mm PETG skin under a continuous 200 g/m² glass wrap. At equal resin and cloth mass the modeled laminate is 0.248 mm thick. The section model offsets the wing outline by the laminate thickness and uses its weakest bending direction. A 100 N tip load gives 96.8 N·m at the root and governs over the distributed aerodynamic case (12.68 N before load factors at 8 m/s).

| Construction | Glass composite | Stress / allowance | Tip travel / limit |
|---|---:|---:|---:|
| Nominal | 0.248 mm | 25.1 / 50 MPa | 15.09 / 19.36 mm |
| Adverse construction | 0.282 mm | 22.1 / 35 MPa | 18.99 / 19.36 mm |

The adverse construction adds resin and applies a 0.70 material factor. The thicker layer reduces calculated stress while reduced stiffness leaves only 0.37 mm of travel margin. The model gives neither spar nor printed plastic any bending credit. This is a global beam calculation assuming an intact shell. It cannot distinguish local rib strength, face wrinkling, glass debonding, load introduction at the root or transfer through tile seams. The adverse row is a separate structural case. The hydrostatics below use nominal construction throughout.

## Rib choices

Each cell gives **printed CAD mass in grams / minimum PETG section moment in thousands of mm⁴**. I evaluated 967 horizontal cuts per design, with bonded interfaces assumed, and kept the same wire paths, component envelopes, complete skin, sleeve and diagonal slope. Width is measured across a horizontal layer. Pitch is the chordwise repeat of one diagonal family.

| Pitch | 0.44 mm | 0.60 mm | 0.84 mm |
|---|---:|---:|---:|
| 44.44 mm | 1149 / 507 | 1304 / 535 | 1537 / 577 |
| 50.00 mm | **1101 / 521** | 1240 / 546 | 1447 / 584 |
| 57.14 mm | 1054 / 479 | 1175 / 500 | 1356 / 532 |
| 66.67 mm | 1006 / 496 | 1110 / 515 | 1266 / 544 |

I kept the M1-D support spacing as a design preference. At 50 mm the lightest sheets save 24% of CAD mass and lose 11% of the minimum section moment. Opening up to 66.67 mm saves another 95 g while increasing the repeat distance by a third. The minimum depends on where sheets meet the spar and openings. The section moment measures the distribution of plastic and does not predict strength.

**Local weakness is the deciding uncertainty.** Normal sheet thickness falls from 0.70 to 0.37 mm. For a rectangular strip of the same breadth, the geometric moment for bending out of its own plane scales with thickness cubed. The thinner strip retains only 14% by that measure, even though the whole section retains 89%. Crossing sheets and skin bonds constrain the strip, so neither percentage is an allowable load. If the thin sheets fold or separate, the 0.60 mm option retains about 36% of the strip moment and saves 207 g in CAD. It needs its own slicer check.

## What happens after a knockdown?

I replaced the original 541 g PETG allowance and its first moments with each assembled print and rotated it with the mast. The model retains 546 g for laminate, seam and finish and the existing equipment allocation. Wing mass below excludes separately budgeted equipment. I held the sealed displacement surfaces fixed, rebalanced sinkage and pitch, and took the smallest restoring roll moment across both heel signs and four locked wing positions (0°, 90°, 180°, 270°). Positive moments act toward upright. Heights are relative to the hull datum. Resolution 8 is the common comparison.

| Case | Wing kg | Boat kg | CG height mm | 30° N·m | 90° N·m | 150° N·m | 175° N·m |
|---|---:|---:|---:|---:|---:|---:|---:|
| Trial 105 | 1.087 | 20.366 | -37.6 | 12.83 | 14.99 | 46.48 | 6.46 |
| M1-D CAD | 1.993 | 21.272 | -12.3 | 10.35 | 12.95 | 43.66 | 6.05 |
| M1-L CAD | 1.647 | 20.927 | -21.6 | 11.30 | 13.70 | 44.72 | 6.19 |
| 66.67 mm thin CAD | 1.552 | 20.831 | -24.3 | 11.57 | 13.91 | 45.01 | 6.23 |
| M1-L CAD + spar | 1.848 | 21.128 | -16.2 | 10.78 | 13.27 | 44.08 | 6.08 |
| M1-D slicer | 1.845 | 21.124 | -16.2 | 10.76 | 13.27 | 44.11 | 6.11 |
| M1-L slicer | 1.512 | 20.791 | -25.4 | 11.68 | 14.00 | 45.13 | 6.25 |

CAD rows use solid volumes at 1.27 g/cm³. Slicer rows assign the filament estimate to each tile centroid, including plate waste in that proxy. Neither is a measured installed weight. The spar row adds 201 g at midspan using the modeled tube volume at solid glass density as a heavy sensitivity. No separate spar is added in the other rows. Weigh the tube and fittings, radios, cables, glue, cured glass and finish, and reconcile them against the existing allocations before treating this as a build mass.

The 50 mm thin version recovers about 38% of the lost 30° moment relative to trial 105. All 24 standard poses per design restore roll, as do the eight extra 175° probes. The pitch equilibria found at 30° and 90° are stable. Those found at 150° and 175° are unstable. The pitch search can miss other branches. These results leave exact inversion, flooding, waves and the time history after release unresolved.

At −90° heel with 180° trim, the weakest beam-on pose on both full meshes, M1-D gives 12.95, 12.08 and 11.86 N·m at resolutions 8, 16 and 32. M1-L gives 13.70, 12.84 and 12.63 N·m. The gain stays near 0.76 N·m even as absolute values shift. Only this pose was repeated at resolution 32. No mesh error bound is established.

## What I would test next

1. Weigh both versions of the A3/A4 pair after removing brims and again after bonding and curing the same glass wrap. Check the X intersections, spar fit and rib bonds around the N1 slot. Compare indentation and residual deformation at equal load over a cell and at a crossing.
2. If the thin version survives that comparison, test the wet, jointed full span with its actual root attachment. Record tip displacement against load, local wrinkles, joint opening and residual set after unloading. The short sample cannot demonstrate the full 100 N case.
3. Measure installed mass and balance, repeat the hydrostatics, then observe roll and pitch during controlled releases on both sides with power off and the wing locked. Check for leakage and any secondary resting attitude.

## Reproduction

[CAD sweep](sweep.json) · [Shell margins, recovery poses and source fingerprints](recovery.json) · [Plate checks](../light/slices.json)

Use the pinned OpenSysML preparation and trial 105 input snapshot. Generate the M1-C and M1-D tiles first, then run the sweep below. Follow the [M1-L build instructions](../light/README.md) to generate and check the candidate before running the second command. The comparison leaves the sailing design and its retained evidence unchanged.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_weight
uv run python -m projects.vessel.sensors.ais.analysis.mast_righting
~~~
