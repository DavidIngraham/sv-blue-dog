# M1 mast installation study

[Continuous rotation and W1 end-cap proposal](rotary.md) · [Section drawing](rotary.svg)

**Compare the [glassed wing and recovery results](weight/README.md) before printing the [M1-L thin-sheet samples](light/README.md).** For the thicker control use the [M1-D projects and comparison](crossing/README.md) and [3D sheet viewer](crossing/Explore.html). The lighter [M1-C version](capture/README.md) leaves open electronics bays. Earlier alternatives include [straight solid ribs](sheet/README.md), [X trusses](truss/README.md), [spiral X folds](x/README.md) and [straight folds](spiral/README.md). The STEP and STL study below uses transverse ribs. Its mounting and mass assumptions differ from the print trials.

**15 December 2026 · Physical packaging hypothesis.** Can the straight N1 dipole, feed board and service cables fit a realistic wing before I commit to a field solver mesh? At nominal dimensions they fit. The largest unresolved motion is where the auxiliary loom leaves the rotating wing.

[Open the offline 3D viewer](Explore.html) · [STEP assembly](M1.step) · [GLB in mm, Z up](M1.glb) · [Editable spar](Spar.sc) · [Measurements, paths and fingerprints](geometry.json)

**[Printed substrate STEP](PrintedCore.step) · [Ten candidate STL tiles](PrintTiles.zip) · [Pinned material inputs](materials.json)**

Use Print only to see the closed PETG assembly before glassing. Glassed shows the external wet layup. The two opacity controls are independent. Use Assembly for the complete stack. Section clips above 490 mm. N1 feed looks toward the component face. Turn the glass down and drag around the back to inspect the return arm. Root shows the open cable ends. Select a part to read its envelope. Hiding layers is a visual operation only.

## What the model represents

I used the [NR-01 upwind selection](../analysis/fixtures/upwind-selection.json), trial 105, as a frozen shape reference. This is a packaging experiment with the [selected N1](../../../../../models/configurations/ais.sysml). It makes no change to the sailing mass model, installation allocations, recovery results or dual Si4362 performance benchmark. The [shared equipment model](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/configurations/installation-shared.sysml) identifies the GNSS and LTE equipment. Their locations here are my proposed interference stress case. Moving those subsystems out of the wing is still an option.

Coordinates are millimetres. X runs from one reversible tip of the section to the other. Y follows its signed camber. Z runs from the root to the tip of the wing. The shaft is at X 206.64, Y −59.25. The STEP geometry is the mechanical reference. The viewer uses the matching KiCad mesh for component colors.

| Part | Geometry and status |
|---|---|
| Printed substrate | The finished section is inset by the layup thickness. A continuous 0.400 mm PETG wall follows both faces and wraps both edges. Printed end closures are the same thickness. Only the shaft and two harness passages penetrate the root. |
| Wet layup | The assembled substrate receives 200 g/m² glass with equal retained resin mass. The 0.248 mm layer covers the sides and ends, keeping the finished 967.88 mm span and 413.27 mm chord. The combined nominal wall is 0.648 mm before finishing, reinforcement or overlaps. |
| Spar | Hollow glass tube with 11 mm outside radius and assumed 1.25 mm wall. It stops 1 mm before the inside of the closed tip. The root coupling, bearings and seals are open design work. |
| Ribs | Eight integral PETG webs with rounded window corners, 6 mm perimeter stock, mounting lands, cable openings and insulating guides. I used the 0.8 mm thickness from the [wing rib mass estimate](../../../../../models/libraries/mechanics/mass.sysml). Their actual placement and cutouts are CAD assumptions. The shaft bore leaves nominal 0.3 mm radial clearance before polygon approximation. |
| Receiver | Actual [N1-RF1](../../../sensors/ais/cad/n1/README.md) STEP, two cradle rails and retaining lips, approximate GH cable mate. J1 lies at half span. The two 1 mm phosphor bronze wires follow 6 mm entry bends into straight runs through eight insulating guides. Each modeled centerline is about 465 mm including the board entry. The tips have about 28 mm axial room to the exterior ends. This is a trim trial, independent of the loaded [coil geometry](../../../sensors/ais/cad/n1/N1-Dipole.sc). |
| Other electronics | One 32 × 32 navigation PCB and 65 × 32 modem PCB, 1.6 mm FR-4 envelopes with separate 40 µm ground sheets, shield cans, posts, patch and flexible antenna stand-ins. These are assumed packaging dimensions. Only one GNSS antenna is represented. The full two-antenna navigation installation and the deck electronics are outside this study. |
| Wiring | Separate swept envelopes for the N1 four-wire bundle, two auxiliary buses and two coax runs. The geometry file retains sampled centerlines and radii. The ends below Z zero are routing boundaries. Conductors, connector contacts, actual return paths, cable screens and terminations still need definition. |

## Mechanical checks and the next simulation

[T-001](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/requirements/structure.sysml) specifies a printed substrate reinforced by wet layup. The [construction basis](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/analyses/structural-basis.sysml) supplies provisional material values. The printed skin and ends account for 456 g and the ribs 87 g at solid PETG density. The modeled laminate volume contributes about 361 g at the assumed resin ratio. This gives about 903 g before the spar, attachments, hardware, seam treatment, finishes, electronics and cables. These are estimates from CAD volumes. Do not add them to the sizing model's existing wing skin and rib masses.

**Assembly sequence.** The printed core is one fused solid. Its candidate partition divides the chord at the shaft and the span into five bands. A is the low-X half and B the high-X half. Numbers run from 1 at the root to 5 at the tip. Each STL retains the assembly coordinates in millimetres. Dry-fit the halves, guides, spar, electronics and wiring in a fixture. Check cable motion, tuning access and receiver function before closing the last seams. Join and fair the full substrate before applying glass over the assembled wing. Seal and strain-relieve the three root penetrations separately. Verify the completed assembly for leakage and repeat reception tests after cure. There is no service hatch.

The ten STL exports each reloaded as a single closed mesh volume. The CAD partitions conserve core volume. The largest tile is approximately 206.4 × 95.7 × 193.6 mm. These are plain butt seams without alignment keys, adhesive gaps or local doublers. Check a representative seam and curved bay for single-wall toolpaths, bridging, support removal, glass adhesion and sealing. [P-002](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/requirements/mission.sysml) requires the complete job including supports, brim and clearance to fit 250 mm in each axis. Slicer evidence remains open.

The generator checked 51 named items for positive valid shapes and nominal intersections. No overlap above 0.00001 mm³ was found between items. The original KiCad board is one imported item. These checks do not verify tolerance, structural strength, assembly sequence or waterproofing.

1. **Check the rotating root first.** Compare the present route with both auxiliary buses brought inward near the shaft and with both boards below deck. Include the stationary clamp, full commanded motion, connector access, allowable bend radii, torque, twist history and stops. The presence of a hollow spar alone does not resolve cable twist.
2. **Check stiffness and mass.** The thin shell is a starting laminate. Weigh a curved rib bay and measure its flex under load. Use those measurements to bracket local skin buckling, rib and spar bonds, vibration modes and antenna displacement. Recompute inertia, righting and recovery with an actual installed mass breakdown before using this wing in the sailing model.
3. **Measure the first article.** Measure the dipole at RF1 port A in free air, then with the spar, printed ribs and wall, outer glass, harness and powered boards added in turn. Record both AIS channels, cable movement, dry and wet surfaces, and feed calibration. Check B separately. Restore R4 for calibrated frame recovery against the dual receiver.
4. **Then refine EM geometry.** Start with a wire and common-mode cable model. Compare glass and conductive spars, different cable routes and auxiliary ground sheets. Use measured dielectric and loss data, antenna feed references, conductor paths and ground bonds before adding the full shell, water film, root hardware and nearby vessel. Compare impedance, loss, realized gain and null directions under mesh refinement. Treat the GLB as a display mesh only.

## Reproduce locally

Run from the project root with SolidCraft CLI 0.58.0 and the replay package's installed Three.js dependency. The generator checks hashes for the selected structural and wing inputs and the N1 KiCad manifest. It writes the measured design and source hashes into geometry.json. Runtime information for the original sailing trial remains with the referenced selection.

```powershell
uv run --no-project --with cadquery==2.8.0 --with shapely==2.2.0 --with trimesh==4.12.2 python projects/vessel/rig/mast/analysis/mast_assembly.py
uv run --no-project --with cadquery==2.8.0 --with shapely==2.2.0 --with trimesh==4.12.2 python projects/vessel/rig/mast/analysis/mast_tiles.py
python -m projects.vessel.rig.mast.analysis.mast_view
```

Refresh materials.json with the pinned OpenSysML CLI if the recorded input hashes change. Evaluate its recorded expression over the project and FailureAnalysis library. Use the materialNames order in BlueDogAnalysisSizing::Inputs followed by resinGlassRatio.

[Tile generator](../analysis/mast_tiles.py) · [Assembly generator](../analysis/mast_assembly.py) · [Viewer packager](../analysis/mast_view.py) · [Viewer source](../analysis/mast_view.html)

