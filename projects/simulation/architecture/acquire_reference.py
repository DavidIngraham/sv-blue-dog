"""Acquire public foiling-simulator resources without incorporating their code.

Run from the repository root with Python Playwright installed and a permitted
Chromium runtime. The capture saves only same-site static application resources;
analytics, leaderboards, cookies, storage and browser profiles are excluded.
Outputs are private investigation inputs under build/analysis, not reusable or
redistributable implementation code. Every response has URL/time/hash provenance.
No successful capture implies an application or asset license.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse


ENTRY_POINTS = (
    "https://usedwatersports.com/downwind-sim",
    "https://usedwatersports.com/downwind-sim/hood-river/",
    "https://usedwatersports.com/downwind-sim/hawaii/",
)
ROOT = Path(__file__).resolve().parents[3]


def retained_resource(url, content_type):
    """Select static same-site resources, excluding APIs and analytics."""
    parsed = urlparse(url)
    return (
        parsed.hostname == "usedwatersports.com"
        and parsed.path.startswith("/downwind-sim")
        and "/api/" not in parsed.path
        and not parsed.query
        and any(
            marker in content_type
            for marker in (
                "javascript",
                "text/html",
                "text/css",
                "application/json",
                "application/wasm",
                "model/gltf",
                "application/octet-stream",
            )
        )
    )


def main():
    """Capture a fresh isolated browser's responses and retain a failure ledger."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "build/analysis/foiling-reference"
    )
    parser.add_argument("--executable", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = dict(
        startedAt=datetime.now(timezone.utc).isoformat(),
        entryPoints=list(ENTRY_POINTS),
        license="Unestablished: investigation only; no incorporation rights",
        resources=[],
        failures=[],
    )
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            options = dict(headless=True)
            if args.executable:
                options["executable_path"] = str(args.executable)
            browser = playwright.chromium.launch(**options)
            context = browser.new_context()
            page = context.new_page()
            observed = set()

            def retain(response):
                """Save exact response bytes after a completed same-site load."""
                mime = response.headers.get("content-type", "")
                if response.url in observed or not retained_resource(response.url, mime):
                    return
                observed.add(response.url)
                try:
                    data = response.body()
                    digest = hashlib.sha256(data).hexdigest()
                    name = Path(urlparse(response.url).path).name or "index.html"
                    target = args.output / (digest[:16] + "-" + name)
                    target.write_bytes(data)
                    manifest["resources"].append(
                        dict(
                            url=response.url,
                            status=response.status,
                            contentType=mime,
                            receivedAt=datetime.now(timezone.utc).isoformat(),
                            sha256=digest,
                            bytes=len(data),
                            file=target.name,
                        )
                    )
                except Exception as error:
                    manifest["failures"].append(dict(url=response.url, error=str(error)))

            page.on("response", retain)
            for url in ENTRY_POINTS:
                try:
                    page.goto(url, wait_until="networkidle", timeout=45000)
                except Exception as error:
                    manifest["failures"].append(dict(url=url, error=str(error)))
            context.close()
            browser.close()
    except Exception as error:
        manifest["failures"].append(dict(stage="browser setup", error=str(error)))
    finally:
        manifest["finishedAt"] = datetime.now(timezone.utc).isoformat()
        (args.output / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    print(
        json.dumps(
            dict(
                captured=len(manifest["resources"]),
                failures=len(manifest["failures"]),
                output=str(args.output),
            )
        )
    )
    return int(not manifest["resources"])


if __name__ == "__main__":
    raise SystemExit(main())
