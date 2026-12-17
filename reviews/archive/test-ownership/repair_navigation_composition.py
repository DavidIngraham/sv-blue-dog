"""Apply the reviewed native navigation wiring correction and usage annotations.

Re-author only the migration-owned composition package through the upstream
editor. Add explicit intended-use annotations to configured regression analyses
whose native document query lacks one; inherited type annotations do not annotate
their instances. This is an authoring repair, never a runtime fallback.
"""

from collections import defaultdict
from pathlib import Path

import navigation_composition_migration as migration
from tests.native_edits import edit_sources, _document_for
from tools.boat_analysis.model.credibility_audit import native_credibility_audit
from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model


def write_changed(before, after):
    """Persist only changed project documents from a native edit result."""
    original = dict(before)
    for name, text in after:
        if name in original and original[name] != text:
            path = Path(name)
            assert path.is_relative_to(ROOT / "models"), path
            path.write_text(text, encoding="utf-8")
            print("Edited", path.relative_to(ROOT), flush=True)


def rebuild(filename, root, build):
    """Replace the reviewed generated package using native deletion and authoring."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def configure(editor):
        editor.delete(root)
        editor.add_member("", "package", root)
        editor.add_import(root, "ScalarValues::*", visibility="private")
        editor.add_import(
            root, "BlueDogRegressionReferenceBenchmarks::Near", visibility="private"
        )
        build(editor, root)

    write_changed(sources, edit_sources(sources, configure, owner=root))


def main():
    """Repair the composition, then annotate only native-reported missing uses."""
    import sys

    if "--annotations-only" not in sys.argv:
        migration.package = rebuild
        migration.main()
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    audit = native_credibility_audit(sources)
    model = parse_model(sources, strict=True)
    groups = defaultdict(list)
    for error in audit["errors"]:
        prefix = "A05 Missing/ambiguous use or limitation: "
        assert error.startswith(prefix), error
        identity = error.removeprefix(prefix)
        assert identity.startswith("BlueDogRegression"), identity
        groups[_document_for(model, identity)].append(identity)
    for identities in groups.values():

        def configure(editor):
            for identity in identities:
                annotation = (
                    "overrideUse" if "::assessment::" in identity else "scenarioUse"
                )
                editor.add_metadata(
                    identity, "BlueDogRegression::IntendedUse", name=annotation
                )

        changed = edit_sources(sources, configure, owner=identities[0])
        write_changed(sources, changed)
        sources = changed
    print(
        "Annotated", sum(map(len, groups.values())), "configured analyses", flush=True
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        for diagnostic in getattr(error, "diagnostics", ()):
            print(diagnostic, flush=True)
        raise
