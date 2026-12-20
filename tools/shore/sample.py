"""Seed an unclaimed, local-only simulation through the normal reviewed data path.

The one-time random initial password is never displayed or retained. A local
operator with access to the private demo directory sets their own password.
"""

from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time


def traffic(request, now):
    """Publish simulated tracks only to an explicitly checked private demo API."""
    source = Path("build/analysis/shore/geography/traffic.json")
    if not source.is_file():
        return
    if request("GET", "/public/tracks")["demo"] is not True:
        raise ValueError("synthetic tracks require a demo")
    points = json.loads(source.read_bytes())
    offset = now - 40 - max(q["utc_s"] for q in points)
    registered = {v["vessel_id"] for v in request("GET", "/vessels")["vessels"]}
    for vessel in sorted({q["vessel_id"] for q in points}):
        if vessel not in registered:
            request(
                "POST",
                "/vessels",
                dict(vessel_id=vessel, label=vessel.upper() + " simulated vessel"),
            )
        rows = []
        for q in points:
            if q["vessel_id"] != vessel:
                continue
            rows.append(
                dict(
                    vessel_id=vessel,
                    source_id="wasm-exercise",
                    config_id="SC-01-PV2-960",
                    clock_id="synthetic",
                    epoch=now,
                    seq=len(rows) + 1,
                    utc_s=q["utc_s"] + offset,
                    kind="status",
                    schema="blue.status.v1",
                    payload=dict(
                        datum="WGS84",
                        mode="simulated",
                        **{
                            k: q[k]
                            for k in ["lat_deg", "lon_deg", "speed_mps", "heading_deg"]
                        },
                    ),
                )
            )
        for start in range(0, len(rows), 80):
            batch = rows[start : start + 80]
            result = request(
                "POST",
                "/sim/step",
                dict(vessel_id=vessel, link="Dock", publish_track=True, events=batch),
            )
            if result["inserted"] != len(batch):
                raise RuntimeError("simulator track not acknowledged")


def seed(bundle, data, cartridge):
    """Create a new synthetic station, ingest via the edge, then publish six points."""
    exe = bundle / "blue-shore"
    password = secrets.token_urlsafe(48)
    subprocess.run(
        [
            exe,
            "init",
            "--data",
            data,
            "--admin",
            "owner",
            "--password-stdin",
            "--demo",
            "--demo-utc",
            "1800000000",
        ],
        check=True,
        input=(password + "\n").encode(),
    )
    config = json.loads(cartridge.read_bytes())
    if "review" in config:
        # The lab-only closure pin comes from local generation, never an HTTP upload.
        pin = config["review"]["metadata"]
        digest = pin["sha256"]
        if len(digest) != 64 or bytes.fromhex(digest).hex() != digest:
            raise ValueError("malformed test pin")
        (data / "map-pins" / f"{digest}.json").write_text(
            json.dumps(pin), encoding="utf8"
        )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    service = subprocess.Popen(
        [
            exe,
            "serve",
            "--data",
            data,
            "--web",
            bundle / "web",
            "--demo",
            "--http-local",
            "--listen",
            f"127.0.0.1:{port}",
        ]
    )
    headers = {"Content-Type": "application/json"}

    def request(method, path, body=None):
        connection = HTTPConnection("127.0.0.1", port, timeout=20)
        try:
            connection.request(
                method, "/api/v1" + path, json.dumps(body) if body else None, headers
            )
            response = connection.getresponse()
            if response.status != 200:
                raise RuntimeError(f"demo seed {path} returned {response.status}")
            if cookie := response.getheader("Set-Cookie"):
                headers["Cookie"] = cookie.split(";")[0]
            return json.loads(response.read())
        finally:
            connection.close()

    try:
        for _ in range(100):
            if service.poll() is not None:
                raise RuntimeError("demo initialization interrupted")
            try:
                view = request("GET", "/public/science")
                if view["demo"] is not True or view["events"]:
                    raise RuntimeError("demonstration needs fresh synthetic storage")
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("station startup timeout")
        session = request("POST", "/session", dict(username="owner", password=password))
        headers["X-CSRF-Token"] = session["csrf"]
        records = []
        for i, speed in enumerate([6.4, 7.2, 7.8, 8.4, 7.9, 7.1], 1):
            records.append(
                dict(
                    vessel_id="sc01",
                    source_id="demo",
                    config_id="SC-01-PV2-960",
                    clock_id="synthetic",
                    epoch=1,
                    seq=i,
                    utc_s=session["station_utc"] - (7 - i) * 60,
                    kind="science",
                    schema="blue.science.v1",
                    payload=dict(
                        product_id="synthetic-wind",
                        window_id=f"demo-{i}",
                        sensor_id="W1G",
                        commission_id="simulated",
                        calibration_id="synthetic",
                        sample_valid=True,
                        lat_deg=45.710 + i * 0.00012,
                        lon_deg=-121.473 + i * 0.001,
                        datum="WGS84",
                        measurements=[
                            dict(
                                name="wind_speed",
                                value=speed,
                                unit="m/s",
                                uncertainty=0.5,
                            )
                        ],
                    ),
                )
            )
        result = request(
            "POST", "/sim/step", dict(vessel_id="sc01", link="Dock", events=records)
        )
        if result["inserted"] != len(records):
            raise RuntimeError("demonstration data was not acknowledged")
        for row in request("GET", "/events?source_id=demo")["events"]:
            prefix = "/events/" + str(row["id"])
            request("PUT", prefix + "/credit", dict(credited=True))
            request("PUT", prefix + "/publication", dict(published=True))
        traffic(request, session["station_utc"])
        request("DELETE", "/session")
    finally:
        service.terminate()
        service.wait(timeout=10)


if __name__ == "__main__":
    seed(*map(Path, sys.argv[1:]))
