"""Compare bounded acoustic request intervals at unchanged control authority.

Read only the developer cases. The second block uses different synthetic draws
from both the original eight and the registered 60. Keep all reports including
preflight refusals and interrupted flights. No input selects a favorable route
or suppresses acquisition errors after the pilot starts.
"""

from collections import Counter
import argparse
import gzip
import json
from pathlib import Path

from . import voyages as v
from . import upwind as up
from projects.vessel.assembly.analysis import sea_trials as kit
from sysml_python import execution_session

ROOT = v.WORK / "wind-comparison"
TEMPOS = (300, 500, 700)
SECOND = tuple(range(4209, 4217))


def candidates():
    """Validate derived diagnostic executables and byte-equivalence of the control."""
    manifest = json.loads((ROOT / "identity.json").read_bytes())
    if manifest["sources"] != v._sources():
        raise ValueError("Rebuild the isolated timing variants")
    entries = {}
    for t in TEMPOS:
        binary = v.WORK / f"request-{t}"
        if v.digest(binary) != manifest["sensitivity"][str(t)]["sha"]:
            raise ValueError("Wrong solver")
        entries[t] = binary
    primary = manifest["active"]["triggerAgeMs"]
    if (
        manifest["sensitivity"][str(primary)]["sha"]
        != json.loads((v.DIR / "upwind.json").read_bytes())["installed"]["solver"]
    ):
        raise ValueError("Diagnostic control must match the reference solver bytes")
    return entries, manifest, primary


def seeds(reserved=False):
    """Return developer or secondary draws. Neither overlaps the declared holdout."""
    p = v.protocol()
    first = p["development"]["seeds"]
    if set(first) & set(SECOND) or any(
        set(c["seeds"]) & (set(first) | set(SECOND)) for c in p["cases"]
    ):
        raise ValueError("Overlapping draws")
    return SECOND if reserved else first


def run_geographic(second=False):
    """Match both loads on unchanged wet and dry routes, with the same public hindcast."""
    solvers, manifest, primary = candidates()
    p = v.protocol()
    data = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    q = p["development"]
    jobs = []
    for w in ("nominal", "calm"):
        for platform in [False, True]:
            for s in seeds(second):
                jobs.append(v._case(data, p, q["site"], s, platform, w, [40, 0], 0))
    batch = data["batch"] | dict(workers=8)
    outcome = []
    for t, exe in solvers.items():
        for i in range(0, len(jobs), 16):
            requests = jobs[i : i + 16]
            selected = v.admit(exe, batch, [j for _, j in requests])
            runs = v.solve(exe, batch, [j for j, _ in selected])
            for (description, _), (j, _), r in zip(
                requests, selected, runs, strict=True
            ):
                outcome.append(
                    description
                    | dict(trigger=t, departure=j["scenario"]["end"])
                    | v.score(r, p)
                )
        chosen = [r for r in outcome if r["trigger"] == t]
        print(
            t,
            Counter((r["profile"], r["weather"], r["result"]) for r in chosen),
            flush=True,
        )
    if manifest["sources"] != v._sources():
        raise ValueError("Source changed during comparison")
    tag = "secondary" if second else "initial"
    v._store(
        ROOT / f"{tag}.json",
        dict(manifest=manifest, source=v.digest(Path(__file__)), results=outcome),
    )


@execution_session()
def passages(second=False):
    """Run the same granted synthetic upwind jobs on both loadouts."""
    solvers, manifest, primary = candidates()
    initial, batch, settings = up._inputs()
    jobs = [j | dict(seed=s) for j, s in zip(initial, seeds(second), strict=True)]
    blank = [kit.blank_job(j) for j in jobs]
    out = {}
    group = "secondary" if second else "initial"
    baseline = json.loads((v.DIR / "upwind.json").read_bytes())
    for t, exe in solvers.items():
        out[t] = {}
        for name, pack in (("installed", jobs), ("platform", blank)):
            if t == primary and not second:
                result = baseline[name]
            else:
                result = up.product(
                    exe, f"{name}-{group}-{t}", pack, batch | dict(workers=8), settings
                )
            out[t][name] = result
            if name == "platform" and any(
                r["attempted"] or r["service"]["lab"]
                for arm in ("out", "home")
                for r in result[arm].values()
            ):
                raise ValueError("Science attempted by a sealed platform")
            print(
                t,
                name,
                result["outbound"],
                result["homeAuthorized"],
                result["originalMarkGate"],
                result["timeOutS"],
                result["usableReadings"],
                result["arrests"],
                flush=True,
            )
    if manifest["sources"] != v._sources():
        raise ValueError("Source changed during comparison")
    v._store(
        ROOT / f"passages-{group}.json",
        dict(manifest=manifest, source=v.digest(Path(__file__)), results=out),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("geographic", "passages"))
    parser.add_argument("--second", action="store_true")
    args = parser.parse_args()
    (passages if args.task == "passages" else run_geographic)(args.second)
