"""Exercise the same operational trace through authenticated HTTP and bare WASM.

Usage: python3 fleet.py <blue-shore binary> <blue_station.wasm>. All credentials,
stations and local checkpoints are short-lived fixtures, isolated from operators.
"""

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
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
STEP = dict(op="step", link="Dock", config_id=CFG)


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

    def reply(vessel, offers, ready=True, reason=""):
        """Each isolated signer and session owns a different challenge."""

        def answer(row):
            item = row["preview"]
            return dict(
                STEP,
                vessel_id=vessel,
                preview=dict(
                    id=item["id"],
                    challenge=item["challenge"],
                    ready=ready,
                    reason=reason,
                ),
            )

        return client.post("/fleet", answer(offers[0])), wasm(
            answer(offers[1]), now=clock
        )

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
        offers = both(dict(STEP, vessel_id=vessel))
        for result in offers:
            assert result["preview"]["id"] == n
            assert (
                result["preview"]["metadata"]["command"] == "loiter"
                and not result["receipts"]
            )
        for result in reply(vessel, offers, ready=n == 1, reason="test chart veto"):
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
        offers = both(dict(STEP, vessel_id=v))
        for result in offers:
            assert result["preview"]["id"] == n
        for result in reply(v, offers):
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
    expect(dict(test, condition_reset=True), "inserted", 1)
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
    init = dict(op="init", session="manual-expiry", vessels=ROSTER[:2])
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
        granted = dict(
            step, preview=dict(id=number, challenge=preview["challenge"], ready=True)
        )
        decision = wasm(granted)
        assert decision["receipts"][0]["state"] == "applied"
        assert decision["status"]["mode"] == "manual"
        assert not wasm(granted)["receipts"]
    for t in (24, 25, 26):
        for i, v in enumerate(ROSTER[:2]):
            stale = dict(
                STEP,
                vessel_id=v["id"],
                preview=dict(id=i + 1, challenge="stale", ready=True),
            )
            reply = wasm(stale, now=UTC + t)
            active = reply["status"]["last_command"]
            assert not reply["receipts"]
            assert reply["status"]["mode"] == ("manual" if t < 25 else "hold")
            assert (active is not None) == (t < 25)
    # Once expired, neither an old receipt nor a clock rewind can renew it.
    wasm(stale, now=UTC + 24, success=False)
    reset = wasm(dict(stale, condition_reset=True), now=UTC + 27)
    assert reset["status"]["boot_epoch"] == 2 and not reset["receipts"]
    assert reset["status"]["last_command"] is None
    assert wasm(stale, now=UTC + 28)["status"]["mode"] == "hold"


def authority(exe, home, wasm):
    """Compare startup, local vetoes, reset and role isolation on both station hosts."""
    password = provision(exe, home, True)
    with running(exe, home, True) as port:
        owner, op = Client(port), Client(port)
        owner.login("owner", password)
        owner.post("/fleet", dict(op="init", vessels=ROSTER[:3]))
        secret = secrets.token_urlsafe(32)
        owner.post(
            "/users",
            dict(
                username="helm",
                password=secret,
                role="operator",
                enabled=True,
                vessels=["sc01", "sc02"],
            ),
        )
        op.login("helm", secret)
        step = dict(STEP, vessel_id="sc01")
        op.post("/fleet", dict(step, vessel_id="sc03"), expect=403)
        op.post("/fleet", dict(step, healthy=True), expect=403)
        op.post("/fleet", dict(step, restart=True), expect=403)
        op.post("/sim/step", dict(vessel_id="sc01", link="Dock"), expect=403)
        init = dict(op="init", session="authority-only", vessels=ROSTER[:2])
        wasm(init)
        for extra in (
            {"bench": True},
            {"admin": True},
            {"permit": {}},
            {"require_preview": False},
        ):
            op.post("/fleet", dict(step, **extra), expect=400)
            wasm(dict(step, **extra), success=False)
        op.post("/fleet", dict(step, epoch=99), expect=409)
        wasm(dict(step, epoch=99), success=False)
        for static in [False, True]:

            def call(q):
                return wasm(q) if static else op.post("/fleet", q)

            def blocked():
                return call({"op": "snapshot"})["vessels"][0]["blocked"]

            def review(label, command="survey"):
                return call(
                    dict(
                        op="review",
                        id=label,
                        targets=["sc01"],
                        command=command,
                        args={},
                    )
                )

            def issue(label, command="survey"):
                r = review(label, command)
                assert r["actor"] == ("visitor" if static else "helm")
                assert r["results"][0]["state"] == "ready", r
                sent = call(dict(op="confirm", id=label))
                assert sent == call(dict(op="confirm", id=label))
                return sent["results"][0]["task_id"]

            assert blocked()["motion"] == "no status"
            second_step = dict(STEP, vessel_id="sc02")
            high = dict(status("sc02", utc_s=UTC - 1), epoch=999, source_id="other")
            call(dict(second_step, events=[high]))
            call(dict(second_step, events=[status("sc02", helm_fault=True)]))

            def latest():
                return call({"op": "snapshot", "limit": 1})["vessels"][1]

            assert latest()["blocked"]["motion"] == "steering fault"
            call(dict(second_step, events=[dict(high, seq=2, utc_s=UTC)]))
            assert latest()["blocked"]["motion"] == "ambiguous control status"
            assert not latest()["status"]
            assert latest()["blocked"]["stop"] is None
            assert latest()["blocked"]["abort"] is None
            # A third stream outside a one-row history cut must veto both stops
            # if its boot disagrees, including when the wall clocks tie.
            conflict = dict(status("sc02", boot_epoch=2), source_id="third")
            call(dict(second_step, events=[conflict]))
            assert latest()["blocked"]["stop"] == "ambiguous control status"
            assert latest()["blocked"]["abort"] == "ambiguous control status"
            call(dict(step, events=[status("sc01", 1, low_energy=True)]))
            assert blocked()["motion"] == "protected energy reserve"
            assert blocked()["return"] is None and blocked()["stop"] is None
            assert review("optional")["results"][0]["state"] == "rejected"
            assert review("home", "return")["results"][0]["state"] == "ready"
            call(dict(step, events=[status("sc01", 2)]))
            assert blocked()["motion"] is None
            first = issue("first")
            # A guessed response, even at the right task, cannot authorize it.
            bogus = dict(step, preview=dict(id=first, ready=True, challenge="client"))
            offer = call(bogus)["preview"]
            assert (
                offer["id"] == first
                and len(offer["metadata"]["status_binding_sha256"]) == 64
            )
            retry = call(bogus)
            assert retry["preview"] == offer and not retry["receipts"]
            decision = dict(
                step, preview=dict(id=first, ready=True, challenge=offer["challenge"])
            )
            assert call(decision)["receipts"][0]["state"] == "applied"
            assert not call(decision)["receipts"]
            if static:
                # Restoring a damaged checkpoint cannot create a command.
                # Preserve receipts, valid current state and safety latches.
                pristine = wasm({"op": "export"})
                for mutation in ("command", "receipt", "epoch", "latch"):
                    edited = deepcopy(pristine)
                    boat = edited["boats"]["sc01"]
                    if mutation == "command":
                        boat["current"]["metadata"]["args"]["mode"] = "return"
                    elif mutation == "receipt":
                        boat["assignments"][-1]["receipt"] = None
                    elif mutation == "epoch":
                        boat["epoch"] += 1
                    else:
                        boat["aborted"] = True
                    wasm(dict(init, seed=edited))
                    restored = wasm({"op": "export"})["boats"]["sc01"]
                    assert restored["current"] is None, mutation
                    assert restored["assignments"] == boat["assignments"]
                    assert restored["aborted"] == boat["aborted"]
                wasm(dict(init, seed=pristine))
                assert call(step)["status"]["last_command"]["task_id"] == first
            second = issue("second")
            offer = call(step)["preview"]
            # A fault captured locally but still in the offline journal
            # vetoes movement without appearing prematurely in Operations.
            call(
                dict(
                    step,
                    link="Offline",
                    events=[status("sc01", 3, faults=["steering"])],
                )
            )
            assert blocked()["motion"] is None
            refusal = call(
                dict(
                    step,
                    preview=dict(id=second, ready=True, challenge=offer["challenge"]),
                )
            )
            assert refusal["receipts"][0]["state"] == "rejected"
            assert blocked()["motion"] == "active fault"
            call(dict(step, events=[status("sc01", 4)]))
            third = issue("third")
            offer = call(step)["preview"]
            stale = call(
                dict(
                    step,
                    condition_reset=True,
                    preview=dict(id=third, ready=True, challenge=offer["challenge"]),
                )
            )
            assert (
                stale["status"]["boot_epoch"] == 2
                and stale["status"]["last_command"] is None
            )
            assert stale["receipts"][0]["state"] == "rejected"
            call(dict(step, events=[status("sc01", 5, boot_epoch=2)]))
            issue("abort", "abort")
            assert call(step)["status"]["aborted"]
            reset = call(dict(step, condition_reset=True))
            assert (
                reset["status"]["aborted"] and reset["status"]["last_command"] is None
            )
            call(dict(step, events=[status("sc01", 6, boot_epoch=3)]))
            post = issue("post")
            offer = call(step)["preview"]
            answer = call(
                dict(
                    step,
                    preview=dict(id=post, ready=True, challenge=offer["challenge"]),
                )
            )
            assert answer["receipts"][0]["state"] == "rejected"
            assert (
                answer["status"]["aborted"] and not answer["status"]["motion_permitted"]
            )
            if static:
                review("cached", "hold")
                seed = wasm({"op": "export"})
                previous = seed["station"]["reviews"]["cached"]
                previous["actor"] = "simulator"
                legacy = ["simulator", seed["identity"], True, ["sc01", "sc02"]]
                previous["authority"] = sha256(
                    json.dumps(legacy, separators=(",", ":")).encode()
                ).hexdigest()
                wasm(dict(init, seed=seed))
                wasm(dict(op="confirm", id="cached"), success=False)


def interruption(exe, home, wasm):
    """Compare cancellation across an outage, repeated previews and stop priority."""
    password = provision(exe, home, True)
    with running(exe, home, True) as port:
        operator = Client(port)
        operator.login("owner", password)
        init = dict(op="init", vessels=ROSTER[:2], session="stop-test")
        operator.post("/fleet", init)
        wasm(init)
        for static in (False, True):

            def call(q):
                return wasm(q) if static else operator.post("/fleet", q)

            def tick(**kw):
                return call(dict(dict(STEP, vessel_id="sc01"), **kw))

            def review(label, command="survey", targets=None):
                args = GOAL["args"] if command == "loiter" else {}
                return call(
                    dict(
                        op="review",
                        id=label,
                        targets=targets or ["sc01"],
                        command=command,
                        args=args,
                    )
                )

            def confirm(label):
                return call(dict(op="confirm", id=label))["results"]

            def issue(label, command):
                ready = review(label, command)["results"][0]
                assert ready["state"] == "ready", ready
                return confirm(label)[0]["task_id"]

            def state():
                return call(dict(op="snapshot", limit=1))["vessels"][0]

            def disposition(n):
                return next(x for x in state()["tasks"] if x["id"] == n)["state"]

            tick(events=[status("sc01")])
            tick(vessel_id="sc02", events=[status("sc02")])
            initial = issue("underway", "loiter")
            offer = tick()["preview"]
            advancing = tick(
                preview=dict(id=initial, ready=True, challenge=offer["challenge"])
            )
            assert advancing["status"]["mode"] == "loiter"
            other = issue("replacement", "survey")
            offer = tick()["preview"]
            delayed = dict(id=other, ready=True, challenge=offer["challenge"])
            assert all(
                r["state"] == "ready"
                for r in review("pending", targets=["sc01", "sc02"])["results"]
            )
            hold = issue("stop", "hold")
            assert (
                disposition(other) == "superseded" and disposition(initial) == "applied"
            )
            assert [x["state"] for x in confirm("pending")] == ["superseded", "queued"]
            assert review("race")["results"][0]["state"] == "rejected"
            assert confirm("stop")[0]["task_id"] == hold
            isolated = tick(link="Offline", preview=delayed)
            assert not isolated["receipts"] and not isolated["preview"]
            assert (
                isolated["status"]["mode"] == "loiter" and disposition(hold) == "queued"
            )
            if static:
                saved = wasm({"op": "export"})
                wasm(dict(init, seed=saved))
            # The station cannot credit an offer or an unreturned receipt.
            down = tick(op="radio", link="LoRa", shared_gateway=True, uplink_lost=True)
            frame = down["frame"]
            task = json.loads(frame["signed"])
            assert task["id"] == hold and task["signature"]
            assert disposition(hold) == "queued" and not down["receipts"]
            inbound = dict(signed=frame["signed"])
            altered = dict(signed=frame["signed"] + " ")
            assert not tick(op="device", link="LoRa", inbound=altered)["frame"]
            applied = tick(op="device", link="LoRa", inbound=inbound)
            assert applied["status"]["mode"] == "hold"
            ack = applied["frame"]
            assert ack["receipt"]["state"] == "applied"
            if static:
                wasm(dict(init, seed=wasm({"op": "export"})))
                assert (
                    tick(op="radio", link="Offline")["status"]["last_command"][
                        "task_id"
                    ]
                    == hold
                )
            assert not tick(op="radio", link="Offline", ack=ack)["receipts"]
            assert not tick(op="radio", link="LTE", uplink_lost=True, ack=ack)[
                "receipts"
            ]
            assert disposition(hold) == "queued"
            forged = dict(ack, receipt=dict(ack["receipt"], state="rejected"))
            retry = tick(op="radio", link="LTE", ack=forged)
            assert retry["frame"] == frame and not retry["receipts"]
            repeated = tick(op="device", link="LTE", inbound=inbound)
            assert repeated == applied
            stopped = tick(op="radio", link="LTE", ack=ack)
            assert [x["id"] for x in stopped["receipts"]] == [hold]
            assert (
                stopped["status"]["mode"] == "hold" and not stopped["status"]["aborted"]
            )
            assert not stopped["preview"] and stopped["radio"]["sent_bytes"] <= 1536
            assert tick(preview=delayed)["status"]["last_command"]["task_id"] == hold
            assert disposition(hold) == "applied" and disposition(other) == "superseded"
            assert review("again")["results"][0]["state"] == "ready"
            hold2 = issue("stop-again", "hold")
            abort = issue("emergency", "abort")
            assert disposition(hold2) == "superseded"
            assert state()["blocked"]["stop"] and state()["blocked"]["abort"] is None
            assert (
                review("cannot-displace", "hold")["results"][0]["state"] == "rejected"
            )
            assert not tick(link="Offline")["receipts"]
            result = tick(link="LTE")
            assert result["status"]["aborted"]
            assert result["status"]["last_command"]["task_id"] == abort
            assert tick()["status"]["aborted"] and disposition(abort) == "applied"
            if static:
                # A stop that never crossed the link expires without a receipt.
                step2 = dict(STEP, vessel_id="sc02")
                review("offline", "hold", ["sc02"])
                waiting = confirm("offline")[0]["task_id"]
                assert not wasm(dict(step2, link="Offline"))["receipts"]
                assert not wasm(step2, now=UTC + 25)["receipts"]
                history = wasm(dict(op="snapshot"), now=UTC + 25)["vessels"][1]["tasks"]
                assert history[0]["id"] == waiting and history[0]["state"] == "expired"
                assert history[1]["state"] == "superseded"


def roles(exe, home):
    """A field user's browser cannot impersonate a device or transfer grants."""
    password = provision(exe, home, False)
    with running(exe, home) as port:
        a, b, guest = Client(port), Client(port), Client(port)
        a.login("owner", password)
        guest.post("/fleet", {"op": "snapshot"}, expect=401)
        for op in ("step", "radio", "device"):
            a.post("/fleet", dict(STEP, op=op, vessel_id="sc01"), expect=404)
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
        field_interruption(a, port, now)


def field_interruption(owner, port, now):
    """An outstanding field task may be in flight. Stop withdrawals are not ACKs."""

    def device(source, scope):
        token = owner.post(
            "/devices", dict(vessel_id="sc01", source_id=source, scope=scope)
        )["token"]
        return Client(port, token)

    radio = device("helm", "control")
    alternate = device("alternate", "telemetry")
    narrow = {"X-Transport": "LoRa"}
    review = dict(op="review", id="field", command="survey", targets=["sc01"], args={})
    owner.post("/fleet", review)
    motion = owner.post("/fleet", dict(op="confirm", id="field"))["results"][0][
        "task_id"
    ]
    assert radio.get("/device/tasks?limit=1", extra=narrow)["tasks"][0]["id"] == motion
    path = f"/device/tasks/{motion}/receipt"
    ack = dict(state="received", detail="pending", next_byte=0)
    radio.post(path, ack)
    owner.post("/fleet", dict(review, id="older"))
    tied = dict(
        status("sc01", utc_s=now),
        payload=dict(boot_epoch=1, position_valid=False, recovery=True),
        source_id="alternate",
    )
    alternate.post("/device/events", dict(events=[tied]))
    cut = owner.post("/fleet", dict(op="snapshot", limit=1))["vessels"][0]
    assert cut["status"] is None and cut["blocked"]["stop"] is None
    assert cut["blocked"]["motion"] == "ambiguous control status"
    hold = dict(authority_epoch=1, seq=2, command="mode", args={"mode": "hold"})
    cancellation = owner.grant("command", hold)
    assert (
        owner.post("/fleet", dict(op="confirm", id="older"))["results"][0]["state"]
        == "superseded"
    )
    assert (
        radio.get("/device/tasks?limit=1", extra=narrow)["tasks"][0]["id"]
        == cancellation["id"]
    )
    radio.post(path, dict(ack, state="applied"), expect=409)
    owner.post("/fleet", dict(review, id="latch", command="abort"))
    abort = owner.post("/fleet", dict(op="confirm", id="latch"))["results"][0][
        "task_id"
    ]
    owner.grant("command", dict(hold, seq=4), expect=409)
    assert [t["id"] for t in radio.get("/device/tasks", extra=narrow)["tasks"]] == [
        abort
    ]
    history = owner.get("/tasks")["tasks"]
    assert [t["state"] for t in history] == ["superseded", "superseded", "queued"]
    assert (
        sum(e["action"] == "task_superseded" for e in owner.get("/audit")["entries"])
        == 2
    )
    radio.post(
        f"/device/tasks/{abort}/receipt", dict(ack, state="applied", detail="abort")
    )
    assert not radio.get("/device/tasks")["tasks"]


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
            interruption(exe, Path(d) / "interruption", wasm)
        with worker(sys.argv[2]) as wasm:
            authority(exe, Path(d) / "authority", wasm)
        with worker(sys.argv[2]) as wasm:
            manual_expiry(wasm)
    print(
        "PASS 12-vessel HTTP / WASM trace, membership, replay, review, retry, receipt and public isolation"
    )
