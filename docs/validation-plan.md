# From virtual evidence to water trials

[Science mission](index.md) · [Gorge archive](archive.md)

## What would establish a useful campaign?

First, agree on a single observation product and its acceptance limits. Bench-test timestamps, depth and position metadata against an independent record. Drop observations, reboot during storage, repeat an upload and check that one scheduled slot can earn at most one credit. A deployment without any accepted match has undefined cost per accepted match.

Before a supervised pilot I need evidence for traffic coverage, recovery access, energy reserve, pack isolation and the loaded boat’s stability. Compare the mobile record with an independent reference. Include invalid data, missed launches and all service effort in the campaign report. Expand the reach or duration only when the prior conditions remain supported.

```sysml-report BlueDogScienceRequirements::Checks
```

These procedures are planned. Software checks exercise model decisions. No physical or scientific acceptance follows from a software pass. [Review evidence status](current-assessment.md).

## Can the boat deploy itself?

Compare a shore-assisted launch at the reach with a remote launch on the same observation schedule. Before a field trial, replay zero headway on either leg, missing current and pack observations, a missed first slot, a return exactly at reserve and loss of the optional drive. A nominal arrival must never convert a missed window into an accepted one.

For an authorized trial record current, wind, speed over ground, energy at the pack, timing of each leg and remaining retrieval margin. Use an independently supported return. Check the operator’s decision to turn back before conditions deteriorate. This exercises SC-002, SC-003, SC-006, SC-007 and SC-013.

## What happens if the main bay floods?

I would first load and cycle a printed joint with an insert, then a through-bolted joint with sleeves. Refit the actual equipment without opening other modules. Check the gland paths, the deck opening and the [pump reservation](structures-and-recovery.md#what-stays-bonded) with a rigid dummy.

Before covering the lower keel, inspect the backing strips and glass transitions. Check the closed cell for leakage under representative immersion and after cycling the ballast loads. Repeat after removing and refitting the independent lab. Weigh the wing dry, measure its immersed displacement at different orientations and weigh it again after draining.

Measure the volume that remains sealed after loss of the main bay. Then use a supported tank fixture with inert battery and payload masses. Flood that bay, check the steering and lab boundaries and record freeboard, pitch and roll with power removed. Record the lowest opening as well as both deck ends. Repeat for each loading. Use a restrained fixture to measure righting moments from both sides through inversion at several wing positions. Check whether the released hull returns without assistance, including after water retention. Test secondary losses with controlled compartment surrogates and independent support. In a powered bench test, inject a leak during sampling and interrupt the alarm link. Check the recorded gap and retrieval request even after a restart. These are the planned checks for SC-018 through SC-020.

## Will weed slide clear?

For SC-017 I would start by dragging a soft line along the finished bow, keel root, sampling faces and toe. Repeat across the stern at full steering travel. Check the powered variant separately. A smooth hull can still collect strands in a rudder gap. Then tow the loaded hull through representative vegetation, with a blank and with each fitted lab. Record what stays attached, steering effort and any interruption to flow or optical measurements. Set acceptable limits before the trial.

## Can two labs share the same boat?

For [SC-015 and SC-016](requirements.md) I would run an optical lab, recover it and fit a sampler in the workshop. Repeat in the reverse order. Keep an independent list of module serials, firmware, calibration records, specimen IDs and expected windows.

1. Check isolation with the data connection present. Inspect seals and cable restraint, then check water ingress at the service cover and core separately. Test retention and wet mass at empty, partially filled and full conditions.
2. Present a wrong module, stale calibration and interrupted boot. Confirm that identification power alone cannot run a pump. Demonstrate firmware recovery on each project controller.
3. Replay a previous installation's delayed readings after reconnecting. Cut power while recording. Reconcile gaps and rejected records against the independent log. Require a new installation number and at most one accepted result per product and window.
4. Verify the method separately. Compare the optical channels with reference probes. Check the sampler for carryover, preservation and specimen custody. Confirm response time and intake flow for a gas lab before choosing a survey speed.

The [native calculations](../models/science/wet-labs.sysml) check service conditions, commissioning, record eligibility and resource allowances for stated inputs. The tests supply freshness, identity matches and sequence validity. Actual detection, persistent storage, physical isolation and field accuracy still need demonstration.

## Validating the sampling purpose

The [HAB and methane study](ecological-sampling.md) supplies scientific-system models and proposed observation tasks. Its native checks establish traceability. HAB validation needs independent reference collection, sample-integrity and preservation checks. Methane concentration mapping needs calibrated references, response/transport lag, speed/depth and fouling tests; flux instruments need separate leakage, disturbance, bubble partition and unattended-cycle tests. Both need synchronized context, explicit missing records and full campaign costs. These are planned investigations, not executed scientific validation procedures.

The [persistent-monitoring screen](simulation-studies.md#persistent-river-monitoring) adds virtual checks for current compensation, insufficient propulsion, reserve crossing, missing observations, dwell reset, ordered repeat circuits and persistent mooring loss. A smaller time step checks numerical sensitivity. These checks test the execution mechanism; physical validation still needs measured propulsion and full installed power, local multiweek environmental histories, mooring loads and sensor drift/fouling. The first water comparison should pair a fixed reference with repeated mobile transects, retain missed intervals, and measure servicing effort over the same campaign. Assess concentration accuracy separately from any inferred or directly measured flux.

The [dock study](../models/configurations/dock-monitoring.sysml) also needs independent force-addition, wave-direction, thrust-saturation, charging-interlock, retry, outage/recovery and event-order checks. Physical tests must measure both directions of travel, combined sail/motor thrust and power, capture success versus current/wind/waves, charger losses, failed-return reserve and repeated release. Test payload response and calibration separately: completing a circuit with a working sensor still does not accept its chemical measurements. An independent multiweek pilot should retain missed surveys, dock downtime and human interventions, and compare the mobile contribution with a fixed-only reference.

The [wave-coupled comparison](../models/vehicle/verification/wave-monitoring.sysml) needs three linked physical experiments before it can support a propulsion selection:

1. Measure each installed configuration's mass, center of gravity, drag and motor thrust/power over advance speed. Include the furled rig and actual appendages. Measure sail forces and actuator demand under steady apparent wind before attributing an energy benefit to combined propulsion.
2. Identify heave, pitch and roll amplitude and phase with free-decay and controlled-wave tests. Synchronize motion, mast apparent wind, speed through water, GNSS, rig loads, motor electrical power and propeller immersion. Test both directions and oblique waves, including ventilation and re-entry. Use separate calibration and validation cases; changing damping until one run agrees is not independent validation.
3. Pair mobile measurements with independent scientific references. Measure intake air entrainment, response lag, motion bias, fouling and calibration drift, then exercise sheltered capture/charge cycles and progressively longer river deployments with recovery support. Navigation speed, valid concentration measurements and flux accuracy need separate verdicts.

Published work supports these test mechanisms, not the study's numerical coefficients: [Akiyama et al.](https://doi.org/10.3390/jmse11061104) couple sailboat dynamics with environmental and control models, [Augier et al.](https://doi.org/10.1016/j.jweia.2011.11.006) measure unsteady apparent wind and rig loads, and [Huijgens et al.](https://doi.org/10.1080/20464177.2022.2138736) demonstrate ventilation/propulsion interactions. The [source register](../models/evidence/wave-monitoring.sysml) records access and transfer limits.

The longer-term [environmental sampling goal](../models/missions/goals.sysml) needs a separate validation argument: do the measurements answer a useful Columbia River ecological question at an affordable cost? I will compare a harmful-algal-bloom use case and the methane pilot with prospective data users. For methane, compare the incremental value of repeated mobile maps with fixed-only observations and conventional collection under the same spatial/event support. Local holdings, useful products and acceptance criteria remain to be agreed before choosing the first pilot.

Before a sampling demonstration, I need an identified payload and vessel configuration, a protocol, measurement and sample-handling quality criteria, calibration and location/time/depth records as applicable, an independent reference method, and a full cost basis covering deployment, retrieval, servicing and analysis. There is no selected payload or executed scientific validation procedure yet. A successful Gorge passage establishes neither ecological data quality nor affordability.
