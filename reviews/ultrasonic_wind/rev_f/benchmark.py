"""Aggregate paired W1F replays and screen 1 Hz input power at the connector."""

import json
from pathlib import Path

from .firmware_inputs import OUT, ROOT, SRC, digest, load

SEEDS = (862039, 579817, 703019, 968501)


def energy(values, extra_s=0.0005):
    """Return conditional mW at 1 Hz. Charge polling through UART and wake overhead.

    The native frame increment includes MCU acquisition, analog, DSP, driver,
    load and incremental UART current. Sweep total head idle current as the
    background for every second, replacing the nominal idle assumption.
    """
    p = {name.split(".")[-1]: v for name, v in values.items()}
    voltage = p["inputV"]
    active = p["incrementalFrameEnergyJ"] + voltage * (
        p["uartS"] * p["processingIncrementA"] + extra_s * p["acquisitionIncrementA"]
    )
    limit = p["headInputAllocationW"]
    return dict(
        active_mJ=active * 1e3,
        awake_ms=(p["frameWallS"] + extra_s) * 1e3,
        native_idle_uA=p["idleInputW"] / voltage * 1e6,
        ceiling_uA=[(limit - i * active) / voltage * 1e6 for i in (1, 2)],
        extra_s=extra_s,
        scenarios=[
            dict(
                idle_uA=current,
                once_mW=active * 1e3 + voltage * current / 1000,
                twice_mW=2 * active * 1e3 + voltage * current / 1000,
            )
            for current in (100, 250, 500, 750, 1000)
        ],
    )


def totals(rows):
    """Count correct, rejected and silently inaccurate observations separately."""
    return dict(
        good=sum(x["passes"] for x in rows),
        rejected=sum(x["n"] - x["valid"] for x in rows),
        wrong=sum(x["bad_valid"] for x in rows),
    )


def main():
    """Check artifacts against the current build and report held-out cases."""
    load()
    profile = json.loads((OUT / "profile.json").read_text())
    reports = []
    hashes = {}
    for seed in SEEDS:
        path = OUT / f"sweep-{seed}.json"
        r = json.loads(path.read_text())
        if (
            r["seed"] != seed
            or r["profile"] != digest(OUT / "profile.json")
            or r["runtime"] != profile["runtime"]
        ):
            raise ValueError(path)
        for name, h in r["sources"].items():
            src = Path(__file__).parent if name.endswith(".py") else SRC
            if digest(src / name) != h:
                raise ValueError(name)
        hashes[path.name] = digest(path)
        reports.append(r["runs"])
    cases = {}
    for key in reports[0]:
        if key.startswith("1/"):
            continue
        rows = [r[f"{swap}{key[1:]}"] for r in reports for swap in (0, 1)]
        result = dict(current=totals(rows))
        if "control" in rows[0]:
            result["control"] = totals([x["control"] for x in rows])
        cases[key[2:]] = result
    for line in (OUT / "arm.sha256").read_text().splitlines():
        h, p = line.split(maxsplit=1)
        if digest(ROOT / p) != h:
            raise ValueError(p)
    for name, script in [("arm", "arm_probe"), ("board", "board_probe")]:
        d = json.loads((OUT / f"{name}.json").read_text())
        if d["binary"] != digest(OUT / "w1f.bin") or d["driver"] != digest(
            Path(__file__).with_name(script + ".py")
        ):
            raise ValueError(name)
        hashes[name + ".json"] = digest(OUT / f"{name}.json")
    result = dict(
        runtime=profile["runtime"],
        profile=digest(OUT / "profile.json"),
        driver=digest(Path(__file__)),
        sources=hashes,
        cases=cases,
        energy=energy(profile["power"]),
    )
    (OUT / "benchmark.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["energy"])


if __name__ == "__main__":
    main()
