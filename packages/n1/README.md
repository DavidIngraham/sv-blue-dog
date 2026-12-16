# N1 receiver bench core

This is portable C for the [selected N1](../../cad/ais/node/README.md). It consumes captured samples and produces position payloads. It does not configure a radio or boot the board. Keep the [two-radio receiver](../../cad/ais/README.md) as the comparison instrument.

## Capture

Configure continuous receive-only I/Q capture at 161.9875 MHz with a 125 kcomplex sample/s output. The fixed mixers rely on these values. Use [ST RM0511](https://www.st.com/resource/en/reference_manual/rm0511-stm32wl33xx-armbased-wireless-mcus-with-subghz-radio-solution-stmicroelectronics.pdf#page=868) to verify clock source, channel filter, silicon cut, sample ordering and rotating buffers. Confirm which side of the center frequency a known tone occupies. Do not enable a transmitter.

1. Call `n1_reset` before starting. Feed only completed buffers to `n1_radio_buffer`. Two 2048-byte buffers give 4.096 ms per buffer, including interrupt latency, processing and queueing. Do not reuse memory still owned by the radio.
2. The two fixed-point paths translate the channels, apply a 33-tap filter, decimate by four and detect phase direction. Three residual frequency hypotheses (0 and approximately ±388 Hz) each use four timing phases to search for alternating training and an opening flag. The decoder removes stuffed bits, checks the X.25 frame checksum and emits types 1–3, 18 and 19. This simpler detector differs from the [offline correlation study](../../reviews/ais_rf/single/README.md). Its results cannot be transferred to firmware.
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

The [streaming replay](../../reviews/ais_rf/node_replay.py) generates independent synthetic bursts in each channel. Seed 91407 holds the same 256 pairs across level sweeps. At 18 dB weak-signal energy per bit relative to noise density, it recovered 255 equal-power pairs. Reversing channel strengths gave 256 and 251 weak payloads at 40 dB, then zero in both directions at 65 dB. No unexpected or duplicate output was observed. The fixed 12-bit quantizer has full scale set to three times the strong signal. At 65 dB the weak amplitude is about 0.38 digitizer counts. These counts describe the replay, not the radio's usable dynamic range. They do not validate actual vessel reports, timing, power or antenna performance.

## Reproduce

With a native GCC on PATH or configured as CC, run `uv run python -m pytest -q packages/n1/test_receiver.py`. The test executable reads synthetic signed sample pairs on a little-endian host. For Cortex-M0+ compile receiver.c and link.c separately with `arm-none-eabi-gcc -std=c11 -mcpu=cortex-m0plus -mthumb -O3 -ffreestanding -fstack-usage -Wall -Wextra -Werror -c`. The board build must provide startup, memory initialization, memset, clock and radio setup, watchdog, buffer and interrupt handling and the serial queue. Object size excludes the application, library routines, caller-owned state and sample buffers. Measure execution time and current on silicon under overlap, interference and sustained noise.
