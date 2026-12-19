"""Drive the freestanding C core through signed releases and torn flash writes."""

import ctypes as c
import os
from pathlib import Path
import subprocess
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .host import Bench, image, digest

HERE = Path(__file__).parent
RELEASE = Ed25519PrivateKey.generate()
GRANT = Ed25519PrivateKey.generate()
CONTEXT = b"N1/WL33CC/A/app/serial-001/bench-config-1"


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    """Load the same C selector used by the ARM build."""
    path = tmp_path_factory.mktemp("boot") / "selector.dll"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-O2",
            "-shared",
            "-fPIC",
            HERE / "boot.c",
            "-o",
            path,
        ],
        check=True,
    )
    dll = c.CDLL(str(path))
    for name in ("factory", "begin", "chunk", "confirm"):
        getattr(dll, "bd_" + name).restype = c.c_bool
    return dll


def factory(lib, unit=8, context=CONTEXT):
    """Provision a fresh image and confirmed selector before fault injection."""
    bench = Bench(lib, RELEASE.public_key(), GRANT.public_key(), context, unit)
    base = image(RELEASE, context, 0, 1, b"factory")
    bench.flash[0][: len(base)] = base
    assert lib.bd_factory(c.byref(bench.port))
    assert not lib.bd_factory(c.byref(bench.port))
    assert bench.reset() == 0
    return bench, base


def stage(b, data):
    """Exercise the chunk interface with a short final frame."""
    return b.lib.bd_begin(b.state, len(data)) and all(
        b.lib.bd_chunk(b.state, i, data[i : i + 64], len(data[i : i + 64]))
        for i in range(0, len(data), 64)
    )


def attempt(b, base, new, slot):
    """Run one complete signed trial with positive local observations."""
    b.guards = True
    b.issue(GRANT, base, new, 100)
    if not stage(b, new) or b.lib.bd_trial(b.state) != slot:
        return False
    b.self_test = b.restored = True
    b.running = (b.epoch, digest(new))
    return b.lib.bd_confirm(b.state)


@pytest.mark.parametrize(
    "unit,context",
    [(4, CONTEXT), (8, CONTEXT), (16, b"PS1/U575/A/loader/serial-002/bench-config-1")],
)
def test_cuts(lib, unit, context):
    """Cut every byte prefix of every mutation, including old page reuse."""
    b, first = factory(lib, unit, context)
    second = image(RELEASE, context, 1, 2, b"second", digest(first))
    third = image(RELEASE, context, 0, 3, bytes(range(83)), digest(second))
    assert attempt(b, first, second, 1)
    assert b.reset() == 1
    snapshot = list(map(bytes, b.flash))
    b.ops.clear()
    assert attempt(b, second, third, 0)
    assert b.reset() == 0
    ops = b.ops.copy()
    count = 0
    for cut, (_, _, n) in enumerate(ops, 1):
        for prefix in range(n + 1):
            for region, original in zip(b.flash, snapshot):
                region[:] = original
            assert b.reset() == 1
            b.ops.clear()
            b.cut, b.prefix = cut, prefix
            assert not attempt(b, second, third, 0)
            assert len(b.ops) == cut
            slot = b.reset()
            assert slot == (0 if cut == len(ops) and prefix == n else 1)
            assert b.artifact(slot) == (second if slot else third)
            assert b.reset() == slot
            count += 1
    print(unit, "byte-prefix interruptions", count)


def test_transfer(lib):
    """Reject malformed traffic without advancing the contiguous offset."""
    b, base = factory(lib)
    s = b.state
    assert not lib.bd_begin(s, 513)
    assert not lib.bd_begin(s, 0)
    assert lib.bd_begin(s, 64)
    assert not lib.bd_chunk(s, 8, base, 8)
    assert not lib.bd_chunk(s, 0, base, 7)
    assert lib.bd_chunk(s, 0, base, 16)
    assert lib.bd_chunk(s, 0, base, 16)
    assert not lib.bd_chunk(s, 0, b"x" * 16, 16)
    assert not lib.bd_chunk(s, 16, base, 56)
    assert lib.bd_trial(s) == -1
    assert b.reset() == 0
    assert not lib.bd_chunk(s, 16, base, 16)


def test_authentication(lib):
    """Reject wrong device, key, role, slot, baseline, version and modified bytes."""
    b, base = factory(lib)
    new = image(RELEASE, CONTEXT, 1, 2, b"boot", digest(base))
    for bad in (
        new[:-16],
        new[:-1] + bytes([new[-1] ^ 1]),
        new[:116] + b"X" + new[117:],
        image(GRANT, CONTEXT, 1, 2, b"boot", digest(base)),
        image(RELEASE, CONTEXT + b"x", 1, 2, b"boot", digest(base)),
        image(RELEASE, CONTEXT, 0, 2, b"boot", digest(base)),
        image(RELEASE, CONTEXT, 1, 1, b"boot", digest(base)),
        image(RELEASE, CONTEXT, 1, 2, b"boot"),
    ):
        assert not attempt(b, base, bad, 1)
        assert b.reset() == 0
    b.flash[0][128] ^= 1
    assert b.reset() == -1
    assert not lib.bd_begin(b.state, 64)


def test_grant_and_trial(lib):
    """Reboot invalidates grants. Confirmation cannot renew an expired trial."""
    b, base = factory(lib)
    new = image(RELEASE, CONTEXT, 1, 2, b"boot", digest(base))
    b.issue(GRANT, base, new, 100)
    assert b.reset() == 0
    assert stage(b, new)
    s = b.state
    b.guards = True
    assert lib.bd_trial(s) == -1
    for key, expiry in [(RELEASE, 100), (GRANT, 0)]:
        b.issue(key, base, new, expiry)
        assert lib.bd_trial(s) == -1
    b.issue(GRANT, base, new, 100)
    b.guards = None
    assert lib.bd_trial(s) == -1
    b.guards = True
    assert lib.bd_trial(s) == 1
    assert lib.bd_trial(s) == -1
    assert not lib.bd_begin(s, 64)
    b.running = (b.epoch, digest(new))
    assert not lib.bd_confirm(s)
    b.self_test = True
    assert not lib.bd_confirm(s)
    b.restored = True
    b.running = (b.epoch - 1, digest(new))
    assert not lib.bd_confirm(s)
    b.running = (b.epoch, digest(new))
    b.now = b.deadline
    assert not lib.bd_confirm(s)
    assert b.reset() == 0
    assert not lib.bd_confirm(s)
    assert stage(b, new)
    b.guards = True
    assert lib.bd_trial(s) == -1
    b.issue(GRANT, base, new, 100)
    assert lib.bd_trial(s) == 1
    b.flash[1][128] ^= 1
    assert not lib.bd_confirm(s)
    assert b.reset() == 0
    b.flash[2][40] ^= 1
    assert b.reset() == -1


def test_watchdog_without_host(lib):
    """A silent trial cannot inherit health or extend its deadline through reset."""
    b, base = factory(lib)
    new = image(RELEASE, CONTEXT, 1, 2, b"new", digest(base))
    b.guards = b.self_test = b.restored = True
    b.issue(GRANT, base, new, 7)
    assert stage(b, new) and lib.bd_trial(b.state) == 1
    b.running = (b.epoch, digest(new))
    assert not lib.bd_confirm(b.state)
    assert b.advance(6) is None
    assert b.advance(1) == 0
    assert b.reset() == 0
    assert not b.guards and not lib.bd_confirm(b.state)
