"""Host framing for maintenance UART, plus offline signed factory and trial artifacts."""

from struct import pack, unpack_from
from zlib import crc32
from .host import digest, HEADER


def factory_selector(artifact):
    """Encode the first 64 bytes of page two for a trusted slot-zero factory image."""
    magic, slot, version, *_ = HEADER.unpack_from(artifact)
    if magic != b"BD01" or slot or not version:
        raise ValueError("factory requires a slot-zero release")
    body = pack("<II", version, slot) + digest(artifact)
    return body + pack("<I", crc32(body)) + bytes(20)


def grant(key, context, base, candidate, epoch, expiry):
    """Sign an activation for one device, confirmed baseline, boot and deadline."""
    times = pack("<QQ", epoch, expiry)
    body = b"BD-GRANT-1" + digest(context) + digest(base) + digest(candidate) + times
    return times[8:] + key.sign(body)


def frame(op, offset, identity, payload=b""):
    """Encode one BDU1 request. CRC detects line errors only."""
    if len(identity) != 32 or len(payload) > 128:
        raise ValueError("invalid digest or payload size")
    body = pack("<4sBB2xI32s128s", b"BDU1", op, len(payload), offset, identity, payload)
    return body + pack("<I", crc32(body))


def transfer(exchange, artifact, activation=None):
    """Stage through a callable accepting 176 bytes and returning 48 bytes.

    Return acknowledged extent. A nonempty, separately signed grant asks for
    a trial. A lost trial response means unknown outcome and must not be retried.
    """
    identity = digest(artifact)

    def send(op, offset, expected, data=b""):
        ack = exchange(frame(op, offset, identity, data))
        if len(ack) != 48 or crc32(ack[:44]) != unpack_from("<I", ack, 44)[0]:
            raise IOError("invalid acknowledgement")
        if (
            ack[:6] != b"BDA1" + bytes([op, 1])
            or ack[12:44] != identity
            or unpack_from("<I", ack, 8)[0] != expected
        ):
            raise IOError("rejected or stale acknowledgement")

    if (
        len(artifact) % 16
        or len(artifact) < 208
        or (activation is not None and len(activation) != 72)
    ):
        raise ValueError("invalid artifact or grant length")
    send(1, len(artifact), 0)
    for i in range(0, len(artifact), 128):
        data = artifact[i : i + 128]
        send(2, i, i + len(data), data)
    if activation is not None:
        send(3, len(artifact), len(artifact), activation)
    return len(artifact)


def serial_exchange(stream):
    """Adapt a configured binary UART with finite read/write timeouts."""

    def exchange(request):
        if stream.write(request) != len(request):
            raise IOError("short UART write")
        return stream.read(48)

    return exchange
