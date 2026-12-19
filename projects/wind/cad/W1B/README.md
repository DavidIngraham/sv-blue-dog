# W1 Wind Rev B

The bench question is whether a single 40 kHz burst can produce two usable reflected arrivals around one central post. Rev B is an experimental design. The wired Calypso remains the installation reference.

Open [the KiCad 10 project](W1B_Wind.kicad_pro) with the Wind libraries and both library tables beside it. Use the [schematic](W1-Schematic.pdf), [probe and rework maps](W1-Bench.pdf), [fixture drawing](W1-Geometry.pdf), [selector schedule](W1-Frame.csv), [assembly BOM](W1-BOM.csv) and [planning costs](W1-Plan.csv). [Placement](Placement.csv) and [contact coordinates](Pads.csv) are in millimeters right and down from the upper left of the 60 mm square enclosing the board, viewed from above with J2 at the top.

![Component side](W1-Front.png)

## Build the comparison fixture

Seat four sealed CUSA-TR65-065-2200-TH68 elements face down in compliant seats on a 40 mm circle. Clock the asymmetric beams consistently and record relative polarity. Start parallel. Use a 58 mm flat aluminum reflector 25 mm below the face centers and a removable 6 mm OD hollow center post terminating under the deck. Route the harness through the post and radially below the board to J1. The PCB has no center hole. Provide a rim seat and strain relief. Check bore, seals, wire bend, face flatness, cable clearance and the provisional 66 × 50 mm envelope before tooling.

The post blocks opposite chords. The four adjacent chords pass 14.14 mm from the axis. Subtracting 3 mm post radius, an assumed 8 mm beam radius and 1 mm assembly allowance leaves 2.14 mm. This only screens geometry. At 29.5° off normal, measure both neighbor amplitudes as each can rotates. Sweep post size and compare with an externally supported reflector to expose scattering and wake. Verify the full beam along each leg.

## Electrical interfaces

Regulated 5 V at J1.1, return J1.2, 3.3 V head TX and RX at J1.3 and J1.4, 115200 baud crossed to host. No outdoor cable or reverse protection. TP34–38 are GND, SWCLK, SWDIO, NRST and voltage sense. Never power through debug or serial. Use differential probes. Never ground either bridge output or piezo terminal. Remove power before rework.

| Function | Address high / low | Enable | Signal path |
|---|---|---|---|
| Transmit | PA10 / PA9 | PA11 TEN | PA8 / PA7 TIM1 CH1 / CH1N to U6, PA12 RUN, U7 selects P and M |
| RX1 | PA5 / PA4 | PA6 SEL | U2 → U3 → TP15 → PA0 ADC1 IN1 |
| RX2 | PB5 / PB4 | PB6 SEL2 | U8 → U9 → TP45 → PA1 ADC2 IN2 |

All selector addresses are 00 A/J2, 01 C/J3, 10 B/J4 and 11 D/J5. Each receives the protected taps through 1 kΩ. Only U7 switches drive, through 330 Ω per lead. Verify 5 V mux excursions, reverse current and charge injection including coast, power sequencing and impact. A nominal 10 V differential reversal across 660 Ω suggests about 15 mA before switch impedance. This does not qualify transient stress. Check board clearance, solder mask, plated holes, annular rings, stencil, VDDA droop and analog return paths with the supplier. Four layers use front signal, ground, 3.3 V and rear signal, 1.6 mm nominal, 0.125 mm track/space and 0.45/0.20 mm vias. U6 uses a display proxy. Flying leads and mechanics are omitted.

## Capture contract for firmware

1. On boot, reset or abort, force PWM low and RUN, TEN, SEL, SEL2 low. Stop triggers and DMA, discard incomplete pairs and clear stale flags. Drive PB0 low only after deselection. Establish GPIO defaults before timer alternate functions. Check PB3 marker ownership against debug. Confirm the internal oscillator and PLL against an external time reference over temperature.
2. With current limiting and 2.2 nF C0G dummy loads, check the rails and TP20 near 2.5 V. Its divider alone has a 50 ms time constant. Wait for stable cold bias. Set PB0 high, then check TP14 and TP44 near 1.65 V. The 2 ms warm startup allowance needs measurement.
3. Change addresses only while disabled. Reject any TX/RX match or duplicate receiver. Arm calibrated 12-bit regular simultaneous ADC1/ADC2 with identical sampling times, common trigger and DMA from ADC12_CDR. Plan 1 MS/s per channel, ADC1 low half and ADC2 high half, 1,024 words per burst. A 4,096-byte buffer holds one pair. Four raw pairs need 16 KiB. Verify latency, overrun and memory placement before streaming. UART carries summaries, not continuous raw samples.
4. Assert both RX enables, then TEN and RUN. Allow at least 100 µs driver wake. Start sampling with the first transmit edge, mark on PB3 and check TP18/19 against TP47/48. Emit eight complementary cycles, force both inputs low for coast, drop RUN and isolate U7 after checking decay. Keep both receivers active through capture. Disable selectors before advancing. Check a full 3 ms slot with pretrigger on the scope. Never blank the first 200 µs.
5. Fire A→C,D then C→A,B then B→D,C then D→B,A. Repeat with receiver assignments exchanged. In the sequential control use RX1 alone with SEL2 low and retain both powered amplifiers. Keep the same slot and processing assumptions. On clipping, missed trigger, DMA overrun or a missing reciprocal mate, preserve the raw record and flag the affected estimate invalid. Never substitute zero or a previous sample.

## Discriminate the arrival

Start with A transmitting. Compare quiet, PWM with U6 asleep, enabled drive into dummies, mounted elements without reflector, then gaps of 25 and 29 mm. Keep probes, gain, cable routing and trigger fixed. Compare TP10 minus TP9 and TP40 minus TP39, then TP12/42, TP13/43 and TP15/45. Inspect envelope and phase. The 57.45 mm path predicts 167.48 µs at 343 m/s. Look for a 20.65 µs later arrival on both channels with fixed switching artifacts. Both ideal arrivals overlap the burst. Repeat across all directions, dry and wet.

Lift a transmitter's two receive taps or a receiver's two drive arms separately to isolate coupling. Restore each pair. Never drive a disconnected port. Compare the same path through alternate channels in still air and reversed flow. Half the change in the same-burst receiver difference after swapping estimates relative chain delay under stationary conditions. Calibrate absolute delays separately. Common TX delay cancels in a same-shot difference but can differ between reciprocal shots.

Use delay-corrected reciprocal times on AC and DB for +X, AD and CB for +Y. Map these diagonal axes into the vessel frame after surveying orientation. The near-zero scale is 0.481 µs per m/s, so 0.1 m/s corresponds to about 48 ns. Check interpolation bias against known delays. Compare both paths before combining. Shared launch, post wake and wetting can correlate errors. Test one disabled element and disagreement cases before claiming degraded operation.

Integrate J1 voltage times current over complete seconds including sleep, recharge, UART and retries with the debugger removed. R1 measures total input, R2 isolates bridge VM, R3 covers both switched amplifiers. Report idle, peak, startup, dry, wet and retries separately. Planning estimates at 1 Hz are 1.40 mW concurrent, 2.25 mW sequential and 2.64 mW for two concurrent attempts against a provisional 5 mW. The $83.11 subtotal reaches $99.73 with 20% contingency. Obtain quotes for all allowances, particularly 113 passives and clamps. Assembly, freight and tax are excluded.

[Checks](Checks.json), [ERC](erc.rpt) and [DRC](drc.rpt) cover configured design checks only. Firmware, fabrication review, calibrated airflow, endurance, immersion recovery and installed performance remain open.

Consult the [STM32G431 data sheet](https://www.st.com/resource/en/datasheet/stm32g431k6.pdf), [dual ADC reference manual](https://www.st.com/resource/en/reference_manual/rm0440-stm32g4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf), [TMUX1209](https://www.ti.com/lit/ds/symlink/tmux1209.pdf), [DRV8210P](https://www.ti.com/lit/ds/symlink/drv8210p.pdf) and [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf). Stock land patterns and the modified U6 model reference derive from the KiCad Libraries team under [CC BY-SA 4.0 with the KiCad design exception](https://www.kicad.org/libraries/license/).
