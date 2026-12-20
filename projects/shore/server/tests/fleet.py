"""Exercise the same operational trace through authenticated HTTP and bare WASM.

Usage: python3 fleet.py <blue-shore binary> <blue_station.wasm>. All credentials,
stations and local checkpoints are short-lived fixtures, isolated from operators.
"""

from contextlib import contextmanager
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

from smoke import CFG, Client, binary, event, provision, running

UTC = 1_800_000_000
ROSTER = [{"id": f"sc{i:02}", "label": f"SC-{i:02}"} for i in range(1, 13)]
SITE = dict(id="site", base=0, name="Collection", kind="site", points=[[-121.5, 45.7]])
GOAL = dict(
    op="review",
    id="group",
    targets=["sc01", "sc02", "sc03", "sc04", "unknown"],
    command="loiter",
    args=dict(lat_deg=45.7, lon_deg=-121.5, radius_m=35, dwell_s=90),
)
GOAL["destinations"] = {
    v: {"lat_deg": 45.7, "lon_deg": -121.5 + i * 0.003}
    for i, v in enumerate(GOAL["targets"])
}
STEP = dict(op="step", link="Dock", config_id=CFG, bench=True)


def status(vessel, seq=1, utc_s=UTC, **extra):
    """A received operational report with private pose and bounded clocks."""
    return dict(
        event(seq),
        vessel_id=vessel,
        kind="status",
        schema="blue.status.v1",
        utc_s=utc_s,
        payload={
            "position_valid": True,
            "datum": "WGS84",
            "lat_deg": 45.7,
            "lon_deg": -121.5,
            "heading_deg": 340,
            "heel_deg": 1.2,
            "boot_epoch": 1,
            "chart_revision": 2,
            "chart_sha256": "c" * 64,
            "chart_datum": 15,
            "reach_id": 84,
            "level_utc": UTC - 1,
            "low_energy": False,
            "emergency": False,
            "recovery": False,
            "trial_ended": False,
            "faults": [],
            "loiter_v1": True,
            "pose": dict(v=1, ms=8100, nav=8100, hms=8050, h=-48, p=0, w=1, r=-34),
            **extra,
        },
    )


@contextmanager
def worker(wasm):
    """Read newline-framed replies from one browser-equivalent worker."""
    with subprocess.Popen(
        ["node", Path(__file__).with_name("station.mjs"), wasm],
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:

        def send(request, now=UTC, success=True):
            print(
                json.dumps({"now": now, "request": request}),
                file=proc.stdin,
                flush=True,
            )
            msg = json.loads(proc.stdout.readline())
            assert msg["ok"] == success, (request["op"], msg.get("error"))
            return msg.get("value")

        try:
            yield send
        finally:
            proc.stdin.close()


def matched(client, wasm):
    """Compare acceptance, retained records, receipts, replay and visibility."""

    clock = UTC

    def both(req, reject=False):
        native = client.post("/fleet", req, expect=409 if reject else 200)
        local = wasm(req, now=clock, success=not reject)
        return [native, local]

    def expect(req, key, value):
        for result in both(req):
            assert result[key] == value, (req["op"], key, result[key], value)

    def snap(at=None):
        rows = both({"op": "snapshot", **({"at": at} if at else {})})
        for row in rows:
            assert len(row["vessels"]) == 12
        a, b = ([v["history"] for v in row["vessels"]] for row in rows)
        assert a == b
        return rows

    start = dict(op="init", session="test-fleet-isolated-session", vessels=ROSTER)
    both(start)
    snap()
    # Whole-record delay, contiguous delivery and identical retry.
    first = status("sc01")
    expect(dict(STEP, vessel_id="sc01", link="Offline", events=[first]), "inserted", 0)
    assert all(not x["vessels"][0]["status"] for x in snap())
    expect(dict(STEP, vessel_id="sc01", link="LoRa"), "ack_seq", 1)
    expect(dict(STEP, vessel_id="sc01", events=[first]), "inserted", 0)
    for e in [
        status("sc02"),
        status("sc03", loiter_v1=False),
        status("sc04", utc_s=UTC - 701),
    ]:
        expect(dict(STEP, vessel_id=e["vessel_id"], events=[e]), "inserted", 1)
    snap()
    for row in both({"op": "public"}):
        assert (
            len(row["tracks"]) == 4
            and "pose" not in str(row)
            and "private" not in str(row)
        )
    # Read-only transport planning must not sign, queue or activate anything.
    proposal = dict(
        op="preflight",
        vessel_id="sc01",
        config_id=CFG,
        link="LoRa",
        kind="map",
        bytes=12,
        revision=3,
    )
    level = dict(
        proposal, kind="level", bytes=1024, observed_utc=UTC, base_sha256="c" * 64
    )
    before = wasm({"op": "export"})
    for q, decision in [
        (proposal, "deferred"),
        (dict(proposal, link="Dock"), "eligible"),
        (dict(proposal, link="LTE", revision=2), "rejected"),
        (dict(proposal, link="Offline"), "deferred"),
        (dict(proposal, config_id="other"), "rejected"),
        (dict(proposal, kind="ota"), "deferred"),
        (dict(proposal, kind="ota", link="LTE", bytes=2**24), "eligible"),
        (dict(proposal, kind="ota", link="Dock", bytes=2**24 + 1), "rejected"),
        (dict(proposal, kind="activate"), "rejected"),
        (dict(proposal, vessel_id="sc04"), "rejected"),
        (level, "eligible"),
        (dict(level, observed_utc=UTC - 1), "rejected"),
        (dict(level, observed_utc=UTC + 300), "rejected"),
        (dict(level, base_sha256="d" * 64), "rejected"),
        (dict(level, bytes=1025), "rejected"),
        (dict(level, reach_id=85), "rejected"),
        (dict(level, datum=14), "rejected"),
    ]:
        hosted, local = both(q)
        assert hosted == local and local["state"] == decision
        assert (
            local["requires_approval"]
            and not local["staged"]
            and not local["motion_permitted"]
        )
    assert before == wasm({"op": "export"}) and not client.get("/tasks")["tasks"]
    expect(dict(op="save", object=SITE), "rev", 1)
    both(dict(op="save", object=SITE), True)
    refs = [{"id": "site", "rev": 1}]
    mission = dict(id="mission", kind="mission", name="Morning", base=0, refs=refs)
    expect(dict(op="save", object=mission), "rev", 1)
    stale = dict(
        GOAL,
        id="pinned",
        targets=["sc01"],
        destinations={},
        refs=[dict(id="mission", rev=1)],
    )
    both(stale)
    expect(dict(op="save", object=dict(SITE, base=1, name="New site")), "rev", 2)
    for row in both(dict(op="confirm", id="pinned")):
        assert row["results"][0]["state"] == "rejected"
    # Replay invalidates the confirmation even if the clock returns live.
    both(dict(GOAL, id="past"))
    snap(UTC - 1)
    both(dict(op="confirm", id="past"), True)
    both(dict(op="summary"), True)
    snap()
    both(dict(op="confirm", id="past"), True)
    for missing in [
        {},
        {v: dict(lat_deg=45.7, lon_deg=-121.5) for v in ["sc01", "sc02"]},
        {
            "sc01": dict(lat_deg=45.7, lon_deg=-121.5),
            "sc02": dict(lat_deg=45.7, lon_deg=-121.4999),
        },
    ]:
        for row in both(
            dict(
                GOAL,
                id="unsafe" + str(len(str(missing))),
                destinations=missing,
                targets=["sc01", "sc02"],
            )
        ):
            assert all(r["state"] == "rejected" for r in row["results"])
    another = dict(GOAL, id="race", targets=["sc02"], destinations={})
    both(another)
    for row in both(GOAL):
        assert [r["state"] for r in row["results"]] == [
            "ready",
            "ready",
            "rejected",
            "rejected",
            "rejected",
        ]
    both(dict(GOAL, args=dict(GOAL["args"], dwell_s=120)), True)
    confirm = dict(op="confirm", id="group")
    original = both(confirm)
    assert both(confirm) == original
    for row in both(dict(op="confirm", id="race")):
        assert row["results"][0]["state"] == "rejected"
    for row in both(dict(another, id="overlap")):
        assert "conflict" in row["results"][0]["detail"]
    for row in original:
        assert [r["task_id"] for r in row["results"]] == [1, 2, None, None, None]
    for vessel, n in [("sc01", 1), ("sc02", 2)]:
        for result in both(dict(STEP, vessel_id=vessel)):
            assert result["preview"]["id"] == n
            assert (
                result["preview"]["metadata"]["command"] == "loiter"
                and not result["receipts"]
            )
        decision = dict(id=n, ready=n == 1, reason="test chart veto")
        for result in both(dict(STEP, vessel_id=vessel, preview=decision)):
            assert result["receipts"][0]["state"] == (
                "applied" if n == 1 else "rejected"
            )
            if n == 1:
                assert result["status"]["last_command"]["task_id"] == 1
    for row in snap():
        tasks = [t for v in row["vessels"] for t in v["tasks"]]
        assert [t["state"] for t in tasks] == ["applied", "rejected"]
        assert not any(
            v["status"] and v["status"]["payload"].get("goal_state")
            for v in row["vessels"]
        )
    # Only an actual report can establish onboard progress.
    report = status("sc01", 2, task_id=1, goal_state="transit")
    expect(dict(STEP, vessel_id="sc01", events=[report]), "ack_seq", 2)
    for row in snap():
        assert row["vessels"][0]["status"]["payload"]["goal_state"] == "transit"
    expect(
        dict(STEP, vessel_id="sc01", events=[dict(event(3), utc_s=UTC)]), "ack_seq", 3
    )
    science = both(dict(op="events", vessel_id="sc01", kind="science"))
    ids = [x["events"][0]["id"] for x in science]
    assert ids[0] == ids[1] and all(not x["events"][0]["credited"] for x in science)
    expect(dict(op="credit", id=ids[0], credited=True), "published", True)
    for row in both({"op": "public"}):
        assert len(row["science"]) == 1 and "private" not in str(row)
    expect(dict(op="publication", id=ids[0], published=False), "published", False)
    expect(dict(op="credit", id=ids[0], credited=True), "published", False)
    expect(dict(op="track", id=1, published=False), "published", False)
    expect(dict(STEP, vessel_id="sc01", events=[first]), "inserted", 0)
    for row in both({"op": "public"}):
        assert not row["science"] and all(x["id"] != 1 for x in row["tracks"])
    seed = wasm({"op": "export"})
    wasm(dict(start, seed=seed, session="foreign"), success=False)
    wasm(dict(start, seed=seed))
    assert both(confirm) == original
    snap()
    # Review the same site from a mission for two independently offset boats.
    # Distinct delivered observations do not establish scientific replication.
    expect(
        dict(op="save", object=dict(mission, base=1, refs=[dict(id="site", rev=2)])),
        "rev",
        2,
    )
    pair = ["sc01", "sc02"]
    group = dict(
        GOAL,
        id="joint",
        targets=pair,
        refs=[dict(id="mission", rev=2)],
        destinations={v: GOAL["destinations"][v] for v in pair},
    )
    for result in both(group):
        assert [r["state"] for r in result["results"]] == ["ready", "ready"], result
    for result in both(dict(op="confirm", id="joint")):
        assert [r["task_id"] for r in result["results"]] == [3, 4]
    for v, n in zip(pair, [3, 4]):
        for result in both(dict(STEP, vessel_id=v)):
            assert result["preview"]["id"] == n
        for result in both(dict(STEP, vessel_id=v, preview=dict(id=n, ready=True))):
            assert result["receipts"][0]["state"] == "applied"
    clock = client.get("/session")["station_utc"]
    for v, n, seq in [("sc01", 3, 4), ("sc02", 4, 2)]:
        item = dict(event(seq), vessel_id=v, utc_s=clock)
        item["payload"].update(task_id=n, boot_epoch=1, window_id="same")
        payload = dict(STEP, vessel_id=v, events=[item])
        expect(payload, "inserted", 1)
        expect(payload, "inserted", 0)
        records = both(dict(op="events", vessel_id=v))
        expect(
            dict(op="credit", id=records[0]["events"][-1]["id"], credited=True),
            "published",
            True,
        )
    # A missing window is visible, yet ineligible for credit. A wrong vessel
    # task or boot identity cannot be used to infer a site.
    more = []
    for seq, task, epoch in [(5, 3, 1), (6, 4, 1), (7, 3, 2)]:
        item = dict(event(seq), utc_s=clock)
        item["payload"].update(task_id=task, boot_epoch=epoch)
        if seq == 5:
            del item["payload"]["window_id"]
        more.append(item)
    expect(dict(STEP, vessel_id="sc01", events=more), "inserted", 3)
    expect(dict(op="save", object=dict(SITE, base=2, archived=True)), "rev", 3)
    before = wasm({"op": "export"}, now=clock)
    hosted, local = both(dict(op="summary"))
    assert hosted == local and before == wasm({"op": "export"}, now=clock)
    assert (
        local["total"],
        local["attributed"],
        local["unattributed"],
        local["credited_records"],
    ) == (6, 3, 3, 3), local
    assert (
        local["distinct_sites"],
        local["distinct_products"],
        local["without_window"],
    ) == (1, 1, 1)
    assert [r["total"] for r in local["vessels"][:2]] == [5, 1]
    assert local["sites"] == [
        dict(
            id="site",
            rev=2,
            product_id="wind",
            vessel_id=v,
            total=count,
            credited_records=1,
        )
        for v, count in zip(pair, [2, 1])
    ]
    # Fill a metered window with a single status, leaving a delayed sample
    # and an older position. A fresh competing status arrives next window.
    # Duplicate requests must neither count twice nor redate the old fix.
    radio = dict(STEP, vessel_id="sc05", link="LoRa")
    clock = client.get("/session")["station_utc"]

    def pad(e):
        e["payload"]["pad"] = "x" * (920 - len(json.dumps(e, separators=(",", ":"))))
        return e

    pending = pad(dict(event(1), vessel_id="sc05", utc_s=clock - 3))
    old, new = (pad(status("sc05", seq, clock + seq - 3)) for seq in (2, 3))
    expect(dict(radio, link="Offline", events=[pending, old, new]), "inserted", 0)
    expect(radio, "ack_seq", 0)
    for row in snap():
        assert row["vessels"][4]["status"] == new
    expect(dict(op="events", vessel_id="sc05"), "events", [])
    time.sleep(5.1)
    clock = client.get("/session")["station_utc"]
    latest = pad(status("sc05", 4, clock))
    expect(dict(radio, events=[latest, pending]), "ack_seq", 1)
    for row in both(dict(op="events", vessel_id="sc05")):
        assert len(row["events"]) == 1 and row["events"][0]["utc_s"] == pending["utc_s"]
    expect(dict(radio, link="Dock", events=[pending, old]), "ack_seq", 4)
    expect(dict(radio, link="Dock", events=[pending, old]), "inserted", 0)
    for row in snap():
        assert row["vessels"][4]["status"] == latest
        assert [e["seq"] for e in row["vessels"][4]["history"]] == [2, 3, 4]
    # A frozen solver can report alarms and liveness without manufacturing
    # another public fix or acquiring movement authority from a newer contact.
    terminal = status(
        "sc06",
        1,
        clock - 150,
        trial_ended=True,
        terminal="await_team",
        recovery=True,
        faults=["BD02 14"],
    )
    contact = dict(
        terminal,
        seq=2,
        payload=dict(terminal["payload"], heartbeat_utc=clock),
    )
    step = dict(STEP, vessel_id="sc06", shared_gateway=True, link="LoRa")
    expect(dict(step, events=[terminal]), "inserted", 1)
    expect(dict(step, link="Dock", events=[contact]), "inserted", 1)
    expect(dict(step, link="Dock", events=[contact]), "inserted", 0)
    for row in snap():
        assert row["vessels"][5]["status"] == contact
        assert row["vessels"][5]["history"] == [terminal, contact]
    for row in both({"op": "public"}):
        shown = [r for r in row["tracks"] if r["vessel_id"] == "sc06"]
        assert len(shown) == 1 and shown[0]["utc_s"] == terminal["utc_s"]
    for row in both(
        dict(
            op="review",
            id="contact",
            targets=["sc06"],
            command="steer",
            args={"rudder_rad": 0},
        )
    ):
        assert row["results"][0]["state"] == "rejected"
    print(
        "LoRa science delivered with competing status, sample age",
        clock - pending["utc_s"],
        "seconds",
    )
    # The science interval goes through the same journal as the navigation
    # fix, including a device restart. Only the location can become public.
    service = dict(
        v=1,
        profile="science",
        qualified=False,
        observed_utc=clock,
        commissioned_utc=clock - 72 * 3600,
        elapsed_s=72 * 3600,
        scheduled=40,
        accepted=38,
        longest_miss=1,
        cause="consumables",
        due_utc=clock + 3600,
        censored=True,
        cost_minor=11400,
        currency="USD",
    )
    test = dict(STEP, vessel_id="sc07")
    full = status("sc07", utc_s=clock, service=service)
    expect(dict(test, events=[full], link="Offline"), "inserted", 0)
    assert all(row["vessels"][6]["status"] is None for row in snap())
    expect(dict(test, restart=True), "inserted", 1)
    for row in snap():
        assert row["vessels"][6]["status"]["payload"]["service"] == service
    for row in both({"op": "public"}):
        assert any(r["vessel_id"] == "sc07" for r in row["tracks"])
        assert all(
            key not in str(row) for key in ("service", "consumables", "cost_minor")
        )
    removed = status("sc07", seq=2, utc_s=clock, service=None)
    expect(dict(test, events=[removed]), "inserted", 1)
    assert all(row["vessels"][6]["status"] == removed for row in snap())
    wasm({"op": "snapshot"}, now=UTC - 1, success=False)


def manual_expiry(wasm):
    """Test exclusive manual command expiry and delayed receipts on a controlled UTC."""
    init = dict(op="init", session="manual-expiry-bench", vessels=ROSTER[:2])
    wasm(init)
    for index, (command, args) in enumerate(
        (("heading", {"heading_deg": 90}), ("steer", {"rudder_rad": -0.3}))
    ):
        vessel = ROSTER[index]["id"]
        step = dict(STEP, vessel_id=vessel)
        wasm(dict(step, events=[status(vessel, heading_v1=True)]))
        review = wasm(
            dict(op="review", id=command, command=command, args=args, targets=[vessel])
        )
        assert review["results"][0]["state"] == "ready"
        confirm = dict(op="confirm", id=command)
        task = wasm(confirm)
        assert task == wasm(confirm)
        number = task["results"][0]["task_id"]
        preview = wasm(step)["preview"]
        assert preview["id"] == number and preview["expires_utc"] == UTC + 25
        granted = dict(step, preview=dict(id=number, ready=True))
        decision = wasm(granted)
        assert decision["receipts"][0]["state"] == "applied"
        assert decision["status"]["mode"] == "manual"
        assert not wasm(granted)["receipts"]
    for t in (24, 25, 26):
        for i, v in enumerate(ROSTER[:2]):
            stale = dict(STEP, vessel_id=v["id"], preview=dict(id=i + 1, ready=True))
            reply = wasm(stale, now=UTC + t)
            active = reply["status"]["last_command"]
            assert not reply["receipts"]
            assert reply["status"]["mode"] == ("manual" if t < 25 else "hold")
            assert (active is not None) == (t < 25)
    # Once expired, neither an old receipt nor a clock rewind can renew it.
    wasm(stale, now=UTC + 24, success=False)
    reset = wasm(dict(stale, restart=True), now=UTC + 27)
    assert reset["status"]["boot_epoch"] == 2 and not reset["receipts"]
    assert reset["status"]["last_command"] is None
    assert wasm(stale, now=UTC + 28)["status"]["mode"] == "hold"


def roles(exe, home):
    """A field user's browser cannot impersonate a device or transfer grants."""
    password = provision(exe, home, False)
    with running(exe, home) as port:
        a, b, guest = Client(port), Client(port), Client(port)
        a.login("owner", password)
        guest.post("/fleet", {"op": "snapshot"}, expect=401)
        a.post("/fleet", dict(STEP, vessel_id="sc01"), expect=404)
        a.post("/fleet", dict(op="init", vessels=ROSTER), expect=404)
        a.post(
            "/fleet", dict(op="snapshot"), extra={"X-CSRF-Token": "invalid"}, expect=403
        )
        for row in ROSTER[:2]:
            a.post("/vessels", {"vessel_id": row["id"], "label": row["label"]})
        a.post("/fleet", dict(op="save", object=SITE))
        auth = dict(role="operator", vessels=["sc01"], enabled=True)
        credential = secrets.token_urlsafe(32)
        a.post("/users", dict(username="watch", password=credential, **auth))
        b.login("watch", credential)
        view = b.post("/fleet", {"op": "snapshot", "admin": True})
        assert [v["id"] for v in view["vessels"]] == ["sc01"] and not view["objects"]
        b.post("/fleet", dict(op="events", vessel_id="sc02"), expect=403)
        b.post(
            "/fleet",
            dict(op="save", object=dict(SITE, id="foreign", scope=["sc02"])),
            expect=409,
        )
        b.post(
            "/fleet",
            dict(op="step", vessel_id="sc01", events=[status("sc01")]),
            expect=404,
        )
        token = a.post(
            "/devices", dict(vessel_id="sc01", source_id="vc1", scope="telemetry")
        )["token"]
        tx = Client(port, token)
        now = b.get("/session")["station_utc"]
        tx.post("/device/events", {"events": [status("sc01", utc_s=now)]})
        tx.post("/device/events", {"events": [dict(event(2), utc_s=now)]})
        assert b.post("/fleet", dict(op="summary"))["total"] == 1
        cmd = dict(
            GOAL,
            id="role",
            targets=["sc01", "sc02"],
            destinations={v: GOAL["destinations"][v] for v in ["sc01", "sc02"]},
        )
        review = b.post("/fleet", cmd)
        assert [x["state"] for x in review["results"]] == ["ready", "rejected"]
        a.post("/fleet", dict(op="confirm", id="role"), expect=409)
        a.send("PUT", "/users/watch", dict(auth, vessels=[]))
        b.post("/fleet", dict(op="confirm", id="role"), expect=401)
        b.login("watch", credential)
        b.post("/fleet", dict(op="confirm", id="role"), expect=409)
        hidden = b.post("/fleet", dict(op="summary"))
        assert not (hidden["vessels"] or hidden["sites"] or hidden["total"])
        assert not a.get("/tasks")["tasks"]


if __name__ == "__main__":
    exe = binary()
    with tempfile.TemporaryDirectory(prefix="fleet-test-") as d:
        home = Path(d) / "demo"
        password = provision(exe, home, True)
        with running(exe, home, True) as port, worker(sys.argv[2]) as wasm:
            admin = Client(port)
            admin.login("owner", password)
            matched(admin, wasm)
        roles(exe, Path(d) / "field")
        with worker(sys.argv[2]) as wasm:
            manual_expiry(wasm)
    print(
        "PASS 12-vessel HTTP / WASM trace, membership, replay, review, retry, receipt and public isolation"
    )
