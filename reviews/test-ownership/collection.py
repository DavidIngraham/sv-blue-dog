"""Record actual pytest cases and fixture dependencies for ownership reconciliation.

Load with ``-p reviews.test-ownership.collection`` and set
``BLUEDOG_OWNERSHIP_COLLECTION`` to a JSON output path. This plugin observes
collection only; it does not execute tests, alter selection or supply verdicts.
Imported review checks retain both their collected node ID and source identity.
"""

import inspect
import hashlib
import json
import os
from pathlib import Path


def pytest_collection_finish(session):
    """Preserve parameterized identities and resolved fixture source locations."""
    output = os.environ.get("BLUEDOG_OWNERSHIP_COLLECTION")
    if not output:
        return
    root = Path(__file__).resolve().parents[2]

    def identity(function):
        path = inspect.getsourcefile(function)
        if not path:
            return None
        path = Path(path).resolve()
        if not path.is_relative_to(root):
            return None
        return (
            path.relative_to(root).as_posix()
            + "::"
            + function.__qualname__.replace(".", "::")
        )

    rows = []
    for item in session.items:
        function = getattr(item, "obj", None)
        fixtures = {}
        info = getattr(item, "_fixtureinfo", None)
        if info:
            fixtures = {
                name: [identity(definition.func) for definition in definitions]
                for name, definitions in info.name2fixturedefs.items()
            }
        rows.append(
            {
                "nodeid": item.nodeid,
                "definition": identity(function) if function else None,
                "fixtures": fixtures,
            }
        )
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Fingerprint the complete static inventory, including helpers and fixtures
    # that need not have their own collected test node.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "ownership_inventory", Path(__file__).with_name("inventory.py")
    )
    inventory = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inventory)
    names = {identity.split("::", 1)[0] for identity in inventory.scan()}
    names.update(
        path.relative_to(root).as_posix() for path in (root / "models").rglob("*.sysml")
    )
    receipt = {
        "cases": rows,
        "sourceHashes": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in sorted(names)
        },
    }
    destination.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
