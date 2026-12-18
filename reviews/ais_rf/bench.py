"""Run a conducted N1 fixture over JSON lines. Default to a software rehearsal."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import uuid

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "build/analysis/n1"
CUTS = ("erase", "program", "trial", "selector_body", "selector_seal")
VECTORS = ("noise_only", "control", "2000Hz", "long")


def fingerprint(path):
    """Identify an exact file including local changes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(request, reply):
    """Check independent observations. Missing measurements never count as zero."""
    if reply.get("id") != request["id"] or reply.get("ok") is not True:
        raise ValueError("missing, stale or negative fixture receipt")
    op = request["op"]
    if op == "prepare":
        if not all(
            reply.get(k) is True
            for k in ("isolated", "interlocked", "tx_disabled", "current_limited")
        ):
            raise ValueError("bench interlocks")
        for k in ("serial", "baseline", "candidate", "calibration", "fixture"):
            if not isinstance(reply.get(k), str) or not reply[k].strip():
                raise ValueError(k)
        if reply["baseline"] == reply["candidate"]:
            raise ValueError("indistinguishable releases")
    if op == "cut":
        if (
            reply.get("phase") != request["phase"]
            or reply.get("power_lost") is not True
            or reply.get("host_disconnected") is not True
            or reply.get("fresh_report") is not True
            or reply.get("running") != request["baseline"]
            or not reply.get("epoch")
            or reply.get("epoch") == request["prior_epoch"]
        ):
            raise ValueError("interrupted update or local restore not observed")
    if op == "capture":
        if (
            reply.get("sha256") != request["sha256"]
            or reply.get("running") != request["baseline"]
        ):
            raise ValueError("source or firmware mismatch")
        if reply.get("overruns") != 0 or reply.get("buffers") != request["buffers"]:
            raise ValueError("stream discontinuity")
        for field in (
            "max_latency_us",
            "mean_current_mA",
            "mean_voltage_V",
            "mean_power_mW",
        ):
            x = reply.get(field)
            if type(x) not in (int, float) or not math.isfinite(x) or x <= 0:
                raise ValueError(field)
        if reply["max_latency_us"] >= 4096:
            raise ValueError("buffer deadline missed")
        if sorted(reply["frames"]) != sorted(request["expected"]):
            raise ValueError("unexpected, missing or duplicate payload")
    if op == "safe" and (
        reply.get("rf_off") is not True or reply.get("power_off") is not True
    ):
        raise ValueError("shutdown unconfirmed")


def run(exchange, record):
    """Sequence independent power cuts and conducted replay. Always request shutdown."""

    def command(op, **params):
        request = dict(id=uuid.uuid4().hex, op=op, **params)
        reply = exchange(request)
        record.append(dict(request=request, reply=reply))
        validate(request, reply)
        return reply

    report = json.loads((WORK / "arm/counts.json").read_text())
    replay = json.loads((WORK / "acquisition.json").read_text())
    if any(
        fingerprint(ROOT / path) != value for path, value in replay["sources"].items()
    ):
        raise ValueError("stale replay inputs")
    for label in VECTORS:
        row = report["results"][label + "-lean"]
        if (
            row["iq"] != fingerprint(WORK / (label + ".iq"))
            or row["frames"] != (WORK / (label + "-lean.txt")).read_text().splitlines()
        ):
            raise ValueError("stale fixture vectors")
    try:
        info = command("prepare")
        previous = info["epoch"]
        if not previous:
            raise ValueError("no boot identity")
        seen = {previous}
        for phase in CUTS:
            receipt = command(
                "cut",
                phase=phase,
                baseline=info["baseline"],
                candidate=info["candidate"],
                prior_epoch=previous,
            )
            previous = receipt["epoch"]
            if previous in seen:
                raise ValueError("reused boot identity")
            seen.add(previous)
        for label in VECTORS:
            path = WORK / (label + ".iq")
            expected = [
                line.split()[0] + " " + line.split()[2]
                for line in (WORK / (label + "-lean.txt")).read_text().splitlines()
            ]
            n = path.stat().st_size
            if not n or n % 2048:
                raise ValueError("invalid input vector")
            command(
                "capture",
                label=label,
                sha256=fingerprint(path),
                center_hz=161987500,
                fs_hz=125000,
                buffers=n // 2048,
                expected=expected,
                baseline=info["baseline"],
            )
    finally:
        command("safe")


def rehearsal(request):
    """Synthetic protocol responses only. These numbers are test inputs."""
    response = dict(id=request["id"], ok=True)
    if request["op"] == "prepare":
        response.update(
            isolated=True,
            interlocked=True,
            tx_disabled=True,
            current_limited=True,
            serial="fake",
            fixture="fake",
            calibration="fake",
            baseline="A",
            candidate="B",
            epoch=1,
        )
    elif request["op"] == "cut":
        response.update(
            phase=request["phase"],
            epoch=request["prior_epoch"] + 1,
            power_lost=True,
            host_disconnected=True,
            fresh_report=True,
            running="A",
        )
    elif request["op"] == "capture":
        response.update(
            sha256=request["sha256"],
            running="A",
            buffers=request["buffers"],
            overruns=0,
            max_latency_us=1000,
            mean_current_mA=5,
            mean_voltage_V=5,
            mean_power_mW=25,
            frames=request["expected"],
        )
    else:
        response.update(rf_off=True, power_off=True)
    return response


def main():
    """Write one unique log. Real equipment requires an explicitly selected fixture."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-port")
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True, parents=True)
    serial_link = None
    log = dict(
        mode="fixture" if args.fixture_port else "synthetic protocol rehearsal",
        complete=False,
        driver=fingerprint(Path(__file__)),
        events=[],
    )
    output = WORK / ("bench-" + uuid.uuid4().hex + ".json")
    try:
        if args.fixture_port:
            import serial

            serial_link = serial.Serial(
                args.fixture_port, 115200, timeout=60, write_timeout=2
            )

            def exchange(request):
                # Do not give the instrument the expected decoded payloads.
                wire = {k: v for k, v in request.items() if k != "expected"}
                serial_link.write(json.dumps(wire).encode() + b"\n")
                return json.loads(serial_link.read_until(b"\n", 8192))
        else:
            exchange = rehearsal
        run(exchange, log["events"])
        log["complete"] = True
    finally:
        if serial_link is not None:
            serial_link.close()
        output.write_text(json.dumps(log, indent=2) + "\n")
        print(log["mode"], output)


if __name__ == "__main__":
    main()
