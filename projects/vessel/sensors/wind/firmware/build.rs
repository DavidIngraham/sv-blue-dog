use std::env;
fn main() {
    if env::var_os("CARGO_FEATURE_G431").is_some() {
        println!("cargo:rerun-if-changed=memory.x");
        println!(
            "cargo:rustc-link-search={}",
            env::var("CARGO_MANIFEST_DIR").unwrap()
        );
        println!("cargo:rustc-link-arg-bin=w1=-Tlink.x");
    }
}
