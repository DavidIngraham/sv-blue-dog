# W1 Rev F wind head

43 mm masthead • 40 mm PCB • 16 December 2026 • first-article candidate

## Fixed wing-tip assembly

Use [W1F-Tip.sc](W1F-Tip.sc) or [W1F-Tip.step](W1F-Tip.step) for the production candidate. The [fit record](W1F-Tip.json) includes the five transition profiles in mm. The fixed 29 mm assembly has a captured spacer and a bonded socket. There is no telescoping adjustment or gap selector. Keep the [adjustable Rev E fixture](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/Mechanical.md) for echo calibration before final assembly.

The origin is on the shaft at the transducer faces. Align X with the wing chord, Y toward A and Z up. The H1 crescent lands at −91 mm, the mirror underside at −31 mm and the reflecting face at −29 mm. The cap blends over 60 mm into the 42 mm mirror. The 14 mm foot seats in a 14.3 mm bore with a shoulder and 10.6 mm tail passage. Bond the 18 mm insert into its 18.2 mm pocket using an alignment jig. The round socket relies on the bond for angular retention.

The transition body reserves about 398 cm³ for a shaped lightweight core. Do not infer printed mass from the default CAD material. Skin, bond strength, cable extension into the spar, strain relief, sealing, rotational slip and finished balance need physical checks. The existing rig mass and aerodynamic polar remain provisional.

Run `uv run python -m projects.vessel.sensors.wind.analysis.down.masthead` from the prepared root with SolidCraft installed. The generator uses the [fixed 29 mm interface](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/Masthead.md), checks all twelve J1–J5 pad coordinates, retains the common board outline and holes and replaces Rev E component placements with the [Rev F populated envelope](Envelope.json). The 43 closed bodies survive native and STEP reload with matching volumes. The interference check covers the new parts against retained hardware. Verify actual component and wire clearances before fabrication.

Use the [KiCad project](W1F_Wind.kicad_pro), [schematic](W1-Schematic.pdf) and [board view](W1-Front.png). The [physical pad map](Pads.csv) has coordinates in mm from the upper left of the board bounding square. Use the Rev F positions for probing. J1 through J5 retain their Rev E positions and assignments. The [frame](W1-Frame.csv) still describes four bursts and two simultaneous receive channels.

## Layout and bench identification

[Front locator and probe key](W1-Locator.pdf) · [Rear legend and logo](W1-Rear.png)

Read the locator from the component side with A at the top. The rear view reverses left and right. P identifies the square land on each isolated pair. M is the other terminal. RX and TX are named at the board. Use the current pad map for fixtures, especially TP6, TP9, TP12, TP22 and TP25–27.

The rear artwork is a dog profile based on the supplied photographs, with waves and a north star in white silkscreen. Keep the green mask for the Economy quote. Via openings can interrupt the white fill. Check ink continuity, especially the small eye and ear details, on a first article. The [JLCPCB process table](https://jlcpcb.com/capabilities/pcb-capabilities) gives 1 mm text height, 0.15 mm line width and 0.15 mm pad clearance for the legend. The board checks the 0.15 mm clearance. [KiCad library conventions](https://klc.kicad.org/) informed the pin-one and orientation cues. Keeping the wordmark horizontal and placing the dense reference key on a separate sheet are choices for readability.

The board retains both inner planes, the connector positions and all 48 front probes. [SWD1](../../../../../test_equipment/swd_jig/cad/SWD.md) adds six rear contacts for the shared keyed probe. Program before installing the transducers. The new routing totals 2,971.9 mm of trace and 448 vias. The schematic and populated BOM are unchanged. Use the new placement file and pin-one map together. D4 has rotated and several probe locations changed.

Following [TI layout guidance, section 4.5](https://www.ti.com/lit/an/swra640h/swra640h.pdf), the driver and first receive selector now have [short top-side bypass routes](Bypass.csv). C30 to U6 measures 1.73 mm along the trace centerline and C14 to U2 measures 1.69 mm. Their ground pads each have a 0.5 mm connection to a ground via. C16 to U3 is 1.59 mm and C10 to U1 VDDA is 1.67 mm. C32 to U7 still takes a 5.68 mm route around other pins despite 1.90 mm pad spacing. Verify rail bounce at the IC pins during transmit.

The [JLC geometry report](JLC-layout.json) supplements [project rules](W1F_Wind.kicad_dru). The closest front legend to a mask opening measures 0.165 mm at U5 and TP19. The narrowest front mask web measures 0.20 mm. The 0.10 mm tracks and 0.20 mm via drills need review in CAM. Check U5 pin 1 and the bare U9 option on the actual board.

## First-article build controls

Use the [export audit and file hashes](Fabrication.json). It compares all 333 top paste flashes, both mask layers, 448 via drills and twelve plated contacts to the board. It checks the BOM and placement set, position, side and KiCad rotation. The [26 public supplier listings](Assembly-options.csv) showed Economic SMT eligibility on 16 December 2026. Stock, production yield and actual machine rotations remain unconfirmed.

1. Quote as a single round 40 mm PCB, standard four-layer FR4 stack, 1.6 mm, green mask, white silkscreen, tented vias, top-only Economy. Select lead-free finish and keep the 0.20 mm drill / 0.45 mm via geometry. See [PCB limits](https://jlcpcb.com/capabilities/pcb-capabilities) and [assembly limits](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Keep any supplier order marking off the logo and pads.
2. Before ordering, overlay the placement preview and board. Check the 20 polarized devices against Pin-one.csv including D4, U6 and pin 1 on each mux. Resolve stock issues by exact code. Leave the compass group, all probes and wire holes unpopulated. The [CPL](JLC-CPL.csv) uses the same origin as the Gerbers, with the board center at X 120 and Y −95 mm.
3. Inspect the first assembly before connecting transducers. Check resistance from each rail to ground, boot straps, the three zero-ohm measurement links and all four isolated pairs. Bring up from a current-limited regulated 5 V source, confirm V33 and switched AV33, verify SWD and keep the buffer disabled until the controls are configured.
4. Before a production lot, demonstrate the two moving returns and channel swap below. Record actual 1 Hz power, calibration, wind accuracy, wet performance and cable and enclosure checks. No hardware, firmware or environmental acceptance is implied by the file checks.

## Build wind only

Use the [bench firmware and capture procedure](../../firmware/README.md) for the moving-reflector and channel-swap checks. Only synthetic inputs have been exercised.

Use the [Gerbers and drill](JLC-Gerbers.zip), [BOM](JLC-BOM.csv) and [placement file](JLC-CPL.csv) together for an Economy quote. Specify four layers, 1.6 mm, green, top side assembly. The 104 fitted parts have 333 stencil apertures by pad count. The [five empty footprints](DNP.csv) have exposed copper with solder mask openings and no paste. Keep all five empty. The board carries no IMU, shield or additional cable. Inspect [pin one](Pin-one.csv), rotations, stock, assembly class and process limits in the supplier preview before any order. No supplier submission or fabrication release.

The [cost scenarios](After-layout.csv) reuse the Rev E catalog and purchasing assumptions. With the minimum buy of 50 Manorshi elements the estimate including freight, 35% import scenario and 20% reserve is $110.04 per head for five or $86.54 for ten. Mechanical allowances remain provisional. The empty option adds no purchased parts or active sensor current. Measure total input energy through R1 over repeated one-second frames. The 5 mW allocation remains provisional.

## Compass fallback

Test the hull compass first with real actuator and cable currents across operating states. If it fails the heading requirement, evaluate the masthead option before sealing the cover. U9 is 14.7 mm from the board center on the J3 side. Nearby electronics and transducer hardware still require an installed bias check.

| Ref | Optional fit | Function |
|---|---|---|
| U9 | QMC5883P, 3 mm LGA16 | 3.3 V three-axis magnetic field sensor |
| R90, R91 | 4.7 kΩ, 0402 | SCL and SDA pull-ups |
| C93 | 100 nF, 0402 | VDD bypass |
| C94 | 4.7 µF low ESR ceramic, 0603 | Pin 10 reservoir to ground |

The [QST data sheet](https://www.qstcorp.com/upload/pdf/202512/13-52-19%20QMC5883P%20Datasheet%20Rev.E.pdf) figures 6 and 7 define the circuit and land geometry. Check capacitance under bias and confirm the exact ordering code before populating. The footprint commits to this pinout. Another sensor can require a board revision. Use local paste and controlled reflow for retrofit, or restore those paste apertures and amend both assembly files for a new production variant.

Keep PB10, PB11 and PB12 analog with pulls disabled for the wind-only build. For evaluation implement software open-drain I²C on PB10 and PB11, initially at 100 kHz. Poll U9 at seven-bit address 0x2C. Reserve PB12 at TP49 for a future interrupt-capable device. No wind signal changed pins. Schedule magnetic conversions and bus activity outside wind acquisition. Compare idle and loaded readings across headings, heel, TX states and cable loads. Apply installed hard-iron and soft-iron calibration. Use time-aligned hull tilt transformed into the head frame. Verify mast flex, twist and any wing rotation before deriving hull heading.

## Feedthrough and shield decision

At 29 mm the nominal reflected arrival is about 180 µs into a 200 µs burst. The piezo terminals connect through resistors to the receiver switches even during transmit. Off-channel switch coupling, shared supplies, PCB traces, the harness and mechanical ringing all deserve tests. An enclosure over both circuits leaves the two circuits together. A grounded partition can reduce electric-field coupling through air. It cannot remove conducted feedthrough or acoustic ringing. Steel can distort the compass field. [NXP AN4247](https://www.nxp.com/assets/documents/data/en/application-notes/AN4247.pdf) recommends separation even from low-permeability shields.

1. Record both receivers, REF and the supply rails with PWM active and RUN low. Repeat with the driver enabled into electrically representative dummy loads. Keep the probes fixed and use short ground connections.
2. With dummy loads, alternate an insulated grounded copper partition between driver and receiver in and out. Avoid contact with the piezo nodes. Compare peak residual, clipping recovery and waveform in the arrival window. Repeat with the cable in its installed position.
3. Repeat with mounted elements and no mirror, then move the mirror from 29 to 33 mm. Look for both arrivals to shift by about 22 µs. Check timing bias and scatter with and without the partition and with receiver assignments swapped.
4. Pursue a permanent low-permeability shield only if the partition gives a repeatable improvement in timing or prevents clipping. Recheck magnetic heading, lid clearance, probe access and assembly cost at that point.

[Trace proximity](Proximity.csv) screens same-layer centerlines on the two revisions. The selected transmit nets are PWMA/B, DRIVE_A/B, OUTP/M and TXP/M. The 0.5 mm window is a diagnostic choice. It excludes vias, pads, switched port branches, planes and wires. Rev E has 20.82 mm inside that window. Rev F increased from 7.95 mm to 10.99 mm after the bypass changes. The largest contribution is 3.88 mm on MUX_B near PWMB. Compare TP10 and TP40 for synchronous pickup with dummy loads. Length inside the window cannot predict gain or timing error.

## Evidence and limits

[Electrical checks](Checks.json) cover the numbered terminals, board, stencil and local project. [Route lengths](Routing.csv) are summed copper. [Envelope](Envelope.json) compares the populated KiCad mesh with the existing Rev E fixed masthead cavity. Nominal board-to-lid space above the tallest fitted model is 1.755 mm. The Rev E SolidCraft models and interference records still describe their original placement. Verify wire bends, board support, seals and strain relief on the actual assembly. On-board firmware operation, measured heading, wind accuracy, power and environmental qualification remain open.



