# Blue Dog on stock OpenSysML

Blue Dog now selects the unmodified upstream 0.13.0 compiler and Python client.
Standalone record generation lives in the generic
[`opensysml-python-extensions`](../../libraries/opensysml-python-extensions/README.md)
package in this repository. It uses a separate namespace and public native APIs,
with no boat imports, replacement parser, monkey patches or compiler changes.
SysPresent and the globally connected MCP service are outside this change.

Baseline: `4da29a1093d3f9daba637547229c40599c13b324`.
Upstream: `df402e904b2d227aef4718b908adcf3630241706`.

## Migration evidence

The standard installer downloaded and verified the public upstream archive without
an existing fork checkout. All four tools report the stock revision; the installed
Python client matches upstream source. Both runtime profiles select that release.
The extension is separately packaged and versioned. Runtime provenance includes
its source, so changing the generator invalidates prepared contracts.

- All 21 prepared export schemas, defaults and generated C/check code match the
  previous baseline exactly. Model and library hashes are unchanged. Generated
  Python differs only in its generator attribution comment.
- All 21 mass output values match exactly.
- 54 runtime/extension tests and four thermal example tests passed.
- Separately installed wheels passed all 12 extension tests and four independent
  thermal tests; imports were verified to come from the isolated environment.
- The complete 39-page publication and the real failure-analysis review passed.
  DFMEA remains 15 modes, 13 critical/unresolved, 15 open, readiness false;
  functional and concept readiness also remain false. Software success does not
  close the engineering findings.
- Derivation queries now use stock `ownedEndFeature` instead of the fork's
  `connectorEnd` convenience property. The requirements table is byte-identical;
  all 67 OOSEM derivation rows match. The six affected audit tests pass.

The previous full application sweep was **stopped at the owner's request** after
63 of 83 modules completed (33.6 minutes of completed-module time). It had one
failing module, the OOSEM query fixed and rechecked above. Twenty modules were not
completed. Full acceptance remains pending; none of the focused results below
substitutes for that gate. No new full sweep was started.

See [validation.json](validation.json) for counts, timing and artifact hashes, and
[failure-analysis-receipt.json](failure-analysis-receipt.json) for native review
provenance. Detailed local logs remain under `build/`.

## Test workflow improvements

The [local test runner](../../TESTING.md) defaults to a bounded fast selection,
stops on failure, kills its owned process tree on timeout/cancellation and retains
an explicit partial result. Full application acceptance is an explicit CI/release
mode. Module process isolation is preserved.

The 12 publication-consuming modules share one fresh site per run, checked against
input and output hashes. Two real tests in different modules passed in 92.1 seconds:
90.4 seconds for the first module and 0.77 for the second, with exactly one build.
Changed sources, damaged output and a failed build cannot be silently reused.
Source-mutating tests retain isolated files.

Seven native ABI checks now share one immutable compiled fixture, with a separate
copy for the source-change test. They passed in 71.1 seconds, compared with 145.9
seconds for those cases before the change. Concurrency, output copying and cache
invalidation checks remain. The final fast suite passed 95 tests in 11.6 seconds. It excludes native
integration and publication checks. Detailed timing is in `validation.json`.

## Local cleanup and boundaries

[cleanup.json](cleanup.json) records removal of three verified obsolete fork caches
and one abandoned publication staging directory: **726,769,496 bytes freed**.
Cached client sources and build copies matched their source archives; all original
commits remain available in the existing compiler checkout. The fourth apparent
cache was a symlink into the editorial checkout: only the link was removed.

The active environment, stock toolchain, installer, historical evidence, unique
handoff archive and all useful source changes were preserved. The temporary wheel
proof environment was removed after verification; its wheels and logs remain.
Original editorial Blue Dog (58 tracked changes, 287 untracked files) and SysPresent
(six tracked changes) were untouched. The clean compiler and standalone SysPresent
checkouts retain their original commits.

Blue Dog no longer requires a fork pin. SysPresent still has its own pins, and the
connected MCP service reported `develop-62b904178` against the older Windows model
workspace; that service was not used as acceptance evidence. Full regression and
cross-platform CI remain outstanding. No push, PR or deployment was performed.

## Windows foreground checkout handoff

On 27 November 2026, the owner requested the migration branch in the existing
Windows checkout at `C:\Users\davin\OneDrive\Documentos\Personal Projects\SV Bluedog`.
That checkout advanced from `f59cf124` to `89d9ddb` (45 commits); no ignored-file
conflicts were present. Its shared `.git` directory also owns the WSL worktrees.
The WSL gorge-challenge worktree retains its files at detached commit `89d9ddb`;
the migration branch is now active in Windows. Neither checkout was deleted.

Windows checkout conversion exposed a checksum mismatch in the FailureAnalysis
license. Git attributes now preserve the versioned library's exact bytes, and
the original license bytes were restored. All three library units verify.
The test-runner unit checks passed natively on Windows: eight passed and one
POSIX-only test skipped in 1.50 seconds. No full suite was started.

This transfers source and history, not Linux binaries or environments. The
Windows stock compiler bootstrap, environment synchronization and model/solver
preparation remain pending; Go was not available on the Windows PATH. Earlier
stock model/solver evidence remains explicitly WSL evidence.

## Windows build-folder cleanup

The four handwritten scripts under `build/` were obsolete scratch work: a
hard-coded Linux compiler stall probe, an old fork MCP probe, an external-blog
preview proxy and a one-off screenshot command. They were removed along with
11 superseded debug outputs. No reusable script needed promotion. Copied browser
assets are generated output whose maintained sources remain in the blog repo.

[`build-cleanup.json`](build-cleanup.json) records the removed files, remaining
reviewed targets and hashes of retained files. Automatic approval review blocked
recursive cleanup, so these directories are **still present, pending approval**:

- `build/blog-preview`
- `build/convergence-preview`
- `build/course-preview`
- `build/oosem-views`
- `build/preview`
- `build/prototype`
- `build/risk-preview`
- `build/site` (old revision `2aadc435`, 26-page manifest)
- `build/srr-preview`
- `build/srr-site` (old revision `023b224c`, 25-page manifest)

Analysis data, performance records, geometry/export outputs, test evidence and
two rendered Markdown snapshots were retained and their bytes checked unchanged.
The Markdown snapshots were retained because their provenance was not fully
established. No Windows toolchain build or long test suite was started.
Maintained-script placement and output-retention rules are now in `AGENTS.md`
and `TESTING.md`; the existing `build/` ignore rule remains appropriate.

## Tools readability pass

Ruff 0.17.6 formatting and public-interface documentation checks now cover all
129 maintained Python files under `tools/`, with 335 added docstrings and a
separate lightweight CI job. The executable ASTs match `8f13bdd` after stripping
docstrings; all files compile. Focused Windows checks passed in 4.6 seconds
(25 passed, one platform-specific skip). Study tests could not collect because
the existing environment lacks PyYAML. This is not full native acceptance.
See [`tools-style.json`](tools-style.json) for the validation scope. Prepared
outputs need regeneration because source fingerprints have changed.

The old `scripts/` folder contains only 45 cached `.pyc` files and no source.
Automatic approval review blocked deletion; it remains in place.
