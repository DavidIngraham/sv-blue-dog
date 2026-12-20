"""Load a linked U575ZI bench image on an isolated Cortex-M33 in Unicorn.

Map SRAM1 and the internal flash only. Restrict system register accesses to
those explicitly selected by the fixture. Track stack writes and block-entry
SP in addition to enforcing the linker reservation. No peripheral emulation.
"""

from hashlib import sha256
import struct

import unicorn as u
from unicorn import arm_const as arm

ROM = 0x08000000
RAM = 0x20000000
SYSTEM = 0xE000E000
ENABLE_FPU = 0xE000ED88
SYSTICK = 0xE000E010


class Image:
    """Single emulated core with the reset vectors and symbols of one linked ELF."""

    def __init__(self, folder, name, *, timer=False):
        self.symbols = symbols = {
            parts[2]: int(parts[0], 16)
            for line in (folder / f"{name}.sym").read_text().splitlines()
            if len(parts := line.split()) == 3
        }
        self.program = program = (folder / f"{name}.bin").read_bytes()
        self.sp, self.reset = struct.unpack_from("<II", program)
        if self.sp != symbols["_stack_start"] or self.reset != symbols["Reset"] | 1:
            raise ValueError("missing U575ZI reset entry")
        size = self.sp - RAM
        self.boundary = symbols["_stack_end"]
        stack = symbols["_bench_stack_bytes"]
        if size != 192 * 1024 or stack != 48 * 1024 or self.boundary + stack > self.sp:
            raise ValueError("SRAM1 allocation")
        self.cpu = cpu = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
        cpu.ctl_set_cpu_model(arm.UC_CPU_ARM_CORTEX_M33)
        cpu.mem_map(ROM, 2048 * 1024, u.UC_PROT_READ | u.UC_PROT_EXEC)
        cpu.mem_write(ROM, program)
        cpu.mem_map(RAM, size, u.UC_PROT_READ | u.UC_PROT_WRITE)
        cpu.mem_write(RAM, bytes([0xA5]) * size)
        cpu.mem_map(SYSTEM, 4096, u.UC_PROT_READ | u.UC_PROT_WRITE)
        cpu.reg_write(arm.UC_ARM_REG_SP, self.sp)
        # Unicorn's generic memory page at SCB does not toggle VFP on its own.
        cpu.reg_write(arm.UC_ARM_REG_C1_C0_2, 0xF << 20)
        cpu.reg_write(arm.UC_ARM_REG_FPEXC, 1 << 30)
        self.lowest = self.sp
        self.mmio = set()
        allowed = {ENABLE_FPU}
        if timer:
            allowed.update({SYSTICK, SYSTICK + 4, SYSTICK + 8})

        def monitor(machine, pc, length, user):
            self.lowest = min(self.lowest, machine.reg_read(arm.UC_ARM_REG_SP))
            if self.lowest < self.boundary:
                raise ValueError(f"stack crosses static storage at {pc:#x}")

        def processor(machine, access, addr, n, value, data):
            if addr not in allowed or n != 4:
                raise ValueError(f"unexpected hardware access to {addr:#x}")
            self.mmio.add(addr)

        cpu.hook_add(u.UC_HOOK_BLOCK, monitor)
        cpu.hook_add(
            u.UC_HOOK_MEM_WRITE | u.UC_HOOK_MEM_READ,
            processor,
            begin=SYSTEM,
            end=SYSTEM + 4095,
        )

    def run(self, start, until, count=8_000_000):
        """Run a bounded number of Thumb instructions, returning the next PC."""
        try:
            self.cpu.emu_start(start | 1, until, timeout=30_000_000, count=count)
        except u.UcError as exc:
            pc = self.cpu.reg_read(arm.UC_ARM_REG_PC)
            raise RuntimeError(f"Thumb replay stopped at {pc:#x}") from exc
        return self.cpu.reg_read(arm.UC_ARM_REG_PC)

    def report(self):
        """Return observed usage for executed paths, never a worst-case bound."""
        painted = self.cpu.mem_read(self.boundary, self.sp - self.boundary)
        first = next((i for i, x in enumerate(painted) if x != 0xA5), len(painted))
        observed = max(self.sp - self.lowest, len(painted) - first)
        stack = self.symbols["_bench_stack_bytes"]
        if observed >= stack:
            raise ValueError("replay exceeds U575ZI bench stack reservation")
        return {
            "target": "thumbv8m.main-none-eabihf",
            "emulator": u.__version__,
            "image_sha256": sha256(self.program).hexdigest(),
            "image_bytes": len(self.program),
            "static_end_offset": self.boundary - RAM,
            "stack_budget_bytes": stack,
            "observed_stack_bytes": observed,
            "observed_stack_gap_bytes": min(self.lowest - self.boundary, first),
            "system_registers": [hex(a) for a in sorted(self.mmio)],
        }
