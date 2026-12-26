# W1G • open ribbed blend and direct-bond reflector

[Full assembly STEP](W1G-Ribbed.step) · [Full-size bench patterns](Bench.pdf) · [Slice and fit results](Review.json) · [Upper assembly](Upper.sc)

![The underside shows two swept webs on each panel and six paths into the spar sleeve](Underside.png)

This is the lightest support-free slicing trial in this set. Use it to make a first article. The wing must close the open root. Check the actual wing skin, water paths, local stiffness and hand loads before using the assembly on the boat. Dimensions are in mm.

## P1S projects

Keep the [stock tube build](../README.md) electronics, tube, plug, ring, deck, four sensors, fixtures, adhesive types and preparation trials. Replace both blend prints, reflector and post. Omit the separate cap. Use the two-seam pattern linked above. Do not mix the earlier single-seam tip or core with these panels.

| Editable print | CAD | Model mass | Studio time |
|---|---|---:|---:|
| [Left](AirLeft.3mf) | [Left panel](AirLeft.step) | 5.58 g | 1 h 18 |
| [Centre](Web.3mf) | [Spar carrier](Web.step) | 15.54 g | 1 h 23 |
| [Right](AirRight.3mf) | [Right panel](AirRight.step) | 5.58 g | 1 h 18 |
| [One-piece reflector](Mirror.3mf) | [Reflector STEP](Mirror.step) · [SolidCraft](Mirror.sc) | 4.89 g | 31 min |

The three blend parts total **26.69 g** using the unrounded extrusion results. That compares with 61.28 g for the previous [three-wall blend](../Light/README.md) and 44.12 g for the two-wall comparison. The 0.84 skin trial took about 11.51 g for one side. A 0.46 trial took 6.32 g. I adjusted the curve of the two webs on the 0.42 trial to meet the centre webs at the seams. The thin versions are near the single-line limit of this nozzle. I would increase the gauge if the shells dent, split at layer lines or leak.

These are estimates from deposited model paths with custom priming and brims removed. The complete printed set and 91.5 glass rod total about 46.45 g using the [previous mass assumptions](../Light/Study.json). Weigh the cleaned parts and the assembly after bonding. The estimate excludes adhesive, any root closeout, spar, sensors, PCB and harness.

### How to print and check

Use white ASA on the enclosed, ventilated P1S, textured PEI and standard 0.4 nozzle. Open as projects. Check the plate and part orientations before reslicing. All four saved projects were reopened and sliced without generated supports. The import still logs the Studio nozzle metadata warning. The output paths report Standard, 0.4, P1S and ASA.

1. Print the centre open side down. Check the 22.6 bore, 41.6 bay and floor under the board ring. A 1.25 radial sleeve surrounds the tube pocket. Two sloping surfaces converge beneath the floor. Some internal bridging remains over the 10% gyroid. The longest estimated free segment is about 12 mm from the preceding layer's toolpaths. Inspect the first ceiling and ring seating area for sag before fitting the PCB.
2. Print one panel first, upright on the broad joint face with the 10 mm brim. Keep the root edge vertical. The maximum height is 140.57. Arachne uses variable line widths. The 0.42 skins and curved webs often get a single pass despite the two-wall request. Use 0.16 layers and three top and bottom layers as saved. Inspect the first few layers behind the joint, the thin skin against a light and the narrow end. A few steep facets occur where the wall leaves the joint. Neither panel has slicer-labelled bridge runs. Reject holes, rib detachment or curling before printing the other side. Trim the brim with the face supported. Avoid lapping through the thin end diaphragm.
3. Dry-fit against the pattern on glass. A points toward the scale. The seams lie at X = −26 and +26. Register the two curved webs at Y = ±6 on the centre webs. Each panel transfers load through its bonded end face into the centre, with a further transverse web on each side of the sleeve. The sleeve transfers load through the existing tube bond. No PCB support or threaded fastener is used.
4. Use G/flex 650 on the end faces, 0.20 nominal gap per joint. Each face is about 1,617 mm², approximately 0.32 mL per joint before squeeze-out. Use removable shims and gentle distributed restraint. Check alignment and the 333.33 overall chord after cure. Avoid point clamps. Keep the underside open for inspection until the wing interface is available. A separate bottom skin or filler would change the mass result.
5. Inspect the web junctions while loading each end progressively in both directions on a representative bonded spar. Measure movement, residual set and any seam opening. Compare with the solid-envelope print, including handling, vibration and wet cycling. The CAD and slicing checks do not establish strength, buckling resistance or waterproofing.

## Why the reflector can be one piece

![Section through the vented socket with the glass shaft in ochre](Socket.png)

A glued cap was a second bonded stop. It had no independent mechanical lock. The new one-piece crown carries the load through a longer hub bond. Failure of that bond can release the reflector. The new reflector and shorter rod together save about 0.13 g over the previous mirror, cap and rod. The main gain is simpler assembly.

* Print the 56 diameter crown acoustic face down. Keep the 1 mm rim and 29 gap. The new continuous hub is 11.2 high above the flat face. The socket is 4.2 diameter for 9.2 straight depth followed by a taper to a 1.2 top vent. Use the saved 0.10 layers, four walls, six skins and 85% infill. Check vent continuity and seat depth and lightly finish the flat face on glass.
* Cut a **91.5 mm solid 4 mm glass rod**. The length comprises 33 in the plug, 20.5 to the face plane, 29 to the mirror and 9 in the hub. Mark the 9 insertion depth. There is 0.2 end relief before the taper. Use the [glass stock and handling notes](../Light/README.md). Verify dry fit, adhesive clearance and perpendicularity before wetting the parts.
* Wet the shank and bore with G/flex 650. The side gap alone takes about 0.012 mL. Seat slowly to the mark with the vent open, collect excess and clean the mirror. Jig square until cured. Seal the exposed bleed hole flush with compatible epoxy after confirming fill. Inspect for voids on a sacrificial section. Continue with the four gap shoes and lower post installation in the stock guide.
* The nominal cylindrical contact area is 113 mm². The earlier 6.8 hub alone gave about 85 mm². Neither figure predicts pull-out strength. Pull and bend a sacrificial assembly after a soak and temperature cycling. Check axial slip, layer splitting and edge tilt. Repeat the guided-post timing and gap test before accepting the design.

## Rebuild and scope of checks

Run the [stock build](../README.md#reproduce) first to prepare Studio profiles. These commands use isolated CAD bindings in the local build directory.

~~~powershell
uv pip install --target build/analysis/W1G/kernel cadquery-ocp-novtk==8.0.1.1.0 --no-deps
$env:PYTHONPATH = "$pwd/build/analysis/W1G/kernel"
.venv/Scripts/python.exe -m projects.vessel.sensors.wind.analysis.up.socket
.venv/Scripts/python.exe -m projects.vessel.sensors.wind.analysis.up.ribcad 0.42 wing center
.venv/Scripts/python.exe -m projects.vessel.sensors.wind.analysis.up.ribprint AirLeft Web AirRight Mirror
.venv/Scripts/python.exe -m projects.vessel.sensors.wind.analysis.up.ribpack
~~~

The assembly reloaded with 19 solids. The stock envelope check with the new reflector had zero interferences over 31 candidate pairs. The new centre was separately intersected with the 16 upper components. The panels are separated by the specified joints and clear the head by position.

The toolpath screen checked both panel webs 1.5 above the root at 724 layer heights per panel, stopping before they merge into the narrowing tips. It also checked four centre crossings at 184 heights. All 3,632 samples had material within 0.5 of the target. The bridge estimate treats extrusion arcs as chords with 0.2 half width on the previous layer. It is a screening estimate. The final tests require printed parts.
