# Engineering execution coverage

This review uses `coverage.py` and its native `coverage-inventory.json` receipt.
The receipt records every production analysis identity, intended use, inherited
objective and subject/input property; it also records native requirement links.
The dispositions below cover that inventory, not just the tests that survived
the separation. Counts describe the inspected snapshot, not acceptance rules.

## Analysis dispositions

| Native use category | Disposition |
| --- | --- |
| Inputs (19) | Parameter exports for numerical consumers. Keep native input evaluation and transport checks. They do not define engineering acceptance objectives; successful export is not feasibility. |
| Geometry (5) | `Appendages::GeometryAssessment` is the reusable objective; `ic01` has the recorded failed keel margin and the separate `ic02` passes the same objective. `Hydrostatics::analyticExample` is an illustration; `Course::GateGeometry` exports course geometry. Neither is a second appendage acceptance oracle. |
| EnergyReliability (6) | `SustainedOperation` and `CruiseReliability` define conditional feasibility. Their nested uses belong to verification definitions requiring identified scenarios and evidence. `CandidateEnergy::Reconciliation` retains the archived 440 Wh subject. `Examples::Reliability::gorgeAssessment` is illustrative. Do not bind these to arbitrary inputs to claim current vessel acceptance. |
| Encounter (6) | Detection allocations, encounter envelope/acquisition and failure exposure report conditional outputs. Their intended-use records limit interpretation. External implementation benchmarks check geometry/numerics; the model supplies operating decisions. Field detection and maneuver qualification remain planned evidence. |
| Weather (10) | Traffic/exposure/fetch/regime and candidate sensitivity studies. Keep their model-owned inputs and numerical/report boundaries. A computed environmental sensitivity is not an accepted operational envelope. |
| Recovery (6) | `RecoverySizing` defines a sizing objective requiring a specified subject. `RecoveryScreen` and the three IC-01 illustrations describe conditional arithmetic, including absent authority; `RecoveryRisk::Sensitivity` describes risk sensitivity. A false reserve/authority output can be the legitimate result of a study. Do not turn it into a copied expected-value test or force every illustration to pass a vessel criterion. |
| Readiness (5) | Configuration accounting already executes its configured native objective through the configuration audit. Safety review and its nested failure inventory execute through the safety audit. Model consistency and reported readiness do not accept controls, hazard dispositions or physical evidence. |
| Trade (5) | The three configured rig assessments now execute their existing inherited criterion-consistency objective through `BlueDogCurrentExecution`. `TradeAssessment` is their reusable definition. `buoyancyIllustration` remains an illustration, not rig selection or qualification. |
| Sailing (15) | Three reusable definitions, a nested cruise analysis and eleven explicitly illustrative sailing cases. They calculate demand, voyage or sensitivity with supplied assumptions. No current measured polar/campaign is silently substituted for those subjects. Preserve native objectives for actual configured study execution; do not require illustrative feasibility outcomes to remain frozen. |
| Equipment (4) | Native budget rollups and actuator accounting. Verify transport/integration where needed; model definitions own accounting. These are not evidence that equipment is installed or qualified. |
| HistoricalReview (13) | Twelve archived sizing projections and their reusable review definition. Preserve original identity and provenance. Replaying current equations must not be required to reproduce historical outcomes. |
| Rules (19) | Fourteen reusable Inland analyses, the encounter experiment and four vehicle navigation analyses. External simulations supply observations; native analyses determine policy. The five navigation entry points now own their default context binding. Tooling checks cover fresh input, missing input, interleaving and transport; legal/physical verification remains distinct. |

The starting inventory had 112 production analyses: 39 definitions and 73 usages.
The refreshed inventory has 113, adding the single configured IC-02 assessment.
This is unrelated to the coincidentally equal number of external benchmarks.
An objective on an unbound definition is reusable capability, not an executed
verification. An input/report analysis without an objective is not automatically
a missing acceptance test. Its documented engineering use determines the need.

## Requirement coverage and execution

`BlueDogAudit::Coverage` supplies the requirement-to-verification and satisfaction
links. `BlueDogVerificationQueries::Plans` supplies the planned methods and
subjects. Model tests execute native relationship/plan consistency, configured
analysis objectives and the model-owned structural queries. Python transports
native verdicts; it does not declare which design values or outcomes must occur.

The inspected coverage table has seven requirements with no direct verification
link, all explicitly future scope. Five are repeated Gorge operation, the Hawaii
voyage, ocean environment, ocean survival wind and saltwater exposure. They are
not gaps in finite-Gorge acceptance. Their unresolved qualification remains
visible instead of inventing tests or importing current-course evidence.

The remaining two are the future-endurance requirements `repeatableCycleBalance`
and `harvestCampaignCoverage`.
`SustainedOperation` already evaluates their exact model-owned criteria, and
`SustainedEnergyVerification` requires that result together with accepted
evidence. Its objective currently links only the parent energy requirement.
Adding the two direct `verify` relationships is justified by the existing
calculation and evidence contract; it adds no equation, threshold or new policy.
The objective now contains those two direct links. This does not add these
future-endurance criteria to finite-Gorge acceptance.

Physical requirements still need their specified configuration, procedure and
accepted evidence. Native plan execution returning inconclusive must remain
inconclusive. The model's satisfaction relationships identify claims to establish;
neither those links nor a successful software suite prove physical satisfaction.

## Concrete repairs and remaining work

- Implemented: select all three configured rig criterion assessments without
  copying their criteria or expected selection.
- Implemented: native nested configuration-context coverage and analysis-use
  completeness, including negative mutation probes; native allocation checks.
- Implemented: navigation analyses own context defaults formerly chosen in Python.
- Implemented: IC-02 references the retained dimensions and changes the nominal
  keel span. Its existing native appendage objective passes; IC-01's source hash
  and failed result remain unchanged (`candidates.json`). Case metadata selects
  the IC-02 production assessment without restating any acceptance criteria.
- Implemented: the two energy verification links described above.
- Confirmed: the refreshed native inventory discovers IC-02 as a model case and
  reports both energy verification links; only the five future requirements
  without existing applicable verification definitions remain unlinked.
- Confirmed: integrated acceptance of this snapshot completed all 86 modules /
  744 selected tests: 743 passed, one Windows platform skip, no failures or
  errors (`build/test-results/20261128-190449-la6tedfo/summary.json`).

No archived illustration, missing physical evidence, negative tool fixture or
failed engineering objective is reclassified as a passed current-vessel test.
