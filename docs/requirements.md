# What must the observing system deliver?

[Science mission](index.md) · [Gorge archive](archive.md)

## What counts as success?

I want a usable observation at the agreed place, depth and time. A radio report proves that the boat communicated. Scientific credit requires an identified instrument, traceable context and an accepted match to the intended reference. A missed appointment remains in the schedule even if the boat is under repair.

The [science register](../models/science/requirements.sysml) defines the active system requirements. These are proposed engineering obligations. Product tolerances, campaign duration and cost targets still require agreement with the data user. The [verification plan](validation-plan.md) describes how to challenge each one.

```sysml-report BlueDogScienceRequirements::Obligations
```

[Compare the SC-01 configurations](results.md).

## Archived passage requirements

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

The archived challenge required one Bingen-Stevenson-Bingen circuit using onboard control and sail power. It must detect hazards, preserve enough energy for recovery and record the attempt. My construction and handling requirements also determine what I can build and operate. The six references below give the detailed limits and planned checks.

- **Complete one independent, sail-only round trip.** Start at the Bingen gate, round Buoy 16 near Stevenson and return. Safe waiting is allowed; motor use, intervention, anchoring, grounding or refuge ends qualification.
- **Make decisions onboard.** Shore communications support observation. Their loss must not remove navigation or safety capability.
- **Preserve safety and recoverability.** The boat must avoid collisions, meet applicable navigation duties and autonomously abort when a required safety capability is lost. Each team must provide a recovery means; onboard recovery is optional when a separate team plan is provided. Capsize alone need not end qualification if unassisted recovery preserves the required safety functions without motor use.
- **Carry enough usable energy.** Support the finite passage and its delays while preserving recovery reserve. There is no completion deadline; size the energy supply for the passage and its recovery plan.
- **Survive the declared conditions.** Environmental, structural and casualty tests must identify their configuration and exposure. Tests must establish the actual boat's strength and behavior under those conditions.
- **Remain practical for me to build and handle.** Printed jobs must fit a 250 × 250 × 250 mm envelope; assembled structures can be larger. One person must be able to transport, launch and retrieve the boat with appropriate aids.

The [long-term goal](../models/missions/goals.sysml) is affordable environmental sampling for measurements that cannot be conducted remotely, to help understand Columbia River system ecology, especially harmful algal blooms. The Gorge Challenge encourages technology development for that purpose. Its current rules do not require a scientific payload. Sampling products, quality criteria and an affordability target still need allocation; they are not implied by completing the course.

Ocean studies are inactive reference material. Repeated-operation studies remain separately scoped and may inform a future sampling campaign once its needs are defined. Neither sets acceptance criteria for the first Gorge boat.

The [HAB and methane study](ecological-sampling.md) recommends shared, traceable products, repeated coverage and full campaign cost comparison. Methane concentration maps and diffusive/bubble flux records need different reference methods and acceptance criteria. The proposed complementary science trial initially compares propulsion methods; it changes no sailing qualification rule or numerical payload requirement.

For persistent monitoring, the [study configuration](../models/configurations/persistent-monitoring.sysml) provisionally uses a 50 m station radius, five-minute continuous dwell and a scheduled out-and-back transect every six hours over 14 or 28 days. These are sensitivity-study inputs awaiting agreement with data users. A completed navigation circuit is not a quality-accepted sampling circuit. The future requirement must specify the measurement product, spatial and temporal tolerances, missing-data limit, servicing allowance and independent validation method before a platform can be accepted.

The [dock-study requirements](../models/missions/dock-monitoring.sysml) add a return-energy allowance, confirmed capture before charging and separate accounting for mobile observation gaps. Their numerical capture envelopes, charging rate, release energy and retry limits are provisional configuration inputs. They are study contracts, not new Gorge passage rules or accepted hardware limits. Weeks of observing-system operation may include charging and service intervals; scientific requirements must determine which gaps are tolerable.

The [wave-monitoring coverage contract](../models/missions/wave-monitoring.sysml) additionally keeps unsupported motion and force-balance conditions out of observation claims. A regular-wave calculation that completes outside its domain is not accepted performance. Provisional tilt and acceleration limits can reject sampling while navigation remains possible; the instrument and scientific use must supply the eventual limits.

The [independent Gorge challenge](../models/archive/gorge/gorge-challenge.sysml) sets entrant
and organizer rules for any suitable vessel. Blue Dog's requirements allocate
those obligations to this boat and its supporting team; its course and equipment choices do not define
the challenge for other entrants.

The challenge also encourages routes and operating windows that reduce traffic encounters. That is guidance, not a pass/fail test of whether another skipper changes course. My stronger [courtesy preference for Blue Dog](encounter-feasibility.md#leave-room-for-crewed-boats) accepts delay to reduce the need for crewed boats to maneuver, while preserving safe, rule-consistent behavior.

## Which requirements can the sensing study challenge?

Avoiding collision and meeting applicable navigation duties remain mission obligations. Observation
distance depends on target class, encounter geometry, uncertainty and
achievable response.

I keep two questions separate: **how much distance does the response need**, and
**how reliably must the installation provide a usable observation**? Consequences inform reviewed clearance and extra distance margins as well as
observation reliability; exposure also informs reliability and admissible
conditions. None can reduce the physical response time or maneuver distance.
Accepted numerical class allocations remain unresolved.
Occupied kayaks, occupied stand-up paddleboards, people in the water and
unoccupied craft are distinct cases. A potentially minor glancing contact is a
specific hypothesis, not a zero-consequence classification.

L-104 permits explicitly reviewed residual risk. No numerical severity or
probability threshold has been accepted, and the provisional mission-reliability
objective is not a collision-risk budget. The
[encounter reference](reference/encounter-envelope.md#can-i-exclude-a-rare-or-difficult-target-class)
explains the evidence needed to complete these allocations. All traffic classes
remain in scope; acoustic and optical choices must expose their unsupported cases.

## Reference by engineering question

| Topic | What to look up |
| --- | --- |
| [Mission and endurance](requirements/requirements-mission.md) | Course completion, qualification, launch admission and reliability |
| [Autonomy and observation](requirements/requirements-autonomy.md) | Navigation, wind data, faults, restarts and trustworthy records |
| [Energy and recovery propulsion](requirements/requirements-energy.md) | Available-energy estimates, low-energy priorities, motor permission and reserve |
| [Environment and casualty recovery](requirements/requirements-environment.md) | Operating exposure, wet integrity, capsize, weeds and component retention |
| [Traffic safety and monitoring](requirements/requirements-safety.md) | Traffic response, navigation signals, telemetry, commands and autonomous abort |
| [Manufacturing and handling](requirements/requirements-practicality.md) | Printed construction, material qualification, one-person handling and service |

Each reference starts with the design consequence, then offers expandable model views and authoritative statements. Repeated upstream requirements remain visible in the diagrams; their statements appear only at their first occurrence on each page. In a view, **derive** points from a derived obligation toward its original, **refine** points from a detailed specification toward the obligation it clarifies, and **dependency** points toward a supporting basis. An original requirement implies its derived obligations under the stated conditions; a chosen numerical allocation usually needs its own justification. These relationships explain why a requirement exists; evidence must separately establish whether a configuration meets it. The [modeling reference](methods/modeling.md) explains the notation and the distinction between requirements and provisional design assumptions.

These obligations have to fit in one boat. The next article examines the mass and energy needed for sensing, sailing and independent recovery in IC-01.

**Next:** [IC-01 candidate results](results.md) · [Series guide](index.md)

</details>
