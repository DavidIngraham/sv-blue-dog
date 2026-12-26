"""Exercise the native station → edge → inhibited VC1 → operator loop.

Use only a new private station on loopback. Pass two local binary paths. No
device is opened. Runtime-generated public keys alone reach the controller.
The ordinary service has no chart or position. A second, test-only host uses
the identical field routes with the reviewed synthetic clock and map. The
browser simulator and its credentials never participate in either exercise.
"""

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

from projects.shore.backend.tests.smoke import (
    CFG,
    SERVER,
    VESSEL,
    WEB,
    Client,
    provision,
    running,
)


@contextmanager
def dry(exe, root, admin, restart=False):
    """Use the same ephemeral disk after power loss, without any private keys."""
    worker = subprocess.Popen(
        [exe],
        cwd=root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )

    def call(op, utc=None, **data):
        if utc is None:
            utc = admin.get("/session")["station_utc"]
        worker.stdin.write(json.dumps(dict(op=op, utc=utc, **data)) + "\n")
        worker.stdin.flush()
        response = json.loads(worker.stdout.readline())
        assert response["outputs"] is False
        return response

    try:
        role = json.loads((root / "station" / "public-keys.json").read_text())
        public = {k: list(bytes.fromhex(v)) for k, v in role.items()}
        assert call("restart" if restart else "provision", public=public)["boot"] == (
            2 if restart else 1
        )
        yield call
    finally:
        worker.stdin.close()
        try:
            assert worker.wait(timeout=10) == 0
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait()
            worker.stdout.close()


def provision_clients(port, password):
    """Make one scoped operator and two non-interchangeable device paths."""
    admin, watch = Client(port), Client(port)
    admin.login("owner", password)
    assert admin.session["demo"] is False
    admin.post("/vessels", dict(vessel_id=VESSEL, label="Inhibited rehearsal"))
    secret = secrets.token_urlsafe(32)
    admin.post(
        "/users",
        dict(
            username="watch",
            password=secret,
            role="operator",
            vessels=[VESSEL],
            enabled=True,
        ),
    )
    watch.login("watch", secret)

    def path(role):
        row = admin.post(
            "/devices", dict(vessel_id=VESSEL, source_id="vc1-dry", scope=role)
        )
        return Client(port, row["token"])

    telemetry, control = path("telemetry"), path("control")
    telemetry.get("/device/tasks", expect=403)
    control.post("/device/events", {"events": []}, expect=403)
    watch.get("/audit", expect=403)
    watch.post("/fleet", {"op": "step", "vessel_id": VESSEL}, expect=404)
    return admin, watch, telemetry, control


def publish_feedback(call, tx, epoch, seq, applied=None):
    """Exercise duplicate delivery and a durable contiguous acknowledgement."""
    batch = call("tx")["result"]
    (e,) = batch["events"]
    p = e["payload"]
    assert (e["epoch"], e["seq"], p["boot_epoch"]) == (epoch, seq, epoch)
    assert e["clock_id"] == "synthetic" and e["config_id"] == CFG
    assert not p["position_valid"] and not p["bench"]["output"]
    assert p["mode"] == "Retrieve" and "Chart" in p["faults"]
    assert p["pose"]["w"] is None and p["pose"]["r"] is None
    if applied is not None:
        assert p["task_id"] == applied and "Stop" in p["faults"]
    if epoch > 1:
        assert "Reset" in p["faults"] and p["bench"]["first_loss"] == [1, 100]
    reply = tx.post("/device/events", batch)
    assert reply["inserted"] == 1 and reply["ack_seq"] == seq
    repeat = tx.post("/device/events", batch)
    assert repeat["duplicates"] == 1 and repeat["ack_seq"] == seq
    call("ack", ack_seq=seq)


def release(watch, control, review_id, name, args=None):
    """Review and confirm in the shared fleet app. Pull the signed envelope."""
    q = dict(op="review", id=review_id, targets=[VESSEL], command=name, args=args or {})
    planned = watch.post("/fleet", q)
    assert planned["results"][0]["state"] == "ready", planned["results"]
    post = dict(op="confirm", id=review_id)
    result = watch.post("/fleet", post)
    assert result == watch.post("/fleet", post)
    decision = result["results"][0]
    assert decision["state"] == "queued"
    tasks = control.get("/device/tasks", extra={"X-Transport": "LoRa"})["tasks"]
    (t,) = [t for t in tasks if t["id"] == decision["task_id"]]
    assert t["signature"] and t["metadata"]["command"] == (
        "mode" if name == "hold" else name
    )
    return t


def deliver(call, t, accepted, owner=True, utc=None):
    """Return an edge disposition only after the no-output controller grant."""
    r = call("command", utc=utc, task=t, owner=owner)["result"]
    assert r["ok"] is accepted
    assert r["disposition"]["state"] == ("applied" if accepted else "rejected")
    if accepted:
        assert r["enqueue_ms"] <= 1000 and r["elapsed_us"] <= 1_000_000
        assert r["epoch"] == t["metadata"]["authority_epoch"]
    return r


def receipt(control, t, r):
    """An identical receipt is retryable without re-executing a task."""
    path = f"/device/tasks/{t['id']}/receipt"
    for _ in range(2):
        q = control.post(path, r["disposition"])
        assert q["state"] == r["disposition"]["state"]


def trial(exe, station, root):
    """Use real HTTP and process restart at the two different durability boundaries."""
    home = root / "station"
    password = provision(station, home, False)
    with running(station, home) as port:
        admin, watch, tx, control = provision_clients(port, password)
        guest = Client(port)
        with dry(exe, root, admin) as call:
            publish_feedback(call, tx, 1, 1)
            denied = watch.post(
                "/fleet",
                dict(
                    op="review", id="sail", targets=[VESSEL], command="survey", args={}
                ),
            )
            assert denied["results"][0]["state"] == "rejected"
            hold = release(watch, control, "first", "hold")
            deliver(call, dict(hold, signature="00" * 64), False)
            deliver(call, hold, False, owner=False)
            first_utc = admin.get("/session")["station_utc"]
            first = deliver(call, hold, True, utc=first_utc)
            receipt(control, hold, first)
            deliver(call, hold, False)
            interrupted = release(watch, control, "interrupt", "abort")
            assert call("tx")["pending"] == 1
            # Power loss before feedback or delivery of the next command.
    with running(station, home, port=port):
        # A fresh boot needs a distinguishable acquisition time. Sequence
        # numbers from two epochs within the same second cannot be compared.
        until = time.monotonic() + 5
        while admin.get("/session")["station_utc"] <= first_utc:
            if time.monotonic() > until:
                raise TimeoutError("station clock did not advance before restart")
            time.sleep(0.05)
        with dry(exe, root, admin, restart=True) as call:
            assert call("tx")["pending"] == 2
            refused = deliver(call, interrupted, False)
            receipt(control, interrupted, refused)
            deliver(call, hold, False)
            publish_feedback(call, tx, 2, 1)
            publish_feedback(call, tx, 1, 2, hold["id"])
            snap = watch.post("/fleet", {"op": "snapshot"})
            assert snap["vessels"][0]["history"][-1]["epoch"] == 2
            assert snap["vessels"][0]["status"]["epoch"] == 2
            assert snap["vessels"][0]["blocked"]["stop"] is None
            abort = release(watch, control, "again", "abort")
            second = deliver(call, abort, True)
            receipt(control, abort, second)
            publish_feedback(call, tx, 2, 2, abort["id"])
            assert call("tx")["pending"] == 0

            # A three-second grant provides a real-clock delayed receipt
            # and a controlled endpoint probe with no host clock changes.
            now = admin.get("/session")["station_utc"]
            short = watch.post(
                "/tasks",
                dict(
                    vessel_id=VESSEL,
                    kind="command",
                    sha256="",
                    expires_utc=now + 3,
                    metadata=dict(
                        config_id=CFG,
                        authority_epoch=2,
                        seq=abort["metadata"]["seq"] + 1,
                        command="mode",
                        args={"mode": "hold"},
                    ),
                ),
            )
            (task,) = control.get("/device/tasks")["tasks"]
            assert task["id"] == short["id"]
            short_result = deliver(call, task, True)
            receipt(control, task, short_result)
            publish_feedback(call, tx, 2, 3, task["id"])
            timeout = time.monotonic() + 15.0
            while admin.get("/session")["station_utc"] <= task["expires_utc"]:
                if time.monotonic() > timeout:
                    raise TimeoutError("native clock did not cross grant expiry")
                time.sleep(0.15)
            deliver(call, task, False)
            receipt(control, task, short_result)
            assert call("tx")["pending"] == 0

        rows = watch.get("/events")["events"]
        assert len(rows) == 5
        assert not guest.get("/public/tracks")["tracks"]
        assert not guest.get("/public/science")["events"]
        assert not control.get("/device/tasks")["tasks"]
        audit = admin.get("/audit")["entries"]
        dispatch = [
            json.loads(e["target"])
            for e in audit
            if e["action"] == "fleet_dispatch" and e["actor"] == "watch"
        ]
        assert [e["task"] for e in dispatch] == [
            hold["id"],
            interrupted["id"],
            abort["id"],
        ]
        outcomes = [
            (int(e["target"]), e["action"])
            for e in audit
            if e["action"].startswith("receipt_")
        ]
        assert outcomes == [
            (hold["id"], "receipt_applied"),
            (interrupted["id"], "receipt_rejected"),
            (abort["id"], "receipt_applied"),
            (task["id"], "receipt_applied"),
        ]
        return dict(
            private_events=len(rows),
            replayed_feedback=len(rows),
            reviewed=len(dispatch),
            receipts=[s for _, s in outcomes],
            grant_to_queue_us=[r["elapsed_us"] for r in [first, second, short_result]],
            outputs=False,
            visible_tracks=0,
            clock="station UTC; synthetic VC1 scheduling and missing sensors",
        )


def reviewed_chart(root, watch, admin, control):
    """Upload known BD02, require independent approval and fetch at dock."""
    chart = (
        Path(__file__).resolve().parents[2] / "evidence/course/hood-lyle/columbia.bd02"
    )
    contents = chart.read_bytes()
    artifact = watch.post("/artifacts?kind=map", contents)
    draft = watch.grant("map", artifact["metadata"], artifact["sha256"])
    approve = f"/tasks/{draft['id']}/approve"
    watch.post(approve, {}, expect=403)
    assert not control.get("/device/tasks")["tasks"]
    admin.post(approve, {})
    assert not control.get("/device/tasks", extra={"X-Transport": "LoRa"})["tasks"]
    (manifest,) = control.get("/device/tasks")["tasks"]
    path = f"/device/tasks/{manifest['id']}/content?offset="
    control.get(path + "0", extra={"X-Transport": "LoRa"}, expect=403)
    dest = root / "delivered.bd02"
    with dest.open("xb") as sink:
        for pos in range(0, len(contents), 16384):
            part = control.get(path + str(pos), extra={"X-Transport": "Dock"})
            assert part == contents[pos : pos + 16384]
            sink.write(part)
    assert hashlib.sha256(dest.read_bytes()).hexdigest() == manifest["sha256"]
    return manifest


def chart_host():
    """Resolve the Cargo test executable with the synthetic chart clock.

    Build only the server unit-test target. Cargo supplies the exact executable
    for this checkout, so a stale binary cannot be selected by filename glob.
    """
    built = subprocess.run(
        [
            "cargo",
            "test",
            "--locked",
            "--manifest-path",
            SERVER / "Cargo.toml",
            "--bin",
            "blue-shore",
            "--no-run",
            "--message-format=json",
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    (path,) = (
        Path(record["executable"])
        for record in map(json.loads, built.stdout.splitlines())
        if record["reason"] == "compiler-artifact"
        and record["target"]["name"] == "blue-shore"
        and record["profile"]["test"]
        and record.get("executable")
    )
    return path.resolve(strict=True)


@contextmanager
def chart_service(host, home):
    """Serve a fresh loopback fixture on the BD02 time base, then destroy the process."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with subprocess.Popen(
        [host, "--exact", "chart_station", "--ignored", "--nocapture"],
        stdin=subprocess.PIPE,
        stdout=sys.stderr,
        text=True,
    ) as process:
        try:
            process.stdin.write(
                json.dumps(dict(home=str(home), port=port, web=str(WEB))) + "\n"
            )
            process.stdin.close()
            for _ in range(200):
                if process.poll() is not None:
                    raise RuntimeError(
                        "inhibited chart test host exited during startup"
                    )
                try:
                    status = Client(port).get("/public/tracks")
                    assert not status["demo"] and not status["tracks"]
                    break
                except OSError:
                    time.sleep(0.05)
            else:
                raise TimeoutError("inhibited chart test host did not start")
            yield port
        finally:
            if process.poll() is None:
                process.kill()


def exercise_chart(exe, station, root, host):
    """Use the real operator review, signed objective and stop on a test clock."""
    home = root / "station"
    password = provision(station, home, False)
    with chart_service(host, home) as port:
        admin, watch, tx, control = provision_clients(port, password)
        sensor = admin.post(
            "/devices", dict(vessel_id=VESSEL, source_id="vc1-check", scope="telemetry")
        )
        preflight = Client(port, sensor["token"])
        manifest = reviewed_chart(root, watch, admin, control)
        public = json.loads((home / "public-keys.json").read_text())
        # Five real seconds allow the synthetic 5.1 s PS1 load history to
        # start within the signed chart period. No wall-clock overrides.
        valid = manifest["metadata"]["valid_from"]
        until = time.monotonic() + 10
        while admin.get("/session")["station_utc"] < valid + 5:
            assert time.monotonic() < until
            time.sleep(0.1)
        with subprocess.Popen(
            [exe, "--chart-trial"],
            cwd=root,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as proc:

            def exchange(**q):
                now = admin.get("/session")["station_utc"]
                assert valid <= now < manifest["metadata"]["valid_to"]
                proc.stdin.write(json.dumps(dict(utc=now, **q)) + "\n")
                proc.stdin.flush()
                return json.loads(proc.stdout.readline())

            first = exchange(
                map=manifest,
                public={k: list(bytes.fromhex(v)) for k, v in public.items()},
            )
            receipt(control, manifest, {"disposition": first["map"]})
            fix = preflight.post("/device/events", {"events": first["events"]})
            move = release(watch, control, "point", "objective", first["goal"])
            assert len(bytes.fromhex(move["metadata"]["status_binding_sha256"])) == 32
            proposed = exchange(task=move, ack_seq=fix["ack_seq"])
            assert proposed["receipt"]["state"] == "applied"
            assert proposed["map_digest"] == manifest["sha256"]
            assert proposed["output"] is False
            assert proposed["planned_target_east_m"] == 40 and proposed["route_m"] >= 40
            (e,) = proposed["events"]
            assert e["payload"]["task_id"] == move["id"]
            assert e["payload"]["mode"] == "Sail" and not e["payload"]["faults"]
            receipt(control, move, {"disposition": proposed["receipt"]})
            delivered = tx.post("/device/events", {"events": [e]})
            hold = release(watch, control, "enough", "hold")
            halted = exchange(task=hold, ack_seq=delivered["ack_seq"])
            assert (
                halted["output"] is False and halted["previous_task_replayed"] is False
            )
            (e,) = halted["events"]
            assert e["payload"]["task_id"] == hold["id"]
            assert (
                e["payload"]["mode"] == "Retrieve" and "Stop" in e["payload"]["faults"]
            )
            receipt(control, hold, {"disposition": halted["receipt"]})
            delivered = tx.post("/device/events", {"events": [e]})
            assert exchange(ack_seq=delivered["ack_seq"]) == {
                "ok": True,
                "outputs": False,
            }
            assert proc.wait(timeout=5) == 0
        retry = watch.post(
            "/fleet",
            dict(
                op="review",
                id="blocked",
                command="objective",
                targets=[VESSEL],
                args=first["goal"],
            ),
        )
        assert retry["results"][0]["state"] == "rejected"
        assert not control.get("/device/tasks")["tasks"]
        assert len(watch.get("/events")["events"]) == 3
        guest = Client(port)
        tracks = guest.get("/public/tracks")
        assert tracks["demo"] is False and len(tracks["tracks"]) == 1
        assert all(
            name not in json.dumps(tracks)
            for name in ("task_id", "bench", "proposal", "pose", "source_id")
        )
        return dict(
            demo=False,
            test_clock=True,
            reviewed_chart=manifest["sha256"],
            goal=first["goal"],
            command_to_queue_us=proposed["elapsed_us"],
            stop_to_queue_us=halted["elapsed_us"],
            proposed_rad=proposed["proposal_rad"],
            route_m=proposed["route_m"],
            output=False,
            trial="one inhibited proposal, signed stop, no voyage",
        )


def main():
    """Print only non-secret counts, outcomes and executable provenance."""
    if not __debug__:
        raise RuntimeError("Assertions required")
    station, exe = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="inhibited-vc1-") as folder:
        data = trial(exe, station, Path(folder))
    host = chart_host()
    with tempfile.TemporaryDirectory(prefix="inhibited-chart-") as folder:
        data["synthetic"] = exercise_chart(exe, station, Path(folder), host)
    for name, path in (("station", station), ("inhibited", exe), ("chart_host", host)):
        data[name + "_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
