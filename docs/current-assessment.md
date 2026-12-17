# What the evidence supports, and what I need to learn next

[Science mission](index.md) · [Gorge archive](archive.md)

**16 December 2026 · SC-01 · engineering proposal**

I am designing for repeated, reference-supported observations of Columbia River ecology. Harmful algal blooms are the first priority. Methane concentration and flux remain distinct research options. The [science mission](../models/science/mission.sysml) is the current design authority.

| Engineering question | Evidence today | What would change the decision? |
| --- | --- | --- |
| Which product matters? | The [ecological review](ecological-sampling.md) identifies observation gaps. | Agree one product, site, reference and acceptance limits with a data user. |
| What must the system do? | [Twenty requirements](requirements.md) have modeled allocations and [planned checks](validation-plan.md). | Demonstrate the chain from scheduled visit to accepted record and retained gap. |
| What hardware is needed? | A central sealed core, AIS-only watch, one lab carrier and optional drive are allocated. | Measure installed mass, trim, righting and water ingress. Confirm non-AIS coverage before any launch. |
| Can it deploy itself? | The [two-way passage screen](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) separates arrival time from protected return. One sail case misses the first slot and another cannot return. | Measure route progress in both directions, include delays and verify independent recovery before relying on the transit. |
| Can the boat survive a flooded main bay? | The [+275 mm wall and keel lid](structures-and-recovery.md#what-stays-bonded) give about 30 mm of bow clearance with the main bay flooded. The [static study](simulation-studies.md#will-it-come-back-upright) finds no stable capsize in the trial cases. At high heel a sealed wing can lose stable trim. | Measure wing buoyancy and retention, weigh and leak-test the closure, then demonstrate [unpowered flotation, righting and retrieval](validation-plan.md#what-happens-if-the-main-bay-floods). |
| Can the keel shed weed and carry the lab? | [H1](structures-and-recovery.md) has a closed outer loft. [Eighteen of 27 variants](simulation-studies.md#what-does-the-hull-change) clear the preliminary loading and space checks. | Fit a real cassette and ballast, weigh and incline the assembly, measure righting through inversion and tow the complete steering and sensor installation through weed. |
| Can I reuse the vessel across campaigns? | [Six candidate labs](results.md#which-wet-lab-goes-on-the-boat) share a [workshop interface](architecture.md#how-do-i-change-laboratories). The model checks declared conditions for a change and a new record. | [Exchange optics and a sampler](validation-plan.md#can-two-labs-share-the-same-boat) on a fixture. Check service seals, wet loads, calibration and old records after a reset. |
| Can a campaign last weeks? | The [energy screen](energy.md) reaches reserve after 4.70 or 3.52 days without replenishment. | Measure load and return demand, then compare battery service, docking and generation on the same schedule. |
| Can the science be trusted? | [Virtual studies](simulation-studies.md) count opportunities under synthetic conditions. | Use independent references, record every failed visit and compare full campaign costs. |

**No deployment is authorized.** AIS cannot cover every hazard. The operator needs a reviewed reach, a credible means of covering non-reporting traffic and an independent retrieval plan. Neither the optional ESC nor the former camera studies close that gap.

The next bench demonstration should synchronize the controller clock, reference log and instrument identity. Interrupt power mid-record and verify that the same scheduled visit cannot earn credit twice. Follow with a bounded, supervised water trial only after closing the operating conditions.
