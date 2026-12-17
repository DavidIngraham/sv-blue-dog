# Reliability of the observation record

[Science mission](index.md) · [Gorge archive](archive.md)

## How much of the planned record survives?

A boat can return intact with a useless record. I would track availability during scheduled windows, the longest uninterrupted run of missed windows and the fraction with an accepted reference match. Include the time before the first visit and after the last. Never restart the accounting when a pack changes.

For example, losing four consecutive six-hour windows and losing four isolated windows both leave 52 opportunities out of 56. The first loss removes a full day of scheduled coverage. The second loses one window at a time. The user must decide which gaps the product can tolerate.

The [campaign metrics](../models/science/budget.sysml) retain invalid and missing slots. Replay a dead instrument, lost clock, exhausted pack and inaccessible recovery site separately and together. Shared power, the single controller and the rotary link can disrupt more than one function. There are no measured probabilities for these failures yet.

## Where can a sample be lost?

```sysml-view ScienceRecordArticle::record direction=LR
package ScienceRecordArticle {
    private import StandardViewDefinitions::*;
    view record : GeneralView {
        expose BlueDogScienceRequirements::scheduledCoverage;
        expose BlueDogScienceRequirements::observationIntegrity;
        expose BlueDogScienceRequirements::scientificYield;
    }
}
```

A journey can fail before sampling, a logger can lose a record after sampling and the reference can fail independently. Retain a reason at each step. If the [outward leg](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) overruns the first appointment, that appointment remains in the denominator. A later upload can restore a valid local record but cannot recreate a missing water observation.

The [flooded hull study](simulation-studies.md#will-it-come-back-upright) addresses physical survival. The observation record also depends on reporting the gap and preserving previous measurements through the fault.
