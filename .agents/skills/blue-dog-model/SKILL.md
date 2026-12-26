---
name: blue-dog-model
description: Scope SV Blue Dog SC-01 SysML changes and check downstream effects. Use for mission, requirement, interface, allocation, budget, model configuration, verification, coverage or evidence-credit decisions.
---

# Keep SC-01 at the system boundary

Read [AGENTS.md](../../../AGENTS.md) and the [model guide](../../../models/README.md).
Start with the [mission](../../../models/science/mission.sysml) and
[requirements](../../../models/science/requirements.sysml). Check that the
OpenSysML workspace and runtime match this checkout and its [pin](../../../tools/boat_analysis/model/opensysml.json).
Use the pinned native CLI or Python client if they differ. Report the mismatch.

## Decide where the fact belongs

- Model a shared, owner-approved obligation, interface, allocation, safety
  boundary, budget or acceptance condition. Scope assumptions to their
  configuration. Label estimates and alternatives. Surface unresolved
  engineering choices for the owner.
- Keep circuit nets, print splits, tuning grids, filenames and build commands
  with the owning project or study. Maintain implementation paths in the
  [binding map](../../../tools/boat_analysis/implementations.json). A local
  refactor with unchanged contracts needs no new model element.
- Keep the [science scope](../../../models/science/sources.json) independent.
  Distinguish [travel to the reach](../../../models/science/passage.sysml)
  from scientific yield. Preserve historical routes with their original
  evidence. Do not import course rules into the active mission.

For example, SC-038 applies to new vessels. Read `maximumOverallLengthM` and
`FitsEnvelope` from the authoritative model. Keep installed geometry and sweep
uncertainty with the candidate. Preserve the reference as a comparator.
A virtual H1 run cannot verify a physical installation.

## Check the affected consumers

1. Trace only affected needs, scenarios, responsibilities, allocations,
   configurations and checks. Use native `BlueDogScienceRequirements::Coverage`,
   `Register` and `Procedures` queries. Distinguish a planned check from an
   executed procedure and accepted evidence.
2. After changing model inputs, run `uv run python -m tools.boat_analysis.cli prepare`.
   Check the standalone campaign and the wider studies. Exercise missing inputs
   and boundary cases. Follow [TESTING.md](../../../TESTING.md).
3. For inventory changes reconcile the [science checks](../../../tests/tooling/runtime/test_science.py),
   [native twin](../../../projects/vessel/assembly/tests/test_sailing_twin.py),
   [browser twin](../../../projects/simulation/replay/twin-check.mjs) and
   affected views. Check requirement identities, owners, planned procedures
   and probe applicability. Keep negative controls intact.
