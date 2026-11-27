"""Stock v0.13.0 execution and portable failure-tree publication."""
import atexit
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess

from tools.boat_analysis.model.install import binary_path, profile_pin
from .library import files as library_files
from .graph import render
from .syntax import declared_references

PROFILE = "failure-analysis"


def sources(paths):
    return tuple((str(path), Path(path).read_text(encoding="utf-8"))
                 for path in dict.fromkeys((*library_files(), *paths)))


@lru_cache(maxsize=1)
def connection():
    import opensysml
    previous = os.environ.get("OPENSYSML_BINARY")
    os.environ["OPENSYSML_BINARY"] = str(binary_path("sysml-grpc", PROFILE))
    try:
        client = opensysml.connect(version=profile_pin(PROFILE)["version"],
            require_capabilities=("parse_sources", "case_evaluations", "document_query", "element_properties"))
    finally:
        if previous is None:
            os.environ.pop("OPENSYSML_BINARY", None)
        else:
            os.environ["OPENSYSML_BINARY"] = previous
    atexit.register(client.close)
    return client


@lru_cache(maxsize=2)
def _model(snapshot):
    return connection().parse_sources(snapshot, strict=True)


def load_model(paths):
    return _model(sources(paths))


@lru_cache(maxsize=2)
def _references(snapshot):
    return declared_references(snapshot, binary_path("sysml-lsp", PROFILE))


def render_view(paths, name, direction="BT"):
    snapshot = sources(paths)
    return render(_model(snapshot), name, _references(snapshot), direction)


def native(*arguments, models):
    result = subprocess.run([str(binary_path(profile=PROFILE)),
        *map(str, dict.fromkeys((*library_files(), *models))), *map(str, arguments)],
        capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Stock OpenSysML exited {result.returncode}:\n{result.stdout}\n{result.stderr}")
    return result.stdout


# A standard DocumentQueries Image carries an explicit companion URI. This
# substitution is publication plumbing, never a fallback for native diagrams.
IMAGE = re.compile(r"!\[[^\]\n]*\]\(failure-analysis:([A-Za-z_]\w*(?:::[A-Za-z_]\w*)+)\)")


def render_images(markdown, paths):
    def replace(match):
        drawing = render_view(paths, match[1])
        notices = "".join("\n> " + notice + "\n" for notice in drawing.notices)
        return "```mermaid\n%% " + match[1] + " (portable Failure Analysis companion)\n" + drawing.mermaid() + "```\n" + notices
    result = IMAGE.sub(replace, markdown)
    if "failure-analysis:" in result:
        raise ValueError("Unresolved failure-analysis companion image")
    return result
