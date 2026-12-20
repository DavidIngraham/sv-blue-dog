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
| `--suite tooling` | `tests/tooling`, project tests and reusable Python library tests |
| `--suite publication` | All `tests/tooling/publishing` checks; full-site consumers share one build |
| `--suite regression` | All application modules except the native benchmark module |
| `--suite benchmarks` | Only the native implementation benchmarks |
| `--suite acceptance` | All application modules including native benchmarks, with isolated native services |

Suite and module time limits live in [tools/test-suites.json](tools/test-suites.json).
Use `--budget-seconds` or `--module-timeout` for a local override. A timeout
fails the run and retains its partial results. Use `--keep-going` to collect
additional assertion failures.

## What runs on GitHub

| Change | Checks | Publish on main |
| --- | --- | --- |
| Public articles or browser UI | Fast suite, SC-01 preparation and a real site build with link and browser checks | Yes |
| Standalone electronics, test equipment and shared footprints | Fast suite, prototype host tests and hardware contracts | No |
| Shore service, field gateway or operator interface | Local closure preparation, locked edge and service checks, loopback service test | No |
| Onboard Rust peripherals, shared boot code or root Cargo workspace | Prototype tests plus locked Rust host checks and Cortex-M builds | No |
| Hardware files consumed by the installed simulator | Prototype checks, affected simulator checks and public site | Yes |
| Repository guides | Fast suite and SC-01 preparation | No |
| Models, native simulator and H1 | Fast suite, selected SC-01 and simulator checks, public site and Rust tests for native changes | Yes |
| Unknown paths, shared dependencies or unavailable base | All bounded release checks, including hardware and Rust | Yes |
| Untested revision at 07:23 UTC or manual Model and documentation dispatch | Full acceptance including regression, benchmarks, combined exports, evidence, packaging, hardware, public site and runtime portability | No |

Run `bash tools/peripherals/check.sh` from the root for the [peripheral workspace](Cargo.toml). Install rustfmt, Clippy, host GCC, Arm binutils and the Rust targets `thumbv6m-none-eabi`, `thumbv7em-none-eabihf` and `thumbv8m.main-none-eabihf`. The [sailing simulator](projects/sailing/README.md) keeps its independent lockfile. Run its Cargo commands in `projects/sailing`. Reference C fixtures remain part of the firmware comparisons. The firmware route does not authorize flashing or activation.

The [shore service](projects/shore/API.md#fleet-operations) uses separate locked workspaces for `edge`, `station` and `server`. The station builds natively and for `wasm32-unknown-unknown`. The [paired trace](projects/shore/server/tests/fleet.py) drives a disposable loopback service and the worker binary with the same fleet records, reviews and retries. Point it at the debug server and release WebAssembly binary. The [existing HTTP tests](projects/shore/server/tests/smoke.py) also cover device scopes, transfers, revocation and rollback. CI sets `BLUE_EDGE_PIN` to the [synthetic map package](projects/shore/edge/prepare.py). Clock and edge tests run on affected changes. No test credentials or software results confer field authority.

A change to the station alone does not publish the site. If a change also affects the public simulator, run a short [hosted exercise](projects/shore/web/tests/fleet.mjs) against the generated cartridge. Full acceptance runs the longer station tests, builds the isolated [static fleet](tools/shore/fleet.sh), checks [mixed radio delivery](projects/shore/web/tests/gateway.mjs) and exercises the app using an ordinary loopback file server. The Pages upload includes the browser station. It excludes the hosted executable, accounts and journals.

The [R1 geometry and steering study](projects/hull/cad/SC01/Rudder/README.md) has a bounded regression in `projects/hull/tests/test_rudder.py`. Rebuilding the native CAD and running the two-grid section study require local SolidCraft and a C++17 compiler. The [shaft calculations](projects/servo/cad/README.md#reproduction) check the gearbox, voltage, shaft inertia and seal assumptions. Run `uv run python -m tools.testing projects/servo/tests/test_cartridges.py` for bounded checks of the drawings and numerical limits. The longer `projects.servo.analysis.installed` and `projects.servo.analysis.steering` comparisons use the same native binary, loading ledger and weather seeds. Regenerate those jobs in order when the physical configuration changes.

The site build also writes private regression fixtures. Check the Columbia reach with `BLUE_BROWSER=chrome node projects/sailing/replay/hood-lyle-check.mjs build/analysis/shore/research/solar.html build/analysis/browser`. Use `msedge` for a local Edge installation. The independent geography tests run with `uv run python -m tools.testing projects/hull/tests/test_hood_lyle.py`.

Every route checks repository links and prepares SC-01. The hardware route
also checks both SWD adapters against their released board layouts with
`uv run python projects/swd/analysis/check.py --check`, leaving the kit intact.
[Routing](tools/ci.py) combines all changed paths. Pushes compare with the last
successful push so a failed or superseded change remains in scope. Pull requests
use the base commit. Both sides of renames count. No push or pull request
selects the combined historical exports or the full regression suite.
Preview the committed diff with `python -m tools.ci --base <full-sha>`.
The `focused` output lists fixed test modules selected for that change.
The 600-second focused budget includes collection. An error or timeout blocks
deployment. Each night a small job checks GitHub Actions history before checkout.
It skips both acceptance and portability when the same default-branch commit
already passed a scheduled or manually dispatched full run. Both jobs must
succeed for the revision to count as covered. Push and PR checks
do not count. Failed or cancelled runs leave an untested revision eligible for
retry. Missing history or a lookup error runs the checks. Manual dispatch always
forces acceptance, even on an unchanged revision.
Use `--nightly` or `--complete` to preview the same acceptance plan.

Check the generated Fleet application at its Pages subpath before upload.
Run `node projects/shore/web/tests/pages.mjs build/site build/analysis/browser/pages quick`
for Watch, the simulation and link routing. Run
`node projects/shore/web/tests/experiments.mjs build/site build/analysis/browser/pages`
for the Simulation dock, paired seeds, leak probes, exports and mobile coverage.
Compare the native and WebAssembly probe results directly with
`node projects/sailing/replay/twin-check.mjs build/analysis/shore/research chrome build/analysis/browser`.
Use `msedge` for Edge. The optional manual Gorge replay also regenerates the
expensive historical plots. The portability matrix runs alongside acceptance
and can also run independently on runtime and dependency changes or on demand.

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
