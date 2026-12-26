# Blue Dog dual AIS receiver · prototype A

The [N1 wire-dipole node](n1/README.md) is the selected primary receiver. This dual Si4362 board remains the performance benchmark. The header and power breakdown below apply to the benchmark only.

Open [BlueDog_AIS.kicad_pro](dual/BlueDog_AIS.kicad_pro) in KiCad 10 and open the schematic editor. Keep BlueDog.kicad_sym and sym-lib-table next to the schematic. The sheet uses the standard KiCad 10 footprint libraries. This is a receive-only daughterboard concept. The vessel controller, protected 5 V supply and external VHF antenna are off board. The 2 × 10 header is a proposed short bench interconnect. No STM32 package pins or alternate functions have been reserved.

For the printed wing, see the [W1 integrated antenna board and Nucleo jumper map](wing/README.md).

## J2 interface

Pin numbers follow the board header. Directions are relative to the STM32. All logic uses 3.3 V. Pin 1 takes protected, regulated 5 V only. Do not connect the battery directly.

| Odd | Host signal | Even | Host signal |
| ---: | --- | ---: | --- |
| 1 | 5 V supply out | 2 | Ground |
| 3 | SPI clock out | 4 | Ground |
| 5 | MOSI out | 6 | MISO in |
| 7 | A select out, active low | 8 | B select out, active low |
| 9 | A shutdown out, active high | 10 | B shutdown out, active high |
| 11 | A interrupt in, active low | 12 | B interrupt in, active low |
| 13 | A data in | 14 | B data in |
| 15 | A recovered clock in | 16 | B recovered clock in |
| 17, 19 | Ground | 18, 20 | Ground |

R1–R4 keep the radios deselected and shut down during reset. Power both sides together or provide isolation if either side can remain energized. Check host reset pin states and injection current before connection. Drive selects high before releasing shutdown. Start one radio at a time and observe command-ready status. Never select both chips together. Configure GPIO0 for RX data and GPIO1 for RX clock on each radio. The two recovered clocks are independent of SPI and each other. Verify sampling edge, idle behavior, pin multiplexing and overrun reporting before committing the controller layout.

## RF implementation

J1 feeds a [TPD1E01B04 in DPY](https://www.ti.com/product/TPD1E01B04) and a broad 50 Ω LC preselector. The series 120 nH / 8.2 pF sections resonate at about 160 MHz and the shunt 10 nH / 100 pF section at about 159 MHz. The preselector passes both channels. It does not reject a nearby marine VHF transmitter. Use C0G capacitors and high-Q inductors with impedance data above the operating band. Check component self-resonance, board parasitics and coax launch geometry.

The [ADP-2-1W+](https://www.minicircuits.com/pdfs/ADP-2-1W%2B.pdf) passively divides the signal. Each path loses at least 3 dB before component and matching losses. No amplifier, antenna bias or transmit protection is included. Use a dedicated antenna. Keep 50 Ω traces short over a continuous return plane. Check both outputs with the other port terminated.

U2 covers 161.975 MHz and U3 covers 162.025 MHz. The [AN643 three-element network](https://www.silabs.com/documents/public/application-notes/AN643.pdf) uses a series capacitor to RXp, an inductor across RXp and RXn and a capacitor from RXn to ground. The 14 pF, 150 nH and 11 pF starting values approximate the 169 MHz calculated values scaled to 162 MHz. Tune against the powered receivers. Measure return loss, reception threshold and packet loss with unequal simultaneous signals. A passive split may require reconsideration if the installed sensitivity is inadequate.

Follow the [Si4362-C data sheet](https://www.silabs.com/documents/public/data-sheets/Si4362-C.pdf), especially sections 3, 4, 5.4 and 11. Ground pad 21 and pin 5. Leave pin 18 open for crystal operation. Place the local bypass network beside pins 6 and 8. Each receiver has its own crystal with internal load trim. [ABM8-30.000MHZ-10-1-U-T](https://abracon.com/parametric/crystals/ABM8-30.000MHZ-10-1-U-T) is a candidate. Check oscillator startup, trim, drift and inter-channel coupling across temperature.

## Power and acceptance checks

Use the [TPS62162 fixed 3.3 V design](https://www.ti.com/lit/ds/symlink/tps62162.pdf) as the starting point. Keep C4, U4 and the switch loop compact, route VOS to C5 away from SW, and keep magnetic components away from both RF paths. Check effective ceramic capacitance under bias, inductor saturation and pad geometry against final order codes. L6 is a provisional 2520 footprint. The BOM is a design list, not a purchasing release.

1. Power from a current-limited 5 V source with both shutdown lines high. Check TP1 and TP2 against TP3, startup overshoot and idle current.
2. Enable A, then B. Check both oscillator offsets and compare simultaneous reception against each channel alone. Repeat with control and camera processing active and with the converter in light-load operation.
3. Log 5 V input power, radio rail power and incremental STM32 power separately. The 150 mW continuous allocation includes decoding on the host. The 90.42 mW radio estimate leaves 59.58 mW. Count converter losses once. Measure upstream 5 V conversion as well before claiming the project's 90% end-to-end assumption or 4 Wh/day at the bus.
4. Exercise a stopped clock, a one-channel restart, sustained noise and simultaneous bursts. Confirm that stale data cannot refresh a track or delay control. Record receiver settings, measured currents and timing alongside the test article revision.

The repository's [configuration](../../../../../models/configurations/ais.sysml), [verification plan](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/verification/ais.sysml) and [architecture comparison](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/docs/archive/reference/sensing-configurations.md#how-little-power-can-ais-use) define the engineering context. No PCB layout, installed performance, or collision-avoidance qualification is claimed.
