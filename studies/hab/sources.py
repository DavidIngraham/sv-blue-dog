"""Freeze public USGS catalog tables for a bounded HAB dataset coverage review.

Run from the repository root. Downloads only CSV tables and catalog metadata;
does not interpret toxin values, merge matrices, or infer unsampled conditions.
Original bytes and SHA-256 digests retain source identity. Existing snapshots
are read without network access unless --refresh is explicitly supplied.
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
DESTINATION = ROOT / "evidence/research/hab/2026-12-10"
CATALOGS = {
    "P1WVUCGF": "6871a0c5d4be02732f879903",
    "P96VPGH7": "6388f541d34ed907bf78e93c",
}


def snapshot(refresh: bool = False, catalog: str = "P1WVUCGF") -> None:
    """Save catalog JSON and unchanged CSV bytes; fail on any failed download."""
    for doi, identifier in CATALOGS.items():
        if catalog != "all" and doi != catalog:
            continue
        folder = DESTINATION / doi
        folder.mkdir(parents=True, exist_ok=True)
        manifest_path = folder / "manifest.json"
        if manifest_path.exists() and not refresh:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for entry in manifest["files"]:
                actual = hashlib.sha256(
                    (folder / entry["name"]).read_bytes()
                ).hexdigest()
                if actual != entry["sha256"]:
                    raise ValueError(f"Snapshot differs: {folder / entry['name']}")
            print(f"Verified {doi}: {len(manifest['files'])} files")
            continue
        url = f"https://www.sciencebase.gov/catalog/item/{identifier}?format=json"
        with urlopen(url, timeout=30) as response:
            metadata = response.read()
        catalog = json.loads(metadata)
        downloads = [("catalog.json", url, metadata)]
        for entry in catalog.get("files", []):
            if entry["name"].lower().endswith(".csv"):
                with urlopen(entry["downloadUri"], timeout=30) as response:
                    downloads.append(
                        (entry["name"], entry["downloadUri"], response.read())
                    )
        records = []
        for name, source, data in downloads:
            if Path(name).name != name:
                raise ValueError(f"Unsafe catalog filename: {name}")
            (folder / name).write_bytes(data)
            records.append(
                {
                    "name": name,
                    "url": source,
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
        manifest = {
            "doi": f"10.5066/{doi}",
            "retrievedUtc": datetime.now(timezone.utc).isoformat(),
            "scope": "Public source tables; not accepted vessel evidence or an exhaustive Columbia inventory.",
            "files": records,
        }
        manifest_path.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Saved {doi}: {len(records)} files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--catalog", choices=[*CATALOGS, "all"], default="P1WVUCGF")
    arguments = parser.parse_args()
    snapshot(arguments.refresh, arguments.catalog)
