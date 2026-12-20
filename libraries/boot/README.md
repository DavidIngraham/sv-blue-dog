# Blue Dog peripheral boot selector

This is a **host-tested prototype** for the [firmware service](../../models/vehicle/architecture/firmware-service.sysml) and [trial and rollback scenarios](../../models/science/updates.sysml). It exercises an application or a replaceable second stage behind an independent supervisor. It has no authority to activate a vessel update.

## Rust entry

Run [the peripheral checks](../../tools/peripherals/README.md). The [Rust service](src/lib.rs) owns one reset-scoped authorization state. The [protected board adapters](src/stm32.rs) provide the U575 Embassy flash driver, a narrow WL33 ST HAL boundary, bounded asynchronous UART exchanges and a one-shot independent watchdog. The platform must verify partition protection, provision separate public keys, keep a unique epoch and implement the supervisor. Do not construct a second service to bypass a failed arm or write attempt.

Use `Config::factory` during isolated factory provisioning. At reset call `Partitions::acquire`, `Service::open` and `verified_slot`. The BDU1 handler checks maintenance before mutating flash. An accepted trial requires local handoff even after a lost UART reply. `vector` reauthenticates the signed extent and checks the stack and entry address. Only `local_confirm` can seal an observed trial. Reset after any commit attempt. Rust uses SHA-256 and strict Ed25519 verification from maintained RustCrypto and ed25519-dalek libraries.

The [signed software fixtures](tests/reset.rs) reproduce the Python host wire format. They exercise rejected and stale grants, malformed frames, torn mutations, deadline expiry during observation and independent re-selection. Each of 593 durable byte prefixes for each of three program widths (4, 8 and 16 bytes) runs through two resets. The synthetic slots are 256 bytes and the signed artifacts use 208 bytes. The larger C fixture and GCC sizes below describe historical software evidence.

## How the reference selector works

The [C core](boot.c) uses four isolated logical regions. Two hold complete images. Two retain alternate confirmed selectors. Factory provisioning starts with signed slot zero and blank selectors. At reset the supervisor picks the highest valid sealed version and verifies the exact signed image again. Missing selectors, ambiguous version or a mismatched selected image return −1 for recovery. Do not jump on failure.

1. Start with bd_reset. Accept aligned, contiguous chunks in the other slot. An exact retry reads back the same bytes. A conflicting retry or gap fails. Reset discards download progress.
2. At bd_trial verify both images, strict version increase, compatibility and a separate single-use grant. The trusted port checks current local evidence and arms an independent reset. Enter the candidate in this boot. The confirmed selector stays untouched. A failed or silent trial therefore returns to the confirmed slot on reset with no host.
3. At bd_confirm verify the trial again and require current identity, self-test, service restoration and unexpired time. The supervisor writes the other selector body, reads it back and writes the final seal. Reset and reselect even after a write error. Retain the old slot until the next authorized staging operation.

The [host adapter](host.py) uses ephemeral Ed25519 test keys with distinct release and activation roles. The little-endian BD01 header binds destination slot, version, unpadded byte count, campaign, installation context hash, recovery baseline hash and payload hash. Context is supplied as exact bytes and must distinguish serial, hardware, role and configuration. The signature covers the 128-byte header and padded payload. The grant covers both artifact hashes, context, boot epoch and expiry. Time units and the ten-tick trial cap are fixtures. Local guards stand in for independent positive observations.

## Evidence and limits

With GCC on PATH or CC set, run `uv run python -m pytest -q -s libraries/boot`. The [tests](test_boot.py) drive the C API through a shared library and use Python cryptography for signing and verification. Faults cover every byte prefix of each erase and program operation during an upgrade that reuses a page, including successful writes with lost acknowledgments. Across 512-byte slots, 64-byte selectors and 4-, 8- and 16-byte write units, 1,018, 974 and 952 interruptions respectively selected the expected image on two successive resets. These cuts assume isolated regions, prefix failures and readable flash. They exclude arbitrary bit damage, ECC faults and simultaneous loss of both copies.

Arm GCC 13.2.1 at -Os produced 984 bytes of selector object text for Cortex-M0+ and 992 for M33. The context occupies 96 bytes on M0+. These figures exclude runtime helpers, cryptography, drivers, application and recovery code. Run [arm.sh](../../projects/ais/analysis/arm.sh) from the checkout root.

## STM32 reference integration

Run [fetch.sh](fetch.sh) once in Linux or WSL from the checkout root. It downloads specific revisions into build/analysis/boot/deps and checks each archive digest on download. Run [build.sh](build.sh) there, then run the Python tests in the normal project environment. The [service tests](test_service.py) require those sources and otherwise skip. They execute the C verifier with native GCC, Python-signed artifacts and simulated memory. They cover wrong targets, keys, stale grants, failed confirmation, transfer retries, reset, tampering and successful activation.

The [service](service.c) uses Monocypher Ed25519 verification and Mbed TLS SHA-256. The [port](stm32.c) uses the ST flash, independent watchdog and UART interfaces. The following candidate partitions leave the initial supervisor untouched. They require an explicit board layout check. All offsets are KiB from the flash base.

| Target | Supervisor | Slot starts | Each slot | Selector starts | Relocatable text |
|---|---:|---:|---:|---:|---:|
| WL33CC | 64 | 64, 158 | 94 | 252, 254 | 20,414 bytes |
| U575RI | 128 | 128, 1,024 | 896 | 2,032, 2,040 | 16,268 bytes |

These Arm GCC 13.2.1 objects include the crypto implementations and 248 bytes of static zero-initialized storage each. They still require HAL and runtime symbols, startup code, a linker script and board callbacks. No image has been installed. Check space for every installed role and preserve the PS1 journal. Validate the unswapped U575 bank arrangement and disable its instruction cache before opening this port.

1. Build a separate application for each slot with the vector table at slot start plus 1,024 bytes. The payload passed to host.image starts with 896 reserved bytes followed by the linked binary. The header occupies the preceding 128 bytes. Provision the signed slot-zero image and the [factory selector](transport.py) into the first selector page. Leave the second selector page erased. Provision distinct, validated public keys separately from writable releases.
2. Call bd_stm32_open once after reset with a unique boot epoch, independently maintained time, protection check and [supervisor callbacks](service.h). The local maintenance gate must restrict access before any erase. The arm callback can use bd_stm32_watchdog with a prequalified reload at prescaler 256. Bound oscillator error, initialization time and flash stalls against the actual deadline. The trial must have no path to keep refreshing that watchdog.
3. Use bd_stm32_poll with finite timeouts only during authorized service. The [host transfer](transport.py) sends 176-byte BDU1 frames with an artifact hash, contiguous offset and up to 128 payload bytes. BDA1 replies carry the next verified offset. An activation frame adds a separately signed grant using little-endian unsigned 64-bit epoch and expiry. A lost activation reply leaves outcome unknown. The selected slot and running identity must be checked locally.
4. Call bd_stm32_vector to reauthenticate and check the initial stack and Thumb entry. Zero requires recovery. The startup layer owns interrupt teardown, vector relocation, stack switching and entry. Preserve the trusted supervisor state across handoff. Only bd_local_confirm can commit a healthy trial. Reset and verify the selected version after a commit attempt.

## Before a board trial

- Supply [port callbacks](boot.h) from independently protected code. Prove actual erase boundaries, ECC behavior, readback, execution during writes, vector relocation, watchdog and recovery entry. Reset immediately on any failed flash operation. The host adapter is a simulator.
- Prove the entire linked footprint fits two slots and selectors. Test N1 with a dead application and only switched power and UART. J2 has no reset or boot pin. For PS1, retain hardware inhibits and the independent journal through resets with the other unit offline from the update path.
- Protect keys, selectors and a durable version floor. CRC detects accidental damage only. A replayed selector or damaged latest seal can expose earlier state. Demonstrate key rotation and independent authorization freshness, including cold power loss. Add durable receipts, transport authentication, bounded service scheduling and dependency reconciliation. The UART path assumes a trusted maintenance session. LTE delivery and authorization policy integration remain open.
- Run real interrupted application and loader trials with the host disconnected. Require an independent reset deadline and verify actual service after reboot. No physical rollback, mission authorization or E-155 coverage is claimed.
