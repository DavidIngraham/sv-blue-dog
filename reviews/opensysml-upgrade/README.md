# November OpenSysML baseline upgrade

Native source: `8b67ddd3fe46a60eee9ad4284f147bbbc48c9c27` in DavidIngraham/OpenSysML.
Official develop base: `318c3e02b059fe67f869cfc2dc7a9624e5a39536` (contains the verified November 22 `00a68e3a61` nightly).
Extension source: `38097bbc0198767590c58f89796a436678319924` in DavidIngraham/OpenSysML-Extensions-Library.
SysPresent uses a separately reviewable browser layer derived from the same upstream and library revisions.

## Reproduce

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing
export OPENSYSML_BINARY="$PWD/.tools/develop-8b67ddd3f/sysml"
uv run pytest packages/sysml-python/tests
(cd examples/thermal && uv run --project ../.. pytest)
PYTHONPATH=. uv run python reviews/standalone-gorge-challenge/validate_numerics.py
uv run python -m tools.publishing.build
```

For unpublished local review commits, use `install.py --source ../opensysml-upgrade` with a checkout containing the exact pinned commit. The installer uses the committed tree, so local edits cannot masquerade as the pin. Published source bootstrap must pass before the review is handed off as reproducible.

## Compatibility boundaries

The exact eight authoritative inputs are unchanged. Old pin `23ca2e2f0f1fae4da6bc3e1488951cb017ed43e2` emits no diagnostics; the candidate emits seven name-conflict warnings for the existing Weather::Sensitivity `result` overlap with Case::result. Both validations exit zero. Diagnostic parity fails and the A/B harness preserves the complete difference. Tests enumerate these exact warnings and reject additional static diagnostics; production reports retain them.

Native omitted parameter multiplicities now arrive as collections. The application checks cardinality at scalar boundaries, preserves all native input/output fields and leaves explicit ranges as sequences. Generated C uses native numeric sequences through a normalized ABI adapter. SciPy/SLSQP and authoritative equations are unchanged.

The final numerical comparison matches all nine study reports and the 297-constraint optimizer contract exactly, including every saved numeric array (maximum absolute difference zero). The complete inventory passes all 1,177 tests across 82 modules, with no failures, errors or skips. The explicitly enabled reusable runtime adds 33 passing tests; the thermal example adds four. Publishing builds all 38 pages. MCP retains all 27 baseline tools in its 85-tool catalog and executes the unchanged failure review.

A fresh checkout installed the publicly reachable pinned source archive, verified its checksum and all 17,461 source files, synchronized the locked Python dependencies, validated the exact eight inputs and rebuilt all three binaries byte-for-byte identically. Compact receipts are in [validation-summary.json](validation-summary.json). Raw local traces remain under `build/`.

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
contracts are a separate descendant layer, with native/WASM differential checks.

## Rollback

The original Blue Dog checkout is retained at `rollback/bluedog-680a36b`, with the original tool pin and binary directory `.tools/develop-23ca2e2f0`. The [A/B harness](../opensysml-ab/README.md) remains independent of the active installer and accepts either binary explicitly. Its v0.12.1 comparison records missing fork-specific libraries as incompatibility, with no speedup claim.
