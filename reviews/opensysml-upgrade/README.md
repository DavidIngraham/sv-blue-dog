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

The earlier numerical comparison matched all nine study reports and the 297-constraint optimizer contract exactly, including every saved numeric array. Final regression results and published source bootstrap receipts are recorded in the task evidence.

## Rollback

The original Blue Dog checkout is retained at `rollback/bluedog-680a36b`, with the original tool pin and binary directory `.tools/develop-23ca2e2f0`. The [A/B harness](../opensysml-ab/README.md) remains independent of the active installer and accepts either binary explicitly. Its v0.12.1 comparison records missing fork-specific libraries as incompatibility, with no speedup claim.
