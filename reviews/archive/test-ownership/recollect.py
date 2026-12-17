"""Collect every current Python test source found by the ownership inventory.

This includes package, experiment and review tests outside the project's default
pytest paths. The collection plugin records parameterized identities, resolved
fixtures and source fingerprints. Collection does not execute test procedures.
"""

import argparse
import os
from pathlib import Path

import pytest

from inventory import scan


def main():
    """Collect a fresh dynamic source list and write a reconciliation receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sources = sorted(
        {
            name.split("::", 1)[0]
            for name, row in scan().items()
            if row["kind"] == "test"
        }
    )
    if not sources:
        raise ValueError("No maintained Python test sources were inventoried")
    previous = os.environ.get("BLUEDOG_OWNERSHIP_COLLECTION")
    os.environ["BLUEDOG_OWNERSHIP_COLLECTION"] = str(args.output.resolve())
    try:
        return pytest.main(
            [
                "--collect-only",
                "-q",
                "-p",
                "reviews.test-ownership.collection",
                *sources,
            ]
        )
    finally:
        if previous is None:
            os.environ.pop("BLUEDOG_OWNERSHIP_COLLECTION", None)
        else:
            os.environ["BLUEDOG_OWNERSHIP_COLLECTION"] = previous


if __name__ == "__main__":
    raise SystemExit(main())
