# SV Blue Dog

Named after my blue heeler, Ozzy, Blue Dog is an autonomous sailboat project exploring sailing, desktop manufacturing and complete-system design. I want a small, dog-sized vessel to help develop affordable environmental sampling technologies for measurements that cannot be conducted remotely, and to learn more about Columbia River system ecology, especially harmful algal blooms. The active mission is **SC-01**, repeat observations in a Columbia River reach with a fixed reference, explicit quality checks and a recovery plan.

Start with the [project journey](docs/restarting-sv-blue-dog.md), [development series](docs/index.md), and [focused requirements](docs/requirements.md).

The [running OOSEM maturity assessment](docs/current-assessment.md) connects each engineering layer to its current evidence, unresolved questions and next useful investigation.

## Run the science mission

After setup, run `uv run python -m tools.boat_analysis.cli science`. This loads the [standalone science sources](models/science/sources.json), checks the requirement allocations and planned verification links, and writes a fingerprinted sail and hybrid comparison to `build/analysis/SC-01/mission.json`. Use the [study guide](docs/simulation-studies.md) for the separate multiweek navigation and docking simulations.

The [Gorge Challenge archive](docs/archive.md) preserves the former course, rules and equipment studies at tag `gorge-challenge-2026-12-16`. Full preparation also builds historical calculations for reproducibility. The active campaign has no passage score.

## Repository

- `models/`: authoritative requirements, architecture, rationale, analysis contracts and configurations; reusable physics under `models/libraries/`.
- `tools/boat_analysis/`: numerical search, geometry adapters, VSP integration and evidence handling.
- `docs/`: authored method and journey pages with inline SysML views.
- `tools/publishing/`: native-view orchestration and website generation.
- `evidence/`: immutable recorded runs with provenance.
- `tests/model/`: native model consistency and engineering objectives.
- `tests/tooling/`: runtime adapters, external numerical methods, evidence and publishing checks.
- [CAD](cad/): wing, radio, wind and power prototypes. Installed qualification remains open.

## Work locally

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli science
uv run python -m tools.boat_analysis.cli validate
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.publishing.build
uv run python -m tools.testing  # bounded fast checks
```

See [testing workflow](TESTING.md) for focused checks and explicit full acceptance.

Python uses the package-free uv project. The Python client, CLI, service, LSP and
MCP server use unmodified upstream **OpenSysML v0.13.0**, commit
`df402e904b2d227aef4718b908adcf3630241706`. The generic
[Python extension](packages/opensysml-python-extensions/README.md) lives in this
repository and generates standalone records through the stock client's public
APIs. It neither replaces nor patches OpenSysML. The numerical adapter remains
in `packages/sysml-python`.

Failure Analysis 0.1.0 is an explicit package under `libraries/failure-analysis`;
its companion extracts, validates and renders fault trees. All profiles now use
the same stock runtime. See [failure-analysis tooling](docs/failure-analysis-migration.md).

The complete upstream pin, Git tree, archive checksum and toolchain are recorded
in `tools/boat_analysis/model/opensysml.json`. Install before `uv sync`; the
installer downloads and verifies the upstream source archive and builds matching
executables and Python sources. No fork checkout is required. Builds use Go
1.27.4, rendering uses Node.js 22, and numerical preparation requires a
GNU-compatible C compiler. An optional `--source` accepts an existing checkout
containing the exact upstream revision.

For an agent host, the matching executable is `.tools/stock-v0.13.0-df402e904/sysml-mcp`
(Windows: `sysml-mcp.exe`). Source requests must include the project's model inputs
and the three explicit library units. Verify the server revision and source scope
before relying on its results; the connected server used in this session was not
the acceptance runtime. The ordinary Python loader supplies these dependencies.
See [modeling conventions](models/README.md), [publishing](docs/reference/authoring.md),
[sizing methods](docs/sizing.md), and the historical
[v0.13.0 baseline receipt](reviews/opensysml-v0130/README.md).

For the [NR-01 sailing simulator](packages/sailing/README.md), follow the Rust and Node setup there. Run `uv run python -m tools.boat_analysis.cli sail rough --swell --browser` for a self-contained live 3D trial, or `uv run python -m tools.boat_analysis.cli sail batch --held-out --swell --count 6 --workers 4` for a graphics-free Monte Carlo run.

Generated pages belong in build artifacts. The model owns design facts; documentation explains how we reason about them. Current sizing uses explicit conservative aerodynamic assumptions and refined scenario replay; VSPAERO supplies exploratory finite-wing trends. Recorded outcomes are conditional evidence, not a qualified vessel design.

Sizing search admission is model-owned in `models/analyses/search-installation.sysml`.
`solve`, `continue-sizing`, the frontier command and the NR-01 search reject open
installations before numerical iteration. Use `--allocation-study` for an explicit
conditional study; this does not waive mismatched budget inputs or establish an
installation-screened result. Legacy reference inputs have no selected equipment fit.
