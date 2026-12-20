"""Probe scheduling, mailbox ordering and chart faults on two real U575ZI links.

Invoke the linked SysTick handler directly rather than emulating clocks, interrupts
or a producer. Tick emulation excludes exception entry/exit. Run from the checkout
after tools/peripherals/mailbox.sh. The only peripherals modeled are core registers.
"""

import argparse
import json
from pathlib import Path
import struct

import unicorn as u
from unicorn import arm_const as arm

from .u575_image import Image, ROM, SYSTICK

# ABI from u575::Mailbox and region_bench::Mailbox, in little-endian bytes.
MISSION = 8 + 32 * 64
TX = MISSION + 28
GRANT = 0x42444C31
MAX = 0xFFFFFFFF
STOP = ROM + 2048 * 1024 - 16
BD02 = int.from_bytes(b"BD02", "little")


def require(condition, context):
    """Fail the replay even under an optimized Python interpreter."""
    if not condition:
        raise ValueError(f"U575ZI bench protocol mismatch: {context}")


class Mailbox:
    """Single isolated reset and debugger session with no hardware access."""

    def __init__(self, folder, name):
        self.image = image = Image(folder, name, timer=True)
        self.cpu = image.cpu
        self.io = image.symbols["BLUE_IO"]
        self.chart = image.symbols.get("BLUE_CHART")
        self.pc = image.reset
        self.publish()
        self.write(self.io, 13, 9)
        if self.chart is not None:
            self.write(self.chart + 84, BD02)
            self.write(self.chart + 96, 417)
            self.write(self.chart + 1128, 417, 1)
        self.wait()
        require(self.read(SYSTICK, 2) == (7, 3999), "SysTick clock source or period")
        require(self.read(self.io, 2) == (0, 0), "stale ingress after reset")
        require(self.read(self.io + MISSION, 18) == (0,) * 18, "old grant")
        if self.chart is not None:
            require(self.read(self.chart, 22) == (0,) * 22, "old chart authority")
            require(self.read(self.chart + 96) == (0,), "old media request")
            require(self.read(self.chart + 1128, 2) == (0, 0), "old media status")
        # Derive the private clock layout from the running image, not Rust field order.
        [millis] = [v for k, v in image.symbols.items() if k.endswith("6MILLIS")]
        self.tick(1)
        words = self.read(millis, 2)
        require(sorted(words) == [0, 1], "SysTick increment")
        self.low = millis + 4 * words.index(1)
        self.high = millis + 4 * words.index(0)
        self.publish(epoch=0)
        self.wait()
        self.publish(key=0)
        self.wait()
        require(self.read(self.io + TX, 11) == (0,) * 11, "zero epoch or missing grant")

    def read(self, addr, n=1):
        """Read n consecutive little-endian words from the debugger view."""
        return struct.unpack(f"<{n}I", self.cpu.mem_read(addr, 4 * n))

    def write(self, addr, *words):
        """Inject debugger words directly into simulated SRAM1."""
        self.cpu.mem_write(addr, struct.pack(f"<{len(words)}I", *words))

    def publish(self, *, epoch=1, key=GRANT):
        """Write the producer's mission fields first and permission word last."""
        self.cpu.mem_write(
            self.io + MISSION, struct.pack("<IfffIf", epoch, 40, 12, 70.1568, 0, 40)
        )
        self.write(self.io + MISSION + 24, key)

    def wait(self):
        """Resume to the next WFI or fail on a busy loop."""
        self.pc = self.image.run(self.pc, STOP, count=1_000_000)
        require(self.cpu.mem_read(self.pc - 2, 2) == b"\x30\xbf", hex(self.pc))

    def tick(self, n):
        """Call the ELF timer handler as a subroutine with foreground state saved."""
        state = self.cpu.context_save()
        self.cpu.reg_write(arm.UC_ARM_REG_LR, STOP | 1)
        for _ in range(n):
            require(
                self.image.run(self.image.symbols["SysTick"], STOP, count=100) == STOP,
                "timer exception body",
            )
        self.cpu.context_restore(state)

    def result(self, serial, issued, *, fault=0):
        """Check all fields including heartbeat TTL, safety state and zero proposals."""
        words = self.read(self.io + TX, 11)
        require(
            words
            == (
                1,
                1,
                issued,
                (issued + 150) & MAX,
                7 if fault else 0,
                0,
                0,
                fault,
                int(bool(fault)),
                0,
                serial,
            ),
            words,
        )


def board(folder):
    """Check packet, time and inhibit behavior across both 32-bit rollovers."""
    b = Mailbox(folder, "u575")
    b.write(b.low, MAX - 15)
    b.write(b.io, 16, MAX - 15)
    b.publish()
    b.wait()
    require(b.read(b.io, 2) == (16, 16), "full ring not drained across wrap")
    require(b.read(b.io + MISSION + 24) == (0,), "grant not consumed")
    b.result(1, MAX - 15)
    b.tick(99)
    b.wait()
    b.result(1, MAX - 15)
    require(b.read(b.high) == (1,), "millisecond rollover not carried")
    b.tick(1)
    b.wait()
    b.result(2, 84)
    b.write(b.io, 49)
    b.tick(100)
    b.wait()
    require(b.read(b.io, 2) == (49, 16), "overwritten input consumed")
    b.result(3, 184, fault=2)
    b.write(b.io, 16)
    b.publish(epoch=2)
    b.tick(100)
    b.wait()
    b.result(4, 284, fault=2)
    # Independent foreground suspension must also inhibit before dispatch.
    late = Mailbox(folder, "u575")
    late.publish()
    late.wait()
    late.result(1, 1)
    late.tick(201)
    late.wait()
    late.result(2, 202, fault=6)
    reports = [b.image.report(), late.image.report()]
    return {
        **max(reports, key=lambda r: r["observed_stack_bytes"]),
        "across_wrap_issued_low_ms": [MAX - 15, 84, 184, 284],
        "drained_slots": 32,
        "overrun_slots": 33,
        "overrun_latched": True,
        "late_grant_ms": 201,
        "late_retrieval": True,
    }


def region(folder):
    """Reject missing or unreviewed chart, short read and silent media across wrap."""
    reports = []
    for failure in ("missing", "revision", "short_read", "timeout"):
        b = Mailbox(folder, "u575-region")
        chart = b.chart
        b.publish()
        b.write(b.low, MAX - 3)
        b.write(chart, 2_254_064)
        if failure != "missing":
            b.write(chart + 80, 2 if failure == "revision" else 1, BD02)
        polls = 0

        def observe(cpu, access, addr, size, value, user):
            nonlocal polls
            if b.read(chart + 96) == (1,):
                polls += 1
                if failure == "short_read":
                    b.write(chart + 1124, 63, 1)
                elif failure == "timeout":
                    # Pause the external media producer. Advance the low word
                    # just before each poll, including the 32-bit rollover.
                    b.write(b.low, (MAX - 3 + polls) & MAX)

        hook = b.cpu.hook_add(
            u.UC_HOOK_MEM_READ, observe, begin=chart + 1128, end=chart + 1131
        )
        b.wait()
        b.cpu.hook_del(hook)
        require(b.read(chart + 1132) == (MAX,), failure)
        require(b.read(chart + 84) == (0,), "unconsumed approval")
        if failure in ("missing", "revision"):
            require(b.read(chart + 96) == (0,), "unapproved media request")
        else:
            require(b.read(chart + 88, 3) == (0, 64, 1), "BD02 header request")
            require(polls == (10 if failure == "timeout" else 1), (failure, polls))
        b.write(chart + 80, 1, BD02)
        b.publish(epoch=2)
        b.tick(100)
        b.wait()
        require(b.read(chart + 1132) == (MAX,), "media fault cleared")
        require(b.read(b.io + TX, 11) == (0,) * 11, "dispatched despite failed mount")
        reports.append((failure, b.image.report()))
    return {
        **max((r for _, r in reports), key=lambda r: r["observed_stack_bytes"]),
        "inhibited": [case for case, _ in reports],
        "missing_media_timeout_ms": 10,
    }


def main():
    """Write the observed checks with both exact image identities."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kernels", type=Path, default=Path("build/analysis/peripheral")
    )
    folder = parser.parse_args().kernels
    result = {"board": board(folder), "region-bench": region(folder)}
    report = json.dumps(result, indent=2) + "\n"
    (folder / "mailbox-results.json").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
