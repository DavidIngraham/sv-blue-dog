"""Render an offline comparison with the recorded drive windows from encounters."""

import argparse
import csv
import json
from pathlib import Path


def render(root):
    """Embed numeric results in a local HTML page, with no runtime dependencies."""

    def read(name):
        return json.loads((root / (name + ".json")).read_text())

    with (root / "trip-windows.csv").open() as source:
        windows = list(csv.DictReader(source))
    trips = {
        r["seed"]: r["trip"] for r in read("upwind-selective")["rows"] if r["trip"]
    }
    data = dict(
        summary=read("summary"),
        gates=read("review")["gates"],
        windows=windows,
        trips=trips,
    )
    template = Path(__file__).with_name("encounters.html").read_text(encoding="utf-8")
    (root / "results.html").write_text(
        template.replace("/*DATA*/", json.dumps(data).replace("<", r"\u003c")),
        encoding="utf-8",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    render(cli.parse_args().root)
