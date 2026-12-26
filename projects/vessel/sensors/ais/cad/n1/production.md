# N1 hand-reflow pilot

I selected the 24 × 40 mm [N1 mast receiver](README.md) for the shared primary watch. Two wire arms feed one STM32WL33CCV6A. The four-pin JST GH harness replaces two raw receiver interfaces. The [decision and budget](../../../../../../models/configurations/ais.sysml) keep the dual Si4362 as the performance benchmark. The most important unresolved question is how much reception is lost when a strong burst and a weak burst overlap.

**Build one first article before populating the rest.** I would buy five bare boards and one top stencil. Keep one board bare for probing. Use the remaining three to check repeatability after tuning. No production lot or vessel deployment has been approved by testing.

## What to quote

Send the [board ZIP](N1-bare.zip) to fabrication and the [top paste ZIP](N1-stencil.zip) to stencil manufacture separately. No assembly, panel rails, solder paste application or component sourcing. Use the supplied profile for one design per board. Keep the [placement list](reflow.csv), [parts list](N1-BOM.csv) and [schematic](schematic.pdf) at the bench.

| Order field | Pilot choice |
|---|---|
| Laminate | Four-layer FR-4, 1.6 mm finished, 1 oz outer copper, nominal half-ounce inner |
| Layer order | GTL components and RF, G1 ground, G2 supply, GBL rear routing. Check plane clearances at the antenna input. |
| Finish | Electroless nickel immersion gold (ENIG), green solder mask, white legend. Keep order markings off pads, test points and antenna end. |
| Holes | Plated 0.30 mm vias with 0.60 mm lands, tent both sides. Keep both 1.35 mm J1 holes open. Electrical test all boards. |
| Top stencil | Frameless stainless, 0.10 mm, laser cut, electropolished if available. Request 100 × 100 mm centered if offered. Use supplied paste geometry at 1:1, no automatic shrink or added apertures. |

### Supplier comparison

I compared published capabilities on 14 December 2026. Freight, duty, finish surcharges and stencil cost depend on the destination and quote. Compare the delivered total for the same usable quantity. No design files have been submitted.

| Route | Fit and cost basis | Decision |
|---|---|---|
| JLCPCB four-layer ENIG | [JLC04161H-7628](https://jlcpcb.com/features/4-layer-pcb) has 0.2104 mm outer dielectric. [Multilayer rules](https://jlcpcb.com/capabilities/Capabilities) cover the 0.15 mm traces and 0.14 mm net clearance. U1's 0.15 mm adjacent pad gap is right at the different-net pad limit. | First choice with the [frameless stencil](https://jlcpcb.com/pcb-stencil). Save the actual stack and manufacturer artwork for all repeats. |
| JLCPCB lead-free hot air solder leveling (HASL) | Request a second price if offered on this stack. The [advertised five-board starting price](https://jlcpcb.com/ads/pcb-prototype) excludes any guarantee of the configured price. | I prefer the flatter ENIG finish for hand placement at 0.4 mm pitch. Keep the same finish through tuning. |
| JLCPCB framed or step stencil | Extra handling or process complexity. [JLC's thickness guide](https://jlcpcb.com/blog/how-to-choose-a-solder-paste-stencil) recommends 0.10 mm at 0.4 mm pitch. | Skip both for this one-sided pilot. Inspect the larger J2 anchor deposits before changing thickness. |
| PCBWay four-layer ENIG | [Published capabilities](https://www.pcbway.com/capabilities.html) distinguish standard and tighter green mask bridges. Request written review of the 0.15 mm pad gap and mask webs. [Frameless 0.10 mm stencil](https://www.pcbway.com/pcb_prototype/SMT_stencil_and_Laser_Stencil.html) available. | Second quote if JLC modifies mask openings or cannot hold the stack. Confirm inner copper and dielectric before transferring tuning. |
| OSH Park four-layer | [Published service](https://docs.oshpark.com/services/four-layer/) costs $10/in² for three. 960 mm² gives about $14.88 for three or $29.76 for six before extras. Separate stencil. | Trace and drill sizes fit. The 0.254 mm inner copper to plated drill rule exceeds the project's 0.25 mm floor. A copy passed KiCad DRC with the 0.254 mm hole clearance, 0.127 mm copper clearance and 0.127 mm via ring. Confirm final artwork and repeat RF tuning on this stack. |

### Artwork hold points

1. Verify 24 × 40 mm at 1:1, four copper layers in order, two masks, two legends, outline and plated drill. Reject mirrored layers, outline scaling, internal plane swaps and any change to the transformer clearance. Check J2 overhang and the mated cable against the [board STEP](Node_AIS.step).
2. At U1, 0.40 mm pitch minus 0.25 mm land width leaves 0.15 mm. The source has zero global mask expansion. Check the fabricator's final expansion and surviving dams between individual pads. A 0.025 mm expansion per edge leaves only 0.10 mm. Request review before accepting merged openings. Preserve solderable test pads.
3. Check U1's 48 perimeter apertures plus nine separate center windows. U2 has eight perimeter apertures and two center windows. C4, C16, C17, four braid lands, J1, test points and SH1 must be paste-free. Do not replace segmented center windows with solid openings. Confirm the actual aperture drawing before cutting.
4. Record approved CAM files, stack code and revision, board lot and stencil lot. A clean layout check does not validate RF impedance or confirm vendor acceptance.

The two VNA cables in the [BOM](N1-BOM.csv) cover the whole pilot. The [tuning stock](tuning.csv) lists optional spare values. Order those separately from the fitted parts. The [editable purchasing estimate](../../analysis/N1-quote.html) includes the cables and R4.

## Placement guide

Open placement.html in the local pilot ZIP. Click a reference to locate it and check each part as placed. The 31 positions come from reflow.csv. Pin 1 and the six probe locations come from the top copper file. Print a copy before closing the page. Record the actual lot and any deviations in kit.csv.

To rebuild the kit, use KiCad 10 to export the schematic netlist in KiCad XML format to build/analysis/n1/N1.xml, and electrical and layout reports to erc.rpt and drc.rpt in the same directory. Enable schematic parity. From the repository root run `python -m projects.vessel.sensors.ais.analysis.node_pilot` with the project interpreter. The [packager](../../analysis/node_pilot.py) checks the release manifest, pin groups, paste inventory and parts list before writing build/analysis/n1/N1-pilot.zip. Use only the two nested manufacturer ZIPs for quotes. The outer archive contains internal files.

The [trial sourcing list](../../analysis/node_parts.csv) maps all 24 top-side BOM groups to order codes and distributor listings. The 16 V X7R candidates for C6–C8, C10, C11 and C13 exceed the 10 V nominal BOM rating. Check effective capacitance and package height. L4 and C5 are starting values for tuning. Confirm stock, minimum order, shipping and quantities for losses before purchase.

## Bench traveler

Use [one record per board](traveler.csv). Log the actual supplier part number, lot and substitutions against every BOM line. Before ordering components resolve generic passives, RF inductor Q and self-resonance at 162 MHz, L5/L6 current and resistance, ceramic capacitance under bias and crystal startup margin. Confirm the [A-suffix U1](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32WL33CCV6A/22146718) and [48 MHz, 8 pF Y1](https://www.digikey.com/en/products/detail/eaton-electronics-division/E9X480081G09/25655832) package drawings. Include the mating GHR-04V-S harness, a serial adapter with 3.3 V logic and an SWD probe. Leave the bridge off.

1. Photograph and inspect the bare board. Check the rails for shorts and verify J2 continuity to supply, ground and both series resistors. Secure the board in a flush 1.6 mm surround. Hinge the stencil, align under magnification and check all four U1 corners before printing.
2. Record paste alloy, lot, storage history and working time. Make one clean print. Inspect for missing deposits, smears and joined apertures. Clean and repeat a poor print before placing anything. Use the [front view](Front.png) and [placement list](reflow.csv) to count 31 top parts, including 0402 C7. Verify pin 1 at U1, U2, D1, T1 and Y1, and the J2 opening at the root.
3. Profile the actual board with a thermocouple near U1. Follow the paste supplier's ramp, soak, liquidus and peak limits within every component's reflow and moisture limits. Save the trace. Inspect alignment, bridges, tombstones and anchors after cooling. Inspect hidden joints by X-ray or section a process sample before qualifying the process. A continuity check cannot establish exposed-pad wetting.
4. Perform [power and programming checks](README.md#rf-assumptions-and-bench-tuning) before attaching arms. Keep serial outputs undriven into an unpowered board. Check for unexpected current, verify SWD identification, boot and reset, then record firmware hash and oscillator trim. Stop on rail faults. Keep transmit disabled.
5. Use the [RF1 procedure](README.md#rf-assumptions-and-bench-tuning). Probe B with R4 lifted before fitting J1, then A with arms attached. Remove temporary leads and restore the link or recorded series part. Support both arms independently. Log wire geometry, matching values, cradle, harness and cover. Repeat after final assembly. Check retention, motion, cable strain, wet and dry response, condensation, thermal cycling and vibration. Recheck current and reception after exposure.

## Evidence needed for release

The [primary receiver test](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/verification/ais.sysml) covers [AIS-01 through AIS-04](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/requirements/ais.sysml). Before scoring a run, set the input range, strong-to-weak ratios, tolerated loss and confidence by class, maximum age, clock uncertainty and latency from the tracking analysis. Those limits remain open. Retain failed trials and missing observations. No comparison alone establishes tracking adequacy.

| Test | Measurement and disposition |
|---|---|
| Continuous capture | Start with the [single-radio study](../../analysis/single/README.md) settings, 125,000 complex samples/s, centers 161.9875 and 162 MHz. A 512-sample buffer turns over in 4.096 ms. Record worst processing time, missed samples, queue high-water marks and overruns under sustained overlap and camera load. Reject silent gaps. |
| Performance benchmark | Feed identical calibrated bursts separately into N1 and the dual Si4362 at equivalent antenna terminals, retaining each front end. Log fixture loss and uncertainty. Run each channel alone, then overlap at equal levels and sweep imbalance in both directions through the 65 dB simulation stress case. Compare on-time unique valid reports per transmitted report, false updates and worst gaps. Include types 1, 2, 3, 18 and 19, back-to-back frames, frequency offsets and active onboard radios. |
| Time and health | Map node burst-end time to vessel monotonic time. Measure through delivery to fusion. Exercise clock wrap, unknown source time, bad checksums, missing fragments, duplicate and reordered reports, one missing channel, queue loss and independent resets. A detected outage must persist through health-only traffic until time continuity and a fresh report return. Confirm no stale refresh. |
| Power and installation | Measure J2 current at 5 V under the same workload. Compare with 7 mA target and 10 mA provisional node allowance. Add incremental vessel processing once and compare with 150 mW continuous. Record startup against 2.5 W peak and installed mass against 200 g. Measure bus delta independently. |
| On-water validation | Compare against independent encounter truth, including silent vessels. Record first usable track and longest gap by class, heel, orientation, weather and interference. Reopen the selection for missed tracking limits, excess power or control interference. |

After qualification freeze the BOM, matching values, firmware, serial protocol, limits and test fixtures. Derive a short repeatable two-channel test from the measured margins. Run it on every unit with inspection, power, reset, clock and harness checks. Retain reference unit results and calibrated instrument identities. Reassess after changes to stack, antenna, firmware, shielding or assembly process.
