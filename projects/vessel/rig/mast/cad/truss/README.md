# M1-T | Support-free PETG wing trial

[Open the cutaway](Explore.html) · [CAD comparison](design.json) · [Slicer results and hashes](slices.json)

**Start with A-test.** It includes the sleeve, full-depth trusses and a wiring passage. Open the 3MF as a project in Bambu Studio. Check the P1S standard 0.4 mm nozzle, Generic PETG, textured PEI, 0.2 mm layers, Arachne variable-width walls, two wall loops where space permits, no spiral mode, no support, no sparse infill and 5 mm outer brim. Keep the orientation. The complete skin is one nominal 0.4 mm line across the broad faces. The sleeve and its two ties are 0.84 mm thick. Setting two wall loops does not make every face two lines thick.

| Job | A · spar side | B · auxiliary side | Copies of each | Height |
|---|---|---|---:|---:|
| Fit samples | [A test](M1T-A-test-open.3mf) | [B test](M1T-B-test-open.3mf) | 1 | 50 mm |
| Root | [A1](M1T-A-cap-end.3mf) | [B1](M1T-B-cap-end.3mf) | 1 | 193.6 mm |
| Middle | [A2–4](M1T-A-full-open.3mf) | [B2–4](M1T-B-full-open.3mf) | 3 | 193.4 mm |
| Tip | [A5](M1T-A-tip-end.3mf) | [B5](M1T-B-tip-end.3mf) | 1 | 193.6 mm |

The ten wing jobs total **646 g and 71 hours** in Bambu Studio, down from 1,021 g for the previous M1-X spiral trial. The A and B samples add 21.72 g and 11.88 g respectively. Their estimates include print consumables such as brims. The nominal solid CAD volume gives 746 g for the wing at the model density. Variable bead widths and rounded bead cross sections can change material use. Weigh the samples to resolve the difference before updating the vessel mass model. Neither wing estimate includes the spar, wet layup, joining material or electronics.

All eight re-sliced projects fit inside 237 × 106 × 194 mm including the brim. No bridge or support features appeared. Across 440 sampled layers, the greatest distance from a checked location to an extrusion centerline was 0.250 mm. These are geometric checks with the saved settings.

## What changed structurally

The reference is the M1 reversible wing, NR-01 trial 105. The fiberglass spar remains the bending member. Its 22 mm nominal outside diameter fits a 22.6 mm printed bore. Two ties carry the sleeve into the skins. The former inward folds are replaced by X trusses running through the depth of the wing. A cross in a 0.44 mm web is one solid intersection. The outside skin has no slot mouths to fill. The approach draws on [3DLabPrint’s thin-wall aircraft guidance](https://3dlabprint.com/faq/prusaslicer/) for internal wall support. The material and Bambu profiles here are specific to this trial.

Both edges of each truss have continuous 2 mm strips. The 2.2 mm diagonal members move at most 0.13 mm sideways per 0.2 mm layer. Each diagonal starts on a strip or on the bed. Open tiles have two-layer feet along the bottom of each web to anchor the narrow rails. Root and tip floors print on the bed. No horizontal roof spans the hollow wing. Three A stations and two B stations have split trusses for cable or equipment clearance. Those stations stiffen the local skin but cannot transfer shear directly from one face to the other.

| Truss stations across A+B | Widest chord gap | Longest curved skin bay | CAD mass with 0.4 mm skin | With 0.8 mm skin |
|---|---:|---:|---:|---:|
| 6 | 60 mm | 73.5 mm | 140.3 g | 238.1 g |
| 8 | 48 mm | 50.8 mm | 142.1 g | 239.7 g |
| 10, selected | 40 mm | 44.1 mm | 145.4 g | 242.9 g |

All six cases include the sleeve and ties. Mass is for a single 193.4 mm A+B pair at 1.27 g/cm³. For a flat strip at equal thickness and uniform pressure with rigid simple supports, bending deflection scales with span to the fourth power. Using curved bay lengths as spans, the ten-station strip gives about 13% of the six-station deflection. This is a spacing comparison only. The real wing has curvature, compliant supports, print anisotropy, seams and a bonded glass layer. No strength, buckling, torsion, impact or service deflection limit has been verified. The 0.8 mm skin would help dent resistance at a substantial weight cost. I would test the thinner glass-backed version first.

## Fit and build sequence

1. Dry the PETG according to the spool instructions. Check flow and inspect the first two layers in Preview. Look for each foot reaching the skin, continuous thin outlines, open wire passages and a round bore. Bambu Studio 02.05.00.66 logged 3207 about nozzle volume type on loading. Confirm the nozzle and profile before printing. The 3MFs contain no machine code.
2. Weigh both samples with brims removed. Check the spar slip fit and cable bundle with actual parts. Compare the skins against a light. Reject gaps, lifting, detached web ends and diagonal sag. Check resin adhesion, print-through and local indentation on a joined, glassed sample before committing to all ten pieces.
3. Print one middle pair and check height, twist and fit on the actual tube. Butt A and B at X = 227 mm. The wing axis runs along print Z. Align each station in a fixture with the spar through A. The mirrored tip pair turns over with its closed face outward. The nominal stack is 967.4 mm before the end layup. Bond-line thickness and end trimming affect length.
4. Dry-fit equipment and feed uncrimped wires before closing joints. The root already has the spar hole and 7 mm and 8 mm cable openings. Plug unused ports. The viewer shows equipment envelopes. Board retention, sleeve bonding, joint design, root coupling and seals still need physical development. Bond and fair the complete printed substrate, then glass the sides and ends continuously. Test a representative joint in bending and twist, and leak-test the root before service.

## Reproduce

The repository retains the M1 geometry, the M1-X section outlines, and the machine and material profiles generated by projects.vessel.rig.mast.analysis.mast_spiral followed by projects.vessel.rig.mast.analysis.mast_x. From the repository root run the following with the original profiles available.

~~~text
uv run --no-project --link-mode copy --with manifold3d --with trimesh --with shapely --with numpy python -m projects.vessel.rig.mast.analysis.mast_truss
~~~

In build/analysis/mast/truss use these Bambu Studio arguments, substituting each side, job and open/end profile from the table.

~~~text
--load-settings machine.json;open.json --load-filaments filament.json --orient 0 --arrange 1 --export-3mf M1T-A-test-open.3mf A-test.stl
--slice 0 --export-3mf check-A-test-open.3mf M1T-A-test-open.3mf
~~~

From the root run python -m projects.vessel.rig.mast.analysis.mast_truss_check and use the same uv environment as above with projects.vessel.rig.mast.analysis.mast_truss_view. The checker uses both bed layers and every fifteenth interior layer starting at layer five. It compares sampled skin, sleeve, web and diagonal positions with positive extrusion paths. It checks the slicer’s reported bounding box with brim and scans all feature labels for bridges and supports. Slicer evidence does not establish adhesion, tool clearance after curling, a watertight skin or the installed mass.
