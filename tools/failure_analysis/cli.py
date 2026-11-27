"""Extract, validate and render a portable fault-tree view on stock OpenSysML."""

import argparse
import json
from pathlib import Path
import sys

from .runtime import render_view


def main():
    """Render a named fault-tree view as JSON or Mermaid; return 2 on input failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "models",
        type=Path,
        nargs="+",
        help="SysML source files; the versioned library is supplied automatically",
    )
    parser.add_argument(
        "--view", required=True, help="Qualified name of the authored fault-tree view"
    )
    parser.add_argument("--format", choices=("mermaid", "json"), default="mermaid")
    args = parser.parse_args()
    try:
        drawing = render_view(tuple(path.resolve() for path in args.models), args.view)
    except (ValueError, RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(drawing.to_dict(), indent=2))
    else:
        print(drawing.mermaid(), end="")
        for notice in drawing.notices:
            print(notice, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
