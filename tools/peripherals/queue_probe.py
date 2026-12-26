"""Count complete dual-channel N1 producer work, including the Embassy queue.

Use the exact IQ buffers, silicon cuts, unaligned addresses and portable C
answers from the kernel screen. The consumer is timed separately against an
immediately ready memory writer. No IRQ, DMA, RF, UART or executor latency is
included. The result is an instruction screen, never board cycle evidence.
"""

import argparse
from binascii import crc_hqx
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

import unicorn as u
from unicorn import arm_const as arm

from projects.vessel.sensors.ais.analysis.arm_probe import (
    DATA,
    RAM,
    ROM,
    SP,
    STOP,
    WORK,
)
from tools.peripherals.probe import ACQUISITION

QUEUE = RAM + 4096
OUTPUT = RAM + 12288
CEILING = 150_000
SOURCES = (
    "Cargo.lock",
    "projects/vessel/sensors/ais/firmware/Cargo.toml",
    "projects/vessel/sensors/ais/firmware/src/bin/queued.rs",
    "projects/vessel/sensors/ais/firmware/queued.x",
    "projects/vessel/sensors/ais/firmware/src/lib.rs",
    "projects/vessel/sensors/ais/firmware/src/service.rs",
    "projects/vessel/sensors/ais/firmware/src/link.rs",
    "projects/vessel/sensors/ais/firmware/receiver.c",
    "projects/vessel/sensors/ais/firmware/receiver.h",
    "tools/peripherals/queue.sh",
    "tools/peripherals/probe.py",
    "tools/peripherals/queue_probe.py",
    "projects/vessel/sensors/ais/analysis/arm_probe.py",
)


def frame(wire, expected):
    """Validate the serialized wire independently of the embedded decoder."""
    if not (19 <= len(wire) <= 114 and wire[0] == wire[-1] == 126):
        raise ValueError("N1 frame length or delimiter")
    data = bytearray()
    escaped = False
    for byte in wire[1:-1]:
        if escaped:
            if byte not in (0x5D, 0x5E):
                raise ValueError("invalid escaped byte")
            data.append(byte ^ 32)
            escaped = False
        elif byte == 0x7D:
            escaped = True
        elif byte == 0x7E:
            raise ValueError("unescaped delimiter")
        else:
            data.append(byte)
    if escaped or crc_hqx(data[:-2], 65535) != int.from_bytes(data[-2:], "little"):
        raise ValueError("N1 frame checksum")
    version, channel, flags, epoch, sequence, sample = struct.unpack_from(
        "<BBBIII", data
    )
    if (version, flags, epoch, sequence) != (1, 0, 1, expected):
        raise ValueError("wrong version, fault, epoch or sequence")
    return channel, sample, bytes(data[15:-2])


def symbols(folder):
    """Attribute sampled instruction addresses to linker symbols."""
    result = {}
    buckets = (
        "polyphase",
        "demodulate",
        "decimate",
        "symbol",
        "crc",
        "enqueue",
        "Record5write",
        "memcpy",
        "memclr",
        "div_rem",
    )
    for line in (folder / "n1-queued.map").read_text().splitlines():
        fields = line.split()
        if len(fields) != 4 or fields[2].lower() != "t":
            continue
        start, size = [int(v, 16) for v in fields[:2]]
        name = fields[3]
        if name not in ("n1_half", "n1_pop"):
            name = next((n for n in buckets if n in name), "other")
        result.update(dict.fromkeys(range(start, start + size, 2), name))
    return result


class Probe:
    """A single fresh emulated N1 and memory-backed transmitter."""

    def __init__(self, code, entry):
        self.entry = entry
        self.cpu = cpu = u.Uc(u.UC_ARCH_ARM, u.UC_MODE_THUMB | u.UC_MODE_MCLASS)
        cpu.ctl_set_cpu_model(arm.UC_CPU_ARM_CORTEX_M0)
        cpu.mem_map(ROM, 65536, u.UC_PROT_READ | u.UC_PROT_EXEC)
        cpu.mem_write(ROM, code)
        cpu.mem_map(RAM, 32768, u.UC_PROT_READ | u.UC_PROT_WRITE)
        self.sequence = 0
        self.wire_bytes = 0
        self.count = 0
        self.hits = None

        def count(cpu, pc, size, user):
            self.count += 1
            if self.hits is not None:
                self.hits[pc] += 1

        cpu.hook_add(u.UC_HOOK_CODE, count)
        if self.call("n1_queue_reset", RAM, QUEUE) != 1:
            raise ValueError("missing N1 acquisition")
        result = self.pop()
        if result != (2, 0, b""):
            raise ValueError("missing initial heartbeat")

    def call(self, name, *args):
        """Call one isolated target function and count its dynamic instructions."""
        self.count = 0
        self.cpu.reg_write(arm.UC_ARM_REG_SP, SP)
        self.cpu.reg_write(arm.UC_ARM_REG_LR, STOP | 1)
        for index, arg in enumerate(args):
            self.cpu.reg_write(arm.UC_ARM_REG_R0 + index, arg)
        self.cpu.emu_start(self.entry[name] | 1, STOP, count=1_000_000)
        if self.cpu.reg_read(arm.UC_ARM_REG_PC) != STOP:
            raise RuntimeError(f"probe did not complete: {name}")
        return self.cpu.reg_read(arm.UC_ARM_REG_R0)

    def pop(self):
        """Read and check the next frame. None means the writer is idle."""
        n = self.call("n1_pop", QUEUE, OUTPUT)
        if n == 0:
            return None
        if n > 114:
            raise ValueError("queue transmission failed")
        packet = frame(self.cpu.mem_read(OUTPUT, n), self.sequence)
        self.sequence += 1
        self.wire_bytes += n
        return packet


def measure(code, entry, key, control, attribution):
    """Replay one matched input and verify every emitted channel, index and payload."""
    name, cut, odd = key.rsplit("-", 2)
    raw = bytearray((WORK / f"{name}.iq").read_bytes())
    if cut == "1":
        raw[0::2], raw[1::2] = raw[1::2], raw[0::2]
    if (
        sha256(raw).hexdigest() != control["iq"]
        or len(raw) != len(control["instructions"]) * 2048
    ):
        raise ValueError("kernel comparison input changed")
    probe = Probe(code, entry)
    address = DATA + int(odd)
    arrivals, producer, drains, sizes = [], [], [], []
    profile = {}
    for index in range(len(control["instructions"])):
        probe.cpu.mem_write(address, bytes(raw[index * 2048 : (index + 1) * 2048]))
        if name == "long" and odd == "0" and cut == "1":
            probe.hits = Counter()
        if probe.call("n1_half", RAM, int(cut), address) != 1:
            raise ValueError("producer rejected an input half")
        producer.append(probe.count)
        if probe.hits is not None and probe.count == max(producer):
            counts = Counter()
            for pc, n in probe.hits.items():
                counts[attribution.get(pc, "other")] += n
            profile = dict(buffer=index, buckets=counts)
        probe.hits = None
        elapsed = 0
        start = probe.wire_bytes
        while True:
            event = probe.pop()
            elapsed += probe.count
            if event is None:
                break
            ch, sample, data = event
            arrivals.append(f"{ch} {sample} {data.hex()}")
        drains.append(elapsed)
        sizes.append(probe.wire_bytes - start)
    lines = (WORK / f"{name}-lean.txt").read_text().splitlines()
    if arrivals != lines or arrivals != control["frames"]:
        raise ValueError(f"queued wire mismatch: {key}: {arrivals} vs {lines}")
    if probe.call("n1_heartbeat", RAM) != 1:
        raise ValueError("health producer failed")
    heartbeat = probe.count
    start = probe.wire_bytes
    if probe.pop() != (2, len(raw) // 4, b""):
        raise ValueError("health sample counter")
    return dict(
        iq=control["iq"],
        frames_sha256=sha256("\n".join(lines).encode()).hexdigest(),
        frames=len(lines),
        producer=producer,
        consumer=drains,
        wire_bytes=sizes,
        heartbeat=heartbeat,
        heartbeat_drain=probe.count,
        heartbeat_bytes=probe.wire_bytes - start,
        breakdown=profile,
    )


def main():
    """Compare all matched acquisition records or an explicit diagnostic subset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernels", type=Path, default=WORK.parent / "peripheral")
    parser.add_argument("--only", choices=ACQUISITION)
    args = parser.parse_args()
    folder = args.kernels
    code = (folder / "n1-queued.bin").read_bytes()
    if not code or len(code) >= STOP - ROM:
        raise ValueError("wrong image size")
    entry = {
        fields[2]: int(fields[0], 16)
        for line in (folder / "n1-queued.sym").read_text().splitlines()
        if len(fields := line.split()) == 3
    }
    baseline = (folder / "n1-counts.json").read_bytes().replace(b"\r\n", b"\n")
    controls = json.loads(baseline)
    if set(controls) != {f"{name}-2-0" for name in ACQUISITION} | {
        "long-1-0",
        "long-1-1",
        "long-2-1",
    }:
        raise ValueError("first run the full N1 kernel screen")
    rows = {}
    attribution = symbols(folder)
    for key, control in controls.items():
        if args.only and key.rsplit("-", 2)[0] != args.only:
            continue
        r = rows[key] = measure(code, entry, key, control, attribution)
        print(key, max(r["producer"]), max(r["consumer"]), r["breakdown"], flush=True)
    peak = max(max(r["producer"]) for r in rows.values())
    result = dict(
        emulator=u.__version__,
        image=sha256(code).hexdigest(),
        flash=len(code),
        control=sha256(baseline).hexdigest(),
        producer_limit_exclusive=CEILING,
        peak_producer=peak,
        peak_with_serial_drain=max(
            max(a + b for a, b in zip(r["producer"], r["consumer"], strict=True))
            for r in rows.values()
        ),
        inputs={
            name: sha256(Path(name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in SOURCES
        },
        rows=rows,
    )
    path = folder / ("n1-diagnostic.json" if args.only else "n1-queue.json")
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    if result["peak_with_serial_drain"] >= CEILING:
        raise SystemExit(
            f"N1 producer + memory drain reaches instruction limit: "
            f"{result['peak_with_serial_drain']} >= {CEILING}"
        )


if __name__ == "__main__":
    main()
