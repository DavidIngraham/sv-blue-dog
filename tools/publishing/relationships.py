"""Retain native plain dependencies omitted by OpenSysML's requirement renderer.

Only project edges from the native document query onto already-rendered nodes.
No SysML parsing or authored engineering relationships live in this adapter.
"""

import re


def diagram_nodes(body):
    """Map native node IDs to model identities, including compact-label exports."""
    saved = dict(re.findall(r"^%% source-node (n\d+) ([\w:]+)$", body, re.M))
    packages = dict(re.findall(r'(n\d+)\["`\*«package»\*\s*\*\*([\w:]+)\*\*', body))
    native = dict(re.findall(r'(n\d+)\("`[^`]*?\*\*([\w:]+) :', body, re.S))
    return packages | native | saved


def basis_links(model):
    """Read qualified plain-dependency endpoints from the native document query."""
    return [
        (client.id, supplier.id)
        for row in model.run_document_query("BlueDogDocuments::DesignBasisLinks")
        for client in row.cells[0]
        for supplier in row.cells[1]
    ]


def include_basis(diagram, links, labels=None, identities=(), native_nodes=None):
    """Add native plain-dependency links missing from a rendered requirement diagram.

    Match nodes through supplied native identities and reject incomplete identity
    maps. This supplements rendering; it does not infer new model relationships."""
    labels = (labels or {}) | dict(
        (name, rid)
        for rid, name in re.findall(r"^\*\*([A-Z]-\d+) (\w+)\*\*", diagram, re.M)
    )
    # Native diagrams omit common namespaces. Resolve their displayed suffixes
    # only against authoritative native identities, including package nodes.
    known = set(identities) | {name for name in labels if "::" in name}

    def canonical(identity):
        if identity in known:
            return identity
        matches = [name for name in known if name.endswith("::" + identity)]
        if len(matches) > 1:
            raise ValueError("Ambiguous native diagram identity: " + identity)
        return matches[0] if matches else identity

    def update(match):
        body = match[1]
        drawn = diagram_nodes(body)
        if native_nodes is not None:
            drawn_ids = set(re.findall(r"^\s*(n\d+)[(\[]", body, re.M))
            missing = drawn_ids - set(native_nodes)
            if missing:
                raise ValueError(
                    "Native rendering omitted diagram node identities: "
                    + str(sorted(missing))
                )
            drawn = {node: native_nodes[node] for node in drawn_ids}
        found = drawn.items()
        names = {}
        for node, qualified in found:
            qualified = canonical(qualified)
            if not qualified.startswith(
                (
                    "BlueDogRequirements",
                    "BlueDogGoals::",
                    "GorgeChallenge::",
                    "BlueDog::DesignIntent",
                )
            ):
                continue
            if qualified in names:
                raise ValueError("Duplicate requirement identity: " + qualified)
            names[qualified] = node
        edges = [
            f'  {names[canonical(a)]} -.->|"dependency"| {names[canonical(b)]}'
            for a, b in links
            if canonical(a) in names and canonical(b) in names
        ]
        identities = (
            [f"%% source-node {node} {qualified}" for node, qualified in drawn.items()]
            if native_nodes is not None
            else []
        )

        def compact(node):
            node_id, definition = node[1], node[3]
            qualified = canonical(
                native_nodes[node_id] if native_nodes is not None else node[2]
            )
            requirement_id = labels.get(qualified, labels.get(definition))
            if requirement_id is None:
                return node[0]
            if native_nodes is None:
                identities.append(f"%% source-node {node_id} {qualified}")
            title = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", definition)
            return f'{node_id}("`*«requirement»*\n**{requirement_id} {title}**`")'

        # Use native IDs/titles instead of repeating long qualified usage/type names.
        # Preserve the model identity for source navigation and graph checks.
        body = re.sub(
            r'(n\d+)\("`\*«requirement»\*\s*\*\*([\w:]+) : (\w+)\*\*`"\)', compact, body
        )
        body += "\n" + "\n".join(identities)
        return "```mermaid\n" + body.rstrip() + "\n" + "\n".join(edges) + "\n```"

    return re.sub(r"```mermaid\n(.*?)```", update, diagram, flags=re.S)
