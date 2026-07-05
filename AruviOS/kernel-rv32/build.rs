use std::env;
use std::path::PathBuf;

fn main() {
    // Pick the linker script for the active platform. The synthesizable SoC
    // links low (128 KB block RAM, entry 0x8000); QEMU links at 0x80000000.
    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let script = if env::var("CARGO_FEATURE_ARUVIX_SOC").is_ok() {
        "linker-soc.ld"
    } else {
        "linker.ld"
    };
    let linker_script = manifest_dir.join("src").join(script);

    println!("cargo:rustc-link-arg=-T{}", linker_script.display());
    println!("cargo:rerun-if-changed=src/linker.ld");
    println!("cargo:rerun-if-changed=src/linker-soc.ld");
    println!("cargo:rerun-if-changed=src/boot.S");
}
