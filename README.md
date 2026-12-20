# SV Blue Dog

<a href="#web-artwork"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/ink/blue-dog-white.svg">
  <img src="brand/blue-dog.svg" width="132" alt="Ozzy looking up at the North Star above the Columbia.">
</picture></a>

I named this autonomous sailboat after my late blue heeler, Ozzy. [The story of Blue Dog](docs/restarting-sv-blue-dog.md) starts with sailing, SysML and a local take on Microtransat. A Sense of Place talk about harmful algal blooms gave me a reason to keep coming back to the same stretch of the Columbia. The working design, **SC-01**, pairs repeated surveys with a fixed reference, checks the quality of each observation and plans for recovery.

Start with the [project journey](docs/restarting-sv-blue-dog.md), [development series](docs/index.md), and [focused requirements](docs/requirements.md).

The [running OOSEM maturity assessment](docs/current-assessment.md) connects each engineering layer to its current evidence, unresolved questions and next useful investigation.

## Run the science mission

[Watch a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch) to replay a synthetic River Watch record or [sail a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3) with the sailing models and station running in your browser. Watch and Simulation use the same Fleet application. The **Experiments** dock runs separate trials from a focus boat’s initial conditions or a reference case. [Solar and swell experiment](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) · [H1 reference](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1) · [Simulation guide](docs/mission-simulation.md).

The Pages build requires Node 22 or later, Rust with `rustup target add wasm32-unknown-unknown`, and the pinned dependencies from `npm ci --prefix projects/sailing/replay --no-audit --no-fund` and `npm ci --prefix projects/shore/web --ignore-scripts --no-audit --no-fund`. Run these commands in Ubuntu WSL for Windows builds. The site build also writes `build/analysis/shore/river-demos.zip`. Extract it and follow its local HTTP instructions for disconnected use.

After setup, run `uv run python -m tools.boat_analysis.cli prepare`. It validates the [science source list](models/science/sources.json), checks requirement allocations and planned verification, then writes a source-stamped report to `build/analysis/SC-01/mission.json`. The report includes wet labs, sail and hybrid budgets and the [self-deployment study](models/science/passage.sysml). Use `uv run python -m tools.boat_analysis.cli passage` to compare outbound, work and return on a synthetic reach. The [H1/C1 study](projects/hull/cad/C1/README.md) covers the hull and removable equipment.

Use the [experiment guide](reviews/README.md) and [evidence guide](evidence/README.md) to distinguish a planning case from measured performance. The [Gorge archive](docs/archive.md) preserves the historical course and scoring. Reproduce numerical exports and run historical regressions with `uv run python -m tools.boat_analysis.cli prepare --scope combined`. The old resistance audit is available via `audit --scope combined`.

## Web artwork

The [primary mark](brand/blue-dog.svg) and [wide drawing](brand/blue-dog-wide.svg) show Ozzy above the Columbia. Use the [white mark](brand/ink/blue-dog-white.svg), [white wordmark](brand/ink/blue-dog-wide-white.svg) or [small white icon](brand/ink/blue-dog-small-white.svg) on a dark background. The [site icon](brand/blue-dog-small-on-blue.svg) includes its own blue field. The white drawings preserve Ozzy’s markings when the background changes.

## Repository

- `models/`: authoritative requirements, architecture, rationale, analysis contracts and configurations; reusable physics under `models/libraries/`.
- `tools/boat_analysis/`: numerical search, geometry adapters, VSP integration and evidence handling.
- `docs/`: authored method and journey pages with inline SysML views.
- `tools/publishing/`: native-view orchestration and website generation.
- `evidence/`: immutable recorded runs with provenance.
- `tests/model/`: native model consistency and engineering objectives.
- `tests/tooling/`: runtime adapters, external numerical methods, evidence and publishing checks.
- [Prototype projects](projects/README.md) group CAD, fabrication files, analysis, source code and tests by physical assembly or test rig.
- [Shared libraries](libraries/README.md) contain the runtime packages, common boot code, KiCad footprints and failure analysis library.
- [Testing and deployment](TESTING.md) explains which changes run the historical studies and how to reproduce each check.

## Work locally

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.publishing.build
uv run python -m tools.testing tests/tooling/runtime/test_science.py tests/tooling/runtime/test_passage.py
```

See [testing workflow](TESTING.md) for focused checks and explicit full acceptance.

Python uses the package-free uv project. The Python client, CLI, service, LSP and
MCP server use unmodified upstream **OpenSysML v0.13.0**, commit
`df402e904b2d227aef4718b908adcf3630241706`. The generic
[Python extension](libraries/opensysml-python-extensions/README.md) lives in this
repository and generates standalone records through the stock client's public
APIs. It neither replaces nor patches OpenSysML. The numerical adapter remains
in `libraries/sysml-python`.

Failure Analysis 0.1.0 is an explicit package under `libraries/failure-analysis`;
its companion extracts, validates and renders fault trees. All profiles now use
the same stock runtime. See [failure-analysis tooling](docs/archive/failure-analysis-migration.md).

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

## Historical simulation and search

For the [NR-01 sailing simulator](projects/sailing/README.md), follow the Rust and Node setup there. Run `uv run python -m tools.boat_analysis.cli sail rough --swell --browser` for a self-contained live 3D trial, or `uv run python -m tools.boat_analysis.cli sail batch --held-out --swell --count 6 --workers 4` for a graphics-free Monte Carlo run.

Generated pages belong in build artifacts. The model owns design facts; documentation explains how we reason about them. Historical sizing used conservative aerodynamic assumptions and refined scenario replay. VSPAERO supplies exploratory finite-wing trends. Recorded outcomes are conditional evidence, not a qualified vessel design.

Sizing search admission is model-owned in `models/analyses/search-installation.sysml`.
`solve`, `continue-sizing`, the frontier command and the NR-01 search reject open
installations before numerical iteration. Use `--allocation-study` for an explicit
conditional study; this does not waive mismatched budget inputs or establish an
installation-screened result. Legacy reference inputs have no selected equipment fit.
