# M1-X | X-rib print trial

[Explore the assembly, section and ten pieces](Explore.html) · [Slicer estimates and project hashes](slices.json) · [Profiles in mm](sections.json)

**Print the two 32.2 mm coupons first.** Open each 3MF as a project in Bambu Studio. Keep the saved orientation and settings. Slice and inspect the wall path in Preview. A solid-looking object in Prepare is intentional. Automatic mesh repair, closing narrow gaps or loading only the geometry can erase the ribs.

I used the two original Blue Dog projects, [AeroSail.3mf](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/boat_assembly/cad/AeroSail.3mf) and [SailTest.3mf](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/boat_assembly/cad/SailTest.3mf), which reference the SolidWorks export `SweptCrescentWing.STEP`. Narrow slots turn the spiral wall inward and back. I sectioned the original meshes at several heights. Their slots sweep sideways about 1 mm per millimetre of height and cross at roughly 15 mm intervals along the span. Here each moving slot sweeps ±8 mm, crossing its neighbor every 16.1 mm along the span. A has nine moving pairs of opposing folds and two straight pairs. B has four moving pairs and two straight pairs. Straight folds flank the spar and cable passages. Each upright piece prints the ribs and skin together. Wider gaps leave room for wiring. This replaces M1's horizontal webs and their mounting lands. The two versions cannot share the same structural or mass estimates.

## Plate order

| Station from root | A, spar and N1 side | B, auxiliary side | Copies of each | Height |
|---|---|---|---:|---:|
| Test only | [A coupon](M1X-A-test-open.3mf) | [B coupon](M1X-B-test-open.3mf) | 1 | 32.2 mm |
| 1 | [A root](M1X-A-cap-end.3mf) | [B root](M1X-B-cap-end.3mf) | 1 | 193.6 mm |
| 2–4 | [A middle](M1X-A-full-open.3mf) | [B middle](M1X-B-full-open.3mf) | 3 | 193.4 mm |
| 5 | [A tip](M1X-A-tip-end.3mf) | [B tip](M1X-B-tip-end.3mf) | 1 | 193.6 mm |

The coupons use about 34.6 g and 2 h 39 min together. The wing alone takes an estimated 1,021 g and 77 h 25 min across ten jobs. Allow extra filament for retries. The largest reported plate footprint including brim is 237 × 106 mm. The 967.4 mm stack allows for glass at both ends. Check the actual stack length after trimming and before bonding.

I kept the original P1S and 0.4 mm nozzle and switched the earlier foaming filaments to Generic PETG for this trial. Check textured PEI, 0.2 mm layers, 0.4 mm line width, spiral mode, one wall, zero infill, no supports, zero top layers and a 5 mm outer brim. Bottom layers are zero for open pieces and two for both ends. Keep slice closing radius at zero. The 0.020 mm slot is a toolpath feature. Fusion across its mouth depends on actual extrusion.

## Check before committing to the stack

1. Start with B, the smaller coupon. Check both rows of X nodes about 8 and 24 mm above the plate. At each crossing the paths come together and can deposit excess material. Stop if a bump catches the nozzle. Check that the joint holds when flexed and that no daylight shows through the skin at a crossing. Away from nodes, count 11 pairs of returns on A and six on B. Check for missing turns, split walls, curling and open mouths under backlighting. Gently flex each coupon. Check the actual spar and cable clearance. Dry-fit the two flat faces at X = 227 mm and sight along the curved skin. Stop if the profile steps at the joint or the returns peel apart. Test adhesion and resin ingress on the joined coupons under a sample glass wrap.
2. Print one tall section and check for wobble, lift and twist before repeating. Trim brims and spiral runout. Both end pairs print closed face down. Turn the mirrored tip pieces over so the closed face points outward and both curved faces match the middle. Use a straight fixture and the spar for dry alignment. The joints are plain butt joints without keys.
3. Transfer the root openings from the M1 section datum after printing. X runs from the A outer edge of the finished profile toward B, Y is signed camber. Nominal centers and diameters in mm are (206.637, −59.254) Ø22.6 for the spar, (190, −55) Ø7 for N1 and (264, −55) Ø8 if the auxiliary loom is fitted. Back the thin floor while cutting. Leave unused openings closed.
4. Prove insertion, retention and cable routing while each section is accessible. Feed loose wires before fitting connector housings. The viewer shows reference equipment and trimmed ends. Board carriers, spar attachment and seals still require design. Keep the joints accessible until those parts fit. Bond and fair the joints, close any slit mouths and inspect the complete printed skin before applying the continuous glass/epoxy wrap over sides and ends. Test seals and strength before service.

## Scope of the check

M1-X uses NR-01 trial 105, snapshot `f2bcb783a1a7899e1901f1ebe78843e7876d783d7a7d107f7a1d6ffada8ed76c`. The viewer shows the swept ribs schematically through a translucent skin. Use the sliced project to see individual passes. Bambu Studio 02.05.00.66 re-sliced all eight saved projects. Its command line logged error 3207 about missing nozzle volume type but returned success and produced toolpaths. Confirm the standard P1S 0.4 mm nozzle in the desktop slicer. The projects contain no machine code.

The checker compared extrusion paths at each interior eighth of a repeat including the crossing heights, plus 2 mm, mid-height and 2 mm below the top against the expected fold returns within 0.063 mm after alignment. The comparison uses a ±0.22 mm height window. It checks the projected return locations. It cannot establish fusion, local flow or strength. No physical prints, leak tests or strength tests have been performed for this variant.

To reproduce from the repository root, first generate the M1-V profiles with `python -m projects.vessel.rig.mast.analysis.mast_spiral`. Then run `uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_x`. In `build/analysis/mast/cross` use Bambu Studio with the following arguments for each side and job in the table. Replace A, test and open consistently for the other filenames. Then run `python -m projects.vessel.rig.mast.analysis.mast_x --check` and `python -m projects.vessel.rig.mast.analysis.mast_spiral_view --x` from the root.

```text
--load-settings machine.json;open.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1X-A-test-open.3mf A-test.stl
--slice 0 --export-3mf check-A-test-open.3mf M1X-A-test-open.3mf
```
