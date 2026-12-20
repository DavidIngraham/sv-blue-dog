"""Check the private demonstration's CAD, loading and viewer before a switch."""

import base64
import hashlib
import json
from pathlib import Path
import sys


def check(geometry, cartridge):
    """Reject unrelated or stale display payloads without executing JavaScript."""
    prefix = "globalThis.poseGeometry="
    lines = geometry.read_text(encoding="utf-8").splitlines()
    (encoded,) = [line for line in lines if line.startswith(prefix)]
    mesh = json.loads(encoded.removeprefix(prefix).removesuffix(";"))
    trial = json.loads(cartridge.read_bytes())
    renderer = trial["renderer"]
    if (
        not mesh["index"]
        or mesh["index"] != trial["index"]
        or mesh["index"] != renderer["production"]["index"]
    ):
        raise ValueError("Different CAD assemblies for the trial and operator model")
    if not trial["jobs"]:
        raise ValueError("No installed vessel")
    for name, job in trial["jobs"].items():
        actual = job["sea"]["installed"]
        if (
            actual["identity"] != mesh["model"]
            or actual["ledgerSha256"] != mesh["ledger"]
        ):
            raise ValueError(f"Unexpected rig or loading in {name}")
    river = cartridge.with_name("river.js").read_bytes()
    if hashlib.sha256(river).hexdigest() != renderer["sha256"]:
        raise ValueError("Mismatched simulator viewer bundle")
    return mesh["model"], mesh["index"]


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or len(sys.argv) == 4 and sys.argv[3] != "--fleet":
        raise SystemExit(
            "usage: check_pose.py pose-geometry.js cartridge.json [--fleet]"
        )
    print(*check(Path(sys.argv[1]), Path(sys.argv[2])))
    if len(sys.argv) == 4:
        package = json.loads(Path(sys.argv[2]).read_bytes())
        wasm = base64.b64decode(package["wasm"], validate=True)
        if b"loiter" not in wasm or not wasm.startswith(b"\x00asm"):
            raise ValueError("Rebuild the simulator with protected fleet guidance")
        for name, raw, digest in (
            ("river.wasm", wasm, package.get("wasm_sha256")),
            (
                "BD02",
                base64.b64decode(package["batch"]["regional"], validate=True),
                package["meta"]["sha256"],
            ),
        ):
            if not digest or hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f"Mismatched {name} digest")
