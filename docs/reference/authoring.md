# Authoring the science blog

[Series guide](../index.md) · [Modeling method](../methods/modeling.md)

Each method article starts with a question about the active campaign. Explain a decision and its consequences for the observation record. Identify the configuration and distinguish a planning assumption, a synthetic result and a field observation. Keep the personal introduction and update the [current assessment](../current-assessment.md) when applicability changes.

## Model views and reports

Use scoped `sysml-view` fences for diagrams and `sysml-report` for a named native document. See the [architecture](../architecture.md) and [passage comparison](../simulation-studies.md#can-the-boat-get-to-the-reach-and-back). The public build resolves these against the [SC-01 sources](../../models/science/sources.json). Missing dependencies should fail the build. Keep the facts and calculations in the model.

## Interactive studies

Keep the public controls in the [Fleet ground control station](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch). Use its shared [application shell](../../projects/shore/web/ops/index.html) for Watch, the simulator and experiments. Link directly to a mode in the [simulation guide](../mission-simulation.md). Put new instrument controls in the relevant dock. Avoid separate viewers, launch pages and embedded applications. Articles can still include explanatory diagrams, calculations and interactive illustrations.

The [packager](../../tools/shore/pages.py) serves one application under `fleet/` in Pages and in `build/analysis/shore/river-demos.zip`. The default is a read-only recording. Simulation requires an explicit choice. Existing `watch/`, `sail.html` and `solar.html` bookmarks redirect directly to Watch, H1 and I1 respectively. The [publication check](../../tests/tooling/publishing/test_documentation.py) compares the packaged shell and study inputs with the maintained sources. Keep the standalone regression fixtures in `build/analysis/shore/research/`, outside the delivery tree.

The [hull comparison](../restarting-sv-blue-dog.md#try-fitting-the-lab-into-the-boat) and [passage cases](../mission-simulation.md#how-does-the-boat-reach-the-first-station) use `science-explorer` fences. The `view` field selects `hull` or `passage`. The [exporter](../../tools/publishing/science_explorer.py) writes the H1 geometry and SC-01 passage results to `assets/science.json` with their source fingerprints and runtime. It checks both studies used the same model. The controls display calculated cases only. Keep a worked example in the text so the conclusion survives without JavaScript.

## Reproduce the publication

Run `uv run python -m tools.boat_analysis.cli prepare` and `uv run python -m tools.publishing.build`. The HTML site and Markdown imports under `build/site` contain the active methods and a single [archive guide](../archive.md). Material under `docs/archive/` remains available in the repository. Historical source links resolve against the build revision.

To render historical views as well, prepare with `--scope combined` and use `uv run python -m tools.publishing.build --include-archive --output build/archive-site`. This exercises the older reference documents, regression views and interactive assets. Publish only the science build.
