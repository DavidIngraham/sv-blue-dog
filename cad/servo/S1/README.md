# S1 Rev D · Common 2804 servo

17 December 2026 · KiCad 10 · Bench placement for one wing or rudder axis

Open **S1_Servo.kicad_pro** with the KiCad 10 standard footprint libraries installed. The editable board, schematic, local symbols and custom footprints are the source. [PDF](S1-Schematic.pdf) · [Pin schedule](S1-Pins.csv) · [Checks](Checks.json) · [ERC](erc.rpt) · [Assembly BOM](JLC-BOM.csv) · [Parts and listing links](Sourcing.csv)

Use the same population on both axes. Each requires its own verified profile for winding, pole pairs, angle offset, gear ratio, direction, travel and current limit. Leave motion disabled if the profile is absent or corrupt. This package implements the electrical proposal from the checkout's reviews/sailing_loop/servo_controller.md. No vessel configuration or SysML evaluation is implied.

## Wiring

| Port | Numbered contacts in order | Interface |
|---|---|---|
| J1 | VIN, GND, VM, GND | Protected logic input and independently switched motor input, common return. Start at 12 V. Check numbers carefully because the drawing groups pins by function. |
| J2 | S1 TX, S1 RX, PERMIT, GND | 3.3 V UART and active-high authorization. Host must release PERMIT on loss of authority. Avoid driving an unpowered board. |
| J3 | VENC, GND, SCL, SDA | Short local 3.3 V rotor encoder harness, I²C1. Check effective pull-ups including the module. |
| U8 | VENC, dedicated SDA/SCL, optional PWM | Onboard AS5600L at the output shaft. J4 removed. |
| J5 | U, V, W | Motor phases. Verify order and electrical angle under limited drive. |
| J6 | NTC, GND | External 10 kΩ winding thermistor at 25 °C. Determine curve, attachment and cutout on actual motors. |
| SWD1 | VTref, SWDIO, GND, NRST, SWCLK, BOOT | Shared six-pad ST-Link pattern. Power S1 from VIN. VTref senses the target. Check boot option bytes. |

## Power and inhibit

The [TPS560430X](https://www.ti.com/lit/ds/symlink/tps560430.pdf) runs from VIN ahead of the external VM disconnect. A 51 kΩ / 22 kΩ divider gives nominal 3.318 V. The [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) gates both encoders, their pull-ups and the thermistor bias. Set sensor pins high impedance before dropping ENC_ON. Verify reset-state debug pulls on PB3/PB4 and check backfeed with the UART and probe attached.

1. Start with VM disconnected, WAKE and ARM low. Confirm both positions, temperature, valid profile and fresh permission before requesting VM externally. S1 has no series isolation switch. Maintain the upstream disconnect independently of the MCU.
2. Establish safe PWM, raise WAKE and wait for the [DRV8313](https://www.ti.com/lit/ds/symlink/drv8313.pdf) to wake. Require stable CLEAR_N high before pulsing ARM. U6 qualifies PERMIT and WAKE through R25. U4 and nFAULT can each override that pull-up. U5 latches a rising ARM edge with D high.
3. A low CLEAR_N asynchronously drops all three enables. Check PA12 readback and log PF0. The combined line does not identify the cause. Require a new authorization and ARM edge after any fault. Test reset, brownout, a stuck-high ARM, loss and return of permission, and VM decay with backdrive. VM voltage alone cannot detect an open upstream switch when the motor is generating.
4. For standby, clear WAKE, verify disabled, remove VM, release sensor pins and switch off VENC. There is no passive brake. The TVS covers transients only. Bound returned energy, input slew, rail rise and fault heating before powered load tests. Verify D1 standoff against the actual rail maximum.

**Standby screen.** At 12 V with VM absent, the three 34 kΩ bias paths, 19 kΩ reference and 73 kΩ feedback divider draw 513 µA in aggregate at 3.318 V. Adding 100 µA typical for the [LMV339](https://www.ti.com/lit/ds/symlink/lmv339.pdf) gives 613 µA. With an assumed 75% incremental conversion efficiency and 80 µA non-switching buck bias, input is about 3.67 mW. The 65–85% sensitivity is 4.09–3.35 mW. This excludes MCU sleep, logic and switch leakage, communications and any external disconnect consumption. The 5 mW target allows 417 µA total at 12 V. Measure the complete input with the harness attached. Also measure awake idle, PWM and loaded hold separately.

## Current sensing and first bench checks

* [STM32G431](https://www.st.com/resource/en/datasheet/stm32g431rb.pdf) TIM1 drives PA8–10. Begin with center-aligned 20–25 kHz. PA1, PA7 and PB0 feed OPAMP1–3 in non-inverting ×16 PGA mode. PA2, PA6 and PB1 expose outputs. Confirm ADC1/2 routing, simultaneous sample windows, settling and reconstruction before closing the loop. A fixed pair of low sides cannot be assumed valid at every duty cycle.
* At a conducting 0.1 Ω shunt the nominal biased input is (V33 + 33 × Vshunt) / 34. The amplified output is 1.561 V + 1.553 V/A × signed phase current. Calibrate all offsets. Compare the raw and amplified signals through reversals. Verify pole count and rotor delay against a reference, particularly with a filtered I²C encoder.
* U4 compares each biased input with V33 / 19. The fourth comparator checks VM / 51 against the same reference. Nominal thresholds are **+0.794 A** and **8.91 V**. Only positive conducting shunts are monitored. Negative current, high-side intervals, thermal overload and sensor loss require other controls. Do not treat the comparator as a bidirectional motor current rating.
* At nominal V33, varying each divider, bias resistor and shunt independently by ±1% and comparator offset by ±7 mV gives 0.662–0.928 A. This screen excludes temperature, bias currents, rail error, parasitics and delay. The earlier 0.629 A wing case has little margin and the 0.755 A case may trip. The 0.512 A rudder estimate has more headroom. Characterize both motors before choosing gearing or raising a limit.
* With J5 open, verify TP1 and TP2 rails against TP13 ground. Check TP10 reference, TP11 clear and TP12 enable through faults and supply cycles. Inject current through each shunt with the bridge disabled and monitor TP7–9 and TP3–5. Then check PWM interference and actual disable latency with a current-limited fixture. Reject nuisance trips or automatic restart. Verify encoder loss, thermistor open/short, stalls and external authority removal before loaded trials.

## Assembly and evidence

Plan four layers, green 1.6 mm FR4 and top-only reflow. The 70 placements use 17 Basic and 10 Extended codes, with 60 Basic placements. Public JLC listings showed Economy support on the review date. Recheck availability, feeder charges and underside inspection with a live match. Wire pads, SWD and 13 probes require no purchased parts. SWD is on the rear. Its project copy removes the board-only attribute for schematic ownership. The rear logo carries S1 Rev D.

Keep the buck switching loop compact. Place separate VM bypass capacitors by pins 4 and 11. Route each shunt as a Kelvin pair to a quiet reference. Review U2's PWP0028C land pattern, six paste windows, exposed pad ground connection and thermal vias with the assembler. Check effective ceramic capacitance under bias, wire gauges, mechanical strain relief and footprint orientation.

The exported XML was compared by pin group with the design schedule including generated names and intentional no-connects. KiCad loaded all footprint types and their numbered pads matched. These checks catch wiring and pad-number errors but cannot establish package dimensions, firmware timing, protection performance or power consumption. The placement passes parity and has no geometric DRC violations. U5 has a local 0.15 mm pad-to-pad rule per the [JLC capabilities](https://jlcpcb.com/capabilities/Capabilities). Only the U8 bypass is routed. 215 connections remain open. Placement.csv is a mechanical locator with centered coordinates, unsuitable for machine placement. No CAM, firmware or hardware qualification is included.

## Output feedback changes

[U8](https://jlcpcb.com/partdetail/2245651-AS5600LASOP/C2153603) replaces the remote SPI output encoder. C29 bypasses pins 1 and 2 on VENC. R6 changes from 100 kΩ to 4.7 kΩ and R32 adds the other pull-up. PB3 is SCL and PB5 is SDA on a dedicated software I²C bus. Disable trace, use open-drain GPIO and check reset pulls. PB4 can capture the optional PWM output after configuration. PC13 is unused. Leave PGO open and DIR low. Check raw angle, field status and direction at startup. Avoid permanent programming during bring-up. The rotor remains on I²C1 with separate wires. Both sensors share VENC and therefore share power faults.

The [AS5600L datasheet](https://www.mouser.com/datasheet/2/588/asset_pdf_25493150-3419407.pdf) specifies up to 6.4 mA in continuous mode. Relative to the earlier 3 mA output allocation, allow up to 13.3 mW extra at the input using 3.318 V and 85% efficiency. Recheck the 80 mW electronics target. Test reduced polling only against measured feedback latency. Check standby with VENC off.


## Internal board

The 50 × 30 mm Rev D board uses the Rev C circuit and assembly BOM. The output sensor remains at (+17, 0). Three mechanical holes mate to independent seats. The profile holes are unplated cutouts on Edge.Cuts. Verify the drill and finish tolerances with the fabricator. Reserve the three seat circles on User.Drawings for hardware and the central swept area around U8 for sensing. Keep the edge free for the 51 × 31 housing pocket. The legend EN denotes J2 PERMIT. The six rear pogo pads are available with the printed lid off. Check the probe body against the two nearby fasteners and housing wall.

U8 and its local bypass retain their connections. J5 and J6 moved to make room for the supports. R10 moved with J6. Keep thermistor wiring away from the driver during routing. Hand-wire pigtails on the inward face and trim the soldered tails before closing the lid. Check J3 wire bends against the motor feedthrough. See [integration drawing](../S1-Integration.pdf) and [housing notes](../README.md). The board size and 0.5 mm minimum IC lead pitch are within the [JLC Economy capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). The supplier has not reviewed the layout.
