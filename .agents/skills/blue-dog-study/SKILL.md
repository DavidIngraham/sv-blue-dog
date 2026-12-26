---
name: blue-dog-study
description: Organize SV Blue Dog trade studies, simulations, experiments, reviews and retained evidence. Use when comparing candidates, rerunning a trial, deciding which results to keep or reporting progress on SC-01.
---

# Run a study and retain the right evidence

Read [AGENTS.md](../../../AGENTS.md), the [study guide](../../../studies/README.md)
and the [evidence guide](../../../evidence/README.md). Find the closest existing
engineering question before opening a new topic.

1. State the decision, candidates, comparator, controlled variables, success
   measures and missing evidence. Identify the model configuration, installed
   hardware or simulated subject and the applicable operating envelope.
2. Put the procedure, study-only code and checks, comparison and interpretation
   together in `studies/<topic>/`. Keep reusable component analysis with its
   [owner](../../../projects/README.md). Put usage examples beside their library.
   Record findings in the owning study or design guide. Use Git for review history.
3. Write new working outputs under `build/analysis/<topic>/`. To retain a run,
   preserve its inputs, source hashes, runtime, command, seeds, raw observations,
   exclusions, failures and limits in `evidence/runs/`. Link the study to the
   retained copy. A small frozen fixture read directly by a study may stay
   alongside its script. Keep original research and environmental sources in
   their existing evidence collections.
4. Check the scope of older records before reuse. Preserve original paths,
   manifests, units and identities. For relocated inputs inspect the
   [digest mapping](../../../evidence/relocation.json). Check supported records
   with `uv run python -m tools.boat_analysis.cli evidence-check`.
   A matching digest establishes provenance only.
5. Report what the evidence supports, uncertainty and the next discriminating
   test. Distinguish model validation, virtual trials, bench measurements and
   accepted field observations. Update the [assessment](../../../docs/current-assessment.md)
   when applicability changes and the [study article](../../../docs/simulation-studies.md)
   when public findings change. Preserve the existing article sequence.

For example, extend the [steering comparison](../../../studies/steering/README.md)
using matched departures, clocks and disturbances. Keep the progress-aware
baseline and separate exploratory runs identifiable. Put a controller change
in [autonomy](../../../libraries/autonomy/README.md) and a new wing-drive
fit check with its [design](../../../projects/vessel/actuation/servo).
Retain observations under the configuration that actually produced them.
