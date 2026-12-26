"""Compare the Rust and two C N1 kernels on matching Cortex-M0 replays.

Build the C images with projects/vessel/sensors/ais/analysis/arm.sh and run probe and
queue_probe first. This checks acquisition identity, emitted reports and
instruction counts. It does not measure WCET or compare C against a Rust
queue that the C kernel does not implement.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import unicorn

from projects.vessel.sensors.ais.analysis.arm_probe import ARM, WORK, measure
from tools.peripherals.probe import ACQUISITION


def digest(path):
    """Hash an image or normalized source file for reproducibility."""
    data = path.read_bytes()
    if path.suffix != ".bin":
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def compare(folder):
    """Match every half-buffer and report. Fail closed on stale Rust controls."""
    controls = folder / "n1-counts.json"
    rust = json.loads(controls.read_bytes())
    queue = json.loads((folder / "n1-queue.json").read_bytes())
    expected = {f"{name}-2-0" for name in ACQUISITION} | {
        "long-1-0",
        "long-1-1",
        "long-2-1",
    }
    sources = [Path(p) for p in queue["inputs"]]
    if (
        set(rust) != expected
        or set(queue["rows"]) != expected
        or queue["control"] != digest(controls)
        or queue["image"] != digest(folder / "n1-queued.bin")
        or queue["emulator"] != unicorn.__version__
        or any(digest(p) != queue["inputs"][str(p.as_posix())] for p in sources)
    ):
        raise ValueError("Stale or incomplete N1 queue comparison")
    kernels = {
        "rust": folder / "n1-kernel",
        "lean_c": ARM / "lean_c",
        "lean": ARM / "lean",
    }
    images = {k: digest(p.with_suffix(".bin")) for k, p in kernels.items()}
    rows = {}
    for key, trial in rust.items():
        name, cut, odd = key.rsplit("-", 2)
        counts = {"rust": trial["instructions"]}
        if images["rust"] != trial["code"]:
            raise ValueError("Rust image changed after kernel replay")
        for mode in ("lean_c", "lean"):
            result = measure(mode, name, cut=int(cut), unaligned=bool(int(odd)))
            if (
                result["code"] != images[mode]
                or any(
                    result[f] != trial[f] for f in ("cut", "unaligned", "iq", "frames")
                )
                or len(result["instructions"]) != len(counts["rust"])
            ):
                raise ValueError(f"Unmatched capture {key} {mode}")
            counts[mode] = result["instructions"]
        rows[key] = dict(iq=trial["iq"], frames=trial["frames"], instructions=counts)
        print(key, {k: max(v) for k, v in counts.items()}, flush=True)
    sources.extend(
        [
            Path(__file__),
            Path("projects/vessel/sensors/ais/analysis/arm.sh"),
            Path("projects/vessel/sensors/ais/analysis/arm_probe.py"),
            Path("Cargo.toml"),
            Path("projects/vessel/sensors/ais/firmware/src/bin/kernel.rs"),
        ]
    )
    return dict(
        emulator=unicorn.__version__,
        cpu="Cortex-M0",
        iq_pairs=512,
        images=images,
        sources={p.as_posix(): digest(p) for p in sources},
        queue=digest(folder / "n1-queue.json"),
        rows=rows,
    )


def main():
    """Write the paired observations next to the original Rust probe reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernels", type=Path, default=WORK.parent / "peripheral")
    args = parser.parse_args()
    result = compare(args.kernels)
    (args.kernels / "n1-comparison.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
