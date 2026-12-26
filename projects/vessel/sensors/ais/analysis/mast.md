# Can the AIS antenna and both receivers share a mast board?

This installation study compares dual Si4362 boards. The [selected N1](../cad/n1/README.md) uses a wire dipole and a four-wire harness. Its fit and reception need separate measurements.

**I would print two removable equipment bays into the wing on opposite sides of the spar.** Start with a 600 × 24 mm vertical AIS board and compare it with a wire dipole clipped into the ribs. Keep the LTE modem and ExpressLRS (ELRS) equipment on a separate carrier. This arrangement leaves the spar bore free and lets me change antennas without opening the glass skin.

## Where could the boards go?

![Edge-on AIS board and separate communications tray with installation allowances](../../../../../docs/figures/ais-wing-section.png)

The [IC-01 sizing wing](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/archive/gorge/ic01.sysml) is 413 mm across and 968 mm tall. Measure along the chord from edge A, with the spar station at 216.5 mm. The [W1 layout](../cad/wing/README.md) puts AIS at 60 mm and the communications carrier at 326 mm. Their centers are **266 mm apart** along the chord. The solid shapes represent populated envelopes and the dashed boxes include 3 mm per face for walls, skin and clearance. Check rib passages, bearings and the mated connector before freezing the print.

| Bay | Populated width by depth, mm | With allowance, mm | Gross depth available, mm | Center above chord, mm |
| --- | --- | --- | ---: | ---: |
| AIS rotated 90 degrees | 10 by 24 | 16 by 30 | 32.3 | 27.4 |
| LTE and ELRS trial | 60 by 15 | 66 by 21 | 23.5 | 33.7 |

Scanning in 1 mm steps gives the outermost centers at 55 and 331 mm. I moved both inward 5 mm to leave about 2 mm additional total depth per slot. This trades 10 mm of separation for assembly margin. The communications stack is an assumption pending hardware selection.

* **AIS bay.** Print aligned guides through the wing segments with a removable root cover, strain relief and a tip stop that allows expansion. Start the board near the root with the populated end down. Leave the upper trace clear of wiring and fasteners. The 600 mm board leaves 368 mm total span for positioning, joints and closures. Slide it higher only if reception justifies the longer cable and extra overturning moment.
* **Alternative using the print itself.** Retain two replaceable 445 mm wire or foil arms in a vertical channel with a balanced feed at midspan. The 910 mm reference envelope leaves just 58 mm total for both ends and any additional joint clearance. Route a choked feed sideways toward the spar before descending to a compact receiver. Measure feed loss and cable currents. This saves long rigid laminate but gives up the single-board assembly. Use the loaded 450 mm carrier if internal obstructions rule out both straight runs.
* **Communications bay.** Mount heavier parts low. The original tray assumed a SIM7080G HAT. Recheck the [selected SARA-R510S-01B carrier and separate FXUB63 antenna](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/configurations/installation-shared.sysml) against that envelope. Keep an independent path for modem update and recovery. Provide separate antenna pockets near edge B at different heights, away from the AIS feed. Check actual connector and cable bends with the modules installed. ELRS hardware, band, antenna, mass and duty cycle remain open. A shared custom board would need a new power and packaging estimate.

The AIS center is 156.5 mm from the spar station and the communications center is 109.5 mm away. Check the signed mass moments, rotating inertia, righting and drive loads with the actual trays. Route independently filtered power branches and paired returns toward the pivot. Exercise full travel, monitor both STM32 streams and check the consequence of losing all links through one connector.

## Can the AIS strip turn edge-on?

W1 turns the strip a quarter turn around the vertical radiator. The 16 by 30 mm slot replaces a 30 by 16 mm flat slot. A flat strip could approach within 39 mm of edge A in the same scan. The edge-on choice keeps the chordwise cut narrow. Measure both orientations with the real harness if the installed antenna detunes.

## Will the radios interfere?

Give the spar no shielding credit. The 266 mm center spacing is about 0.14 wavelength at AIS. Board spacing alone cannot establish antenna isolation. Test with the finished spar, wet and dry skins and harness in place. The [ELRS receiver can transmit telemetry](https://www.expresslrs.org/quick-start/transmitters/lua-howto/). Include startup and reconnect as well as steady operation.

1. Measure the incident level for the same valid-packet fraction on each AIS channel with both other radios off. Sweep wing angle and repeat with both channels occupied.
2. Repeat with LTE attaching and uploading, ELRS receiving with telemetry disabled, ELRS sending telemetry, then both links active. Record the increase in required signal in dB, longest report gap, track continuity, ELRS link quality, modem resets and rail dips. Repeat with separate bench supplies to isolate shared power effects.
3. Compare passive and amplified paths under the worst combination. If transmit bursts dominate, try moving the antenna pockets and improving filtering before adding gain. Compare against a hull radio carrier if simultaneous service fails. Do not rely on silencing the control link.

Run `python -m projects.vessel.sensors.ais.analysis.wing` for the [section calculation](wing.py). It uses the archived profile through the vessel geometry library and writes the drawing, dimensions, source hashes and pinned revision under `build/analysis/ais/wing`. The following antenna results remain free-space estimates.

![Straight and coil-loaded receiver boards, with the modeled sensitivity penalty for shortening the antenna](../../../../../docs/figures/ais-mast.png)

## One board with two electrically different regions

Read the drawing from the mast tip toward the hull. The straight version leaves 10 mm at the tip, then 400 mm of radiator, a feed boundary, 180 mm of receiver and return conductor, and 10 mm at the foot. The lower copper is the counterpoise, the other side of the antenna. Its outline and attached cable affect reception. The 24 mm width is a proposed envelope. Even the bare cross-section needs over 24 mm of circular bore before component height, guides, coating, vibration clearance and installation tolerances.

* **Tip and feed.** Start with a straight trim-capable copper strip. Keep all other layers clear under it. Provide a removable feed link, a calibrated test connection and a tunable matching network at the boundary. The tuning network transforms the antenna to 50 Ω. Retain the [receiver's](../cad/README.md) ESD protection, preselector, optional gain position, splitter and separate differential matches. Disconnect the test lead for installed reception checks.
* **Receiver region.** Place the splitter and both Si4362 paths close to the feed, with continuous local ground and separate crystal and bypass loops. Keep the buck converter and digital connector at the foot. Keep the existing vessel STM32 in the hull. A single receiver board removes the antenna coax but moves SPI, two independent clocks, data, reset and interrupt signals up the mast. Test a removable harness with interleaved returns, source damping and provision for common-mode suppression. Verify timing, RF pickup, flex life at full rotation and shutdown behavior. Any added line drivers consume part of the 150 mW budget.
* **Shorter assembly.** The 450 mm version has 160 mm of return conductor and 270 mm of driven length. The latter comprises a 20 mm neck, a 120 mm winding and a 130 mm tip. A 12 mm mean-diameter coil of 1 mm wire has a 13 mm outer diameter. Give it a nonconductive cradle or slotted carrier. The model puts the winding on axis, so fitting it above a flat board changes the geometry. An air winding, a light plastic mandrel and potting have different dielectric loading. Tune the actual assembly.

The drawing is a proposed partition, not a routed board. The reference SMA input and bench header remain in KiCad revision A. A practical first article can separate the antenna test piece from the populated receiver at a controlled 50 Ω interface. Use the same populated receiver for every test piece before integrating the winning pattern.

## Custom geometry screen

The [study inputs](mast.sysml) extend the existing [receiver calculation](README.md). I solved 19 free-space wire geometries. The table uses equivalent incident power at a co-polar isotropic antenna in the horizontal plane. More negative values indicate better modeled sensitivity. Each geometry gets one match at 162 MHz, held fixed across both channels. The amplified case uses the 12 dB gain, 2.1 dB noise figure hypothesis. It adds 8.25 mW on the rail or 0.22 Wh/day at the assumed conversion efficiency. No passive radiator draws supply current.

| Proposed envelope and radiator | Blank g | Passive threshold dBm | With gain dBm | Interpretation |
| --- | ---: | ---: | ---: | --- |
| 910 mm, balanced 445 + 445 mm arms | 32.3 | −113.4 | −119.7 | Benchmark. Center feed and harness need isolation |
| 600 mm, 400 + 180 mm straight | 21.3 | −111.6 | −118.0 | First choice for a clear mast |
| 450 mm, 270 + 160 mm straight | 16.0 | −109.4 | −115.7 | Simple fallback and winding control |
| 450 mm, 20-step planar meander and tip | 16.0 | −109.6 | −116.0 | Only 0.3 dB better than straight |
| 450 mm, 20-turn winding and tip | 16.0 | −111.3 | −117.7 | Less sensitive to discretization than 26 turns |
| 450 mm, 26-turn winding and tip | 16.0 | −112.8 | −119.1 | Promising after tuning, uncertain with fixed components |
| 300 mm, 140 + 140 mm straight | 10.7 | −105.0 | −111.4 | High matching loss |
| 300 mm, 12-step planar meander | 10.7 | −106.1 | −112.5 | Compact flat alternative |
| 300 mm, 16-turn winding | 10.7 | −107.1 | −113.5 | Needs radial clearance |
| 200 mm, 50 + 130 mm straight | 7.1 | −99.2 | −105.6 | Short reference only |

Values are for 161.975 MHz. Differences between the two modeled frequencies are below 0.1 dB. Tenths distinguish calculations, not measurement accuracy. The bare-laminate estimate assumes 0.8 mm thickness and 1.85 g/cm³. Exclude copper, components, antenna wire, guides, coating, sealing and harness from those numbers. A 26-turn winding alone uses roughly a metre of wire, about 7 g for solid 1 mm copper. The 450 mm assembly could therefore weigh more than the 600 mm printed one. The [200 g installed allowance](../../../../../models/configurations/ais.sysml) covers the entire installation. Weigh it and measure center of gravity before changing the righting model. Obtain panel-yield and assembly quotes for the long strip. A short rigid board with a bonded wire or flex tail can preserve the electrical length at lower rigid-board area.

The 600 mm straight surrogate needed about 467 Ω series inductive reactance, equivalent to roughly 459 nH at 162 MHz. The 450 mm straight case needed about 674 nH. Check real component impedance, self-resonance and quality factor before assuming either match is practical. In the 600 mm case changing assumed inductor quality factor from 25 to 80 changed realized gain by about 1.6 dB. A wider printed arm, capacitive end loading or a tapered flex tip could change the impedance enough to merit a second iteration.

## Commercial coils and core choices

| Option | Evidence and physical implications | Test priority |
| --- | --- | --- |
| Two [Taoglas HA.10.A](https://www.taoglas.com/product/ha-10-169mhz340mhz-helical-antenna-169mhz-when-2-are-in-parallel/) elements | The 169 MHz layout joins the far ends with copper and feeds one near end. Each spring is 25.5 × Ø2.8 mm. [DigiKey](https://www.digikey.com/en/products/detail/taoglas-limited/HA-10-A/5034723) listed $1.34 each, about $2.68 per pair before matching and assembly. | Test [F3](../cad/foil/README.md) against F2 with the same cable and both radio channels |
| Pair of [Linx ANT-315-HETH](https://www.digikey.com/en/products/detail/te-connectivity-linx/ANT-315-HETH/670146) | [TI DN031, board 14, pp. 31 and 40](https://www.ti.com/lit/an/swra328/swra328.pdf) reports 6.89% efficiency at 169 MHz on a 45 × 95 mm board with 43 × 63 mm ground. | Independent measured reference. The result belongs to that assembly, not the Taoglas pair or our board |
| Custom air-core or plastic-supported helix | Pitch, diameter, winding length and straight tip can be tuned separately. A former improves repeatability but changes capacitance. | Try 20, 24 and 26 turns with the actual sleeve. Check wet shift and movement |
| Ferrite rod or magnetic-core coil | [Fair-Rite 67](https://fair-rite.com/67-material-data-sheet/) lists antenna and high-Q uses up to 50 MHz. A vertical magnetic rod also couples poorly to the horizontal magnetic field of a vertically polarized wave traveling horizontally. | Defer without measured VHF complex permeability, loss and a workable orientation |
| Ceramic or dielectric-loaded element | A high-permittivity core can shrink a resonator. No verified 162 MHz efficiency or applicable ground geometry is available for this envelope. | Request installed data before assigning gain, cost or bandwidth |
| Commercial external AIS reference | [Shakespeare 5215-AIS](https://shakespeare-marine.com/wp-content/uploads/2023/01/5215-AIS.pdf) is a 36-inch end-fed half wave. | Use as an outdoor comparison if available. Its mount and feed are separate installation burdens |

The [Taoglas data sheet](https://cdn.taoglas.com/datasheets/HA.10.A.pdf) shows roughly 160 × 81 and 80 × 159 mm boards. Layout A clears 32.3 × 16.3 mm on every layer. Layout B calls for 50 mm clearance. The layouts even use different matching inductances. Their ground geometry cannot be inferred from the coil length. Moving from 169 to 162 MHz is a 4.1% frequency reduction. The [routed prototypes](../cad/folded/README.md) adapt layout A to 24 mm width. The [installed screen](counterpoise.md) recommends measuring the 115.5 and 136.5 mm returns in the actual wing. Do not assign a 162 MHz efficiency to the pair from a return-loss curve. The custom winding sweep below is unrelated to the internal geometry of these parts.

## Scope and numerical checks

[NEC2C](https://packages.ubuntu.com/noble/nec2c) solves thin conductors in free space. The [driver](mast.py) represents each trace and the return by 1 mm diameter copper wire. A voltage source spans the center segment at the feed. The output uses the weakest vertically polarized gain over 12 equally spaced horizon bearings. Copper loss is in the solve. I optimized a two-reactance network for delivered power with inductor quality factor 45 and capacitor quality factor 500, then applied 0.2 dB transition loss. The complex reflection and available power enter the existing revision A receiver calculation. Its absolute decoder threshold remains a hypothesis. These calculations do not solve the board dielectric, ground polygon, sleeve, harness, water, receiver emissions or a conducting tube.

The 925 mm control yielded 82.4 + j46.9 Ω and 2.15 dBi broadside. The solver checks the lossless match, finite-loss passivity and expected sample counts. I reduced nominal segment length from 10 to 6 mm and increased helix polygons from eight to ten sides. The 600 mm straight gain shifted under 0.03 dB. At 26 turns the fixed match lost 3.81 dB, but retuning recovered nearly all of it. At 28 turns the shift reached 4.89 dB. This combined geometry and discretization sensitivity rules out specifying a final winding count. At 158 and 166 MHz the 26-turn realized gain dropped more than 5 dB from its 162 MHz value. Those offsets illustrate detuning risk, not predicted water loading.

A separate 900 mm parallel floating copper wire 20 or 60 mm away strongly disturbed all fixed matches. This is a deliberately resonant coupling stress, not an attenuation estimate for an actual mast. A metal tube can screen an internal radiator. Carbon composite conductivity depends on its layup. Confirm material, clear section, conductive hardware and cable exit before deciding whether to place the radiator inside, outside, or above the structure.

## First experiment

1. Measure clear length, minimum internal section, wet sleeve thickness, rotation travel and cable clearance. Fit a full-size dummy strip and a dummy coil before ordering boards.
2. Use a calibrated network analyzer at the board feed. Record impedance and both channel matches dry, wet, installed, rotated and with the final harness. Retest after coating. Repeat with the cable choke removed to expose unintended cable radiation.
3. Compare each candidate to the same external reference in the same field, with fixed geometry and a reference receiver to normalize traffic. Log both channels, heading, heel, first usable track and longest gap. Compare converter and camera states, gain bypass and low bias, and simultaneous strong and weak signals. Use conducted tests for controlled receiver interference.
4. Prefer the simplest fit meeting the reviewed track criteria and budget. If the board is quiet on a short lead but fails with the real harness, keep a passive mast element and put the radios back in the hull. No antenna or amplifier receives qualification credit from the simulation.

## Reproduction

Run the [RF study preparation](README.md#reproduce-from-the-checkout) first. Use WSL Ubuntu 24.04 with the repository as working directory. The [input export](mast_inputs.py) checks the same pinned OpenSysML snapshot and adds the review-only mast package. The build folder holds the package, solver, input fingerprints, decks, solver outputs and study.json. The model and solver hashes are linked through inputs.json and the receiver configuration.

```powershell
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.mast_inputs
wsl.exe -d Ubuntu-24.04 --exec bash -c 'cd build/analysis/ais/mast && curl -fsSL https://archive.ubuntu.com/ubuntu/pool/universe/n/nec2c/nec2c_1.3.1-2_amd64.deb -o solver.deb && echo "200b63737ace725ebf4128388d16c506b3479a3fc41d01375eb0870ad33759ad  solver.deb" | sha256sum -c - && dpkg-deb -x solver.deb solver'
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.mast
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.mast_figure
```

