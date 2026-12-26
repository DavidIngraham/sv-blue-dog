# N1 receiver bench core

The [Rust receiver](src/lib.rs) and [Embassy queue](src/service.rs) target the [selected N1](../cad/n1/README.md). It consumes captured samples and produces position payloads. It does not configure a radio or boot the board. Keep the [two-radio receiver](../cad/README.md) as the comparison instrument.

## Rust entry

Run [the peripheral checks](../../../../../tools/peripherals/README.md). The `blue-n1` library uses an equalized lean receiver by default. The host `n1-replay` reads IQ pairs and accepts the same block length, optional reset index and byte-order cut as the C replay. Its optional fourth argument selects lean, legacy, adaptive or fixed. All four modes share the same callback contract.

Begin an [Acquisition](src/service.rs) with a unique boot epoch, pass each software-owned DMA half to `completed` and schedule heartbeat generation separately. Run `transmit` on a separate Embassy task using a bounded UART. Cancel both on driver timeout, overflow, queue loss, radio fault or ambiguous buffer ownership. Invalidate the link, clear pending records and open a new epoch. The [reader and link](src/link.rs) require a synchronized heartbeat, uninterrupted sequence and fresh valid position. A stale report cannot restore availability. The board owns interrupt scheduling and the independent timeout. ST radio and board initialization remain external. The no-std build makes no radio transmission.

The [queue measurement](src/bin/queued.rs) runs the same `Acquisition` and `transmit_one` on an emulated Thumb core. The [matched comparison](../../../../../studies/steering/rust-baseline.md#executable-and-resource-boundary) distinguishes producer time, consumer work and the unresolved 4.096 ms hardware deadline. Moving the frequently accessed counters ahead of the signal and packet buffers shortens addressing instructions. The private field order has no wire or persistence contract.

## Matched receiver replay

On 25 December 2026 I compared the lean profiles on 15 synthetic acquisitions plus three byte-order and alignment variants of the long capture. The [paired probe](../../../../../tools/peripherals/compare_n1.py) used Unicorn 2.1.4 in Cortex-M0 mode, Rust 1.99.0 (release, thumbv6m-none-eabi) and Arm GCC 13.2.1 with the [reference flags](../analysis/arm.sh). All three emitted the same 32 channel, sample-index and payload records over 178 half-buffers of 512 IQ pairs. Each kernel used a stub callback.

| Instructions | Portable C | C with Thumb fast path | Rust |
| --- | ---: | ---: | ---: |
| All buffers combined | 23,628,421 | 22,230,974 | 21,903,178 |
| Highest aligned half-buffer | 138,971 | 129,817 | 128,987 |
| Highest including odd addresses | 138,971 | 142,261 | 136,061 |

Rust used 1.47% fewer instructions overall than the tuned C build. Its peak was higher in eight of the 18 runs, by up to 941 instructions. Aligned reads group five IQ pairs, with a byte fallback for unaligned inputs. Three words hold the six signed delay taps. The interpolation weights use their exact reduced ratio. The decoder grew from 5,496 to 6,124 linked bytes and the queued fixture from 9,464 to 10,072. The [previous measurements](../../../../../studies/steering/rust-baseline.md#executable-and-resource-boundary) retain the original builds.

With Rust serialization, the Embassy queue and an immediately ready writer, the peak was 140,651 instructions including the drain. This is a different workload from the kernel comparison. Check actual 4.096 ms latency, DMA ownership, interrupt contention, stack margin, watchdog recovery and a blocked UART on WL33 before release. The replay has no live radio driver.

The following capture procedure and historical studies describe the C and Thumb reference used for regression. Earlier instruction counts, receiver sizes and bench assumptions need separate confirmation for Rust.

## Capture

Configure continuous receive-only I/Q capture at 161.9875 MHz with a 125 kcomplex sample/s output. The fixed mixers rely on these values. Use [ST RM0511](https://www.st.com/resource/en/reference_manual/rm0511-stm32wl33xx-armbased-wireless-mcus-with-subghz-radio-solution-stmicroelectronics.pdf#page=868) to verify clock source, channel filter, silicon cut, sample ordering and rotating buffers. Confirm which side of the center frequency a known tone occupies. Do not enable a transmitter.

1. Call `n1_reset` before starting. Feed only completed buffers to `n1_radio_buffer`. Two 2048-byte buffers give 4.096 ms per buffer, including interrupt latency, processing and queueing. Do not reuse memory still owned by the radio.
2. The two fixed-point paths translate the channels, apply a 33-tap filter, decimate by four and detect phase direction. Three fixed frequency hypotheses (0 and approximately ±388 Hz) and an adaptive path each use four timing phases. The adaptive path averages differential phase vectors over 39 decimated samples, applies a 9/8 slope tuned on synthetic bursts and holds the estimate after 16 alternating bits through the opening flag and frame. The decoder removes stuffed bits, checks the X.25 frame checksum and emits types 1–3, 18 and 19. This simpler detector differs from the [offline correlation study](../analysis/single/README.md). Its results cannot be transferred to firmware.
3. Copy each payload before the callback returns. Do not wait for UART transmission there. On missing samples, FIFO overrun or ambiguous buffer ownership, discard partial frames, call `n1_reset`, flush pending records, change the session epoch and indicate a fault. A return of zero from `n1_radio_buffer` also requires a new epoch.

## Proposed bench link

Use J2 at 3.3 V logic. The following version 1 protocol is a bench proposal. Confirm baud, harness length, clock mapping and heartbeat deadlines against the installation. The vessel controls freshness and tracking. Node arrival time alone cannot establish source age.

| Unescaped offset | Field |
|---|---|
| 0–2 | Version 1, channel 0 or 1 (2 for health), fault mask |
| 3–6 | Session epoch, changed on boot and discontinuity |
| 7–10 | Shared sequence, increasing modulo 2³² including heartbeats |
| 11–14 | Detection sample index, or current sample index for health |
| 15 onward | Zero, 21 or 39 payload bytes, followed by two CRC bytes |

Header integers and CRC are little-endian. `n1_write` adds CRC-16/CCITT-FALSE and escapes reserved bytes. Pass received bytes to `n1_push` and consume the borrowed record immediately. On framing error, timeout, disconnect or local overflow, call `n1_accept` with a null record and discard buffered input. Require a new healthy heartbeat with a validated clock mapping, then a fresh valid position. The application must supply a unique epoch, a measured clock mapping, duplicate and source-age checks and an independent timeout. Extend the 32-bit sample clock before differencing across wraps. It wraps about every 9.54 hours. Calibrate filter and detector delay before assigning a burst-end time.

`n1_read_position` follows the [Class A](https://www.navcen.uscg.gov/ais-class-a-reports) and [Class B](https://www.navcen.uscg.gov/ais-class-b-reports) layouts. Preserve the field flags and raw special values. Speed 1022 is a lower bound, second 60–63 is status. No automatic navigation or recovery credit follows from a received frame.

## Software evidence

The [paired workbench](../analysis/acquisition.py) uses the pinned RF export for channel frequencies and bit rate. Define N1_FIXED_ONLY or N1_LEAN consistently across all translation units to select an alternative to the full adaptive detector.

### How the lean detector spends its instruction budget

The [21-tap filter](../analysis/lean_filter.py) emphasizes rejection of the opposite channel, 45 to 55 kHz away. Both mixers reverse sign every five samples, allowing them to share five partial sums. On little-endian Cortex-M0+, N1_THUMB unrolls aligned groups of five pairs using Thumb instructions for loading, byte reversal and sign extension. Portable C handles partial or unaligned input. Use N1_LEAN consistently across all translation units. Add N1_LEGACY to select the previous lean detector for comparison.

The detector keeps three extra bits for small signals after channel separation. It estimates carrier offset over 31 differential samples with a 19/16 slope. A three-point equalizer subtracts one eighth of each neighboring soft decision three samples away, approximating adjacent symbols at 2.604 samples per bit. This adds 15 input pairs (120 microseconds) of delay. The receiver interpolates at four timing phases and freezes the carrier estimate after 14 alternating training bits so the delayed detector locks before the flag. It still requires ten alternating bits immediately before the opening flag and checks the X.25 checksum as bytes arrive.

### Simultaneous frame recovery

I compared identical I/Q bytes from 512 simulated burst pairs at each setting. A pair counts only with both correct payloads on their respective channels in the right trial. The added shift is common to both channels, on top of independent uniform ±500 Hz errors. I tuned on seed 934017. Seeds 830021 and 607183 are regression data because I inspected an earlier equalizer on them before adjusting lock timing. Reusing draws across settings makes the rows correlated.

| Equal-power input | Previous lean | Full adaptive | Equalized lean |
|---|---:|---:|---:|
| 18 dB, no added shift | 503 | 504 | 505 |
| 16 dB | 430 | 422 | 491 |
| 24 dB | 511 | 512 | 506 |
| −2,000 Hz | 490 | 377 | 508 |
| +2,000 Hz | 490 | 363 | 506 |
| −3,000 Hz | 362 | 164 | 494 |
| +3,000 Hz | 364 | 146 | 480 |

The [threshold sweep](../analysis/thresholds.py) compares the energy per bit relative to noise density needed for at least 90% pair recovery. On a 0.25 dB grid the previous lean and full adaptive builds first passed at 16.50 dB. The equalized build passed at 15.25 dB and failed at 15.00 dB. The gain comes with some losses, including five fewer pairs at 24 dB. No unexpected or duplicate output appeared across the 55 standard settings. These framing trials establish neither RF sensitivity in dBm nor the validity of navigation fields.

### What happens when one transmitter is much louder?

Each entry counts weak reports out of 512 at 18 dB weak-signal energy per bit relative to noise density. The 12-bit digitizer full scale is three times the stronger amplitude. The equalized build retained 511 strong messages with weak B at 60 dB and all 512 in the other rows.

| Power gap | Previous A | Equalized A | Previous B | Equalized B |
|---|---:|---:|---:|---:|
| 40 dB | 504 | 510 | 508 | 506 |
| 50 dB | 456 | 464 | 471 | 478 |
| 55 dB | 331 | 378 | 362 | 390 |
| 60 dB | 95 | 181 | 104 | 188 |
| 65 dB | 0 | 0 | 0 | 1 |

Half of weak reports survived through 58 dB on both channels, up from 57 dB. The next 1 dB step failed. At 60 dB the weak voltage is only about 0.68 digitizer counts. Choosing full scale as 1.5 times the known stronger amplitude increased recovery to 281 and 322 weak frames. That setting assumes knowledge of the signal.

### Can gain control or cancellation recover more?

The separate [near-far experiment](../analysis/near_far.py) starts each trial with the same full scale of 3,000 weak-signal amplitudes, regardless of the approaching transmitter. It uses seeds 185267 and 946733 for tuning. Every 32 pairs the controller measures the digitized peak. It decreases gain by 6 dB near overload and increases by 3 or 1.5 dB after two low windows above the silence floor. The command ramps over the next 256 microseconds. These assumed steps and settling behavior need hardware tests. At 60 dB the starting scale matches the preceding sweep. At other gaps it differs.

| Gap | Fixed weak A / B | Controlled weak A / B | Controlled strong counterpart for weak A / B |
|---|---:|---:|---:|
| 55 dB | 256 / 289 | 389 / 416 | 512 / 511 |
| 60 dB | 179 / 205 | 286 / 317 | 512 / 512 |
| 65 dB | 106 / 145 | 138 / 183 | 512 / 511 |
| 72 dB | 0 / 0 | 0 / 0 | 512 / 510 |

I also tried estimating the opposite band with a 65-tap filter and subtracting it from the digitized composite before decoding each channel separately. This offline method needs 32 input pairs of lookahead. With controlled gain it recovered 293 and 318 at 60 dB but 151 and 176 at 65 dB. The extra work gave inconsistent gains and hid the raw clipping indication. I would test gain settling first. Neither the simulated gain loop nor offline subtraction runs in the timed firmware.

### Can a checksum-valid frame still be wrong?

At 72 dB and fixed gain, clipping generated 486 copies of strong A reports on channel B with the previous build. The guard samples one pair in five and checks for at least eight near-rail pairs per 32 observations. During such windows it discards partial reports on a channel with less than one eighth of the other channel's differential dot sum. This is a heuristic for the simulated left-aligned digitizer. It may discard real weak reports. The equalized build produced zero copies on those inputs while retaining 511 strong reports. Offline subtraction left 284 copies.

[Additional replay](../analysis/confirm.py) exposed a separate failure at 59 dB without clipping. Two timing phases produced different checksum-valid payloads at the same index (seed 246289, trial 183). The receiver now waits four decimated samples (160 microseconds), rejects disagreements and preserves the first detection index for matching frames. Reset discards pending output. Monitor overload_windows and each channel's conflicts counter on the bench. Neither guard guarantees integrity.

On two further seeds, 387419 and 962543, the equalized build recovered 472 of 512 pairs at 15.25 dB versus 345 previously. At 60 dB it recovered 165 and 211 weak reports versus 84 and 98. No unexpected or duplicate reports appeared on the four confirmation streams across the 15 settings. The sampled crossing varies with the draws.

### Will the processor keep up?

| Build | Linked kernel bytes | Receiver RAM bytes | Highest instructions per 512 pairs |
|---|---:|---:|---:|
| Fixed | 2,336 | 2,000 | 299,979 |
| Adaptive | 3,480 | 3,240 | 369,681 |
| Equalized lean C, long vector only | 2,392 | 1,656 | 138,971 |
| Equalized lean with Thumb, aligned | 2,608 | 1,656 | 129,817 |
| Same binary including unaligned | 2,608 | 1,656 | 142,261 |

The [Thumb probe](../analysis/arm_probe.py) checks exact bytes, channel and detection index against native replay. The lean binary processed 466 buffers, including 440 aligned, across noise, offsets, near-far, gain transitions and simultaneous type 19 closures. On the same long input, both byte orders and alignments matched portable C receiver state at every buffer boundary. Assembly reduced the aligned cut 2 peak from 138,971 to 129,103 and cut 1 to 129,817. Unaligned data takes the fallback path. The sampled peak leaves 7,739 instructions before the exclusive 150,000 limit.

Arm GCC 13.2.1 uses -Os -fno-inline for lean and -O3 for the reference builds. Kernel size includes runtime helpers. Receiver RAM excludes two 2,048-byte radio buffers, stack and queues. At 64 MHz, 4.096 ms allows 262,144 cycles. Cortex-M0 emulation counts instructions including unpacking and a stub callback. It cannot establish cycle cost, interrupt latency or flash stalls.

**No build has demonstrated real-time operation on silicon.** Use the [conducted bench procedure](../analysis/bench.md) to compare timing, gain changes, sustained noise and lost buffers against the dual receiver.

### Earlier fixed detector control

The [streaming replay](../analysis/node_replay.py) generates independent synthetic bursts in each channel. Seed 91407 holds the same 256 pairs across level sweeps. At 18 dB weak-signal energy per bit relative to noise density, it recovered 255 equal-power pairs. Reversing channel strengths gave 256 and 251 weak payloads at 40 dB, then zero in both directions at 65 dB. No unexpected or duplicate output was observed. The fixed 12-bit quantizer has full scale set to three times the strong signal. At 65 dB the weak amplitude is about 0.38 digitizer counts. These counts describe the replay, not the radio's usable dynamic range. They do not validate actual vessel reports, timing, power or antenna performance.

## How often does a weak vessel lose a report?

The [traffic screen](../analysis/traffic.py) compares SC-01's N1 with an optimistic dual Si4362 reference. Both receive exactly the same position bursts. Both lose same-channel collisions and have the same quiet reception probability. Only N1 incurs the incremental opposite-channel penalty. This isolates the price of the shared gain path. Neither radio has measured sensitivity or selectivity here.

### Traffic assumptions

There is no selected site or local recording. The [Interstate Bridge navigation report](https://interstatebridge.org/media/r2ileauk/revisednir_ibrprogram_october2025_withtransmittalletter.pdf#page=70) gives 2,596 commercial Bonneville lockages per year for 2000–2011, about 0.30 per hour. I used this only to set the scale of Class A traffic. A lockage can include multiple vessels and local craft need never use a lock.

The pinned export reads the SC-01 mast receiver, the dual radio count and the five speed and arrival proxies in BlueDogAnalysisMissionSimulation. The latter are earlier transit hypotheses used as experimental inputs. Tow, fishing, powerboat, sail and passenger speeds are 3.5, 1.5, 10, 2 and 4 m/s. The river case scales the tow proxy to 0.25/h and retains 0.05/h passenger. I assumed one quarter of the three small-craft rates carry AIS, adding 0.325/h. Busy uses 1.2 Class A and 1.3 Class B arrivals per hour. Congested multiplies those by four.

Each independent cohort scores every passage entering a stationary 10 km watch circle over 24 hours through its exit. Random arrivals before and after that interval cover boundary interference. The trials are synthetic Poisson arrivals on straight paths, with uniform closest distance from the stated minimum to 800 m. Counts per day are normalized by entry cohort. They are not a calendar forecast. Every target eventually passes within 2 km, so complete misses are inherently unlikely.

I used [2,250 slots per minute per channel](https://www.navcen.uscg.gov/how-ais-works), [12.5 W Class A](https://www.navcen.uscg.gov/ais-class-a-reports) every ten seconds and [2 W Class B-CS](https://www.navcen.uscg.gov/sites/default/files/pdf/AIS/references/USCG_Safety_Alerts_re_AIS-2024.pdf#page=3) every thirty. Initial phase and channel are random. Each transmitter alternates channels. A repeats its six jittered slots for four minutes, B redraws each slot within ±25 slots of nominal. This approximates repeated overlaps without implementing reservation negotiation, carrier sensing, turning or assigned modes. The anchored case adds a 12.5 W station at 50 m every three minutes as interference only. No shore stations, static messages, other emitters or non-AIS craft are counted.

### Radio and scoring assumptions

The 2 W link at 10 km starts at an assumed 18 dB energy per bit relative to noise density. Power varies with distance to the negative path exponent, plus a Gaussian offset in dB shared for each passage (4 dB standard deviation) and one per transmission (3 dB). I held the edge level fixed when changing exponent. This tests contrast without predicting path loss for an actual river. The quiet proxy interpolates the mean per-channel lean replay at 12, 16 and 18 dB, tapering to zero at 6 dB and holding the 18 dB rate above it.

For simultaneous opposing slots, multiply quiet probability by the weak-channel replay rate relative to equal power, capped at one. Interpolate at 0, 40, 50, 55, 60 and 65 dB and hold the final value above 65. This assumes the fixed-gain penalty measured at 18 dB applies across link margins. Replay includes staggered burst starts. A true slot-aligned pair, different gain settings, clipping or recovery between slots can change that penalty. The 10-second exposure count uses the strongest moving report within each bin, regardless of channel. The severe count requires an actual opposite-channel coincidence at least 60 dB stronger.

First reception measures detection. Two receptions within 60 seconds of entry proxy confirmation. I count time after 60 seconds without an update, including initial silence and the tail through exit. Simultaneous stale targets count separately. These are diagnostic comparisons of report availability. They do not implement a navigation tracker, validate positions or establish an acceptable age.

### Traffic results

| Case | Days | Passages | Minimum pass / exponent | ≥60 dB overlaps | Extra reports lost, all gaps | First reception delayed | Extra seconds stale |
|---|---:|---:|---|---:|---:|---:|---:|
| River | 10,000 | 149,747 | 100 m / 3 | 15 | 57 | 0 | 158 |
| River plus anchored station | 1,000 | 14,939 | 100 m / 3 | 246 | 257 | 1 | 273 |
| Open propagation | 1,000 | 14,939 | 100 m / 2 | 0 | 2 | 0 | 0.13 |
| Close passes | 1,000 | 14,939 | 25 m / 3.5 | 12 | 23 | 0 | 62 |
| Busy | 1,000 | 59,830 | 50 m / 3 | 46 | 122 | 0 | 372 |
| Congested stress | 1,000 | 240,130 | 25 m / 3.5 | 3,148 | 5,512 | 44 | 17,711 |

The river run shares its first 1,000 cohorts with the 1,000-day river control. That subset had one severe overlap and six incremental losses. In the full run, 14,012 of 61,548,766 reports shared a ten-second bin with a signal at least 60 dB stronger. Only 15 coincided on opposite channels, in 15 separate cohorts. That small count has substantial sampling uncertainty even before changing the assumptions. Six of those reports were lost relative to the dual reference. Smaller gaps accounted for 51 other losses. Of 60,399,986 reports received by the dual reference, N1 retained 60,399,929. No incremental losses occurred in 11,941,969 attempts within 2 km.

Both receivers missed the first minute on 4,869 river passages and had fewer than two reports by then on 20,411. Neither missed an entire passage in any case. In the river case, 18 passages accumulated extra stale time. Even in the congested stress, only 10 additional passages missed first detection by 60 seconds and 40 more missed confirmation.

A one-slot recovery penalty after either channel transmitted increased river losses to 165. Discarding every simultaneous opposite-channel report lost 56,896 and delayed 142 first receptions. A hypothetical 3 dB N1 disadvantage across all inputs delayed 19,429 first receptions and increased detections taking longer than a minute from 4,869 to 13,239. The sensitivity difference is unknown. Measure absolute sensitivity, overload recovery and traffic at the proposed line before giving this estimate operational weight.

## Reproduce

Run from the checkout root. Use Linux or WSL for the shell step. Generated reports under build/analysis/n1 include acquisition.json with runtime, source and stimulus hashes and host process times, and arm/counts.json with linked binary hashes and instruction counts.

```sh
uv run python -m projects.vessel.sensors.ais.analysis.prepare
uv run python -m projects.vessel.sensors.ais.analysis.acquisition
uv run python -m projects.vessel.sensors.ais.analysis.acquisition --seed 830021
uv run python -m projects.vessel.sensors.ais.analysis.acquisition --seed 607183
uv run python -m projects.vessel.sensors.ais.analysis.lean_summary
uv run python -m projects.vessel.sensors.ais.analysis.thresholds
uv run python -m projects.vessel.sensors.ais.analysis.confirm
uv run python -m projects.vessel.sensors.ais.analysis.near_far
uv run python -m projects.vessel.sensors.ais.analysis.traffic --prepare
uv run python -m projects.vessel.sensors.ais.analysis.traffic
uv run python -m projects.vessel.sensors.ais.analysis.traffic --days 10000 --river-only
sh projects/vessel/sensors/ais/analysis/arm.sh
uv run --no-project --with unicorn==2.1.4 projects/vessel/sensors/ais/analysis/arm_probe.py --holdout 830021 --holdout 607183
```

For a paired before/after comparison, supply the same trusted earlier replay executable with `--baseline PATH` on both validation runs and the threshold sweep. The default commands include the previous lean detector compiled from the same source. The [validation summary](../analysis/lean_summary.py) excludes the tuning and diagnostic seeds.

With a native GCC on PATH or configured as CC, run `uv run python -m pytest -q projects/vessel/sensors/ais/firmware`. The test executable reads synthetic signed sample pairs on a little-endian host. For Cortex-M0+ compile receiver.c and link.c separately with `arm-none-eabi-gcc -std=c11 -mcpu=cortex-m0plus -mthumb -Os -fno-inline -DN1_LEAN -DN1_THUMB -ffreestanding -fstack-usage -Wall -Wextra -Werror -c`. The board build must provide startup, memory initialization, memset, memcmp, clock and radio setup, watchdog, buffer and interrupt handling and the serial queue. Object size excludes the application, library routines, caller-owned state and sample buffers. Measure execution time and current on silicon under overlap, interference and sustained noise.
