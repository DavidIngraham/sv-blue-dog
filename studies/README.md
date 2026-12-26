# SC-01 study guide

Start with the [campaign](../models/science/mission.sysml) and the [current assessment](../docs/current-assessment.md). A model check, a synthetic voyage and an accepted field observation answer different questions.

| Question | Reproduce or inspect | What remains open |
| --- | --- | --- |
| Which product needs an in-water measurement? | [HAB data gaps](hab/README.md) and [methane methods](methane/README.md) | Confirm the product and matching reference with a user. |
| Can the boat reach the station and get back? | [Self-deployment](../models/science/passage.sysml) via `uv run python -m tools.boat_analysis.cli passage` | Compare both directions, energy, schedule and retrieval on a measured route. |
| How long can it sample? | [Science budget](../models/science/budget.sysml) via `uv run python -m tools.boat_analysis.cli audit` | Weigh and meter the actual lab and service cycle. |
| Where should the deck panels go? | [Hull design intent and wing shade](../projects/vessel/assembly/candidates/compact/README.md) | Size the season, power and storage together before fixing the saddle or hatches. |
| Will the platform survive? | [H1 and C1](../projects/vessel/assembly/analysis/C1.md) | Bench and water tests of closures, loaded stability and recovery. |
| When do servicing and waves interrupt visits? | [Persistent](persistent_monitoring/README.md), [dock](dock_monitoring/README.md) and [wave](wave_monitoring/README.md) simulations | These use their own configurations. Transfer requires a matched installation and operating envelope. |

## From the virtual trial to the bench

The [steering index](steering/README.md) connects the [progress pilot](steering/progress.md), [earlier warning](steering/assist.md) and [matched yaw comparison](steering/moments.md). Retain their original compressed records, seeds and failure counts. The [compact fit](../projects/vessel/assembly/candidates/compact/compact-fit.md) and [cartridge study](../projects/vessel/assembly/candidates/compact/cartridges.md) turn those loads into bench questions. No result here clears physical deployment.

[Inland navigation](inland_navigation/README.md) supplies synthetic encounter fixtures. [Fleet](fleet/implementation.md) covers command and display boundaries. The [sailing](sailing) fixtures support specific configurations. See the [vessel map](../projects/vessel/README.md) for design inputs.

Keep a focused procedure, its checks and its interpretation together. Report which model configuration, software and runtime produced each result. Keep original manifests and raw records with [retained evidence](../evidence/README.md). A small frozen file consumed directly by a study can stay beside its script. Put new working runs under `build/analysis/`. Use Git for past review discussions and superseded design sketches.
