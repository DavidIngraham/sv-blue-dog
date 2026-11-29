"""Author immutable archive observations using the pinned native model editor.

The production decoder supplies only raw observations. This script authors
cohesive evidence packages; it supplies no engineering acceptance expressions.
"""

import argparse
import json
import math

from authoring import package
from tools.boat_analysis.evidence.archive_observations import projections

BOOLEAN_COLUMNS = {
    "energyConstraintsEnforced",
    "constrainedAttemptFeasible",
    "sameBaselineOutcome",
}
STRING_COLUMNS = {
    "designNames",
    "scenarioNames",
    "stageNames",
    "outcomes",
    "causes",
    "groups",
    "outcomeNames",
    "nominalNames",
    "diagnosticStates",
    "wingState",
}


def literal(value):
    """Encode JSON primitive observations as native literals, preserving absence."""
    if value is None:
        return "()"
    if isinstance(value, list):
        return "(" + ", ".join(literal(item) for item in value) + ")"
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if not math.isfinite(value):
        raise ValueError(
            "Nonfinite archive observation requires an explicit missing-data binding"
        )
    return repr(value)


def field_type(name, value):
    """Retain primitive column types, including empty Boolean/string columns."""
    sample = value[0] if isinstance(value, list) and value else value
    if name in BOOLEAN_COLUMNS or isinstance(sample, bool):
        return "Boolean"
    if name in STRING_COLUMNS or isinstance(sample, str):
        return "String"
    return "Integer" if isinstance(sample, int) else "Real"


def author(record):
    """Write one independently sourced evidence package through native authoring."""

    def build(editor, root):
        editor.add_documentation(
            root,
            f"Immutable historical observations from {record.source}, SHA256 {record.sha256}. Native cases evaluate these observations separately from current IC-01 inputs. No new solve, qualification or physical acceptance is asserted.",
            replace=True,
        )
        editor.add_member(
            root,
            "attribute",
            "sourceRecord",
            type="String",
            value=json.dumps(record.source),
        )
        editor.add_member(
            root,
            "attribute",
            "sourceSha256",
            type="String",
            value=json.dumps(record.sha256),
        )
        owners = {""}
        for node, values in record.nodes.items():
            parent = ""
            for component in node.split("/"):
                path = "/".join(filter(None, (parent, component)))
                if path not in owners:
                    owner = root + ("::" + parent.replace("/", "::") if parent else "")
                    editor.add_member(owner, "part", component)
                    owners.add(path)
                parent = path
            owner = root + "::" + node.replace("/", "::")
            for name, value in values.items():
                options = (
                    {"multiplicity": "[*] ordered nonunique"}
                    if isinstance(value, list) or value is None
                    else {}
                )
                editor.add_member(
                    owner,
                    "attribute",
                    name,
                    type=field_type(name, value),
                    value=literal(value),
                    **options,
                )

    package(
        record.name + ".sysml", record.namespace, build, folder="evidence/validation"
    )


def extend_diagnostics():
    """Expose parallel raw diagnostic coordinates on existing archive projections."""
    from navigation_observation_migration import edit

    for record in projections():
        if not record.name.endswith("-pitch-observations"):
            continue

        def configure(editor, record=record):
            for name, value in record.nodes["record"].items():
                if name.startswith("diagnostic"):
                    editor.add_member(
                        record.namespace + "::record",
                        "attribute",
                        name,
                        type=field_type(name, value),
                        value=literal(value),
                        multiplicity="[*] ordered nonunique",
                    )

        edit(record.namespace, configure)
        print("Extended", record.name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Author one exact projection name")
    selected = parser.parse_args().only
    for record in projections():
        if selected is None or record.name == selected:
            author(record)
