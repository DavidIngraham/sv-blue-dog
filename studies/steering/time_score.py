"""Re-score the same departures at longer recording and maneuver windows."""

import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent
OUT = Path("build/analysis/timing")


def digest(path):
    """Hash executable or input bytes used by this diagnostic."""
    return sha256(path.read_bytes()).hexdigest()


def main():
    """Join replays by input digest. Earlier terminal events are absorbing."""
    baseline = ROOT / "steerage.json.gz"
    source = json.loads(gzip.decompress(baseline.read_bytes()))
    rows = {r["input"]: r for r in source["records"] if r["mode"] == "both"}
    assert len(rows) == 252
    ids = {}
    jobs = {}
    for variant in ("standard", "turn36"):
        solver = (
            source["identity"]["solver"]
            if variant == "standard"
            else digest(OUT / "turn36.wasm")
        )
        ids[variant] = dict(
            solver=solver,
            archive=digest(baseline),
            runner=digest(ROOT / "time_limits.mjs"),
            build=digest(ROOT / "turn_window.sh"),
            variant=variant,
        )
        batch = {}
        for path in OUT.glob(variant + "-*.json"):
            data = json.loads(path.read_bytes())
            assert data["runId"] == ids[variant]
            for r in data["rows"]:
                k = r["input"]
                assert k not in batch
                assert (r["originalMs"], r["original"]) == (
                    rows[k]["ms"],
                    rows[k]["terminal"],
                )
                if variant == "standard":
                    # Keep definitive stops at the original endpoint, including
                    # the delayed batch report of a physical knockdown.
                    assert (r["extended"] == k) == (r["original"] != "timeout")
                elif r["original"] == "timeout":
                    assert r["extended"] == jobs["standard"][k]["extended"]
                else:
                    assert r["extended"] != k and jobs["standard"][k]["extended"] == k
                batch[k] = r
        assert set(batch) == {
            k
            for k, r in rows.items()
            if r["terminal"] != "finish"
            and (variant == "standard" or r["terminal"] in ("Turn", "timeout"))
        }
        jobs[variant] = batch
    cases = source["scores"]["all"]
    minimum = source["grid"]["feather"]["minimumFinishes"]

    def stats(subset, seconds):
        arrived = [
            r for r in subset if r["ms"] <= seconds * 1000 and r["terminal"] == "finish"
        ]
        unresolved = sum(
            r["ms"] > seconds * 1000 or r["terminal"] == "timeout" for r in subset
        )
        draws = sorted({r["draw"] for r in subset})
        counts = [sum(r["draw"] == draw for r in arrived) for draw in draws]
        return dict(
            n=len(subset),
            finish=len(arrived),
            open=unresolved,
            stopped=len(subset) - len(arrived) - unresolved,
            draws=draws,
            counts=counts,
            passing=sum(v >= minimum for v in counts),
        )

    scores = {}
    for variant in jobs:
        full = rows | jobs["standard"] | jobs[variant]
        for seconds in [60, 90, 120, 150, 180, 240, 300]:
            t = stats(list(full.values()), seconds)
            for field in ("draws", "passing", "counts"):
                del t[field]
            t["cases"] = {
                k: stats([r for r in full.values() if r["wind"] == k], seconds)
                for k in cases
            }
            scores[f"{variant}-{seconds}"] = t
            if variant == "standard" and seconds == 150:
                for k, v in cases.items():
                    assert v["both"]["counts"] == t["cases"][k]["counts"]
            print(variant, seconds, t["finish"], t["open"], t["stopped"])
        print(Counter(r["terminal"] for r in full.values()))
    result = dict(
        identities=ids, scorer=digest(Path(__file__)), replay=jobs, scores=scores
    )
    (ROOT / "time_limits.json.gz").write_bytes(
        gzip.compress(
            json.dumps(result, separators=(",", ":"), allow_nan=False).encode(), mtime=0
        )
    )


if __name__ == "__main__":
    main()
