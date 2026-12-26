"""Compile a disposable host-only trim experiment from the live sailing crate.

Run in Linux with the checkout as the working directory, Cargo available,
and the wasm32-unknown-unknown target installed. No change to sailing sources.
"""

from pathlib import Path
from shutil import copytree
from subprocess import run
from tempfile import TemporaryDirectory


def build():
    """Compare wing settings in the aft sector or during a large heading error."""
    source = Path("projects/simulation").resolve()
    out = Path("build/analysis/point").resolve()
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="bd-trim-") as tmp:
        work = Path(tmp) / "sailing"
        copytree(source / "src", work / "src")
        from studies.steering.voyages import copy_host_manifest

        copy_host_manifest(work)
        file = work / "src/stability.rs"
        code = file.read_text()
        field = "    pub power: Option<Budget>,"
        loop = "            for helm in [\n"
        assert code.count(field) == code.count(loop) == 1
        code = code.replace(field, field + "\n    #[serde(default)] pub trim_test: u8,")
        code = code.replace(
            loop,
            """            let target = if self.trial.trim_test == 4 && error.abs() > core::f32::consts::FRAC_PI_4 {
                // Align the undirected chord to the estimated rig flow.
                // Retain the original helm choices and power constraints.
                if y >= 0. { libm::atan2f(-x,y) } else { libm::atan2f(x,-y) }
            } else if aft {
                match self.trial.trim_test {
                    1 => 0.,
                    2 => core::f32::consts::FRAC_PI_6,
                    3 => -core::f32::consts::FRAC_PI_6,
                    _ => target,
                }
            } else { target };
"""
            + loop,
        )
        file.write_text(code)
        target = work / "target"
        run(
            [
                "cargo",
                "build",
                "--locked",
                "--release",
                "--bin",
                "river",
                "--target",
                "wasm32-unknown-unknown",
                "--target-dir",
                str(target),
            ],
            cwd=work,
            check=True,
        )
        copy2(target / "wasm32-unknown-unknown/release/river.wasm", out / "test.wasm")


if __name__ == "__main__":
    build()
