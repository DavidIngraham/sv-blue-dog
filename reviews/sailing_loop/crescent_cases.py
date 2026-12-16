"""Contrast the archived trial with the new trim pair on fresh validation draws.

This secondary replay keeps the actual v1 wing and old feedback. It reads
the archived design explicitly, never using it as a current selection.
The primary mechanism comparison uses the two matching v2 installations.
"""

from pathlib import Path
import argparse
import hashlib
import json
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.optimization import section, wing


def read(file):
    """Load a saved experiment record without modifying its provenance."""
    return json.loads(file.read_text(encoding="utf-8"))


def compare(folder):
    """Use only the frozen leader's validation draws. Preserve original fault rows."""
    old = Path(__file__).with_name("wing-study.json").resolve()
    record = read(old)
    current = read(folder / "study.json")
    validate(current["provenance"]["sources"])
    selected = read(folder / "wing.json")
    baseline = record["options"][str(record["leader"])]
    if selected["config"] != read(old.with_name("wing-selection.json"))["config"]:
        raise ValueError("Different parent hull")
    binary = loop.build()
    if (
        hashlib.sha256((loop.CRATE / binary).read_bytes()).hexdigest()
        != current["provenance"]["executable"]
    ):
        raise ValueError("Changed engine")
    source = [
        Path(__file__).resolve(),
        old,
        old.with_name("wing-selection.json"),
        (folder / "study.json").resolve(),
        (folder / "wing.json").resolve(),
    ]
    artifacts = {k.replace("\\", "/"): v for k, v in current["artifacts"].items()}
    for name in [
        "validation/results.json",
        "longitudinal/results.json",
        "validation/batch.json",
    ]:
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != artifacts[name]:
            raise ValueError("Changed validation data")
    batch = read(folder / "validation/batch.json")
    count = current["provenance"]["run"]["count"] * 32
    now = read(folder / "validation/results.json")[:count]
    control = read(folder / "longitudinal/results.json")[:count]
    assert now[0]["job"]["rig"] == selected["option"]["rig"]
    jobs = []
    for row in now:
        j = row["job"]
        p = baseline["profiles"][int(j["section"]["stress"])]
        jobs.append(j | dict(rig=baseline["rig"], section=p))
    old_batch = batch | dict(jobs=jobs)
    out = folder / "historical"
    out.mkdir()
    loop.write(out / "batch.json", old_batch)
    rerun = loop.execute(binary, old_batch)
    if [r["job"] for r in rerun] != jobs:
        raise ValueError("Unpaired historical comparison")
    loop.write(out / "results.json", rerun)
    result = dict(
        sources=source_hashes(source),
        oldId=record["leader"],
        newId=current["leader"],
        runtime=current["provenance"]["runtime"],
        executable=current["provenance"]["executable"],
        hashes={
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in out.glob("*.json")
        },
    )
    for name, rows in (
        ("historical", rerun),
        ("longitudinal", control),
        ("exchange", now),
    ):
        report = section.diagnostics(rows)
        nav = [r["metrics"] for r in rows if r["job"]["scenario"]["fault"] == "None"]
        report["navigation"]["turns"] = {
            k: sum(m[k] for m in nav) for k in ("tacks", "jibes")
        }
        report["navigation"]["reasons"] = {
            f: sum(m["fault"] == f for m in nav)
            for f in sorted({m["fault"] for m in nav})
        }
        report["paired"] = {}
        for k, metric in (
            ("finish", lambda m: m["terminal"] == "finish"),
            ("full", lambda m: m["cells"] == m["total_cells"]),
        ):
            bits = [
                (metric(a["metrics"]), metric(b["metrics"]))
                for a, b in zip(now, rows, strict=True)
                if a["job"]["scenario"]["fault"] == "None"
            ]
            report["paired"][k] = dict(
                exchangeOnly=bits.count((True, False)),
                comparisonOnly=bits.count((False, True)),
            )
        result[name] = report
        print(
            name,
            report["navigation"]["finishes"],
            report["navigation"]["allCells"],
            report["navigation"]["turns"],
        )
    validate(result["sources"])
    loop.write(folder / "comparison.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    compare(p.parse_args().folder)
