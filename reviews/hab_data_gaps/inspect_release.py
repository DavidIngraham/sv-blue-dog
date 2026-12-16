"""Report release-local table coverage without interpreting analytical values.

The site-ID selection is explicit and preserves source strings, including
censoring and missing-value markers. UTF-8 is preferred; Windows-1252 handles
the source release's legacy taxonomy text. No coordinates are corrected.
Run after sources.py; output is JSON for inspection, not a scientific verdict.
"""

import csv
import io
import json
import sys
from contextlib import redirect_stdout

from sources import DESTINATION, snapshot


def inspect_site(site: str = "453321122201100") -> dict:
    """Return table counts and selected source rows for one exact station ID."""
    with redirect_stdout(sys.stderr):
        snapshot()
    tables = []
    for path in sorted((DESTINATION / "P1WVUCGF").glob("*.csv")):
        data = path.read_bytes()
        encoding = "utf-8-sig"
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            encoding = "cp1252"
            text = data.decode(encoding)
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
        site_fields = [
            c for c in (reader.fieldnames or []) if c in {"SITE_NO", "SITE NO"}
        ]
        if not site_fields:
            continue
        if len(site_fields) != 1:
            raise ValueError(f"Ambiguous site columns in {path.name}: {site_fields}")
        selected = [row for row in rows if row[site_fields[0]] == site]
        tables.append(
            {
                "file": path.name,
                "encoding": encoding,
                "siteColumn": site_fields[0],
                "rows": len(rows),
                "selectedRows": selected,
            }
        )
    return {
        "doi": "10.5066/P1WVUCGF",
        "site": site,
        "scope": "Exact site-ID match in this release only; no basin-wide absence inference.",
        "tables": tables,
    }


if __name__ == "__main__":
    print(json.dumps(inspect_site(), indent=2))
