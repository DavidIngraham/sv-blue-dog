"""Exercise the target C verifier and UART protocol against independent Python signing."""

import ctypes as c
import os
from pathlib import Path
import subprocess
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .host import Bench, digest, image
from .transport import frame, transfer, grant, factory_selector

HERE = Path(__file__).resolve().parent
DEPS = HERE.parents[1] / "build/analysis/boot/deps"
NOW = c.CFUNCTYPE(c.c_uint64)
READY = c.CFUNCTYPE(c.c_bool)
ARM = c.CFUNCTYPE(c.c_bool, c.c_uint64)
OBSERVE = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.c_uint64)
KEY = c.c_ubyte * 32


class Supervisor(c.Structure):
    """Match the native supervisor table with simulated clock and health."""

    _fields_ = [
        ("context", KEY),
        ("release", KEY),
        ("authority", KEY),
        ("epoch", c.c_uint64),
        ("trial_ticks", c.c_uint64),
        ("now", NOW),
        ("maintenance", READY),
        ("arm", ARM),
        ("observe", OBSERVE),
    ]


@pytest.fixture(scope="module")
def service(tmp_path_factory):
    """Compile the pinned embedded verifier with the native compiler."""
    if not (DEPS / "mono").exists():
        pytest.skip("run sh libraries/boot/fetch.sh to test embedded crypto")
    path = tmp_path_factory.mktemp("port") / "service.dll"
    mono = DEPS / "mono/src"
    tls = DEPS / "tls"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-std=c11",
            "-O2",
            "-shared",
            "-fPIC",
            '-DMBEDTLS_CONFIG_FILE="sha_config.h"',
            *(
                f"-I{p}"
                for p in [
                    HERE,
                    mono,
                    mono / "optional",
                    tls / "include",
                    tls / "library",
                ]
            ),
            HERE / "boot.c",
            HERE / "service.c",
            mono / "monocypher.c",
            mono / "optional/monocypher-ed25519.c",
            tls / "library/sha256.c",
            tls / "library/platform_util.c",
            "-o",
            path,
        ],
        check=True,
    )
    dll = c.CDLL(str(path))
    dll.bd_local_confirm.restype = c.c_bool
    return dll


@pytest.mark.parametrize("unit", [4, 16])
def test_target(service, unit):
    """Signed staging and rollback use real C crypto with simulated flash only."""
    release = Ed25519PrivateKey.generate()
    authority = Ed25519PrivateKey.generate()
    context = b"WL33CC-A/receiver/001" if unit == 4 else b"U575/PS1/002"
    b = Bench(service, release.public_key(), authority.public_key(), context, unit)
    base = image(release, context, 0, 1, b"original")
    new = image(release, context, 1, 2, bytes(range(253)), digest(base))
    b.flash[0][: len(base)] = base
    b.flash[2][:] = factory_selector(base)
    deadlines = []
    s = Supervisor(
        KEY.from_buffer_copy(digest(context)),
        KEY.from_buffer_copy(release.public_key().public_bytes_raw()),
        KEY.from_buffer_copy(authority.public_key().public_bytes_raw()),
        1,
        10,
        NOW(lambda: b.now),
        READY(lambda: b.guards),
        ARM(lambda deadline: deadlines.append(deadline) is None),
        OBSERVE(
            lambda ptr, epoch: b.running == (epoch, c.string_at(ptr, 32)) and b.restored
        ),
    )

    def reset():
        s.epoch += 1
        return service.bd_open(c.byref(b.port), c.byref(s))

    trials = []

    def exchange(data):
        assert len(data) == 176
        reply = c.create_string_buffer(48)
        slot = service.bd_request(data, reply)
        if slot >= 0:
            trials.append(slot)
        return reply.raw

    assert reset() == 0
    assert service.bd_verified_slot() == 0
    with pytest.raises(IOError):
        transfer(exchange, new)
    assert not b.ops
    b.guards = True
    start = frame(1, len(new), digest(new))
    assert not exchange(start[:-1] + bytes([start[-1] ^ 1]))[5]
    assert not b.ops
    assert exchange(start)[5]
    assert not exchange(frame(2, 128, digest(new), new[128:256]))[5]
    assert not exchange(frame(2, 0, digest(base), new[:128]))[5]
    chunk = frame(2, 0, digest(new), new[:128])
    assert exchange(chunk)[5] and exchange(chunk)[5]
    assert not exchange(frame(2, 0, digest(new), bytes(128)))[5]
    for candidate in [
        new[:-1] + bytes([new[-1] ^ 1]),
        image(authority, context, 1, 2, b"bad", digest(base)),
        image(release, context, 1, 1, b"old", digest(base)),
        image(release, context + b"x", 1, 2, b"wrong", digest(base)),
    ]:
        with pytest.raises(IOError):
            transfer(
                exchange,
                candidate,
                grant(authority, context, base, candidate, s.epoch, 20),
            )
    for key, epoch, expiry in [
        (release, s.epoch, 20),
        (authority, s.epoch - 1, 20),
        (authority, s.epoch, 0),
    ]:
        with pytest.raises(IOError):
            transfer(exchange, new, grant(key, context, base, new, epoch, expiry))
    assert not deadlines and not trials
    transfer(exchange, new, grant(authority, context, base, new, s.epoch, 5))
    assert deadlines == [5] and trials == [1]
    assert service.bd_verified_slot() == 1
    assert not service.bd_local_confirm()
    b.now = 5
    assert service.bd_verified_slot() == -1
    b.running = (s.epoch, digest(new))
    b.restored = True
    assert not service.bd_local_confirm()
    assert reset() == 0
    transfer(exchange, new, grant(authority, context, base, new, s.epoch, 100))
    assert deadlines == [5, 15] and not service.bd_local_confirm()
    b.running = (s.epoch, digest(new))
    assert service.bd_local_confirm()
    assert reset() == 1
    b.flash[1][128] ^= 1
    assert reset() == -1
    assert not exchange(start)[5]
