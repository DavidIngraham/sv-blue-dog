"""Exercise the configured desktop server through the official MCP Python client.

Read a generated exact native source snapshot, launch the configured stock server,
and require the same parse identity and native objective verdict. The receipt is
a software integration observation, never accepted physical evidence. This probe
does not restart Codex's existing connection or modify its configuration.
"""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def probe(context_path, output, cases, native_cases=(), query_cases=()):
    """Run external, pure native and Boolean query cases in a fresh desktop process."""
    context = json.loads(context_path.read_text(encoding="utf-8"))
    configuration = tomllib.loads(
        (Path.home() / ".codex/config.toml").read_text(encoding="utf-8")
    )["mcp_servers"]["opensysml"]
    parameters = StdioServerParameters(
        command=configuration["command"],
        args=configuration["args"],
        env=configuration["env"],
    )
    version = subprocess.check_output([configuration["command"], "-version"], text=True)
    fields = {
        key.strip().lower(): value.strip()
        for line in version.splitlines()
        if ":" in line
        for key, value in [line.split(":", 1)]
    }
    if fields.get("commit") != context["runtimeRevision"]:
        raise ValueError("Configured desktop executable differs from the native pin")
    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=600) as session:
            await session.initialize()
            receipt = {
                "executableVersion": version,
                "modelHash": context["modelHash"],
                "contextFreeCases": list(native_cases),
                "queryCases": list(query_cases),
                "executionContext": context["namedArguments"],
                "driverFingerprints": context["driverFingerprints"],
                "sourceFingerprints": {
                    row["path"]: hashlib.sha256(row["text"].encode()).hexdigest()
                    for row in context["sources"]
                },
            }
            for name, arguments in (
                ("server_info", {}),
                ("workspace_info", {}),
                ("parse", {"sources": context["sources"]}),
                *(
                    (
                        "run_analysis",
                        dict(
                            modelHash=context["modelHash"],
                            symbolId=case,
                            **(
                                {}
                                if case in native_cases
                                else {"namedArguments": context["namedArguments"]}
                            ),
                        ),
                    )
                    for case in (*native_cases, *cases)
                ),
                *(
                    (
                        "run_document_query",
                        {"modelHash": context["modelHash"], "queryId": case},
                    )
                    for case in query_cases
                ),
            ):
                result = await session.call_tool(name, arguments)
                key = (
                    name
                    if name not in ("run_analysis", "run_document_query")
                    else name
                    + "::"
                    + arguments.get("symbolId", arguments.get("queryId"))
                )
                receipt[key] = result.model_dump(mode="json", by_alias=True)
                output.write_text(
                    json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
                )
                if result.is_error:
                    raise RuntimeError(f"MCP {name} failed: {result.content}")
                if (
                    name == "server_info"
                    and result.structured_content["version"] != context["serverVersion"]
                ):
                    raise ValueError(
                        "Desktop server release differs from the native pin"
                    )
                if (
                    name == "workspace_info"
                    and Path(result.structured_content["root"]).resolve()
                    != Path(context["workspace"]).resolve()
                ):
                    raise ValueError(
                        "Desktop workspace differs from the prepared checkout"
                    )
                if (
                    name == "parse"
                    and result.structured_content["modelHash"] != context["modelHash"]
                ):
                    raise ValueError(
                        "Desktop and native client source identities differ"
                    )
                if name == "run_analysis":
                    response = result.structured_content
                    objectives = [
                        item
                        for item in response.get("verdicts", [])
                        if item.get("kind") == "objective"
                    ]
                    if (
                        response.get("error")
                        or not objectives
                        or any(
                            not item.get("holds") or item.get("error")
                            for item in objectives
                        )
                    ):
                        raise ValueError(f"Native objective did not pass: {response}")
                if name == "run_document_query":
                    response = result.structured_content
                    columns, rows = (
                        response.get("columns", []),
                        response.get("rows", []),
                    )
                    if (
                        not columns
                        or not rows
                        or any(
                            len(row.get("cells", [])) != len(columns)
                            or any(
                                len(cell.get("values", [])) != 1
                                or cell["values"][0].get("boolValue") is not True
                                for cell in row["cells"]
                            )
                            for row in rows
                        )
                    ):
                        raise ValueError(
                            f"Native Boolean query objectives did not pass: {arguments['queryId']}; see the saved typed response"
                        )
                print(key, "completed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("context", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--case",
        action="append",
        dest="cases",
        help="Case requiring external execution context",
    )
    parser.add_argument(
        "--native-case",
        action="append",
        default=[],
        help="Pure native case without execution-context inputs",
    )
    parser.add_argument(
        "--query-case",
        action="append",
        default=[],
        help="Native query with Boolean objective columns",
    )
    arguments = parser.parse_args()
    asyncio.run(
        probe(
            arguments.context,
            arguments.output,
            arguments.cases
            or (
                []
                if arguments.native_case or arguments.query_case
                else ["BlueDogRegressionRecoveryExecution::dynamicReserve"]
            ),
            arguments.native_case,
            arguments.query_case,
        )
    )
