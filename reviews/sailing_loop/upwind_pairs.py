"""Audit losses within each matched voyage, including rough-water cell changes."""

import argparse
from collections import Counter
import json
from pathlib import Path

from . import upwind as study
from .upwind_check import digest


def compare(rows, base):
    """Identify any lost cell, finish or new safety event on identical conditions."""
    if len(rows) != len(base) or any(
        study.option(a["job"], 1.6, "line") != b["job"]
        for a, b in zip(rows, base, strict=True)
    ):
        raise ValueError("Mismatched seeds, route or physical configuration")
    result = {}
    for name in sorted({r["job"]["scenario"]["name"] for r in rows}):
        pairs = [
            (a["metrics"], b["metrics"])
            for a, b in zip(rows, base, strict=True)
            if a["job"]["scenario"]["name"] == name
        ]
        result[name] = dict(
            n=len(pairs),
            gained=sum(
                bool(set(a["eligible_cells"]) - set(b["eligible_cells"]))
                for a, b in pairs
            ),
            lost=sum(
                bool(set(b["eligible_cells"]) - set(a["eligible_cells"]))
                for a, b in pairs
            ),
            missedFinish=sum(
                a["terminal"] != "finish" and b["terminal"] == "finish"
                for a, b in pairs
            ),
            newHazard=sum(
                bool(study.rig.safety(a) - study.rig.safety(b)) for a, b in pairs
            ),
            terminal=dict(Counter(a["terminal"] for a, b in pairs)),
        )
    return result


def audit(folder):
    """Audit validation, then replay every route with the follow-up seed block."""
    path = folder / "study.json"
    d = json.loads(path.read_text())
    follow = folder / "follow-up/summary.json"
    f = json.loads(follow.read_text())
    if digest(path) != f["study"]:
        raise ValueError("Mixed study revisions")
    study.validate(d["sources"])
    binary = study.loop.build()
    if digest(study.loop.CRATE / binary) != d["executable"]:
        raise ValueError("Runner mismatch")

    def saved(name):
        source = folder / name
        if digest(source) != d["artifacts"][name]:
            raise ValueError("Changed input or result")
        return json.loads(source.read_text())

    def navigation(label):
        return [
            r
            for r in saved(label + "/results.json")
            if r["job"]["scenario"]["fault"] == "None"
        ]

    ref = saved("line-1.6/batch.json")
    baseline = navigation("line-1.6")
    report = dict(
        study=digest(path),
        followup=digest(follow),
        source=digest(Path(__file__)),
        validation={},
        replication={},
        artifacts={},
    )
    strict = []
    for rate in d["confirm"]:
        key = f"upwind-{rate}"
        pairs = compare(navigation(key), baseline)
        report["validation"][key] = pairs
        if not d["validation"][key]["failed"] and not any(
            v["lost"] or v["missedFinish"] or v["newHazard"] for v in pairs.values()
        ):
            strict.append(rate)
    report["preserved"] = strict
    out = folder / "pairs"
    out.mkdir()
    # Preserve the order of the original validation jobs within each seed.
    template = [
        j
        for j in ref["jobs"]
        if j["seed"] == d["seeds"]["validation"]["first"]
        and j["scenario"]["fault"] == "None"
    ]
    storm = saved("challenge-line/batch.json")["jobs"]
    raw = [j | dict(seed=f["seed"] + i) for i in range(f["count"]) for j in template]
    for policy, rate in [
        ("line", 1.6),
        ("upwind", f["rate"]),
        *(("upwind", v) for v in strict if v != f["rate"]),
    ]:
        key = f"{policy}-{rate}"
        jobs = [study.option(j, rate, policy) for j in raw + storm]
        rows = study.loop.execute(binary, ref | dict(jobs=jobs))
        if jobs != [r["job"] for r in rows]:
            raise ValueError("Job order changed")
        file = out / (key + ".json")
        study.loop.write(file, rows)
        report["artifacts"][file.name] = digest(file)
        nav, traffic = rows[: len(raw)], rows[len(raw) :]
        if policy == "line":
            base, extra = nav, traffic
        v = dict(
            pairs=compare(nav, base),
            stressPairs=compare(traffic, extra),
            all=study.summarize(nav),
        )
        for n in ["beat", "crossing", "rough"]:
            v[n] = study.summarize(
                [r for r in nav if r["job"]["scenario"]["name"] == n]
            )
        for n in ["beat", "crossing"]:
            v["stress-" + n] = study.summarize(
                [r for r in traffic if r["job"]["scenario"]["name"] == n]
            )
        report["replication"][key] = v
        print(
            key,
            v["beat"]["finishes"],
            v["all"]["allCells"],
            sum(p["lost"] for p in v["pairs"].values()),
            flush=True,
        )
        study.loop.write(out / "partial.json", report)
    study.validate(d["sources"])
    study.loop.write(out / "summary.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    audit(parser.parse_args().folder)
