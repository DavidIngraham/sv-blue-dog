# F1 • Port instrument bay on H1 and C1

[Installed](F1.sc) · [Withdrawn](F1-open.sc) · [Chassis fit](F1-C1.sc) · [STEP](F1.step) · [Six screws](F1-six.sc) · [Pins and two screws](F1-pins.sc) · [Native inputs](../../../../../models/science/fairing.sysml) · [Measured comparison](comparison.json)

![Port access with the face removed and the sealed pocket visible](../../../../../docs/figures/f1-open.png)

**Workshop concept, 16 December 2026.** Keep the continuous keel, captive ballast, fixed lid and +275 mm bulkhead. Use a side-loading dummy for the first mechanical trial. See the [HAB-01A fit check](#can-hab-01a-fit) before choosing optics. The larger pump, controller and specimen storage, if used, need their own removable tray. This is an installation study. It cannot be sent directly to a printer or used to cut the hull.

## What separates from the boat?

- H1 coordinates in mm, x forward, y port, z up. Centre the opening at x −55 and z −109. The 136 × 44 mm gold section follows the port waterlines. The trial 14 mm square optical window is centred at about y +58.2, 83.8 mm below upright water. Its material, optical path and field of view are open. Recheck immersion, aeration and response on both tacks with the actual load.
- The 166 × 64 mm blue surround replaces a local patch of the outer skin. The [H1 displacement solid](../H1/H1.sc) remains the mould reference. Do not add it as another physical body in this assembly. The rim is solid stock for shaping a composite return. Blend around the aperture and preserve the opposite skin. Final laminate offsets, joint radii, adhesive lands and the transition to the shell await detail design.
- A flat seat at y +44 has 0.4 mm nominal clearance around the face. The 100 × 22 × 42 mm block represents **92.4 mL of instrument space**, with 2 mm clearance on each side of the 104 × 26 mm recess. No instrument is selected. The surrounding pocket is allowed to wet. Seal the instrument separately. The outer seam is not the main hull seal.
- The 2.5 mm wall cup stays fixed even when disassembled. Prove the sealed 10 mm header independently. Only 3.25 mm remains between its end and the head envelope. That is a clash check, not evidence for plug engagement, wiring or bend clearance. Resolve an embedded contact or a separate cable route before machining. Any fluid line needs an independently sealed interface. No line into the ballast cell.
- The 155 × 64 mm dry bay is available from z −70 to the deck at +125. The trial model leaves 7 mm to the top of the surround. The bottom edge at −141 clears the upper limit of the 25 mm glass return by 5 mm. The insert bars have just **0.5 mm** nominal side clearance to the cup. Resolve adhesive, tolerance and reinforcement stacks before committing to tooling.

## Can HAB-01A fit?

**17 December 2026 · Keep F1 as a removable-panel and sealing fixture. Neither commercial optical package screened fits.** [HAB-01A](../../../../../models/science/wet-labs.sysml) specifies direct phycocyanin and chlorophyll fluorescence, turbidity, temperature and depth. It leaves the hardware open. A useful comparison needs all five channels, a valid sample volume and the same agreed depth band on both tacks. A pigment map alone cannot establish toxin concentration or species.

| Candidate and source | What it supplies | Fit or unresolved constraint |
| --- | --- | --- |
| [Chelsea TriLux](https://chelsea.co.uk/wp-content/uploads/2019/05/2400-025-SL-A-Trilux-Datasheet-2023-EN-1.pdf) | Choose the chlorophyll a, phycocyanin and turbidity variant. Ø26.5 × 140 mm including connector, 190 g in air, under 1 W at 12 V. | Too tall by 4.5 mm across the shoe and 29.3 mm longer than its entire 110.7 mm diagonal. Even the empty 104 × 26 × 52 recess has a diagonal of only 119.1 mm. |
| [Turner C-FLUOR](https://docs.turnerdesigns.com/t2/doc/brochures/S-0244.pdf) | Separate [optical channels](https://docs.turnerdesigns.com/t2/doc/spec-guides/998-2125.pdf) C, P and T. Each Ø22.3 × 132.4 mm using the published metric sizes. | One already exceeds the diagonal by 21.7 mm. Three require separate sight lines, timing and cleaning. |
| [Blue Robotics Celsius](https://bluerobotics.com/store/sensors-cameras/sensors/celsius-sensor-r1/) | Water temperature, M10 mounting with 10.2 mm through hole. | Needs its own wetted location, seal land, nut, wiring and response check near the optical volume. |
| [Blue Robotics Bar3XT](https://bluerobotics.com/store/sensors-cameras/sensors/barxt-extended-submersion-depth-pressure-sensors/) | Extended immersion pressure candidate, M10, 0.9 mm freshwater resolution. | Quoted accuracy equivalent to ±46 mm and total error band ±210 mm over 0–50 °C. Resolution alone cannot certify a 23 mm margin. Compare a calibrated differential reference and independent wetness detection. [Bar02](https://bluerobotics.com/store/sensors-cameras/sensors/bar-depth-pressure-sensor/) needs daily drying. |

Manufacturer data checked 17 December 2026. F1 has 42 mm of normal depth behind the seat, about 14 mm more to the outer surface at centre, and only one 14 mm square aperture. Removing a connector or using the whole face as a cavity would require new geometry. A custom head could keep the light sources, filters, detectors and baffles wet-side with remote processing. Require an optical layout, thermal isolation, sealed harness, dark and stray-light tests, inter-channel interference checks and a cleaning strategy before crediting fit. Do not assume that a production probe can see through a second window.

The [planning load](../../../../../models/science/budget.sysml) allows 1 kg installed wet and 3.33 Wh/day at the pack. A TriLux leaves 810 g for everything else. Four five-minute acquisitions alone use under 0.34 Wh/day at the probe input at the stated running power. Include stabilisation, conversion, controller, auxiliary sensors, cleanings, idle draw and any pumping at the pack. Include cable, mount, trapped water and fouling in the wet mass. Neither budget is closed.

## Does it stay underwater?

![Side view of the three positions on the unchanged H1 profile](../../../../../docs/figures/hab-positions.png)

The side view superposes alternatives. The green cylinder is a dimensional proxy. A real installation needs its own continuous fairing. The purple square marks a location on the outside of the closed keel, with no recess allowed into that cell.

[Calculation and input fingerprints](immersion.json) · [Reproduce the sweep](../../analysis/immersion.py) · [Boundary checks](../../tests/test_immersion.py)

I held the 19.986 kg H1 sail case at each heel in 5° steps to 60° either side. At each angle the intact hull settles and pitches to balance weight and longitudinal moment in 1,000 kg/m³ water. I used the same centred load, hull surface and zero wing buoyancy throughout. Doubling the mesh from 6 to 12 subdivisions per station interval changed the reported covers by at most 0.062 mm. That checks numerical sensitivity only. A new fairing changes displacement, mass and trim.

Signed vertical cover in mm, positive underwater. The F1 edge is the shallowest point on a 15 × 15 grid across the curved window. The aft disk uses the shallowest of 360 rim points. The sight trial extends the full F1 patch 50 mm straight outboard. This is an illustrative length, independent of any vendor optical specification.

| Port rises | F1 centre | F1 edge | F1 edge on opposite tack | F1 sight trial | Lower side edge | Aft disk either tack |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0° | 83.8 | 76.8 | 76.8 | 76.8 | 197.8 | 244.8 |
| 20° | 52.6 | 45.5 | 86.2 | 28.4 | 162.3 | 218.2 |
| 30° | 29.6 | 22.9 | 82.2 | −2.1 | 132.1 | 189.0 |
| 35° | 16.7 | 10.2 | 78.2 | −18.5 | 114.3 | 171.0 |
| 40° | 3.0 | −3.3 | 73.0 | −35.4 | 95.1 | 150.9 |
| 45° | −11.4 | −17.3 | 66.6 | −52.6 | 74.5 | 129.0 |
| 60° | −53.3 | −57.9 | 44.7 | −101.2 | 10.1 | 58.2 |

![Minimum cover against heel for three candidate instrument locations](../../../../../docs/figures/hab-immersion.png)

A local 25 mm fall at fixed attitude exposes the high edge even at 30°. At 45° the lower side window at z −230 has 74.5 mm, but only 39.1 mm remains at the outer end of the trial sight path. For a **50 mm local fall plus that 50 mm path**, the limiting side centre at x −55 is z −167 at 30°, −214 at 40° and −244 mm at 45° (rounded, zero residual margin). Each conflicts with the existing glass return or sealed cell. Simply sliding F1 down uses up its 5 mm rim clearance almost immediately. A downward-looking centreline disk at z −270 retains 79 mm after the same fall at 45°. An axial ray goes deeper, though the actual field and obstructions still need checking.

Those falls are imposed local offsets, without hull response. No speed-dependent water surface, pitch transients, entrained air, list, fouling, wave statistics or sampling availability is predicted. The observed quantity is the depth of the sampled water. A face covered by water can still be aerated, shaded or outside the prescribed layer.

## Which installation deserves a prototype?

| Alternative | Reason to try it | What could rule it out |
| --- | --- | --- |
| F1 custom optics with level sampling stops | Preserve the current receiver. Ease the sail and wait for stable wet readings at stations. | Custom optical validation and missed windows. Check whether drift during dwell still permits the transect. |
| Mirrored port and starboard heads | Select the deeper, valid head. At 45° the low edge has 67 mm. | Two bespoke heads, a second structural opening, doubled cleaning and a calibration step across a tack. Two opposing pockets need a fresh interference check. |
| Lower flush side head | A sealed external channel or locally wider fairing could give a direct view upstream of the trailing edge. | Requires a new contour. A hole through the bonded cell is excluded. Heel still changes the water layer and a commercial cylinder needs its own orientation and clearance. |
| Aft centreline, looking down | First direct-probe fixture. The two tacks agree. A commercial probe could come out sideways with the outer tail cover. | Test wake, bubbles, reflection from the keel, weed, drag and depth bias against clean water at equal depth. A bare exposed cylinder fails the smooth-profile intent. |
| Deep intake with a pumped dark cell | Separate sampling depth from instrument size. The 155 × 64 × 195 mm tray can take the bare TriLux vertically with 55 mm gross height left. | Optical cell, mated cable and purge space unproved. Check intake pressure and temperature, lag, particle recovery, carryover, bubbles, leaks and energy. Requires agreement on a different method before replacing direct HAB-01A. |
| Deployable reference probe | Lower to a specified depth at rest and compare layers independently of heel. | Retrieval failure, line snagging and motion. Use on a supervised fixture first. A retractable hull installation would need separate protection and verification. |

**Next experiment.** Compare a temporary aft fixture against a clean-water reference before choosing an onboard mount. Use a dummy Ø26.5 × 140 cylinder at x −285, y 0, z −270 to −130 mm. Its axis lies 30 mm behind the keel edge, leaving 16.75 mm between the bare body and that edge. Keep the tail outside the sealed wall, taper the joint into the existing profile, and carry the pigtail up externally to an isolated header above the lid. Check the actual mated connector and bend, load transfer into a permanent backing, removable cover and flush blank. Keep ballast and keel loads off the cover. Verify the steering sweep. Reject the tail if fairing or wake corrupts the sample. Compare a forward reference at matched depths and repeat across depth before spending effort on custom optics.

Agree the depth range and acceptable lost windows with the investigator first. A centred probe still moves vertically as heel changes. Measure both tacks, waves and tack transitions, including the recovery delay after ventilation. Record the surveyed pressure-port offset, surface pressure, attitude, independent wetness, optical quality, flow and time. Reject invalid intervals and preserve gaps by tack. Check against a fixed probe and discrete pigments. Re-run loading, flooded stability, righting and weed tests before adoption.

[SC-001, SC-015 through SC-019](../../../../../models/science/requirements.sysml) govern the campaign, exchange, identity, weed shedding, service and passive flotation. The alternatives leave the SysML carrier and SolidCraft surfaces unchanged. If the tail wins, revise the carrier, withdrawal and verification geometry together. A removable whole keel alone solves neither optical fit nor depth control.

## How the loads get around the opening

Continue glass fibres past the cutout in both longitudinal margins. Turn the laminate into a permanent closed perimeter and tie its ends into the floors at −155 and +45. Bond both cheeks and their feet into those floors. The CAD models bearing stock and nominal contacts. The narrow 3 mm webs locate the reinforcement. They cannot be credited alone for the bending strength. Detail corner radii, overlap, tapered local plies and shear transfer into the continuous shell. Inspect for peel and delamination, especially at the lower aft corner. Keep the cap and its bond independent of the flange. Ballast restraint must feed the fixed keel sides, never the instrument fasteners or the lid.

![F1 floor ties and the protected lower cell](../../../../../docs/figures/f1-support.png)

The head bears against the flat flange. Give transverse shear to fitted shoulders or keys after verifying tolerance. The 0.4 mm peripheral gap permits movement before bearing. Do not assume a slip-free joint by counting on friction. The current rectangular mouth and shoe are fit envelopes. Corner stress, interlayer failure, creep, corrosion, thread engagement and retention under impact remain open.

## Attachment comparison

Same shoulder, face, 120 × 28 mm screw spacing and service path. A **100 N outward pull 10 mm above the centre** is an illustrative disturbance. For equal axial stiffness and a rigid face, each incremental reaction is the direct share plus the moment times row height divided by the sum of squared row heights. This ignores preload, prying, bearing compliance, flexure, water impact and fatigue. The results are demands, never allowable loads.

| Geometry | Response to that pull | Service and decision |
| --- | --- | --- |
| Four recessed M3 surrogates | 42.9 N per upper screw, 7.1 N per lower screw | First fixture. Two separated clamp rows, four wells to restore and inspect. |
| Six, with another pair on centre | 34.5 N maximum, −1.2 N incremental reaction in the lower row | Negative means unloading. Contact or preload must resolve it. Try if the plate bows or retention tests require another pair. Six wells and tighter alignment. |
| Lower pair plus two plain upper locating pins | 2.4 N·m opening moment about the lower row before any shoulder reaction | Pins locate but do not hold the top down. Reject this version unless a positive upper hook or clamp is added. |

The four-screw CAD uses 3.4 mm clearance, 7 mm counterbores, a 4 mm bearing land, 16 mm under-head reach and a 13 mm blind insert envelope. The inner end has 1 mm axial allowance and 3 mm of backing stock. Real insert holes, torque, locking, driver access and the fastener head form need a coupon. The smooth cylinders represent nominal interfaces. Fit removable flush fillers to the wells and a conformal blank when the instrument is out. Those fillers and the blank remain to be detailed. Never claim weed shedding from an uncovered screw recess.

## Should the whole keel come off?

The [K0 and K1 trade](../K1/README.md) evaluates a separate blade and transferable ballast shoe with the lab moved aft. The following sensitivity applies to the F1 layout only.

A detachable lower keel would shorten the hull below the shoulder by up to 360 mm and allow separate handling of the 8 kg ballast. Its main benefit is transport. Workshop lab exchange needs neither feature. A joint at the shoulder would run directly through the present instrument region. A deeper separation would cross the sealed cell unless the joint and buoyancy arrangement were redesigned.

As a sensitivity case, apply a lateral 3 g acceleration to **only** the 8 kg ballast at its calculated centre. Its lever to the shoulder is 307 mm. That gives 235 N shear and 72.2 N·m bending. At an assumed 80 mm force separation that moment alone calls for an opposing pair of about 903 N each. One g gives one third of these loads. The integral keel also carries those forces. A removable one must transfer them across a repeatedly assembled joint. These values omit hydrodynamic loads, grounding, fatigue and torsion. [ISO 12215-9:2026](https://www.iso.org/standard/85208.html) identifies appendage and attachment load cases for further review. No design load or compliance is claimed here.

If one-person handling fails, compare a cradle and detachable dry equipment with a tapered keyed keel socket, broad floor backing, captive independent retention and two permanently closed halves. Move the lab clear of that joint. Check the assembled path under SC-017, test fit under dirt and wear, ground-load the socket and repeat intact, flooded and inversion studies. A separable keel is a trade option only. No release latch or detachable ballast has been added.

## Budget and next evidence

The fixed stock has a volume equivalent to 209.8 g of solid PET-G at the C1 density. About 110 g of that is the bond rim. C1 has only 104.0 g unallocated for **all** remaining printed structure. Even with the entire rim excluded, 99.8 g remains. Use the actual cured shell replacement mass minus displaced skin, assign inserts to hardware and seals and bonds to their own lines. Count the removable face, wet head, dry tray contents, hardware specific to the lab, cables and trapped water once against the installed lab. The face alone would be about 109 g as solid PET-G. The sensor block is empty reserved space. The 19.99 kg H1 case remains a reference load.

For an illustrative 200 g of the existing lab allowance moved from centreline to the window, the linear small-angle estimate is about 0.71° of port list at the H1 initial stability. It assumes unchanged vertical centre and ignores the wet pocket. The nominal socket encloses 140.6 mL before inserting the head. Weigh wet and dry, check the actual displaced volume and compensate transverse moment before relying on the righting results.

## Reproduce

Run the standard model preparation, then use a new review directory.

```sh
uv run python -m tools.boat_analysis.geometry.fairing build/analysis/SC-01/F1
uv run python -m projects.vessel.assembly.analysis.fairing build/analysis/SC-01/F1
uv run python -m projects.vessel.assembly.analysis.immersion build/analysis/SC-01/immersion
```

[Generator](../../../../../tools/boat_analysis/geometry/fairing.py) · [Model and geometry tests](../../tests/test_fairing.py) · [Water and workshop trials](../../../../../docs/validation-plan.md#can-two-labs-share-the-same-boat)

The third command generates the immersion data and two figures independently of SolidCraft. The first command rebuilds five SolidCraft timelines, STEP exports, meshes and comparison records. The second uses the sailing replay bundle to make a local Explore.html. The native bore, pilot, counterbore, screw and head diameters follow parameters. Regenerate the remaining dimensions and waterlines from SysML. Keep the H1 station datum fixed. The installed and pulled endpoints have separate interference checks. The reviewer slider interpolates straight withdrawal after screw removal. No harness sweep, insert pull-out or sealed installation has been verified.

The local fit model and full C1 fit have different purposes. The 60 bodies of F1-C1 include the two pump keep-outs, dry tray volume and head envelope. Native and STEP volumes agree within the generator tolerance. Sampled outboard deviations from the numerical H1 skin reach about 0.13 mm at the rim. This is a one-sided mesh comparison, not a gap or surface-finish guarantee. Fit against measured finished parts before choosing the reveal.
