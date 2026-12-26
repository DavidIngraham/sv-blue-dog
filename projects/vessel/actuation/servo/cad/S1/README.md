# S1 Rev D.3 · Common 2804 servo

18 December 2026 · KiCad 10 · Routed bench design for one wing or rudder axis

Open **S1_Servo.kicad_pro** with the KiCad 10 standard footprint libraries installed. The editable board, schematic, local symbols and custom footprints are the source. [PDF](S1-Schematic.pdf) · [Pin schedule](S1-Pins.csv) · [Checks](Checks.json) · [ERC](erc.rpt) · [DRC](drc.rpt) · [Assembly BOM](JLC-BOM.csv) · [Parts and listing links](Sourcing.csv)

Use the same population on both axes. Each requires its own verified profile for winding, pole pairs, angle offset, gear ratio, direction, travel and current limit. Leave motion disabled if the profile is absent or corrupt. This package implements the electrical proposal from the checkout's projects/simulation/analysis/servo_controller.md. The [SC-01 electrical screen](../../../../../../models/science/budget.sysml) supplies trial profiles. No motion is authorized.

## Wiring

| Port | Numbered contacts in order | Interface |
|---|---|---|
| J1 | VIN, GND, VM, GND | Protected logic input and independently switched motor input, common return. Direct protected 4S, 10–16.8 V at the source. Start on an emulator. Check numbers carefully because the drawing groups pins by function. |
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

**Direct 4S.** [PD1 Rev D](../../../../power/distribution/cad/README.md) provides switched logic VIN and independently interrupted VM. D1 is [SMBJ18A](https://www.lcsc.com/product-detail/C435935.html). R8/R9 now use 330 kΩ / 33 kΩ to preserve VM / 11. C15 gives a 300 µs filter. This is telemetry only. A 16.8 V input gives 1.53 V at the ADC. Update firmware scaling and test ADC injection with logic off. Verify winding current, ripple, minimum-speed control, backdrive and full-pack braking with the physical stop open and with the battery refusing charge. A pulse suppressor alone cannot absorb sustained braking. Leave motion disconnected pending verification. The 2804 bench design has a lower trip than the simulated V2 drive. Do not transfer V2 performance to this board.

**Standby screen.** Three 103 kΩ paths, the 38 kΩ reference, the 73 kΩ feedback divider and 100 µA typical [LMV339](https://www.ti.com/lit/ds/symlink/lmv339.pdf) bias total 329 µA at 3.318 V. With 75% assumed conversion and 80 µA buck bias, partial input is 2.26–2.80 mW per unit over 10–16.8 V with VM open and stationary. Include MCU sleep, UART, switched sensor leakage and external backfeed when testing the 5 mW goal. R14–16 use [3 kΩ C4211](https://www.lcsc.com/product-detail/Chip-Resistor-Surface-Mount-UniOhm_3KR-3001-1_C4211.html) and R17–19 use 100 kΩ. The 100 pF input pole now has a 0.291 µs time constant. Verify PWM aperture and asynchronous clear latency.

## Bench profiles and returned energy

Wire J51 to wing and J52 to helm, each straight through to J1 by number. VC1 requires separate crossed UART pairs and active-high permission outputs to J2. PD1 J31 carries supervisor communications. Do not splice S1 onto that port. Both axes share VIN and VM. An idle axis still sees VM when its neighbour moves. Keep its local latch cleared. Release both UARTs and permissions before cutting shared VIN.

| Axis | Proposed ratio | External sizing load | Peak phase A at 80% / 65% efficiency | Trial rad/s | Ideal V required at 0.45 A |
|---|---:|---:|---:|---:|---:|
| Wing | 182.776∶1 | 2.25 N·m | 0.413 / 0.508 | 1.45 | 13.62 |
| Wing low bus | 182.776∶1 | 2.25 N·m | 0.413 / 0.508 | 0.80 | 8.43 |
| Helm | 99.021∶1 | 0.75 N·m | 0.259 / 0.318 | 2.00 | 10.69 |

These are short-duration sizing points using the [220 Kv surrogates](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/sailing/analysis/servo_controller.md). The earlier 120:1 wing needs 0.629 A even at 80%. Preserve the vessel governor. Both external challenges exceed net capability with all losses and gross limits applied. Gear fit, winding, thermal duty, zero, direction, travel and firmware remain unverified. Treat 0.55 A as a provisional absolute phase peak including ripple in either direction. The reference motor's 0.4 A rating needs a verified current convention. Reject V2 profiles. No sustained rating follows.

At 10 V consider only the slow wing point and a slower helm schedule. Validate loaded VM against both the voltage demand and worst undervoltage corner with measured headroom before permitting any trial. Reject missing measurements, unattainable torque or speed and unverified profiles. At 14.4 V the 95% ceiling allows 13.68 V, only 0.06 V above the fast point before timer quantization and losses. Require a new permit and ARM edge after a trip.

## Firmware contract

The [S1 firmware module](../../firmware/README.md) implements 25 kHz centre-aligned PWM, an effective voltage ceiling of 16 V, and a second ceiling of 95% of measured VM for low-side sampling. The tighter limit applies. Peak q command is 0.45 A. The sampled current vector trips at 0.46 A and the absolute phase ceiling is 0.55 A. The 0.40 A filtered RMS limit uses one second of exponential averaging per phase. The provisional winding monitor derates linearly above 50 °C and trips at 60 °C. Calibrate the NTC independently.

At 16.8 V and 80% of nominal inductance, the calculated ripple bound is ±81.4 mA. Both simple sizing currents fit the command at 80% transmission efficiency. At 65% only the helm current fits. At the latter efficiency the component estimates are 1.99 and 1.07 N·m before the gross ceiling, rotor drag and rotary seals. Apply the [installed shaft check](../README.md) separately. Do not substitute the hardware trip for the command ceiling. The module still requires ADC, sensor, watchdog and startup integration. See the firmware notes for measurement and thermal assumptions.

## Motor procurement

Use two [DFRobot FIT1034](https://www.dfrobot.com/product-3005.html) motors for characterization. The listed price is $18.90 each, $37.80 per pair before taxes and delivery. [DigiKey 1738-FIT1034-ND](https://www.digikey.com/en/products/detail/dfrobot/FIT1034/28531127) is an alternate channel. Confirm stock for two. Verify the cable by continuity before connecting the 3.3 V AS5600 to J3 and phases to J5. The supplied motor does not establish J6 thermistor installation. Its 34.5 × 19.5 mm body matches the trial envelope. Verify fasteners, shaft coupling and encoder lead clearance.

The listing gives 7.4–16 V, 220 Kv, seven pole pairs, delta connection, 2.3 Ω and 0.86 mH phase values. Also reported are 5.1 Ω and 2.8 mH winding values. Resolve terminal conventions on the bench. Do not assume that the stated 1 A maximum is a q-axis rating. **Direct 4S is selected.** The supplier range is recorded separately from the 10–16.8 V controller bus. S1 limits the commanded vector. Verify pulse stress, RMS current and temperature on a current-limited emulator before operation. Verify 2600 RPM rated speed against the fast 2531 RPM wing point.

The [RCTimer GBM2804-HS](https://www.rctimer.com/rctimer-gbm2804-hollow-shaft-brushless-gimbal-motor-p0445.html) at $10.94 uses 145 Kv, 100 turns and a different mount. The [DomoticX MOT-3012-3F2804](https://domoticx.net/webshop/bldc-3-fase-ptz-gimball-motor-20v-24vdc-210kv-gat-62mm-2804/) is listed for 20–24 V at 210 Kv. Neither substitutes directly for this profile.

## Local brake and energy capture

See schematic block 04. The [ATL431LIBIDBZR](https://www.ti.com/lit/ds/symlink/atl431li.pdf) pulls down the [AO3401A](https://www.aosmd.com/pdfs/datasheet/AO3401A.pdf) gate through R37. R36 returns it to VM. R35 senses the drain to provide positive feedback. R33 and R34 must be 0.1%. R38–41 are four parallel [180 Ω CRCW1206-HP](https://www.digikey.com/en/products/detail/vishay-dale/CRCW1206180RFKEAHP/5326948) pulse resistors. Verify part numbers from Sourcing.csv before loading the BOM. Blank distributor codes require sourcing.

The brake uses VM alone and remains connected when J50 opens. It limits bus rise and cannot hold a shaft or guarantee a stop. The bridge must first transfer mechanical work to the bus. A disabled bridge can coast. No local supply current is required with VM at zero. At 14.4 V the brake divider draws about 62 µA. Together with the revised ADC divider this gives 102 µA instead of 131 µA per axis before component leakage. Measure both states including hot leakage and backdrive.

The ideal resistor network closes at 18.45 V and releases at 17.55 V. The 45 Ω load takes 7.57 W at turn-on. Treat each board as the only responding sink. The reference, bias and divider sensitivity gives 18.12–18.78 V rising and 17.23–17.87 V falling. This omits cathode-voltage dependence, nonlinear switching, board contamination and wiring overshoot. D1 remains the independent transient suppressor. The two plate inertias store 12.47 mJ. At full charge the 84 µF nominal bus accepts only 1.75 mJ before 18 V.

The [delay calculation](../../../../power/distribution/analysis/quiescent.py) injects 4.76 W for 2.62 ms into one bank with no receptive pack. At half nominal capacitance the shared bus reaches 18.90 V with 20 µs delay. The isolated board reaches 19.28 V. At 100 µs the isolated prediction crosses the 20 V comparison level and reaches 21.16 V without D1. This flags a failed margin test. No response time is measured. Include rotor inertia, repeated wave backdrive, actual capacitance, wiring and D1 conduction in physical tests.

**Keep motion inhibited.** Inject controlled pulses into each disconnected motor bus with J5 open, V33 absent and J50 open. Measure U9, gate swing, current, release, D1 onset and temperature. Repeat with the second board, stop interruption and pack refusal. Check no restart. Test open and stuck switches with limited energy. A shorted Q1 would dissipate 6.27 W at 16.8 V, below the upstream fuse trip current and above the four resistors' combined 3 W nominal rating. Resolve independent thermal cutoff or fault interruption before deployment. Check [pulse derating](https://www.vishay.com/docs/20043/crcwhpe3.pdf) and lid temperature. No continuous braking rating is established.

At the fast trial speeds the estimated open-circuit line peaks are 11.33 V and 5.21 V. Passive return to a 14.4 V pack is unlikely. Controlled regenerative switching would need an authorized receptive battery and a verified return path through PD1. One full paired stop each minute for 14 days gives only 0.070 Wh of ideal plate energy. External wind and water work, rotor inertia and actual duty remain unknown. Log signed VM and battery power together before considering energy credit.

## Current sensing and first bench checks

* [STM32G431](https://www.st.com/resource/en/datasheet/stm32g431rb.pdf) TIM1 drives PA8–10. Use center-aligned 25 kHz with a common low-side interval of at least 2 µs. PA1, PA7 and PB0 feed OPAMP1–3 in non-inverting ×16 PGA mode. PA2, PA6 and PB1 expose outputs. Confirm ADC1/2 routing, simultaneous sample windows, settling and reconstruction before closing the loop. A fixed pair of low sides cannot be assumed valid at every duty cycle.
* At a conducting 0.1 Ω shunt the nominal biased input is (3 × V33 + 100 × Vshunt) / 103. The amplified output is 1.546 V + 1.553 V/A × signed phase current. Calibrate all offsets. Compare the raw and amplified signals through reversals. Verify pole count and rotor delay against a reference, particularly with a filtered I²C encoder.
* U4 compares each biased input with V33 / 19. The fourth comparator checks VM / 51 against the same reference. Nominal thresholds are **+0.803 A** and **8.91 V**. Only positive conducting shunts are monitored. Negative current, high-side intervals, thermal overload and sensor loss require other controls. Do not treat the comparator as a bidirectional motor current rating.
* At nominal V33, ±1% resistors and shunts, ±7 mV offset and ±250 nA input bias including four reference loads give 0.645–0.965 A and 8.10–9.75 V. These are 25 °C sensitivities. Sweep rail, temperature, interference and delays. The earliest modeled trip is only 95 mA above the provisional phase limit. Hardware protection cannot enforce the software limit.
* With J5 open, verify TP1 and TP2 rails against TP13 ground. Check TP10 reference, TP11 clear and TP12 enable through faults and supply cycles. Inject current through each shunt with the bridge disabled and monitor TP7–9 and TP3–5. Then check PWM interference and actual disable latency with a current-limited fixture. Reject nuisance trips or automatic restart. Verify encoder loss, thermistor open/short, stalls and external authority removal before loaded trials.

## Assembly and evidence

Six copper layers with two return planes, 1.6 mm nominal thickness, filled and capped through vias, two-sided reflow. Confirm process capability before ordering. The 81 fitted devices use 35 BOM lines, including 11 rear placements. Recheck sourcing and assembly fees. U2 has twelve thermal vias under its exposed pad. Review shunt pickups and return paths for shared impedance. Test current-trip timing and current-sense error before connecting a motor.

KiCad reported zero ERC, DRC, unconnected or parity issues. The [pin check](Checks.json) compares all 308 endpoints against the schedule. U5 retains its 0.15 mm pad-to-pad rule. Verify the tightest seat clearance at C21, 0.225 mm to the footprint bounding box before tolerances. Placement.csv is a centred mechanical locator. No hardware or firmware qualification is included.

## Output feedback changes

[U8](https://jlcpcb.com/partdetail/2245651-AS5600LASOP/C2153603) replaces the remote SPI output encoder. C29 bypasses pins 1 and 2 on VENC. R6 changes from 100 kΩ to 4.7 kΩ and R32 adds the other pull-up. PB3 is SCL and PB5 is SDA on a dedicated software I²C bus. Disable trace, use open-drain GPIO and check reset pulls. PB4 can capture the optional PWM output after configuration. PC13 is unused. Leave PGO open and DIR low. Check raw angle, field status and direction at startup. Avoid permanent programming during bring-up. The rotor remains on I²C1 with separate wires. Both sensors share VENC and therefore share power faults.

The [AS5600L datasheet](https://www.mouser.com/datasheet/2/588/asset_pdf_25493150-3419407.pdf) specifies up to 6.4 mA in continuous mode. Relative to the earlier 3 mA output allocation, allow up to 13.3 mW extra at the input using 3.318 V and 85% efficiency. Recheck the 80 mW electronics target. Test reduced polling only against measured feedback latency. Check standby with VENC off.


## Internal board

The 50 × 30 mm Rev D.3 board retains the Rev D mounting pattern. The output sensor remains at (+17, 0). Three mechanical holes mate to independent seats. The profile holes are unplated cutouts on Edge.Cuts. Verify the drill and finish tolerances with the fabricator. Reserve the three seat circles on User.Drawings for hardware and the central swept area around U8 for sensing. Keep the edge free for the 51 × 31 housing pocket. The legend EN denotes J2 PERMIT. The six rear pogo pads are available with the printed lid off. Check the probe body against the two nearby fasteners and housing wall.

U8 and its local bypass retain their connections. Inspect the motor leads and thermistor routing against the installed supports. Hand-wire pigtails on the inward face and trim the soldered tails before closing the lid. Check J3 wire bends against the motor feedthrough. See the [direct cartridge installation and independent encoder datums](../README.md). The board size and 0.5 mm minimum IC lead pitch are within the [JLC Economy capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). The supplier has not reviewed the layout.
