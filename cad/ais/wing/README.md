# Wing AIS W1 · routed prototype

For the downward-facing connector and optional shields, use [W2 or the folded boards](../folded/README.md). The following drawings and order files apply only to W1.

Open [Wing_AIS.kicad_pro](Wing_AIS.kicad_pro) in KiCad 10 with its [schematic](Wing_AIS.kicad_sch), [PCB](Wing_AIS.kicad_pcb), Wing.pretty and the parent BlueDog symbol library together. Keep [revision A](../README.md) for conducted tests. **Ready for bare-board fabrication review.** See the [order files, assembly plan and cost comparison](prototype/README.md). The KiCad 10.0.8 board passes all PCB rules with zero open connections and zero schematic parity errors. Installed tuning and receiver performance remain unverified.

## 3D assembly

[Full board](renders/full.png) · [RF detail](renders/receiver.png) · [Power and J2](renders/power.png) · [Underside](renders/back.png) · [Textured GLB](renders/Wing_AIS.glb) · [Assembly STEP](renders/Wing_AIS.step)

The views show all 39 placements, including the hand-fitted tuning parts and bench header. Open the PCB in KiCad 10 and press Alt+3 for the native view. Keep the project-local models folder beside the PCB. The remaining models use KiCad's standard 3D library.

The GLB includes molded surface grain, metallic finishes and solder mask texture. STEP carries geometry and colors. The PNGs use KiCad's renderer. Finishes, simplified markings and package details are illustrative. Solder fillets, the cable and the mating socket are omitted.

| Placement | Parametric SolidCraft file | Dimensional reference |
| --- | --- | --- |
| U1 | [CD636](models/CD636.sc) | [Mini-Circuits case drawing](https://www.minicircuits.com/WebStore/dashboardPdf?model=ADP-2-1W%2B#page=7) |
| U2, U3 | [Si4362](models/Si4362.sc) | [Silicon Labs QFN](https://www.silabs.com/documents/public/data-sheets/Si4362-C.pdf#page=40) |
| U4 | [TPS62162](models/TPS62162.sc) | [TI DSG](https://www.ti.com/lit/ds/symlink/tps62162.pdf) |
| D1 | [TPD1E01](models/TPD1E01.sc) | [TI DPY](https://www.ti.com/lit/ds/symlink/tpd1e01b04.pdf#page=21) |

## Printed wing interface

Use the [IC-01 section](../../../reviews/ais_rf/mast.md) with the antenna vertical and the PCB width through the wing thickness. The 600 × 24 × 0.8 mm board sits in the 16 × 30 mm slot at x = 60 mm. The slot assumes 10 mm populated thickness and 3 mm per face for structure and clearance. Keep the root accessible. J2 is a **bench** header. Check its posts, solder tails, socket and wire bend in a root pocket. Omit J2 and solder short leads into its holes for the first installed trial if necessary. Confirm the actual swept harness envelope.

**Root fit check.** The library J2 measures 11.54 mm from tail to tip before mating, 1.54 mm over the trial stack. Preserving 3 mm on each side requires at least 17.54 mm locally even without a socket. A root pocket needs to accommodate the asymmetric protrusions, socket and cable bend. Keep the bench assembly out of a closed slot until measured.

| Distance from tip | Feature |
| --- | --- |
| 0–10 mm | Dielectric tip clearance |
| 10–410 mm | AE1 pad 1, 2 mm wide covered front copper. Keep both faces clear of additional copper here |
| 410–590 mm | Ground pours and receiver electronics. AE1 pad 2 provides a local ground contact |
| 565–587.86 mm | J2 row centers, 2 × 10 vertical male pins on 2.54 mm pitch |
| 590–600 mm | Root handling margin |

AE1 replaces the SMA. L7 is the series tuning site and L8 the shunt site at the filter input. Measure impedance with the real harness, skin and spar. Disconnect L7 to probe the antenna separately. Tune on both AIS channels with D1 capacitance included. Neither TUNE value is a purchasing specification. The passive splitter remains. There is no onboard amplifier or extra MCU.

## Bench host and cable

Use an **ST NUCLEO-F446RE** with short female jumpers at J2 and male ends at the Arduino headers. The [ST UM1724 pin table, table 19](https://www.st.com/resource/en/user_manual/dm00105823-stm32-nucleo-32-boards-stmicroelectronics.pdf#page=48) maps the board labels to the following STM32 pins. This bench allocation leaves D0 and D1 free for the virtual COM port. It does not assign pins on the vessel STM32.

| J2 odd | Net | Nucleo | J2 even | Net | Nucleo |
| ---: | --- | --- | ---: | --- | --- |
| 1 | +5V | Current-limited 5 V bench supply | 2 | GND | Common ground |
| 3 | SCLK | D13 PA5 | 4 | GND | Ground beside clock |
| 5 | MOSI | D11 PA7 | 6 | MISO | D12 PA6 |
| 7 | CS_A_N | D10 PB6 | 8 | CS_B_N | D7 PA8 |
| 9 | SDN_A | A0 PA0 | 10 | SDN_B | A1 PA1 |
| 11 | IRQ_A_N | D2 PA10 | 12 | IRQ_B_N | D4 PB5 |
| 13 | DATA_A | D5 PB4 | 14 | DATA_B | D6 PB10 |
| 15 | CLK_A | D8 PA9 | 16 | CLK_B | D9 PC7 |
| 17, 19 | GND | Common ground | 18, 20 | GND | Common ground |

1. Identify square pad 1 on the component face. Power the Nucleo via USB. Tie supply negative and Nucleo ground together. Feed only J2 pin 1 from the external 5 V source. Leave the Nucleo 5 V and 3V3 pins disconnected. Use 3.3 V logic. Avoid driving either board while the other is unpowered.
2. Use SWD debugging, release PB4 from JTAG and configure PA0 and PA1 as digital outputs. Set both selects and shutdowns high before enabling either receiver. Use SPI1 with software selects. Start slowly and scope D13 with its onboard LED load. Check both rails and follow the [receiver startup checks](../README.md).
3. Capture recovered clocks on EXTI9 and EXTI7, with separate IRQ lines EXTI10 and EXTI5. Sample PB4 and PB10 on the validated clock edges. Service every pending source in the shared EXTI9_5 interrupt and check simultaneous bursts against a logic analyzer. Count dropped edges and invalid frames independently.

## Prototype checks

Use the [placement drawing](prototype/placement.pdf) to orient the parts. The RF geometry uses a provisional two-layer stack. Verify the built impedance, matching, oscillator startup, power and sensitivity on both channels. Measure the actual return path with the wing and host cable. A clean design rule report cannot predict digital pickup, converter spurs, blocking or antenna efficiency.
