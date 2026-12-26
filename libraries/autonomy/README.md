# Shared sailing control

[The no_std Rust library](src/lib.rs) supplies the control and estimation code used by [VC1](../../projects/vessel/avionics/controller/firmware) and the [river simulator](../../projects/simulation/src/river). The [Cargo target definition](../../projects/simulation/Cargo.toml) keeps the shared library, host binary and [board bench](../../projects/vessel/avionics/controller/bench) on one set of feature flags and one lockfile. Keep privileged simulation truth in the host. Controller inputs cross the observation boundary with explicit validity and timing.

Check the library with `cargo test --locked --manifest-path projects/simulation/Cargo.toml` from the repository root. Host results do not demonstrate board timing or field performance.
