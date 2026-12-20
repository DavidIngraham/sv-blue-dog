"""Run one private loopback service under a disposable Linux directory for browser checks."""

import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time


def main():
    """Provision test-only credentials over stdin and clean up on EOF or browser exit."""
    args = json.loads(sys.stdin.readline())
    with tempfile.TemporaryDirectory(prefix="blue-shore-browser-") as scratch:
        home = Path(scratch) / "station"
        cli = Path(args["binary"]).expanduser().resolve(strict=True)
        base = ["--data", home]
        demo = [] if args.get("private") else ["--demo"]
        flags = [] if not demo else ["--demo-utc", "1800000000"]
        subprocess.run(
            [
                cli,
                "init",
                *base,
                *demo,
                *flags,
                "--admin",
                "reviewer",
                "--password-stdin",
            ],
            check=True,
            input=(args["password"] + "\n").encode(),
            timeout=45,
        )
        if demo:
            package = Path(args["manifest"]).read_bytes()
            pin = json.loads(package)["sha256"]
            if len(pin) != 64 or any(c not in "0123456789abcdef" for c in pin):
                raise ValueError("Invalid temporary map pin")
            (home / "map-pins" / (pin + ".json")).write_bytes(package)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        source = (
            []
            if not demo
            else ["--cartridge", Path(args["cartridge"]).resolve(strict=True)]
        )
        proc = subprocess.Popen(
            [
                cli,
                "serve",
                *base,
                *demo,
                "--web",
                Path(__file__).resolve().parents[1],
                "--brand",
                "brand",
                "--cesium",
                "projects/shore/web/node_modules/cesium/Build/Cesium",
                "--geography",
                Path(
                    args.get("geography")
                    or Path(args["cartridge"]).parent / "geography"
                ),
                "--http-local",
                "--listen",
                f"127.0.0.1:{port}",
                *source,
            ],
            stdin=subprocess.DEVNULL,
            stdout=sys.stderr,
        )
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError("Station failed to start")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError("No local listener")
            print(port, flush=True)
            sys.stdin.readline()
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__ == "__main__":
    main()
