# Authoring the science blog

[Series guide](../index.md) · [Modeling method](../methods/modeling.md)

Each method article starts with a question about the active campaign. Explain a decision and its consequences for the observation record. Identify the configuration and distinguish a planning assumption, a synthetic result and a field observation. Keep the personal introduction and update the [current assessment](../current-assessment.md) when applicability changes.

## Model views and reports

Use scoped `sysml-view` fences for diagrams and `sysml-report` for a named native document. See the [architecture](../architecture.md) and [passage comparison](../simulation-studies.md#can-the-boat-get-to-the-reach-and-back). The public build resolves these against the [SC-01 sources](../../models/science/sources.json). Missing dependencies should fail the build. Keep the facts and calculations in the model.

## Reproduce the publication

Run `uv run python -m tools.boat_analysis.cli prepare` and `uv run python -m tools.publishing.build`. The HTML site and Markdown imports under `build/site` contain the active methods and a single [archive guide](../archive.md). Material under `docs/archive/` remains available in the repository. Historical source links resolve against the build revision.

To render historical views as well, prepare with `--scope combined` and use `uv run python -m tools.publishing.build --include-archive --output build/archive-site`. This exercises the older reference documents, regression views and interactive assets. Publish only the science build.
