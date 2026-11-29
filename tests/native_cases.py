"""Native model regression helpers; publication builds use tools.publishing."""

from tools.boat_analysis.model.runtime import ROOT, source_files, native as execute
from markdown_it import MarkdownIt

MODELS = source_files()


def native(*args, models=None):
    files = tuple(models) if models is not None else MODELS
    if not any(
        arg in ("-render", "-render-document", "-render-documents") for arg in args
    ):
        return execute(*args, models=files)
    args = (*args, "-render-show", "qualifiers,typings")
    views = ROOT / ".tools/regression-inline-views.sysml"
    bodies = [
        token.content
        for path in sorted((ROOT / "docs").rglob("*.md"))
        for token in MarkdownIt().parse(path.read_text(encoding="utf-8"))
        if token.type == "fence" and token.info.startswith("sysml-view ")
    ]
    views.parent.mkdir(exist_ok=True)
    views.write_text("\n".join(bodies), encoding="utf-8")
    return execute(
        *args,
        models=(
            *files,
            ROOT / "tools/publishing/reference.sysml",
            ROOT / "tests/tooling/fixtures/regression-views.sysml",
            views,
        ),
    )


def native_graph():
    return native("-render", "BlueDogViews::requirements", "-render-form", "dot")


def native_register():
    return native("-render-document", "BlueDogDocuments::RequirementsRegister")


def scalar_display(text):
    """Read a singleton CLI display at a scalar assertion boundary."""
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1]
        if inner and "," not in inner and not inner.startswith("["):
            return inner
    return text
