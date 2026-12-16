# Gorge Challenge archive

The [dated snapshot](https://github.com/DavidIngraham/sv-blue-dog/tree/gorge-challenge-2026-12-16) preserves the complete pre-SC-01 project at commit `29b9820`. The [archive branch](https://github.com/DavidIngraham/sv-blue-dog/tree/codex/archive-gorge-20261216) points to the same initial state. Use the tag to reproduce a result with the matching model, toolchain and documentation. Keep accepted evidence with its original run manifest.

For the current mission, start with [SC-01](index.md). It has a separate requirement register and verification plan. The competition defined a finite Bingen–Stevenson–Bingen passage under sail. Its recovery allocations, gate crossings, attempt classification and scoring have no authority over the science campaign.

## Historical material

- [Challenge rules](../models/archive/gorge/gorge-challenge.sysml), [course and attempt scope](../models/archive/gorge/mission.sysml) and [verification objectives](../models/archive/gorge/challenge.sysml).
- [Passage requirements](requirements.md#archived-passage-requirements), [candidate results](results.md#archived-passage-study) and [site evidence](site-and-environment-evidence.md).
- [Original documentation](https://github.com/DavidIngraham/sv-blue-dog/tree/gorge-challenge-2026-12-16/docs) and [recorded studies](https://github.com/DavidIngraham/sv-blue-dog/tree/gorge-challenge-2026-12-16/evidence).

The full engineering workspace retains passage calculations and their dependency mappings so that the hull, wind, actuator and monitoring studies remain reproducible. Names such as `BlueDogMission::Scope::current` and `BlueDogAudit::CurrentRequirements` refer to the archived study baseline. Use `BlueDogScience::mission` and `BlueDogScienceRequirements::Coverage` for SC-01.

The old IC-01, NR-01 and IC-03 studies remain useful for comparing hulls, signal installations and recovery arrangements. Their installed loads, traffic detection, reliability and righting evidence cannot be transferred by renaming a configuration. Reassess each result against the actual payload, trim, route and duty cycle.
