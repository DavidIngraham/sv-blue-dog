# Native model execution migration

27 November 2026. This implements the broader model-execution scope agreed after
the [initial duplication audit](../test-logic-duplication/README.md). Its baseline
is the working tree after the earlier adapter changes, not a clean Git HEAD.

The engineering question is whether scenarios, criteria and dispositions can run
from the authoritative model without a parallel Python implementation. The subject
is the current Blue Dog model plus explicitly synthetic fixtures. Passing these
cases establishes software regression behavior, not accepted vessel evidence.

## Ownership

`BlueDog::Verification::Regression::Cases` discovers annotated cases through the
pinned native document-query API. The runner reports each analysis or requirement
usage separately. SysML owns inputs, independent reference expectations, production
assessment calls, state transfer and expected missing-input outcomes. Python checks
execution completeness and transports native verdicts to pytest/JUnit.

| Family | Executable model content | Retained external boundary |
| --- | --- | --- |
| Appendages | Named geometry assessment, five criteria, rejected geometries, worksheet reference and stock/load arm | External geometry and numerical solver benchmarks |
| Structural acceptance | Evidence-aware material, deflection, strength, clearance, buoyancy and aging cases | Client input isolation and CLI parity |
| Executable requirements | Explicit threshold, truth-table and missing-observation cases | Native runtime transport |
| Energy | Campaign histories, harvest overlap, finite versus repeatable operation, supply limits and verification dispositions | Numerical integration and model/client transport |
| Sailing | Polar demand, duration, exposure, evidence limits and numerical references | External aerodynamic and hull models |
| Recovery and sail trades | Reserve demand, invalid inputs, diameter sensitivity and mandatory/provisional trade distinctions | Actual propulsion and rig evidence remains open |
| Reliability | Exposure, demonstration, duration, evidence eligibility and open failure-analysis disposition | Rendered trace links and independent reliability algorithms |
| Interfaces | Observation freshness, command expiry and consumer-gate composition | Schema/export contracts, missing arguments and mutation sensitivity |
| Class detection and encounters | Class-specific evidence, response criteria, timing epochs, relative motion and historical references | Interleaving, CLI parity and physical encounter simulation |
| Sizing | Replay-margin boundaries, coarse-search predicate and convergence screening | SciPy search, geometry, numerical residual calculation and archived-record fidelity |
| Configuration and equipment | Installation completeness, resource-account presence, acoustic allowances and recovery applicability | Source-owner mutation, provenance, projection and publication checks |
| Mission behavior | Sequenced abort, restart, capsize, safety, qualification and actuation cases | Adapter state persistence, serialization, event scheduling and achieved-motion simulation |
| Evidence eligibility | Every required review precondition and explicit incomplete-evidence cases | File integrity, procedure/configuration identities and publication |

The optimizer and convergence driver call native screening calculations. Numerical
solvers still produce observations externally. Existing thresholds and strict versus
inclusive boundary conventions are retained; this is not a change in owner policy.
Historical projections and accepted evidence are not rewritten.

## Native capability findings

The pinned OpenSysML v0.13.0 revision is
`df402e904b2d227aef4718b908adcf3630241706`. The connected MCP server reported
`develop-62b904178`, so model operations used the matching private native service
and Python client in the existing WSL validation checkout.

Nested analysis outputs, verification verdicts, direct requirement evaluation and
sequenced procedural actions execute natively. Case composition needs named outputs
for predicates used by a parent analysis. Reusable example definitions provide
independent fixture instances; subsetting a single example occurrence aggregates
its alternatives and is unsuitable for that purpose. Inputs intended for scenario
overrides use `default =`, preserving their values while allowing native bindings.

The runner rejects empty inventories, unsupported annotated kinds, empty objectives,
unevaluated objectives and unrelated errors. Mutation controls must demonstrate that
a changed production predicate fails its model-owned regression expectation.
The pinned client accepts positional calculation arguments; named inputs are
available for analysis execution. The optimizer adapter preserves the calculation's
declared parameter order and uses its model-owned default tolerance.

## Validation and measurement

The machine-readable receipt is produced by:

```console
uv run python -m reviews.native-model-execution.audit
```

`baseline.json` records original physical line counts, hashes and test functions.
The audit counts the replacement runner and its controls in the Python total and
reports model growth separately. Moving scenarios into SysML does not imply a net
reduction in combined source lines. Runtime and coverage claims require the actual
test receipts; these counts alone establish neither speedup nor physical validity.

The [measurement receipt](measurement.json) records **404 native cases**, eight
removed Python test modules and **1,048 fewer Python test/helper lines**, including
the replacement runner, its controls and diagnostic-helper changes. The canonical
model grows by **3,899 lines**. Other production Python adapters and this review's
measurement/publication scripts are outside that test-library LOC total.

The [validation receipt](validation.json) preserves the individual run summaries.
Preparation passed. All 404 native cases and the runner controls pass; targeted
reruns resolved the failures found by the broader integration run. The optimizer
boundary control confirms that changing the native default tolerance changes the
Python search disposition. JUnit retains each case identity plus model, runtime,
source and driver fingerprints. Four scoped publication checks pass.

The full site build remains blocked by the pre-existing archived geometry source
hash mismatch for `tools/boat_analysis/geometry/laminate.py`, which this task does
not change. Historical fingerprints were not rewritten. Scoped publication checks
exclude those global archived assets and do not substitute for the full build.
Full acceptance was not run; it remains the CI/release gate. No speedup is claimed
from the small native-case execution times because a controlled before/after timing
comparison was not performed.
