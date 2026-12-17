# Testing Blue Dog

For SC-01 use `uv run python -m tools.boat_analysis.cli prepare`, then `uv run python -m tools.testing tests/tooling/runtime/test_science.py tests/tooling/runtime/test_passage.py`. Check the public site with `uv run python -m tools.publishing.build`.

For historical tests, numerical exports, combined publication regression and full acceptance first run `uv run python -m tools.boat_analysis.cli prepare --scope combined`. The shared test site includes the archived articles for their original view assertions.

Local feedback should be bounded and match the change. The default command runs
the explicitly listed fast suite, stops at the first failure, and has a 120-second
total budget. It is not full acceptance.

```sh
uv run python -m tools.testing
uv run python -m tools.testing tests/tooling/runtime/test_oosem_audit.py --budget-seconds 60
uv run python -m tools.testing tests/tooling/runtime/test_protocol_values.py::test_name --list
```

Use a real node ID from pytest collection in place of `test_name`. Files,
directories and pytest node IDs are supported. `--list` collects the exact
selection without executing fixtures. Fast-suite membership is explicit in
`tools/test-suites.json`; adding a slow test there is a deliberate choice.

| Mode | Scope |
| --- | --- |
| `--suite fast` | Listed low-cost modules; excludes live-service and publication checks |
| `--suite model` | `tests/model`: native consistency, identified configurations and model-defined objectives |
| `--suite tooling` | `tests/tooling`, reusable package tests and the navigation adapter |
| `--suite publication` | All `tests/tooling/publishing` checks; full-site consumers share one build |
| `--suite acceptance` | Complete configured application inventory, with isolated native services |

Every invocation has a wall-clock budget declared in `tools/test-suites.json`:
120 seconds for fast checks, 900 for model, 3,600 for tooling/acceptance, and 1,800
for publication/focused runs. `--budget-seconds` overrides it. Modules normally
have 300 seconds; the external implementation benchmarks share a 1,200-second
module budget based on their observed subprocess cost. `--module-timeout`
overrides the configured module budget. A timeout, interruption or incomplete selection is never reported
as passing acceptance. `--keep-going` explicitly opts into collecting further
failures. Full acceptance remains the CI/release gate; package and installed-wheel
checks are separate CI stages. Do not automatically run the full inventory after
every local edit.

Each run retains its own collection, logs, JUnit files and `summary.json` under
`build/test-results/`; `latest.json` identifies the newest run. The summary records
its scope, selected tests, completed modules, timing, site-build count and whether
the selected tests finished. Cancellation terminates the owned subprocess tree
and records partial results as interrupted.

The runner supplies the checkout's pinned `OPENSYSML_BINARY` to child processes,
including reusable package tests, so compiler discovery does not silently skip
those tests. Native C compiler selection remains explicit through `CC`.

Modules that read the published site share **one fresh build per run**.
This is a run-scoped artifact, not a cache of earlier acceptance. Source and
compiler fingerprints must remain unchanged, and generated output hashes are
checked before reuse and at completion. A failed or interrupted site build is
not retried by each subsequent module. Source-mutating tests retain separate
model snapshots and temporary files.

Read-only native ABI tests also share one immutable compiled fixture. The test
that changes C source gets its own copy and compilation; concurrency, output-copy
and stale-build checks remain intact. Numerical production caching is unchanged.

## Ownership and current validation status

[The test ownership guide](tests/README.md) separates engineering model execution
from software checks. Native `Case` metadata selects either the model or tooling
suite. Native `Fixture` metadata supplies inputs for adapter parity; fixtures have
no copied engineering verdicts. Historical projections are checked for fidelity
and provenance, not required to reproduce old outcomes under current equations.

The separation editing pass is complete. David approved the validation phase on
2026-11-28. Execution records, rather than formatting or authoring receipts,
establish which checks have passed; see `build/test-results/` for individual runs.

## Generated output maintenance

On Windows, the pinned native exporter requires a GNU-compatible C compiler;
MSVC cannot compile its generated C. Set `CC` to the compiler executable and put
its directory on the process `PATH` before preparation or tests. For the installed
private toolchain in this workspace:

```powershell
$env:CC = "$env:USERPROFILE/.cache/bluedog/toolchains/w64devkit-2.10.0/w64devkit/bin/gcc.exe"
$env:PATH = (Split-Path $env:CC) + ';' + $env:PATH
```

This changes only the current shell environment. Native-adapter tests run on
Windows too; a missing or incompatible compiler is an environment failure rather
than a passing or silently skipped model check.

`build/` is ignored because it contains generated output, not maintained source.
Put reusable scripts in `tools/`, package tests beside their package, and retained
review checks in `reviews/<topic>/`. JavaScript copied into a generated site is
output; its source belongs in the publishing assets or the owning website repo.
Do not fix or extend a generated copy in place.

Keep analysis work products in `build/analysis` while they are needed. Accepted
engineering evidence belongs in `evidence/runs/` with its original provenance;
a generated directory's age alone does not establish that its contents are safe
to delete. Keep test/performance records needed to compare changes. Remove stale
preview sites, superseded debug probes and abandoned staging output after checking
references and active processes. Site output can be regenerated with
`python -m tools.publishing.build` after the pinned environment is prepared.
Do not use a blanket `git clean -fdx` for this checkout.

## Python style checks

The current style gate covers maintained Python under `tools/`. Ruff 0.17.6 is
pinned in `pyproject.toml`; tool execution does not need the model compiler or a
project environment sync:

```sh
uvx --from ruff==0.17.6 ruff format tools
uvx --from ruff==0.17.6 ruff format --check tools
uvx --from ruff==0.17.6 ruff check tools
```

The lint rules require module, public-class, public-function and public-method
docstrings. Human review still checks whether those docstrings explain the real
contract. Generated exports and ignored environments are excluded. The separate
Python style CI workflow runs these checks without starting OpenSysML or solvers.
Other maintained Python directories can adopt the same formatter in subsequent
passes; the present gate does not claim they have already been reformatted.

Formatting and docstrings change source digests even when executable syntax is
unchanged. Regenerate prepared outputs before running analyses, and retain old
archived results against their original revision. Never update old evidence hashes
merely to make a style-only change appear compatible.
