"""Bench signing and flash adapter for the C selector. No production keys."""

import ctypes as c
from hashlib import sha256
from struct import Struct

from cryptography.exceptions import InvalidSignature

HEADER = Struct("<4sIIII32s32s32s12x")
# hardware revision, role and installation identity are in the context digest.
MAP = c.CFUNCTYPE(c.c_void_p, c.c_uint)
ERASE = c.CFUNCTYPE(c.c_bool, c.c_uint)
PROGRAM = c.CFUNCTYPE(c.c_bool, c.c_uint, c.c_uint32, c.c_void_p, c.c_uint32)
AUTH = c.CFUNCTYPE(c.c_uint32, c.c_uint, c.c_void_p)
ALLOW = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.c_void_p)
HEALTH = c.CFUNCTYPE(c.c_bool, c.c_void_p)


def digest(data):
    """Return the raw SHA-256 identity."""
    return sha256(data).digest()


def image(key, context, slot, version, payload, baseline=bytes(32), campaign=1):
    """Sign little-endian manifest and padded image for exactly one logical slot."""
    if not payload or slot not in (0, 1) or not version or len(baseline) != 32:
        raise ValueError("invalid image")
    body = HEADER.pack(
        b"BD01",
        slot,
        version,
        len(payload),
        campaign,
        digest(context),
        baseline,
        digest(payload),
    )
    body += payload + bytes((-len(payload)) % 16)
    return body + key.sign(body)


class Port(c.Structure):
    """Match the native callback table. Keep callback instances alive."""

    _fields_ = [
        ("map", MAP),
        ("erase", ERASE),
        ("program", PROGRAM),
        ("authenticate", AUTH),
        ("authorize", ALLOW),
        ("healthy", HEALTH),
        ("capacity", c.c_uint32),
        ("unit", c.c_uint32),
    ]


class Bench:
    """Model isolated flash regions and an external epoch and health supervisor.

    Each mutation consumes one fault index. At cut, apply only prefix bytes
    and signal failure. Reset must be invoked before another operation.
    """

    def __init__(self, lib, release, authority, context, unit=8, capacity=512):
        self.lib = lib
        self.release = release
        self.authority = authority
        self.context = context
        self.flash = [
            (c.c_ubyte * n)(*([255] * n)) for n in (capacity, capacity, 64, 64)
        ]
        self.port = Port(
            MAP(lambda p: c.addressof(self.flash[p])),
            ERASE(self.erase),
            PROGRAM(self.program),
            AUTH(self.authenticate),
            ALLOW(self.authorize),
            HEALTH(self.healthy),
            capacity,
            unit,
        )
        self.state = (c.c_uint64 * ((lib.bd_state_bytes() + 7) // 8))()
        self.ops = []
        self.cut = None
        self.prefix = 0
        self.epoch = self.now = 0
        self.grant = self.running = self.deadline = None
        self.guards = self.self_test = self.restored = False

    def reset(self):
        """Model independent reset and lost volatile authorization state."""
        self.guards = self.self_test = self.restored = False
        self.epoch += 1
        self.running = self.deadline = None
        return self.lib.bd_reset(self.state, c.byref(self.port))

    def advance(self, ticks):
        """Advance independent bench time. Return reset selection on timeout."""
        if ticks < 0:
            raise ValueError("negative time")
        self.now += ticks
        if self.deadline is not None and self.now >= self.deadline:
            return self.reset()
        return None

    def mutate(self, p, offset, data):
        """Model a torn erase or aligned program, retaining every durable prefix."""
        self.ops.append((p, offset, len(data)))
        fail = self.cut == len(self.ops)
        if fail:
            data = data[: self.prefix]
        self.flash[p][offset : offset + len(data)] = data
        return not fail

    def erase(self, p):
        """Erase a logical region without affecting neighboring regions."""
        return self.mutate(p, 0, b"\xff" * len(self.flash[p]))

    def program(self, p, offset, src, n):
        """Reject unaligned, out of range and zero-to-one programming."""
        data = c.string_at(src, n)
        if (
            offset + n > len(self.flash[p])
            or offset % self.port.unit
            or n % self.port.unit
        ):
            return False
        if any(a & b != b for a, b in zip(self.flash[p][offset : offset + n], data)):
            return False
        for i in range(0, n, self.port.unit):
            if not self.mutate(p, offset + i, data[i : i + self.port.unit]):
                return False
        return True

    def artifact(self, slot):
        """Return the bounded signed extent or empty bytes on invalid metadata."""
        data = bytes(self.flash[slot])
        magic, target, v, n, _, ctx, _, h = HEADER.unpack_from(data)
        end = HEADER.size + n + (-n) % 16 + 64
        if (
            magic != b"BD01"
            or target != slot
            or not v
            or not n
            or end > len(data)
            or ctx != digest(self.context)
            or digest(data[HEADER.size : HEADER.size + n]) != h
            or data[end:] != b"\xff" * (len(data) - end)
        ):
            return b""
        try:
            self.release.verify(data[end - 64 : end], data[: end - 64])
        except InvalidSignature:
            return b""
        return data[:end]

    def authenticate(self, slot, dst):
        """Verify before exposing version and identity to the C core."""
        data = self.artifact(slot)
        if not data:
            return 0
        c.memmove(dst, digest(data), 32)
        return HEADER.unpack_from(data)[2]

    def message(self, base, candidate, expiry):
        """Bind one activation to this installation, signed release and boot."""
        return (
            b"BD-GRANT-1"
            + digest(self.context)
            + base
            + candidate
            + Struct("<QQ").pack(self.epoch, expiry)
        )

    def issue(self, key, base, candidate, expiry):
        """Bench authority signs one activation, independently of release signing."""
        self.grant = (
            expiry,
            key.sign(self.message(digest(base), digest(candidate), expiry)),
        )

    def authorize(self, old, new):
        """Check current local evidence and consume the grant before trial."""
        if self.guards is not True or not self.grant or self.deadline is not None:
            return False
        base, candidate = c.string_at(old, 32), c.string_at(new, 32)
        expiry, sig = self.grant
        if self.now >= expiry:
            return False
        try:
            self.authority.verify(sig, self.message(base, candidate, expiry))
        except InvalidSignature:
            return False
        if not any(
            data and digest(data) == candidate and HEADER.unpack_from(data)[6] == base
            for data in (self.artifact(0), self.artifact(1))
        ):
            return False
        self.grant = None
        self.running = None
        self.self_test = self.restored = False
        self.deadline = min(self.now + 10, expiry)
        return True

    def healthy(self, new):
        """Require fresh observed identity, self-test and restored service."""
        return (
            self.deadline is not None
            and self.now < self.deadline
            and self.running == (self.epoch, c.string_at(new, 32))
            and self.self_test is True
            and self.restored is True
        )
