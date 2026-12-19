"""Generic additions to stock OpenSysML; no application dependencies."""
from .dataclasses import generate_source, render_dataclasses, UnsupportedDataclassError

__all__ = ["generate_source", "render_dataclasses", "UnsupportedDataclassError"]
