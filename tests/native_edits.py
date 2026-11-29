"""Isolated native model edits and explicit single-site source mutations for tests."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots


def edit_sources(sources, configure, *, owner):
    """Edit one native owning document, retaining cross-file references.

    The pinned Python editor targets the first parsed document. Resolve that
    document from native roots and put it first for this isolated edit; preserve
    the caller's source order in the returned snapshot. Operations may refer to
    any loaded source, and native rename/delete results may rewrite other files.
    """
    sources = source_snapshots(sources)
    model = parse_model(sources, strict=True)
    document = _document_for(model, owner)
    ordered = tuple(s for s in sources if s[0] == document) + tuple(
        s for s in sources if s[0] != document
    )
    model = parse_model(ordered, strict=True)
    editor = model.edit()
    configure(editor)
    result = editor.apply()
    rewritten = {document.name: document.content for document in result.documents}
    if not rewritten:
        if len(sources) != 1:
            raise AssertionError("Native edit returned no document identities")
        rewritten = {sources[0][0]: result.content}
    assert set(rewritten) <= {path for path, _ in sources}
    changed = tuple((path, rewritten.get(path, text)) for path, text in sources)
    assert changed != sources, "Negative control must alter its intended model"
    return changed


def _document_for(model, target):
    owners = [
        name
        for name, root in zip(model.documents, model.roots, strict=True)
        for element in root.children()
        if target == element.id or target.startswith(element.id + "::")
    ]
    assert len(owners) == 1, (target, owners)
    return owners[0]


def set_values(sources, bindings):
    """Apply native value edits grouped by their owning source document."""
    sources = source_snapshots(sources)
    model = parse_model(sources, strict=True)
    groups = {}
    for target, expression in bindings.items():
        groups.setdefault(_document_for(model, target), {})[target] = expression
    for group in groups.values():

        def configure(editor):
            for target, expression in group.items():
                editor.set_value(target, expression)

        sources = edit_sources(sources, configure, owner=next(iter(group)))
    return sources


def delete_symbols(sources, *identities):
    """Delete native declarations from isolated source snapshots in order."""
    for identity in identities:

        def configure(editor):
            editor.delete(identity)

        sources = edit_sources(sources, configure, owner=identity)
    return sources


def replace_unique(sources, old, new):
    """Retain narrow expression controls that have exactly one authored site."""
    sources = tuple(sources)
    assert old != new
    assert sum(text.count(old) for _, text in sources) == 1
    return tuple((path, text.replace(old, new)) for path, text in sources)
