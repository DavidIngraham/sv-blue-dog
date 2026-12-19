# SC-01 study guide

Start with the [campaign](../models/science/mission.sysml) and the [current assessment](../docs/current-assessment.md). A model check, a synthetic voyage and an accepted field observation answer different questions.

| Question | Reproduce or inspect | What remains open |
| --- | --- | --- |
| Which product needs an in-water measurement? | [HAB data gaps](hab_data_gaps/README.md) and [methane methods](methane_monitoring/README.md) | Confirm the product and matching reference with a user. |
| Can the boat reach the station and get back? | [Self-deployment](../models/science/passage.sysml) via `uv run python -m tools.boat_analysis.cli passage` | Compare both directions, energy, schedule and retrieval on a measured route. |
| How long can it sample? | [Science budget](../models/science/budget.sysml) via `uv run python -m tools.boat_analysis.cli audit` | Weigh and meter the actual lab and service cycle. |
| Will the platform survive? | [H1 and C1](../projects/hull/analysis/C1.md) | Bench and water tests of closures, loaded stability and recovery. |
| When do servicing and waves interrupt visits? | [Persistent](persistent_monitoring/README.md), [dock](dock_monitoring/README.md) and [wave](wave_monitoring/README.md) simulations | These use their own configurations. Transfer requires a matched installation and operating envelope. |

Component work on [AIS](../projects/ais/analysis) and [wind sensing](../projects/wind/analysis/README.md) can support the current design. The [sailing controls](../projects/sailing/analysis) and [navigation experiment](../experiments/inland-navigation/README.md) are engineering references with their original loads, sensors and scenarios. Keep their results separate from SC-01 campaign performance.

Use [historical review records](archive/README.md) for previous audits and [retained evidence](../evidence/README.md) for manifests. Write transient run logs below `build/analysis/SC-01/` and per-test logs below `build/test-results/`.
