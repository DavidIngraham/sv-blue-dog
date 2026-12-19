"""Run the linked polling loop with scripted MMIO responses.

This verifies register writes, command sequencing and failure handling. The mock
supplies the expected hardware events. It cannot validate routing or latency.
"""

import json
from hashlib import sha256
import struct
from pathlib import Path

import unicorn as u
from unicorn import arm_const as a
from arm_probe import ROM, RAM, CCM, OUT
from wind_bench import command, decode

T1, T8, UART, DMA, LP = 0x40012C00, 0x40013400, 0x40013800, 0x40020000, 0x40007C00
ADC = 0x50000000
TICK = 0x40000024
GPIO = 0x48000000
SCR = 0xE000ED10


def exercise(code, raw, fault):
    """Start at the reset vector, inject DMA frames and intercept WFI."""
    cpu = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
    cpu.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    for base, n in [
        (ROM, 0x20000),
        (RAM, 0x6000),
        (CCM, 0x3000),
        (0x40000000, 0x30000),
        (GPIO, 0x2000),
        (ADC, 0x1000),
        (0xE0000000, 0x10000),
    ]:
        cpu.mem_map(base, n)
    cpu.mem_write(ROM, code)
    sp, pc = struct.unpack_from("<II", code)
    cpu.reg_write(a.UC_ARM_REG_SP, sp)
    cpu.reg_write(a.UC_ARM_REG_FPEXC, 1 << 30)

    def get(addr):
        return int.from_bytes(cpu.mem_read(addr, 4), "little")

    def put(addr, val):
        cpu.mem_write(addr, int(val).to_bytes(4, "little"))

    rx = bytearray(command("blank") + command("still") + command("stream"))
    tx = bytearray()
    hz = {"slow": 28000, "fast": 36000}.get(fault, 32000)
    us = shots = origin = 0
    running = False
    wake = False
    pin = afe = 0

    def write(c, access, addr, size, val, user):
        nonlocal us, shots, origin, running, wake, pin, afe
        if addr == GPIO + 24:
            pin = (pin | val & 65535) & ~(val >> 16)
        if addr == GPIO + 0x818:
            afe = (afe | val & 65535) & ~(val >> 16)
        if addr == TICK:
            us = val
        if addr == LP + 16 and val & 4:
            running = True
            origin = us
        if addr == LP + 4 and val & 2:
            wake = False
        if addr == T8 and val & 1:
            raise AssertionError("software ADC launch")
        if addr == T1 and val & 1:
            assert get(T1 + 4) == 16 and get(T8 + 8) == 6
            assert get(T8) == 8 and get(T8 + 4) == 64
            assert (get(T1 + 44), get(T1 + 48), get(T1 + 52)) == (1999, 7, 1000)
            assert (get(T8 + 44), get(T8 + 48), get(T8 + 52)) == (79, 1023, 40)
            assert get(DMA + 12) == 1024 and get(DMA + 8) & 1 and pin & 4096
            assert get(ADC + 8) & 4 and afe & 8192
            assert get(0x50000800) & 1 and get(0x40010300) & 1 and get(0x40010304) & 1
            frame = (0, 1, 4, 7)[shots // 4]
            offset = frame * 16386 + 2 + (shots % 4) * 4096
            cpu.mem_write(get(DMA + 20), raw[offset : offset + 4096])
            shots += 1
            put(DMA + 12, int(fault == "short" and shots == 13))
            put(T1 + 16, 1)
            put(T8 + 16, 1)
        if addr == UART + 40:
            tx.append(val)
            if len(tx) == 128:
                c.emu_stop()

    def read(c, access, addr, size, val, user):
        nonlocal us
        if addr == TICK:
            us += 1
            put(addr, us)
        elif addr == 0xE0001004:
            put(addr, us * 80)
        elif addr == 0x40021000:
            put(addr, get(addr) | 1 << 25)
        elif addr == 0x40021008:
            put(addr, 15)
        elif addr == 0x40021094:
            put(addr, 3)
        elif addr == GPIO + 16:
            put(addr, 1024)
        elif addr == 0x40010414:
            put(addr, 1024 if wake and fault == "abort" else 0)
        elif addr == UART + 28:
            put(addr, 192 + 32 * bool(rx))
        elif addr == UART + 36:
            put(addr, rx.pop(0))
        elif addr in (ADC, ADC + 256):
            put(addr, 1)
        elif addr in (ADC + 8, ADC + 264):
            x = get(addr)
            put(addr, x & ~((1 << 31) | 16 | 4 | (3 if x & 2 else 0)))
        elif addr == DMA:
            put(addr, 2)
        elif addr in (T1, T8):
            put(addr, get(addr) & ~1)
        elif addr == LP:
            put(addr, 16 + 2 * wake)
        elif addr == LP + 28 and running:
            put(addr, ((us - origin) * hz // 1000000) % (get(LP + 24) + 1))

    for hook, fn in [(u.UC_HOOK_MEM_READ, read), (u.UC_HOOK_MEM_WRITE, write)]:
        for base, end in [(0x40000000, 0x50001000), (0xE0000000, 0xE000FFFF)]:
            cpu.hook_add(hook, fn, begin=base, end=end)
    cpu.emu_start(pc, ROM + len(code), count=2000000)
    resume = cpu.reg_read(a.UC_ARM_REG_PC)
    assert len(tx) == 96 and get(SCR) & 4 and not pin & 0x1801, (
        hex(resume),
        shots,
        len(tx),
    )
    assert not afe & 8192 and get(0x40007000) & 7 == 1
    assert get(ADC + 8) == get(ADC + 264) == 1 << 29
    assert get(0x50000800) == 0 and get(0x40010300) == 0 and get(0x40010304) == 0
    assert abs(get(LP + 24) + 1 - hz) < 5
    assert bytes(cpu.mem_read(resume - 2, 2)) == b"\x30\xbf"
    wake = True
    origin = us
    cpu.emu_start(resume | 1, ROM + len(code), count=1000000)
    assert not get(SCR) & 4
    if fault == "abort":
        assert shots == 12 and len(tx) == 96
    else:
        assert len(tx) == 128 and shots == (13 if fault == "short" else 16)
    rows = []
    for i in range(len(tx) // 32):
        row, _ = decode(
            tx[32 * i : 32 * i + 32], min(i, 2), rows[-1] if i == 3 else None
        )
        assert row["status"] == (128 if i < 2 else int(i == 3 and fault == "short")), (
            row
        )
        rows.append(row)
    return dict(shots=shots, status=[r["status"] for r in rows], ticks=get(LP + 24) + 1)


if __name__ == "__main__":
    code = (OUT / "w1f.bin").read_bytes()
    raw = (OUT / "bench-620263.bin").read_bytes()
    assert (
        sha256(code).hexdigest() == json.loads((OUT / "arm.json").read_text())["binary"]
    )
    assert (
        sha256(raw).hexdigest()
        == json.loads((OUT / "sweep-620263.json").read_text())["bench_sha256"]
    )
    results = {
        f: exercise(code, raw, f) for f in ("normal", "short", "abort", "slow", "fast")
    }
    print(results)
    (OUT / "board.json").write_text(
        json.dumps(
            dict(
                results=results,
                unicorn=u.__version__,
                driver=sha256(Path(__file__).read_bytes()).hexdigest(),
                binary=sha256(code).hexdigest(),
            ),
            indent=2,
        )
    )
