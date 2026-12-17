"""Compile explicitly scoped Markdown view blocks through OpenSysML."""

from dataclasses import dataclass
import re

from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_files,
    native,
    validate,
)

QUALIFIED = r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)+"


@dataclass(frozen=True)
class ViewBlock:
    """Describe one explicitly scoped native view or report authored in Markdown."""

    target: str
    source: str
    direction: str | None = "BT"
    report: bool = False
    statements: bool = False
    statement_names: tuple[str, ...] | None = None

    @classmethod
    def parse(cls, info, source):
        """Validate fence options and reject embedded engineering definitions.

        Only view-scoping content is allowed here. OpenSysML remains responsible for
        actual SysML syntax and semantic validation."""
        parts = info.split()
        statements = "statements=true" in parts
        parts = [part for part in parts if part != "statements=true"]
        if len(parts) not in (2, 3) or not re.fullmatch(QUALIFIED, parts[1]):
            raise ValueError(
                "Use: sysml-view Package::view [direction=BT|TB|LR|RL|auto]"
            )
        if parts[0] == "sysml-report":
            if source.strip() or len(parts) != 2:
                raise ValueError(
                    "A report fence references one native document and has no body"
                )
            return cls(parts[1], "", report=True)
        direction = "BT" if len(parts) == 2 else parts[2].removeprefix("direction=")
        if direction == "auto":
            direction = None
        elif direction not in {"BT", "TB", "LR", "RL"}:
            raise ValueError("Invalid view direction")
        # This is an authoring restriction, not a SysML parser. The native parser
        # resolves the model and checks actual syntax/semantics below.
        code = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', "", source, flags=re.S)
        if re.search(
            r"\b(requirement|part|calc|analysis|verification|action|connection|dependency|constraint|port)\s+(def\s+)?\w",
            code,
        ):
            raise ValueError(
                "Inline blocks may scope views, not define engineering elements"
            )
        return cls(parts[1], source, direction, statements=statements)

    def document(self, index):
        """Wrap native views in a native document for layout and statement queries."""
        names = (
            self.statement_names
            if self.statement_names is not None
            else re.findall(r"\bexpose\s+(" + QUALIFIED + r")\s*;", self.source)
        )
        statements = ""
        if names and self.statements:
            quoted = ", ".join('"' + name + '"' for name in names)
            statements = f"""
    calc def Statements :> Query {{
        Project(source = RelatedElements(source = Named(qualifiedName = ({quoted})),
            relationshipKind = "typing", direction = "outgoing", maxDepth = 1),
            properties = ("documentation"), columns = (Column(name = "Label", cell = {{
                in row : KerML::Root::Element; row.declaredShortName + " " + row.declaredName }})))
    }}
"""
        details = (
            """part statements : Definitions {
            attribute redefines term = "Label";
            attribute redefines description = "documentation";
            calc rows : Statements;
        }"""
            if statements
            else ""
        )
        # Native sequence diagrams have no graph direction.
        layout = (
            f'attribute redefines direction = "{self.direction}";'
            if self.direction
            else ""
        )
        return (
            self.source
            + f"""
package PageBuild{index} {{
    private import DocumentQueries::*;
    {statements}
    part def Content :> Document {{
        attribute redefines title = "";
        part diagram : Diagram {{
            {layout}
            ref redefines source = {self.target};
        }}
        {details}
    }}
}}
"""
        )


def render_blocks(blocks, directory, *, science_only=False):
    """Render scoped blocks with native document queries and companion failure views.

    Use directory for temporary wrappers and rendered files. Return output strings
    in input order, retaining native identities when restoring dependency links."""
    if not blocks:
        return []
    paths = []
    for index, block in enumerate(blocks):
        if block.report:
            continue
        path = directory / f"view-{index}.sysml"
        path.write_text(block.document(index), encoding="utf-8")
        paths.append(path)
    from tools.failure_analysis.library import files as failure_libraries
    from tools.failure_analysis.runtime import native as stock_native, render_images

    if science_only:
        from tools.boat_analysis.science import science_files

        models = (*science_files(), *paths)
    else:
        models = (
            *model_files(),
            *failure_libraries(),
            ROOT / "tools/publishing/reference.sysml",
            *paths,
        )
    validate(models)
    output = directory / "rendered"
    # Keep identities for compact requirement labels and queried dependency links.
    native(
        "-render-documents",
        output,
        "-diagram-form",
        "mermaid",
        "-render-show",
        "qualifiers,typings",
        models=models,
    )
    # These documents and tables must execute on the unmodified release.
    from .relationships import basis_links, include_basis

    documents = [
        (
            output
            / (
                (
                    block.target.replace("::", "-")
                    if block.report
                    else f"PageBuild{i}-Content"
                )
                + ".md"
            )
        ).read_text(encoding="utf-8")
        for i, block in enumerate(blocks)
    ]
    # The SC-01 documents carry their own requirement identities and
    # allocation tables. Never join archived passage derivations to them.
    if science_only:
        return documents
    native_model = load_model(models)
    basis = basis_links(native_model)
    failure_models = (*model_files(), ROOT / "tools/publishing/reference.sysml")
    documents = [
        render_images(
            stock_native("-render-document", block.target, models=failure_models),
            failure_models,
        )
        if block.report
        and block.target.startswith(
            (
                "BlueDogFailureViews::",
                "BlueDogAvoidanceDocuments::",
                "BlueDogReliabilityDocuments::DFMEA",
            )
        )
        else text
        for block, text in zip(blocks, documents)
    ]
    # Labels still come from native requirement definitions even when a page
    # has already printed an ancestor's statement in an earlier section.
    labels = {
        name: rid
        for text in documents
        for rid, name in re.findall(r"^\*\*([A-Z]-\d+) (\w+)\*\*", text, re.M)
    }
    # Native usage identities disambiguate equally named definitions in
    # different packages (for example the two OutageAutonomy requirements).
    label_rows = native_model.run_document_query("BlueDogDocuments::RequirementLabels")
    labels.update(
        {
            row.element.id: row.cells[0][0]
            for row in label_rows
            if len(row.cells[0]) == 1 and isinstance(row.cells[0][0], str)
        }
    )
    identities = {
        row.id
        for row in native_model.query(
            select=[],
            where={
                "@type": "PrimitiveConstraint",
                "operator": "=",
                "property": "@type",
                "value": ["Package", "RequirementDefinition", "RequirementUsage"],
            },
        )
    }
    rendered = []
    for block, text in zip(blocks, documents):
        nodes = None
        if not block.report:
            view = native_model.render_view(
                block.target, show=("qualifiers", "typings"), direction=block.direction
            )
            nodes = {node.id: node.name for node in view.nodes}
        rendered.append(
            include_basis(text, basis, labels, identities, native_nodes=nodes)
        )
    return rendered
