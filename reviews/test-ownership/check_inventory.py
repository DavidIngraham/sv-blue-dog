"""Exercise ownership-audit omissions without changing maintained model sources.

The controls require a class-only input change and a newly added or changed
non-Python fixture to remain visible even when the test function is unchanged.
Temporary probes live under build/analysis and are removed by TemporaryDirectory.
"""

from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import inventory


def main():
    """Reject fixture omissions and stale hashes, then verify a reviewed baseline."""
    with tempfile.TemporaryDirectory(dir=inventory.ROOT / "build/analysis") as name:
        directory = Path(name)
        source = directory / "test_probe.py"
        source.write_text(
            "class TestProbe:\n    value = 1\n    def test_value(self):\n        assert self.value\n",
            encoding="utf-8",
        )
        asset = directory / "fixtures/probe.json"
        asset.parent.mkdir()
        asset.write_text('{"input": 1}', encoding="utf-8")
        paths = "\n".join(
            p.relative_to(inventory.ROOT).as_posix() for p in (source, asset)
        )
        with (
            patch.object(inventory.subprocess, "check_output", return_value=paths),
            patch.object(inventory, "HERE", directory),
            patch.object(inventory, "LEDGER", directory / "dispositions.json"),
            patch("sys.argv", [__file__]),
        ):
            first = inventory.scan()
            class_key = next(
                key for key, value in first.items() if value["kind"] == "class-values"
            )
            test_key = next(
                key for key, value in first.items() if value["kind"] == "test"
            )
            source.write_text(
                source.read_text(encoding="utf-8").replace("value = 1", "value = 2"),
                encoding="utf-8",
            )
            current = inventory.scan()
            assert first[class_key]["sha256"] != current[class_key]["sha256"]
            assert first[test_key]["sha256"] == current[test_key]["sha256"]
            (directory / "baseline.json").write_text(
                '{"definitions": {}}', encoding="utf-8"
            )
            inventory.LEDGER.write_text(
                json.dumps(
                    {
                        key: {
                            "sha256": value["sha256"],
                            "disposition": "retain",
                            "reason": "Isolated audit software control.",
                        }
                        for key, value in current.items()
                    }
                ),
                encoding="utf-8",
            )

            def gaps():
                with redirect_stdout(io.StringIO()):
                    inventory.main()
                return json.loads(
                    (directory / "inventory.json").read_text(encoding="utf-8")
                )["gaps"]

            assert len(gaps()) == 1 and "fixture asset is unreviewed" in gaps()[0]
            (directory / "fixture-assets.json").write_text(
                json.dumps(
                    {
                        asset.relative_to(inventory.ROOT).as_posix(): {
                            "disposition": "retain",
                            "sha256": hashlib.sha256(asset.read_bytes()).hexdigest(),
                            "reason": "Isolated audit software control.",
                        }
                    }
                ),
                encoding="utf-8",
            )
            assert gaps() == []
            asset.write_text('{"input": 2}', encoding="utf-8")
            assert len(gaps()) == 1 and "changed since review" in gaps()[0]

            asset.write_text('{"input": 1}', encoding="utf-8")
            boundary_source = "def check_transport(value):\n    return bool(value)\n\ndef test_roundtrip():\n    assert not check_transport([])\n"
            source.write_text(
                "OLD_WARNING = 'reviewed'\n" + boundary_source, encoding="utf-8"
            )
            original = inventory.scan()
            (directory / "baseline.json").write_text(
                json.dumps({"definitions": original}), encoding="utf-8"
            )
            constants = next(
                key for key, row in original.items() if row["kind"] == "module-values"
            )
            helper = next(
                key for key, row in original.items() if row["kind"] == "helper"
            )
            test = next(key for key, row in original.items() if row["kind"] == "test")
            ledger = {
                key: dict(
                    sha256=row["sha256"],
                    disposition="retain",
                    reason="Isolated transport audit control.",
                )
                for key, row in original.items()
            }
            ledger[constants] = dict(
                sha256=original[constants]["sha256"],
                disposition="collapsed-transport",
                replacement=helper,
                reason="Obsolete infrastructure constant consolidated into a reviewed helper.",
            )
            inventory.LEDGER.write_text(json.dumps(ledger), encoding="utf-8")
            source.write_text(boundary_source, encoding="utf-8")
            assert gaps() == []
            source.write_text(
                boundary_source.split("\ndef test_roundtrip")[0], encoding="utf-8"
            )
            ledger[test] = dict(
                sha256=original[test]["sha256"],
                disposition="collapsed-transport",
                replacement=helper,
                reason="Attempted test retirement must be rejected.",
            )
            inventory.LEDGER.write_text(json.dumps(ledger), encoding="utf-8")
            assert any(
                test in gap and "no reviewed boundary replacement" in gap
                for gap in gaps()
            )
            ledger[test] = dict(
                sha256=original[test]["sha256"],
                disposition="retain",
                reason="Isolated audit control.",
            )
            inventory.LEDGER.write_text(json.dumps(ledger), encoding="utf-8")
            source.write_text(
                boundary_source.replace("bool(value)", "value is not None"),
                encoding="utf-8",
            )
            assert any(
                constants in gap and "no reviewed boundary replacement" in gap
                for gap in gaps()
            )
    print(
        "Ownership controls passed: class values, new/changed fixtures, reviewed baseline, boundary consolidation, rejected test retirement and stale replacement."
    )


if __name__ == "__main__":
    main()
