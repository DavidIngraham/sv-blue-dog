"""Small native-editor conveniences for this ownership review.

All parsing, member construction, symbol resolution and document edits remain
upstream OpenSysML operations. These helpers only queue authoring operations;
they neither evaluate engineering policy nor translate test verdicts.
"""

import json

from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model


def package(filename, root, build, *, folder="vehicle/verification/regression"):
    """Author one new OOSEM package, refusing to overwrite existing sources."""
    path = ROOT / "models" / folder / filename
    if path.exists():
        raise ValueError(f"Refusing to overwrite {path}")
    sources = (
        (str(path), ""),
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
    )
    editor = parse_model(sources, strict=True).edit()
    editor.add_member(
        "",
        "package",
        root,
        doc=(
            "Independent model-validation scenarios. Synthetic observations and "
            "reference expectations do not qualify a vessel or accept physical evidence."
        ),
    )
    editor.add_import(root, "ScalarValues::*", visibility="private")
    editor.add_import(
        root, "BlueDogRegressionReferenceBenchmarks::Near", visibility="private"
    )
    build(editor, root)
    result = editor.apply()
    documents = {d.name: d.content for d in result.documents}
    if set(documents) != {str(path)}:
        raise ValueError(f"Unexpected edited documents: {list(documents)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(documents[str(path)], encoding="utf-8")
    print("Authored", path.relative_to(ROOT), flush=True)


def case(editor, root, name, purpose, checks):
    """Queue an annotated analysis with nonempty native requirement objectives."""
    if not checks:
        raise ValueError("A regression case requires explicit objectives")
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {"purpose": json.dumps(purpose)},
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_objective(owner, "expected")
    for check in checks:
        editor.add_requirement_constraint(owner + "::expected", "require", check)
    return owner
