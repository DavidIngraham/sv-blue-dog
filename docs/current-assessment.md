# What the evidence supports, and what I need to learn next

[Science mission](index.md) · [Gorge archive](archive.md)

**16 December 2026 · SC-01 · engineering proposal**

I am designing for repeated, reference-supported observations of Columbia River ecology. Harmful algal blooms are the first priority. Methane concentration and flux remain distinct research options. The [science mission](../models/science/mission.sysml) is the current design authority.

| Engineering question | Evidence today | What would change the decision? |
| --- | --- | --- |
| Which product matters? | The [ecological review](ecological-sampling.md) identifies observation gaps. | Agree one product, site, reference and acceptance limits with a data user. |
| What must the system do? | [Fourteen requirements](requirements.md) have modeled allocations and [planned checks](validation-plan.md). | Demonstrate the chain from scheduled visit to accepted record and retained gap. |
| What hardware is needed? | A central sealed core, AIS-only watch, modular instrument and optional drive are allocated. | Measure installed mass, trim, righting and water ingress. Confirm non-AIS coverage before any launch. |
| Can a campaign last weeks? | The [energy screen](energy.md) reaches reserve after 4.70 or 3.52 days without replenishment. | Measure load and return demand, then compare battery service, docking and generation on the same schedule. |
| Can the science be trusted? | [Virtual studies](simulation-studies.md) count opportunities under synthetic conditions. | Use independent references, record every failed visit and compare full campaign costs. |

**No deployment is authorized.** AIS cannot cover every hazard. The operator needs a reviewed reach, a credible means of covering non-reporting traffic and an independent retrieval plan. Neither the optional ESC nor the former camera studies close that gap.

The next bench demonstration should synchronize the controller clock, reference log and instrument identity. Interrupt power mid-record and verify that the same scheduled visit cannot earn credit twice. Follow with a bounded, supervised water trial only after closing the operating conditions.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

I selected the SARA-R510S-01B for LTE-M. The [service architecture](architecture.md#how-can-the-boat-update-its-own-communications-path) covers project code and field-updatable vendor images, including the updater itself. The [test plan](../models/vehicle/verification/requirements.sysml) is open. The fixed MAX-M10S vendor ROM stays in the inventory as exempt. I need a device-by-device inventory and independent restoration evidence, starting with a forced outage during a modem or gateway update. The [routine energy estimate](energy.md) retains provisional allowances.

The [battery service and restart proposal](energy.md#how-does-the-boat-recover-from-a-voltage-dip) separates recovery reserve from voltage stability. The [model](../models/configurations/installation-storage.sysml) defines isolation and restart checks. I still need to measure cold and aged pack sag, recovery after load removal and startup current on both banks, then interrupt power during an update and a pack exchange. The [PS1 always-on circuit](../cad/power/PS1/README.md) passed KiCad electrical rule checks. The next bench test should drop each drive permit and sweep a simulated pack through rebound while observing the actual latch output. The controller, input protection, branch switches and shared selector still need hardware integration. No voltage settings or physical recovery tests are accepted.

I kept [Rev A](../cad/wind/W1/README.md) and [Rev B](../cad/wind/W1B/README.md) for comparison. [Rev C](../cad/wind/W1C/README.md) keeps the four adjacent paths and simultaneous receivers. Moving the second gain stages into the MCU and using isolated arrays cut hand placements from 122 to 82. The [board audit](../cad/wind/W1C/Checks.json) covers 385 pads. The [fit study](../cad/wind/W1C/W1-Fit.json) leaves 6 mm over the transducer backs at both reflector positions. Cable bends, seals and retention still need a physical check. The [candidate](../models/configurations/ultrasonic-wind-w1c.sysml) and [native study](../models/analyses/ultrasonic-wind-w1c.sysml) estimate 1.28 mW at 1 Hz versus 2.04 mW sequentially. The $99.42 parts estimate includes 20% contingency. I need to confirm gain, feedthrough and reference settling with the 470 Ω drive arms, then see both arrivals shift about 21 µs when the [reflector](../cad/wind/W1C/W1-Geometry.pdf) moves from 25 to 29 mm. Firmware, fabrication review, skew, wet and reversed flow, post wake, energy and installed qualification remain open. The wired Calypso retains its budget.

For a five-board lot the [Rev D assembly study](../cad/wind/W1D/README.md) estimates $26.42 per populated board versus $30.24 for Rev C under the same Economic pricing assumptions. The [layout check](../cad/wind/W1D/Checks.json) covers 104 top-side placements. I need a supplier quote and a comparison of both received waveforms and whole-head energy before choosing the buffer. A simple capacitive model predicts 1.47 dB less drive voltage. Rev C remains the hand-build reference.

The [hand-assembly study](../reviews/ultrasonic_wind/frontend/README.md) puts the hybrid wind receiver at 82 placements and the integrated alternative at 76, including seven resistor arrays. I would test the hybrid first. Its external input amplifier lets me measure the weak signal before programmable gain. Both pin allocations fit on paper. The next comparison needs identical weak arrivals mixed with transmitter leakage to measure timing drift and recovery from clipping.

I selected the [40 × 24 mm N1 mast node](../cad/ais/node/README.md) for primary AIS watch. The [configuration](../models/configurations/ais.sysml) retains 150 mW for the chain while the node targets 35 mW at J2. Electrical and layout checks support a [hand-reflow pilot](../cad/ais/node/production.md). The [RF1 test points](../cad/ais/node/README.md#rf-assumptions-and-bench-tuning) let me isolate the dipole from the receiver by removing R4. I still need calibrated measurements of both halves and frame recovery with the link restored. The [streaming C receiver](../packages/n1/README.md) has recovered overlapping synthetic frames on a host. Radio firmware integration, installed measurements and [AIS-01 through AIS-04 verification](../models/vehicle/verification/ais.sysml) remain open. First prove continuous two-channel capture under unequal signal levels and measure current at the same time.

The [M1 installation study](../cad/ais/mast/README.md) fits the straight dipole and N1 into the reversible trial 105 wing at nominal dimensions. The [M1-L trial](../cad/ais/mast/light/README.md) keeps the solid X sheets through the radio bays at 50 mm pitch. Thinning them from 0.84 to 0.44 mm cuts estimated filament from 1,299 to 966 g. In the [sealed weight comparison](../cad/ais/mast/weight/README.md), that lowers the boat’s center of gravity by 9.4 mm using solid CAD masses. The weakest sampled 30° restoring moment increases from 10.35 to 11.30 N·m. Pitch remains unstable at the sampled balances at 150° and 175° on either side. I need to compare glassed joints for local buckling, then weigh the installed assembly and observe an unpowered release. The auxiliary electronics still use assumed envelopes. Joint strength, retention and sealing require physical tests. The two optional auxiliary cable exits move 79–84 mm relative to the deck over a quarter turn. I need to compare inboard routing with keeping those boards below deck before fixing the geometry for electromagnetic analysis.

The [single-radio AIS simulation](../reviews/ais_rf/single/README.md) recovered both simultaneous bursts in 254 of 256 equal-power trials at 18 dB energy per bit relative to noise density. Large power differences caused severe losses. In the separate [streaming replay](../reviews/ais_rf/node_replay.py), the host recovered 255 of 256 equal-power pairs and no weak frames in either 65 dB case. I retained the dual Si4362 as the performance benchmark for identical conducted inputs. Measure the useful range of signal imbalance and compare it with encountered traffic before claiming coverage.

**The [printed wing](reference/sensing-configurations.md#can-the-antenna-and-both-radios-share-a-mast-board) can accommodate the proposed envelopes in its outer profile.** The [W1 receiver layout](../cad/ais/wing/README.md) places the strip edge-on, 266 mm from the assumed communications tray along the chord. The [routed PCB](../cad/ais/wing/prototype/README.md) passes KiCad layout and connectivity checks. Fabricator review, connector and rib clearances, mass distribution, antenna tuning and simultaneous radio tests remain open. ExpressLRS hardware and power are still undecided. The [150 mm F3 comparison board](../cad/ais/foil/README.md) passes KiCad layout checks. The [antenna study](../reviews/ais_rf/counterpoise.md) predicts up to 0.66 dB loss relative to the 171 mm F2 with nominal trial components. Feed impedance remains mesh-sensitive. Measure both antennas dry and wet with the final harness and compare simultaneous reception before reducing the reserved space.

**The monitored worm drive saves power but still misses measurements.** In the [paired comparison](simulation-studies.md#can-a-worm-drive-hold-the-wing-between-corrections), the 35 ms drive finished 127 of 128 upwind attempts at 144 mW of wing power. It requested retrieval for every exercised jam. It also missed three previously sampled locations in rough water. Across all routes it covered 354 strips against 356 for W105. [Battery cost per covered strip](energy.md#what-would-let-the-wing-sleep) rose slightly.

I would keep this as a bench candidate. The [sample traces](../reviews/sailing_loop/worm_assembly_study.md#where-did-the-samples-go) point to excess vertical acceleration and tilt. I would test sampling opportunities in rough water, measure the loaded start and unpowered holding after lubrication changes and verify the complete 3.1 mW standby estimate. The installed torque limit still prevents starting against the full specified load. A seizure without a request to turn can go undetected.

For the [traffic-free ship control budget](energy.md#what-does-ship-control-draw), the reference pilot averaged 0.829 W for estimating motion, planning and driving the wing and rudder. Lower-loss components could bring this to 0.418 W on the same motion, with substantial uncertainty in idle and holding loads. The alternative software saved little, lost previously sampled locations and increased battery energy per covered strip. I would keep the reference pilot and [measure the installed loads](validation-plan.md#start-with-measurements-that-change-a-decision). The full boat remains a separate, much larger budget.

For repeated transects in Bonneville Pool, I would test [two-axis water speed](simulation-studies.md#does-a-water-speed-log-justify-a-service-visit) alongside a fixed science reference. On 102 matched simulated observations it reduced current error from 0.136 to 0.023 m/s. A paddlewheel left lateral slip unresolved. Continuous power for the two-axis reference exceeds the estimated motor savings in the illustrative 0.5 m/s comparison. I need local evidence on low-speed accuracy, fouling, duty cycling and how often cleaning would require an extra trip beyond manual charging. The comparison adds no instrument or propulsion hardware to the boat.

The [expanded traffic trials](../reviews/sailing_loop/avoidance_challenge.md) exposed collisions with boats coming up astern. The [predictive controller](../reviews/sailing_loop/predictive.md) finished all 192 overtaking trials without contact, but 117 passes left less than 5 m. On 48 new low-visibility upwind intercepts it finished 37 and covered every cell in 42. All 11 timeouts used the adverse wing coefficients. The 90% target and the goal of keeping every previously sampled location remain open. I would measure detection range astern and speed recovery after a tack before any river trial.

The [actuator comparison](../reviews/sailing_loop/actuator_energy.md) supports testing quieter control during ordinary sailing. On 480 reserved routes, the drives averaged 0.9945 W instead of 2.1472 W. The boat finished 77 of 80 upwind legs and retained every previously sampled location. On 240 separate traffic cases it averaged 0.9996 W. Only 39 of 48 upwind intercepts finished and three lost locations. Less than 4 mW separates the pooled average from 1 W. A jam could also go undetected under small corrections. I would instrument both drives for position, current and temperature, measure the return from an evasive turn and keep this controller experimental.

The [NR-01-W105 trial](simulation-studies.md#how-does-a-wing-trial-change-the-budget) ties one experimental installation to a model check of simulated outcomes. With V1 navigation and the independently timed heave estimate, the small controller comparison passed ordinary routes at 0.9946 W. Traffic demand rose to 1.0741 W and three of four jams ended without a retrieval request. Even the ordinary runs exceeded the [budget allowance](energy.md#what-does-a-turn-cost). I would keep the allowance provisional and [measure drive response under load](validation-plan.md#start-with-measurements-that-change-a-decision) before using these results to size a battery.

In a separate 784-pair trial, the [primary inertial estimator](simulation-studies.md#how-well-can-the-controller-estimate-heave) completed 80 of 80 ordinary upwind legs and 41 of 48 upwind intercepts. Across 480 ordinary routes it roughly halved horizontal position error, but eight rough-water runs lost previously sampled locations. The drives averaged 1.013 W. Heave error reached 4.1 cm root mean square in rough water, and only five of 16 isolated jams prompted a retrieval request. I would compare mounted sensors with an independent motion reference, then test sampling and drive protection through rough turns. The drive studies above apply to their recorded controller versions.

The [combined motion and traffic trial](simulation-studies.md#what-can-the-boat-infer-while-turning) improved rough-water heave and cleared drifting debris that the reference struck. It also raised ordinary drive demand from 1.05 to 1.50 W. Current estimates were available in only 22.5% of control cycles. [Changing one estimate at a time](simulation-studies.md#why-did-the-drives-use-more-power) traced almost all the extra power across ordinary and traffic cases to repeated waits for quiet water. I would monitor the new heave estimate independently and retain the original input to trim.

With that separation and a confidence check on traffic reports, 224 fresh navigation runs averaged 1.007 W at the drives. Upwind finishes reached 36 of 40 overall, but only 12 of 16 against traffic. One previously sampled location was lost. In a [separate traffic test](simulation-studies.md#when-should-a-traffic-report-sustain-a-diversion), the same confidence check shortened diversions for false alarms. Two early collisions and complete failure under silent blindness remain. The result leaves the combined energy, sampling and intercept targets open. I need synchronized traffic observations, an independent sensor health check and a check of the motion trigger on both tacks before changing the default controller.

For [solar collection](../reviews/sailing_loop/solar_opportunities.md), I would first check two 500 × 75 mm strips against the fittings and measure their output under the moving wing. Their estimated yield covers only a small fraction of continuous demand.

I would start [loaded drive tests](simulation-studies.md#how-fast-must-the-wing-turn) at **1.45 rad/s at the wing shaft** and include 0.60 rad/s as a slower option. Both cleared 90% ordinary upwind completion in the rate study. With its fixed avoidance turn, only 1.45 preserved every location sampled by the reference on both matched navigation sets. The predictive variant lost a previously sampled cell on 15 of 1,152 ordinary runs, mostly in rough water after false alerts. The [power estimates](energy.md#what-does-a-turn-cost) need simultaneous shaft speed, torque, current and shaded panel measurements.

I would test the [midchord crescent](simulation-studies.md#can-the-crescent-exchange-leading-edges) with a measured drive and a sealed mock-up. With the shaft indexed across the boat, the controller exchanged ends on all 183 confirmed wind-side changes in the navigation runs. It covered every sampling cell on 133 of 144 runs, compared with 108 on the same wing with the shaft indexed along the hull. At the slower sizing rate that figure fell to 98. The drive needs a measured torque and speed curve.

None of the 33 shortlisted installations passed the [sealed recovery check](structures-and-recovery.md#follow-buoyancy-and-mass-through-a-capsize). At 150° of heel to either side, torque tended to roll the boat upright while a small disturbance in pitch grew. The leading numerical trial also had less than 2% deflection margin with the adverse material properties. I would check a wet wing under load and observe both rotations in a tank before committing to hardware.

The [paired rig study](simulation-studies.md#where-should-the-wing-turn) supports testing an adjustable mast near midships and 18 cm forward on the sail-only research boat. The forward trial covered every sampling cell in 246 of 288 navigation runs, compared with 189 for the inherited geometry. Midships finished more often with less steering. I would measure both-tack wing moment, yaw after release and steering demand before fixing a mast station. The [virtual comparison](../reviews/sailing_loop/rig.md) still uses assumed foil loads, inertia and waterplane trim. NR-01 remains the reference. The earlier controller and browser figures below use the point load at the mast.

The [wave-coupled monitoring comparison](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) now resolves apparent wind under combined propulsion, provisional heave/pitch/roll response and geometric propeller immersion. It supports conditional wind assistance, not a general large-wave advantage. In 0.8 m, 5 s upriver waves, 0.8 m/s current and 8 m/s west wind, motor-sailing achieves 0.8 m/s ground progress at 49.2 W motor power; electric achieves 0.695 m/s at its 135 W limit. The weak-wind benefit reverses under plausible declared sail-force/rig-drag brackets. Neither concept gains an exclusive observation-eligibility region in the nominal grid, and the 0.8 m, 3 s cases exceed model guards. My next useful investigation is measured simultaneous thrust/power, motion and mast wind on identified test articles, followed by intake-quality and dock-cycle trials. Dock-supported electric remains the comparison reference; no physical propulsion choice is accepted.

The long-term [ecological sampling study](ecological-sampling.md) traces seven HAB gaps and three methane gaps to evidence, distinct measurement products and proposed responses. The [methane comparison](../models/analyses/methane-monitoring.sysml) adds Ballenger and Harrison's local reservoir study and two instrument-method papers. My leading mobile concept is repeated dissolved-gas mapping around fixed reference observations; fixed flux instruments may contribute more if event timing is the central question. Floating chambers provide a reference method, while autonomous chamber handling remains speculative. Concentration, diffusive flux and bubble flux have separate validation needs. These are qualitative research judgments, not selected hardware, executed virtual science experiments or accepted physical evidence. The next useful investigation is researcher agreement on a product, an archive/local-holdings audit and a paired pilot against fixed-only and conventional collection at full campaign cost. The earlier USGS HAB pairing finding and unresolved station metadata remain scoped to their original release.

The [dock-supported study](simulation-studies.md#dock-supported-electric-and-motor-sailing) compares shorter electric and motor-sailing sorties from a sheltered shore-powered dock. Both navigate all 56/112 baseline transects over 14/28 days. Wind assistance reduces modeled motor energy by about 75%/55%, but capture failures can terminate the station mission and a shore-power outage creates missed surveys. The imposed upriver-wave case does not establish a special motor-sailing advantage in swell; simultaneous thrust occurs only briefly in these histories. The [40-case campaign and eight refinements](../reviews/dock_monitoring/README.md) retain native consistency records, with no physical acceptance. Halving the step preserves compared circuit/capture counts and changes motor energy by less than 0.43%; the fault and 28-day cases were not refined. Force coefficients, rig drag, shelter, capture limits and chemical data validity remain unmeasured. The next useful evidence is low-wind combined-thrust and capture testing in both directions, followed by a researcher-defined pilot against a fixed-only reference, including infrastructure and servicing cost.

The undocked [persistent river study](simulation-studies.md#persistent-river-monitoring) executes station-area and repeat-transect opportunities for sail-only, hybrid, solar-electric and moored concepts over weeks. In its 14-day synthetic baseline, sailing and hybrid concepts complete the scheduled transects while the common solar-electric resource allowance reaches reserve early. All four station concepts fail to retain coverage through the imposed three-day calm/cloud/current stress. These are conceptual coverage calculations, not ecological measurements or IC-01/NR-01 feasibility evidence. My next useful investigation is a paired fixed-reference/mobile pilot with measured propulsion and payload power, local multiweek histories and independent measurement QA. The proposed complementary Gorge track should measure accepted coverage, longest gaps and servicing cost; passage completion remains a separate qualification.

The monitoring baseline's smaller-time-step check preserves station coverage and circuit counts, but changes hybrid transect motor energy by 26.5%. Its detailed operating metrics are not converged. Controller switching and finite maneuver dynamics need attention before using these results to size equipment. The [retained review](../reviews/persistent_monitoring/README.md) separates this numerical limitation from missing field and scientific validation.

Blue Dog has a defined Gorge mission, executable engineering analyses and several design candidates. I use IC-01 as the integration reference for a first physical boat and NR-01 to examine what changes when the team supplies recovery. Neither is a qualified installation. The immediate design questions are whether the equipment fits with acceptable mass distribution, whether the observation pipeline works at its power allocation, and whether each recovery plan can work in the admitted conditions.

The [simulation-system contract](mission-simulation.md#firmware-and-full-mission-validation) defines production-firmware execution, scene generation and complete Monte Carlo missions, including post-abort response. Requirements and qualification objectives are defined; the existing numerical mission studies do not implement or qualify this complete capability. The next integration demonstration is a production firmware build consuming rendered observations and commanding a synchronized plant. Sensor/dynamics calibration, traffic/weather distributions, recovery behavior, statistical precision and campaign throughput remain unresolved evidence and implementation work.

The [NR-01 loop](simulation-studies.md#can-sailing-control-preserve-sampling-coverage) runs shared Rust vessel control against a six-degree-of-freedom plant. The [trial](../reviews/sailing_loop/README.md) includes a linked STM32U575ZI bench image. The exact device and operating system are open. The [browser study](../reviews/sailing_loop/browser.md) compares the same controller, delayed observations and JONSWAP water field in local WebAssembly and native batches. In twelve nominal rough-water runs with crossing swell, ten finish but only four cover all sampling cells. I would measure low-speed rudder authority, rig turning moments and intake motion on both tacks before treating those outcomes as evidence about a real boat. The C++ sensor renderer, visual perception, full mission integration, hardware timing, physical retrieval and scientific acceptance remain open.

Navigation includes [heave estimation](../models/vehicle/architecture/logical.sysml), allocated to the primary control MCU and IC-01's independent recovery MCU. The contract separates heave validity from horizontal navigation. The [virtual comparison](simulation-studies.md#what-can-the-boat-infer-while-turning) uses vertical motion at the centre of gravity about a local mean. The installed reference point, accuracy, bandwidth, latency and reconvergence limits still need allocation. I would record simultaneous heave, roll, pitch and current with an independent reference, then replay the installed sensors through the same Rust code during startup, turns, outages and reacquisition.

The [control deployment](../models/vehicle/architecture/control-deployment.sysml) puts mission/actuator authority on the MCU and limits the C6490 to perception. NR-01 has explicit control/perception electronics; IC-01 retains independent recovery control and perception. The no-perception ocean concept is retained as an inactive architectural study. It supplies no observation exemption or energy credit to river sampling. Exact MCU/RTOS, resource fit, independent watchdog circuitry and wake/receive timing remain open. Existing housekeeping mass and power allowances are retained provisionally; no sleep savings or measured execution are claimed. The next useful demonstration runs MCU navigation/control while the companion and modem fail, restart or miss deadlines.

The [planning hierarchy](architecture.md#planning-reaches-and-executing-maneuvers) separates reach planning, maneuver timing and feedback. I retain the conventional line follower as a comparison baseline. The bounded two-leg search improves some upwind runs and fails to finish all six nominal held-out jibes. [Control algorithm choices](../models/vehicle/decisions/planning.sysml) remain open pending maneuver measurements and combined memory and timing tests with full inertial navigation. No wave-timing benefit or calibrated probability is established.

The [mission goal](../models/missions/goals.sysml) is affordable environmental sampling for measurements that cannot be conducted remotely, to help understand Columbia River system ecology, especially harmful algal blooms. The Gorge Challenge supports technology development toward that purpose. The [candidate sampling scenario](../models/archive/gorge/mission.sysml) is descriptive; no sampling payload, logical sampling responsibility, physical allocation or scientific acceptance criterion has been selected for IC-01 or NR-01. Current virtual studies and planned vessel trials do not establish ecological measurement quality or affordability. The next useful investigation is to choose one HAB or methane measurement use case with prospective data users: identify the contact measurement needed, compare mobile and fixed methods at full operating cost, and define independent references and quality criteria. [U06](../models/vehicle/decisions/design.sysml) tracks those unresolved choices.

## Current assessment

The challenge is an unassisted sailing round trip from Bingen around buoy 16 near Stevenson and back. Every team must provide a recovery means. An onboard recovery system is optional when a separate team plan is provided; autonomous recovery is not required. Safety abort, capsize retrieval, flotation, retention, signaling and protected onboard energy apply to both recovery approaches. Intervention during the scored passage ends qualification.

The [operating-plan allocations](../models/configurations/operations.sysml) exclude planned restricted-visibility operation while retaining night sailing. [Challenge operating assurance](../models/archive/gorge/gorge-challenge.sysml) covers measurable limits, timely withdrawal, achieved response through retrieval, personnel readiness, command integrity, configuration evidence and external coordination. Native policy composes visibility/recovery readiness with persistent abort and the selected recovery response. It does not implement a camera visibility estimator, weather client, secure gateway or physical retrieval. Current candidate admission remains unsupported: visibility and forecast-validity limits, withdrawal/retrieval bounds, qualified personnel, security demonstrations and authority dispositions are unresolved.

The next useful operational investigation is a configuration-specific visibility and retrieval trial: establish detection uncertainty and withdrawal lead time, then measure safe recovery across representative course locations, including darkness and loss of vessel contact. NR-01 needs drift/interception evidence; IC-01 needs evidence that the independent recovery path remains usable under the triggering fault. The [verification objectives](../models/archive/gorge/challenge.sysml) remain inconclusive pending accepted observations.

| Configuration | Recovery and energy choice | Current evidence |
| --- | --- | --- |
| **IC-01** | Independent onboard shore recovery; no solar; 2,004.48 Wh main and 250.56 Wh recovery packs | **25.61 kg** conditional whole-vessel estimate; fixed-equipment budgets and declared 55-hour energy cases pass |
| **NR-01** | Team members retrieve the boat with a kayak; no onboard recovery system or solar; the same main pack | **20.62 kg** conditional estimate; no recovery-only mass, storage or standby load; primary safety-hold reserve retained |
| **IC-03** | IC-01 equipment and recovery with 0.20 m² solar and its installation support | **26.21 kg** conditional estimate; separate illuminated and zero-harvest energy cases, with no battery-reduction claim |
| **IC-02** | A geometry comparison with a nominal 0.2 m keel span and onboard recovery allocation | Passes its native appendage screen; retains a separate 1,300 Wh battery configuration and has no transferred mission or physical qualification |

The [configuration sources](../models/configurations/management.sysml) distinguish these designs from archived studies and synthetic examples. Their names identify maintained configurations, not immutable experimental specimens. Results need the source fingerprint as well as the name.

The [shared equipment](energy.md#shared-equipment-and-its-demand) uses an MCU vessel controller plus one C6490 perception companion, four active camera sectors in opposite-orientation banks, navigation, AIS, cellular telemetry, signals, retained records and protected distribution. Sailing electronics are estimated at **13.21 W in suitable daylight / 16.55 W with sailing lamps on**. The main pack weighs **10.16 kg** including support. IC-01's independent recovery adds **4.990 kg**, including its battery. Manufacturer specifications and project assembly estimates have separate entries in the [source register](../evidence/sensing/2026-11-29-installation/sources.json).

Fixed-equipment accounting is complete at the engineering-estimate level. It does not demonstrate physical placement, center of gravity, wiring, thermal behavior or installed performance. The custom carrier and camera drivers need development; complete-pipeline power, signal performance and recovery thrust need measurement. Rig and sailing-actuator selections remain open. I have no current coupled sailing result establishing feasibility at these equipment masses.

The [NR-01 team plan](../models/missions/team-recovery.sysml) assigns retrieval to team members with a kayak. Personnel, kayak capacity, access points, communications-loss localization, weather/night limits and response time need evidence. Its two-hour primary safety hold is a provisional energy allocation, not a demonstrated kayak arrival time. IC-01 instead needs evidence for independent startup, observation, steering, usable backup capacity and upright/inverted thrust.

IC-01 also has a strict [appendage-screen](../models/analyses/appendages.sysml) failure: its recorded keel aspect-ratio margin is approximately −2.2 × 10⁻¹². Numerical search tolerance does not turn that into a passed requirement. IC-02 uses the nominal boundary dimension but supplies no manufacturing margin or physical clearance evidence.

| OOSEM area | Available basis | Evidence still needed |
| --- | --- | --- |
| Mission and requirements | Independent challenge rules, course proposal, configuration-specific recovery allocations and planned verification objectives | Accepted course/access conditions and configuration-specific operating criteria |
| Logical architecture | Responsibilities, exchanges and descriptive scenarios; native supervisory permissions, abort and qualification persistence | Estimators, timing, message validity, scheduling and achieved control behavior |
| Physical architecture | Selected IC-01/NR-01 equipment estimates and IC-01 controller/supply allocations | Packaging, detailed interfaces, fault isolation, thermal behavior and installed center of gravity |
| Trades and analysis | Native calculations, numerical search, bounded mission studies and three rig concepts | Comparable evidence for the current candidates, measured aerodynamic/hydrodynamic and structural inputs |
| Verification and validation | Defined methods, subjects and objectives; executable model and tooling checks | Identified test articles, procedures, instruments and accepted physical results |

The [simulator trade](reference/simulator-technology.md) retains one Rust core and the C++ renderer boundary. Shared wave/geographic contracts, sensor-truth outputs and staged qualification objectives are modeled, but no renderer has demonstrated the required fidelity. All current benefit intervals span the full score scale; hard-gate evidence is missing. The next useful experiment is a configured field/heading/camera slice with independent numerical checks and held-out real imagery. Foiling-app source retrieval remains incomplete, so its reported JONSWAP implementation is unverified.

## Integrated simulation evidence

The [study guide](simulation-studies.md) identifies the configuration behind each result. The archived 15 October IC-01 integration uses a 1,300 Wh main pack and supplied observation/recovery capabilities. Its local course, encounter and casualty results support those assumptions, not the current selected installation or full Gorge qualification. The 1,450 Wh PV-equipped sizing replay is another distinct record. A completed calculation is not evidence that their margins survive a different mass, power budget or recovery allocation.

Current native analyses establish equipment accounting, the declared energy profiles, and the NR-01/IC-01 split in abort response. NR-01 enters a nonqualifying team-retrieval wait; IC-01 requests onboard recovery. Restored observations do not clear the abort. The continuous recovery simulator models onboard motion and drift; it does not predict kayak localization or interception.

The [encounter studies](encounter-feasibility.md) distinguish received observations from independent simulated truth and keep missed targets, incomplete trajectories and unsupported maneuvers visible. Navigation-rule assessments use declared vessel and context facts. The bounded replay does not establish installed detection accuracy, full navigation compliance, safe impaired-sensing recovery or a calibrated mission-success probability.

The [failure analysis](reliability.md#how-avoidance-can-fail) identifies common causes across power, sensing and control. Its mitigation actions remain open. Modeled redundancy and successful fault-tree execution do not demonstrate physical independence or measured failure rates.

## How the tooling supports the assessment

SysML owns requirements, configurations, engineering equations, executable policy and analysis objectives. OpenSysML resolves the model, executes native analyses/actions and supplies semantic queries. Python handles numerical geometry, quadrature, SciPy search and external-tool integration. Repeated numerical evaluations use compiled exports of selected SysML calculations; ordinary model operations use the native API. [The modeling method](methods/modeling.md) and [runtime reference](reference/model-runtime.md) explain these boundaries.

Search checks the selected fixed-equipment accounting and parameter bindings before optimization. Conditional allocation studies are reported separately from installation-screened results. Numerical screens, model consistency and physical qualification are distinct conclusions. OpenVSP/VSPAERO supplies external aerodynamic evidence; parts of its study definition remain in Python, so the aerodynamic evidence loop is not entirely model-driven.

<a id="review-gates-scaled-to-one-project"></a>
## Choosing the next work

1. **Package the current candidates:** establish equipment locations, complete swept envelope, wiring/access and mass distribution, then reassess resistance-domain applicability and sailing performance.
2. **Measure observation and power together:** validate the four-stream C6490 pipeline, target detection/ranging, delivered-track age, thermal state and whole-installation demand.
3. **Demonstrate the selected recovery means:** establish the kayak team's retrieval envelope for NR-01, and independent startup, thrust, steering and approach performance for IC-01.
4. **Resolve rig and structure:** compare the rig alternatives on the same mission cases, measure material/joint/actuator behavior, and use the supported inputs in bounded replay and physical trials.

## Let risk select the next investigation

The [risk inventory](../models/analyses/development-risks.sysml) connects each concern to requirements, analyses and decisions. It complements the design failure modes and effects analysis (DFMEA), which examines how components and functions can fail. Traffic sensing and casualty recovery lead because they can determine the architecture; structural, wing, energy and model-coverage uncertainty also remain open.

### Technical risk cube

The explorer links each risk to its evidence and next investigation. The [native risk inventory](../models/analyses/development-risks.sysml) is also available as a reference.

```risk-explorer
{"src":"https://davidingraham.github.io/sv-blue-dog/assets/risk/risks.json"}
```

All six current entries are **technical risks**, including uncertainty in model credibility. Safety consequences inform their technical severity; they do not make these entries a separate operational-safety assessment. Cost, schedule and operational risks belong in separate inventories and cubes, with criteria appropriate to each kind. No assessments of those kinds are recorded yet.

**Risk ratings: 15 October 2026.** The cube supports concept selection and integrated-test planning. Its vertical axis expresses the prospect that an identified limitation forces redesign or a narrower operating envelope. Its horizontal axis expresses the credible consequence if the issue remains unresolved. These are qualitative engineering judgments, separate from measured probabilities of an accident during a voyage.

<details>
<summary>Rating definitions and evidence needed to resolve a risk</summary>

Likelihood classes are **Remote** (strong evidence against a material change), **Unlikely** (supported margins with limited outstanding concerns), **Possible** (a plausible challenge with insufficient evidence either way), **Likely** (specific evidence points toward a material change or restriction), and **Demonstrated** (a current limitation already restricts the conclusion). Missing evidence alone does not automatically make a risk likely.

Consequences are **Negligible** (no meaningful effect on the decision), **Minor** (local adjustment), **Moderate** (subsystem redesign or bounded loss of capability), **Major** (concept-level rework, mission noncompletion or an unsupported operating envelope), and **Critical** (credible loss of safety, flotation or recovery functions, including exposure of other river users). These classes have no numerical probability meaning and are not multiplied into a risk score. Green, yellow and red cells show low, moderate and high qualitative risk bands, increasing toward the upper-right corner. The color is an assessment aid, not a residual-risk acceptance decision.

I use these provisional judgments to choose investigations. All six risks remain open. Confidence describes the support for the development judgment, not confidence that a physical failure will occur: low for largely unmeasured assumptions, medium for specific but indirect analytical evidence, and high where the limitation is directly demonstrated.

Traffic sensing and casualty recovery lead the safety investigations. IC-01 has nominal energy headroom, but simultaneous sensing performance, installed demand and power isolation still warrant early measured-load work. Structural and wing evidence constrain the design alternatives; scenario coverage constrains every mission conclusion. The bounded simulations do not resolve these physical evidence gaps.

### Risk reduction and closure

I have no measured probabilities for these risks. An unknown probability is not a low probability, and successful software checks alone do not justify reducing a physical risk rating. I need evidence that addresses the failure mechanism and operating conditions before deciding whether the remaining risk is acceptable.

For each investigation, I will identify the configuration, predicted observable, uncertainty and decision it could change. I will use the result to reassess the risk and choose the next action. A risk remains open until evidence supports an explicit disposition; that may require a narrower operating envelope or a different architecture. I will add risks when analysis or experiments reveal omissions. The inventory complements the failure analysis; it does not authorize field trials.


</details>

<a id="engineering-record"></a>
## Reading the evidence

For each result I need the engineering question, configuration, conditions, observable, uncertainty and decision it could change. The [study guide](simulation-studies.md) supplies those boundaries for the available simulations.

| Evidence | What it establishes |
| --- | --- |
| Model and software checks | Consistency and implemented behavior for supplied inputs |
| Sizing and mission simulations | Conditional predictions within the stated model domain |
| Physical verification | Whether an identified tested installation meets its criterion |
| Model validation | Agreement with independent measurements and the limits of useful prediction |

A component result transfers to a candidate only when its installation and conditions support that inference. Missing, failed and inconclusive evidence remains visible.

<details>
<summary>Method references by engineering layer</summary>

<a id="mission-definition"></a>
### Mission and requirements

[Story](restarting-sv-blue-dog.md), [operating conditions](operating-constraints.md), [architecture](architecture.md) and [requirements](requirements.md).

<a id="virtual-design"></a>
### Architectures and analysis

[Candidate results](results.md), [sizing method](sizing.md), [rig comparison](sail-trade.md), [energy](energy.md), [recovery propulsion](recovery-propulsion.md) and [reliability](reliability.md).

<a id="detailed-design"></a>
### Physical realization

[Structure and recovery](structures-and-recovery.md) connects the candidate to construction, interfaces and measurements needed for the first build.

<a id="physical-validation"></a>
### Verification and validation

[The evidence plan](validation-plan.md) connects component and integrated experiments to their questions and operating conditions.

<a id="model-credibility"></a>
### Model credibility

[Modeling methods](methods/modeling.md) explain how requirements, assumptions, calculations and evidence stay connected. Dedicated stakeholder views and detailed physical interface definitions remain unfinished; drawing them does not substitute for the missing engineering evidence.

</details>

</details>
