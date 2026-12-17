"""Apply preflight API corrections using the pinned editor and native ranges."""

import asyncio
import hashlib
import json
import argparse

import management_case_migration as definitions
import publication_query_edit as replacement


class Declarations:
    """Capture authoring expressions; native OpenSysML still parses all SysML."""

    def __init__(self):
        self.expressions = {}

    def add_member(self, root, kind, name, **arguments):
        """Retain the declared expression for subsequent native authoring."""
        self.expressions[name] = arguments["expression"]


async def main(selected_group):
    """Replace referenced declarations without deleting their consumers."""
    from requirement_query_migration import query
    from tools.boat_analysis.model.install import REVISION, RELEASE
    from tools.boat_analysis.model.runtime import model_files, parse_model

    for group, root, selected in (
        ("configuration", definitions.CONFIG, ("UnboundedPowerPeaks",)),
        (
            "safety",
            definitions.SAFETY,
            ("Support", "SupportChecks", "CriticalCoverageChecks"),
        ),
    ):
        if selected_group != "all" and group != selected_group:
            continue
        replacement.SOURCE = (
            replacement.ROOT / f"models/vehicle/verification/{group}-queries.sysml"
        )
        replacement.PAYLOAD = (
            replacement.ROOT / f"build/analysis/management-{group}-correction.json"
        )
        replacement.CANDIDATE = (
            replacement.ROOT / f"build/analysis/management-{group}-candidate.sysml"
        )
        collected = Declarations()
        getattr(definitions, group)(collected)
        path = str(replacement.CANDIDATE)
        model = parse_model(
            (
                (path, f"private import DocumentQueries::*; private import {root}::*;"),
                *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
            ),
            strict=True,
        )
        snippets = {}
        for name in selected:
            editor = model.edit()
            query(editor, "", name, collected.expressions[name])
            result = editor.apply()
            documents = {d.name: d.content for d in result.documents}
            assert set(documents) == {path}
            # The fixed authoring preamble is not part of the replacement declaration.
            content = documents[path]
            preamble = f"private import DocumentQueries::*; private import {root}::*;"
            assert content.startswith(preamble)
            snippets[root + "::" + name] = content[len(preamble) :].strip()
        original = replacement.SOURCE.read_text(encoding="utf-8")
        replacement.PAYLOAD.write_text(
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
        await replacement.stage()
        replacement.apply()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--group", choices=("all", "configuration", "safety"), default="all"
    )
    asyncio.run(main(parser.parse_args().group))
