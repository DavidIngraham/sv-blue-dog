//! Consume the existing BlueDogScienceBudget export without a second set of motor constants.
use std::{env, fmt::Write, fs, path::PathBuf};
fn main() {
    println!("cargo:rerun-if-changed=profile.h");
    let mut out = String::new();
    let input = fs::read_to_string("profile.h").expect("generate the FIT1034 model export first");
    for line in input.lines().filter_map(|s| s.strip_prefix("#define S1_")) {
        let (name, raw) = line.split_once(' ').expect("missing S1 quantity");
        assert!(
            name.bytes()
                .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'_')
        );
        if let Some(value) = raw.strip_suffix('u') {
            writeln!(
                out,
                "pub const {name}: u32 = {};",
                value.parse::<u32>().unwrap()
            )
            .unwrap();
        } else {
            let value = raw.strip_suffix('f').unwrap().parse::<f32>().unwrap();
            assert!(value.is_finite());
            writeln!(out, "pub const {name}: f32 = {value:?};").unwrap();
        }
    }
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("profile.rs"),
        out,
    )
    .unwrap();
}
