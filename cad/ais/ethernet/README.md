# E1 | Coated-enclosure AIS receiver

[E2 compact receiver](E2/README.md) includes the revised mounting bosses, drill checks and assembly files. E1 remains the electrical comparison board.

**Installed prototype.** Use the [left SMA and bonded harness study](RF/harness/README.md) for the 200 mm rise and 300 mm perpendicular run. The earlier assembly and antenna comparisons below are controls.

**Engineering review only. Procurement, fabrication and flight release are on hold.** This is a separate application. Its parts, power draw, chassis and verification status do not change the Blue Dog vessel configuration. All dimensions below are millimetres.

[Closed model](Installation.sc) · [Hatch removed](Access.sc) · [Closed view](closed.png) · [STEP assembly](Installation.step) · [Top view](installation.png) · [Sourcing and acceptance](Acceptance.md)

![Hatch removed from continuous enclosure with E1 and F5](oblique.png)

| Design | Native KiCad 10 | Schematic | Assembly | Checks | Sourcing |
|---|---|---|---|---|---|
| E1 • 56 × 78 receiver | [Project](E1/E1.kicad_pro) | [PDF](E1/schematic.pdf) | [View](E1/front.png) · [STEP](E1/E1.step) | [ERC](E1/erc.rpt) · [DRC](E1/drc.rpt) | [Register](E1/source-register.csv) |
| F5 • 54 × 24 enclosure return | [Project](F5/F5.kicad_pro) | [PDF](F5/schematic.pdf) | [View](F5/front.png) · [STEP](F5/F5.step) | [ERC](F5/erc.rpt) · [DRC](F5/drc.rpt) | [Register](F5/source-register.csv) |
| F4 • 171 × 24 longer return | [Project](F4/F4.kicad_pro) | [PDF](F4/schematic.pdf) | [View](F4/front.png) · [STEP](F4/F4.step) | [ERC](F4/erc.rpt) · [DRC](F4/drc.rpt) | [Register](F4/source-register.csv) |

## 160 mm installed height

The [PCB and wire comparison](RF/height160/README.md) includes connector projection and tip clearance. Use a direct male SMA base and a tuned 12-turn whip as the first fit experiment. The assembly files retain the F5 adapter arrangement as a control. The longer spring options below exceed this height budget.

## What the enclosure contributes

The [installed gain study](RF/README.md) favors F4 for gain and a 155 mm experiment for a 1 dB allowance. Use F5 to test the compact extreme. Both put two [HA.10.A springs](https://cdn.taoglas.com/datasheets/HA.10.A.pdf) on a 9 mm pitch with a common isolated copper bridge 25 mm from the roots. Solder both tips there, drive one root and leave the other open. Do not ground that root. The 34.5 mm copper exclusion at the spring end leaves 19.5 mm of board return on F5 versus 136.5 mm on F4. F4 borrows the earlier F2 length. Both new boards use 1.6 mm stock, a separate SMA and a feed line, so earlier tuning does not transfer directly.

Voltage at the antenna feed drives equal and opposite terminal currents. The spring pair is one terminal. Its return current spreads over the PCB ground, SMA shells, conductive mounting flange and vapor-deposited skin. Currents on the outside of the coax and on the harness can join that path too. Inside an ideal coax the fields of the centre conductor and shield return are confined. Outside current is a separate common-mode path. A well-bonded skin gives that current a repeatable surface close to the feed. The distribution depends on coating sheet resistance, seam impedance, bonding geometry and the airframe. The enclosure is 100 mm tall, about 0.054 wavelengths at 162 MHz. It can contribute substantially without behaving as an infinite ground plane. No measured share of return current or sensitivity improvement is claimed.

## Mechanical interface

The 100 × 100 × 40 shell is continuous around all four edges of the broad face. The back and sides stay together during service. The model uses 2 mm walls and a locally reinforced hatch seat. All locations below are in millimetres measured from the upper left outside corner looking at the access face, antenna upward. Depth is measured from the outside of the back.

| Item | Proposed geometry |
|---|---|
| E1 | 56 × 78 × 1.6, upper left at (22, 10), back surface at depth 9 on 7 high bosses |
| Grounded mounting holes | Ø3.2, board-local centres (4, 21), (52, 39), (4, 74), (52, 74). Enclosure centres (26, 31), (74, 49), (26, 84), (74, 84) |
| Access hatch | 74 × 94 × 1.5 flush plate in a centred 74.6 × 94.6 recess, 0.3 edge gap. Clear throat 64 × 86 at (18, 7) |
| Hatch seat | 2.5 thick return beneath the skin. Continuous gasket land around the throat, 1.2 wide, 0.5 compressed thickness assumed |
| Retention | Eight provisional M2 locations. x = 15.5 and 84.5 at y = 6, 50 and 94, plus x = 50 at y = 4.8 and 95.2. Ø2.3 cover clearances and Ø1.65 pilot holes shown |
| Panel SMA | Centre 77 from left, depth 29. Ø6.6 bore, 18 × 18 exterior contact flange |
| Bottom cable windows | J2 centre 34.27 from left and J3 centre 62 from left, both at depth 14. Windows 13 × 14 and 18 × 14 respectively |

### Board size and service clearance

E1 uses 4,368 mm² of laminate, down 36.6% from 6,888 mm². The SMA launch, RF can and edge allowance set the width. The height stacks the shield, SPI escape and PHY, isolated transformer and locking headers. Reducing height to 77 with the tested placement crowded the mounting lands against the fuse and termination parts. This is the smallest passing layout tried with those parts. The three mounting rows leave a cantilever at the shield end. Verify vibration and connector loads, and add a dielectric edge support if needed.

Remove power and both plugs. Remove the hatch, disconnect the right-angle plug from J1, move the jumper out of the lift path and release all four board retainers. Lift normal to the face. The nominal board and header envelope spans x = 22–78 and y = 10–92. That leaves 4 on each side, 3 above and **1 below** inside the throat. The panel jack projects to y = 9.44, only 0.56 above the board outline in projection. Check ferrule, cable parking, fastener access, composite radii, hatch tolerance and latch travel with a physical mock-up. The plug faces are about 8 behind the outside bottom. Check actual plug insertion before cutting the enclosure.

### Shield and feed integration

- The external antenna jack and panel jack are female. Use a supported SMA male-to-male adapter and transfer bending loads into a dielectric radome support. Confirm antirotation, thread engagement, sealing and torque with the selected hardware.
- Inside, a 50 Ω RG-316 jumper connects the right-angle male plug at E1 J1 to the rear of the panel jack. The illustrated centreline between ferrules is about 44.8 with a 15 bend radius. Verify the cable maker’s minimum radius and termination lengths before cutting. The cable passes above the can.
- Expose the vapor-deposited layer at the exterior flange and return it around the hatch rebate to the gasket. Provide a compatible conductive contact surface on the hatch underside. Bond the seat to the shell continuously. The hatch seam and cable cutouts interrupt the exterior current path. Check contact resistance, RF leakage, coating wear, galvanic compatibility, compression stops and moisture sealing. A washer on the inside composite cannot be assumed to contact the outer coating. Use conductive entry hoods or shielded glands to close the MTE apertures and terminate cable shields around their circumference.
- Keep the board bosses electrically insulated for the first antenna comparison. Deliberately bonded fasteners are a separate RF configuration. Use captive load-spreading inserts or backing plates suited to the laminate. The pilots are a location study, with no thread strength or flush fastener head depth established.
- The [can](E1/Shield.sc) has a nominal 0.2 wall, 40 × 32 centreline and 6 height. The input clamp and SMA sit outside. The SAW, radio and oscillator are inside. Verify lip clearance, tab wetting, flatness and leakage. The model shows space allowances for components, bosses, seat, gasket, collar, adapter and sectional cable. It omits fasteners, inserts, harness plugs, radome and the physical coating thickness. The seat is a geometric representation of a reinforced return that must be integrated during layup or bonded during manufacture.

## Electrical interfaces

| Interface | Assignment | Design intent |
|---|---|---|
| J1 | SMA centre RF, shell GND | Receive only, nominal 50 Ω |
| J2 | 1 +12 V, 2 RETURN | [TE 5-103635-1](https://www.te.com/en/product-5-103635-1.html), proposed mate 104257-1 |
| J3 | 1 RX+, 2 RX−, 3 TX+, 4 TX− | [TE 5-103635-3](https://www.te.com/en/product-5-103635-3.html), proposed mate 104257-3. MDI breakout to RJ45 contacts 3, 6, 1, 2 respectively |
| TP1 through TP6 | V_RF, SWDIO, SWCLK, NRST, BOOT, GND | Sense TP1 as the target voltage. Avoid back-powering the board. |
| MCU to Ethernet | PA12 CS, PA13 SCK, PA14 MISO, PA15 MOSI, PB3 IRQ | SPI1 AF3 for clock and data. Keep CS high and IRQ high impedance during power-up so R7 selects SPI. |

Keep each Ethernet pair twisted to the contacts. Use a shielded two-pair 100 Ω harness, no PoE. J3 exposes the isolated side of T1. The two ends of each transformer channel are reversed together so end-to-end polarity is preserved. R14 and R15 terminate the two cable-side centre taps through C34. D4 and D5 are [bidirectional Ethernet suppressors](https://www.semtech.com/products/circuit-protection/low-capacitance/rclamp0521h). Use the [Microchip circuit and timing data](https://ww1.microchip.com/downloads/en/DeviceDoc/39935c.pdf#page=13) for PHY bring-up. The ENC424J600 supplies MAC and PHY. Firmware must supply a stack, packet scheduling and recovery. The [STM32WL33CCV6A](https://www.st.com/resource/en/datasheet/stm32wl33cc.pdf#page=34) is the experimental single-receiver implementation. Verify simultaneous reception under SPI load before relying on it. The [previous simulation](../../../reviews/ais_rf/single/README.md) showed a near-far limitation. There is no operational firmware here.

F1, D6 and D7 provide a candidate overcurrent, reversed-input and transient network. L12 filters both conductors. L13 and the capacitors filter differential noise ahead of a nonisolated 3.3 V module. Check the entire transient profile, source impedance, hot-plug behaviour, startup, grounding, capacitor derating and fuse coordination. A 12 V nominal input alone does not specify a surge rating.

## Design records

The receiver uses four layers with L2 ground and L3 split between V33 and filtered V_RF. The board omits plane copper beneath the transformer barrier and most of the floating interface. Confirm actual isolation clearances and cable-side routing in fabrication review. The signal paths through the RF match and Ethernet pairs stay on the front layer. These are preliminary routes. Set dielectric thickness, copper and spacing with an approved fabricator and rework for 50 Ω RF and 100 Ω differential Ethernet as needed. No impedance solution, thermal rating or isolation withstand is inferred from DRC.

The schematic comparison checked every named net and reference-pin group before and after redrawing. The E1 count was 107 including unused pin groups and both antennas had five each. The Ethernet suppressor selection changed to Semtech RClamp0521H during that redraw without changing the pin groups. The KiCad reports include schematic parity. ERC treats many package pins as passive. Independently verify pin functions, the SAW top view, T1 polarity, MTE drill pattern, paste, can and mechanical drawings before release.

[Source generator](../../../reviews/ais_rf/ethernet.py) · [Routing helper](../../../reviews/ais_rf/ethernet_route.cpp). Work in a scratch copy from the repository root with KiCad 10 libraries installed. Compile the helper with g++ -O3 -std=c++17 to build/analysis/ais/ethernet/router.exe and run the generator with KiCad's Python. It replaces the native project files and candidate registers. Preserve reviewed source records outside that regeneration path. Retain the local STEP files and the earlier node and folded source folders. Separately run KiCad CLI sch erc, sch export netlist, sch export pdf and pcb drc --severity-all --all-track-errors --schematic-parity for each project. Re-export views and recheck the assembly after any placement change.


