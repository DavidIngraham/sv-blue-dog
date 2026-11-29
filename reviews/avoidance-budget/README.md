# IC-01 avoidance allocation and geometry sensitivity

Question: assuming one primary computer can execute perception and avoidance,
does its revised electrical allocation require a larger battery or hull?

The model's [allocation](../../models/configurations/avoidance-budget.sysml)
counts a 5 W complete computer once, four cameras, AIS, attitude interface and
conversion losses. The prior base allowance remains without replacement credit.
Recovery and actuator accounts retain their existing boundaries. Installed mass,
extra camera interfaces and actual compute performance remain unresolved.

The prior maintained IC-01 source and native inputs are preserved in
[the before-change snapshot](../../evidence/runs/2026-11-29-avoidance-budget/before.json).
The October run supplies operating-state initial guesses only. The runner
re-solves all eight operating states, then uses existing production calculations
for passage exposure, energy, installation volume, structure and static righting.
Python owns numerical orchestration; no alternative engineering equations or
acceptance thresholds are introduced here.

After ordinary model preparation, run serially:

```sh
python -m reviews.avoidance-budget.run --label prior --before
python -m reviews.avoidance-budget.run --label revised
```

An optional `--battery-wh` supplies an explicit numerical trial while preserving
all other design values. It does not edit the maintained candidate. Results go to
`build/analysis/avoidance-budget/<label>.json`; each contains the complete design,
parameters, source fingerprints, runtime revision and raw production verdicts.
The runner's successful exit means calculation completion, not engineering
feasibility. Inspect `profileSampledStaticScreensPass`, energy, operating and
structural margins. The strict native appendage objective remains separate from
the replay's existing numerical tolerance.

The default eight-evaluation/iteration budget bounds each numerical phase. It is
a warm-started feasibility study, not converged speed optimization. An initial
35-budget invocation was interrupted during repeated operating solves; its log
is retained as `build/analysis/avoidance-budget/prior-budget35-interrupted.log`
and is not counted as completed evidence. Completed receipts record their own
budget, convergence, elapsed time and margins.

The initial eight-budget before-change run reached the replay output but failed
JSON serialization of an array. `prior.log` records that failed receipt; it is
not completed evidence. The writer now supports numerical arrays. The preserved
October baseline has identical design and integration input values to the
before-change snapshot; it remains a historical comparison under its own runtime.
The completed 1,500 Wh trial is retained as a failed resistance-domain case,
not accepted as a feasible vessel. A native geometry preflight of 1,450 Wh has
positive resistance-domain margins before its full replay.

To reproduce the battery trials, including their distinct initial guesses:

```sh
python -m reviews.avoidance-budget.run --label battery1500 --battery-wh 1500
python -m reviews.avoidance-budget.run --label battery1450 --battery-wh 1450 --warm-start build/analysis/avoidance-budget/battery1500.json
python -m reviews.avoidance-budget.geometry build/analysis/avoidance-budget/battery1450.json
```

This is a local fixed-hull sensitivity and battery adjustment, not a minimum-size
search, hardware qualification or rerun of the chronological mission campaign.
See [candidate results](../../docs/results.md) for the adopted configuration and
remaining limitations.

## Recorded outcome

IC-01 adopts 1,450 Wh with 15.46 W electronics, retaining the hull, rig,
appendages and equipment mass allowance. All eight fresh operating cases are
balanced and feasible with peak constraints enforced. The declared challenge
profile passes its coupled numerical screens; this does not convert the legacy
all-season field or the strict keel aspect-ratio objective into passes.
The held-prior-passage energy evaluation leaves 34.6 Wh beyond the allocated
reserve. [Archived receipts and source snapshots](../../evidence/runs/2026-11-29-avoidance-budget/README.md)
retain both the successful 1,450 Wh case and rejected 1,500 Wh domain trial.

Required preparation completed before the calculations and after adoption.
Native configuration comparison confirms the adopted design and sizing parameters
match the passing replay. Native budget accounting passes; IC-01's strict
appendage objective remains false and IC-02's passes. Source-snapshot digests
verify. The repository Markdown-link check passed, Ruff formatting/lint passed
for both review scripts, and results, energy, current assessment, architecture
and sensing articles rendered successfully. No full acceptance, chronological
mission/casualty campaign, deployment or physical qualification was performed.

The desktop MCP workspace and v0.13.0 executable matched the pinned checkout.
Its semantic-edit endpoint rejected the existing IC-01 workspace path, so the
source edit used the ordinary patch tool and was validated with the matching
pinned native CLI/client. No dependency revision or desktop configuration changed.
