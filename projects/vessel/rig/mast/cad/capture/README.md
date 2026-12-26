# M1-C | Solid X sheets and captured electronics

[Open the 3D viewer](Explore.html) · [Dimensions, paths and fingerprints](design.json) · [Sliced plate checks](slices.json)

Start with the [A3 seat](M1C-A3fit-solid.3mf) and [A4 seat](M1C-A4fit-solid.3mf). These are 26 mm crops from the actual N1 joint. The two jobs together use an estimated **6.58 g and 56 minutes**. Mark the mating faces before removing the brims. A3fit opens at the top of its print. A4fit opens at the bed. Face the components toward negative Y and the JST toward the root. Slide the board into A3fit and bring A4fit down over it. Check that the seam closes without forcing the board, that the lips touch only the edge margins, and that the plug and antenna leads clear the plastic. Check fit with a blank 24 × 40 × 1.6 mm gauge first if available.

## What to print

Use Bambu Studio and open the 3MFs as projects. Keep the P1S standard 0.4 mm nozzle, Generic PETG, textured PEI, 0.2 mm layers, Arachne, six wall loops where space permits, 0% sparse infill, normal layers, 5 mm outer brim and supports off. The six-loop limit fills the thicker seats. The broad skin still prints as one nominal 0.4 mm line. The interior cells are hollow. Check Preview at each seat, the X intersections, both first layers and the first few millimetres of a diagonal.

Print each numbered plate once, in the supplied orientation. Keep the two fit samples separate. Each tile is one connected PETG solid. Some mesh viewers count sealed internal voids as extra shells. Preserve them. Root and tip closures start on the bed. A6 and B7 are mirrored for printing. Turn those two over about the design Y axis to put the closed faces at the tip.

| Job | Height | Slicer mass | Estimated time |
|---|---:|---:|---:|
| [A1](M1C-A1-solid.3mf) | 198.8 mm | 116.51 g | 10h 12m 54s |
| [A2](M1C-A2-solid.3mf) | 198.8 mm | 111.70 g | 10h 0m 42s |
| [A3](M1C-A3-solid.3mf) | 68.0 mm | 42.65 g | 3h 49m 50s |
| [A4](M1C-A4-solid.3mf) | 167.2 mm | 96.65 g | 8h 38m 20s |
| [A5](M1C-A5-solid.3mf) | 167.2 mm | 94.15 g | 8h 23m 22s |
| [A6](M1C-A6-solid.3mf) | 167.4 mm | 99.18 g | 8h 30m 40s |
| [B1](M1C-B1-solid.3mf) | 171.8 mm | 72.56 g | 6h 2m 6s |
| [B2](M1C-B2-solid.3mf) | 116.0 mm | 49.63 g | 4h 17m 59s |
| [B3](M1C-B3-solid.3mf) | 167.4 mm | 64.41 g | 5h 33m 16s |
| [B4](M1C-B4-solid.3mf) | 167.2 mm | 62.71 g | 5h 21m 32s |
| [B5](M1C-B5-solid.3mf) | 167.4 mm | 66.83 g | 5h 44m 25s |
| [B6](M1C-B6-solid.3mf) | 120.0 mm | 52.09 g | 4h 27m 11s |
| [B7](M1C-B7-solid.3mf) | 57.6 mm | 30.42 g | 2h 27m 42s |

The wing totals 959.49 g and about 83 h 30 min before the two samples. The solid CAD volume gives 1,076 g at 1.27 g/cm³. Keep extra material available and weigh the early prints. Glass, resin, adhesives, spar and equipment are additional.

## Joints and assembly

The profile comes from M1, NR-01 trial 105. A and B meet at X = 227 mm. Their transverse joints are staggered. Distances below run from the underside of the PETG root before glass. In the viewer, the component views separate the two sections by 48 mm for visibility. Assembly shows their installed positions.

| Joint | Distance | Placement |
|---|---:|---|
| A2–A3 | 397.6 mm | Lay the N1 cable into the two open A2 notches before bringing A3 down. |
| A3–A4 | 465.6 mm | N1, 24 × 40 mm, connector down |
| B1–B2 | 171.8 mm | LTE board, 65 × 32 mm |
| B2–B3 | 287.8 mm | LTE flex, 65 × 18 mm |
| B5–B6 | 789.8 mm | GNSS board, 32 × 32 mm |
| B6–B7 | 909.8 mm | GNSS patch, 34 × 32 mm |

1. Dry-stack each column separately. Use the nominal 22 mm spar through the 22.6 mm A sleeve to align A. Check stack length, the 227 mm chord joint and cumulative twist before bonding. The 967.4 mm print stack leaves allowance for the end layup. Measure bond-line growth.
2. Route the N1 dipole arms through the open equipment bay. Feed the harness tail down through A3 and mate it to the board while accessible. Seat the N1 edges in A3, guide the upper arm into A4 and close the joint axially. Feed the harness toward the root beside the spar through A2 and A1. Lay the crossing in the two 4.7 mm wide, 5.4 mm deep A2 notches. Close A2–A3 with the lower arm in its own bay. Check for pinching and cable bend radius. The simplified centerline has sharp bends and requires a physical routing trial.
3. Pre-thread the B loom and coax through the central bay. Seat the LTE board in B1, close B2 over its edges, then seat the flex in B2 and close B3. Continue through B4 and B5. Seat the GNSS board, close B6, seat the patch and close B7. Leave the cable ends accessible during the dry fit. The long channels provide a path for loose leads. Plug passage, strain relief and service slack still need checking.
4. Check electrical continuity, antenna placement, connector access and retention before bonding. Fully finish and seal the seams, then glass the complete substrate. Seal the three root penetrations around the spar and harnesses. The electronics become inaccessible once the joints are permanently bonded and glassed.

The opposing edge channels allow 0.30 mm nominal side and face clearance, with about 0.78 mm of edge overlap. Stops limit movement along the span. The seats capture the edges with clearance, so check for rattle and fretting. LTE, GNSS, flex and patch are assumed envelopes. Confirm dimensions, component-free margins and flex support on real hardware before printing those tiles. The flex especially may need backing or adhesive. No extra access holes, lightening holes or separate retainers are included.

## Evidence and limits

Pairs of solid sheets sweep in opposite directions through the available bays, intersect through their depth and reverse at the edges. The X pitch is adapted to the current wing, spar and board sizes. The sheets are 0.84 mm across X in a horizontal slice. Normal thickness decreases with slope. Maximum sideways travel is 0.132 mm per 0.2 mm layer on the sheets and about 0.15 mm on the seat ramps. The only sheet cuts are the N1 cable notches. The other routes occupy spaces between sheets. The primary spar and outer glass remain separate.

The CAD checks swept each modeled component envelope axially into both mating seats with 0.13 mm extra clearance, and checked the installed cable paths against the printed solids using faceted swept envelopes. The N1 check assumes a 1 mm component-free strip at the long edges. These checks exclude cable-to-cable interactions, installation with connectors in motion, board tolerances and material distortion. No structural load, sealing or RF performance is qualified by this trial.

Bambu Studio 02.05.00.66 re-sliced all 15 projects. The largest job fits 237 × 106 × 199 mm including brim. No support, bridge or floating vertical shell features appeared. At 674 sampled layers, checked positions on the skin, sheets and seats were within 0.24 mm of a positive extrusion path. The CLI logged a nozzle-volume-type warning and wall-direction reversals. Check the standard nozzle, seam and wall order in Preview before printing. The 3MFs contain no machine code. Try the two fit samples, then A3 to check actual diagonal fusion and skin attachment before committing to the full stack.

## Reproduction

Use the existing M1 geometry, M1-X outline and M1-S print profiles. From the repository root run the first command below. Then use Bambu Studio with the next two argument sets from build/analysis/mast/capture for each identifier. Replace A3 with the exact plate identifier, including A3fit or A4fit for a sample.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_capture
--load-settings machine.json;solid.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1C-A3-solid.3mf A3.stl
--slice 0 --export-3mf proof-A3.3mf M1C-A3-solid.3mf
~~~

Use the same Python environment from the root for projects.vessel.rig.mast.analysis.mast_capture_check and projects.vessel.rig.mast.analysis.mast_capture_view.
