# Common 2804 servo controller

17 December 2026 · Wing and rudder · Hardware selection for bench work

Start with one top-assembled board per actuator. Use the W1F STM32G431CBT6, a DRV8313PWPR three-phase bridge and a TPS560430XDBVR 3.3 V buck. Populate identical boards and select gear ratio, direction, zero, current limit and travel in configuration. Default to disabled when the axis profile is missing or corrupt. A 2804 frame size alone does not identify the winding.

## What is integrated?

| Candidate | Hardware still needed | Decision |
|---|---|---|
| [STSPIN32G4](https://www.st.com/resource/en/datasheet/stspin32g4.pdf) | Six external power switches, current shunts, buck passives and gate networks | Best integrated MCU and gate driver. Keep as challenger if 2804 headroom or thermal margin fails. The internal MCU supply shares the motor supply architecture, so check independent logic startup. |
| [STSPIN32F0A](https://www.st.com/resource/en/datasheet/stspin32f0a.pdf) | Six external power switches, shunts and gate networks | Low IC cost, but 32 KB flash, 4 KB SRAM and 16 GPIO constrain the bootloader, feedback and diagnostics. |
| [G431](https://www.st.com/resource/en/datasheet/stm32g431cb.pdf) + [DRV8313](https://www.ti.com/lit/ds/symlink/drv8313.pdf) | Three shunts, bias and filtering, logic buck | First prototype. Integrated power MOSFETs, separate phase returns, low operating bias, leaded packages. Use MCU op amps and dual simultaneous ADC capture. |
| G431 + [STSPIN830](https://www.st.com/resource/en/datasheet/stspin830.pdf) | Three shunts, bias and filtering, logic buck | Smaller alternative. Standby at 45 µA, enabled without switching at 2.7 mA typical. Higher conduction loss at 1 Ω per pair. Verify SNS protection in three-shunt mode. |
| G431 + [DRV8316CT](https://www.ti.com/lit/ds/symlink/drv8316c.pdf) | Sense outputs and buck passives | Integrated sensing and buck save parts. At 25 kHz with buck off the operating current is 10 mA typical at 24 V. The ±50 mA zero-current offset bound needs calibration. Its switched logic supply must not defeat startup checks. |

## Assembly and sourcing

[Parts snapshot](servo_parts.csv) records JLC public service eligibility and separate JLCSearch index results. USD values are flat estimates. Blanks are unknown. Never combine a price on one stock code with availability on another. The F0ATR public listing showed 643 at $3.4369 for one versus 670 at $3.2028 in the index. Confirm in the actual parts matcher.

Use green four-layer FR4, 1.6 mm, one populated face, wire pads for hand-installed pigtails and rear [SWD contacts](../../swd/cad/SWD.md). Retain the [shared identification footprint](../../../libraries/kicad/README.md) and no fitted brake circuit for the first test. Keep lead pitch at least 0.4 mm per [Economy capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Use common Basic passives where available and the same shunt code three times. The LQFP48 MCU costs less in this snapshot than either UFQFPN alternative and reserves pins for diagnostics. Keep the bridge thermal pad, stencil segmentation and via clearances under explicit review.

| Three core ICs | Index USD per board | At 5 assembled including shared fixed fees | At 10 |
|---|---:|---:|---:|
| G431 + DRV8313 + TPS560430X | 10.12 | 13.91 | 12.02 |
| G431 + STSPIN830 + TPS560430X | 8.80 | 12.58 | 10.69 |

Arithmetic uses [JLC fees](https://jlcpcb.com/help/article/pcb-assembly-price) of $8.18 setup, $1.53 stencil and three $3.07 extended feeders divided across one batch. Excludes PCB, other components and feeders, joint charges, inspection, shipping and tax. At 1–10 inspected components, add $1.64 per inspected part. Confirm treatment of the HTSSOP underside pad. The QFN bridge costs $1.326 less before inspection. These differences alone cannot establish a lower assembled price. No purchasing, layout, CAM or DRC has occurred.

## Control and power interfaces

* Feed the [TPS560430X](https://www.ti.com/lit/ds/symlink/tps560430.pdf) from the protected actuator logic branch ahead of bridge isolation. Keep [PS1](../../power_supervisor/cad/README.md) authority and local isolation independent. Require valid angles and fresh permission before enabling the bridge. Use a hardware inhibit with local pull-downs, nFAULT capture, latched overcurrent shutdown and no automatic restart on renewed power. Do not use the bridge's 10 mA regulator for the logic.
* Drive IN1–3 from TIM1 at 20–25 kHz center-aligned, initially PA8–PA10. Synchronize ADC1/2 sampling and choose two valid low-side windows from three shunts. Reconstruct the third current. Start with 100 mΩ Kelvin-sensed resistors and an effective gain of 16 with midrail bias. At ±0.8 A the ideal signal is 1.65 ± 1.28 V. Validate amplifier common-mode, settling, offsets and saturation during faults. The driver's 3–5 A overcurrent protection cannot protect a 1 A motor by itself. Add independent fast current trips and a winding thermal limit.
* Reserve one 3.3 V I²C bus for the [DFRobot motor encoder](https://www.dfrobot.com/product-3005.html), SPI for independent absolute output feedback, UART, SWD, bus voltage and temperature inputs. A second fixed-address AS5600 would need a separate bus or mux. These are resource reservations pending package pin and DMA checks.
* At 1,662 rpm and seven pole pairs the electrical frequency is 194 Hz. A 0.286 ms delay corresponds to 20° electrical before transport. This is a sensitivity using the fastest listed [AS5600 slow-filter step response](https://www.mouser.com/pdfdocs/AMS_AS5600_Datasheet_EN.PDF#page=28), not measured phase lag. Timestamp rotor samples, predict angle to PWM time, measure error through reversals and provide an SPI rotor option if necessary. Switch encoder power only when released. Verify no backfeed through signal pins.
* Power removal releases a backdrivable drivetrain. Check coast, overspeed and bus rise under external drive with isolation open. Provide local transient protection and determine energy absorption before motion testing. Motor holding is available only while powered and authorized. No passive holding or regeneration credit.

## Screening calculations

These are component sensitivities using the previous 2804 trial points and [W105 replay](assembly_current.md). They do not rerun vessel dynamics or change the registered configuration. The 0.75 Nm rudder target is provisional. The 2.25 Nm external wing challenge exceeds the existing gross governor once friction is included. It is a bench sizing case and does not authorize a higher limit.

Use Kt = 8.27/220 in peak phase units following [ODrive](https://docs.odriverobotics.com/v/latest/articles.html), Rphase = 2.3 Ω, Lphase = 0.86 mH, friction = 0.02 Nm. For ratio G and efficiency η, I = (external load + friction)/(G η Kt). With mechanical motor speed ω = G times shaft speed, estimate minimum DC voltage as √3 times the magnitude of (2 Kt ω/3 + I R, 7 ω Lphase I). Approximate R by Rphase + 0.24 Ω conducting switch + 0.10 Ω shunt. Counting full shunt resistance is conservative for PWM. Excludes acceleration, drag, temperature rise, dead time, supply drops and sampling reserves.

| Axis | G | η | Shaft rad/s | Estimated peak A | Minimum V |
|---|---:|---:|---:|---:|---:|
| Wing | 100 | 0.80 | 1.45 | 0.755 | 9.81 |
| Wing | 110 | 0.80 | 1.45 | 0.686 | 10.13 |
| Wing | 120 | 0.80 | 1.45 | 0.629 | 10.49 |
| Wing | 120 | 0.65 | 1.45 | 0.774 | 11.18 |
| Rudder | 50 | 0.80 | 2.00 | 0.512 | 6.70 |

The reference lists 0.4 A rated and 1 A maximum without establishing equivalence to peak q current. Use short current-limited tests. Test the actual motors before selecting gearing.

For enabled electronics, budget 6 mA for MCU and analog, 6.5 mA for rotor feedback and 3 mA for output feedback at 3.3 V. At 85% buck efficiency this is 60 mW. Adding 1 mA at 12 V for bridge bias gives about 72 mW per axis before load-dependent losses. The 6.5 mA is an encoder maximum and the other logic currents are allocations. TI specifies 1 mA typical and 5 mA maximum at 24 V below 50 kHz. Substituting 5 mA at 12 V would raise the screen to 120 mW. Measure under PWM. At 0.63 A peak, the bridge and shunt conduction allowance alone is approximately 0.20 W using 1.5 I² × 0.34 Ω.

For disabled standby below 5 mW per unit at 12 V, total input must stay below 417 µA. The bridge's 500 µA typical sleep figure at 24 V motivates physical VM disconnection. The buck's 80 µA typical non-switching current leaves about 337 µA at the input for all other losses. Verify at actual battery extremes with encoder supplies off, MCU asleep and UART attached.

First test one controller with both motor samples. Measure disabled, idle PWM and loaded hold separately. Log bus voltage/current, phase currents, rotor and output angles and temperatures during loaded starts, small reversals, encoder loss, jams and authority removal. Check 10.8 V and 12 V at the bridge. Compare the active electronics against 80 mW, and replay matched trajectories before carrying any savings into the vessel budget.

