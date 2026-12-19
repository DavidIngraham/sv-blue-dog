"""Bind a reviewed map and normalized backend messages to a virtual leg.

The caller supplies independent scoring truth. The blade, loading, motion,
stage and energy assumptions travel with the mission policy. This adapter has
no hardware launch or network write authority.
"""

from hashlib import sha256
import math
from pathlib import Path


def install(package, manifest, policy, messages, *, truth, actual_stage, actual_fall):
    """Return a reach job block using an independently approved manifest.

    Messages are (delivery time in ms from leg start, backend result) pairs.
    Preserve the agency observation time across delayed and repeated delivery.
    Fail atomically on a bad map, impossible clock or incompatible reference.
    """
    data = Path(package).read_bytes()
    meta = manifest["review"]
    if (
        len(data) != 6168
        or data[:4] != b"BD01"
        or sha256(data).hexdigest() != manifest["package_sha256"]
        or int.from_bytes(data[-4:], "little") != manifest["checksum"]
        or not manifest["wet_cells"]
    ):
        raise ValueError("invalid chart bytes or coverage")
    for k in ("reach", "reference", "valid_to"):
        if meta[k] != policy[k]:
            raise ValueError("chart mismatch: " + k)
    if (
        policy["duration"] <= 0
        or policy["start"] + math.ceil(policy["duration"]) > policy["valid_to"]
    ):
        raise ValueError("chart expires before return")
    levels = []
    last = -1
    for elapsed, receipt in messages:
        if not isinstance(elapsed, int) or elapsed < 0 or elapsed < last:
            raise ValueError("invalid delivery time")
        last = elapsed
        l = receipt["level"]
        if (
            l["reach"] != policy["reach"]
            or l["reference"] != policy["reference"]
            or l["observed"] > policy["start"] + elapsed // 1000
        ):
            raise ValueError("observation cannot be used at delivery")
        levels.append([elapsed, dict(l)])
    return dict(
        enabled=True,
        policy=dict(policy),
        package=list(data),
        checksum=manifest["checksum"],
        levels=levels,
        truth=truth,
        actual_stage=actual_stage,
        actual_fall=actual_fall,
    )
