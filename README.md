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
python tools/boat_analysis/model/install.py --source ../opensysml-syspresent-wasm
python tools/boat_analysis/model/install.py --profile failure-analysis --source ../opensysml-syspresent-wasm
uv sync --locked
uv run python -m tools.boat_analysis.cli validate
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.publishing.build
uv run python -m tools.testing
```

Python uses the package-free uv project. The Python client, CLI, service and MCP
server share local review revision `ab22834a649c7341e9461ceecffc28b0efd01b21`,
based on official v0.13.0 `df402e904b2d227aef4718b908adcf3630241706`.
Generic Python generation and publication contracts still require the compatibility
fork. Failure Analysis 0.1.0 is an explicit package under `libraries/failure-analysis`;
its reviews and reports execute on unmodified stock v0.13.0, while the companion
extracts, validates and renders fault trees. See the
[migration evidence and remaining fork dependencies](docs/failure-analysis-migration.md).

The complete pin, Git tree, archive checksum and toolchain are recorded in
`tools/boat_analysis/model/opensysml.json`. These unpublished local pins require
`--source` with the existing compiler checkout. Install before `uv sync`; builds
use Go 1.27.4, the companion uses Node.js 22, and numerical preparation requires
a GNU-compatible C compiler. The installer verifies the selected Git tree and
builds matching executables and Python sources. No remote publication is implied.

For an agent host, the matching executable is `.tools/develop-ab22834a6/sysml-mcp`
(Windows: `sysml-mcp.exe`). Source requests must include the project's model inputs
and the three explicit library units. Verify the server revision and source scope
before relying on its results; the connected server used in this session was not
the acceptance runtime. The ordinary Python loader supplies these dependencies.
See [modeling conventions](models/README.md), [publishing](docs/reference/authoring.md),
[sizing methods](docs/sizing.md), and the historical
[v0.13.0 baseline receipt](reviews/opensysml-v0130/README.md).

Generated pages belong in build artifacts. The model owns design facts; documentation explains how we reason about them. Current sizing uses explicit conservative aerodynamic assumptions and refined scenario replay; VSPAERO supplies exploratory finite-wing trends. Recorded outcomes are conditional evidence, not a qualified vessel design.
