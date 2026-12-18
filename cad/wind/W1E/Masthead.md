# W1 Rev E • fixed masthead trial

I would build the **29 mm** version first unless a short-gap test succeeds. Both [SolidCraft configurations](W1E-Masthead.sc) retain the 43 mm head, the 30 mm mounting circle, vertical 10 mm transducers, 3 mm center obstruction, 42 mm flat mirror and existing electronics. Each setting specifies different cut lengths for a permanent assembly. Use the [adjustable fixture](Mechanical.md) for experiments.

![Masthead section](W1E-Mast-Section.png)

[29 mm STEP](W1E-Mast-29.step) · [24 mm STEP](W1E-Mast-24.step) · [Section PDF](W1E-Mast-Section.pdf) · [Fit record](W1E-Mast-Fit.json) · [Gap calculations](W1E-Mast-Gaps.csv)

## How small can the gap be?

The [Calypso Wired Mini drawing](https://www.calypsoinstruments.com/web/content/62188) gives 43 mm diameter and 47 mm height. I could not establish its acoustic gap from those external dimensions. Rev E measures 21.1 mm from the lid to the faces. The 24 mm version spans 47.1 mm from lid to mirror underside, **65.1 mm including the rigid foot**, and 78.1 mm to the end of the flex tail. At 29 mm those dimensions are 52.1, 70.1 and 83.1 mm. The modeled cable stub adds another 3 mm. A recessed mast socket could hide part of the foot.

The [Manorshi MSW-A1040H07TR](https://www.manorshi.com/40khz-Wire-Type-Waterproof-Ultrasonic-Sensor-Transmitter-And-Receiver-pd43054376.html) specifies 60° ±15° directivity at −6 dB. I treated that as the full width. The narrow end is only ±22.5°. Response rolls off beyond the axis and loss at the two ends compounds. Even a ray inside the quoted angle can have inadequate amplitude.

| Face gap | Nominal ray | Stressed ray | Full width needed with 1° additional tilt | Arrival | Overlap with 8 cycles |
|---:|---:|---:|---:|---:|---:|
| 29 mm | 20.09° | 21.64° | 45.3° | 180 µs | 20 µs |
| 27 mm | 21.45° | 23.13° | 48.3° | 169 µs | 31 µs |
| 24 mm | 23.84° | 25.78° | 53.6° | 153 µs | 47 µs |
| 22 mm | 25.74° | 27.87° | 57.7° | 142 µs | 58 µs |
| 20 mm | 27.94° | 30.31° | 62.6° | 132 µs | 68 µs |

For the 21.21 mm chord the ray angle is atan(chord / (2 × gap)). The stressed column adds 1 mm of chord and subtracts 1 mm of gap. One more degree of alignment error is an illustrative stress, not a measured tolerance. Even 29 mm has only 0.86° spare on the narrowest specification. At 24 mm screen for at least 54° installed full width in both relevant azimuths, then check the actual two-ended signal. The simple model uses 343 m/s and 40 kHz. The horizontal chord stays fixed, so the first-order reciprocal slope stays about 0.361 µs per m/s in uniform flow. Actual timing precision can deteriorate if signal level or flow quality falls.

A radial tilt aims between the two neighbors. At 24 mm a 5° inward cant would reduce the stressed angle to about 22.50° before alignment error. It also pushes the rear of each 7 mm can roughly 0.61 mm outward, consuming most of the 0.85 mm outer web before accommodating a tilted boot. I retained straight sockets. Shrinking the mounting circle would sacrifice post clearance and wind sensitivity. Shortening the gap alone preserves center-ray post clearance, while the finite beam still illuminates the post. Wake, splash, mirror films, clipping and electrical feedthrough remain possible limits.

## Mechanical load path

* Turn the mirror and Ø14 foot as one part. The mirror has no sliding hub. The hollow tie passes through the housing, Ø3 × 2.45 spacer and Ø2.5 seat holes. Its two Ø3.6 formed ends overlap each seat by 0.55 mm radially. The sleeve defines the separation in compression and the heads prevent axial separation. The tie has a 2.4 mm OD and 1.8 mm clear bore. Allow forming stock beyond the finished dimensions. Flat 0.25 mm heads in the model represent the installed envelope. Develop the actual flare radii, grip length and setting force on coupons and check for cracking or bore collapse.
* One possible first article uses a machined polymer cup, compliant silicone boots, a corrosion-resistant ductile tubular eyelet, a compatible sleeve and a smooth, hard-coated metal reflector. Qualify corrosion isolation, material compatibility, thermal expansion, creep and UV exposure. A thin bonded interface at the sleeve ends is intended to resist twisting. The axial capture does not key azimuth. Mark the A datum and check rotational slip after temperature and vibration cycling.
* Clamp the lower cylindrical foot using a matching split socket clear of the mirror, cable and boot. The external bracket is outside this design. Check local crushing of the 2 mm hub wall and bending at the post. The hardware and assembly process have no supplier quote. Do not transfer the bench cost or power estimate as a masthead qualification.

## Seals and strain relief

1. Fit the four flush Ø10 × 7 cans in Ø11 isolation boots. The Ø11.3 ports allow a 0.15 mm radial compliant bond. Fill the rear lead ports around the leads. Keep all compounds off the diaphragms and verify that the mount does not damp the return. The carrier and upper wall are one cup, removing the deck seam.
2. In a parallel fixture, place the factory head inside the upper well. Form the lower end from below through the Ø8 opening with a supported mandrel **before threading wires**. Check mirror runout, gap at all quadrants, alignment and free bore. Seal the seat and sleeve interfaces against capillary entry. The sleeve is the stop, so avoid trapped adhesive thickness on the bearing faces.
3. Use a round Ø4 jacketed cable with four insulated cores up to the modeled 0.60 mm OD. The square bundle fits a 1.8 mm bore with only about 0.12 mm radial reserve in the illustrated position. Check actual cable build, voltage drop, bend radius and service pull. Fit the Ø6.6 × 5 jacket crimp before insertion, keeping its OD below the Ø8 throat. Thread the cores without dragging a splice through the tie. The model stops at Z = 10 mm inside the chamber. Provide slack and route to J1 below the board. The upper tails, piezo leads and solder joints are outside the solids.
4. Jig the jacket tip 7 mm below the mirror face. The crimp occupies depths 9–14 mm. Backfill around the individual wires, flange and crimp with a compatible low-shrink dielectric compound. The Ø10 cavity transitions to an Ø8 exit, mechanically trapping the plug. Inject from the deepest point with an air escape path and verify fill on a sectioned sample. The jacket transfers load through its crimp to that shoulder. The Ø10-to-5.6 flexible tail extends 13 mm past the foot to spread bending. Neither adhesive nor a bare wire splice should carry cable tension.
5. Fill the upper well and seal along the cores at both tube ends. Use blocked cable or validated strand sealing if water can enter from the far end. The solid potting volumes represent cured envelopes. Confirm adhesion, cure, voids, flex and lack of wick paths. Retain the board on four insulating feet. After testing, bond the lid into a continuous 0.4 mm axial and radial lap seal. Close dry and check pressure cycling and condensation. Opening the cover requires cutting and restoring the seal.

## Tests before committing to 24 mm

Use the [5 mm SolidCraft gauge](W1E-5mm-gauge.sc) or [gauge STEP](W1E-5mm-gauge.step) on the loose bench fixture only. The 33 mm hard stop minus the 5 mm fork gives 28 mm. Stack the original 4 mm fork with it for 24 mm. Measure actual gap and parallelism each time. The gauge stack is a dimensional proposal. The fork stack and motion were not collision-tested.

Compare both adjacent channels on every shot at 29/33 and 24/28 mm. The predicted shifts are 22.06 and 21.59 µs. Begin with disabled PWM drive, then driven 2 nF dummies, mounted elements without a mirror, and the mirror with and without the support. Repeat 4, 5 and 8 cycles. At 24 mm a five-cycle drive ends 28 µs before nominal arrival, but piezo ringdown may persist and a short burst may be weak. Compare full records under swapped channels, quiet and reversed flow, spray and wet surfaces. Check for a stable moving arrival separate from stationary leakage and measure timing scatter and energy. Move to 24 mm only if both neighbors remain usable across elements and conditions.

SolidCraft found 144 closed solids, zero interferences, zero unchecked pairs and no timeline errors at each gap. Each includes 104 component envelopes and the twelve PCB wire holes. These checks are nominal geometry. Test axial pull, torque, cable pull and repeated flex, vibration, leak paths, thermal shock, salt and long-term UV before mast installation. Recheck the gap and returns after each exposure. No water-ingress rating, structural capacity or installed wind accuracy has been demonstrated.
