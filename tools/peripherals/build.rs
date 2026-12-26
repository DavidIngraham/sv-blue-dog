//! Compile the unmodified C oracles only into host parity tests.
fn main() {
    for (project, file) in [
        ("actuation/servo", "s1"),
        ("sensors/wind", "wind"),
        ("sensors/ais", "link"),
    ] {
        let root = format!("../../projects/vessel/{project}/firmware");
        println!("cargo:rerun-if-changed={root}/{file}.h");
        println!("cargo:rerun-if-changed={root}/{file}.c");
        cc::Build::new()
            .file(format!("{root}/{file}.c"))
            .std("c11")
            .flag_if_supported("-ffp-contract=off")
            .compile(file);
    }
    println!("cargo:rerun-if-changed=../../projects/vessel/actuation/servo/firmware/profile.h");
    for (name, options) in [
        ("lean", &["N1_LEAN"][..]),
        ("legacy", &["N1_LEAN", "N1_LEGACY"]),
        ("wide", &[]),
        ("fixed", &["N1_FIXED_ONLY"]),
    ] {
        let root = "../../projects/vessel/sensors/ais/firmware";
        println!("cargo:rerun-if-changed={root}/receiver.c");
        println!("cargo:rerun-if-changed={root}/receiver.h");
        let mut b = cc::Build::new();
        b.file(format!("{root}/receiver.c"))
            .file("tests/receiver_size.c")
            .include(root)
            .std("c11");
        println!("cargo:rerun-if-changed=tests/receiver_size.c");
        for opt in options {
            b.define(opt, None);
        }
        for func in ["n1_reset", "n1_feed", "n1_radio_buffer"] {
            b.define(func, format!("{name}_{func}").as_str());
        }
        b.compile(name);
    }
}
