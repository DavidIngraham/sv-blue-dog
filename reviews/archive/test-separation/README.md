# Test separation review — 2026-11-28

The editing pass and subsequently approved validation are complete. **796 checks
passed; two Windows capability checks were skipped.** There are no unreported
collected checks or unresolved failures. See [the validation record](validation.json).
The original editing pass ran no tests; execution began only after owner approval.

## Ownership

The engineering question is whether the identified model configuration is internally
consistent and satisfies its modeled objectives. OpenSysML supplies the execution,
semantic queries and verdicts. Python orchestrates that work; it does not supply a
second catalog of design values, relationships or expected engineering decisions.

- `tests/model/` contains consistency, organization, model-defined objective and
  configuration-bound external geometry checks.
- `tests/tooling/` contains runtime, analysis implementation, evidence transport and
  publishing checks. Package and standalone example tests remain with their tools.
- Native `Case.suite` separates model objectives from external implementation
  benchmarks. SysML authorship alone does not make a benchmark vessel validation.
- Native `Fixture` annotations supply adapter input variants without expected
  engineering outputs. Adapter comparisons obtain their reference from fresh
  native execution.

See [the ownership guide](../../tests/README.md) and
[suite instructions](../../TESTING.md). Suite selection, markers, imports, fixture
paths, CI/documentation references and shared provenance support were updated.
The OOSEM model folders remain in place.

## Removed and retained

Removed copied predicate truth tables, fixed policy classifications, relationship
and diagram catalogs, literal publication prose checks, copied equation results,
and assertions that current results must reproduce archived engineering verdicts.
This includes prior Python expectations that had merely been relocated into SysML.

Examples include native class-detection and navigation-policy catalogs, frozen
archive acceptance/replay outcomes, mass and energy expected totals, and structural
acceptance snapshots. Adapter-relevant inputs remain where they support an actual
implementation comparison. Historical evidence retains its original provenance;
it is not used as the expected result of the current design.

Independent benchmarks of external numerical integration, geometry, interpolation,
simulation and tool transport remain tooling checks. Model objectives retain their
authoritative requirement or analysis bindings. Neither category establishes
physical qualification by itself.

## Static inventory

| Previously inventoried native cases | Disposition |
| ---: | --- |
| 932 | Removed duplicate or otherwise unsuitable checks |
| 79 | Converted to input-only adapter fixtures |
| 18 | Retained as model checks |
| 112 | Retained as external implementation/tooling benchmarks |
| **1,141** | **Total reviewed** |

The reviewed native sources decreased from 14,331 to 2,136 lines: **12,195 lines
removed**, including 59 emptied source files. This is the source scope with retained
pre-edit snapshots, not a whole-repository diff against an earlier commit.

The original 85 root Python test modules contained 393 test definitions; the
reorganized `tests/` tree contains 362. Across that tree plus package, experiment
and example tests, the source inventory records 14 model and 402 tooling test
definitions. Parameterization and native discovery expand these definitions;
these are **not collected test counts or passing results**.

Review records:

- [Counts and execution status](summary.json)
- [Python file dispositions](python-dispositions.json)
- [Remaining Python definitions](python-definitions.json)
- [Native case dispositions](native-dispositions.json)
- [Native source ownership](native-ownership.json)
- [Removed empty sources](removed-empty-sources.json)

Native authoring receipts are retained alongside these records. The earlier
`reviews/test-ownership/` review is historical and superseded. One-shot editing
scripts and old migration recipes must not be rerun as validation commands.

## Executed validation

| Scope | Passed | Skipped |
| --- | ---: | ---: |
| Model, including 18 native objectives | 35 | 0 |
| Tooling, including 112 native external benchmarks and reusable packages | 685 | 2 |
| Publishing | 72 | 0 |
| Independent thermal example | 4 | 0 |

The skips are a POSIX process-group termination check and a symbolic-link check
that requires a Windows privilege unavailable to this account. Native numerical
tests execute on Windows using the installed GNU compiler. No other skips remain.

Validation used OpenSysML v0.13.0 at pinned commit
`df402e904b2d227aef4718b908adcf3630241706`; the MCP workspace and installed binary
matched the checkout. One preparation completed. Model checks took 63 seconds;
the 112 external benchmarks took 991 seconds, dominated by external invocation
cost. The full site built successfully and its link, fragment and native rendering
checks passed. JUnit, per-module logs and retained failed/interrupted attempts are
identified in [validation.json](validation.json). Final coverage is assembled from
completed runs and focused reruns, not from incomplete attempts. This is not a
single CI/release acceptance invocation or an installed-wheel portability gate.

Corrections found during execution:

- Fixed the moved declarative-study fixture path, native recovery evaluation scope,
  and an empty-objective runner control that previously failed before reaching the
  intended completeness check.
- Selected the installed GNU compiler explicitly, supplied the pinned compiler to
  package tests, and removed obsolete Linux-only numerical guards. Removed the
  Windows per-observation weather fallback: the whole weather module now passes
  in 10 seconds through the compiled batch adapter.
- Replaced Unix-only pipe waits in the LSP and Node rendering transports, repaired
  damaged Unicode test fixtures, and handled read-only generated Windows outputs.
- Made the default concept export read current IC-01 inputs from SysML, recording
  current source/runtime provenance. Explicit historical exports retain their
  strict source checks; old evidence hashes and outcomes were not rewritten.
- Gave the large external benchmark module an explicit measured budget while
  retaining shorter limits for ordinary modules. The runner reports 30 slowest
  checks and supplies the pinned OpenSysML executable to package tests.

Formatting, the pinned tools lint gate and test undefined-name/import checks pass.
The [current assessment](../../docs/current-assessment.md) records model execution
separately from physical evidence. This validation addresses execution completeness,
provenance and environmental failures (V&V checklist V09–V11 and V14); it does not
qualify the boat or change engineering acceptance policy.
