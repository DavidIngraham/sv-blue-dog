"""Validate complete candidate sources, then write through native editor buffers.

Use the pinned MCP formatter for whole-document authoring instead of hundreds of
semantic member-edit operations. No SysML is parsed or interpreted by this helper.
The complete candidate model must be diagnostic-free before any file is written.
"""

import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib


async def write_documents(documents, receipt, *, replace=False, verify_prefix=None):
    """Author sources with guarded replacement and optional native case preflight."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model
    from tools.boat_analysis.model.install import REVISION, RELEASE

    paths = {ROOT / relative: text for relative, text in documents.items()}
    assert all(p.resolve().is_relative_to((ROOT / "models").resolve()) for p in paths)
    assert replace or not any(p.exists() for p in paths), (
        "Batch authoring never overwrites existing sources"
    )
    originals = {p: p.read_bytes() for p in paths if p.exists()}
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    model = parse_model(
        (
            *(s for s in sources if Path(s[0]) not in paths),
            *((str(p), t) for p, t in paths.items()),
        ),
        strict=True,
    )
    assert not model.diagnostics, model.diagnostics
    verified = []
    if verify_prefix:
        from tests.native_regressions import discover_cases, execute_case

        cases = [
            case
            for case in discover_cases(model)
            if case.element.id.startswith(verify_prefix)
        ]
        assert cases, f"No native authoring cases matched {verify_prefix}"
        for case in cases:
            try:
                execute_case(model, case)
            except Exception as failure:
                raise RuntimeError(
                    f"Native authoring preflight failed: {case.element.id}"
                ) from failure
            verified.append(case.element.id)
        print("Preflight executed", len(verified), "native cases", flush=True)
    # This pinned workspace server only opens indexed files. Empty new files
    # establish document identity; their modeled contents are written by format.
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path not in originals:
            path.touch(exist_ok=False)
    config = tomllib.loads(
        (Path.home() / ".codex/config.toml").read_text(encoding="utf-8")
    )["mcp_servers"]["opensysml"]
    version = subprocess.check_output([config["command"], "-version"], text=True)
    assert REVISION in version
    parameters = StdioServerParameters(
        command=config["command"], args=config["args"], env=config["env"]
    )
    written = {}
    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=600) as session:
            await session.initialize()

            async def call(name, arguments):
                result = await session.call_tool(name, arguments)
                if result.is_error:
                    raise ValueError(f"Native {name} refused: {result.content}")
                return result.structured_content

            info = await call("server_info", {})
            workspace = await call("workspace_info", {})
            assert info["version"] == RELEASE
            assert Path(workspace["root"]).resolve() == (ROOT / "models").resolve()
            opened = []
            try:
                for path, content in paths.items():
                    # Preserve the native workspace's drive/path spelling for buffers.
                    native_path = next(
                        p
                        for p in workspace["documents"]
                        if Path(p).resolve() == path.resolve()
                    )
                    await call("open_document", {"path": native_path, "text": content})
                    opened.append((path, native_path))
                assert all(
                    Path(p).read_text(encoding="utf-8") == t for p, t in sources
                ), "Model changed during native batch authoring"
                for path, native_path in opened:
                    assert path.read_bytes() == originals.get(path, b""), path
                    result = await call("format", {"path": native_path, "apply": True})
                    assert result["applied"] and path.exists(), result
                    written[path.relative_to(ROOT).as_posix()] = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    print("Authored", path.relative_to(ROOT), flush=True)
            finally:
                for _, native_path in reversed(opened):
                    await call("close_document", {"path": native_path})
                for path in paths:
                    if (
                        path not in originals
                        and path.exists()
                        and path.read_bytes() == b""
                    ):
                        path.unlink()
    final = parse_model(
        tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
        strict=True,
    )
    assert not final.diagnostics, final.diagnostics
    (ROOT / receipt).write_text(
        json.dumps(
            dict(
                runtimeRevision=REVISION,
                modelHash=final.hash,
                documents=written,
                diagnostics=[],
                preflightCases=verified,
            ),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def main():
    """Apply a JSON document batch produced by a maintained authoring script."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("receipt")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace explicitly supplied documents with source guards",
    )
    parser.add_argument(
        "--verify-prefix",
        help="Execute matching native cases before writing, using the candidate model",
    )
    args = parser.parse_args()
    asyncio.run(
        write_documents(
            json.loads(args.input.read_text(encoding="utf-8")),
            args.receipt,
            replace=args.replace,
            verify_prefix=args.verify_prefix,
        )
    )


if __name__ == "__main__":
    main()
