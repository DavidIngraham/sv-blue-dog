# Which W1 receiver should I build by hand?

16 December 2026 · Feasibility review · [Rev B baseline](../../../cad/wind/W1B/README.md) · [Pin allocations](pins.csv) · [Placement ledger](placements.csv) · [Linear sensitivity](linear.csv) · [Run identity](check.json)

**I would prototype C1, a leaded STM32G431CBT6 with one TLV9062IDR dual amplifier.** The G474 can implement C2 with two more internal amplifiers, but saves six placements and about $1.32 before contingency under the assumptions below. The first amplifier sees the smallest useful signal and the largest relative switching disturbance. Keeping it external gives me a separate supply measurement, an accessible output and the option to change the part independently. No board revision is released by this study.

## Decision boundary

Keep the [Rev B configuration](../../../models/configurations/ultrasonic-wind-w1b.sysml), transducers, 5 V input, geometry and four-shot [selector schedule](../../../cad/wind/W1B/W1-Frame.csv) fixed. Each firing must yield two independent signed waveforms, including the first 200 µs. Both selectors must be swappable. Retain separate drive arms, protection, all four reciprocal paths, 1 Hz summaries, 3.3 V UART, SWD and access to both channels. Compare at the whole-head connector. The $100 parts target and provisional 5 mW allocation apply to a complete head. [Wind observation and cadence](../../../models/vehicle/requirements/wind.sysml) still require installed tests. Neither candidate has calibration, environmental or installation credit. The wired Calypso stays in the boat budget.

## Hand assembly

| Population | Rev B | C1 hybrid | C2 integrated |
|---|---:|---:|---:|
| Board placements with discrete resistors | 122 | 103 | 97 |
| With seven isolated resistor networks | 101 | 82 | 76 |
| Component terminals including exposed pads | 367 | 326 | 304 |

The terminal count excludes the 47 bare test lands and 12 wire lands on Rev B. The networks replace 28 two-terminal resistors with seven eight-terminal packages. They reduce picking and alignment, with **no reduction in solder joints**. Trial-fit an array before committing. I would use 0603 or larger individual passives and keep the 330 Ω and 1 kΩ pairs discrete on the isolation fixture if I expect to lift them frequently. That gives 94 placements on C1 and 88 on C2. The 32-pin Rev B QFN becomes a 48-pin LQFP. U6 remains a 2 mm WSON with an underside pad. Plan paste and local reflow for it. No claim of iron-only assembly or fit on the 60 mm PCB.

The [ledger](placements.csv) covers each Rev B assembly reference exactly once. A blank candidate cell removes the part. Repeated package IDs count once. C90–92 budget one additional VDD bypass and a local VREF+ pair. Check final decoupling and trace lengths during layout. Keep C10 and C11 on VDDA and reassess the drop across R7 with ADC, DAC and OPAMPs active. The ledger excludes optional debug parts. It is not a purchasing BOM.

* Use two isolated four-resistor packages each for [330 Ω](https://www.digikey.com/en/products/detail/yageo/YC164-FR-07330RL/5952698), [1 kΩ](https://www.digikey.com/en/products/detail/yageo/YC164-FR-071KL/5952643) and [100 kΩ](https://www.digikey.com/en/products/detail/yageo/YC164-FR-07100KL/5952600), plus one [47 kΩ](https://www.digikey.com/en/products/detail/yageo/YC164-FR-0747KL/5952734) for the mux drains. Retain individual 0.1% difference-stage ratios. Check array coupling between driven and listening ports, especially with a wet weak channel. A 10 V reversal into 660 Ω implies an initial 76 mW per 330 Ω element, above the array's 62.5 mW continuous rating. Check the pulse envelope and repetition rating before using those two networks. Leave drive resistors after U7.
* C1 removes the two second-stage networks, reference dividers, ADC isolators and their capacitors. One SOIC-8 dual replaces both quads. C2 additionally removes that dual, its bypass, U5, R9 and C4/C5. Retain R3 as an analog-supply measurement link in C2, upstream of R7. It then includes the MCU analog supply, so R3 readings across variants are not directly comparable. R1 is the budget measurement.
* With the original [planning allowances](../../../cad/wind/W1B/W1-Plan.csv) unchanged except the replaced active devices, C1 is $83.11 − $5 − $3.46 + [$7.10](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G431CBT6/10231567) + [$1.10](https://www.digikey.com/en/products/detail/texas-instruments/TLV9062IDR/7364940) = $82.85. C2 is $83.11 − $5 − $3.46 − $1 + [$7.88](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G474CBT6/12337551) = $81.53. With 20% contingency these are **$99.42 and $97.84**. These are indicative USD listings and unchanged allowances, excluding labor, tax and freight. The earlier volume-discount scenario is separate. A $0.49 increase before contingency puts C1 above target. Quote the actual batch including arrays, protection, PCB, housing and harness.

## Electrical allocation

[RM0440 §25.3.4–5 and ADC dual mode](https://www.st.com/resource/en/reference_manual/dm00355726-stm32g4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf), the [G431 data sheet](https://www.st.com/resource/en/datasheet/stm32g431k6.pdf) and [G474 data sheet](https://www.st.com/resource/en/datasheet/stm32g474cb.pdf) support these routes. I compared the common LQFP48 pin numbers with KiCad 10's STM32G431C and STM32G474C Tx symbols. The [complete allocation](pins.csv) is a paper pin check. No CubeMX project, board layout or working firmware is implied.

| Function | C1 | C2 |
|---|---|---|
| RX1 difference stage, plus / minus / output | TLV9062 pins 3 / 2 / 1 | OPAMP3 PB0 / PB2 / PB1 |
| RX2 difference stage, plus / minus / output | TLV9062 pins 5 / 6 / 7 | OPAMP4 PB13 / PB10 / PB12 |
| RX1 second stage | PA1 → OPAMP1 VINP0 → ADC1 IN13 | Same |
| RX2 second stage | PB14 → OPAMP2 VINP1 → ADC2 IN16 | Same |
| Common midrail | Buffered DAC1 OUT1 PA4 → PA3 and PA5 plus both first-stage references | Same |
| Diagnostic outputs | PA2 and PA6 with internal output disabled | Same |

Keep the Rev B protected differential taps and first-stage 1 nF coupling, 10 kΩ input, 100 kΩ and 22 pF feedback and matched reference branches. C1 uses U3 pins 8/4 for AV33/GND. C2 sets OPAMP3/4 to standalone with external feedback and external outputs. Its two output-to-PGA connections **run across copper**, not an internal crossbar. Reconnect D9–12 positive clamps to the appropriate powered analog rail in C2 and verify injection during shutdown. Do not rely on the clamps alone. Both options require a revised PCB.

Direct-couple the two first-stage outputs to the two PGA inputs. Use non-inverting ×8 with the bottom of each internal gain network brought out to VINM0, as in RM0440 figure 175. PA3 and PA5 must be tied to the quiet midrail. A ground-referenced ×8 stage driven from 1.65 V would immediately saturate. Check the buffered DAC load against the device's applicable resistive and capacitive limits, including both 22 pF reference branches through their networks, trace and probe capacitance. Do not put a bulk bypass directly on the DAC output. Check reference modulation with one channel clipped. If loading or interchannel error is excessive, budget a separate buffer or split references and revise counts. Direct coupling also passes first-stage offsets. Verify DC headroom at every gain.

For normal capture use OPAINTOEN=1 on OPAMP1/2. The outputs reach the ADC internally and the pins carry no live analog copy. Reserve PA2 and PA6 as pads. In a diagnostic run select external output and ADC1 IN3 / ADC2 IN3 with OPAINTOEN=0. Compare loading and phase with internal capture. Keep the pre-PGA outputs probeable in both modes. If continuous probing of the final ADC input is essential, validate external-output mode as the operating mode and remeasure power. The Rev B TP15/45 functions cannot be assumed unchanged.

Use PA8/PA7 TIM1 CH1/CH1N, PA9/PA10 USART1, PF0/PF1 GPIO for TX selection with the internal oscillator, PA11/PA12 for TEN/RUN and PA0 for the marker. Disable debug functions on PB3/PB4 while keeping PA13/14 SWD. Keep selector enables and RUN pulled low through reset. Set addresses with outputs disabled. Confirm boot behavior, UCPD pin defaults and timer alternate functions before applying drive.

## Timing, noise and power

At 3.3 V both data sheets specify at least 200 ns acquisition time on internal OPAMP outputs. A candidate 40 MHz ADC clock with 12.5 sampling cycles gives 312.5 ns and 25 total cycles give 625 ns per 12-bit conversion. Use the same clock and sample time, regular simultaneous mode, one hardware trigger every 1 µs and packed common-register DMA. Validate the actual clock tree, trigger latency, channel order and DMA bandwidth. Record 1,024 valid pairs per burst. One extra pretrigger dummy pair needs four extra bytes. Account for any erratum workaround before starting the measurement window.

ST documents VINM0 edge coupling and ADC sequencing limitations in the [G431 errata](https://www.st.com/resource/en/errata_sheet/es0431-stm32g431xx441xx-device-errata-stmicroelectronics.pdf) and [G474 errata](https://www.st.com/resource/en/errata_sheet/dm00500968-stm32g471xx473xx474xx483xx484xx-device-errata-stmicroelectronics.pdf). Keep PA3 and PA5 analog and quiet. Check silicon revision, discard affected conversions after one-shot DMA or stop/restart as applicable, and verify first-pair identity with two different injected signals. Do not reuse an incomplete buffer.

The [TLV9062](https://www.ti.com/lit/ds/symlink/tlv9062.pdf) lists typical input voltage noise of 10 nV/√Hz at 10 kHz and 5 V. Both ST tables give 90 nV/√Hz at 10 kHz under a 4 kΩ output load. The conditions differ. These numbers flag first-stage noise risk, not a 40 kHz SNR ratio. In C1 the external stage provides about 8× signal gain before the internal amplifier contributes noise. C2 must demonstrate equivalent timing on weak returns.

[Linear estimates](linear.csv) start at the differential mux outputs with ideal source impedance, matched RC branches and one-pole amplifiers. The first-stage transfer uses the complex feedback/input impedance ratio and finite loop gain. The second pole uses gain-bandwidth divided by programmed gain. This excludes source loading, mismatch within a pair, nonlinear recovery, ADC kickback, noise, package coupling and clock jitter. Results are single-frequency phase equivalents, not burst arrival predictions.

| At 40 kHz, ×8 | C1 | C2 |
|---|---:|---:|
| Nominal gain, V/V | 64.72 | 64.80 |
| One PGA at 7 instead of 13 MHz | +83.84 ns | +83.84 ns |
| Both matched feedback capacitors on one path +5% | +81.30 ns | +81.77 ns |
| Relative response at 960 kHz | −22.58 dB | −22.44 dB |

These stress cases are neither measured skew nor specified channel matching. A 0.1 m/s error corresponds to 48.08 ns of reciprocal difference near zero. That is a useful test scale, not an allocated receiver limit. The [normal schedule](../../../cad/wind/W1B/W1-Frame.csv) puts both directions of AC and DB on RX1 and both directions of AD and CB on RX2. Stable additive channel delay cancels in the simple time difference at zero flow. Absolute delays still affect inverse-time scaling and changes with amplitude, switching history or gain need calibration. Do not mix opposite directions from different gain settings or swap states. A −22 dB alias response is weak protection from large switching harmonics. Inject out-of-band interference and test additional filtering or faster capture with digital decimation if necessary.

The 14 ms acquisition allowance at 1 Hz makes each additional active milliamp at the 5 V connector worth 0.070 mW average. Two internal-output amplifiers at 0.45 mA typical each suggest 0.063 mW. Two additional external-output MCU amplifiers at 1.3 mA each suggest another 0.182 mW. Two TLV9062 channels at about 0.538 mA each suggest 0.075 mW. These are no-load or follower proxies, not PGA measurements. The G474 can consume more analog energy despite fewer parts. The shared DAC, changed MCU, settling, sleep leakage, filtering and retries remain unpriced in energy. Do not transfer Rev B's 1.40 mW estimate to either option.

## Other receivers screened

| Device | Disposition for W1 |
|---|---|
| [MSPM0G3507](https://www.ti.com/lit/ds/symlink/mspm0g3507.pdf) | Two simultaneous ADCs and two amplifiers make a hybrid plausible. No demonstrated reduction over C1. Changing firmware architecture and characterizing chopper artifacts would add work. |
| [MSP430FR6043](https://www.ti.com/lit/ds/symlink/msp430fr6043.pdf) | Its ultrasonic subsystem includes a shared gain and conversion chain. No second concurrent raw path established. |
| [TUSS4470](https://www.ti.com/lit/ds/symlink/tuss4470.pdf), [TDC1000](https://www.ti.com/lit/ds/symlink/tdc1000.pdf), [MAX35101](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX35101.pdf) | The first supplies envelope and crossing information. The others select a receive path for timing events. None establishes the two simultaneous signed records needed here in one part. |
| [LTC6912](https://www.analog.com/en/products/ltc6912.html) | Two programmable channels are useful, but repeat a function already in the G431. Still needs differential conditioning and ADCs. |
| [AD8332](https://www.analog.com/en/products/ad8332.html) | A real dual analog receiver. At 145 mW per channel, 14 ms/s costs 4.06 mW before the MCU and transmitter. Two attempts exceed 5 mW on this schedule. |

## Test that can reverse the recommendation

1. Start with C1 and the Rev B reference. Split the same low-impedance generator signal into both second stages or replay identical recorded first-stage waveforms. Maintain midrail, source impedance and loading. Compare raw records and scope traces. Sweep ×4, ×8 and ×16 between complete frames, never mid-burst. Include unequal amplitudes, clipping one side, missing triggers, restart and failed DMA.
2. Inject matched differential bursts through the full chains with drive isolated. Include the observed leakage waveform and delayed weak signal. Measure both the mean timing error and its spread after calibration on separate data. Repeat at temperature, supply and amplitude extremes. Measure alias response and reference motion. Check at least one set of delays withheld from calibration.
3. Compare quiet, PWM with the bridge asleep, dummy load, mounted elements without reflector and both 25/29 mm gaps. Expect a 20.65 µs movement around a 167.48 µs nominal transit. Require both neighbors to follow it. Run normal, swapped and sequential schedules in still and reversed air, wet and dry. Log clipping, missed arrivals, path disagreement and energy per valid frame. Do not claim one-element fault tolerance.
4. Move to C2 only if the six placements matter and the same test shows adequate weak-signal timing, overload recovery and energy. Keep Rev B's external filtering available if either PGA candidate aliases or loses arrivals. Establish the allowed residual error against the full installed wind error budget before qualification.

## Reproduce

From the repository root run `uv run python -m reviews.ultrasonic_wind.frontend.snapshot`, then `uv run python -m reviews.ultrasonic_wind.frontend.compare`. Use the pinned OpenSysML installation and existing Rev B study export. The first step checks fresh native timing, cost and power outputs against the baseline. It writes the full source manifest to `build/analysis/w1-frontend/inputs.json`. The second checks source, driver, runtime and BOM digests and writes the review tables here. A changed snapshot needs review. These scripts check arithmetic, grouping and assigned pin uniqueness. They do not run a circuit simulator, verify alternate functions automatically or replace KiCad ERC and DRC.
