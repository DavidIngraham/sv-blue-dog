"""Replace referenced query bodies through native authoring and editor buffers.

The pinned semantic editor cannot delete a referenced calculation. Generate each
replacement with that editor, locate whole declarations with its language-server
outline, stage the text through its editor-buffer API, then validate the complete
model before writing. No SysML syntax or relationship is parsed in Python.
"""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/publishing/reference.sysml"
PAYLOAD = ROOT / "build/analysis/publication-query-edit.json"
CANDIDATE = ROOT / "build/analysis/publication-query-candidate.sysml"


def generate():
    """Generate valid individual declarations using the matching native editor."""
    from tools.boat_analysis.model.runtime import model_files, parse_model
    from tools.boat_analysis.model.install import REVISION, RELEASE
    from requirement_query_migration import query
    from verification_query_migration import ROOTS

    declarations = {
        "BlueDogDocuments::ModelElements": "BlueDogAudit::GoverningElements()",
        "BlueDogDocuments::RefinementDependencies": "BlueDogAudit::GoverningRefinements()",
        "BlueDogDocuments::DesignBasisLinks": 'DocumentQueries::Project(source = BlueDogAudit::GoverningDesignBasis(), columns = (DocumentQueries::Column(name = "Dependent requirement", cell = { in row : KerML::Root::Dependency; row.client }), DocumentQueries::Column(name = "Design basis", cell = { in row : KerML::Root::Dependency; row.supplier }), DocumentQueries::Column(name = "Rationale", path = "rationale.text")))',
        **{
            "BlueDogVerificationDocuments::" + name: "BlueDogVerificationQueries::"
            + name
            + ("(roots = roots)" if name == "Plans" else "()")
            for name in ("Plans", "PlannedVerdicts", "IntegrationConfigurations")
        },
    }
    path = str(CANDIDATE)
    model = parse_model(
        ((path, ""), *((str(p), p.read_text(encoding="utf-8")) for p in model_files())),
        strict=True,
    )
    snippets = {}
    for identity, expression in declarations.items():
        name = identity.rsplit("::", 1)[-1]
        editor = model.edit()
        query(editor, "", name, expression)
        if name == "Plans":
            editor.add_member(
                name,
                "attribute",
                "roots",
                type="ScalarValues::String",
                multiplicity="[1..*] ordered",
                direction="in",
                value=ROOTS,
                default=True,
            )
        result = editor.apply()
        documents = {d.name: d.content for d in result.documents}
        assert set(documents) == {path}
        snippets[identity] = documents[path].strip()
    original = SOURCE.read_text(encoding="utf-8")
    PAYLOAD.write_text(
        json.dumps(
            dict(
                revision=REVISION,
                release=RELEASE,
                sourceHash=hashlib.sha256(original.encode()).hexdigest(),
                snippets=snippets,
            ),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Generated", len(snippets), "native declarations")


async def stage():
    """Use a fresh pinned editor scoped to the actual publication source folder."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    payload = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    config = tomllib.loads(
        (Path.home() / ".codex/config.toml").read_text(encoding="utf-8")
    )["mcp_servers"]["opensysml"]
    version = subprocess.check_output([config["command"], "-version"], text=True)
    version_fields = {
        key.strip().lower(): value.strip()
        for line in version.splitlines()
        if ":" in line
        for key, value in [line.split(":", 1)]
    }
    assert version_fields.get("commit") == payload["revision"]
    arguments = list(config["args"])
    arguments[arguments.index("-root") + 1] = str(SOURCE.parent)
    parameters = StdioServerParameters(
        command=config["command"], args=arguments, env=config["env"]
    )
    original = SOURCE.read_text(encoding="utf-8")
    assert hashlib.sha256(original.encode()).hexdigest() == payload["sourceHash"]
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
            assert info["version"] == payload["release"]
            assert Path(workspace["root"]).resolve() == SOURCE.parent.resolve()
            document = next(
                path
                for path in workspace["documents"]
                if Path(path).resolve() == SOURCE.resolve()
            )
            await call("open_document", {"path": document, "text": original})
            try:
                outline = await call("document_symbols", {"path": document})
                spans = {
                    package["name"] + "::" + child["name"]: child["range"]
                    for package in outline["symbols"]
                    for child in package.get("children", [])
                }
                lines = original.splitlines(keepends=True)

                def offset(position):
                    return (
                        sum(len(line) for line in lines[: position["line"] - 1])
                        + position["column"]
                        - 1
                    )

                edits = []
                for identity, snippet in payload["snippets"].items():
                    span = spans[identity]
                    edits.append((offset(span["start"]), offset(span["end"]), snippet))
                edits.sort(reverse=True)
                candidate = original
                previous = len(original)
                for start, end, snippet in edits:
                    assert 0 <= start < end <= previous
                    candidate = candidate[:start] + snippet + candidate[end:]
                    previous = start
                updated = await call(
                    "update_document", {"path": document, "text": candidate}
                )
                CANDIDATE.write_text(candidate, encoding="utf-8")
                payload.update(
                    editorVersion=version,
                    editorRoot=workspace["root"],
                    nativeDeclarationRanges={
                        name: spans[name] for name in payload["snippets"]
                    },
                    stagedDiagnostics=updated.get("diagnostics", []),
                )
            finally:
                closed = await call("close_document", {"path": document})
                assert not closed["open"]
    PAYLOAD.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        "Staged",
        len(edits),
        "native declaration replacements; full-model validation pending",
    )


def apply():
    """Validate the edited publication source in the full model before writing it."""
    from tools.boat_analysis.model.runtime import model_files, parse_model

    payload = json.loads(PAYLOAD.read_text(encoding="utf-8"))
    assert (
        hashlib.sha256(SOURCE.read_text(encoding="utf-8").encode()).hexdigest()
        == payload["sourceHash"]
    )
    candidate = CANDIDATE.read_text(encoding="utf-8")
    model = parse_model(
        (
            *(
                (str(p), p.read_text(encoding="utf-8"))
                for p in model_files()
                if p.resolve() != SOURCE.resolve()
            ),
            (str(SOURCE), candidate),
        ),
        strict=True,
    )
    assert not model.diagnostics
    for identity in payload["snippets"]:
        assert model[identity].kind == "calcDef"
    SOURCE.write_text(candidate, encoding="utf-8")
    payload.update(applied=True, modelHash=model.hash, diagnostics=[])
    PAYLOAD.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        "Applied",
        len(payload["snippets"]),
        "native-authored declarations after complete-model validation",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("generate", "stage", "apply"))
    command = parser.parse_args().stage
    if command == "stage":
        asyncio.run(stage())
    elif command == "generate":
        generate()
    else:
        apply()
