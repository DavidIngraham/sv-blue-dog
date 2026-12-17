# Conceptual sensing and casualty comparison

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

This experiment uses a conceptual vessel to compare sensing schedules and casualty consequences. The [study guide](../simulation-studies.md) distinguishes its assumptions from IC-01's candidate-specific integration.

## Continue encounters and casualties to their consequences

The [paired continuation experiment](../../../evidence/runs/2026-10-15-encounter-continuation/encounter-continuation.json) compares five local encounters: equipped oncoming tow, fast non-AIS crossing craft, low-profile drifting target, weed patch and reversing craft. Two hypothetical stacks, day/night conditions and 30/1-second assessment schedules give **40 runs**, using seed 17 and a 40–60 second observation outage. The synthetic corridor, conceptual polar and candidate energy are a controlled fixture, not the charted Gorge or a correlated candidate maneuver model. The declared one-hour horizon remains a computational bound.

The 40 archived runs produce **10 complete courses, four physical terminal events and 26 unresolved horizons**. Ten attempts trigger a traffic-margin abort; continuation exposes four contacts and leaves six drifting at the horizon. Twenty other attempts remain sailing at the computational limit. A completed course is separate from its safety classification: retained clearance violations still determine the verdict. All 20 one-second cases in that configuration remain censored; the ten completions occur in the 30-second group. Its assessment period also changes the heading-search horizon, and its traces include zero-speed sailing headings, so it does not isolate update frequency. IC-01's fixed prediction horizon and explicit gate-capture policy have their own acceptance cases. Non-preemptive maneuver response remains a timing limit. These selected synthetic cases do not rank real sensors or estimate accident probability.

When no safe command remains, the native supervisor latches abort and chooses available recovery or continued drift. A failed powered attempt also continues into drift. Energy can reach zero without stopping the moving vessel. Independent truth retains clearance violations and scores physical collision; it does not feed an unseen obstacle to guidance. Shore contact is an adverse terminal event, not demonstrated capture. Current-only drift omits windage, wave forcing and capsize dynamics. The point-mass maneuver and heading-search forecast still need correlation against achieved swept motion.

Casualty cases include sensing loss, common-cause steering and power loss, capsize, inadequate recovery energy and adverse current. A synthetic clear-path sensing-loss case exercises reaching the water approach as a positive control. It does not establish an independent backup detector; the [perception study](../../../evidence/runs/2026-10-15-encounter-feasibility/manifest.json) includes an obstructed recovery case and its collision. The refinement pair repeats a steering-loss continuation at one- and half-second integration steps; it checks numerical consistency for that trajectory, not all encounter geometries.

The four added-load hypotheses retain their **−157.15, −425.68, −264.56 and −533.09 Wh** voyage headrooms. No installed measurements have replaced them. The [measurement procedure](../validation-plan.md#measure-sensing-and-shared-compute-as-an-installation) records synchronized load and latency, reconciles shared compute and screens a fixed-passage capacity lower bound. Coupled resizing remains dependent on an identified measured installation.

The archive retains source hashes, assumptions, observation and command traces, complete saved trajectories, casualty outcomes and numerical refinement. `python -m tools.boat_analysis.mission.continuation_study` runs the paired comparison; `python -m tools.boat_analysis.mission.integrated --phase all` runs candidate integration.

The [real recovery-site assessment](../site-and-environment-evidence.md#course-and-recovery-decision) remains unresolved. The lateral approach is explicitly synthetic; it does not approve a refuge, beaching point, public access or casualty route. R-001, R-002 and R-005 remain open.

