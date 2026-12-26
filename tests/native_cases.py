"""Native model inventory and CLI display helpers for the active project."""

from tools.boat_analysis.model.runtime import ROOT, source_files

MODELS = source_files()


def scalar_display(text):
    """Read a singleton CLI display at a scalar assertion boundary."""
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1]
        if inner and "," not in inner and not inner.startswith("["):
            return inner
    return text
