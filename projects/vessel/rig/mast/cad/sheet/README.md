# M1-S | Solid sheet ribs for PETG

[Open the cutaway](Explore.html) · [CAD comparison](design.json) · [Slicer results and hashes](slices.json)

**Start with the 50 mm A test.** It includes the sleeve, solid sheets and the N1 wire passage. The P1S estimate is 28.25 g and 2 h 33 min. The B test adds 18.49 g and 1 h 39 min. Open each 3MF as a project. Check the standard 0.4 mm nozzle, Generic PETG, textured PEI plate, 0.2 mm layers, Arachne, two wall loops, no spiral mode, no supports, no sparse infill and 5 mm outer brim. Bambu Studio 02.05.00.66 logged error 3207 about nozzle volume type when loading the profiles. Confirm the nozzle before slicing. The delivered projects contain no machine code.

| Job | A · spar side | B · auxiliary side | Copies of each | Height |
|---|---|---|---:|---:|
| Fit samples | [A test](M1S-A-test-open.3mf) | [B test](M1S-B-test-open.3mf) | 1 | 50 mm |
| Root | [A1](M1S-A-cap-end.3mf) | [B1](M1S-B-cap-end.3mf) | 1 | 193.6 mm |
| Middle | [A2–4](M1S-A-full-open.3mf) | [B2–4](M1S-B-full-open.3mf) | 3 | 193.4 mm |
| Tip | [A5](M1S-A-tip-end.3mf) | [B5](M1S-B-tip-end.3mf) | 1 | 193.6 mm |

## Sheet layout and print checks

Each of the ten pieces prints as one body. The 0.84 mm solid ribs, spar sleeve and ties grow vertically from the bed or a two-layer end floor. The continuous 0.4 mm skin leaves a smooth surface for the glass wrap. Each rib has a constant cross-section from bottom to top. There are no diagonal members or horizontal roofs. The glass spar remains the main bending member.

Five ribs span the full depth at X = 35, 68, 254, 348 and 381 mm. At 113 and 156 mm, two opposing sheets leave an 8 mm wiring gap. At 302 mm they leave a 16 mm equipment passage. The divided sheets support one skin each. They cannot transfer shear directly across the gap. The sleeve has a nominal 22.6 mm bore for the 22 mm glass tube.

| Solid rib positions | Longest skin bay along the curve | CAD mass per middle pair |
|---|---:|---:|
| 6 | 73.5 mm | 185 g |
| 8, selected | 50.8 mm | 199 g |
| 10 | 44.1 mm | 216 g |

I chose eight positions to limit wide skin panels while keeping the additional PETG down. The ten jobs total **901 g and 80 h 7 min** in Bambu Studio, about 255 g more than the X trusses. The samples and wing together total 948 g before retries. Nominal solid volume at 1.27 g/cm³ gives 1,015 g for the wing alone. Weigh the samples before budgeting a spool or updating the vessel mass calculation. These estimates exclude layup, electronics, spar and adhesive.

All eight projects re-sliced without support or bridge features. The largest job fits 237 × 106 × 194 mm with brim. Across 440 sampled layers the checker compared skin and sleeve targets and both rib passes with deposited paths. It probed the sheets at 1 mm intervals away from the junctions, excluding the solid end floors. Both rib tracks were within 0.15 mm of target. This is a geometric check. Physical adhesion, dimensional fit, strength and leak tightness remain untested.

## Assembly trial

1. Inspect the first layers and a mid-height layer in Preview. Check two adjacent paths in each sheet, continuity into the skin and the open cable passages. Dry PETG per the spool instructions.
2. Weigh the trimmed samples and check the actual spar and harness. Look for gaps at the skin joints, lifting or waviness. Flex each skin and examine it against a light. Test glass adhesion and local indentation on the joined samples.
3. Print one middle pair and check height, twist and fit on the actual tube. Butt A and B at X = 227 mm. The wing axis runs along print Z. Align each station in a fixture with the spar through A. The mirrored tip pair turns over with its closed face outward. The nominal stack is 967.4 mm before the end layup. Bond-line thickness and end trimming affect length.
4. Dry-fit equipment and feed uncrimped wires before closing joints. The root already has the spar hole and 7 mm and 8 mm cable openings. Plug unused ports. The viewer shows equipment envelopes. Board retention, sleeve bonding, joint design, root coupling and seals still need physical development. Bond and fair the complete printed substrate, then glass the sides and ends continuously. Test a representative joint in bending and twist, and leak-test the root before service.

## Reproduce

Use the existing M1 trial 105 outlines and M1-X machine and filament profiles. Run the following from the repository root.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_truss --sheet
~~~

Use these Bambu Studio arguments in build/analysis/mast/sheet, substituting each side and job from the table.

~~~text
--load-settings machine.json;open.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1S-A-test-open.3mf A-test.stl
--slice 0 --export-3mf check-A-test-open.3mf M1S-A-test-open.3mf
~~~

From the repository root run python -m projects.vessel.rig.mast.analysis.mast_truss_check --sheet and use the same uv environment as above with projects.vessel.rig.mast.analysis.mast_truss_view --sheet.
