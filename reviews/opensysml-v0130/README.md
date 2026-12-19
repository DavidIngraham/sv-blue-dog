# OpenSysML v0.13.0 compatibility review

This is the historical 12863d72 compatibility baseline, before domain extraction.
The [completed portable migration](../../docs/archive/failure-analysis-migration.md)
supersedes its active pin, library boundary and bootstrap instructions. Its
measurements below retain their original runtime identity.

The compiler compatibility stack is rebased onto official v0.13.0
`df402e904b2d227aef4718b908adcf3630241706`. The complete compiler pin, tree,
source archive checksum and Go toolchain are in
`tools/boat_analysis/model/opensysml.json`. The FailureAnalysis extension pin
remains `38097bbc0198767590c58f89796a436678319924`.

The eight authoritative model files, study equations and SciPy/SLSQP optimizer
are unchanged. The previous tested compiler `5578dbc8b56b4f892d9cbf3fd137a1a0cb52cf9c`
and its [acceptance receipt](../archive/opensysml-upgrade/validation-summary.json) remain
available for rollback. The original validation [A/B harness](../archive/opensysml-ab/README.md)
remains unchanged.

From a clean checkout, install the pinned compiler before resolving its Python
client, then use the ordinary application entry points:

```sh
python3 tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing
export OPENSYSML_BINARY="$PWD/.tools/develop-12863d72c/sysml"
uv run pytest libraries/sysml-python/tests
(cd examples/thermal && uv run --project ../.. pytest)
PYTHONPATH=. uv run python reviews/standalone-gorge-challenge/validate_numerics.py
uv run python -m tools.publishing.build
```

`--source /path/to/OpenSysML` is an optional installer override that archives the
same verified Git tree. It does not substitute a different compiler revision.

The retained compatibility layer includes FailureAnalysis execution and views,
standalone Python dataclasses and the separately tested SysPresent browser
contracts. The stock-library architecture experiment is a separate review:
[portable FailureAnalysis design](https://github.com/DavidIngraham/sv-blue-dog/tree/review/failure-analysis-stock-v0130-20261126/reviews/failure-analysis-stock-v0130).
It does not change active library or renderer architecture.

See `validation-summary.json` for the final measured gates, command boundaries,
artifact provenance and explicit exceptions. An initial run interrupted by disk
exhaustion is not a completed full-suite pass.

The measured application gates pass: 1,177 tests in 82 modules, 33 reusable
runtime tests, four thermal-example tests, nine numerical study runs and all
297 constraints (zero saved-array differences), 38 published pages and the
unchanged 85-tool MCP catalog/schema. The public-source bootstrap produces
byte-identical binaries to the local build.

One compiler gate remains red: its full JavaScript/WASI suite passes 24 of 25
top-level tests, with the only failed leaf measuring the combined module at
12,650,679 bytes gzipped against the unchanged 12,600,000-byte budget. Native
package checks, runtime/wire cases, build, vet, lint and extension pin checks
pass. Optional external-engine/document-backend cases remain skipped as recorded
in the receipt. This size exception stays visible for review.
