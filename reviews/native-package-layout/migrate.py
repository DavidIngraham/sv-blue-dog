"""Review-only source migration using pinned OpenSysML ownership and source ranges.

Run from the matching Python environment. The native document outline supplies
all declaration boundaries; this script does not parse SysML. Snapshots and
intermediate reports belong under build/analysis/native-package-layout.
"""

import argparse
import json
from pathlib import Path
import re
import select
import subprocess
import textwrap

from tools.boat_analysis.model.install import REVISION, binary_path


class NativeWorkspace:
    """Private pinned MCP transport; never connects to the desktop's other pin."""

    def __init__(self, root):
        identity = subprocess.check_output(
            [str(binary_path("sysml-mcp")), "-version"], text=True
        )
        if REVISION not in identity:
            raise ValueError(identity)
        self.process = subprocess.Popen(
            [str(binary_path("sysml-mcp")), "-root", str(root)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
        self.sequence = 0
        self.rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "native-package-layout", "version": "1"},
            },
        )
        self.process.stdin.write(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized",
                }
            )
            + "\n"
        )
        self.process.stdin.flush()

    def rpc(self, method, params):
        """Return the matching JSON-RPC result or raise on refusal or timeout."""
        self.sequence += 1
        self.process.stdin.write(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": self.sequence,
                    "method": method,
                    "params": params,
                }
            )
            + "\n"
        )
        self.process.stdin.flush()
        while True:
            if not select.select([self.process.stdout], [], [], 60)[0]:
                raise TimeoutError(method)
            response = json.loads(self.process.stdout.readline())
            if response.get("id") == self.sequence:
                if "error" in response:
                    raise RuntimeError(response)
                return response["result"]

    def call(self, name, **arguments):
        """Call a native MCP tool and return its structured payload."""
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(result)
        return result.get("structuredContent") or json.loads(
            result["content"][0]["text"]
        )

    def close(self):
        """Terminate only this helper's private native MCP process."""
        self.process.terminate()
        self.process.wait(timeout=10)


def packages(symbols, owner=""):
    """Yield the native package tree, without inferring ownership from text."""
    for symbol in symbols:
        if symbol["kind"] != "Package":
            continue
        identity = "::".join(filter(None, [owner, symbol["name"]]))
        yield identity, symbol
        yield from packages(symbol.get("children", []), identity)


def kebab(name):
    """Convert a native declaration's name into the chosen filename spelling."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name).lower()


def split_sources(root):
    """Move native-outlined declarations; retain a reviewable identity/path map.

    The input snapshots and outlines must have been captured before this pass.
    Explicit requirement partitions refer to native member names. All text edits
    are bounded by native ranges or exact identity strings, never brace scanning.
    """
    if not all(
        (root / name).is_file()
        for name in ("models/blue-dog.sysml", "models/libraries/analysis.sysml")
    ):
        raise ValueError("Extraction requires the original unsplit source files")
    output = root / "build/analysis/native-package-layout"
    trees = {}
    sources = {}
    for stem in ("blue-dog", "analysis"):
        sources[stem] = (output / f"{stem}-before.sysml").read_text()
        trees[stem] = dict(
            packages(
                json.loads((output / f"{stem}-outline.json").read_text())["symbols"]
            )
        )
    plans = {}
    identities = {}

    def add(old, new, path, *, parent=None, members=None):
        plans[old] = {
            "old": old,
            "new": new,
            "path": "models/" + path,
            "parent": parent,
            "members": members,
        }
        identities[old] = new

    add("BlueDog", "BlueDog", "project.sysml")
    for old, new, path in [
        ("Mission", "BlueDogMission", "missions/mission.sysml"),
        ("Requirements", "BlueDogRequirements", "vehicle/requirements/mission.sysml"),
        ("Architecture", "BlueDogArchitecture", "vehicle/architecture/system.sysml"),
        ("Behavior", "BlueDogBehavior", "vehicle/behavior/mission-policy.sysml"),
        ("Configurations", "BlueDogConfigurations", "configurations/common.sysml"),
        ("Decisions", "BlueDogDecisions", "vehicle/decisions/design.sysml"),
        ("Method", "BlueDogMethod", "vehicle/architecture/operational-scenarios.sysml"),
        ("Goals", "BlueDogGoals", "missions/goals.sysml"),
    ]:
        add("BlueDog::" + old, new, path)
    areas = [
        ("BlueDog::Architecture", "BlueDogArchitecture", "vehicle/architecture"),
        ("BlueDog::Analyses", "BlueDogAnalysis", "analyses"),
        ("BlueDog::Configurations", "BlueDogConfiguration", "configurations"),
        ("BlueDog::Verification", "BlueDogVerification", "vehicle/verification"),
        (
            "BlueDog::Verification::Regression",
            "BlueDogRegression",
            "vehicle/verification/regression",
        ),
        ("BlueDog::Evidence", "BlueDogEvidence", "evidence"),
    ]
    for owner, prefix, folder in areas:
        for child in trees["blue-dog"][owner].get("children", []):
            if child["kind"] == "Package":
                name = child["name"]
                add(
                    owner + "::" + name,
                    prefix + name,
                    folder + "/" + kebab(name) + ".sysml",
                )
    # Shared regression metadata and the native discovery query live together.
    plans["BlueDog::Verification::Regression"]["new"] = "BlueDogRegression"
    plans["BlueDog::Verification::Regression"]["path"] = (
        "models/vehicle/verification/regression/contracts.sysml"
    )
    identities["BlueDog::Verification::Regression"] = "BlueDogRegression"
    for child in ("AvoidanceFailures", "DFMEA"):
        add(
            "BlueDog::Analyses::Safety::" + child,
            "BlueDogAnalysisSafety" + child,
            "analyses/safety/" + kebab(child) + ".sysml",
        )
    add(
        "BlueDog::Requirements::Structure",
        "BlueDogRequirementsStructure",
        "vehicle/requirements/structure.sysml",
    )
    add(
        "BlueDog::Requirements::Basis",
        "BlueDogRequirementsBasis",
        "vehicle/requirements/basis.sysml",
    )

    def partition(owner, boundaries):
        children = [
            s
            for s in trees["blue-dog"][owner].get("children", [])
            if s["kind"] != "Package"
        ]
        names = [s["name"] for s in children]
        for index, (first, new, filename) in enumerate(boundaries):
            start = names.index(first)
            stop = (
                names.index(boundaries[index + 1][0])
                if index + 1 < len(boundaries)
                else len(children)
            )
            selected = children[start:stop]
            old = owner + "#" + new
            add(
                old,
                new,
                "vehicle/requirements/" + filename + ".sysml",
                parent=owner,
                members=selected,
            )
            del identities[old]
            for symbol in selected:
                identities[owner + "::" + symbol["name"]] = new + "::" + symbol["name"]

    partition(
        "BlueDog::Requirements",
        [
            ("GorgeEnvironment", "BlueDogRequirementsEnvironment", "environment"),
            ("NavigationAvailability", "BlueDogRequirementsOperation", "operation"),
            ("SoloTransport", "BlueDogRequirementsHandling", "handling"),
            ("TrafficTracking", "BlueDogRequirementsSafety", "safety"),
            (
                "TelemetryDisplayContent",
                "BlueDogRequirementsCommunications",
                "communications",
            ),
            (
                "VisibilityNavigationCapability",
                "BlueDogRequirementsSurvival",
                "survival",
            ),
            ("SustainedEnergyFeasibility", "BlueDogRequirementsEnergy", "energy"),
            ("CruisePerformance", "BlueDogRequirementsPerformance", "performance"),
            ("WindObservation", "BlueDogRequirementsWind", "wind"),
        ],
    )
    partition(
        "BlueDog::Requirements::Basis",
        [
            (
                "decisionLiftMass",
                "BlueDogOperationalAllocations",
                "operational-allocations",
            ),
            (
                "decisionGorgeWind",
                "BlueDogEnvironmentalAllocations",
                "environmental-allocations",
            ),
        ],
    )
    for old, symbol in trees["analysis"].items():
        if any(c["kind"] == "Package" for c in symbol.get("children", [])):
            continue
        pieces = old.split("::")[1:]
        add(
            old,
            "".join(pieces) + "Calculations",
            "libraries/" + "/".join(kebab(p) for p in pieces) + ".sysml",
        )

    # Empty organizational containers have no executable declarations to retain.
    removed = {"BlueDog::Analyses", "BlueDog::Verification", "BlueDog::Evidence"}
    source_blocks = {}
    for old, plan in plans.items():
        stem = "analysis" if old.startswith("Analysis::") else "blue-dog"
        tree = trees[stem]
        source = sources[stem]
        lines = source.splitlines(keepends=True)
        symbol = tree[plan["parent"] or old]
        first = symbol["range"]["start"]["line"] - 1
        last = symbol["range"]["end"]["line"]
        if plan["members"]:
            first = plan["members"][0]["range"]["start"]["line"] - 1
            last = plan["members"][-1]["range"]["end"]["line"]
            body = textwrap.dedent("".join(lines[first:last]))
            text = (
                "package "
                + plan["new"]
                + " {\n"
                + textwrap.indent(body, "    ")
                + "}\n"
            )
        else:
            exclusions = []
            for child_id, child in tree.items():
                if (
                    child_id != old
                    and child_id.startswith(old + "::")
                    and (child_id in plans or child_id in removed)
                ):
                    exclusions.append(
                        (
                            child["range"]["start"]["line"] - 1,
                            child["range"]["end"]["line"],
                        )
                    )
            for other in plans.values():
                if other["parent"] == old:
                    exclusions.append(
                        (
                            other["members"][0]["range"]["start"]["line"] - 1,
                            other["members"][-1]["range"]["end"]["line"],
                        )
                    )
            kept = [
                line
                for i, line in enumerate(lines[first:last], first)
                if not any(a <= i < b for a, b in exclusions)
            ]
            text = textwrap.dedent("".join(kept))
            text = text.replace(
                "package " + symbol["name"] + " {", "package " + plan["new"] + " {", 1
            )
        # Restore lexical imports from enclosing namespaces whose members remain.
        imports = []
        owner = plan["parent"] or old.rsplit("::", 1)[0]
        while "::" in owner:
            if owner in plans:
                imports.append("    private import " + plans[owner]["new"] + "::*;\n")
            owner = owner.rsplit("::", 1)[0]
        if old.startswith("BlueDog::Requirements"):
            imports += [
                "    private import " + n + "::*;\n"
                for n in (
                    "RequirementDerivation",
                    "ScalarValues",
                    "ISQ",
                    "SI",
                    "GorgeChallenge",
                    "BlueDogGoals",
                )
            ]
            imports.append("    private import ModelingMetadata::refinement;\n")
        text = text.replace("{\n", "{\n" + "".join(dict.fromkeys(imports)), 1)
        text = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", text)
        source_blocks[old] = text

    replacements = re.compile(
        r"(?<![\w])(?:"
        + "|".join(
            re.escape(k)
            for k in sorted(identities, key=len, reverse=True)
            if k != "BlueDog"
        )
        + r")(?![\w])"
    )

    def rewrite(text):
        return replacements.sub(lambda m: identities[m.group()], text)

    # Snapshot every maintained text file before changing its identity references.
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
    ).split(b"\0")
    suffixes = {
        ".sysml",
        ".kerml",
        ".py",
        ".md",
        ".yaml",
        ".yml",
        ".toml",
        ".json",
        ".js",
    }
    for raw in tracked:
        if not raw:
            continue
        rel = Path(raw.decode())
        if rel.parts[0] in {"evidence", "reviews", "libraries", ".tools", "build"}:
            continue
        path = root / rel
        if not path.is_file() or path.suffix not in suffixes:
            continue
        before = path.read_text(encoding="utf-8")
        after = rewrite(before)
        if after != before:
            backup = output / "authored-before" / rel
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                backup.write_bytes(path.read_bytes())
            path.write_text(after, encoding="utf-8")
    for old, text in source_blocks.items():
        plan = plans[old]
        target = root / plan["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rewrite(text), encoding="utf-8")
    # These two exact sources were snapshotted above; no recursive cleanup.
    (root / "models/blue-dog.sysml").unlink()
    (root / "models/libraries/analysis.sysml").unlink()
    (output / "identities.json").write_text(json.dumps(identities, indent=2))
    manifest = [{k: v for k, v in p.items() if k != "members"} for p in plans.values()]
    (root / "reviews/native-package-layout/manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    print("Wrote", len(plans), "native packages; identity map in", output)


def main():
    """Capture native source ownership or apply the one-time reviewed split."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--split", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = root / "build/analysis/native-package-layout"
    output.mkdir(parents=True, exist_ok=True)
    if args.split:
        split_sources(root)
        return
    workspace = NativeWorkspace(root / "models")
    try:
        for name in ("blue-dog.sysml", "libraries/analysis.sysml"):
            source = root / "models" / name
            outline = workspace.call("document_symbols", path=name)
            target = output / (source.stem + "-outline.json")
            target.write_text(json.dumps(outline, indent=2), encoding="utf-8")
            snapshot = output / (source.stem + "-before.sysml")
            if not snapshot.exists():
                snapshot.write_bytes(source.read_bytes())
            for identity, symbol in packages(outline["symbols"]):
                span = symbol["range"]
                print(
                    identity,
                    span["start"]["line"],
                    span["end"]["line"],
                    span["end"]["line"] - span["start"]["line"] + 1,
                )
    finally:
        workspace.close()


if __name__ == "__main__":
    main()
