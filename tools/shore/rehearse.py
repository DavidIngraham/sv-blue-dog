"""Exercise only a disposable, native production-profile release bundle.

Run on the Linux deployment host before connecting a proxy or any gateway.
Passwords and cookies stay in memory. No external DNS lookup or TLS claim is
made when exercising the expected origin behind the local proxy boundary.
"""

from contextlib import contextmanager
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time


@contextmanager
def serve(bundle, home, proxied):
    """Start the packaged release on a random loopback port, with real profile checks."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    local = f"127.0.0.1:{port}"
    host = "station.example.invalid" if proxied else local
    args = [
        "./blue-shore",
        "serve",
        "--data",
        home,
        "--web",
        "web",
        "--cesium",
        "cesium",
        "--geography",
        "geography",
        "--brand",
        "brand",
        "--listen",
        local,
    ]
    args += ["--origin", f"https://{host}"] if proxied else ["--http-local"]
    process = subprocess.Popen(args, cwd=bundle)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Packaged release stopped before startup")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            raise RuntimeError("Packaged release did not bind")
        yield port, host
    finally:
        process.terminate()
        process.wait(timeout=10)


def check(bundle):
    """Check installed paths, private/public boundaries, restart and profile isolation."""
    bundle = bundle.resolve(strict=True)
    subprocess.run(
        ["sha256sum", "--quiet", "--check", "SHA256SUMS"], cwd=bundle, check=True
    )
    for private in (
        "web/sim",
        "web/index.html",
        "web/public.js",
        "web/map.js",
        "web/recording.json",
        "web/station-worker.js",
        "web/blue_station.wasm",
        "web/cartridge.json",
    ):
        assert not (bundle / private).exists(), private
    inventory = subprocess.check_output([bundle / "blue-shore", "web-files"], text=True)
    installed = {
        path.relative_to(bundle / "web").as_posix()
        for path in (bundle / "web").rglob("*")
        if path.is_file() and path.name != "README.md"
    }
    assert installed == set(inventory.splitlines())
    with tempfile.TemporaryDirectory(prefix="station-rehearsal-") as directory:
        home = Path(directory) / "volume"
        password = secrets.token_urlsafe(32)
        subprocess.run(
            [
                bundle / "blue-shore",
                "init",
                "--data",
                home,
                "--admin",
                "captain",
                "--password-stdin",
            ],
            input=(password + "\n").encode(),
            check=True,
        )
        for proxy in (False, True):
            with serve(bundle, home, proxy) as (port, host):
                headers = {"Host": host}

                def request(path, expect=200, body=None):
                    conn = HTTPConnection("127.0.0.1", port, timeout=10)
                    try:
                        conn.request(
                            "GET" if body is None else "POST",
                            path,
                            body=None if body is None else json.dumps(body),
                            headers={**headers, "Content-Type": "application/json"},
                        )
                        response = conn.getresponse()
                        data = response.read()
                        assert response.status == expect, (
                            path,
                            response.status,
                            expect,
                        )
                        cookie = response.getheader("Set-Cookie")
                        if path.startswith("/api/v1/public/"):
                            assert cookie is None
                            assert response.getheader("X-Blue-Terrain") == "1"
                        if path in ("/", "/index.html"):
                            csp = response.getheader("Content-Security-Policy")
                            assert "connect-src 'self';" in csp
                            assert "frame-ancestors 'none'" in csp
                            assert cookie is None
                        assert response.getheader("Cache-Control") == "no-store"
                        if cookie:
                            assert ("Secure" in cookie) == proxy
                            headers["Cookie"] = cookie.split(";")[0]
                        if "application/json" in response.getheader("Content-Type", ""):
                            return json.loads(data)
                        return data
                    finally:
                        conn.close()

                shell = request("/")
                assert shell == request("/index.html") == request("/ops/")
                assert b"../ops/entry.js" in shell
                for asset in (
                    "/ops/entry.js",
                    "/ops/watch.js",
                    "/ops/watch.css",
                    "/ops/terrain.js",
                    "/ops/fleet.js",
                    "/station.js",
                    "/ops/reach.js",
                    "/ops/telemetry-panel.js",
                    "/geography/engine.js",
                    "/brand/blue-dog.svg",
                ):
                    assert request(asset)
                for blocked in (
                    "/sim/",
                    "/sim/host.js",
                    "/sim/cartridge.json",
                    "/blue_station.wasm",
                    "/station-worker.js",
                    "/public.js",
                    "/map.js",
                    "/recording.json",
                    "/ops/recording.js",
                    "/sim/experiments.js",
                    "/ops/../station-worker.js",
                    "/ops/%2E%2E/station-worker.js",
                    "/public-keys.json",
                    "/manifest.json",
                ):
                    request(blocked, 404)
                assert request("/api/v1/public/science")["events"] == []
                assert request("/api/v1/public/tracks")["tracks"] == []
                assert request("/api/v1/public/changes")["changes"] == []
                for path in ("session", "vessels", "events", "tasks", "audit"):
                    request(f"/api/v1/{path}", 401)
                request("/api/v1/fleet", 401, {"op": "snapshot"})
                session = request(
                    "/api/v1/session",
                    body={"username": "captain", "password": password},
                )
                assert session["demo"] is False
                headers["X-CSRF-Token"] = session["csrf"]
                assert request("/") == shell
                users = request("/api/v1/users")["users"]
                assert [u["username"] for u in users] == ["captain"]
                assert (
                    request("/api/v1/fleet", body={"op": "snapshot"})["vessels"] == []
                )
                request("/api/v1/fleet", 404, {"op": "step", "vessel_id": "sc01"})
                request("/api/v1/fleet", 404, {"op": "init", "vessels": []})
                print(
                    "Production profile, "
                    + ("proxy origin" if proxy else "local HTTP")
                    + " passed"
                )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 tools/shore/rehearse.py PACKAGED_BUNDLE")
    check(Path(sys.argv[1]))
