"""Exercise the real loopback API against throwaway stations, never operator state.

Run with the path to a built blue-shore binary or after a debug build. Uses
only the standard library and ephemeral credentials never printed to stdout.
"""

from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

SERVER = Path(__file__).resolve().parents[1]
WEB = SERVER.parent / "web"
ROOT = SERVER.parents[2]
CFG = "SC-01-PV2-960"
VESSEL = "sc01"
BASE = "/api/v1"


def binary():
    """Locate a local debug build without fetching any dependencies."""
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve(strict=True)
    metadata = json.loads(
        subprocess.check_output(
            ["cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"],
            cwd=SERVER,
        )
    )
    return Path(metadata["target_directory"]) / "debug" / "blue-shore"


class Client:
    """One unauthenticated, cookie or device session on a loopback-only station."""

    def __init__(self, port, token=None):
        self.port = port
        self.headers = {} if token is None else {"Authorization": f"Bearer {token}"}
        self.session = {}

    def send(self, method, path, body=None, expect=200, extra=None):
        """Assert the response class without echoing records or credentials."""
        headers = {**self.headers, **(extra or {})}
        if isinstance(body, bytes):
            headers["Content-Type"] = "application/octet-stream"
        elif body is not None:
            body = json.dumps(body)
            headers["Content-Type"] = "application/json"
        conn = HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            target = path[1:] if path.startswith("@") else BASE + path
            conn.request(method, target, body, headers)
            response = conn.getresponse()
            data = response.read()
            assert response.status == expect, (method, path, response.status, expect)
            if response.getheader("Set-Cookie"):
                cookie = response.getheader("Set-Cookie")
                assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
                self.headers["Cookie"] = cookie.split(";")[0]
            if "application/json" in response.getheader("Content-Type", ""):
                return json.loads(data)
            return data
        finally:
            conn.close()

    def login(self, name, password):
        """Retain a session cookie and CSRF token in this client only."""
        self.session = self.send(
            "POST", "/session", dict(username=name, password=password)
        )
        self.headers["X-CSRF-Token"] = self.session["csrf"]

    def get(self, *a, **kw):
        """Fetch a JSON or binary page and check its expected status."""
        return self.send("GET", *a, **kw)

    def post(self, *a, **kw):
        """Submit a mutation and check the resulting HTTP status."""
        return self.send("POST", *a, **kw)

    def grant(self, kind, meta, digest="", approve=False, expect=200):
        """Use the station clock for authorized signing, including the synthetic BD02 epoch."""
        now = self.get("/session")["station_utc"]
        expires = now + (25 if kind in ("activate", "command") else 3600)
        task = self.post(
            "/tasks",
            dict(
                vessel_id=VESSEL,
                kind=kind,
                sha256=digest,
                expires_utc=expires,
                metadata={**meta, "config_id": CFG},
            ),
            expect=expect,
        )
        if approve:
            task = self.post(f"/tasks/{task['id']}/approve", {})
        return task

    def step(self, link="Dock", **kw):
        """Execute one simulated dual-path exchange on the separate vessel journal."""
        return self.post(
            "/sim/step",
            dict(vessel_id=VESSEL, config_id=CFG, link=link, **kw),
        )


@contextmanager
def running(exe, home, demo=False, port=None):
    """Start an isolated service and kill it ungracefully to test journal recovery."""
    if port is None:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
    args = [
        exe,
        "serve",
        "--data",
        home,
        "--listen",
        f"127.0.0.1:{port}",
        "--web",
        WEB,
        "--http-local",
    ]
    if demo:
        args.append("--demo")
    process = subprocess.Popen(args)
    try:
        for _ in range(200):
            if process.poll() is not None:
                raise RuntimeError("station exited during startup")
            try:
                Client(port).get("/public/science")
                break
            except OSError:
                time.sleep(0.05)
        else:
            raise RuntimeError("station startup timeout")
        yield port
    finally:
        process.kill()
        process.wait(timeout=10)


def provision(exe, home, demo):
    """Initialize an empty local store with an unpredictable test-only administrator."""
    password = secrets.token_urlsafe(32)
    command = [exe, "init", "--data", home, "--admin", "owner", "--password-stdin"]
    if demo:
        command.extend(["--demo", "--demo-utc", "1800000000"])
    subprocess.run(command, input=(password + "\n").encode(), check=True)
    return password


def event(seq):
    """Example future science record, including private calibration and nested fields."""
    return dict(
        vessel_id=VESSEL,
        source_id="vc1",
        config_id=CFG,
        clock_id="gnss",
        epoch=8,
        seq=seq,
        utc_s=1800000000 + seq,
        kind="science",
        schema="future.sample.v7",
        payload=dict(
            product_id="wind",
            window_id="W1",
            sensor_id="W1G",
            calibration_id="report-1",
            commission_id="private-id",
            sample_valid=True,
            datum="WGS84",
            lat_deg=45.7,
            lon_deg=-121.5,
            internal={"token": "private-board"},
            measurements=[
                dict(
                    name="wind",
                    value=8.3,
                    uncertainty=0.4,
                    unit="m/s",
                    comment="private-field",
                )
            ],
        ),
    )


def production(exe, home):
    """Check publication, atomic ingress, role and device isolation, expiry and restart."""
    password = provision(exe, home, False)
    with running(exe, home) as port:
        guest, admin, op = Client(port), Client(port), Client(port)
        assert guest.get("@/")
        assert guest.get("@/ops/")
        for path in (
            "@/sim/",
            "@/sim/engine.js",
            "@/sim/cartridge.json",
            "@/ops/simulator.js",
            "@/tests/readme.html",
            "@/cartridge.py",
            "@/server/src/main.rs",
        ):
            guest.get(path, expect=404)
        for path in (
            "/session",
            "/users",
            "/tasks",
            "/events",
            "/devices",
            "/audit",
            "/device/tasks",
            "/vessels",
        ):
            guest.get(path, expect=401)
        guest.post("/sim/step", {}, expect=404)
        guest.post("/sim/events", {}, expect=404)
        guest.post("/sim/receipt/1", {}, expect=404)
        guest.post(
            "/session",
            {"username": "owner", "password": secrets.token_urlsafe()},
            expect=401,
        )
        guest.post(
            "/session", {}, extra={"Origin": "https://wrong.example"}, expect=403
        )
        guest.get("/", extra={"Host": "invalid.invalid"}, expect=403)
        admin.login("owner", password)
        assert admin.get("/public/science") == {"events": [], "next": 0, "demo": False}
        assert not guest.get("/public/tracks")["tracks"]
        local = subprocess.run(
            [
                exe,
                "password",
                "--admin",
                "owner",
                "--data",
                home,
                "--demo-short-password",
                "--password-stdin",
            ],
            input=secrets.token_hex(3).encode(),
            capture_output=True,
            timeout=8,
        )
        assert local.returncode != 0
        assert admin.session["role"] == "admin" and not admin.session["demo"]
        admin.post("/vessels", {}, extra={"X-CSRF-Token": "invalid"}, expect=403)
        for vessel in (VESSEL, "other"):
            admin.post("/vessels", {"vessel_id": vessel, "label": vessel})
        update = dict(role="operator", vessels=[VESSEL], enabled=True)
        admin.send("PUT", "/users/owner", update, expect=409)
        op_password = secrets.token_urlsafe(32)
        admin.post("/users", dict(username="watch", password=op_password, **update))
        op.login("watch", op_password)
        assert [v["vessel_id"] for v in op.get("/vessels")["vessels"]] == [VESSEL]
        for path in (
            "/users",
            "/audit",
            "/devices",
            "/events?vessel_id=other",
            "/tasks?vessel_id=other",
        ):
            op.get(path, expect=403)
        op.post(
            "/tasks",
            dict(
                vessel_id="other", kind="command", expires_utc=1, metadata={}, sha256=""
            ),
            expect=403,
        )

        def credential(scope, vessel=VESSEL):
            record = admin.post(
                "/devices", dict(vessel_id=vessel, source_id="vc1", scope=scope)
            )
            return Client(port, record["token"]), record["id"]

        tx, device_id = credential("telemetry")
        control, _ = credential("control")
        other, _ = credential("control", "other")
        assert all("token" not in v for v in admin.get("/devices")["devices"])
        tx.get("/device/tasks", expect=403)
        tx.get("/events", expect=401)
        control.post("/device/events", dict(events=[event(1)]), expect=403)
        admin.post("/device/events", dict(events=[event(1)]), expect=401)

        def submit(*events, code=200):
            return tx.post("/device/events", dict(events=events), expect=code)

        submit(dict(event(1), vessel_id="other"), code=403)
        submit(dict(event(1), source_id="other"), code=403)
        submit(event(0), code=400)
        submit(
            dict(
                event(1),
                kind="status",
                schema="blue.status.v1",
                payload={"pose": {"v": 1, "h": 0, "truth": True}},
            ),
            code=400,
        )
        assert submit(event(2))["ack_seq"] == 0
        assert submit(event(2))["duplicates"] == 1
        submit(event(1), dict(event(2), payload={}), code=409)
        assert len(op.get("/events")["events"]) == 1
        assert submit(event(1))["ack_seq"] == 2
        assert submit(dict(event(1), epoch=9))["ack_seq"] == 1
        rows = op.get("/events?limit=2&schema=future.sample.v7")
        a, b = rows["events"]
        assert a["payload"] == event(2)["payload"] and b["seq"] == 1
        assert len(op.get(f"/events?after={rows['next']}")["events"]) == 1
        assert len(op.get("/events?format=ndjson").splitlines()) == 3
        credit = f"/events/{a['id']}/credit"
        pub = f"/events/{a['id']}/publication"
        op.send("PUT", credit, {"credited": True}, expect=403)
        admin.send("PUT", pub, {"published": True}, expect=409)
        admin.send("PUT", credit, {"credited": True})
        admin.send("PUT", f"/events/{b['id']}/credit", {"credited": True}, expect=409)
        assert len(guest.get("/public/science")["events"]) == 1
        admin.send("PUT", pub, {"published": False})
        admin.send("PUT", credit, {"credited": True})
        assert not guest.get("/public/science")["events"]
        admin.send("PUT", pub, {"published": True})
        public = guest.get("/public/science")
        assert len(public["events"]) == 1 and "private" not in json.dumps(public)
        assert "source_id" not in public["events"][0]
        admin.send("PUT", credit, {"credited": False})
        assert not guest.get("/public/science")["events"]
        stop = dict(authority_epoch=1, seq=1, command="abort", args={})
        op.grant("command", stop, expect=409)  # no control identity yet
        submit(
            dict(
                event(3),
                kind="status",
                schema="blue.status.v1",
                utc_s=admin.get("/session")["station_utc"],
                payload={"boot_epoch": 1},
            )
        )
        op.grant("command", dict(stop, seq=2), expect=409)
        op.grant("command", dict(stop, authority_epoch=2), expect=409)
        op.grant(
            "command", dict(stop, command="mode", args={"mode": "return"}), expect=409
        )
        command = op.grant(
            "command", dict(authority_epoch=1, seq=1, command="abort", args={})
        )
        assert command["state"] == "queued"
        op.grant("command", stop, expect=409)
        task_id = command["id"]
        assert not other.get("/device/tasks")["tasks"]
        assert control.get("/device/tasks")["tasks"][0]["signature"]
        path = f"/device/tasks/{task_id}/receipt"
        ack = dict(state="applied", detail="hold", next_byte=0)
        other.post(path, ack, expect=403)
        control.post(path, ack)
        control.post(path, ack)
        control.post(path, dict(ack, state="received"), expect=409)
        assert not control.get("/device/tasks")["tasks"]
        assert op.get("/tasks")["tasks"][0]["state"] == "applied"
        test_map(control, other, op, admin)
        admin.send("DELETE", f"/devices/{device_id}")
        submit(event(3), code=401)
        admin.send("PUT", "/users/watch", dict(update, enabled=False))
        op.get("/session", expect=401)
        op.post("/session", dict(username="watch", password=op_password), expect=401)
        audit = admin.get("/audit")
        assert len(audit["entries"]) > 10 and password not in json.dumps(audit)
    with running(exe, home, port=port):
        assert len(admin.get("/events")["events"]) == 4
        assert admin.get("/tasks")["tasks"][0]["state"] == "applied"
        assert not guest.get("/public/science")["events"]
        admin.send("DELETE", "/session")
        admin.get("/session", expect=401)
        admin.login("owner", password)
        with sqlite3.connect(home / "station.sqlite3") as db:
            db.execute("UPDATE sessions SET expires=0")
        admin.get("/session", expect=401)
        admin.login("owner", password)
        replacement = secrets.token_urlsafe(32)
        subprocess.run(
            [exe, "password", "--data", home, "--admin", "owner", "--password-stdin"],
            input=(replacement + "\n").encode(),
            check=True,
        )
        admin.get("/session", expect=401)
        admin.post("/session", dict(username="owner", password=password), expect=401)
        admin.login("owner", replacement)
        with sqlite3.connect(home / "station.sqlite3") as db:
            # Model a damaged historical file in this disposable fixture.
            # Normal SQLite writes already reject this offset. The running
            # station uses an independent connection with all checks intact.
            try:
                db.execute("UPDATE station SET utc_offset=1")
            except sqlite3.IntegrityError:
                pass
            else:
                raise AssertionError("field schema accepted a virtual clock")
            db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute("UPDATE station SET utc_offset=1")
        admin.get("/session", expect=500)
    bad_clock = subprocess.run(
        [exe, "serve", "--data", home, "--http-local"], capture_output=True, timeout=8
    )
    assert bad_clock.returncode != 0
    with sqlite3.connect(home / "station.sqlite3") as db:
        db.execute("UPDATE station SET utc_offset=0")
    status = subprocess.run(
        [exe, "serve", "--data", home, "--demo", "--http-local"],
        capture_output=True,
        timeout=8,
    )
    assert status.returncode != 0
    print(
        "PASS persistent station, public projection, credentials, review, replay, RBAC, restart"
    )


def test_map(control, other, op, admin):
    """Only reviewed packages may cross a full-capacity vessel-scoped channel."""
    file = (ROOT / "evidence/course/hood-lyle/columbia.bd02").read_bytes()
    op.post("/artifacts?kind=map", file[:-1], expect=400)
    a = op.post("/artifacts?kind=map", file)
    assert a["sha256"] == sha256(file).hexdigest()
    op.grant("map", dict(a["metadata"], revision=13), a["sha256"], expect=409)
    draft = op.grant("map", a["metadata"], a["sha256"])
    n = draft["id"]
    path = f"/tasks/{n}/approve"
    op.post(path, {}, expect=403)
    assert not control.get("/device/tasks")["tasks"]
    admin.post(path, {})
    assert not control.get("/device/tasks", extra={"X-Transport": "LoRa"})["tasks"]
    read = f"/device/tasks/{n}/content?offset="
    for method in ("LoRa", ""):
        control.get(read + "0", extra={"X-Transport": method}, expect=403)
    dock = {"X-Transport": "Dock"}
    other.get(read + "0", extra=dock, expect=403)
    control.get(read + "3", extra=dock, expect=400)
    assert control.get(read + "0", extra=dock) == file[:16384]
    assert (
        control.get(read + "16384", extra={"X-Transport": "LTE"}) == file[16384:32768]
    )
    receipt = f"/device/tasks/{n}/receipt"
    ack = dict(state="received", next_byte=16384, detail="durable")
    control.post(receipt, ack)
    control.post(receipt, dict(ack, next_byte=0), expect=409)


def exercise_live(admin):
    """Require a scoped review, fresh local admission and controller preview."""

    def submit(n):
        target = dict(lat_deg=45.715, lon_deg=-121.49)
        name = f"point-{n}"
        review = admin.post(
            "/fleet",
            dict(
                op="review", id=name, targets=[VESSEL], command="objective", args=target
            ),
        )
        assert review["results"][0]["state"] == "ready", review
        item = admin.post("/fleet", dict(op="confirm", id=name))["results"][0]
        return next(
            t for t in admin.get("/tasks")["tasks"] if t["id"] == item["task_id"]
        )

    def tick(link="Dock", **kwargs):
        return admin.step(link, radio=True, **kwargs)

    fallback = dict(cat_m=False, gateway=True, recovering=False, disrupted=False)
    restoring = dict(fallback, cat_m=True, recovering=True)
    restored = dict(restoring, recovering=False)
    for health in [fallback, restoring, dict(restored, disrupted=True)]:
        admin.post(
            "/sim/step",
            dict(vessel_id=VESSEL, link="LTE", automatic=health),
            expect=400,
        )
    task = submit(2)
    offline = tick("Offline", automatic=dict(fallback, gateway=False))
    assert offline["preview"] is None and not offline["receipts"]
    first = tick("LoRa", automatic=fallback)
    assert first["preview"]["id"] == task["id"] and not first["receipts"]
    assert 0 < first["radio"]["sent_bytes"] <= 1536 and first["radio"]["airtime_ms"] > 0
    assert admin.get("/tasks?kind=command")["tasks"][-1]["state"] == "queued"
    rejected = tick(
        preview=dict(
            id=task["id"],
            challenge=first["preview"]["challenge"],
            ready=False,
            reason="outside reviewed chart",
        )
    )
    assert rejected["receipts"][0]["state"] == "rejected"
    assert rejected["receipts"][0]["detail"] == "outside reviewed chart"
    second = submit(3)
    prepared = tick("LTE", automatic=restored)
    assert prepared["preview"]["id"] == second["id"]
    wrong = dict(id=second["id"], challenge=first["preview"]["challenge"], ready=True)
    again = tick(preview=wrong)
    assert not again["receipts"] and again["preview"] == prepared["preview"]
    approval = dict(
        id=second["id"], challenge=prepared["preview"]["challenge"], ready=True
    )
    no_link = tick(
        "Offline", automatic=dict(restored, disrupted=True), preview=approval
    )
    assert not no_link["receipts"]
    accepted = tick("LTE", automatic=restored, preview=approval)
    assert accepted["receipts"][0]["state"] == "applied"
    assert accepted["status"]["mode"] == "objective"
    assert accepted["status"]["last_command"]["args"] == second["metadata"]["args"]
    assert accepted["status"]["motion_permitted"] is False
    retry = admin.step("LoRa", automatic=restoring, preview=approval)
    assert (
        not retry["receipts"]
        and retry["status"]["last_command"] == accepted["status"]["last_command"]
    )


def demo(exe, home):
    """Prove offline queue, authentic LoRa and dock handling, and OTA rollback."""
    password = provision(exe, home, True)
    # Roll this disposable fixture back to the schema before device receipts.
    # Opening it must preserve the operator and install the outbox atomically.
    with sqlite3.connect(home / "station.sqlite3") as db:
        db.executescript("DROP TABLE demo_outbox; PRAGMA user_version=4;")
    with running(exe, home, True) as port:
        with sqlite3.connect(home / "station.sqlite3") as db:
            assert db.execute("PRAGMA user_version").fetchone() == (5,)
            assert db.execute("SELECT count(*) FROM demo_outbox").fetchone() == (0,)
        admin = Client(port)
        admin.login("owner", password)
        assert (
            admin.session["demo"]
            and 1800000000 <= admin.session["station_utc"] < 1800000300
        )
        assert admin.get("@/sim/engine.js")
        assert admin.get("@/ops/simulator.js")
        admin.post("/sim/events", dict(events=[event(1)]), expect=404)
        admin.post("/sim/receipt/1", dict(state="applied"), expect=404)
        admin.post(
            "/sim/step", dict(vessel_id=VESSEL, link="Dock", bench=True), expect=400
        )
        admin.post(
            "/sim/step",
            dict(vessel_id=VESSEL, link="Dock", require_preview=False),
            expect=400,
        )
        admin.post(
            "/devices",
            dict(vessel_id=VESSEL, scope="control", source_id="vc1"),
            expect=404,
        )
        admin.get("/device/tasks", expect=404)
        admin.post("/device/events", dict(events=[event(1)]), expect=404)
        admin.post("/device/tasks/1/receipt", dict(state="applied"), expect=404)
        fallback = dict(cat_m=False, gateway=True, recovering=False, disrupted=False)
        offline = admin.step(
            "Offline", automatic=dict(fallback, gateway=False), events=[event(1)]
        )
        assert offline["status"]["queued"] == 1 and not admin.get("/events")["events"]
        assert admin.step("LoRa", automatic=fallback)["inserted"] == 1
        assert admin.step("LTE")["status"]["queued"] == 0
        status = dict(
            event(2),
            utc_s=admin.get("/session")["station_utc"],
            kind="status",
            schema="blue.status.v1",
            payload=dict(
                datum="WGS84",
                lat_deg=45.7,
                lon_deg=-121.4,
                heading_deg=18.0,
                heel_deg=-3.2,
                position_valid=True,
                pose=dict(
                    v=1, ms=10000, nav=9950, hms=9950, h=-48, p=42, w=-230, r=18, l=None
                ),
                speed_mps=1.2,
                faults=["private"],
                battery=20,
            ),
        )
        assert admin.step("Offline", events=[status])["status"]["queued"] == 1
        assert not admin.get("/events?kind=status")["events"]
        assert admin.step("LoRa", radio=True)["inserted"] == 1
        received = admin.get("/events?kind=status")["events"][0]
        assert received["payload"]["pose"] == status["payload"]["pose"]
        assert not admin.step("LTE", events=[status])["inserted"]
        guest = Client(port)
        assert len(guest.get("/public/tracks")["tracks"]) == 1
        pos = admin.get("/events?kind=status")["events"][0]["id"]
        path = f"/events/{pos}/track"
        guest.send("PUT", path, {"published": True}, expect=401)
        admin.send("PUT", path, {"published": True})
        published = guest.get("/public/tracks")["tracks"]
        assert len(published) == 1 and set(published[0]) == {
            "id",
            "utc_s",
            "vessel_id",
            "lat_deg",
            "lon_deg",
            "heading_deg",
            "speed_mps",
        }
        admin.send("PUT", path, {"published": False})
        admin.step("Dock", events=[status])
        assert not guest.get("/public/tracks")["tracks"]
        assert [e["record"] for e in guest.get("/public/changes")["changes"]] == [
            None,
            None,
        ]
        admin.step("Dock", events=[dict(status, seq=3)], publish_track=True)
        public = guest.get("/public/tracks")["tracks"]
        assert (
            len(public) == 1
            and public[0]["id"] != pos
            and not guest.get("/public/science")["events"]
        )
        for route in (
            "@/geography/traffic.json",
            "@/cesium/../station.sqlite3",
            "@/brand/print/private.pdf",
        ):
            guest.get(route, expect=404)
        a = admin.post(
            "/artifacts?kind=map",
            (ROOT / "evidence/course/hood-lyle/columbia.bd02").read_bytes(),
        )
        admin.grant("map", a["metadata"], a["sha256"], approve=True)
        assert admin.step("LoRa", automatic=fallback)["deferred"]
        progress = admin.step("Dock")["receipts"][0]["next_byte"]
        assert 0 < progress < 262144
        # Onboard status is the source of both station authority and local checks.
        ready = dict(
            status,
            seq=4,
            utc_s=admin.get("/session")["station_utc"],
            payload=dict(
                status["payload"],
                faults=[],
                boot_epoch=1,
                chart_revision=1,
                low_energy=False,
                trial_ended=False,
                emergency=False,
                recovery=False,
            ),
        )
        assert admin.step("LTE", events=[ready])["inserted"] == 1
        admin.grant(
            "command",
            dict(authority_epoch=1, seq=1, command="mode", args={"mode": "hold"}),
        )
        initial = admin.step("LoRa")
        if not initial["receipts"]:
            time.sleep(5)
            initial = admin.step("LoRa")
        assert initial["status"]["last_command"]["args"]["mode"] == "hold"
        for _ in range(14):
            res = admin.step("Dock")
            if res["status"]["map"]:
                break
            time.sleep(1)
        active = res["status"]["map"]
        assert active["eligible"] and active["sha256"] == a["sha256"]
        meta = dict(
            base_sha256=a["sha256"],
            reach_id=active["reach_id"],
            datum=active["datum"],
            agency="USGS",
            station="test-reach",
            utc_s=admin.get("/session")["station_utc"],
            level_mm=100,
            conversion_mm=-10,
            uncertainty_mm=50,
        )
        admin.grant("level", meta, approve=True)
        assert admin.step("LoRa")["status"]["level"]["metadata"]["level_mm"] == 100
        time.sleep(5)
        exercise_live(admin)
        a = admin.post("/artifacts?kind=ota", secrets.token_bytes(36000))
        factory = sha256(b"SC-01 simulation factory image v1").hexdigest()
        metadata = dict(
            bytes=a["bytes"],
            hardware="VC1-U575",
            serial=VESSEL,
            model="VC1",
            baseline_sha256=factory,
            recovery_sha256=factory,
            release="test",
            campaign="bench-1",
            dependency_sha256=sha256(b"dependency").hexdigest(),
            slot=1,
            version=2,
        )
        task = admin.grant("ota", metadata, a["sha256"], approve=True)
        assert admin.step("LoRa")["deferred"]
        stage = admin.step("Dock")
        assert stage["receipts"][0]["state"] == "staged"
        assert stage["status"]["running"]["version"] == 1
        # A freshly booted vessel reports idle Hold by default, without a
        # signed Hold in this boot. It cannot interrupt service for an update.
        idle = admin.step("Dock", restart=True)["status"]
        assert idle["boot_epoch"] == 2 and idle["mode"] == "hold"
        assert idle["last_command"] is None
        rebooted = dict(
            ready,
            seq=5,
            utc_s=admin.get("/session")["station_utc"],
            payload=dict(ready["payload"], boot_epoch=2),
        )
        assert admin.step("Dock", events=[rebooted])["inserted"] == 1
        activation = dict(
            authority_epoch=2,
            seq=1,
            serial=VESSEL,
            campaign="bench-1",
            target_id=task["id"],
        )
        first = admin.grant("activate", activation, a["sha256"], approve=True)
        admin.post(
            f"/sim/receipt/{first['id']}",
            dict(state="applied", detail="spoof", next_byte=0),
            expect=404,
        )
        assert admin.step("Dock")["receipts"][0]["state"] == "rejected"
        # A separate signed Hold secures the simulated vessel. Even a new
        # signed activation after that cannot interrupt away from Dock.
        admin.grant(
            "command",
            dict(authority_epoch=2, seq=4, command="mode", args={"mode": "hold"}),
        )
        assert admin.step("Dock")["status"]["last_command"]["args"]["mode"] == "hold"
        admin.grant("activate", dict(activation, seq=2), a["sha256"], approve=True)
        assert admin.step("LTE")["receipts"][0]["state"] == "rejected"
        admin.grant("activate", dict(activation, seq=3), a["sha256"], approve=True)
        admin.post(
            "/fleet",
            dict(op="step", vessel_id=VESSEL, link="Dock", condition_reset=True),
            expect=409,
        )
        assert admin.step("Dock")["status"]["trial"]
        admin.post(
            "/fleet",
            dict(op="step", vessel_id=VESSEL, link="Dock", condition_reset=True),
            expect=409,
        )
        failed = admin.step("Dock", healthy=False)
        assert (
            failed["receipts"][0]["state"] == "rollback"
            and failed["status"]["running"]["version"] == 1
        )
        admin.post(
            "/sim/step",
            dict(vessel_id=VESSEL, config_id=CFG, link="Offline", helm_fault=True),
            expect=400,
        )
        fault = event(1000)
        fault.update(
            kind="status",
            schema="blue.status.v1",
            payload=dict(
                boot_epoch=failed["status"]["boot_epoch"],
                helm_fault=True,
                recovery=True,
                faults=["Helm"],
            ),
        )
        assert admin.step("Offline", events=[fault])["status"]["helm_fault"]
    with running(exe, home, True, port):
        assert admin.step("Offline")["status"]["helm_fault"]
    print(
        "PASS demo isolation, store-forward, command priority, map, level, OTA stage and rollback"
    )


if __name__ == "__main__":
    exe = binary()
    with tempfile.TemporaryDirectory(prefix="blue-station-test-") as root:
        production(exe, Path(root) / "station")
        demo(exe, Path(root) / "disposable")
