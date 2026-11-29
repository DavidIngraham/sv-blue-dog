"""Move canonical management queries into the model using native source ranges.

The pinned language server locates whole packages. The complete candidate model
is parsed before any file is written; no SysML syntax is parsed in Python.
"""

import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/publishing/reference.sysml"
PACKAGES = {
    "BlueDogConfigurationDocuments": "configuration-queries.sysml",
    "BlueDogSafetyDocuments": "safety-queries.sysml",
}


async def main():
    """Transfer exactly two native packages and retain a source-range receipt."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from tools.boat_analysis.model.install import REVISION, RELEASE
    from tools.boat_analysis.model.runtime import model_files, parse_model

    config = tomllib.loads(
        (Path.home() / ".codex/config.toml").read_text(encoding="utf-8")
    )["mcp_servers"]["opensysml"]
    version = subprocess.check_output([config["command"], "-version"], text=True)
    assert REVISION in version
    arguments = list(config["args"])
    arguments[arguments.index("-root") + 1] = str(SOURCE.parent)
    parameters = StdioServerParameters(
        command=config["command"], args=arguments, env=config["env"]
    )
    original = SOURCE.read_text(encoding="utf-8")
    original_hash = hashlib.sha256(original.encode()).hexdigest()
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
            assert Path(workspace["root"]).resolve() == SOURCE.parent.resolve()
            document = next(
                p
                for p in workspace["documents"]
                if Path(p).resolve() == SOURCE.resolve()
            )
            outline = await call("document_symbols", {"path": document})
    lines = original.splitlines(keepends=True)

    def offset(position):
        return sum(map(len, lines[: position["line"] - 1])) + position["column"] - 1

    transfers = []
    for symbol in outline["symbols"]:
        if symbol["name"] not in PACKAGES:
            continue
        span = symbol["range"]
        start, end = offset(span["start"]), offset(span["end"])
        path = ROOT / "models/vehicle/verification" / PACKAGES[symbol["name"]]
        assert not path.exists(), path
        transfers.append((start, end, path, original[start:end] + "\n"))
    assert len(transfers) == len(PACKAGES)
    candidate = original
    for start, end, _, _ in sorted(transfers, reverse=True):
        candidate = candidate[:start] + candidate[end:]
    sources = (
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
        *((str(path), content) for _, _, path, content in transfers),
        (str(SOURCE), candidate),
    )
    model = parse_model(sources, strict=True)
    assert not model.diagnostics, model.diagnostics
    assert (
        hashlib.sha256(SOURCE.read_text(encoding="utf-8").encode()).hexdigest()
        == original_hash
    )
    for _, _, path, content in transfers:
        path.write_text(content, encoding="utf-8")
    SOURCE.write_text(candidate, encoding="utf-8")
    receipt = dict(
        revision=REVISION,
        modelHash=model.hash,
        originalHash=original_hash,
        packages={
            p.relative_to(ROOT).as_posix(): dict(start=start, end=end)
            for start, end, p, _ in transfers
        },
        diagnostics=[],
    )
    (ROOT / "build/analysis/management-query-transfer.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    print("Transferred two native query packages; complete model has zero diagnostics.")


if __name__ == "__main__":
    asyncio.run(main())
