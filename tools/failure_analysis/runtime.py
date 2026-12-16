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
    """Snapshot UTF-8 model sources with the verified library included once."""
    return tuple(
        (str(path), Path(path).read_text(encoding="utf-8"))
        for path in dict.fromkeys((*library_files(), *paths))
    )


@lru_cache(maxsize=1)
def connection():
    """Return the cached stock service connection with required review capabilities.

    Select the pinned binary only while connecting, restore the caller's environment,
    and register service closure for process exit."""
    import opensysml

    previous = os.environ.get("OPENSYSML_BINARY")
    os.environ["OPENSYSML_BINARY"] = str(binary_path("sysml-grpc", PROFILE))
    try:
        client = opensysml.connect(
            version=profile_pin(PROFILE)["version"],
            require_capabilities=(
                "parse_sources",
                "case_evaluations",
                "document_query",
                "element_properties",
            ),
        )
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
    """Parse or reuse a strict model keyed by source content rather than timestamps."""
    return _model(sources(paths))


@lru_cache(maxsize=2)
def _references(snapshot):
    return declared_references(snapshot, binary_path("sysml-lsp", PROFILE))


def render_view(paths, name, direction="BT"):
    """Combine native model and authored-reference facts into a companion drawing."""
    snapshot = sources(paths)
    return render(_model(snapshot), name, _references(snapshot), direction)


def native(*arguments, models):
    """Run the stock CLI with explicit library sources and return stdout.

    A nonzero exit raises RuntimeError with both output streams for diagnosis."""
    # Keep the full model list under the Windows command-line length limit.
    cwd = Path.cwd()
    paths = [Path(p) for p in dict.fromkeys((*library_files(), *models))]
    if os.name == "nt":
        paths = [p.relative_to(cwd) if p.is_relative_to(cwd) else p for p in paths]
    result = subprocess.run(
        [
            str(binary_path(profile=PROFILE)),
            *map(str, paths),
            *map(str, arguments),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        raise RuntimeError(
            f"Stock OpenSysML exited {result.returncode}:\n{result.stdout}\n{result.stderr}"
        )
    return result.stdout


# A standard DocumentQueries Image carries an explicit companion URI. This
# substitution is publication plumbing, never a fallback for native diagrams.
IMAGE = re.compile(
    r"!\[[^\]\n]*\]\(failure-analysis:([A-Za-z_]\w*(?:::[A-Za-z_]\w*)+)\)"
)


def render_images(markdown, paths):
    """Replace companion image references with Mermaid fences and review notices.

    Any unresolved failure-analysis reference raises ValueError rather than
    publishing an apparently complete document."""

    def replace(match):
        drawing = render_view(paths, match[1])
        notices = "".join("\n> " + notice + "\n" for notice in drawing.notices)
        return (
            "```mermaid\n%% "
            + match[1]
            + " (portable Failure Analysis companion)\n"
            + drawing.mermaid()
            + "```\n"
            + notices
        )

    result = IMAGE.sub(replace, markdown)
    if "failure-analysis:" in result:
        raise ValueError("Unresolved failure-analysis companion image")
    return result
