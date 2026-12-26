"""Compare sampled native decisions with the pinned offline solver.

Verify both actual cartridge configurations before substituting only the
named scenarios. This is deterministic computation with no display, network,
hardware, authority or wall-clock scheduling. Times are vessel milliseconds.
"""

import argparse
import gzip
import json
from pathlib import Path
import subprocess
from hashlib import sha256

from . import envelope, voyages as v

BUDGET = dict(positionM=0.001, estimateM=0.001, energyWh=1e-5, angleRad=0.0001)


def compare(site, binary):
    """Require identical decision instants, supervisory states and endpoint."""
    file = site / "cartridge.json"
    blank = site / "platform.json"
    q = json.loads(file.read_bytes())
    p = json.loads(blank.read_bytes())
    if sha256(blank.read_bytes()).hexdigest() != q["platform_sha256"]:
        raise ValueError("Mismatched platform")
    inputs = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    # The host compares the compiled model tag on each installation to
    # its loft tag. Verify both pairs independently. Never change either
    # registered artifact or accept a different numerical loft or policy.
    native_model = inputs["batch"]["config"]["loft"]["fingerprint"]
    published_model = q["batch"]["config"]["loft"]["fingerprint"]

    def same_table(a, b):
        return {k: v for k, v in a.items() if k != "fingerprint"} == {
            k: v for k, v in b.items() if k != "fingerprint"
        }

    if not (
        same_table(q["batch"]["config"]["loft"], inputs["batch"]["config"]["loft"])
        and {k: value for k, value in q["batch"]["config"].items() if k != "loft"}
        == {k: value for k, value in inputs["batch"]["config"].items() if k != "loft"}
        and {k: value for k, value in q["batch"].items() if k != "config"}
        == {k: value for k, value in inputs["batch"].items() if k != "config"}
    ):
        raise ValueError("Different departure batch")
    frozen = json.loads(v.MANIFEST.read_bytes())
    if v.frozen(binary) != frozen:
        raise ValueError("Unregistered release")
    captures = {tag: envelope.read(tag)["results"] for tag in ("sensors", "replay")}
    trial = []
    expected = []
    host_jobs = []
    plan = v.protocol()
    for tag, weather in (
        ("replay", "installed"),
        ("sensors", "nominal"),
        ("sensors", "calm"),
    ):
        for platform in (False, True):
            source = plan["development"]
            name = source["site"]
            pack = p if platform else q
            origin = inputs["jobs"][name]
            ref = (v.kit.blank_job if platform else v.kit.screen_job)(origin)
            released = pack["jobs"][name]
            if (
                released["integrated"]["fingerprint"] != published_model
                or ref["integrated"]["fingerprint"] != native_model
                or not same_table(released["integrated"], ref["integrated"])
                or {k: x for k, x in released.items() if k != "integrated"}
                != {k: x for k, x in ref.items() if k != "integrated"}
            ):
                keys = sorted(
                    k for k, val in ref.items() if pack["jobs"][name].get(k) != val
                )
                raise ValueError("Different departure profile", name, platform, keys)
            case, j = v._case(
                inputs, plan, name, source["seeds"][0], platform, weather, [40, 0], 0
            )
            match = next(r for r in captures[tag] if r["case"] == case)
            report = match["result"]
            if report["stage"] != "voyage":
                raise ValueError("Choose an admitted departure")
            j["scenario"]["end"] = match["departure"]
            j["reach"]["region"]["target"] = [match["departure"], 0]
            j["integrated"] = released["integrated"]
            host_jobs.append(dict(j))
            goal = j.pop("sortie")
            payload = json.dumps(
                q["batch"] | dict(jobs=[j], workers=1),
                separators=(",", ":"),
                allow_nan=False,
            )
            trial.append(
                dict(
                    case=case,
                    input=payload,
                    sha256=sha256(payload.encode()).hexdigest(),
                    goal=goal,
                    points=report["points"],
                )
            )
            m = report["metrics"]
            expected.append(
                dict(
                    ms=m["time_ms"],
                    terminal=m["terminal"],
                    fault=m["fault"],
                    requestMs=m["request_ms"],
                )
            )
    # Re-run the published input pack with the same native pilot. Preserve
    # source tags separately and fail if any original control point changes.
    host = v.solve(binary, q["batch"] | dict(workers=6), host_jobs)
    for original, new in zip(trial, host, strict=True):
        if original["points"] != new["points"]:
            raise ValueError(
                "Published source metadata changed the host calculation",
                original["case"],
            )
    draft = v.WORK / "parity.json"
    v._store(draft, dict(jobs=trial))
    adapter = Path(__file__).with_suffix(".mjs")
    outputs = json.loads(
        subprocess.check_output(["node", str(adapter), str(site), str(draft)])
    )
    ref = json.loads(v.MANIFEST.read_bytes())
    outputs.update(
        native=ref["rustSha256"],
        registeredModel=native_model,
        releasedModel=published_model,
        identicalReferenceFrames=True,
        budget=BUDGET,
        artifacts={a.name: v.digest(a) for a in (file, blank, Path(__file__), adapter)},
    )
    for result, goal, row in zip(outputs["runs"], expected, trial, strict=True):
        result["expected"] = goal
        result["pass"] = (
            result["end"] == goal
            and result["frames"] == len(row["points"])
            and not result["mismatches"]
            and all(result["maxAbs"][k] <= value for k, value in BUDGET.items())
        )
        print(
            result["case"]["profile"],
            result["case"]["weather"],
            result["pass"],
            result["frames"],
            result["firstMismatch"],
            result["maxAbs"],
        )
    v._store(v.DIR / "parity.json", outputs)
    if not all(r["pass"] for r in outputs["runs"]):
        raise ValueError("Host and WebAssembly decision trace differs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    arg = parser.parse_args()
    compare(arg.simulation, arg.binary)
