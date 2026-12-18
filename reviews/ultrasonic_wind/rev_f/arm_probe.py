"""Compare linked W1F Cortex-M4 DSP with host replay. Never emulate peripherals."""

import json
import struct
import subprocess
from hashlib import sha256
from pathlib import Path

import unicorn as u
from unicorn import arm_const as a

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "build/analysis/w1f"
ROM = 0x08000000
RAM = 0x20000000
CCM = 0x10000000


def main():
    """Check all outputs of calibration, motion, wind and invalid input cases."""
    bench = OUT / "bench-620263.bin"
    report = json.loads((OUT / "sweep-620263.json").read_text())
    for line in (OUT / "arm.sha256").read_text().splitlines():
        h, p = line.split(maxsplit=1)
        if sha256((ROOT / p).read_bytes()).hexdigest() != h:
            raise ValueError("stale ARM input: " + p)
    code = (OUT / "w1f.bin").read_bytes()
    raw = bench.read_bytes()
    if sha256(raw).hexdigest() != report["bench_sha256"]:
        raise ValueError("stale stimulus")
    exe = OUT / "replay.exe"
    if sha256(exe.read_bytes()).hexdigest() != report["exe"]:
        raise ValueError("stale host build")
    expected = subprocess.check_output([exe], input=raw)
    symbols = {
        p[2]: int(p[0], 16)
        for line in (OUT / "w1f.sym").read_text().splitlines()
        if len(p := line.split()) == 3
    }
    cpu = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
    cpu.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    cpu.mem_map(ROM, 0x20000)
    cpu.mem_write(ROM, code)
    cpu.mem_map(RAM, 0x6000)
    cpu.mem_map(CCM, 0x3000)
    cpu.reg_write(a.UC_ARM_REG_C1_C0_2, 0xF << 20)
    cpu.reg_write(a.UC_ARM_REG_FPEXC, 1 << 30)
    cpu.mem_write(
        symbols["_data"],
        bytes(cpu.mem_read(symbols["_load"], symbols["_edata"] - symbols["_data"])),
    )
    count = 0

    def trace(*args):
        nonlocal count
        count += 1

    cpu.hook_add(u.UC_HOOK_CODE, trace)

    def call(name, *args):
        sp = CCM + 0x27F8
        stop = ROM + 0x1FFF0
        cpu.reg_write(a.UC_ARM_REG_SP, sp)
        cpu.reg_write(a.UC_ARM_REG_LR, stop | 1)
        for i, v in enumerate(args[:4]):
            cpu.reg_write(a.UC_ARM_REG_R0 + i, v)
        if len(args) > 4:
            cpu.mem_write(sp, struct.pack("<I", args[4]))
        cpu.emu_start(symbols[name] | 1, stop, count=1000000)
        if cpu.reg_read(a.UC_ARM_REG_PC) != stop:
            raise RuntimeError("emulation limit")
        return cpu.reg_read(a.UC_ARM_REG_R0)

    seq = RAM + 0x5400
    dest = seq + 16
    results = []
    for i, offset in enumerate(range(0, len(raw), 16386)):
        op, swap = raw[offset : offset + 2]
        cpu.mem_write(symbols["data"], raw[offset + 2 : offset + 16386])
        call("begin", seq, swap, i)
        for j in range(4):
            assert call("complete", seq, i, j, 1024, 0) == 1
        count = 0
        call("evaluate", symbols["ref"], symbols["data"], seq, op, dest)
        actual = struct.unpack("<12fI", cpu.mem_read(dest, 52))
        host = struct.unpack_from("<12fI", expected, 52 * i)
        if actual[-1] != host[-1] or not all(
            abs(x - y) < 0.001 for x, y in zip(actual[:-1], host[:-1])
        ):
            raise ValueError((actual, host))
        results.append(dict(op=op, status=actual[-1], instructions=count))
        print(results[-1])
    (OUT / "arm.json").write_text(
        json.dumps(
            dict(
                driver=sha256(Path(__file__).read_bytes()).hexdigest(),
                unicorn=u.__version__,
                binary=sha256(code).hexdigest(),
                sweep=sha256((OUT / "sweep-620263.json").read_bytes()).hexdigest(),
                results=results,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
