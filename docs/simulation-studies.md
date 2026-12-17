# Simulation studies and their limits

**OOSEM:** Analysis and evidence · [Current assessment](current-assessment.md) · [Simulation methods](mission-simulation.md)

The [HAB and methane research study](ecological-sampling.md) uses literature and a bounded HAB dataset snapshot to identify sampling needs. Its methane extension compares mobile dissolved-gas maps, floating chambers and fixed stations, with no methane dataset reanalysis or numerical ranking. It is a qualitative scientific-system analysis, not an ecological simulation or evidence of a vessel payload's performance.

## SC-01 campaign screen

The [active comparison](energy.md) asks whether either trial configuration can serve 56 planned windows in 14 days without replenishment. Both reach reserve in under five days. The calculation uses a constant daily allowance. It provides no prediction of arrival times, accepted observations or docking success.

The [wet-lab model](../models/science/wet-labs.sysml) compares one installed load with the example allowance. It also checks whether a reported installation can supply a record for a given window. These are decisions on supplied inputs. No lab has demonstrated a full day of energy use or a completed [workshop exchange](validation-plan.md#can-two-labs-share-the-same-boat).

The [persistent reach](#persistent-river-monitoring), [dock cycles](#dock-supported-electric-and-motor-sailing) and [wave studies](#waves-apparent-wind-and-the-assistance-envelope) use their own synthetic trial inputs. The sailing experiments below isolate mechanisms. Their camera, battery and control assumptions do not describe the installed SC-01 boat.

## Can the boat get to the reach and back?

I might have a good launch point several kilometres from the transect. A quick trip downstream could leave the boat unable to get home. I want to know whether to sail from there, pay for motor assistance, or move the launch closer.

The [self-deployment study](../models/science/passage.sysml) uses a **synthetic 5 km leg** each way. It assumes 0.7 m/s through the water along the route under sail, or 1.0 m/s with assistance. The nominal downstream current is 0.4 m/s. The first appointment is six hours after launch. The budget includes both transit legs and a full day at the reach, with no charge credit. It keeps the [return reserve](energy.md) separate.

```sysml-report BlueDogSciencePassage::Comparison
```

The value −1 marks unavailable travel time or energy on a blocked route. A negative energy margin on a traversable route means the trip would eat into the reserve. The final column requires both headway and energy for the complete trip. It does not award a sample.

Under nominal conditions assistance saves 2.31 hours outbound but costs about 126 Wh more across both passages. Both cases reach the first slot. At 0.55 m/s current an upstream sail takes 9.26 hours, missing that slot even though the trip fits the energy budget. At 0.8 m/s the assisted case runs short by about 126 Wh. At 0.7 m/s a downstream sail reaches the site in under an hour but cannot get back under the same conditions.

I would test a closer launch before upsizing the motor or battery. [Measure both directions](validation-plan.md#can-the-boat-deploy-itself) with the actual payload. The calculation omits wind shifts, adverse return conditions, obstacles, waiting, handling, docking and model uncertainty. The speeds are sensitivity inputs. No Columbia River route has been cleared.

## What does the hull change?

The [H1 parent](structures-and-recovery.md) uses the C1 chassis in a sail-only study with the [SC-01 loading assumptions](sizing.md). I screened 27 combinations of 355, 380 and 405 mm beam, 320, 360 and 400 mm keel span and 32°, 36° and 40° sweep from vertical. Eighteen had enough estimated ballast space, room for the trial lab, a reachable equipment centroid and positive initial stability. The other nine ran out of ballast space.

The parent needs the non-lab equipment centred 48 mm forward of mid-length. Its estimated transverse metacentric height, a measure of how strongly small heels restore, is 47 mm. This says little about recovery after inversion. Doubling shell resolution changed mass by less than a gram. The SolidCraft loft and the numerical sections agree within 0.01% on enclosed volume to the deck. Neither comparison validates the assumed material weights.

I also [cut the exported CAD numerically](../reviews/science_hull/check.py) at different heel angles and solved for immersion at constant mass and fixed fore-and-aft trim. At 49° the parent’s righting arm, the horizontal lever between buoyancy and weight, is 37.4 mm. The simulator’s reduced geometry gives 36.8 mm. Across both hulls the largest difference was under 1 mm at the 11 comparable angles. At 90° the vertical columns are horizontal and this comparison is undefined. This checks the geometry approximation. The separate [flooded study](#will-it-come-back-upright) allows the boat to pitch.

I ran the [full controller loop](mission-simulation.md#how-does-the-hull-enter-each-tick) with a 10 ms plant step and seed 6521. The lighter alternative uses 355 mm beam, 320 mm span and 40° sweep. Both reached the finish in each synthetic case.

| Course | H1 time | Lighter hull time | H1 peak tilt | Lighter hull peak tilt |
| --- | ---: | ---: | ---: | ---: |
| Straight | 55.0 s | 54.2 s | 14.3° | 14.9° |
| Rough water | 64.5 s | 63.6 s | 35.6° | 34.9° |
| Upwind | 151.5 s | 151.1 s | 43.4° | 44.8° |

With a 5 ms step the parent’s reported times stayed the same and peak tilt changed by less than 0.18°. Both hulls tacked five times upwind. The lighter option saves 183 g and draws 34 mm less. I would keep both in the comparison until I have measured drag, ballast fit and righting curves. One weather seed and borrowed force coefficients cannot settle the choice. The [regeneration instructions](../cad/hull/H1/README.md) identify the inputs and outputs.

## Will it come back upright?

For the [H1 hull with the C1 keel closure](structures-and-recovery.md#what-stays-bonded), I let the boat settle vertically and pitch at each heel angle. In the damaged case I removed all buoyancy from the main bay, including its contents, above the sealed lower keel. The steering space and both ends remain dry. I assumed free communication with still fresh water and no pump.

| Trial load | Bow deck clearance | Stern deck clearance | Righting arm at 90° |
| --- | ---: | ---: | ---: |
| Intact, no air credit for wing | 150 mm | 150 mm | 161 mm |
| Main bay flooded, no air credit | 30 mm | 43 mm | 56 mm |
| Main bay flooded, 1 kg water carried at rig centre | 16 mm | 38 mm | 24 mm |

Clearances are measured upright at the deck ends. They do not locate the lowest opening. The three protected compartments and lower keel together give about 4.53 L beyond the 19.99 L needed for flotation. If the keel seal also fails, the remaining volumes fall about 2.24 L short. Losing steering isolation instead leaves a deficit of about 3.38 L. These are conservative volume checks without credit for solid contents in failed spaces.

![Righting arms through a roll. A sealed wing increases the arm near 90 degrees but leaves large angles without stable pitch.](figures/c1-righting.png)

Without wing buoyancy the restoring arm stayed positive at sampled angles between upright and inverted. The flooded hull switched between bow-down and bow-up solutions near 160° of heel. Those separate equilibria cannot be joined into a predicted motion. A second calculation allowed both rotations to vary together. **Only the near-upright attitudes were stable among the equilibria found.**

A sealed elliptical wing of the trial area and span can displace about 12.6 L. With that shape locked fore and aft, I found no stable pitch solution at the sampled heel angles from 124° through inversion. This can drive a large pitch motion even while the roll moment points towards upright. The [numerical review](../reviews/science_hull/C1.md) covers mesh sensitivity, loaded centres and the finite search. I need measured wing displacement at several shaft angles and [supported inversion trials](validation-plan.md#what-happens-if-the-main-bay-floods) before relying on self-righting.

## Waves, apparent wind and the assistance envelope

The [wave-coupled monitoring configuration](../models/configurations/wave-monitoring.sysml) asks where motor-sailing changes useful river-monitoring performance relative to the same dock-supported electric boat. Apparent wind is the airflow seen by the moving sail; the model recalculates it as propulsion changes speed. It samples heave (vertical motion), pitch (bow-up/down rotation) and roll (side-to-side rotation) over a representative regular-wave cycle. Motion changes the velocity and orientation at the sail, hull clearance and propeller immersion. Mean sail and effective motor thrust balance hull resistance, rig penalty, lateral-force drag and added wave resistance. The [method](mission-simulation.md#dock-supported-sorties) explains the force, motion and docking boundaries.

The paired map separates upriver travel, downriver return and station holding. It varies local wave height and period, wind speed/direction and current. A second comparison changes response periods, damping, sail-force scale and rig drag, while a motion-off control isolates the effect of the assumed response. These are sensitivity cases, not calibrated uncertainty distributions or seasonal river statistics. The same cycle engine evaluates 14 days of return, capture and shore charging; no battery or position reset is introduced.

The common craft remains the conceptual 1.2 m monitoring configuration. Linear response is an explicit hypothesis family, not a transfer of the separate 1.4 m boat's hydrodynamic coefficients. The significant wave height, Hs, is represented by a regular wave of the same height; no spectrum or extreme-crest claim follows. Wave steepness, motion angle, contact and force-balance guards bound interpretation. Separate provisional tilt and vertical-acceleration limits at the hull reference point bound observation opportunity. The sail can be furled when its heel allowance would invalidate an otherwise eligible observation. Actual instrument mounting, intake behavior and chemical quality remain unmodeled.

The operating map supports wind assistance under favorable conditions, but does not establish a special advantage caused by large waves. In 0.8 m regular waves with a 5 s period, propagating upriver against 0.8 m/s current, the following paired cases illustrate the distinction. Wind direction in this table is upriver, from the west. Power is motor bus power only; the common payload and control loads still apply.

| Task and wind | Electric progress, m/s | Motor-sailing progress, m/s | Electric motor power, W | Motor-sailing motor power, W |
| --- | ---: | ---: | ---: | ---: |
| Upriver, no wind | 0.695 | 0.594 | 135.0 | 135.0 |
| Upriver, 4 m/s wind | 0.695 | 0.708 | 135.0 | 135.0 |
| Upriver, 8 m/s wind | 0.695 | 0.800 | 135.0 | 49.2 |
| Station holding, 4 m/s wind | 0 | 0 | 21.1 | 3.2 |
| Station holding, 8 m/s wind | 0 | 0 | 21.1 | 0 |

These cases meet the model's provisional observation limits. At 8 m/s upriver wind, the assisted survey uses about 36.2 N of net sail thrust and 22.9 N of effective motor thrust simultaneously. Its large benefit depends on the hypothetical broadside sail-force law. An 8 m/s southwest wind produces a smaller upriver improvement, from 0.695 to 0.715 m/s at the same 135 W motor limit. With no wind the rig penalty reduces progress; dock-supported electric is preferable on this operating measure.

![Paired motor power and achieved progress for upriver and downriver travel in 0.8 m, 5 s waves, with three wind strengths and two currents.](figures/wave-monitoring-comparison.svg)

At the lower 0.4 m/s current, both concepts achieve the 0.8 m/s upriver target in 4 m/s west wind. Motor-sailing uses 59.8 W versus 69.9 W in the 0.8 m waves. The corresponding flat-water values are 59.2 W and 69.1 W: nearly the same relative saving. This is evidence for wind assistance surviving the assumed long-wave response, not for waves creating the benefit. Downriver travel and dock approaches must still be included in the campaign comparison.

Shorter waves change the conclusion's scope. All nominal 0.8 m, 3 s operating cases fall outside the declared model guards at both tested currents. Their diagnostic forces and speeds do not establish performance. A long, relatively gentle wave and a short, steep river wave of the same height are different test conditions.

The sensitivity cases show why the weak-wind result is not a selection basis. At 4 m/s west wind and 0.8 m/s current, reducing sail-force scale to 70% changes assisted upriver progress to 0.676 m/s, below electric's 0.695 m/s. Increasing the rig resistance multiplier from 1.15 to 1.35 reduces it to 0.599 m/s. At 8 m/s wind the tested individual changes retain the 0.8 m/s target, with motor demand spanning approximately 18.8–88.1 W. These are one-factor brackets, not joint uncertainty bounds. Turning motion off leaves the hull fixed while waves pass it and can violate contact limits; that diagnostic control is not an admissible alternative boat.

Across the 420 nominal paired operating conditions, both concepts satisfy the model guards in 210 and the additional observation limits in 168. Neither has an exclusive observation-eligibility region in this grid. Motor-sailing changes speed or energy within the eligible region; it has not demonstrated a wider sampling window. These grid counts are not probabilities of river conditions. Doubling wave-cycle samples from 24 to 48 in 96 focused runs preserves all domain and observation flags. The largest changes are 0.051 W in motor power and 0.00020 m/s in progress; relative motor-power changes stay below 0.34% where the original demand is at least 1 W.

The 14-day dock cycles use constant 0.8 m waves, 0.8 m/s current and zero solar input to isolate assistance and shore charging. All three 5 s wave/wind cases complete 56 navigated and provisionally observed transects with both concepts. The 30 s execution results are:

| Wind | Electric motor energy, kWh | Motor-sailing motor energy, kWh | Electric shore energy, kWh | Motor-sailing shore energy, kWh |
| --- | ---: | ---: | ---: | ---: |
| 4 m/s west | 3.625 | 3.550 | 7.206 | 7.104 |
| 8 m/s west | 3.625 | 1.482 | 7.206 | 4.246 |
| 8 m/s southwest | 3.625 | 3.435 | 7.206 | 6.947 |

At 8 m/s west wind, simultaneous sail and motor thrust occurs for about 24.7 hours of the transect deployment. Motor energy falls by 59% and shore energy by 41%, saving about 2.96 kWh over two weeks. The same number of surveys is delivered in the provisional screen. That energy saving alone does not establish that a rig pays for its mass, handling and maintenance. Faster transects spend less time collecting along the route; actual intake lag and spatial resolution still need validation.

For station sorties in the same aligned 8 m/s wind, eligible mobile opportunity increases from 91.5 to 92.9 hours out of 336, while the longest gap remains about 4.4 hours. This is not continuous station keeping; the fixed reference remains a separate scientific-system need. The four 3 s wave campaigns stop at the model-domain boundary before earning observation credit. They are incomplete physical predictions, not four demonstrated vessel failures.

Halving the dock-cycle step from 30 to 15 s in eight 8 m/s wind cases preserves circuit counts, observed-circuit counts, captures and termination. The largest relative changes are 0.88% in motor energy, 0.36% in shore energy and 0.64% in observation opportunity; the longest-gap change is 15 s. This supports numerical stability on the tested steps, not physical validation or general convergence. The weaker-wind and short-wave cycle cases were not timestep-refined.

The [retained review](../reviews/wave_monitoring/README.md) links the 840-run operating map, 96 phase refinements, 864 sensitivity runs, 16 dock campaigns and eight timestep repeats. All 1,824 native consistency assessments replay successfully against their saved model and inputs; physical acceptance remains false. The 48 focused physics, docking and monitoring tests pass. These are virtual and software checks, separate from the planned physical tests.

For the Gorge research track, I would retain dock-supported electric as the reference and let a rig earn credit through accepted measurements delivered, reduced shore energy or fewer missed surveys. Both directions, weak-wind periods and capture/charging cycles belong in the comparison. The next physical test should measure simultaneous thrust and power with synchronized mast wind and motion, then test instrument/intake quality and repeated docking. The [validation plan](validation-plan.md#validating-the-sampling-purpose) and [planned native verification](../models/vehicle/verification/wave-monitoring.sysml) keep those objectives separate from numerical consistency.

## Dock-supported electric and motor-sailing

The [dock configuration](../models/configurations/dock-monitoring.sysml) asks whether a shore-powered dock makes repeated electric sorties competitive with simultaneous motor-sailing. Both concepts use the same hypothetical storage, PV and payload allowances and survey schedule. The motor-sailing concept also carries an explicit provisional resistance penalty. These are controlled mechanism comparisons, not equal-mass or equal-cost installed designs.

The boat begins at a sheltered dock, surveys, returns with an energy allowance for capture retries, confirms attachment and recharges before release. A transect visits its start, end and start again; one sortie may launch per six-hour window. Station sorties have a two-hour maximum, so their coverage includes departure, return and dock gaps. They are not continuous fixed-station observations. A proposed fixed reference sensor receives no simulated coverage credit.

The [native force calculation](../models/analyses/dock-monitoring.sysml) combines longitudinal sail and motor thrust against quadratic hull resistance and the shared directional wave-resistance screen. It uses an unassisted polar as a sail-force surrogate, finite heading slew, bounded motor thrust and motor-only dock approach. The locally generated wave history has directional memory; an imposed three-day upriver-wave case and a no-wave comparison expose sensitivity. Shore-power outages and unavailable capture hardware are separate cases. There is no probability assigned to any imposed event.

The study records opportunities, longest gaps, navigated and provisionally observed circuits, motor and grid energy, captures, failures and dock time. A provisionally observed circuit requires the configured geometric, sensor-availability and wave conditions throughout its survey legs; it is still not accepted chemical data. Charging losses, storage limits and the protected reserve remain active across cycles. No return to the dock resets position or energy.

The paired baseline produces these conditional results:

| Horizon | Concept | Navigated circuits | Motor bus energy, kWh | Shore energy to boat charger, kWh |
| --- | --- | ---: | ---: | ---: |
| 14 days | Electric | 56 / 56 | 1.821 | 1.608 |
| 14 days | Motor-sailing | 56 / 56 | 0.463 | 0.679 |
| 28 days | Electric | 112 / 112 | 3.625 | 3.213 |
| 28 days | Motor-sailing | 112 / 112 | 1.632 | 1.858 |

Motor and shore energy have different accounting boundaries and must not be added. Shore energy includes the configured charger loss, but not a complete fixed-station or pier installation. Wind assistance reduces modeled motor demand by about 75% over the first 14 days and 55% over 28 days. Both architectures deliver the baseline navigation schedule. The undocked screen below has different current, controller and propulsion assumptions, so its results are not a controlled dock-only comparison.

Station sorties provide about 92.9 hours of mobile opportunity in 14 days and 185.7 hours in 28 days, with a longest gap near 4.38 hours. This illustrates why a long deployment is not continuous station observation. The fixed reference remains unmodeled. The three-day shore-power outage reduces completed transects to 53 versus 55 in 14 days, and 109 versus 111 in 28 days, for electric and motor-sailing respectively. The imposed capture fault terminates both station deployments after about 26.83 hours and three failed attempts; transect boats are already docked at fault onset and instead miss three later launches. These are outcomes of specified event timing, not failure-rate estimates.

The imposed upriver-wave case preserves all baseline circuit counts and changes energy only slightly in this mean-resistance screen. **It does not establish that motor-sailing excels in large upriver swell.** Simultaneous sail/motor thrust is exercised by the boundary tests and briefly in the trajectories, but most baseline savings come from wind supplying the whole thrust demand on favorable legs. Low-wind combined-thrust measurements and motion/contact evidence remain needed. The rig penalty can make powered operation more expensive when wind supplies no thrust.

The [40-run comparison](../evidence/runs/2026-12-11-dock-monitoring/provenance.json) and [eight-run timestep repeat](../evidence/runs/2026-12-11-dock-monitoring-refinement/provenance.json) retain native records, exact sources and sampled environments. Halving the step from 30 to 15 seconds preserves circuit/capture counts and termination in the 14-day baseline and upriver-wave cases. The largest changes are 0.43% in motor energy, 0.69% in shore energy and 0.54% in observation opportunity. These quantities are stable on the two tested steps, not proven convergent or physically validated. The 28-day and fault cases were not step-refined. All 48 native consistency objectives pass; physical acceptance remains false.

In this simpler screen, apparent wind under combined propulsion and wave-induced motions remain unresolved; the wave-coupled comparison above examines those mechanisms. Full lateral balance, surge acceleration, propeller ventilation, latch mechanics, water-level changes, solar shading and payload maintenance remain open in both comparisons. The docked boat uses a reduced idle-load allowance; payload warm-up and intake flushing after release are not simulated. The wave resistance, shelter factors, rig penalty and capture limits are uncalibrated. These studies can identify useful measurements and conditional coverage differences; they cannot select a propulsion system or establish physical dock reliability. See the [review and reproduction notes](../reviews/dock_monitoring/README.md).

## Persistent river monitoring

The [persistent-monitoring configuration](../models/configurations/persistent-monitoring.sysml) compares sail-only, hybrid, solar-electric and fixed moored concepts for station-area retention and repeat transects over 14 and 28 days. The numerical question is whether a declared observation schedule remains attainable through changing conditions and finite energy. It does not estimate methane emissions or accept scientific data quality.

The common synthetic reach, conceptual polar and resource assumptions isolate propulsion and retention mechanisms. The weather generator is shared with the sailing simulator; a later phase of its history avoids always selecting its initial favorable launch state. Baseline, imposed calm/cloud/current stress, and observation/mooring fault cases are paired across concepts. These imposed cases have no assigned probability. The nominal 50 m station area, five-minute dwell and six-hour revisit interval are provisional study settings, not accepted research requirements.

The [execution mode](mission-simulation.md#persistent-observation-execution) reports observation opportunities, longest gaps, completed scheduled circuits, motor energy, reserve and termination. A moored station has no repeat-transect capability. Identical battery and PV allowances do not establish equal payload fit, mass or cost. Traffic, waves, anchor loads, measured propulsion, instrument drift and maintenance remain explicit gaps before physical feasibility claims.

The 14-day baseline gives the following **virtual opportunities**, using 500 Wh initial storage, a 60 Wh protected reserve, 100 W peak PV, a 10 W payload allowance and the configured base load. Each transect is an ordered out-and-back visit between endpoints 1 km apart, scheduled every six hours. Completed circuits below describe navigation, not quality-accepted sampling.

| Concept | Station opportunity, out of 336 h | Navigated circuits, out of 56 | Station termination in imposed calm/cloud/current case |
| --- | ---: | ---: | --- |
| Sail-only | 335.92 h | 56 | Left the modeled reach at 72.70 h |
| Hybrid | 335.92 h | 56 | Reached reserve at 75.15 h |
| Solar-electric | 335.92 h | 15 | Reached reserve at 76.81 h |
| Moored | 335.92 h | 0 | Reached reserve at 89.50 h |

The solar-electric transect deployment reached reserve at 90.45 h in the baseline. Sail-only and hybrid completed the schedule, but their instantaneous steering/depowering assumptions make that an optimistic screen. The stress begins at hour 72 and imposes zero wind, 0.8 m/s current and 15% of the ordinary solar fraction for three days. No concept completes that stress period with the common resource allowance. A mooring removes propulsion demand but cannot supply missing instrument energy. The hybrid station controller's intermittent recapture policy also affects its demand; these results do not establish a general energy ordering between hybrid and electric craft.

The separate fault case removes observations for six hours beginning on day eight, and breaks the mooring on day ten. A navigated circuit can still complete with its sensor unavailable. The station record therefore retains lost observation time, fresh dwell after sensor recovery and permanent loss of retention; it does not manufacture a successful dataset from route completion.

Extending the baseline to 28 days gives 671.92 station-opportunity hours for each concept. Sail-only and hybrid navigate all 112 scheduled circuits; solar-electric still completes only the same 15 circuits before reserve exhaustion. The fixed mooring supplies no transects. These longer runs reuse the same history prefix and add exposure; they are not independent samples or evidence of reliability probability.

Sail-actuator duty is not charged separately from the common base load, and the controller can turn or depower instantaneously. Measured maneuver energy, rig loads, wear and shading could reduce the apparent sailing benefit. Uniform synthetic current and an ideal fixed mooring also omit important differences between candidate sites. The useful outcome is a testable observing-system comparison, not a propulsion selection.

The [retained campaign](../evidence/runs/2026-12-11-persistent-monitoring/provenance.json) contains 48 runs, their exact model/source snapshots, environment histories and [native analysis records](../evidence/runs/2026-12-11-persistent-monitoring/records.sysml). The [review and reproduction notes](../reviews/persistent_monitoring/README.md) distinguish virtual coverage, model checks and missing physical evidence. The run uses one synthetic seed and a seven-day weather-history offset; it supplies no occurrence probability for the stress or fault cases.

The [30-second-step repeat](../evidence/runs/2026-12-11-persistent-monitoring-refinement/provenance.json) covers the eight 14-day baseline cases. Station opportunity and all circuit counts are unchanged. However, hybrid transect motor demand changes from 1,085.72 to 798.34 Wh, a 26.5% reduction, while transect opportunity increases from 38.98 to 43.42 hours. **The hybrid operating metrics are not numerically converged.** They must not size a battery or support a precise energy ranking. Controller switching and maneuver dynamics need further work; the stress and fault cases have not received this step-refinement check.
