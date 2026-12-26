# What can I make before choosing the compact hull?

Keep the boat within **1,200 mm overall including the rudder sweep**. Keep a rotating wing with fixed area and minimize exposed moving parts. Use the [paired control study](../../../../../studies/steering/moments.md) as a packaging case with 530 mm beam, an 840 mm wing of 0.28 m², mast at +165 mm and a 200 mm rudder. The [rig comparison](../../../../../studies/steering/reach.md) leaves wing area, mast position, beam and steering geometry open. The [1,320 mm reference assembly](../reference/cad/README.md) supplies the hardware envelopes. None of its hole locations carries over automatically.

## First article • one removable S1 drive, two orientations

Use the [new S1 sections and service sequences](cartridges.md) for the parts inside the template. The rectangle bounds the base in both orientations. Allow separately for the flared sealing rim and the space to unplug the loom.

[Print the station sheet](mast-stations.svg) and [cut out the cartridge](mast-overlay.svg) on landscape A4 at actual size. Check each 100 mm bar. Keep the printed face up. Register the shaft on +105 with the motor forward. Move to +165 and rotate the whole cartridge and hatch 180° in plan. Only the fixture needs two positions. Each finished saddle would have one set of machined lands and one aperture.

| Shaft x and motor direction | Tub x range | Hatch rim x range | Clearance to lab rim along x |
|---|---:|---:|---:|
| +45 forward | 0 to 131 | −15 to 146 | 51.5 mm overlap |
| +105 forward, reference | 60 to 191 | 45 to 206 | 8.5 mm |
| +165 forward | 120 to 251 | 105 to 266 | 68.5 mm |
| **+165 aft, proposed** | **79 to 210** | **64 to 225** | **27.5 mm** |

These are plan projections in millimetres, x forward of midships. From the [assembly index](../reference/cad/Assembly-index.json), the tub extends 45 aft and 86 forward of its shaft, and the raised hatch rim extends 60 aft and 101 forward. Reverse both offsets when turning the case. The lab trunk ends at +26.5 and its rim at +36.5. At +45 the tub itself overlaps the trunk envelope by 26.5 mm. Both rims extend over the centreline. Each battery rim starts 62 mm off centre, leaving just **2 mm** beside the 60 mm half-width of the mast rim in the reference arrangement. Test gasket lands, laminate buildup and tool clearance. These are bounding boxes, with no solid interference or strength calculation.

At +165 facing aft, the tub ends exactly at the [earlier cell sketch](sc01-sketch-notes.md)'s +210 station. Its forward mount sits at +204 and the rim continues to +225. The cell end is a sketch reference, not a support edge. If the fore print carries the entire rim from the proposed −20 split, it spans 245 mm before flanges, supports or brim. That leaves 5 mm on the assumed 250 mm bed. Keep the pressure rim separate from the cell closure in the first mock-up.

**What would choose the orientation?** Fit dummy bearings, the board, plug bodies and real bend radii. Turning the case moves the pinion to +113. The proposed side socket centers at +121. Try each mounting screw, rig indexing position and straight lift with the battery and lab templates present. Inspect the path of the continuous glass from both bearings past the lab to both [K1 keys](../../cad/K1/README.md). Check shaft zero and rotation sense, then update mass moments for the shifted motor. Choose the simpler service sequence only if the load path, sealing and rotating clearances survive. Try the [three-print housing](s1-wing-cartridge.svg) with its removable board cup.

## Work that survives another trade

| Make or check now | Feed back to the next comparison | Leave open |
|---|---|---|
| One S1 board, cable and encoder fit gauge for both cartridges. Keep the different bearing sets and output geometry. | Installed mass, assembly time, connector access, sensor gap and backlash after reversal. | Ratios, final mount lands, heat rejection and torque capacity. |
| A representative saddle corner with a radiused glass wrap, sealed cell seam, leak-test port and adjacent drain. Compare wet, flexed coupons with and without the proposed finish. | Finished mass per area, leakage after flexing, bond condition and clear drain access. Retain independent aft flotation until flooded trim is established. | Shell curvature, cell volume, print split, glass schedule, battery pockets and the pump location. Preserve the empty pump bay and pickup path. |
| A removable stern test section with the [flush rotating disk](stern.md) and [R1 seals and bearings](../reference/cad/Rudder/README.md). Compare with the guarded reference. | Wet breakaway torque, hinge sign, stock deflection, steering force versus immersion, leakage and weed capture. Log commanded and actual angle, current and travel together. | Blade span, stock station, bearing sizing, pocket gap and aft hull lines. Preserve retention, both seals, travel stops and downward removal. |
| One serviceable PV section and dummy harness. Keep both leads accessible per section. Trial pairings on a removable bench harness with protected inputs. | Compare hot partial shade, series voltage, connector losses and removal time. Test isolation and pack access. | Six paired strings versus twelve independent strings, combiner, panel offsets and hatch cutouts. |

The [compact screen](../../../../../studies/steering/compact.md) leaves **600 − 460 − 138.741 = 1.259 mm** between the conservative R1 sweep and the stern plane. Check the full blade, guard, build tolerances and deflection against that plane before fixing the stock. Recompute the sweep for each new blade. Moving the stock forward costs steering leverage. In the [turn study](../../../../../studies/steering/moments.md), 33 of 46 fixed-clock turn stops occurred below the trial steerage speed. That makes low-flow response and reversal timing particularly valuable. It does not diagnose a defective rudder.

The [compact energy calculation](../../../../../studies/steering/compact.py) already adjusts trip demand using simulated drive power. Between visits the lower enabled draw is still a separate sensitivity. Measure both loaded holding and quiet periods. Feed the measured inputs back into the same control, progress per joule, recovery and fault comparisons before sizing the battery. The [six- versus twelve-input result](../../../../../studies/steering/reach.md) differs by ten overlapping two-week starts on the 840 mm finalist. The current eight-input board cannot directly protect twelve independent branches.

This is a paper layout and proposed bench work only. No claim of fit, flotation, energy savings, release or permission to energize follows. Source dimensions come from the [S1 datum sheet](../../../actuation/servo/cad/README.md), [hatch layout](../../analysis/service_hull.py) and SC-01 assembly index, SHA-256 `fbb81ec1e72801f04949060f799686e0fb3c37a44c5fc92120d5e199fa5fe313`. The [Gorge study configuration](../../../../../models/configurations/gorge-waves.sysml) defines the virtual candidates.
