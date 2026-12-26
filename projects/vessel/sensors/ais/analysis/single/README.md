# Can one STM32WL33 recover both AIS channels?

**Keep the two Si4362s as the control.** I would test the single-radio receiver with a center frequency of 161.9875 MHz. The simulation supports a bench experiment. It does not establish installed sensitivity, power or continuous operation.

![Pair recovery in noise, weak channel losses with different quantizers and sensitivity to mirror leakage](recovery.png)

## What the receiver sees

The [IC-01 radio screen](../screen.sysml) supplies 161.975 and 162.025 MHz and 9,600 bit/s. The candidate replaces the splitter and both radios with one [STM32WL33 A variant](https://www.st.com/en/microcontrollers-microprocessors/stm32wl33cc.html). This numerical experiment uses only channel frequencies and bit rate from the existing configuration. It gives no credit for eliminating the [3.29 dB splitter loss](../README.md) and assumes no particular replacement matching loss or noise figure.

For a 16 MHz radio clock, [ST RM0511 Rev 7](https://www.st.com/resource/en/reference_manual/rm0511-stm32wl33xx-armbased-wireless-mcus-with-subghz-radio-solution-stmicroelectronics.pdf#page=862) table 115, E=4 and M=0 give 100 kHz total bandwidth at 125,000 complex samples/s. Pages 868–869 describe RX mode 011 and signed 16-bit in-phase and quadrature (I/Q) words. The silicon revision determines byte order. Pages 1026–1027 describe rotating buffers. The actual filter response and dynamic range remain unknown.

I synthesized two independent overlapping bursts with random 21-byte payloads, phases, polarities, starting times 1–7 ms into each 34 ms record and independent carrier errors uniform within ±500 Hz unless varied. Each burst uses a 24-bit alternating training sequence, flags, X.25 frame check, bit stuffing, NRZI transitions on zeros and Gaussian minimum-shift keying with BT 0.4 and modulation index 0.5. See [ITU-R M.1371-6](https://www.itu.int/dms_pubrec/itu-r/rec/m/R-REC-M.1371-6-202602-I%21%21PDF-E.pdf). A one-bit linear amplitude ramp at each end is illustrative. The random payloads exercise radio framing only. They are not vessel reports.

A 97-tap low-pass approximation filters the combined complex waveform and white noise before a shared gain and quantizer. Noise variance at unit signal power before filtering is sample rate divided by bit rate and linear Eb/N0. Eb/N0 is received energy per bit relative to noise density. Full scale is three times the stronger signal amplitude on each axis. The gain is fixed for each record with advance knowledge of peak signal strength. Real automatic gain transients and overload could make results worse. The effective quantizer and residual conjugate leakage are stress variables, independent of the 16-bit storage format.

Two software mixers select the channels. Each uses a 33-tap low-pass filter with 6.2 kHz cutoff, coefficients rounded to 15 fractional bits, decimation by four, phase differences, three-sample smoothing and normalized correlation against the training sequence and opening flag. The strongest match per channel supplies timing. Training supplies the frequency bias. The decoder samples at a fixed period, decodes NRZI, finds the closing flag, removes stuffing and verifies the checksum. Success additionally requires exact agreement with the original payload. Arithmetic beyond quantization uses floating point.

## Results and limits

Each main setting reuses the same 256 randomized records for paired comparisons. At equal power and 18 dB Eb/N0 each channel recovered 255 frames and 254 pairs passed together. At 16 dB, 231 pairs passed. At 12 dB, only 18 pairs passed. In the isolated control channel A recovered 255, 241 and 63 respectively, versus 255, 241 and 62 with B present. The largest tested carrier error distribution (±3 kHz, equal power, 18 dB) gave 253 pairs. This test omits sample clock drift.

At 18 dB weak-channel Eb/N0 with a 12-bit quantizer and negligible mirror, 235 weak frames passed at a 50 dB power gap, 120 at 60 dB and just two at 65 dB. With 16 bits the last count rose to 126. The high-imbalance result also depends on burst edges and filtering. At 60 dB, 17 and 65 taps gave 119 and 141 successes. In a separate 64-pair convergence check at 55 dB, 32, 64 and 128 waveform samples per symbol gave 50, 54 and 52 successes. Treat small differences as unresolved.

At a 162 MHz center, any conjugate copy of +25 kHz falls directly at −25 kHz. With illustrative 40 dB mirror suppression and a 40 dB power gap, zero weak frames survived. Lowering the center by 12.5 kHz puts the channels at −12.5 and +37.5 kHz, moving the nearest mirror 25 kHz away. At that same gap 256 weak A and 255 weak B frames survived in separate runs. At a 65 dB gap the shifted receiver still lost almost all weak frames. A low-IF receiver may have other image mechanisms. This specific conjugate term is a sensitivity test.

Checks included the standard CRC vector, an all-ones stuffing round trip, a corrupted frame, 256/256 clean pairs and no accepted frames in 256 noise-only records. These checks cannot establish rare loss or false alarm rates. The model excludes other emitters, fading, phase noise, nonlinear RF behavior, real gain control, receiver self-noise, multipath and front-end aliasing.

## Does it fit the MCU?

The stream is 500,000 bytes/s. Two 2,048-byte buffers hold 512 complex samples each. Firmware has 4.096 ms or 262,144 cycles at 64 MHz to free each buffer. A whole 34 ms record occupies 17,000 bytes before processing. The offline search needs a streaming replacement with state across buffers.

The two real-coefficient complex decimators alone take 4.125 million real coefficient multiplies/s directly, or 2.125 million with symmetric taps and pre-adds. A literal 104-point acquisition correlation at every decimated sample on both channels adds 6.5 million multiplies/s before normalization, mixing, phase and framing. These are operation counts. They do not establish real-time capacity. Gate the full correlation on a cheaper repeating training pattern and benchmark fixed-point code while logging radio FIFO errors and buffer reuse.

I would first inject two independent recorded or generated bursts through a conducted combiner, varying the stronger channel and its arrival time. Compare 162 and 161.9875 MHz tuning against isolated-channel trials and the dual Si4362 control. Measure matched frame recovery versus calibrated level, mirror and gain steps, adjacent interference, current on the 5 V input and UART latency. Run back-to-back and multislot traffic, then repeat with the installed antenna and nearby radios active. No silicon or over-the-air result is claimed.

## Reproduction

From a prepared checkout with the [existing RF inputs](../README.md), run `python -m projects.vessel.sensors.ais.analysis.single` then `python -m projects.vessel.sensors.ais.analysis.single_plot` in the project environment. The [simulator](../single.py) checks the model export and receiver inputs before execution. The [counts and fingerprints](trials.json) include the pinned runtime revision, driver identities, versions and seed. The [plotter](../single_plot.py) checks the source hashes. Group names distinguish isolated and paired noise trials, quantization, mirror leakage, tuning shift, carrier errors, tap count, reversed power order, controls and waveform resolution. Counts for an absent channel are zero by construction.
