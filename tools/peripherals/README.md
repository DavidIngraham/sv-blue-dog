# On-vessel peripheral firmware

The repository root [Cargo workspace](../../Cargo.toml) builds the Rust candidates. Sailing remains an independent workspace. Compile each microcontroller separately so that Embassy selects one device at a time. The build never flashes a board.

| Peripheral | Rust entry | Target | Remaining integration |
|---|---|---|---|
| [W1](../../projects/wind/firmware/README.md) | [Embassy image](../../projects/wind/firmware/src/main.rs) and `w1-replay` | G431CB | Bench-only at flash origin, calibration and current measurement |
| [S1](../../projects/servo/firmware/README.md) | [Synchronous TIM1 loop](../../projects/servo/firmware/src/tim1.rs) | G431CB | FIT1034 only, calibrated ADC triggers, release/enable handshake and independent timeout |
| [N1](../../projects/ais/firmware/README.md) | [Receive tasks](../../projects/ais/firmware/src/service.rs) and `n1-replay` | WL33 | Vendor radio capture, timebase, UART and independent watchdog |
| [Maintenance](../../libraries/boot/README.md) | [Signed service](../../libraries/boot/src/lib.rs) and [STM32 bindings](../../libraries/boot/src/stm32.rs) | U575RI and WL33 | Protected supervisor, startup, trial handoff, keys and independent reset |

## Port coverage and what still needs writing

| First-party C input | Rust ownership | Scope that still needs new board software |
|---|---|---|
| W1 `wind.c`, `board.c` | [Sequence and validity](../../projects/wind/firmware/src/lib.rs), [estimator](../../projects/wind/firmware/src/dsp.rs), [wire](../../projects/wind/firmware/src/wire.rs), [peripherals](../../projects/wind/firmware/src/board.rs), [executor and startup](../../projects/wind/firmware/src/main.rs) | Production image placement, approved supervisor and installed acquisition-clock interface. The standalone bench image already operates the shot timer, ADC, DMA and USART, cycles analog power and handles stop cadence. |
| S1 `s1.c`, `tim1.c` | [Current and fault state](../../projects/servo/firmware/src/lib.rs), [timer and immediate inhibit](../../projects/servo/firmware/src/tim1.rs) | Startup and pin multiplexing, synchronized ADC, sensor and encoder acquisition, timed enable handshake, host command acceptance and watchdog are responsibilities of a new board application. The C adapter also required a caller to provide them. |
| N1 `receiver.c`, `link.c` | [Lean receive path](../../projects/ais/firmware/src/lib.rs), [alternate decoders](../../projects/ais/firmware/src/wide.rs), [records, framing, coordinates and trust](../../projects/ais/firmware/src/link.rs), [queue](../../projects/ais/firmware/src/service.rs) | Configure the receive-only WL33 acquisition chain and bounded DMA ownership, epoch and monotonic time, heartbeat, independent reset and UART hardware in a board application. The earlier C inputs begin with captured IQ bytes. |
| Boot `boot.c`, `service.c`, `stm32.c` | [Selector, signed maintenance and activation state](../../libraries/boot/src/lib.rs), [partitions, watchdog, timed exchange and vector checks](../../libraries/boot/src/stm32.rs) | Protected reset entry, independent local decision, key storage and production partition setup, interrupt teardown and handoff remain platform responsibilities. WL33 still needs ST's matching vendor flash routines linked at the board boundary. |

The two C `replay.c` adapters have Rust equivalents in [N1](../../projects/ais/firmware/src/bin/replay.rs) and [W1](../../projects/wind/firmware/src/bin/replay.rs). Retain the C binaries and tests as independent comparators. The hull sensor replay remains a host-side reference harness. The shop flow stand is a separate C++ project. No first-party C application object is linked into the Rust candidates.

Hardware evidence is a second task. Measure W1 aperture, quiet-state power, signal quality and wake timing, N1 sustained input and interrupt load on both silicon cuts, S1 current ripple and protected shutoff with the identified winding, and interrupted image activation with a real reset source and protected flash. Host differential tests and cross-links cannot establish those properties.

## Reproduce

Use stable Rust with the locked dependencies, a native C11 compiler and Arm GNU binutils. The checked setup used Rust 1.99.0 on Ubuntu (WSL). From the repository root run

```sh
rustup component add rustfmt clippy
rustup target add thumbv6m-none-eabi thumbv7em-none-eabihf thumbv8m.main-none-eabihf
bash tools/peripherals/check.sh
```

[check.sh](check.sh) runs formatting, lint, host regressions, replay builds and the [target build](build.sh). [build.sh](build.sh) alone builds target candidates and emits linked sizes, symbols, binaries and hashes under `build/analysis/peripheral`. `CARGO_TARGET_DIR` can isolate compiler output. The N1 linked kernel has the emulator ABI only. S1 and maintenance are libraries and require final application linkage before a flash or RAM budget can be stated.

The host-only [parity tests](src/lib.rs) compile the unmodified C controls, estimators and receive kernels. They compare 100,000 S1 release, limit and fault inputs, W1 diagnostics for both receiver assignments, every emitted N1 report under both silicon byte orders, three block sizes, all four decoder configurations, and escaped serial bytes. The independent [reset tests](../../libraries/boot/tests/reset.rs) use Python-signed fixtures. To regenerate these public, software-only inputs run `uv run python -m tools.peripherals.boot_fixture`.

Prepare the [N1 synthetic receiver fixtures](../../projects/ais/firmware/README.md) with `uv run --locked python -m projects.ais.analysis.prepare` and `uv run --locked python -m projects.ais.analysis.acquisition`. After the target build, run `uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.probe`. The [probe](probe.py) checks all 15 acquisition records. The long record is repeated for each silicon byte order at aligned and odd addresses. It compares channel, sample index and payload with the original replay, records executable and signal digests and applies the existing 150,000 instruction ceiling. It excludes interrupt and queue costs. Clock cycles, stack high water, flash wait states and real faults require board testing.

Next run `bash tools/peripherals/queue.sh` and `uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.queue_probe`. The [queued probe](queue_probe.py) uses the same IQ data and C answers. It measures the complete producer including serialization and the Embassy channel, then charges the separate consumer through an always-ready memory sink, including its final empty poll. Their summed count must stay below the same ceiling for every block. A single health message after each capture is measured separately. The probe checks the escaping, CRC, epoch, sequence, channel, sample count and payload independently. It cannot establish interrupt or UART timing.

## U575ZI control and recovery

The [inhibited VC1 package](../../projects/hull/firmware/README.md) uses the same portable Rust controller as the sailing simulation. `check.sh` links a U575ZI image with a deterministic peripheral replay and records the equivalent native grants. Compare them with `uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.vc1_probe`. The separate [mailbox build](mailbox.sh) links the sailing package's normal and regional debugger fixtures. Run `bash tools/peripherals/mailbox.sh` then `uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.u575_probe`. The second probe exercises actual reset vectors, 32-bit counter rollover, a delayed grant, queue overrun, missing approval and interrupted external chart reads. Each U575ZI probe records observed stack use for those paths. Only core and timer registers are permitted. The 192 KiB SRAM1 layout and 48 KiB stack reservation apply only to these U575ZI links.

These emulators do not model interrupt nesting, flash behavior, timing, connected peripherals or a physical supervisor. See the [software results](../../reviews/sea_trials/rust-baseline.md) for the exact firmware variants and their remaining hardware tests.

The historical C and Thumb builds stay available for reproducing earlier evidence. They do not enter these target applications. STM32WL33 lacks a matching device in this Embassy STM32 release. The WL33 flash boundary calls two ST vendor HAL functions. Its board layer must supply the vendor implementation, configured receive-only hardware and a bounded asynchronous UART. The ESP32 flow stand is independent shop equipment.

No target has been energized or physically accepted. Never infer vessel authority, electrical protection, actuator clearance or field sensing accuracy from successful host or cross compilation.
