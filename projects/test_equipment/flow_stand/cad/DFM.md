# FlowStand | FDM review for the P1S

Use the [illustrated guide](Workshop.pdf), especially page 21, with the [current print list](README.md). All dimensions below are millimetres. This is a manufacturing review of an unbuilt PETG fixture. The geometry and slicer checks cannot rate a rotating assembly.

## Start with the joint

Print one **13** before the two long jobs. Use the intended PETG, nozzle and insert. Seat the insert square from the top face. After cooling check flatness, a free thread, retained brass and no splitting. Keep the bearing face free of brim. If it passes use it as the first of four. Hold the block when starting a screw. A single fastener cannot keep a loose block aligned by itself.

The earlier 11 put the brass directly into a sideways pilot. Sag changes that fit and the short mounting screw pulls the insert toward the joint face. The new 11 uses a 3.8 clearance tunnel with a peaked roof. The vertical pilot belongs to the small block on the far side. The insert now bears into the block under screw tension. The proximity of the layer ends to the holes, vibration, heating and clamp creep still warrant inspection.

| Joint from inlet toward exhaust | Axial thickness |
|---|---:|
| Motor bridge 08 | 4.4 |
| Bracket lug 11 | 12 |
| Block 13, insert flush on exhaust face | 8 |
| Total under head | 24.4 |

A nominal M3 × 25 socket screw reaches through the 5.7 insert with 0.6 protrusion. Confirm the actual stack and engagement. No washer is included in that dimension. Never follow the old short-screw bracket instructions with these parts.

## Duct print comparison

The P1S estimates below use the same PETG geometry, 0.4 mm nozzle, 0.2 mm layers and 1 mm minimum top thickness. Skin counts are the requested top and bottom layers. The set covers one spreader, three open frames and one integrated grid so either inlet can be used. It excludes the rest of the stand.

| Gyroid | Walls | Skins | 20 (g) | 21 each (g) | 22 (g) | Set (g) |
|---|---|---|---|---|---|---|
| 25% | 4 | 5 | 82.83 | 47.27 | 207.76 | 432.40 |
| 10% | 4 | 5 | 82.83 | 45.44 | 204.11 | 423.26 |
| 10% | 3 | 3 | 81.47 | 39.63 | 197.53 | 397.89 |
| **10%** | **2** | **3** | **75.77** | **33.14** | **185.61** | **360.80** |
| 5% | 2 | 3 | 75.31 | 31.40 | 182.12 | 351.63 |

The saved projects take about 22 h 27 min combined versus 27 h 53 min originally. Thin walls and the 1.2 mm plate leave little room for sparse fill. The 5% option saves only another 9.17 g with less internal support for top surfaces. The 10% choice keeps more support while cutting about 17% overall for this set. Test one 21 on the carton before printing the rest. Check for top sag, twist or cracked tabs after fitting and removal. These slices do not establish stiffness or durability.

Run `python -m projects.test_equipment.flow_stand.analysis.stand_slice --compare` with the local Bambu profiles to reproduce the trials under `build/analysis/flowstand/trial-*`. The selected [estimates](slicing.json) and [toolpath checks](dfm.json) identify the source meshes, projects and proof paths.

## Bed orientation and checks

All files are pre-oriented. Keep auto-orient and supports off. Clean the plate, check the actual nozzle and material, inspect the first layer, and let large panels cool flat. Remove brim and inspect the bed-side lip before testing a fit. Stop if the slicer omits walls or places a brim outside usable travel.

| ID | Geometry and build decision | Inspect before use |
|---|---|---|
| 01 | Flat coupon with vertical pilots. | Test screw slip, actual inserts, ferrule and saddle fit. Its vertical holes do not represent the sideways 11 tunnel. |
| 02 | Legacy strip only. Reduced the lead bore from 18 to 10 so the 20 wide strip retains 5 per side instead of 1. | Omit for this build. Station 10 includes the narrower bore. |
| 03 | Disc down. The tapered skirt supports the tall hollow post. | Lay on a flat surface to detect dish. Check all 12 index holes and the notch. Feed unterminated leads through the 8 bore. Inspect the post root for layer separation. |
| 04 | Landing down and socket open upward, keeping the socket shoulder supported. | Check the 16.4 socket on the 16 post, the 7 screw passage and the seating plane. Do not force a press fit. |
| 05 | Both rib families start on the plate. Print twice. | Look for skipped ribs and lifted intersections. Deburr the screw seats. A grille is a contact barrier only. |
| 06–07 | Sleeve axis vertical. Wider 8 mm webs and continuous vertical insert pilots remove the roofs above the former blind holes. | Check roundness, opposed seats, and each boss after heat setting. Seat 16 inserts total, one from each end of each column. Check for wall bulges inside the bore. |
| 08 | Print flat. All three patterns retain the 4.4 motor seating thickness. The 16 wide arms were 14. Rounded window corners use a 5 mm offset at the hub and rim. | Verify motor pitch, shaft, windings, screw engagement and flush seating. Keep the rear wire route clear. Wider arms can affect airflow. |
| 09 | Print the broad triangular profile flat. Feet and ties grow continuously from the plate. | Check the long contact strip against a straightedge. Reject curled feet or a rocking box. |
| 10 | Print top down. Continuous 24 × 20 leg sections with through pilots replace the former 14 open span under each foot. | Clear elephant foot at the inserts. Fit in the 126 × 22 floor slot. Check both feet contact the desk and the wire clears the nearer leg. |
| 11 | Print each handed outer face down. The load path from the lugs to the desk lies mainly in the layer plane. Web depth rises from 11 to 15. Tapered lugs spread into the spine. Rounded truss joints and a lower cross tie replace sharp intersections. | Confirm bed clearance including brim on the 239 long axis. Check both faces for lift. Inspect the roof at 33 mm print height, layer 165. Slide an M3 screw through by hand. Reject cracks or forced alignment. |
| 12 | Open hex passages vertical. Arachne, no brim. Nominal 0.55 single walls and 1.5 perimeter. | Inspect the rim, wall junctions and strings. Keep passages open. Capture the rim upstream and downstream. Remove this tile if pieces can detach. |
| 13 | Flat 16 × 16 face down. Twelve perimeter loops requested. The 4 mm pilot runs vertically. | Fit the insert from the free surface. Confirm a flat face against 11 and a clear thread. Reject blocks with loose inserts. |
| 14 | Print disc down and split fingers up. The hollow post extends 12 mm farther than 03. | Inspect the four slots for fusion or cracking. Reject any slip of the retained ferrule. Check the safety sling separately. |
| 15 | Flat span, two vertical insert pilots. | Check the bearing ring lies flat and the screw tips clear the lid. Seat the ends over the walls. |
| 16 | Print the broad outside faces down as for 11. Height drops 40 mm and the upstream foot is relieved for 08. | Inspect Z = 33 mm, lower block clearance, clamp area and the 4 mm nominal gap to the desk. Use only with a flat floor. |
| 17 | Disc flat. Two outer lock positions and a permanent inner pair. | Check the central access bore and sling route. |
| 18 | Seat on bed, inserts upward. Sloped upper flange. | Confirm screw shoulder seating, driver access, thread projection and no axial play. |
| 19 | Print only the required thicknesses flat. | Remove brim. Measure the stack and installed height. |
| 20 | Print the 1.2 mm face flat, ribs and perimeter lip up. The straight openings span the entire skin. | Cool flat, trim brim and reject corner lift that prevents sealing. Check the 196 mm rim clears the card seams. |
| 21 | Print flat, both outside tabs up. No supports. | Trim brim, check both diagonals and test on the desk with the thin edge down. Reject twist or rocking. |
| 22 | Print the integrated grid face down with tabs up. Use Arachne without brim or supports. | Inspect 0.55 walls, junctions and perimeter bonding. Check all passages. Reject loose material, lifted corners and blocked cells. |

## What was checked

[Plate checks](plate.json) cover the 216 × 208 mm flange, spacer clearance and the four 40 mm square openings in three sections through the STL. The nominal 16% open area is unchanged. The new rim and ribs can affect losses. Verify speed with the fitted plate.

[Swap checks](swap.json) cover twelve wheel angles, sixteen shim combinations and a Ø50 straight extraction envelope. The fastener check assumes a 6.35 mm shank, 20 mm maximum tool or head diameter and a flat seat. Actual thread depth, grip, sag, alignment and inverted response require a physical check.

The [mesh checks](geometry.json) and [desk checks](desk.json) exercise nominal fit for both hands, all three motor patterns, screw shanks, a 6 mm driver envelope, backing blocks, and a 30 × 30 clamp contact on each toe. Centre each contact 77 downstream of the rear bridge face and 98 either side of the fan centreline. Actual clamp bodies and fastener tolerances are unknown.

The [slice audit](dfm.json) matches the hashes in the [print estimates](slicing.json), checks the final layer and actual process settings, and records the slicer's bridge, support and overhang flags. No support toolpaths were found. Bridge labels include internal skins over infill. The only overhang-wall flags were at the bracket roofs for 11 and 16. For each honeycomb (12 and 22), 429 internal wall midpoints on each of layers 2, 91 and 180 were within 0.3 mm of deposited toolpaths. This sampling cannot establish continuous extrusion.

## Physical hold points

1. With the motor supply disconnected and propeller removed, dry-fit the full assembly. Inspect all four block seats, tool access, alignment, clamping and the independent restraint. Mark the position of the feet and screw heads. Any rocking, sliding, screw bottoming or twist requires correction before power.
2. Check the stop path without a propeller. After isolation check the actual blade sweep by hand with both guards installed. The nominal 10.8 radial gap is a geometric starting point. Flex, heat, print distortion and shaft eccentricity consume clearance.
3. Follow the [motor procedure](README.md#assemble-the-cassette-on-a-rigid-fixture). Independent shielding and physical isolation remain necessary. Check the marks, inserts, clamp pads and motor plate after the first short runs and after cooling. Reject any shift, softening, rub, cracking or loosening. There is no measured vibration, heat, endurance, pullout or blade containment evidence.

