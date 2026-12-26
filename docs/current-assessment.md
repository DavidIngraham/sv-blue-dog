# What the evidence supports, and what I need to learn next

[Series guide](index.md) · Previous · [From the bench to the river](validation-plan.md)

**26 December 2026 · SC-01 · No deployment is authorized.**

I want to know whether a boat can give a river scientist more usable observations for the effort of a field visit. The first product concerns harmful algal blooms. I still need a data user, an agreed observation and a matching reference station or sampling method. Methane concentration and flux have distinct reference needs. Neither can stand in for a missing bloom observation.

## What can I claim for a campaign?

| Evidence | What it establishes | What is still missing |
| --- | --- | --- |
| [Mission and coverage](requirements.md) | The model assigns an owner and a planned check to each system requirement. The command cases refine their parent objectives. | Executed procedures, field acceptance and a reference-matched data set. |
| [Service energy](../studies/steering/physical-baseline.md) | Only 659 of 1,083 overlapping two-week windows cleared the modeled energy and protected-return allowances for the scheduled lab. | Independent deployments, measured load and usable capacity, fouling, visits and a like-for-like cost comparison. |
| [Protected returns](../studies/steering/nominal.csv) | With the lab removed, five of 60 virtual trips finished. The preview refused 14 objectives and 41 requested recovery after acceptance. | Actual retrieval, watch coverage for traffic without AIS, limits on weather and access, and a named operator. |
| [Command boundary](../studies/fleet/implementation.md) | The station and onboard software distinguish a request from acknowledged control. The vessel retains the final decision. | Measure receipt delay separately from physical response, including interrupted updates, lost links and restart. |

For a commissioned product I need 14 days without required hands-on service or lost capability in at least 90% of declared deployments. I also need 95% matched windows per product, with at most one consecutive miss. Failed, skipped and unserved windows still count. The [campaign criteria](../models/science/endurance.sysml) keep a modeled energy ceiling separate from science credit. **No deployment has earned that credit.**

## Which hardware should I test?

Every new vessel must fit [SC-038](requirements.md), **1.20 m overall including the rudder sweep**. The [1.32 m assembly](../projects/vessel/assembly/candidates/reference/cad/README.md) supplies load and fit comparisons. Its 960 and 720 mm wings are exchange kits. The [compact candidate](../projects/vessel/assembly/candidates/compact/compact-fit.md) uses a 530 mm beam, 200 mm rudder span, 840 mm wing of 0.28 m² and a mast 165 mm forward of midships as a test point. I have no tolerance-qualified swept envelope for it.

The [cartridge proposal](../projects/vessel/assembly/candidates/compact/cartridges.md) uses three PA12 prints for the wing drive and two for the helm, with separate bearing and seal load paths. The [glass saddle and four cells](../projects/vessel/assembly/candidates/compact/README.md) need a removal and flooding demonstration. The [recessed stern](../projects/vessel/assembly/candidates/compact/stern.md) puts a 120 mm disk in a 122 mm pocket, keeps the stock at −460 mm and shifts the swept blade forward 26 mm. Check the full arc, seal compression, grit clearance and service access before cutting tooling.

The [S1 fixture study](simulation-studies.md#what-can-the-installed-drives-deliver) supports trying the 182.776∶1 wing and 99.021∶1 helm reductions. Both axes can drift without power. Measure loaded speed at low bus voltage, breakaway, heating, coast, holding current and stop loads. I need a recoverable state after loss of permission before considering an unattended trial. The housing study gives no authority to release hardware.

## Can better steering save the return?

The [paired yaw-moment study](../studies/steering/moments.md) separates prediction error from actual shaft motion. Its [record](../studies/steering/moments.json.gz) contains 984 rows in the main pairing, a separate 120-row shortfall-only comparison and 180 exploratory rows. Only the 120 common departures support the four-way comparison below.

| Virtual pilot | Arrivals out of 120 | Knockdowns | Drive J/m |
| --- | ---: | ---: | ---: |
| Progress-aware reference | 82 | 8 | 0.989 |
| Earlier warning | 82 | 10 | 0.968 |
| Full moment forecast | 71 | 14 | 1.096 |
| Forecast on steering shortfall | 77 | 8 | 0.942 |

I would keep the progress-aware pilot as the comparison. The shortfall-only version saved drive energy per metre but lost five arrivals. Next I would replay neighboring wing commands from identical states and compare delivered yaw impulse, heel and thrust over one control interval and over the forecast horizon. Synchronize shaft motion, blade flow, wind, heading and pack current on the bench. The [study guide](simulation-studies.md) explains the other wind, navigation, energy, encounter and damage cases.

## What decision comes first?

Agree on a reach, reference method, observation schedule and acceptance limits with the intended user. Then compare the compact boat against a conventional visit on that same product. Until the [verification plan](validation-plan.md) closes the recovery, watch, power, sealing and sample-quality gaps, I would keep the boat ashore.

Return to the [series guide](index.md).
