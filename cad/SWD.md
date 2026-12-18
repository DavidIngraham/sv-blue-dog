# Blue Dog SWD probe and first-flash fixtures

One wired cartridge drops into either nest from above. The board rests component side up. The keyed socket locates the probe and the board seat sets the stroke. This is a hand-held first-article fixture. Maintain gentle pressure while programming. It has no latch or power interlock.

## Files and parts

Print one [probe](SWD-Probe.stl) and the [W1F](SWD-W1F.stl) and [N1](SWD-N1.stl) nests. The corresponding .sc files are editable SolidCraft models. All dimensions are in mm. Each STL is already oriented for printing. Use 100% scale, no support in holes, and compensate for first-layer flare. A fine resin print or 0.25 mm nozzle is preferable for the cartridge. Check hole spacing before committing pins.

| Quantity | Item | Fit |
|---|---|---|
| 6 | P50-B1 style pointed spring contacts | Ø0.68 barrel, 16.35 free length candidate, verify travel and tail before buying |
| 6 | Short insulated leads, e.g. 32 AWG | Label both ends. Keep near 100 mm. Use individual removable terminals for the ST-LINK |
| 1 | Small amount of insulating epoxy and heat shrink | Retain fixed tails and strain relieve the bundle |
| 4 per nest | M3 screws and 20 mm or taller standoffs | Ø3.5 holes on 46 × 46 W1F or 30 × 46 N1 centers |
| 2 per nest | Removable insulating guide pins | Ø0.65–0.70 W1F, Ø1.2 N1. Fit to printed bores before inserting a board |
| 1 | Current-limited regulated 5 V supply and board power lead | Use the board input separately from the debugger |

Check the [P50 drawing](https://www.pinconnector.com/wp-content/uploads/2026/05/P50.pdf) against the actual lot. P50 designations vary. The design requires a free tip projection of 3.35 above the flange and an allowable working compression of 1.35. Measure the purchased pins. If their rated working compression differs, set projection to 2.00 plus that compression and check remaining travel. Never press to the internal stop.

## Assemble the probe

1. Measure the guide. The flange is 8 × 7 with a 3 × 1.5 projecting key. The stem is 6 × 5 and overall height is 8. The six Ø0.76 bores have 1.27 pitch. Clear undersize holes gently with a pin vise. Reject a print with wandering holes, loose barrels or binding plungers.
2. Insert the pins with tips emerging on the broad flange face. Set equal projection with a depth gauge. Tack the fixed barrels at the wire end only. Keep adhesive and solder away from the plungers. Attach the insulated leads, stagger exposed joints and secure the bundle to a standoff with a service loop. Check each tip for independent return.
3. Pass individual leads through the chosen socket before fitting bulky plugs. Seat the flange flat, key toward the bottom of the layout below. The wire ends project below the nest. To swap, unplug power and debugger, release strain relief and lift by the flange. Do not pull the wires.

### Looking down into the empty nest, tips toward you

```text
             board north
          4       5       6
        NRST    SWCLK    BOOT
          1       2       3
        VTref   SWDIO    GND
                [KEY]
             board south
```

For unpowered continuity checks, probe these points in pin order 1 through 6.

| Board | 1 VTref | 2 SWDIO | 3 GND | 4 NRST | 5 SWCLK | 6 BOOT |
|---|---|---|---|---|---|---|
| W1F | TP4 | TP36 | TP7 | TP37 | TP35 | R6 pad 1 |
| N1 | TP1 | TP2 | TP6 | TP4 | TP3 | TP5 |

This view is also the component-side projection through the board. Looking at the solder tails with the key still down reverses left and right. Use continuity to label wires. These are local contact numbers, independent of the ST-LINK header numbering.

| Contact | Lead | Connection |
|---|---|---|
| 1 | VTref | Target 3.3 V **sense input** on debugger, VAPP or T_VCC. Insulate if your probe lacks a sense input. Never connect a debugger power output here. |
| 2 | SWDIO | SWDIO or TMS |
| 3 | GND | Common ground |
| 4 | NRST | Target reset for connect-under-reset |
| 5 | SWCLK | SWCLK or TCK |
| 6 | BOOT | Leave isolated for SWD. Separate test lead only. |

For a genuine ST-LINK/V2 with a 20-pin CN3, see [ST UM1075, Table 4](https://community.st.com/ysqtg83639/attachments/ysqtg83639/mcu-boards-hardware-tools-forum/12729/2/%5BATT%5D10694.pdf#page=12). Identify the actual debugger model and connector before wiring. Some adapters label a supply output 3V3.

## Fit and flash

| Nest | Orientation and registration | Power |
|---|---|---|
| W1F, 54 × 54 × 11 | J2 at north. Align J2.2 and J1.4 with the two pins. Use before attaching transducers or the UART harness. | Bring temporary wires down through the slot under J1.1 VIN and J1.2 GND. Keep solder and insulation inside the slot. |
| N1, 38 × 54 × 11 | Antenna holes J1.1 and J1.2 at northwest, J2 facing the south exit. Register both antenna holes before installing the arms. | JST GH J2.1 +5 V and J2.2 GND. Leave UART idle. |

1. Dry fit unpowered. The deck is 10 above the base and the seated flange top is at 8. Remove burrs and check that the board sits flat without forcing its plated holes. Use removable pins only, protruding about 1 above the deck. Check for protruding solder, a rocking flange, wire interference or board flex.
2. Confirm the tip centers land within the 1 mm pads using witness marks on a paper template or continuity to the original front probes. Check all six nets and adjacent shorts with power off. The nominal 0.15 flange clearance per side, printed tolerances and guide play can add up. Correct drift before energizing. Never rely on the round W1F edge alone for rotation.
3. Hold the board down on clear laminate near the socket, avoiding packages. Apply current-limited 5 V, confirm the 3.3 V rail and verify reference voltage. Connect in SWD mode at low speed, e.g. 100 kHz. Read the target ID first. Use hardware reset if needed. Program and verify the board-specific image, then power-cycle and check startup. Keep the wind driver disabled and the radio inactive during initial bring-up.
4. Disconnect and power down before releasing pressure. Keep the SWD contacts accessible for recovery until UART update and rollback have been tested.

## Reuse

In KiCad use BlueDog:SWD_Pogo_6 from BlueDog.pretty. The library view is the contact face with 1–2–3 above 4–5–6 and the key on the 1–2–3 edge. Flip to the rear, orient to the fixture drawing and assign all six nets explicitly. Use SWD1 as a board-only duplicate of existing signals, excluded from BOM and position files. Verify the six rear mask openings, no paste, logo clearance, rear via keepout under each tip, and probe-to-board orientation. The current jig centers relative to board center are (+11.1, +13.1) W1F and (0, −12.3) N1, with north positive Y.

CAD and local PCB checks do not establish printer accuracy, reliable contact, verified flashing or fabricator acceptance. Start with a single cartridge and one dry fit before duplicating hardware.

