"""Regenerate public, synthetic BD01, BDU1 and BDA1 interoperability vectors.

Run with `uv run python -m tools.peripherals.boot_fixture` from the repository.
The two fixed seeds are deliberately public test inputs. Never provision them.
"""

from pathlib import Path
from struct import pack
from zlib import crc32

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from libraries.boot.host import digest, image
from libraries.boot.transport import factory_selector, frame, grant


def vectors() -> dict[str, bytes]:
    """Produce the ordered little-endian signed messages for one update."""
    release = Ed25519PrivateKey.from_private_bytes(digest(b"synthetic release key"))
    authority = Ed25519PrivateKey.from_private_bytes(
        digest(b"synthetic bench grant key")
    )
    context = b"software reset fixture"
    base = image(release, context, 0, 6, b"baseline")
    candidate = image(release, context, 1, 7, b"new application", digest(base))
    identity = digest(candidate)
    activation = grant(authority, context, base, candidate, 13, 150)
    requests = {
        "begin": frame(1, len(candidate), identity),
        "first": frame(2, 0, identity, candidate[:128]),
        "second": frame(2, 128, identity, candidate[128:]),
        "trial": frame(3, len(candidate), identity, activation),
    }
    items = {
        "context": digest(context),
        "release": release.public_key().public_bytes_raw(),
        "authority": authority.public_key().public_bytes_raw(),
        "factory": base,
        "selector": factory_selector(base),
        "candidate": candidate,
        **requests,
        "conflict": frame(2, 0, identity, bytes(16)),
        "bad_grant": frame(3, len(candidate), identity, bytes(72)),
    }
    for (name, request), offset in zip(
        requests.items(), [0, 128, len(candidate), len(candidate)], strict=True
    ):
        ack = pack("<4sBB2xI32s", b"BDA1", request[4], 1, offset, identity)
        items[name + "_reply"] = ack + pack("<I", crc32(ack))
    return items


if __name__ == "__main__":
    destination = (
        Path(__file__).resolve().parents[2] / "libraries/boot/tests/frames.txt"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        "".join(f"{name} {data.hex()}\n" for name, data in vectors().items()),
        encoding="ascii",
        newline="\n",
    )
