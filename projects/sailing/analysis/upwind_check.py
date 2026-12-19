"""Repeat two candidate drive rates with fresh weather and stricter coverage checks."""

import argparse
import hashlib
import json
from pathlib import Path

from . import upwind as u


def digest(path):
    """Identify the exact file bytes used by this follow-up."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(folder):
    """Check a frozen study and use new seeds with the same jobs and runner."""

    def read(name):
        return json.loads((folder / name).read_text(encoding="utf-8"))

    d = read("study.json")
    u.validate(d["sources"])
    binary = u.loop.build()
    if digest(u.loop.CRATE / binary) != d["executable"]:
        raise ValueError("Different executable")

    def frozen(name):
        filename = name + "/batch.json"
        if digest(folder / filename) != d["artifacts"][filename]:
            raise ValueError("Altered input")
        return read(filename)

    ref = frozen("line-1.6")
    target = d["inputs"]["target"]

    def floor(v):
        return {
            name: v[name]["allCells"]
            for name in ("beat", "crossing", "straight", "rest", "jibe", "rough")
        }

    base = floor(d["validation"]["line-1.6"])
    selected = next(
        r
        for r in d["confirm"]
        if not d["validation"][f"upwind-{r}"]["failed"]
        and all(
            value >= base[n]
            for n, value in floor(d["validation"][f"upwind-{r}"]).items()
        )
    )
    out = folder / "follow-up"
    out.mkdir()
    first = 2**37 + 105001
    count = 48
    report = dict(
        study=digest(folder / "study.json"),
        source=digest(Path(__file__)),
        rate=selected,
        seed=first,
        count=count,
        results={},
        artifacts={},
    )
    jobs = [
        j | dict(seed=first + i)
        for i in range(count)
        for j in ref["jobs"][:32]
        if j["scenario"]["name"] in ("beat", "crossing")
    ]
    challenge = frozen("challenge-line")["jobs"]
    samples = frozen("sensitivity")["jobs"]

    def batch(name, rows):
        data = ref | dict(jobs=rows)
        result = u.loop.execute(binary, data)
        if [r["job"] for r in result] != rows:
            raise ValueError("Changed jobs")
        for key, record in (("batch", data), ("results", result)):
            file = out / f"{name}-{key}.json"
            u.loop.write(file, record)
            report["artifacts"][file.name] = digest(file)
        return result

    for policy, rate in [
        ("line", 1.6),
        ("upwind", d["lowestPassing"]),
        ("upwind", selected),
    ]:
        label = f"{policy}-{rate}"
        rows = batch(label, [u.option(j, rate, policy) for j in jobs])
        if policy == "line":
            baseline = rows
        v = {
            n: u.summarize([r for r in rows if r["job"]["scenario"]["name"] == n])
            for n in ("beat", "crossing")
        }
        v["pairedHazards"] = sum(
            bool(u.rig.safety(r["metrics"]) - u.rig.safety(b["metrics"]))
            for r, b in zip(rows, baseline, strict=True)
        )
        v["bySeed"] = [
            sum(x["metrics"]["terminal"] == "finish" for x in rows[i : i + 4])
            for i in range(0, len(rows), 8)
        ]
        v["target"] = v["beat"]["finishes"] >= target * v["beat"]["n"]
        report["results"][label] = v
        print(
            label,
            v["beat"]["finishes"],
            v["crossing"]["allCells"],
            v["pairedHazards"],
            flush=True,
        )
    harder = batch("traffic", [u.option(j, selected, "upwind") for j in challenge])
    report["challenge"] = {
        n: u.summarize([r for r in harder if r["job"]["scenario"]["name"] == n])
        for n in ("beat", "crossing")
    }
    paired = [u.option(j, selected, "upwind") for j in samples]
    coarse = batch("coarse", paired)
    fine = batch("fine", [j | dict(step_ms=5) for j in paired])
    report["refinement"] = {
        key: sum(
            x["metrics"][key] != y["metrics"][key]
            for x, y in zip(coarse, fine, strict=True)
        )
        for key in ("terminal", "eligible", "cells", "collision", "near")
    }
    report["dark"] = u.summarize(coarse)
    report["sun"] = u.summarize(
        batch("sun", [j | dict(power=j["power"] | dict(solar=True)) for j in paired])
    )
    u.validate(d["sources"])
    u.loop.write(out / "summary.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
