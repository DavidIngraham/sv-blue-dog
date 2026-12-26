# Engineering tools

Run repository commands from the root. Use [the pinned runtime](boat_analysis/model/opensysml.json) for model loading, validation, queries and rendering.

| Task | Command or owner |
| --- | --- |
| Validate the campaign and study scopes, then report planned coverage | `uv run python -m tools.boat_analysis.cli prepare` |
| Generate numerical adapters for the retained marine and monitoring calculations | `uv run python -m tools.boat_analysis.cli numerics` |
| Inspect the campaign or the return comparison | `uv run python -m tools.boat_analysis.cli science` or `uv run python -m tools.boat_analysis.cli passage` |
| Reproduce the installed wind timing and scheduling inputs | `uv run python -m projects.vessel.assembly.analysis.head_schedule`, then `uv run python -m studies.steering.duty` |
| Check the compact steering pocket | `uv run python -m projects.vessel.assembly.candidates.compact.disk_fit` |
| Check the shared firmware bench | [Peripheral harness](peripherals/README.md) |
| Prepare a publication | [Shore tooling](shore), [publishing sources](publishing) and [authoring guide](../docs/reference/authoring.md) |

The [project map](../projects/README.md) locates component drivers. Cross-project comparisons belong in [studies](../studies/README.md). Software locations for command verification are in [implementations.json](boat_analysis/implementations.json). Update the relevant negative controls when a target moves.
