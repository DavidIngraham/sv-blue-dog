"""Run the linked N1 kernels on Thumb emulation and compare to native replay.

Run with uv run --no-project --with unicorn==2.1.4 projects/vessel/sensors/ais/analysis/arm_probe.py
after acquisition.py, near_far.py and arm.sh. Counts are dynamic instructions, never cycles.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import unicorn as u
from unicorn import arm_const as arm

WORK = Path(__file__).resolve().parents[5] / "build/analysis/n1"
ARM = WORK / "arm"
ROM = 0x08000000
RAM = 0x20000000
DATA = RAM + 0x2000
SP = RAM + 0x7FF0
SINK = ROM + 0xF000
STOP = SINK + 4


def measure(mode, label, *, cut=2, unaligned=False, directory=WORK, kernel=None):
    """Count instructions in successive full buffers, including frame closure."""
    binary = ARM / mode if kernel is None else Path(kernel)
    symbols = {
        r[2]: int(r[0], 16)
        for line in binary.with_suffix(".sym").read_text().splitlines()
        if len(r := line.split()) == 3
    }
    code = binary.with_suffix(".bin").read_bytes()
    raw = (directory / (label + ".iq")).read_bytes()
    assert len(raw) == (13 if label == "long" else 9) * 2048 and len(code) < SINK - ROM
    address = DATA + int(unaligned)
    if cut == 1:
        swapped = bytearray(raw)
        swapped[0::2], swapped[1::2] = raw[1::2], raw[0::2]
        raw = bytes(swapped)
    m = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
    m.ctl_set_cpu_model(arm.UC_CPU_ARM_CORTEX_M0)
    m.mem_map(ROM, 65536)
    m.mem_write(ROM, code)
    m.mem_write(SINK, b"\x70\x47")  # bx lr, callback body excluded
    m.mem_map(RAM, 32768)
    frames = []
    count = 0

    def trace(cpu, pc, size, user):
        nonlocal count
        count += 1
        if pc == SINK:
            _, ch, index, ptr = [cpu.reg_read(arm.UC_ARM_REG_R0 + i) for i in range(4)]
            n = struct.unpack("<I", cpu.mem_read(cpu.reg_read(arm.UC_ARM_REG_SP), 4))[0]
            frames.append(f"{ch} {index} {cpu.mem_read(ptr, n).hex()}")

    m.hook_add(u.UC_HOOK_CODE, trace)

    def call(fn, *args):
        m.reg_write(arm.UC_ARM_REG_SP, SP)
        m.reg_write(arm.UC_ARM_REG_LR, STOP | 1)
        for i, arg in enumerate(args[:4]):
            m.reg_write(arm.UC_ARM_REG_R0 + i, arg)
        for i, arg in enumerate(args[4:]):
            m.mem_write(SP + 4 * i, struct.pack("<I", arg))
        m.emu_start(symbols[fn] | 1, STOP, count=1000000)
        assert m.reg_read(arm.UC_ARM_REG_PC) == STOP
        return m.reg_read(arm.UC_ARM_REG_R0)

    call("n1_reset", RAM)
    states = sha256()
    counts = []
    for start in range(0, len(raw), 2048):
        m.mem_write(address, raw[start : start + 2048])
        count = 0
        assert call("n1_radio_buffer", RAM, cut, address, 2048, SINK | 1, 0) == 1
        counts.append(count)
        states.update(m.mem_read(RAM, DATA - RAM))
    native = "lean" if mode == "lean_c" else mode
    expected = (directory / (label + "-" + native + ".txt")).read_text().splitlines()
    if frames != expected:
        raise RuntimeError((mode, label, frames, expected))
    return dict(
        cut=cut,
        unaligned=unaligned,
        instructions=counts,
        frames=frames,
        states=states.hexdigest(),
        code=sha256(code).hexdigest(),
        iq=sha256(raw).hexdigest(),
    )


def main():
    """Retain all per-block counts and exact linked binary identities."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--holdout",
        type=int,
        action="append",
        default=[],
        help="Additional seed from acquisition.py --seed, lean only",
    )
    seeds = parser.parse_args().holdout
    results = {}
    for label in ("control", "2000Hz", "noise_only", "long"):
        for mode in ("fixed", "adaptive", "lean"):
            row = results[label + "-" + mode] = measure(mode, label)
            print(label, mode, row["instructions"], len(row["frames"]), flush=True)
    for label in (
        "noise24",
        "weak0-55",
        "weak1-55",
        "weak0-60",
        "weak1-60",
        "combined0",
        "combined1",
        "clip",
        "noise16",
        "weak0-60-scale1.5",
        "weak1-60-scale1.5",
    ):
        results[label + "-lean"] = measure("lean", label)
    for cut, unaligned in ((1, False), (1, True), (2, True)):
        results[f"long-cut{cut}-unaligned{int(unaligned)}-lean"] = measure(
            "lean", "long", cut=cut, unaligned=unaligned
        )
    labels = [
        k.removesuffix("-lean")
        for k in results
        if k.endswith("-lean") and not k.startswith("long")
    ]
    for seed in seeds:
        directory = WORK / f"seed-{seed}"
        baseline = json.loads((WORK / "acquisition.json").read_text())
        extra = json.loads((directory / "acquisition.json").read_text())
        if (
            seed == baseline["seed"]
            or extra["seed"] != seed
            or extra["sources"] != baseline["sources"]
        ):
            raise ValueError("Mismatched seed or stale holdout")
        for label in labels:
            results[f"{seed}-{label}-lean"] = measure(
                "lean", label, directory=directory
            )
    for gap in (60, 72):
        for automatic in (0, 1):
            label = f"gain-{gap}-{automatic}"
            results[label + "-lean"] = measure("lean", label)
    for cut in (1, 2):
        results[f"long-cut{cut}-lean_c"] = measure("lean_c", "long", cut=cut)
    if (
        len(
            {
                v["states"]
                for k, v in results.items()
                if k.startswith("long") and "lean" in k
            }
        )
        != 1
    ):
        raise RuntimeError(
            "C and Thumb receiver states differ across alignments or byte orders"
        )
    counts = [
        n for k, v in results.items() if k.endswith("-lean") for n in v["instructions"]
    ]
    for key, row in results.items():
        if key.startswith("long") and "lean" in key:
            print(key, max(row["instructions"]))
    print("Lean buffers", len(counts), "maximum", max(counts))
    report = dict(
        lean_limit_exclusive=150000,
        unicorn=u.__version__,
        driver=sha256(Path(__file__).read_bytes()).hexdigest(),
        results=results,
    )
    (ARM / "counts.json").write_text(json.dumps(report, indent=2) + "\n")
    if max(counts) >= 150000 or any(
        max(row["instructions"]) >= 150000
        for key, row in results.items()
        if key.endswith("-lean_c")
    ):
        raise RuntimeError("Lean buffer exceeds the instruction budget")


if __name__ == "__main__":
    main()
