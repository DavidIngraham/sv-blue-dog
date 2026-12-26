# M1-L | Light solid X sheets, test articles

[Explore the wing](Explore.html) · [CAD, openings and wire paths](design.json) · [Weight, glass bending and recovery](../weight/README.md) · [Plate checks](slices.json) · [Roof checks](roofs.json)

Select **LTE sheet** or **N1 sheet** to see an individual slab with the surrounding structure hidden. The component joint views separate the two tile faces by 48 mm. Assembly shows installed positions. The isolated sheets are illustrations from the CAD before union. Print only the numbered tiles.

**Make the [A3fit](M1L-A3fit-solid.3mf) and [A4fit](M1L-A4fit-solid.3mf) sections first.** These 26 mm samples cover the full spar-side profile on either side of the N1 seam, including both skins and the crossing sheets. They use an estimated 36.95 g and 3 h 19 min together. Fit the A3 top to the A4 bed face. Check the real board, plug, loose dipole wires and spar with the joint open before bringing the faces together. Check for drooping at the openings, gaps at the X intersections, and cracks where each sheet meets the skin. If fit is good, bond and glass the trial seam and test for local indentation, bending and twist before ordering a full build.

## Construction

The M1-C diagonals turned back at the electronics bays, leaving long strips of skin without support from the crossing sheets. M1-L carries both families through the N1 and auxiliary bays and across the A/B joint. The sheets terminate in the skin or sleeve. Their pattern registers across the tile faces, so load transfer there depends on bonding the internal edges as well as the perimeter. The complete printed skin receives the continuous glass/epoxy wrap.

Each family repeats every 50 mm in X. Sheets advance 50 mm over 76 mm of height in opposite directions and meet every 38 mm along Z. Nominal thickness is 0.44 mm across a horizontal slice, about 0.37 mm normal to the sheet. There are no lightening holes. Each intercepted sheet gets its own relief for the board and plug envelope or the wire path. Closed apertures have a pointed roof to limit overhang. The openings include assembly clearance, with 0.45 mm around board volumes and 0.6 mm beyond nominal cable radius before projection. Inspect the targets and outlines for each individual sheet in design.json.

I kept the 50 mm spacing and reduced each diagonal to one nominal line. Compare a bonded pair with the [thicker version](../crossing/README.md) under identical loads. A clean slice cannot establish local strength.

## P1S plates

Use Bambu Studio and open the 3MFs as projects. Keep the P1S standard 0.4 mm nozzle, Generic PETG, textured PEI, 0.2 mm layers, Arachne, six wall loops where space permits, 0% sparse infill, normal layers, 5 mm outer brim and supports off. The six-loop limit fills the thicker seats. The broad skin still prints as one nominal 0.4 mm line. The interior cells are hollow. Check Preview at each seat, the X intersections, both first layers and the first few millimetres of a diagonal.

Print each numbered plate once, in the supplied orientation. Keep the two fit samples separate. Each tile is one connected PETG solid. Some mesh viewers count sealed internal voids as extra shells. Preserve them. Root and tip closures start on the bed. A6 and B7 are mirrored for printing. Turn those two over about the design Y axis to put the closed faces at the tip.

| Job | Height | Slicer mass | Estimated time |
|---|---:|---:|---:|
| [A1](M1L-A1-solid.3mf) | 198.8 mm | 121.27 g | 10h 30m 39s |
| [A2](M1L-A2-solid.3mf) | 198.8 mm | 116.59 g | 10h 21m 8s |
| [A3](M1L-A3-solid.3mf) | 68.0 mm | 44.27 g | 3h 58m 41s |
| [A4](M1L-A4-solid.3mf) | 167.2 mm | 100.85 g | 8h 58m 53s |
| [A5](M1L-A5-solid.3mf) | 167.2 mm | 98.29 g | 8h 42m 15s |
| [A6](M1L-A6-solid.3mf) | 167.4 mm | 103.52 g | 8h 52m 41s |
| [B1](M1L-B1-solid.3mf) | 171.8 mm | 69.34 g | 5h 43m 9s |
| [B2](M1L-B2-solid.3mf) | 116.0 mm | 47.52 g | 4h 4m 27s |
| [B3](M1L-B3-solid.3mf) | 167.4 mm | 61.45 g | 5h 10m 51s |
| [B4](M1L-B4-solid.3mf) | 167.2 mm | 59.75 g | 5h 0m 50s |
| [B5](M1L-B5-solid.3mf) | 167.4 mm | 63.78 g | 5h 24m 23s |
| [B6](M1L-B6-solid.3mf) | 120.0 mm | 50.06 g | 4h 15m 34s |
| [B7](M1L-B7-solid.3mf) | 57.6 mm | 29.41 g | 2h 17m 59s |

The 13 installed parts total 966.10 g and about 83 h 22 min in Bambu Studio. Have two spools available for the wing and tests. The solid CAD estimate uses 1.27 g/cm³. Neither estimate includes the spar, wiring, boards, adhesive or wet layup.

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

Across 679 sampled layers the checked CAD positions were within 0.24 mm of a positive extrusion path. Around aperture closures and former problem heights the largest sampled distance from an extrusion centerline to the previous layer was 0.344 mm (B6 layer 12). That measures path proximity only. Adhesion, local bead overlap and sealing need physical tests.

## Reproduction

Run the [sweep](../weight/README.md) first. From the repository root run the generation command below. Then use the two Bambu Studio argument sets from build/analysis/mast/light, replacing A3 with each plate ID.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_weight --candidate
--load-settings machine.json;solid.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1L-A3-solid.3mf A3.stl
--slice 0 --export-3mf proof-A3.3mf M1L-A3-solid.3mf
~~~

Run projects.vessel.rig.mast.analysis.mast_cross_check with --light and then --light --roof in the same environment. For the viewer call main from projects.vessel.rig.mast.analysis.mast_capture_view with Path objects for build/analysis/mast/light and projects/vessel/rig/mast/cad/light.
