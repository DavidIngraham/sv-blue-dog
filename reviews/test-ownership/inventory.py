"""Inventory Python test ownership without interpreting SysML source.

Scan maintained Python with Python's AST, including test methods, decorators,
fixtures and helper definitions. A disposition is valid only for the reviewed
source hash. Removed tests remain in the ledger with their native replacement
identities. This inventory measures review completeness, not test execution or
engineering acceptance. Run with --check to reject unreviewed or stale entries.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LEDGER = HERE / "dispositions.json"
PURPOSE_POLICY = "engineering-purpose-2026-11-28"


def scan():
    """Return current definitions and module fixtures, keyed by stable identity."""
    command = (
        ["rg", "--files", "-g", "*.py"]
        if shutil.which("rg")
        else [
            "git",
            "ls-files",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            "*.py",
        ]
    )
    paths = subprocess.check_output(command, cwd=ROOT, text=True).splitlines()
    result = {}
    for name in sorted(set(paths)):
        path = Path(name)
        if not (ROOT / path).is_file():
            continue
        source = (ROOT / path).read_text(encoding="utf-8-sig")
        tree = ast.parse(source, filename=name)
        definitions = []
        class_values = []

        def visit(nodes, parents=()):
            for node in nodes:
                if isinstance(node, ast.ClassDef):
                    assignments = [
                        ast.get_source_segment(source, member)
                        for member in node.body
                        if isinstance(member, (ast.Assign, ast.AnnAssign))
                    ]
                    if assignments:
                        class_values.append(
                            ((*parents, node.name), "\n".join(assignments))
                        )
                    visit(node.body, (*parents, node.name))
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    definitions.append((parents, node))

        visit(tree.body)
        test_module = (
            path.name.startswith("test_")
            or path.name.endswith("_test.py")
            or path.name == "conftest.py"
            or "tests" in path.parts
            or any(n.name.startswith("test_") for _, n in definitions)
        )
        if not test_module:
            continue
        relative = path.as_posix()
        module_values = [
            ast.get_source_segment(source, node)
            for node in tree.body
            if isinstance(node, (ast.Assign, ast.AnnAssign))
        ]
        if module_values:
            text = "\n".join(module_values)
            result[relative + "::<module-values>"] = {
                "kind": "module-values",
                "sha256": hashlib.sha256(text.encode()).hexdigest(),
                "lines": len(text.splitlines()),
            }
        for parents, text in class_values:
            result[relative + "::" + "::".join((*parents, "<class-values>"))] = {
                "kind": "class-values",
                "sha256": hashlib.sha256(text.encode()).hexdigest(),
                "lines": len(text.splitlines()),
            }
        for parents, node in definitions:
            decorators = [ast.unparse(d) for d in node.decorator_list]
            start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            text = "\n".join(source.splitlines()[start - 1 : node.end_lineno])
            identity = relative + "::" + "::".join((*parents, node.name))
            result[identity] = {
                "kind": "test"
                if node.name.startswith("test_")
                else (
                    "fixture" if any("fixture" in d for d in decorators) else "helper"
                ),
                "sha256": hashlib.sha256(text.encode()).hexdigest(),
                "line": start,
                "lines": node.end_lineno - start + 1,
                "decorators": decorators,
            }
    return result


def main():
    """Write the current inventory; optionally enforce complete reviewed ownership."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--purpose",
        action="store_true",
        help="Require the replacement engineering-purpose review, including native cases",
    )
    parser.add_argument(
        "--collection", type=Path, help="Receipt from the collection plugin"
    )
    args = parser.parse_args()
    current = scan()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}
    baseline = json.loads((HERE / "baseline.json").read_text(encoding="utf-8"))[
        "definitions"
    ]
    gaps = []
    if args.purpose:
        for identity in current:
            if ledger.get(identity, {}).get("purposeReview") != PURPOSE_POLICY:
                gaps.append(identity + ": engineering purpose has not been re-reviewed")
    for identity in baseline.keys() - current.keys() - ledger.keys():
        gaps.append(
            identity + ": baseline definition disappeared without a disposition"
        )
    for identity, record in current.items():
        review = ledger.get(identity, {})
        if review.get("sha256") != record["sha256"]:
            gaps.append(identity + ": unreviewed or changed")
        elif review.get("disposition") not in {"retain", "native-orchestration"}:
            gaps.append(identity + ": unresolved migration")
        elif not review.get("reason"):
            gaps.append(identity + ": missing ownership rationale")
    for identity, review in ledger.items():
        if identity not in current and review.get("disposition") == "deleted":
            if review.get("purposeReview") == PURPOSE_POLICY and review.get("reason"):
                continue
            gaps.append(identity + ": deletion lacks an engineering-purpose review")
            continue
        if (
            identity not in current
            and review.get("disposition") == "collapsed-transport"
        ):
            # Obsolete infrastructure constants may disappear into a reviewed
            # boundary helper. Test definitions still require native replacement
            # cases; this exception cannot retire an engineering test function.
            replacement = review.get("replacement")
            target = current.get(replacement, {})
            target_review = ledger.get(replacement, {})
            if (
                baseline.get(identity, {}).get("kind") == "module-values"
                and target.get("kind") == "helper"
                and target_review.get("disposition")
                in {"retain", "native-orchestration"}
                and target_review.get("sha256") == target.get("sha256")
                and review.get("reason")
            ):
                continue
            gaps.append(
                identity
                + ": transport consolidation has no reviewed boundary replacement"
            )
            continue
        if identity not in current and (
            review.get("disposition") != "migrated" or not review.get("nativeCases")
        ):
            gaps.append(identity + ": removed without native mapping")
    assets_path = HERE / "fixture-assets.json"
    assets = (
        json.loads(assets_path.read_text(encoding="utf-8"))
        if assets_path.exists()
        else {}
    )
    # Fixture directories are maintained inputs, not a manually closed list.
    # New assets must enter the ledger even when their consumer is unchanged.
    candidates = subprocess.check_output(
        ["rg", "--files"]
        if shutil.which("rg")
        else ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    for name in candidates:
        path = Path(name)
        if "fixtures" in path.parts and path.suffix not in {".py", ".pyc", ".md"}:
            if path.as_posix() not in assets:
                gaps.append(path.as_posix() + ": fixture asset is unreviewed")
    for name, review in assets.items():
        asset = ROOT / name
        if args.purpose and review.get("purposeReview") != PURPOSE_POLICY:
            gaps.append(name + ": fixture purpose has not been re-reviewed")
        if review.get("disposition") == "retain":
            if not asset.is_file() or hashlib.sha256(
                asset.read_bytes()
            ).hexdigest() != review.get("sha256"):
                gaps.append(name + ": fixture asset is missing or changed since review")
        elif review.get("disposition") != "migrated" or not review.get("nativeCases"):
            gaps.append(name + ": fixture asset migration is unresolved")
        elif review.get("archivedAt"):
            archived = ROOT / review["archivedAt"]
            if not archived.is_file() or hashlib.sha256(
                archived.read_bytes()
            ).hexdigest() != review.get("sha256"):
                gaps.append(
                    name
                    + ": original migrated fixture provenance is missing or changed"
                )
            if asset.exists():
                gaps.append(
                    name
                    + ": superseded fixture still exists at its maintained location"
                )
    if args.collection:
        receipt = json.loads(args.collection.read_text(encoding="utf-8"))
        rows = receipt["cases"]
        collected = {row["definition"] for row in rows}
        for identity, record in current.items():
            if record["kind"] == "test" and identity not in collected:
                if not ledger.get(identity, {}).get("collectionExclusion"):
                    gaps.append(
                        identity + ": not accounted for by actual pytest collection"
                    )
        for name, digest in receipt["sourceHashes"].items():
            path = ROOT / name
            if (
                not path.is_file()
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest
            ):
                gaps.append(name + ": collection receipt is stale")
        required_sources = {identity.split("::", 1)[0] for identity in current}
        for name in required_sources - receipt["sourceHashes"].keys():
            gaps.append(name + ": source absent from collection receipt")
        native_prefix = "tests/test_model_regressions.py::test_model_regression["
        native = {
            row["nodeid"][len(native_prefix) : -1]
            for row in rows
            if row["nodeid"].startswith(native_prefix)
        }
        if not native:
            gaps.append("No native cases were collected")
        native_path = HERE / "native-dispositions.json"
        native_reviews = (
            json.loads(native_path.read_text()) if native_path.exists() else {}
        )
        if args.purpose:
            for identity in native:
                review = native_reviews.get(identity, {})
                if (
                    review.get("purposeReview") != PURPOSE_POLICY
                    or review.get("disposition") != "retain"
                    or not review.get("reason")
                ):
                    gaps.append(
                        identity + ": native engineering purpose has not been reviewed"
                    )
                elif hashlib.sha256(
                    (ROOT / review["source"]).read_text(encoding="utf-8").encode()
                ).hexdigest() != review.get("sha256"):
                    gaps.append(identity + ": native purpose review is stale")
            for identity, review in native_reviews.items():
                if identity not in native and not (
                    review.get("disposition") == "deleted"
                    and review.get("purposeReview") == PURPOSE_POLICY
                    and review.get("reason")
                ):
                    gaps.append(
                        identity + ": removed native case lacks a deletion rationale"
                    )
        for identity, review in [*ledger.items(), *assets.items()]:
            for replacement in review.get("nativeCases", []):
                if replacement not in native:
                    retirement = native_reviews.get(replacement, {})
                    if (
                        retirement.get("disposition") == "deleted"
                        and retirement.get("purposeReview") == PURPOSE_POLICY
                        and retirement.get("reason")
                    ):
                        continue
                    gaps.append(
                        identity
                        + ": native replacement was not collected: "
                        + replacement
                    )
    elif args.check:
        gaps.append("An actual pytest collection receipt is required with --check")
    report = {"definitions": current, "gaps": gaps}
    (HERE / "inventory.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    counts = {
        kind: sum(r["kind"] == kind for r in current.values())
        for kind in ("test", "fixture", "helper", "module-values", "class-values")
    }
    print(json.dumps({"counts": counts, "unresolved": len(gaps)}, indent=2))
    if args.check and gaps:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
