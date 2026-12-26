# W1F ultrasonic wind bench firmware

Can both receive channels track a moving reflector while the driver is still transmitting? This standalone STM32G431CBT6 image and host replay share [one Rust estimator](src/lib.rs). I would use it for the [Rev F wind-only first article](../cad/down/README.md). It has no compass, bootloader integration, persistent calibration or watchdog. It has never run on a board. **The image starts at 0x08000000. Flashing it would replace a resident bootloader.**

## Rust bench entry and four-path diagnostics

Build from the repository root with [the peripheral checks](../../../../../tools/peripherals/README.md). The Embassy [entry](src/main.rs) waits asynchronously for UART input. Hardware timers start the 40 kHz burst and paired 1 MHz ADC sampling. The [board driver](src/board.rs) keeps DMA ownership, timeout and bridge shutdown synchronous. The resulting `w1` image and `w1-replay` use the same DSP. Do not transfer the GCC footprint, ARM instruction counts, power estimates or waveform success rates below to the Rust image.

The opt-in `edges` command uses previously unassigned opcodes 7 and 23 for normal and swapped receivers. The [reader](../analysis/down/wind_bench.py) requires the corresponding command echo. These codes leave existing 0–6 and 16–22 commands and 128–255 sound-speed calibration intact. A status-zero W1F1 header adds six little-endian float32 values followed by CRC32 over those 24 bytes. The values are signed AC, DB, AD, CB in m/s, spread of reciprocal delay sums in µs and largest absolute delay in µs. The four reciprocal paths use eight acquisitions from the four transmitters. Their order is independent of ADC assignment. A rejected measurement returns only the header, zero vector and a nonzero status.

Calibration, capture order, waveform quality, ambiguity, disagreement, range and 480,000-cycle checks all precede publication. A final DISAGREE result never produces a vector. [decode_edges](src/wire.rs) checks framing, both CRCs, bounds and agreement with the reported x and y. A bench command assumes one current acquisition. The head timestamp is the wrapping TIM2 frame start in microseconds. The first launch is nominally 2,100 µs later. VC1 must independently bind the head to an epoch, map launch time to its own clock and reject stale or mismatched observations. This diagnostic has no autonomous control path. W1G mounting effects, wet performance, current, stack and the six-millisecond limit need physical checks.

## Reproduce the historical C reference from the repository root

Use the project's pinned native OpenSysML installation, a host GCC on PATH (or set CC), and Arm GNU GCC with newlib. The header helper verifies downloaded bytes from [Arm CMSIS](https://github.com/ARM-software/CMSIS_5), [ST device definitions](https://github.com/STMicroelectronics/cmsis-device-g4) and [ST pin data](https://github.com/STMicroelectronics/STM32_open_pin_data). The profile checks inherited C timing, E geometry, Rev F fabrication hashes and both selector schedules. Regenerate after changing model inputs.

```sh
uv run python -m projects.vessel.sensors.wind.analysis.down.firmware_inputs
uv run python -m projects.vessel.sensors.wind.analysis.down.headers
sh projects/vessel/sensors/wind/firmware/arm.sh
uv run python -m pytest -q projects/vessel/sensors/wind/firmware
for seed in 862039 579817 703019 968501 620263; do
    uv run python -m projects.vessel.sensors.wind.analysis.down.waveform --seed "$seed"
done
uv run --no-project --with unicorn==2.1.4 projects/vessel/sensors/wind/analysis/down/arm_probe.py
uv run --no-project --with unicorn==2.1.4 projects/vessel/sensors/wind/analysis/down/board_probe.py
uv run python -m projects.vessel.sensors.wind.analysis.down.benchmark
```

On Windows run the shell line in WSL at the same checkout. Outputs in `build/analysis/w1f` include profile.json, sweep files with source and stimulus hashes, w1f.elf, w1f.bin, arm.sha256, arm.json, board.json and benchmark.json. Seed 620263 supplies the eight ARM comparisons. Arm GCC 13.2.1 at -O2 used 9,376 bytes flash and 24,184 bytes static RAM including DMA and calibration. The linker leaves 7,156 bytes for stack in CCM. Measure stack high water on target.

Unicorn ran the linked sequence and estimation routines against host replay. All eight cases agreed within 0.001 for floating results and matched flags. The estimator used 142,445 emulated instructions for a clean four-shot frame and 215,619 for a recovered 5% reflection. The previous clean path used 122,213. This excludes sequencing, acquisition and serial I/O. Measure actual cycles on silicon. The firmware rejects wind processing over 480,000 cycles (6 ms at 80 MHz). The [board probe](../analysis/down/board_probe.py) runs from the reset vector, checks timer settings and analog shutdown, supplies a modeled wake, and checks a second frame, host abort and short DMA. It scripts register responses. Actual peripheral behavior, bus contention and analog settling remain untested.

## What to measure first

1. Follow the [board checks](../cad/down/README.md#first-article-build-controls) with current-limited power, SWD and representative dummy loads. Confirm rails, bias, selector order and drive-off reset. Connect 3.3 V UART at 115200 8N1, crossing board TX and RX. Start with `silent` (PWM active, RUN low), then `raw` (drive enabled). Compare both receivers, REF, MARK and rails. Save scope traces alongside each packet.
2. Scope eight complementary 40 kHz cycles on PA8/PA7. Verify RUN turn-off, 100 µs selector settling, 2 ms startup and 3 ms slots. Check both gain-eight paths with known inputs. TIM1 enable drives TIM8 through ITR0 in trigger mode. TIM8 OC1REF triggers 1,024 paired 12-bit conversions at 1 MHz. The former software wait and eight leading pairs are gone. Verify the trigger route, both hardware stops and ADC ordering. Measure transmit phase relative to sampling over many wakes with a coherent injected signal. RUN and MARK are software outputs. Include driver turn-on and ADC clock synchronization in the measurement.
3. Install elements. Capture `raw` then `blank` with the mirror removed. In still air at 29 mm take `still --sound 343`, substituting an independently estimated speed of sound in m/s. Record temperature and fixture conditions. Take `step` at 29 and 33 mm without re-zeroing. Subtract the eight delays in pairs across positions. Look for about +22 µs on every path. Repeat the entire sequence with `--swap` including fresh blank and still references. Repeat with the post and temporary grounded partition in and out.
4. Restore 29 mm before `wind` or `stream --frames 30`. Compare signed head-frame flow with a reference on a turntable. Positive x follows A to C and D to B, positive y follows A to D and C to B. Transform to installed wind direction separately. Check warmup, rain, changing reflections, heel, trim and a 30-minute 1 Hz log. Retain rejected frames and gaps. Measure input energy over full seconds. Use stream mode with the debugger detached. Confirm the analog rail turns off and Stop 1 current is reached between packets. Command idle still polls.

Example for a single capture, using a fresh filename each time

```sh
uv run --no-project --with pyserial==3.5 python projects/vessel/sensors/wind/analysis/down/wind_bench.py COM5 silent build/analysis/w1f/silent.pkt
```

The [reader](../analysis/down/wind_bench.py) saves binary packets and prints JSON lines. Streaming needs calibration. Send a separate stop byte and wait for the board to wake before a new command. The wake byte can be lost. **Disconnecting the host can leave periodic transmission running.** Stop and verify drive-off or reset before handling the fixture. Calibration is volatile. Repeat after reset, acquisition failure or assignment change.

## Packet and rejection rules

Commands are A5 hex, opcode, one's complement. Blank, still, wind, step, raw, silent and stream use 0 through 6. Add 16 for swapped receivers. Still defaults to 343 m/s. For 315 through 378 m/s use 128 + 2 × (speed − 315) + swap. Stream replies as wind.

The 32-byte little-endian header holds W1F1, sequence, start µs, command shifted left eight bits plus status, float32 x and y in m/s, processing cycles and CRC32 of the first 28 bytes. Counters wrap at 32 bits. Successful step adds eight float32 delays in µs. Successful raw and silent add 16,384 bytes of paired uint16 samples, ADC1 then ADC2. Both formats follow A,C,B,D transmit order with lane 1 then 2 and append a separate payload CRC32. Only status zero is wind. Bits 1, 2, 4, 8, 16, 32, 64 and 128 mean frame/timing failure, clipping, weak signal, shape change, cycle ambiguity, disagreement, range violation and diagnostic response respectively.

Each path subtracts the no-mirror complex reference in 24 carrier periods spanning samples 125–724. Energy centroid selects the whole cycle and phase relative to still air resolves the fractional delay. Reciprocal times yield two estimates per axis. Screening includes rail hits anywhere, early residual, signal energy, waveform similarity, cycle confidence, 11 µs delay bounds, 0.40 m/s edge disagreement, 0.28 µs spread in reciprocal sums and 22 m/s vector magnitude. Step bypasses the wind geometry checks. These thresholds are experimental.

## Synthetic replay on 17 December 2026

The [waveform generator](../analysis/down/waveform.py) solves the moving-air travel time along the unfolded reflected path. The 30 mm circle and 29 mm gap give about 180 µs flight in a 200 µs burst. Two poles per path have 35–65 µs time constants and up to 600 Hz detuning. Nominal echo, leakage, ring and noise scales are 400, 700, 120 and 4 ADC counts. Ring decay is 70 µs. These are hypotheses awaiting measured captures.

Seeds 862039, 579817, 703019 and 968501 were held apart from tuning. Each exercises both receiver assignments, five speeds (2, 5, 10, 15 and 20 m/s) and twelve headings. Every row covers 480 frames. Good means within 5° and the larger of 0.5 m/s or 5% speed error. Wrong means the firmware accepted an out-of-limit estimate. Each pair of binaries receives identical bytes. The control builds the same core with W1F_SINGLE_ECHO, bypassing the two new checks. Assignments share transducer draws. These counts describe four fixtures, with no implied field probabilities.

| Condition | Control good / wrong | Good | Rejected | Wrong |
| --- | ---: | ---: | ---: | ---: |
| Nominal | 480 / 0 | 480 | 0 | 0 |
| Echo scale 160 | 480 / 0 | 480 | 0 | 0 |
| New secondary at 5%, 31–52 µs | 0 / 0 | 360 | 120 | 0 |
| New secondary at 10% | 0 / 0 | 417 | 63 | 0 |
| New secondary at 20% | 0 / 0 | 160 | 320 | 0 |
| 5%, random offsets 29–52 µs | 0 / 0 | 423 | 57 | 0 |
| 5%, four of eight paths | 0 / 0 | 455 | 25 | 0 |
| 5%, offsets 58–95 µs | 50 / 10 | 0 | 480 | 0 |
| 5%, noise 6 counts and 10 ns shared jitter | 0 / 0 | 287 | 188 | 5 |
| Independent delay jitter, 10 ns RMS | 480 / 0 | 480 | 0 | 0 |
| Independent, 25 ns | 469 / 2 | 469 | 9 | 2 |
| Shared within a shot, 6.25 ns RMS | 480 / 0 | 480 | 0 | 0 |
| Shared within a shot, 50 ns RMS | 361 / 21 | 361 | 98 | 21 |

Nominal worst errors were 0.139 m/s and 1.28°. All 64 reflector shifts fell between 21.90 and 22.25 µs. Missing returns, clipping, the 80-count echo and the combined wet proxy produced no accepted wind. A stable 20% reflection and a matched 331 m/s cold zero each passed all 480. Delay perturbations shift the acoustic signal only. The 6.25 ns case is a sensitivity probe at half an 80 MHz timer tick. Hardware jitter remains unknown.

## Recovering a changing reflection

The ordinary estimate checks whether the shifted reference explains the measured pulse after fitting a complex gain. Excess residual energy rejects even a consistent velocity. This intentionally sacrifices distant-echo availability. Only disagreement between reciprocal estimates enables the more expensive recovery. Clipping, low energy, ambiguous cycles and range faults remain final.

I remove a first-order image term from the single-cycle quadrature measurement, then interpolate the still waveform at two delays. A two-column complex least-squares fit estimates both amplitudes and phases. Three iterations refine the primary delay and the secondary separation, starting at 40 µs. The secondary phase repeats every 25 µs. A wrong cycle or a weak echo can defeat the fit. At least three paths must support a change, and the re-estimated vector must meet a tighter 0.26 m/s edge-agreement limit. No recovered waveform replaces the calibration. The 10% case is easier to separate than 5% on these fixtures. The remaining five wrong mixed estimates make low-speed testing in spray especially important.

## One-second input energy

The stream calibrates the low-speed internal oscillator over 1,024 ticks against TIM2 once at entry. LPTIM1 counts continuously through Stop 1. Its reload requests wake after a nominal second. A falling edge on PA10 aborts streaming. After wake the PLL restarts and the firmware adds estimated sleep time from the low-speed counter to TIM2. Compare host arrival times against an external clock. Both internal clocks can drift. The board probe supplied 28, 32 and 36 kHz and observed reload periods of 28,000, 32,000 and 36,001 ticks respectively. That exercises integer calibration only.

The [energy calculation](../analysis/down/benchmark.py) takes the native [Rev C power analysis](../../../../../models/analyses/ultrasonic-wind-w1c.sysml) increment of 1.134 mJ per frame. I charge the MCU an extra 8 mA during the 2.78 ms packet and allow 0.5 ms at 9 mA for wake and housekeeping. This gives 1.267 mJ per attempt at 5 V, budgeting 23.28 ms awake per second including the full 6 ms DSP allowance. The 32 ms initial oscillator calibration is outside this steady-state calculation. The firmware makes one attempt per second. The second column of power estimates tests the cost of a hypothetical full retry.

| Background current at J1 | One attempt | Two attempts |
| ---: | ---: | ---: |
| 100 µA | 1.77 mW | 3.03 mW |
| 250 µA | 2.52 mW | 3.78 mW |
| 500 µA | 3.77 mW | 5.03 mW |
| 750 µA | 5.02 mW | 6.28 mW |
| 1,000 µA | 6.27 mW | 7.53 mW |

The 5 mW ceiling corresponds to 747 µA background for one attempt or 493 µA for two. Background replaces the model's 30 µA assumption for the whole second. [ST's STM32G431 datasheet, Table 29](https://www.st.com/resource/en/datasheet/stm32g431mb.pdf#page=86) gives about 60 µA typical at 25 °C for the MCU alone in a related Stop 1 configuration with RTC and LSI. Temperature and part variation matter. None of the rows is a measured board current. Test hot and cold, including the translator, bridge, switch leakage, cable and analog restart. Fit actual waveforms before claiming [installed accuracy or cadence](../../../../../models/vehicle/requirements/wind.sysml).
