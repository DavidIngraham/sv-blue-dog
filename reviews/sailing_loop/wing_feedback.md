# Does the wing drive fit its energy allowance?

[NR-01-W105 and native assessment](../../models/verification-system/wing-feedback.sysml) · [Runner](../../tools/boat_analysis/wing_feedback.py) · [Regression tests](../../tests/tooling/runtime/test_wing_feedback.py) · [Earlier controller study](actuator_energy.md)

The question is whether a reversible wing can trim less often while preserving scientific observation opportunities, traffic clearance and fault recovery. I compare two controllers on the same experimental boat. The assessment returns an electrical sensitivity to the sizing model. The [existing allowance](../../models/analyses/configuration-energy.sysml), reserve, mission policy and default firmware stay unchanged.

This comparison fixes the navigation interface at V1 so both actuator policies receive the same type of observation. The [navigation trial](heave.md) holds the economy policy fixed and compares V1 with the primary inertial filter on separate weather draws. Reassessments reject changed source fingerprints.

## Run the loop

From the repository root after the usual [setup](../../README.md), use a new directory for each output. Omit `--output` to generate a time-stamped directory under `build/analysis/sailing-loop/wing-feedback`.

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.boat_analysis.cli wing-feedback --seed 812372 --count 1 --workers 4 --output build/analysis/sailing-loop/wing-feedback-demo
uv run python -m tools.boat_analysis.cli wing-feedback --reassess build/analysis/sailing-loop/wing-feedback-demo --output build/analysis/sailing-loop/wing-feedback-demo-check
```

Use `--count 10` for ten seed groups. Reassessment checks the current binding and reevaluates the recorded measurements through the pinned service. It does not run the physics again or add statistical samples. A failed engineering criterion still produces a completed report. A missing driver fingerprint, altered job, incomplete result set or incompatible model stops the command.

To diagnose one pair, look up the two zero-based job indices in `index.json`. For example, replay the candidate at index 1 using the standard browser entry point.

```sh
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/wing-feedback-demo/batch.json --job-index 1 --browser --output build/analysis/sailing-loop/wing-inspect
```

This computes the trajectory again in WebAssembly. Keep comparisons within the native runner because rounding differences can change control timing between platforms. Use `sail --repeat build/analysis/sailing-loop/wing-feedback-demo/batch.json` for native repetition against recorded results.

## What is being assessed?

[Candidate](../../models/verification-system/wing-feedback.sysml) resolves the baseline identity, design variables and installation. The [selected wing](predictive-selection.json) supplies the explicit section ordinates and both load tables. The adapter checks its signature and source hashes, checks the current geometry and native installation gate, then compares the live candidate with both aerodynamic cases. The job's rig and section installation specify the effective mast, mass, centre of gravity and loaded drive. The baseline in `batch.config` still describes NR-01.

In this trial the mast sits 180 mm forward of midships, the shaft pierces midchord and the loaded rate is 1.45 rad/s. The controller receives delayed observations at the same scheduled rates in both arms. The simulator advances at 10 ms with 100 ms control grants. Each reference job uses predictive steering and its paired candidate uses energy-aware steering. Everything else in their initial jobs matches, including weather seed and wing coefficients. Their trajectories and resulting sensor readings can diverge.

| Block | Pairs per seed | Conditions |
|---|---:|---|
| Ordinary | 24 | Straight, upwind, launch from rest, jibe, rough water and crossing |
| Traffic | 20 | Upwind intercept, crossing, head-on, overtaken and drifting debris with reduced visibility and swell |
| Fault | 16 | Jam alone, lost satellite fixes, lost traffic scans, and simultaneous jam and lost fixes on a reach |

All blocks include mirrored lateral conditions and nominal and adverse section loads. For seed group *i* starting at zero the ordinary seed is the initial seed plus 3*i*, followed by the traffic and fault seeds. The four cases sharing each environment and route are correlated. This is a directed screen. No weight or frequency represents field exposure.

## Reading a result

1. `manifest.json` identifies the native runtime, model, source and build fingerprints, ordered input and metric hashes, artifact digests and run identity. The hardware identity here is an experimental model. The executable fingerprint identifies a host build. Hashes support reproducibility and corruption checks, without authenticating a sender.
2. `batch.json`, `index.json` and `results.json` retain every attempted job, seed, fault, terminal state and simulator measurement. The batch omits full time histories. The keys of `lostCellIDs` and the entries in `newHazards` are zero-based candidate job numbers. Look up `candidate` in the index to find the exact case, seed and reference job. Incomplete runs receive no completed manifest.
3. `assessment.json` records the candidate, conditional installation assessment, and each block's native inputs, outputs, verdict, diagnostics and paired summaries. Values include bus energy in Wh, elapsed time in seconds, torque in N·m and distances in metres. The native verification evaluates the [existing experimental targets](../../models/verification-system/actuator-energy.sysml) separately for each route block and its upwind subset. Neither drive receives credit for generation. Statistical summaries include failures. Counts of lost locations refer to paired runs that lost any previously sampled cell. The cell identifiers also appear individually. Eligibility records opportunities, without asserting instrument acceptance or water quality.
4. `records.sysml` contains the three native OpenSysML `AnalysisRecords` packages for this run. The `record` in each assessment identifies its native result. Keep the packages with the manifest and the corresponding model revision, outside the model source directory. The run identity includes the timestamped record hash. Reassessment checks and retains the original records while rerunning their verification cases. Compare `batchHash` and `measurementsHash` across fresh executions to check repeatability without the timestamps or host timings.

The hazard comparison covers close passes, collisions, exclusion entries, grounding, exhausted batteries, false arrivals and dynamics outside the supported regime. The count records attempts with a new hazard type. A hazard encountered by both controllers remains in both summaries. Even zero **new** hazards can coexist with an unsafe route.

The assessment distinguishes a requested retrieval from a demonstrated rescue. Faults start at 12 seconds. `stuckAttempts` covers jams alone. The simultaneous fault belongs in the input-loss group because lost fixes alone can trigger a retrieval. An already-aborted attempt cannot demonstrate that response. Checking all injected attempts is a stricter diagnostic than merely retaining the other controller's requests. Fault energy earns no navigation credit. Read each result with its applicability flags. A zero for an inapplicable quantity carries no engineering meaning.

## Demonstration with independently timed heave

Seed group 812372 exercises the feedback path on 60 pairs. All ordinary and traffic attempts finished with all planned cells and no simulated hazards. There were four upwind pairs per block, far too few to establish a 90% success rate.

With the V1 observation suite, the economy controller waits for usable vertical motion estimates before it delays corrections. The current run is `a480d1c2b02e220f7c4f8d8375c35e63353a2bbd796b47576320502890a51370`. The measurement digest is `5f5518831d94a1bfddb039c4b176e6e376a997a1eddfdc10b210c43e3a8a8c7b`. A fresh native reassessment of the recorded observations reproduced all five artifact digests and the three verdicts.

| Block and native verdict | Both drives, reference to candidate | Candidate upwind | Eligible readings, reference to candidate | Candidate demand above 0.35 W over 55 h if sustained |
|---|---:|---:|---:|---:|
| Ordinary pass | 2.1360 to 0.9946 W | 0.8636 W | 947 to 950 | +35.45 Wh |
| Traffic fail | 2.1483 to 1.0741 W | 1.0512 W | 987 to 1,008 | +39.83 Wh |

The jam diagnostic also failed. Input loss prompted a request in all 12 cases, including the combined failures. The reference requested retrieval in zero of four isolated jams and the candidate in one of four. In job 23 the candidate requested retrieval at 50.4 s and missed cell 5. Its reference, job 22, finished at 52.6 s with all six cells. Start with those two jobs to examine the trade between continuing to sample and calling for help. No job exceeded the modeled torque rating at control instants.

The earlier V1 demonstration used the damped integrator and its original quiet-motion logic. The same seed group produced 0.9220 W on ordinary routes and 1.0594 W in traffic. Those results belong to run `872c97b0205782af827dfa4ae8158d0245be7096f93b50263cfe42cb418e28b6`, measurement digest `d377475dba6cd2c440d29912da730cd29ac76b152b40ae55c5178282ca78dd04`. The two demonstrations share weather seeds and do not increase the independent sample count.

## How this changes a decision

`dailyDeltaBusWh` and `deltaBusWh` show how much actuator energy would change at the equipment bus if that block's average demand persisted for a day or the existing accounting interval, respectively. These sensitivities leave conversion losses, solar, other equipment and reserve decisions separate. A controller can clear the 1 W comparison while exceeding the earlier 0.35 W allowance. Check upwind outcomes and missed locations alongside energy before carrying a candidate forward.

These are virtual results. Inspect `polarSupportedTicks` against `polarTicks` to see how much operation depends on the extrapolated wing model. A terminal outside the simulation domain makes the associated assessment inconclusive. A numerical pass cannot validate installed torque or power. The next useful measurements are synchronized current, voltage, encoder angle, torque, temperature and commanded position during turns, holds and injected stalls. Compare predictions with separate observations before revising the modeled actuator duty cycle or the campaign allowance.
