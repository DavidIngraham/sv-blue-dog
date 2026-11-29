"""Measure tracked migration changes against HEAD, including formatting impact.

Run from the repository root. Output is JSON on stdout; review artifacts and
generated files are excluded. Positive netRemoved means fewer physical lines.
Python baselines are also formatted with the repository's pinned Ruff so that
normalizedNetRemoved separates existing formatting expansion from the refactor.
"""

import hashlib
import json
from pathlib import Path
import subprocess


def command(arguments, source=None):
    """Return checked UTF-8 subprocess output, optionally piping source text."""
    return subprocess.run(
        arguments,
        input=source,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
    ).stdout


def main():
    """Print per-file and aggregate physical and same-format line counts."""
    files = []
    for name in command(["git", "diff", "--name-only", "HEAD"]).splitlines():
        path = Path(name)
        if path.suffix not in {".py", ".sysml", ".json", ".md"}:
            continue
        before = command(["git", "show", "HEAD:" + name])
        after = path.read_text(encoding="utf-8") if path.exists() else ""
        formatted = before
        if path.suffix == ".py":
            formatted = command(
                [
                    "uvx",
                    "--from",
                    "ruff==0.17.6",
                    "ruff",
                    "format",
                    "--stdin-filename",
                    name,
                    "-",
                ],
                before,
            )
        files.append(
            dict(
                path=name,
                before=len(before.splitlines()),
                after=len(after.splitlines()),
                formattedBaseline=len(formatted.splitlines()),
                netRemoved=len(before.splitlines()) - len(after.splitlines()),
                normalizedNetRemoved=len(formatted.splitlines())
                - len(after.splitlines()),
                sha256=hashlib.sha256(after.encode("utf-8")).hexdigest(),
            )
        )
    groups = {}
    for group, suffixes in {
        "sourceAndTests": {".py", ".sysml", ".json"},
        "documentation": {".md"},
        "python": {".py"},
        "sysml": {".sysml"},
        "json": {".json"},
    }.items():
        rows = [row for row in files if Path(row["path"]).suffix in suffixes]
        groups[group] = {
            key: sum(row[key] for row in rows)
            for key in (
                "before",
                "after",
                "formattedBaseline",
                "netRemoved",
                "normalizedNetRemoved",
            )
        }
    print(
        json.dumps(
            dict(
                baseline=command(["git", "rev-parse", "HEAD"]).strip(),
                formatter="ruff 0.17.6",
                scope="Tracked changed source/test files; review artifacts excluded",
                files=files,
                groups=groups,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
