"""Paired predictive passing on fixed jobs from the loaded wing and traffic studies.

No contact data leave the simulator except existing V1 scan observations. The driver
only generates jobs and scores completed runs. All times are milliseconds unless
named otherwise. The output directory must not already exist.
"""

import argparse
import os
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from . import avoidance_challenge as traffic
from . import avoidance_holdout as retained
from . import upwind
from .upwind import HERE, REVISION, loop, section, validate

FRESH = 2**37 + 630513
FINAL = 2**37 + 916331
FAMILIES = retained.CASES + ("nearer_intercept", "offset_debris")


def fixtures(c, wing):
    """Recreate the two original weather blocks using live model and trial 105."""
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = parser.parse_args(["beat", "--step-ms", "10"])
    water = loop.spectrum()
    power = loop.power_budget(args)
    opt = wing["option"]
    follow = upwind.read("upwind-followup.json")
    template = [
        upwind.option(j | dict(power=power), 1.45, "upwind")
        for j in section.trials(
            args, c, water, opt["rig"], {wing["id"]: opt["profiles"]}, held=True
        )
        if j["scenario"]["fault"] == "None"
    ]
    nav = [
        (j["scenario"]["name"], j | dict(seed=follow["seed"] + i))
        for i in range(follow["count"])
        for j in template
    ]
    anchors = []
    for i in range(12):
        for j in template:
            s = j["scenario"]
            if s["name"] not in ("crossing", "beat"):
                continue
            sign = 1 if s["heading"] >= 0 else -1
            actor = s["actor"] or {
                "start": [8.0, sign * 24.0, 0.0],
                "velocity": [0.0, -sign, 0.0],
                "radius": 1.4,
                "class": "Boat",
            }
            scenario = s | dict(
                actor=actor,
                visibility=0.65,
                latency=500,
                jonswap=loop.sea_state(water, True),
            )
            anchors.append(
                dict(job=j | dict(seed=2**37 + 89231 + i, scenario=scenario))
            )
    normal = next(j["scenario"] for n, j in nav if n == "beat")
    return nav, [(name, job) for _, name, job in traffic.cases(anchors, normal)]


def draw(rows, start, count):
    """Pair four mirrors and wing curves for each new sea phase and encounter."""
    first = min(j["seed"] for _, j in rows)
    for name in FAMILIES:
        base = {
            "nearer_intercept": "intercept",
            "offset_debris": "drifting_debris",
        }.get(name, name)
        cases = [j for n, j in rows if n == base and j["seed"] == first]
        if len(cases) != 4:
            raise ValueError("Missing mirror or aerodynamic bracket")
        for seed in range(start, start + count):
            for j in cases:
                s = j["scenario"]
                if name != base:
                    a = s["actor"]
                    x, y, z = a["start"]
                    pos = (
                        [x, 0.875 * y, z]
                        if name == "nearer_intercept"
                        else [x + 2.0, y, z]
                    )
                    s = s | dict(actor=a | dict(start=pos))
                yield name, j | dict(seed=seed, scenario=s)


def summarize(ids, rows, base):
    """Keep every failure and pair cell identities, including partial sampling."""
    score = traffic.score(ids, rows, base)
    metrics = [rows[i]["metrics"] for i in ids]
    score.update(
        lostIndices=[
            i
            for i in ids
            if set(base[i]["metrics"]["eligible_cells"])
            - set(rows[i]["metrics"]["eligible_cells"])
        ],
        meanControlNs=round(mean(rows[i]["host"]["mean_ns"] for i in ids)),
        worstHostNs=max(rows[i]["host"]["max_ns"] for i in ids),
        polarSupport=sum(m["section"]["supported"] for m in metrics)
        / sum(m["section"]["ticks"] for m in metrics),
        totalCells=sum(m["cells"] for m in metrics),
        meanWingWh=mean(m["power"]["wh"]["wing"] for m in metrics),
        meanRudderWh=mean(m["power"]["wh"]["rudder"] for m in metrics),
    )
    return score


def archived():
    """Read byte-identified historical fixtures while the model is being prepared."""
    base = traffic.OUT / "baseline"
    old = upwind.read("avoidance_challenge.json")["summary"]
    data = traffic.read(base / "batch.json", old["batch"])
    ix = traffic.read(base / "index.json", old["index"])
    rows = [(r["case"], j) for r, j in zip(ix, data["jobs"], strict=True)]
    key = "upwind-1.45.json"
    digest = upwind.read("upwind-pairs.json")["artifacts"][key]
    loaded = traffic.read(loop.WORK / "loaded/pairs" / key, digest)
    if [r["job"] for r in loaded[-96:]] != data["jobs"][:96]:
        raise ValueError("Wing or controller mismatch")
    return (
        data["config"],
        [(r["job"]["scenario"]["name"], r["job"]) for r in loaded[:-96]],
        rows,
    )


@execution_session()
def current(selection):
    """Check live NR-01, installed polar provenance and the current power budget."""
    wing = traffic.read(selection)
    c = loop.configuration()
    if wing["config"] != c or wing["signature"] != upwind.wing.signature(
        {k: v for k, v in wing.items() if k != "signature"}
    ):
        raise ValueError("Invalid selected wing")
    validate(wing["sources"])
    return c, *fixtures(c, wing)


def groups(nav, development):
    """Historical, ordinary and fresh weather blocks remain separate."""
    return {
        "development": development,
        "retained": list(draw(development, retained.FIRST, retained.COUNT)),
        "navigation": nav,
        "fresh": list(draw(development, FRESH, 16)),
    }


def identify(c, cases, folder):
    """Review exact development and historical replay hashes before execution."""
    for tag, key in (
        ("development", upwind.read("avoidance_challenge.json")["summary"]["batch"]),
        ("retained", upwind.read("avoidance_holdout.json")["batch"]),
    ):
        p = folder / (tag + "-original.json")
        loop.write(
            p, dict(schema=1, config=c, workers=6, jobs=[j for _, j in cases[tag]])
        )
        if traffic.sha(p) != key:
            raise ValueError(f"{tag} fixtures changed")


def compare(folder, c, groups, binary, workers, reference=None):
    """Execute paired batches in index order, plus repeats and half-step checks."""
    runner = os.path.relpath(binary.resolve(), loop.CRATE).replace("\\", "/")
    digest = traffic.sha(binary)
    prior = traffic.read(reference / "summary.json") if reference else None
    identity = binary.parents[1] / "sources.json"
    files = [
        *sorted((loop.CRATE / "src").rglob("*.rs")),
        *(
            loop.CRATE / f
            for f in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml", "memory.x")
        ),
    ]
    report = dict(
        runtime=REVISION,
        binary=digest,
        workers=workers,
        fresh=[FRESH, 16],
        confirmation=[FINAL, 12],
        referenceBinary=prior["binary"] if prior else digest,
        sources=traffic.read(identity)
        if identity.exists()
        else {p.relative_to(loop.ROOT).as_posix(): traffic.sha(p) for p in files},
        originalStudy=traffic.sha(HERE / "upwind-study.json"),
        drivers={
            p.name: traffic.sha(p)
            for p in [
                Path(__file__),
                Path(traffic.__file__),
                Path(retained.__file__),
                Path(upwind.__file__),
                Path(section.__file__),
                Path(loop.__file__),
            ]
        },
        cases={},
        artifacts={},
    )

    def save(file, value):
        loop.write(file, value)
        report["artifacts"][file.relative_to(folder).as_posix()] = traffic.sha(file)

    for tag, items in groups.items():
        root = folder / tag
        root.mkdir()
        index = {
            name: [i for i, (n, j) in enumerate(items) if n == name]
            for name in dict.fromkeys(n for n, j in items)
        }
        save(root / "index.json", index)

        def run(label, jobs, n):
            batch = dict(schema=1, config=c, jobs=jobs, workers=n)
            save(root / (label + "-batch.json"), batch)
            if label == "upwind" and prior and tag in prior["cases"]:
                key = f"{tag}/upwind-results.json"
                rows = traffic.read(reference / key, prior["artifacts"][key])
                old = traffic.read(
                    reference / tag / "upwind-batch.json",
                    prior["artifacts"][f"{tag}/upwind-batch.json"],
                )
                if old["config"] != c:
                    raise ValueError("Different baseline configuration")
            else:
                rows = loop.execute(runner, batch)
            if [r["job"] for r in rows] != jobs or traffic.sha(binary) != digest:
                raise ValueError("Bad order or mutated runner")
            save(root / (label + "-results.json"), rows)
            return rows

        result = {}
        for policy in ("upwind", "predictive"):
            rows = run(policy, [j | dict(policy=policy) for _, j in items], workers)
            if policy == "upwind":
                base = rows
            score = {name: summarize(ids, rows, base) for name, ids in index.items()}
            score["combined"] = summarize(range(len(rows)), rows, base)
            for name in ("beat", "intercept", "overtaken"):
                if name in index:
                    ids = [
                        i for i in index[name] if rows[i]["job"]["section"]["stress"]
                    ]
                    score[name + "Adverse"] = summarize(ids, rows, base)
            result[policy] = score
            print(
                tag,
                policy,
                {
                    k: (v["terminal"].get("finish", 0), v["lostCells"], v["hazards"])
                    for k, v in score.items()
                    if k in ("combined", "beat", "intercept", "overtaken")
                },
                flush=True,
            )
        if tag == "retained":
            ids = [
                *index["intercept"][:4],
                *index["crossing"][:2],
                *index["drifting_debris"][:2],
                131,
                145,
                151,
                index["interacting_loss"][0],
            ]
            jobs = [rows[i]["job"] for i in ids]
            repeat = run("one-worker", jobs, 1)
            fine = run("five-ms", [j | dict(step_ms=5) for j in jobs], workers)
            pairs = [
                (rows[i]["metrics"], f["metrics"])
                for i, f in zip(ids, fine, strict=True)
            ]
            report["numerical"] = dict(
                indices=ids,
                repeatIdentical=sum(
                    rows[i]["metrics"] == r["metrics"]
                    for i, r in zip(ids, repeat, strict=True)
                ),
                changes={
                    k: sum(a[k] != b[k] for a, b in pairs)
                    for k in (
                        "terminal",
                        "eligible_cells",
                        "eligible",
                        "near",
                        "collision",
                        "retrieval_requests",
                    )
                },
                energyDeltaWh=max(abs(a["used_wh"] - b["used_wh"]) for a, b in pairs),
                minimumClearanceM=min(
                    b["min_clearance_m"]
                    for a, b in pairs
                    if b["min_clearance_m"] is not None
                ),
            )
        report["cases"][tag] = result
        loop.write(folder / "summary.json", report)
    return report


def main():
    """Run a fresh comparison or check it against the current selected installation."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=loop.WORK / "passing-review")
    p.add_argument("--binary", type=Path)
    p.add_argument(
        "--reference",
        type=Path,
        help="reuse a checked baseline against identical inputs",
    )
    p.add_argument("--workers", type=int, choices=range(1, 33), default=12)
    p.add_argument("--selection", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    c, nav, dev = current(a.selection) if a.selection else archived()
    blocks = groups(nav, dev)
    blocks["confirmation"] = [
        (k, j)
        for k, j in draw(dev, FINAL, 12)
        if k in ("crossing", "head_on", "overtaken", "intercept")
    ]
    if a.check:
        if not a.selection:
            p.error("--check needs a live --selection")
        rec = traffic.read(a.out / "summary.json")
        for path, sha in rec["artifacts"].items():
            if traffic.sha(a.out / path) != sha:
                raise ValueError(f"Artifact changed: {path}")
        for tag, rows in blocks.items():
            data = traffic.read(a.out / tag / "upwind-batch.json")
            if data["config"] != c or data["jobs"] != [j for _, j in rows]:
                raise ValueError(f"Changed {tag} configuration or jobs")
        print("All paired inputs match current model and trial 105")
        return
    a.out.mkdir(parents=True, exist_ok=False)
    if not a.selection:
        identify(c, blocks, a.out)
    binary = a.binary or (loop.CRATE / loop.build()).resolve()
    compare(a.out, c, blocks, binary, a.workers, a.reference)


if __name__ == "__main__":
    main()
