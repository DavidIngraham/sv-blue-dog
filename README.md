# SV Blue Dog

Named after my blue heeler, Ozzy, Blue Dog is an autonomous sailboat project exploring sailing, desktop manufacturing and complete-system design. The hope is a small, dog-sized vessel puttering independently around the surface of a river or the ocean. The current design mission is one finite Trans-Gorge round trip. Hawaii remains a separate future mission with its own constraints.

Start with the [project journey](docs/restarting-sv-blue-dog.md), [development series](docs/index.md), and [focused requirements](docs/requirements.md).

The [running OOSEM maturity assessment](docs/current-assessment.md) connects each engineering layer to its current evidence, unresolved questions and next useful investigation.

## Repository

- `models/`: authoritative requirements, architecture, rationale, analysis contracts and configurations; reusable physics under `models/libraries/`.
- `tools/boat_analysis/`: numerical search, geometry adapters, VSP integration and evidence handling.
- `docs/`: authored method and journey pages with inline SysML views.
- `tools/publishing/`: native-view orchestration and website generation.
- `evidence/`: immutable recorded runs with provenance.
- `tests/`: model semantics and numerical/software regression checks.
- [CAD](cad/): the earlier manufacturing and wing-sail prototype, distinct from the challenge vessel.

## Work locally

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli validate
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.publishing.build
uv run pytest -q
```

Python uses the package-free uv project. The Python client, CLI, service and MCP server share revision `8b67ddd3fe46a60eee9ad4284f147bbbc48c9c27` from [our OpenSysML fork](https://github.com/DavidIngraham/OpenSysML/tree/8b67ddd3fe46a60eee9ad4284f147bbbc48c9c27), based on official develop `318c3e02b059fe67f869cfc2dc7a9624e5a39536`. This preserves FailureAnalysis and standalone dataclasses; it is a fork review revision. The complete pin, Git tree, archive checksum and toolchain are recorded in `tools/boat_analysis/model/opensysml.json`. Run the installer before `uv sync`; the source build uses Go 1.27.4 and numerical preparation requires a GNU-compatible C compiler. The installer verifies the downloaded commit archive, generates the embedded library snapshot, builds all three executables, and retains the matching Python source under `.tools`. An optional `--source /path/to/OpenSysML` verifies and archives the same pinned Git tree from a local checkout. See [upgrade evidence and rollback](reviews/opensysml-upgrade/README.md), [modeling conventions](models/README.md), [publishing](docs/reference/authoring.md), and [sizing methods](docs/sizing.md).

This pin includes the native runtime MCP tools. The later upstream short-name-resolution merge `b8e897e0e` caused a severe validation slowdown on the complete Blue Dog model during migration. Update the pin only after checking full-model validation, numerical regressions and document rendering together; the Python client and native executables must use the same revision.

For an agent host, register `.tools/develop-8b67ddd3f/sysml-mcp` (Windows: `sysml-mcp.exe`) with `-root` pointing to this repository's `models` directory. Prefer its native model queries, verification, execution and rendering tools. The blog retains its authored Markdown, scoped views and existing navigation; OpenSysML supplies model semantics and diagram/report rendering.

Generated pages belong in build artifacts. The model owns design facts; documentation explains how we reason about them. Current sizing uses explicit conservative aerodynamic assumptions and refined scenario replay; VSPAERO supplies exploratory finite-wing trends. Recorded outcomes are conditional evidence, not a qualified vessel design.
