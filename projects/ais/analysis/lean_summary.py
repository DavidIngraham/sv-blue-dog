"""Pool paired validation seeds, keeping the tuning corpus out of the totals."""

from pathlib import Path
import json

from .prepare import ROOT, REVISION, digest

WORK = ROOT / "build/analysis/n1"
VALIDATION = (830021, 607183)


def summarize():
    """Sum frame counts for like configurations. Reject stale or incomplete comparisons."""
    files = [WORK / f"seed-{seed}" / "acquisition.json" for seed in VALIDATION]
    reports = [json.loads(path.read_text()) for path in files]
    first = reports[0]
    rows = first["results"]
    modes = list(first["executables"])
    if "lean" not in modes or "adaptive" not in modes:
        raise ValueError("incomplete build set")
    for seed, report in zip(VALIDATION, reports):
        if report["seed"] != seed or report["runtime"] != REVISION:
            raise ValueError("wrong seed or runtime")
        if any(
            first.get(key) != report.get(key)
            for key in (
                "sources",
                "configuration",
                "fs",
                "rate",
                "trials",
                "compiler",
                "numpy",
                "scipy",
                "prior_executable_sha256",
            )
        ):
            raise ValueError("mismatched acquisition reports")
        if set(report["results"]) != set(rows) or set(report["executables"]) != set(
            modes
        ):
            raise ValueError("mismatched scenarios or builds")
        if any(
            digest(ROOT / name) != value for name, value in report["sources"].items()
        ):
            raise ValueError("stale code or RF configuration")
    results = {}
    for label, row in rows.items():
        trials = [report["results"][label] for report in reports]
        if any(t["settings"] != row["settings"] for t in trials):
            raise ValueError("different scenario settings")
        if len({t["sha256"] for t in trials}) != len(trials):
            raise ValueError("repeated input stream")
        total = results[label] = dict(
            settings=row["settings"], clips=sum(t["clips"] for t in trials)
        )
        for mode in modes:
            if any(t[mode]["duplicates"] or t[mode]["unexpected"] for t in trials):
                raise ValueError((mode, label, "unexpected output"))
            total[mode] = dict(
                pairs=sum(t[mode]["pairs"] for t in trials),
                channels=[sum(t[mode]["channels"][i] for t in trials) for i in (0, 1)],
            )
    return dict(
        seeds=VALIDATION,
        trials=first["trials"] * len(reports),
        runtime=REVISION,
        configuration=first["configuration"],
        reports={str(path.relative_to(WORK)): digest(path) for path in files},
        driver=digest(Path(__file__)),
        results=results,
    )


if __name__ == "__main__":
    summary = summarize()
    (WORK / "validation.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary["trials"], "pairs per scenario")
    for label, row in summary["results"].items():
        print(
            label,
            *(
                row[name]["pairs"]
                for name in ("before", "adaptive", "lean")
                if name in row
            ),
        )
