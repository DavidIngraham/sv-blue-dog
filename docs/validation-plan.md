# From virtual evidence to water trials

[Series guide](index.md) · Previous · [What the studies show](simulation-studies.md)

## What would qualify the peripheral firmware?

The [peripheral tests](../tools/peripherals/README.md) compare the Rust candidates with reference software and independently signed reset fixtures. The S1 replay covers 100,000 control frames. The [N1 receiver and transmit queue](../studies/steering/rust-baseline.md#executable-and-resource-boundary) reached 143,365 emulated instructions against a 150,000-instruction screen. An always-ready memory sink drained the queue. Interrupts, peripheral timing and asynchronous scheduling remain unmeasured. The W1 image has startup code for a standalone bench. N1 and S1 still need their board applications. The update library still needs a protected supervisor, keys and boot handoff.

Before connecting drives, compare accepted reports, reject reasons and persistent state under saturation and missing, delayed or repeated input. Check timing at board pins with the intended interrupt load. Test the optional individual wind paths on both receiver assignments. A rejected or disagreeing acquisition must never become a valid observation.

| Boundary | Independent check on the installed hardware |
| --- | --- |
| N1 radio to controller | Inject two channels of known timing and amplitude. Remove a capture buffer and interrupt the serial connection. Reconcile reports and gaps on the controller clock. |
| W1G to controller | Synchronize the analog waveforms, capture trigger, encoder and attitude. Test wet and distorted signals. Check the distinction between path quality and an accepted wind vector. |
| Each S1 to its bridge | Test the calibrated motor identity, positive and negative demand, loss of permission and missed current samples. Measure time to inhibit. Require a fresh local release after reset or trip. |
| Update service to local supervisor | Interrupt each write and the confirmation step. Reject stale authority, wrong hardware and damaged images. Test rollback with the gateway absent and the drive supply inhibited. |

## Does the boat fit at full lock?

For SC-038 I would bound the forward and aft extremes through the entire accessible rudder sweep. Include fittings, backlash, assembly tolerances and measurement uncertainty. Check the bound against a 1.20 m gauge on the assembled boat. A nominal hull length or a model with missing appendages leaves the check open.

## What should the new shafts do when power disappears?

I would secure each [cartridge](../projects/vessel/actuation/servo/cad/README.md) in a guarded load fixture and verify independent inhibition before applying external torque. Test both signs at 10 and 16.8 V, then repeat at the onset of thermal derating. Log phase currents, bus voltage, winding and board temperatures, shaft angle and reaction torque. Compare the encoder directions with a separate angle gauge before installing the spur drive.

Test loss of supply, a jam and an interrupted turn separately. Record the highest coast speed and stop load, seal leakage, bus rise and any motion after torque is inhibited. A retrieval message cannot establish that an unpowered helm will stay centered or that a wing will turn into the wind. I need a demonstrated recoverable state for both axes before testing an unattended mission.

## What survives a lost radio link?

For SC-029 through SC-032 I would isolate the local station from the remote server, remove cellular coverage and interrupt a log transfer. Leave a hole in the sequence, restart the gateway, resend an identical record and then send a conflicting copy. Check the original journal, the acknowledged range, the live status age and the energy needed to keep reporting every 30 seconds on a working link. Physical radio throughput, time to acknowledge an abort and battery cost still need measurement.

The [local edge tests](../projects/shore/gateway/README.md) include a map revision, an interrupted transfer, a failed firmware trial and command retries. Require separate review of the chart source and the resulting bytes. A small level update must match the installed reach and datum. Check rejected signatures and wrong epochs after a reset. Confirm no drive becomes enabled by installation, a reconnect or an expired grant.

In the [fleet comparison](../projects/shore/backend/tests/fleet.py), I can ask the same question of two stations. What happens if another operator assigns a nearby destination after I review a loiter area? Both stations must check again at confirmation. Inspect each recipient separately, including one without loiter support. Look for a signed instruction, a receipt and a subsequent guidance report. Only the last of those identifies what the boat says it is doing.

For the [command boundary](../studies/fleet/implementation.md#who-can-authorize-a-command), I start with a nearby loiter request and then choose one that leaves too little time to return. The operator must be able to distinguish a station refusal, an unanswered task and a vessel rejection. Repeat with a delayed status, a reboot between review and confirmation and a latched steering fault. Check that the field station refuses simulation inputs even from an administrator. Before sailing I still need to compare the signed request and returned guidance with independent observations of the helm and the physical inhibit.

Interrupt a live passage with a second order queued and both radios offline. The station must keep the last received vessel state separate from the pending Hold. Restore only LoRa and check which task arrives first. Try the old order again after the Hold. Test a stop arriving just before expiry and one arriving exactly at expiry. Repeat with conflicting positions from the same controller, then with conflicting controller identities. Measure the delay through the radio separately from the time to withdraw drive authority after reception.

For publication, submit a valid position and an uncredited sample together. Confirm only the position appears. Grant credit, withdraw the result, replay the original records and restart the service. Check the public map and downloads for the withdrawal and for any private fields. I still need to repeat this with real instruments and gateway outages, and check that two boats sampling one scheduled window cannot multiply campaign credit.

## How would I check a steering decision?

Replay the [H1 courses](simulation-studies.md#when-does-steering-save-energy) with the same loads on both axes. Synchronize battery current and voltage with commanded and measured angles. Separate disabled, holding, moving and stalled intervals. Check simultaneous peaks, motion after power removal and the delay between a jam and isolation. Repeat on new load histories after fitting the motor constants.

The [leg-release checks](../projects/vessel/assembly/tests/test_h1_steering.py) challenge missing, expired and increased return estimates and a battery exactly at the sum of leg, return and reserve demand. Repeat them on the installed controller. Withdraw a valid estimate during a pass and verify the local contingency. Carry the measured battery state through the turnaround, including a delay and a restart. Increase the adverse current until the boat loses headway and check when the operator requests retrieval.

For upwind sampling, compare the estimated speed along the bow with speed through water. Measure how much speed the boat loses during each unloading interval and how reliably it completes the next tack. Check both line ends independently. Record bow angle, yaw rate and shaft position when the wing moves to neutral during a stalled turn. Inject a contact and stale motion data during recovery and confirm the turn deadline still applies. Compare actual instrument quality with tilt, acceleration and immersion before using any simulated opportunity as a planning target.

Compare [predicted return progress](mission-simulation.md#how-much-energy-stays-available-for-the-way-home) with supervised passes in the same wind and current. Include forecast errors, rapid changes after release and a missed recovery point. Measure how often actual progress falls below the estimate before adopting a speed allowance.

For the [heel-control comparison](simulation-studies.md#can-heel-control-improve-coverage), sweep both leading edges through broadside and back at 1.8 and 5 m/s. Measure forces and shaft moment at several inclinations, including beyond 20° of heel. Check the delay before lift returns. On matched supervised passes, synchronize instrument flags with motion and battery draw. Check whether one second inside the motion limits predicts an acceptable reading, especially upwind and in crossing seas.

### How would I check the Gorge model?

Start with the [960 and 720 mm wing kits](../projects/vessel/assembly/candidates/reference/cad/rig.md). Keep the full-height calculation as a reference. Weigh the head and spar, measure the loaded center of gravity, then measure righting moment against heel in still water with the rig dry, flooded and partly sealed. Record drainage, rudder immersion and recovery from a restrained knockdown. Compare these results with the predicted waterline and moment curve. Use separate trials for fitting and for testing. Check the smaller wing's lift, drag, stall and shaft moment on both tacks before transferring the full-height wing data.

First check the [wave calculation](simulation-studies.md#how-does-the-hatchery-reference-compare) against its declared inputs. Each independent set of linear waves should carry variance equal to its significant height squared divided by 16. Compare the crest correction against a direct sum, check the surface gradient and vertical speed, and verify that the [rendered water](../projects/simulation/replay/surface.mjs) and hull encounter the same crests at the same times. With no background waves, a passing wake should leave still water once it has crossed the gauge.

Then deploy synchronized wave gauges near the Hatchery and on both sides of the constriction at Stanley Rock. Record wind, current, level and passing traffic. Compare arrival times, direction and energy by frequency to test the [assumed channel losses](../projects/vessel/assembly/analysis/reach_waves.py). Separate vessel wakes from sustained wind waves. A match at the source alone cannot establish conditions farther upriver.

On a supervised pass, measure vessel position, attitude and angular rates independently. Use actual speed and heading to compare encounter periods with the fixed gauges. Hold back entire weather episodes to test crest heights, tilt and first loss of steering. Repeat the calculation with smaller time steps and more hull cells. An unresolved difference in the decision to keep sailing leaves that condition outside the usable model.

For the [predictive pilot](simulation-studies.md#can-better-sensing-and-predictive-control-keep-the-boat-sailing), measure peak absolute heel over each 0.6 s forecast and the submerged blade area after 0.3 s. Record yaw rate, wing angle and actual steering force. Separate jibes from ordinary sailing, and score partly exposed blades separately so fully submerged intervals cannot hide a missed loss of steering. Measure release disturbance from the launch support. Repeat with both wind heads exposed to spray together and with a plausible but biased primary reading. Verify drive withdrawal on common loss even if the balance still reports load. I would check these predictions and the actual drive rates in restrained trials before testing free departures.

For the [compact hull comparison](../studies/steering/compact.md), measure free trim and the righting arm at small angles and 20 degrees with the lab installed. Record blade immersion, ventilation, shaft angle, torque and electrical power on the same clock through repeated turns. Vary the time the blade spends clear of the water independently of the response time of the drive. Compare 100 ms and 600 ms electrical averages against the pilot's predictions, including reversals, stalled holding and a pack near the protected reserve. Check the hot and cold voltage limits and bypass behavior of paired panel sections before connecting the charger.

For the [variable wing trial](../studies/steering/reach.md), measure the fore-and-aft force and the yawing moment at all three mast positions, including the transition through zero boat speed. Check whether easing starts before peak heel and whether there is enough time to recover steerage. Compare the forecast with through-water speed measured independently of the chart current. Repeat the light-air leg in both directions to separate rig performance from current error.

The [yaw and reversal study](../studies/steering/yaw.md) compares predicted shaft angles with the next simulated encoder reading. I still need loaded measurements of the time from command to opposing force. Synchronize the wing encoder, mast bending, yaw moment, roll and yaw rates, and speed through water. Compare the commanded and measured side force before, at and after each reversal. Check whether the measured torque still opposes rotation when the shaft arrives. Repeat with a blade breaking the surface and with a common wind outage. A simulated finish alone cannot establish either damping or recovery authority.

For the [steering speed study](../studies/steering/steerage.md), survey the antenna and inertial sensor relative to the loaded center of gravity. Rotate the boat about a measured point while recording position fixes, velocity, angular rate and their capture times. Compare the inferred motion at the center against an independent reference. Repeat after a gap and with a displaced or delayed fix. Verify that rejected fixes never extend sailing authority. On the water, measure flow and immersion at the rudder during turns and compare them with the predicted minimum speed and any reported shortfall.

For the [turn timing study](../studies/steering/progress.md), synchronize an independent heading reference, water speed, heel, shaft motion and drive current. Repeat turns near the timing boundary with a missed observation, a failed drive and a narrowing chart corridor. Check the clearance prediction against the swept track. Distinguish a brief crossing of the target from sustained recovery of steering speed and heading. Measure energy through recovery and record any intervention, including a later stop after an apparently successful turn. The diagnostic heading, heel, speed and duration bands still need comparison with measured control authority.

In the [virtual turning experiment](../studies/steering/moments.md) I can hold the shaft targets on a copy of the moving boat. This isolates the effect of later commands. I can also substitute the predicted shaft angles without changing the simulated boat motion. That measures how much of the load error comes from tracking the shafts. The simulator and pilot share assumptions about wing forces. Agreement in this test leaves the physical loads unverified.

For the physical check, record wing side force and shaft torque, blade immersion, local water velocity and rudder loads on the same clock as heading, roll and shaft motion. Compare signed moments about the center of gravity after 100 and 600 milliseconds. First hold each target on a test rig and replay the recorded angles. Then allow normal updates, including reversals. Separate changes in rudder load caused by emergence, air drawn down the blade and flow reversal. Compare how often the wing restores the turn with how often the correction increases heel or stalls a drive.

For the [independent roll estimate](simulation-studies.md#what-can-motion-tell-me-with-w1g-disconnected), synchronize a calibrated mast-base balance with the inertial sensor. Transfer the measured moment to the boat’s center of gravity and account for the rig’s weight and inertia. Compare matching 300 ms windows on both tacks with the lab fitted and removed. Withhold wind reports, repeat waves with the wing unloaded, and introduce a motion data gap. Count false indications, missed loads and wrong directions on separate runs.

For the [heel-assisted wind estimate](simulation-studies.md#can-heel-help-when-the-wind-head-loses-the-flow), repeat the same roll history with steady wind, a gust and a passing wake. Vary the time the wing turns edge-on. Measure the wind at the rig independently while the head is outside its calibration range. Check false high-load indications, the largest angle errors and the time to a clean reading. Introduce traffic, a failed position fix and a rising roll during the passive wait. Check both drive permissions and the retained retrieval request.

Check the [W1G head](simulation-studies.md#what-wind-does-the-wing-tip-see) against independent, undisturbed wind at 2, 5, 10, 15 and 20 m/s. Turn through 30° heading increments at −20°, 0° and +20° heel. Sweep shaft speed, pitch and roll, then repeat with spray, pooled water and dirt. Log raw echoes, capture clocks, measured shaft and attitude, reference wind and power. Test on runs excluded from calibration. The [trial targets](../models/science/hull.sysml) allow 5° and the larger of 0.5 m/s or 5% speed error within one second. Count missing, stale and suppressed measurements as misses. Verify that late data, a reboot or an inverted launch cannot restore motion authority incorrectly.

At lower speeds I would bracket the [predicted disagreement threshold](../studies/steering/navigation.md#which-physical-effect-should-i-measure). Repeat with a common timing signal, exchanged electronics and reversed shot order. Compare the fixture alone and with the wing, matching yaw and surface wetness. Record the rejected paths as carefully as the accepted ones.

Repeat weed encounters with known strands and a surveyed patch edge, including an unmapped edge. Measure drag, yaw response, steering current, time to clear, optical attenuation and panel output through the return. Challenge the same encounter with a depleted pack, a sensor dropout and a controller restart.

### Which wing measurements come first?

The [prebuild checks](simulation-studies.md#which-assumptions-matter-most-before-building-h1) put the highest priority on wing force and shaft moment. I would start with both signs of load on each incoming edge and compare the results with the [simulated load cases](../projects/vessel/assembly/analysis/README.md#repeat-the-prebuild-checks). The largest sampled nominal force was 9.22 N and the largest absolute shaft moment was 0.92 N·m. They occurred at different instants outside the nominal aerodynamic range. Neither value establishes a fixture rating or a design limit.

Record the unloaded zero, mounting geometry, calibration, clock offsets and uncertainty. Measure force along the bow and to port, torque about the vertical shaft, air velocity, heel and encoder angle on one clock. Repeat the same conditions from opposite directions to check hysteresis. Keep one set of runs separate from any parameter fitting.

Next compare the recorded turn histories with a moving wing. Check how long the actuator takes to reach neutral, whether lift recovers on the other edge and how much battery energy the turn costs. The simulator exports one point per 100 ms control update. Resolve faster shaft and electrical transients separately. Use these tests to choose the next simulation inputs before attempting to validate a return forecast on the water.

## What would establish a useful campaign?

First, agree on a single observation product and its acceptance limits. Bench-test timestamps, depth and position metadata against an independent record. Drop observations, reboot during storage, repeat an upload and check that one scheduled slot can earn at most one credit. A deployment without any accepted match has undefined cost per accepted match.

For SC-033 through SC-037, register the deployment cohort, schedule, configuration, sites and matched conventional method before starting. Record the commissioning time and three separate deadlines. When was hands-on service first required? When did the instrument or the delivered coverage first cease to qualify? When was safe recovery first lost? Carry ties and gaps through restarts and delayed repairs. A record that ends after three healthy days gives three days of evidence, with the later failure time unknown.

I would first challenge the [service record](../projects/vessel/assembly/analysis/service_record.py) with two separated misses and then two consecutive misses out of 56, a late correction, an exhausted consumable, a lost day, a missed trip and a repair that requires relaunch. Check the final time and cause against an independent log. Sum both technicians’ hours on a shared visit, account separately for remote support and compare actual costs per accepted observation. Preserve incomplete deployments in the denominator. Repeated starts in the same weather require a separate analysis of dependence.

Before a supervised pilot I need evidence for traffic coverage, recovery access, energy reserve, pack isolation and the loaded boat’s stability. Compare the mobile record with an independent reference. Include invalid data, missed launches and all service effort in the campaign report. Expand the reach or duration only when the prior conditions remain supported.

```sysml-report BlueDogScienceRequirements::Checks
```

These procedures are planned. Software checks exercise model decisions. No physical or scientific acceptance follows from a software pass. [Review evidence status](current-assessment.md).

## Can the boat deploy itself?

Compare a shore-assisted launch at the reach with a remote launch on the same observation schedule. Before a field trial, replay zero headway on either leg, missing current and pack observations, a missed first slot, a return exactly at reserve and loss of the optional drive. A nominal arrival must never convert a missed window into an accepted one.

For an authorized trial record current, wind, speed over ground, energy at the pack, timing of each leg and remaining retrieval margin. Use an independently supported return. Check the operator’s decision to turn back before conditions deteriorate. This exercises SC-002, SC-003, SC-006, SC-007 and SC-013.

## What happens if the main bay floods?

The [ingress probes](simulation-studies.md#can-the-controller-recognize-a-leak) expose a distinction I need to preserve in the experiment. A disconnected monitor can go silent, while a failed contact can keep reporting dry. Record the actual water level, reported state and sampling timeline independently. Repeat with a false wet report and a broken shore link. The computer simulation retains the request in memory across a modeled restart. A bench trial must demonstrate actual persistence.

I would first load and cycle a printed joint with an insert, then a through-bolted joint with sleeves. Refit the actual equipment without opening other modules. Check the gland paths, the deck opening and the [pump reservation](structures-and-recovery.md#what-stays-bonded) with a rigid dummy.

Before covering the lower keel, inspect the backing strips and glass transitions. Check the closed cell for leakage under representative immersion and after cycling the ballast loads. Repeat after removing and refitting the independent lab. Weigh the wing dry, measure its immersed displacement at different orientations and weigh it again after draining.

Measure the volume that remains sealed after loss of the main bay. Then use a supported tank fixture with inert battery and payload masses. Flood that bay, check the steering and lab boundaries and record freeboard, pitch and roll with power removed. Record the lowest opening as well as both deck ends. Repeat for each loading. Use a restrained fixture to measure righting moments from both sides through inversion at several wing positions. Check whether the released hull returns without assistance, including after water retention. Test secondary losses with controlled compartment surrogates and independent support. In a powered bench test, inject a leak during sampling and interrupt the alarm link. Check the recorded gap and retrieval request even after a restart. These are the planned checks for SC-018 through SC-020.

## Can I transfer the ballast?

On a supported fixture I would move the **same serialised shoe** between the [K1 and K2 blades](../projects/vessel/assembly/cad/K1/README.md). First check each closed volume with the parts separated and wet the empty sockets. Record the mass, centre, key clearance and alignment. Apply combined bending, shear and torsion to the supported joint after agreeing the load cases. Measure slip, bearing damage, pin loads and leakage before and after repeated assembly, grit, grounding loads and fatigue cycling.

Try a wrong shoe, one partially inserted pin, an unsecured lock and a power interruption partway through service. Require independent support and a fresh inspection before releasing the fixture. Recover the original laboratory records, repeat commissioning and verify that a blank inhibits acquisition. Then repeat the supported flood and inversion checks with the sockets wet. Simulate blade and shoe leakage separately with the main bay flooded. Test the restored profile across both seams and the lab tail.

## How much water is under the keel?

For SC-021 through SC-027 I would check the shoreline and depth grid against independent survey points, particularly across the intended tack and return corridors. Repeat at the lowest approved level. Check the gauge zero, spatial transfer, clock, survey age, vessel loading and wave motion. A chart cell can be two metres wide even when the underlying survey is much coarser.

In simulation I can hide a shoal from the controller, delay an update or block the return. I need to follow the boat after a steering veto because momentum and current can carry it into danger while it waits for help. Before a field trial I still need measurements of drift, stopping and turning, recovery response time, and the controller's storage, latency and power costs.

## Will weed slide clear?

For [R1](../projects/vessel/assembly/candidates/reference/cad/Rudder/README.md), measure both signs of hinge moment at several immersion depths. Check the shaft, guide, gap and two seals after repeated wet loading. Compare the covered stock with a bare swept blade and the rectangular control under the same tow conditions. Stop on overload, loss of steering or leakage. A steering hold cannot force a physically jammed blade back to centre.

For SC-017 I would start by dragging a soft line along the finished bow, keel root, sampling faces and toe. Repeat across the stern at full steering travel. Check the powered variant separately. A smooth hull can still collect strands in a rudder gap. Then tow the loaded hull through representative vegetation, with a blank and with each fitted lab. Record what stays attached, steering effort and any interruption to flow or optical measurements. Set acceptable limits before the trial.

## Can two labs share the same boat?

I’d first build a glassed section spanning the two floors around [F1](../projects/vessel/assembly/cad/F1/README.md). Load it without a face installed. Measure strain around the aperture, displacement at the floors and any permanent set. Inspect the inner glass and check for leakage at the cup, header and keel lid separately before and after cycling. Establish proof loads, fatigue exposure and acceptance criteria from the actual installation before the test.

Compare four and six screws on the same fixture. Measure retained clamp load after wet cycling and repeated removal. Try a missing screw, a fouled seat and a blank. Check that a lost retainer or failed seal inhibits acquisition. The [commercial probes](results.md#can-i-fit-the-bloom-sensors) need a separate trial. First agree the depth band, acceptable bias, dwell time and allowable gaps per tack. Compare the aft fixture with an independent probe clear of the wake at the same measured depth. Repeat at several depths with discrete pigment samples and a fixed reference. Check the optical field for reflections from the keel.

Repeat upright, at 30°, 35°, 40° and 45° both ways, during turns and after a wave uncovers the face. Synchronise surface video, motion, local pressure corrected for air pressure and port offset, wetness and all five channels. Test bubbles with the face wet, a blocked port, lost pressure readings and a return to water mid-window. Measure time to settle again. Keep invalid intervals as gaps and compare accepted coverage by tack, speed and depth. A high-resolution pressure reading alone cannot certify that the optics see clean water.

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

1. Measure each installed configuration's mass, center of gravity, drag and motor thrust/power over advance speed. Include the rigid wing turned into the wind and the actual appendages. Measure sail forces and actuator demand under steady apparent wind before attributing an energy benefit to combined propulsion.
2. Identify heave, pitch and roll amplitude and phase with free-decay and controlled-wave tests. Synchronize motion, mast apparent wind, speed through water, GNSS, rig loads, motor electrical power and propeller immersion. Test both directions and oblique waves, including ventilation and re-entry. Use separate calibration and validation cases; changing damping until one run agrees is not independent validation.
3. Pair mobile measurements with independent scientific references. Measure intake air entrainment, response lag, motion bias, fouling and calibration drift, then exercise sheltered capture/charge cycles and progressively longer river deployments with recovery support. Navigation speed, valid concentration measurements and flux accuracy need separate verdicts.

Published work supports these test mechanisms, not the study's numerical coefficients: [Akiyama et al.](https://doi.org/10.3390/jmse11061104) couple sailboat dynamics with environmental and control models, [Augier et al.](https://doi.org/10.1016/j.jweia.2011.11.006) measure unsteady apparent wind and rig loads, and [Huijgens et al.](https://doi.org/10.1080/20464177.2022.2138736) demonstrate ventilation/propulsion interactions. The [source register](../models/evidence/wave-monitoring.sysml) records access and transfer limits.

## Would the extra trips be worth it?

I’d give the same researcher two records for the same period. One contains the fixed station alone. The other adds the boat’s checked observations, including the gaps. Can they identify a change across the reach that the station missed? How often would a person have had to visit by boat to get comparable information?

I need a named data user, an agreed protocol and independent measurements before running that comparison. I’d count the time spent retrieving the boat, maintaining the instruments and processing samples alongside the hardware and laboratory costs. I haven’t demonstrated the value or cost of that product on the river yet.

---

Continue with [What the evidence supports](current-assessment.md).
