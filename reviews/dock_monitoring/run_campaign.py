"""Run a dock campaign with an owned, bounded-cache pinned OpenSysML service.

The service is stopped on success or failure. Port selection is local and the
campaign's native client still checks the pinned executable/client identity.
Use the dock_study CLI options after this module name.
"""

import os
from pathlib import Path
import socket
import subprocess
import sys
import time

from tools.boat_analysis.model.install import binary_path
from tools.boat_analysis.model.runtime import ROOT


def main(module="tools.boat_analysis.mission.dock_study"):
    """Own one service and one campaign; preserve logs and propagate failures."""
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    log_path = ROOT / "build/analysis/dock-service.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    environment = dict(
        os.environ, GOMEMLIMIT="3GiB", OPENSYSML_SERVICE=f"127.0.0.1:{port}"
    )
    with log_path.open("w") as log:
        service = subprocess.Popen(
            [
                str(binary_path("sysml-grpc")),
                "-host",
                "127.0.0.1",
                "-port",
                str(port),
                "-health-port",
                "0",
                "-cache-size",
                "4",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=environment,
            cwd=ROOT,
        )
        try:
            deadline = time.monotonic() + 15
            while True:
                if service.poll() is not None:
                    raise RuntimeError("Pinned service failed: " + str(log_path))
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError(
                            "Pinned service did not become ready"
                        ) from None
                    time.sleep(0.05)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    module,
                    *sys.argv[1:],
                ],
                env=environment,
                cwd=ROOT,
                check=False,
            )
            if result.returncode:
                raise SystemExit(result.returncode)
        finally:
            service.terminate()
            try:
                service.wait(timeout=10)
            except subprocess.TimeoutExpired:
                service.kill()
                service.wait()


if __name__ == "__main__":
    main()
