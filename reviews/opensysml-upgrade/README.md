# November OpenSysML baseline upgrade

Native source: `5578dbc8b56b4f892d9cbf3fd137a1a0cb52cf9c` in DavidIngraham/OpenSysML.
Official develop base: `318c3e02b059fe67f869cfc2dc7a9624e5a39536` (contains the verified November 22 `00a68e3a61` nightly).
Extension source: `38097bbc0198767590c58f89796a436678319924` in DavidIngraham/OpenSysML-Extensions-Library.
Blue Dog and SysPresent now share the same source commit, official upstream base and extension revision. The composed browser/export layer remains separate from the thin execution engine.

## Reproduce

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing
export OPENSYSML_BINARY="$PWD/.tools/develop-5578dbc8b/sysml"
uv run pytest packages/sysml-python/tests
(cd examples/thermal && uv run --project ../.. pytest)
PYTHONPATH=. uv run python reviews/standalone-gorge-challenge/validate_numerics.py
uv run python -m tools.publishing.build
```

For unpublished local review commits, use `install.py --source ../opensysml-upgrade` with a checkout containing the exact pinned commit. The installer uses the committed tree, so local edits cannot masquerade as the pin. Published source bootstrap must pass before the review is handed off as reproducible.

## Compatibility boundaries

The exact eight authoritative inputs are unchanged. Old pin `23ca2e2f0f1fae4da6bc3e1488951cb017ed43e2` emits no diagnostics; the candidate emits seven name-conflict warnings for the existing Weather::Sensitivity `result` overlap with Case::result. Both validations exit zero. Diagnostic parity fails and the A/B harness preserves the complete difference. Tests enumerate these exact warnings and reject additional static diagnostics; production reports retain them.

Native omitted parameter multiplicities now arrive as collections. The application checks cardinality at scalar boundaries, preserves all native input/output fields and leaves explicit ranges as sequences. Generated C uses native numeric sequences through a normalized ABI adapter. SciPy/SLSQP and authoritative equations are unchanged.

The current shared source passes all 1,177 tests across 82 modules with no
failures, errors or skips. The explicitly enabled reusable runtime adds 33
passing tests and the thermal example adds four. All nine study reports and
297 constraints match exactly, with maximum absolute difference zero in every
saved numeric array. Publishing builds 38 pages. MCP retains all 27 baseline
tools within its 85-tool catalog and executes the unchanged failure review;
existing input schemas are preserved, with optional additions and three relaxed
required sets.

A fresh checkout installs the public pinned source archive, verifies its checksum
and all 17,469 source files, synchronizes the locked Python client, validates the
exact eight inputs and rebuilds all three executables byte-for-byte identically.
Current compact receipts and build/test commands are in
[validation-summary.json](validation-summary.json). The earlier candidate's
receipts remain in [validation-8b67ddd3.json](validation-8b67ddd3.json).

The exact source pin also passes its complete native Go module gate: 141 tested
packages and 27 packages without tests. The tools module, lint, build, vet,
extension-vendor/engine-contract and documentation gates pass. Complementary JS
and WASI batches cover every WASM test function and target branch, including
wire/default-protobuf compatibility, command budgets, rendering and runtime
behavior. Generated architecture caches were rotated to fit the task's 32 GiB
disk; the receipt records both commands. The nine-root, 951-case Java API referee
passed at `6975609`; the exporter, libraries and referee paths are unchanged in
the final source. That external comparison was not repeated at the final SHA.
The final source's native export and model integration suites do pass.

## Fork replay

The five commits unique to the original Blue Dog fork were replayed deliberately:
`4fd6fe7f4` → `5b2e30cd2` (standalone dataclasses), `e002f1668` → `f61e52205`
(field order and numeric scalars), `1a44d05cd` → `bba91721e` (FailureAnalysis and
fault-tree rendering), `d29627945` → `bd646ae64` (causal traversal), and the old
library pin `23ca2e2f0` → `16ffd396b` plus `40774d857` (current library port and
explicit scalar review result). Obsolete self-model counts were regenerated and
adjudicated against the current upstream; failure behavior was retained.

The current upstream already provides MCP. The candidate handshake retains all
27 baseline tools within its 85-tool catalog and executes the actual Blue Dog
failure review. SysPresent's identity, declaration export and exact release
contracts remain separately reviewable commits in the shared source, with
native/WASM differential checks.

## Rollback

The original Blue Dog checkout is retained at `rollback/bluedog-680a36b`, with the original tool pin and binary directory `.tools/develop-23ca2e2f0`. The [A/B harness](../opensysml-ab/README.md) remains independent of the active installer and accepts either binary explicitly. Its v0.12.1 comparison records missing fork-specific libraries as incompatibility, with no speedup claim.
