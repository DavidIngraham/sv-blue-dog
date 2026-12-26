# M1-D | Full-width solid X sheets

[Explore the wing](Explore.html) · [CAD, openings and wire paths](design.json) · [Section comparison](comparison.json) · [Plate checks](slices.json) · [Roof checks](roofs.json)

Select **LTE sheet** or **N1 sheet** to see an individual slab with the surrounding structure hidden. The component joint views separate the two tile faces by 48 mm. Assembly shows installed positions. The isolated sheets are illustrations from the CAD before union. Print only the numbered tiles.

**Make the [A3fit](M1D-A3fit-solid.3mf) and [A4fit](M1D-A4fit-solid.3mf) sections first.** These 26 mm samples cover the full spar-side profile on either side of the N1 seam, including both skins and the crossing sheets. They use an estimated 46.67 g and 4 h 6 min together. Fit the A3 top to the A4 bed face. Check the real board, plug, loose dipole wires and spar with the joint open before bringing the faces together. Check for drooping at the openings, gaps at the X intersections, and cracks where each sheet meets the skin. If fit is good, bond and glass the trial seam and test for local indentation, bending and twist before ordering a full build.

## Structural comparison

The M1-C diagonals turned back at the electronics bays, leaving long strips of skin without support from the crossing sheets. M1-D carries both families through the N1 and auxiliary bays and across the A/B joint. The sheets terminate in the skin or sleeve. Their pattern registers across the tile faces, so load transfer there depends on bonding the internal edges as well as the perimeter. The complete printed skin receives the continuous glass/epoxy wrap.

Each family repeats every 50 mm in X. Sheets advance 50 mm over 76 mm of height in opposite directions and meet every 38 mm along Z. Nominal thickness is 0.84 mm across a horizontal slice, about 0.70 mm normal to the sheet. There are no lightening holes. Each intercepted sheet gets its own relief for the board and plug envelope or the wire path. Closed apertures have a pointed roof to limit overhang. The openings include assembly clearance, with 0.45 mm around board volumes and 0.6 mm beyond nominal cable radius before projection. Inspect the targets and outlines for each individual sheet in design.json.

| PETG geometry | M1-C | M1-D |
|---|---:|---:|
| Largest sampled nominal chord gap | 131.3 mm | 49.8 mm |
| Minimum second moment about centroidal X | 539,629 mm⁴ | 583,803 mm⁴ |
| Mean second moment about centroidal X | 577,832 mm⁴ | 686,110 mm⁴ |
| Nominal solid mass | 1,076 g | 1,447 g |
| Slicer estimate | 959 g | 1,299 g |

I sampled 967 horizontal sections of the exported solids at 1 mm spacing. The gap uses rib centerlines, sleeve ties and tile edges, so it describes nominal spacing and excludes local relief effects. The second moment integrates the actual section including the reliefs. It measures how far the PETG lies from the bending axis. The minimum rises 8.2% and the mean 18.7% for 34.5% more PETG volume. These are geometric indicators. They assume ideal joints and exclude the glass, spar and print anisotropy. The added mass is aloft. Check actual weight, righting margin and recovery before adopting this variant. No load capacity, torsional stiffness or safety factor has been established.

## P1S plates

Use Bambu Studio and open the 3MFs as projects. Keep the P1S standard 0.4 mm nozzle, Generic PETG, textured PEI, 0.2 mm layers, Arachne, six wall loops where space permits, 0% sparse infill, normal layers, 5 mm outer brim and supports off. The six-loop limit fills the thicker seats. The broad skin still prints as one nominal 0.4 mm line. The interior cells are hollow. Check Preview at each seat, the X intersections, both first layers and the first few millimetres of a diagonal.

Print each numbered plate once, in the supplied orientation. Keep the two fit samples separate. Each tile is one connected PETG solid. Some mesh viewers count sealed internal voids as extra shells. Preserve them. Root and tip closures start on the bed. A6 and B7 are mirrored for printing. Turn those two over about the design Y axis to put the closed faces at the tip.

| Job | Height | Slicer mass | Estimated time |
|---|---:|---:|---:|
| [A1](M1D-A1-solid.3mf) | 198.8 mm | 159.02 g | 13h 49m 37s |
| [A2](M1D-A2-solid.3mf) | 198.8 mm | 154.47 g | 13h 37m 37s |
| [A3](M1D-A3-solid.3mf) | 68.0 mm | 57.21 g | 5h 3m 53s |
| [A4](M1D-A4-solid.3mf) | 167.2 mm | 132.83 g | 11h 44m 28s |
| [A5](M1D-A5-solid.3mf) | 167.2 mm | 130.21 g | 11h 30m 21s |
| [A6](M1D-A6-solid.3mf) | 167.4 mm | 135.65 g | 11h 29m 43s |
| [B1](M1D-B1-solid.3mf) | 171.8 mm | 95.48 g | 7h 53m 22s |
| [B2](M1D-B2-solid.3mf) | 116.0 mm | 65.28 g | 5h 34m 11s |
| [B3](M1D-B3-solid.3mf) | 167.4 mm | 87.15 g | 7h 19m 41s |
| [B4](M1D-B4-solid.3mf) | 167.2 mm | 85.37 g | 7h 9m 26s |
| [B5](M1D-B5-solid.3mf) | 167.4 mm | 89.38 g | 7h 32m 14s |
| [B6](M1D-B6-solid.3mf) | 120.0 mm | 68.55 g | 5h 48m 42s |
| [B7](M1D-B7-solid.3mf) | 57.6 mm | 38.17 g | 3h 5m 26s |

The 13 installed parts total 1,298.77 g and about 111 h 39 min in Bambu Studio. Have two spools available for the wing and tests. The solid CAD estimate uses 1.27 g/cm³. Neither estimate includes the spar, wiring, boards, adhesive or wet layup.

## Joints and assembly

The profile comes from M1, NR-01 trial 105. A and B meet at X = 227 mm. Their transverse joints are staggered. Distances below run from the underside of the PETG root before glass. In the viewer, the component views separate the two sections by 48 mm for visibility. Assembly shows their installed positions.

| Joint | Distance | Placement |
|---|---:|---|
| A2–A3 | 397.6 mm | Lay the N1 cable into the open A2 notches before bringing A3 down. |
| A3–A4 | 465.6 mm | N1, 24 × 40 mm, connector down |
| B1–B2 | 171.8 mm | LTE board, 65 × 32 mm |
| B2–B3 | 287.8 mm | LTE flex, 65 × 18 mm |
| B5–B6 | 789.8 mm | GNSS board, 32 × 32 mm |
| B6–B7 | 909.8 mm | GNSS patch, 34 × 32 mm |

1. Dry-stack each column separately. Use the nominal 22 mm spar through the 22.6 mm A sleeve to align A. Check stack length, the 227 mm chord joint and cumulative twist before bonding. The 967.4 mm print stack leaves allowance for the end layup. Measure bond-line growth.
2. Route the N1 dipole arms through their individual sheet openings with pull lines. Feed the harness tail down through A3 and mate it to the board while accessible. Seat the N1 edges in A3, guide the upper arm into A4 and close the joint axially. Feed the harness toward the root beside the spar through A2 and A1. Lay the crossing in the individual A2 edge notches. Close A2–A3 with the lower arm threaded through the sheets. Check for pinching and cable bend radius. The simplified centerline has sharp bends and requires a physical routing trial.
3. Pre-thread the B loom and coax through the central bay. Seat the LTE board in B1, close B2 over its edges, then seat the flex in B2 and close B3. Continue through B4 and B5. Seat the GNSS board, close B6, seat the patch and close B7. Leave the cable ends accessible during the dry fit. Thread pull lines through each successive opening before joining tiles. Fit loose conductors first and terminate the far end afterward. Do not pull terminated plugs through cable-sized apertures. Plug passage, strain relief and service slack still need checking.
4. Check electrical continuity, antenna placement, connector access and retention before bonding. Fully finish and seal the seams, then glass the complete substrate. Seal the three root penetrations around the spar and harnesses. The electronics become inaccessible once the joints are permanently bonded and glassed.

The opposing edge channels allow 0.30 mm nominal side and face clearance, with about 0.78 mm of edge overlap. Stops limit movement along the span. The seats capture the edges with clearance, so check for rattle and fretting. LTE, GNSS, flex and patch are assumed envelopes. Confirm dimensions, component-free margins and flex support on real hardware before printing those tiles. The flex especially may need backing or adhesive. No extra access holes, lightening holes or separate retainers are included.


## Verification limits

The five component envelopes were swept into their mating sections with 0.13 mm extra clearance. Faceted envelopes checked the installed cable paths against the printed material. The N1 model assumes a 1 mm clear edge margin. The other electronics are provisional. The check does not simulate bending the wires, pulling the leads through several closed cells, or soldered joints passing through apertures. Prove those operations in the dry fit.

All 15 STLs reopened as closed volumes. Bambu Studio 02.05.00.66 re-sliced every project. The maximum footprint including brim is 237 × 106 mm and the tallest is 198.8 mm. No support, bridge or floating vertical shell paths were reported. The CLI logged nozzle volume and wall direction messages. Check the standard 0.4 mm nozzle and inspect the intersections in Preview. No machine code is supplied.

Across 679 sampled layers the checked CAD positions were within 0.24 mm of a positive extrusion path. Around aperture closures and former problem heights the largest sampled distance from an extrusion centerline to the previous layer was 0.334 mm. That measures path proximity only. Adhesion, local bead overlap and sealing need physical tests.

## Reproduction

Use the existing M1 and M1-C inputs. From the repository root run the generation command below. Then use the two Bambu Studio argument sets from build/analysis/mast/crossing, replacing A3 with each plate ID.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_cross
--load-settings machine.json;solid.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1D-A3-solid.3mf A3.stl
--slice 0 --export-3mf proof-A3.3mf M1D-A3-solid.3mf
~~~

Run projects.vessel.rig.mast.analysis.mast_cross_check in the same Python environment for the plates. Run it again with --geometry and --roof separately for the section and roof summaries. The geometry comparison also requires the generated M1-C solids. For the viewer call main from projects.vessel.rig.mast.analysis.mast_capture_view with the B and D directories from projects.vessel.rig.mast.analysis.mast_cross.
