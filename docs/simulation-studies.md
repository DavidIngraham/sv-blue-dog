# Simulation studies and their limits

**OOSEM:** Analysis and evidence · [Current assessment](current-assessment.md) · [Simulation methods](mission-simulation.md)

The [HAB and methane research study](ecological-sampling.md) uses literature and a bounded HAB dataset snapshot to identify sampling needs. Its methane extension compares mobile dissolved-gas maps, floating chambers and fixed stations, with no methane dataset reanalysis or numerical ranking. It is a qualitative scientific-system analysis, not an ecological simulation or evidence of a vessel payload's performance.

## SC-01 campaign screen

The [active comparison](energy.md) asks whether either trial configuration can serve 56 planned windows in 14 days without replenishment. Both reach reserve in under five days. The calculation uses a constant daily allowance. It provides no prediction of arrival times, accepted observations or docking success.

The [persistent reach](#persistent-river-monitoring), [dock cycles](#dock-supported-electric-and-motor-sailing) and [wave studies](#waves-apparent-wind-and-the-assistance-envelope) use their own synthetic trial inputs. The sailing experiments below isolate mechanisms. Their camera, battery and control assumptions do not describe the installed SC-01 boat.

## Can sailing control preserve sampling coverage?

The line follower and planner comparison uses a wing load concentrated at the mast. The [rig study](#where-should-the-wing-turn) compares layouts with a moving centre of pressure. The [reversible crescent](#can-the-crescent-exchange-leading-edges) uses forces and moments from both incoming edges.

The [short sailing loop](mission-simulation.md#what-happens-between-two-commands) asks whether NR-01 can carry an instrument along a synthetic 55 m reach. I compare a line follower with a planner that looks two legs ahead under three possible wind directions. Both use the same sensors, handling procedures and limits. In the four-frequency reference study, for each weather and fault case I pair six held-out seeds. I also repeat each pair with 25% less sail force and 25% more hull drag. These brackets describe uncertainty about the boat. The seeds vary waves, gusts and observation errors.

| Nominal case | Line follower finishes | Two-leg planner finishes |
| --- | ---: | ---: |
| Upwind against the current | 4/6 | 5/6 |
| Wind and current flowing in opposite directions | 4/6 | 5/6 |
| Crossing vessel | 5/6 | 6/6 |
| Turning the stern through the wind (jibe) | 4/6 | 0/6 |
| Starting from rest | 0/6 | 0/6 |

I keep the line follower as the baseline. The planner reduces average root-mean-square cross-track error on the upwind leg from 9.01 to 6.07 m, but frequently loses the maneuver on a jibe. With weaker drive and more drag the two controllers finish only one of twelve upwind attempts between them. Most runs begin with 0.85 m/s through the water. The starting failures make that assumption consequential.

Across both brackets the 24 crossing runs with simulated detection avoid contact, with at least 8.57 m between the modeled hull envelopes. In the 24 blind controls, twelve collide and twelve pass within 5 m. The slower boat sometimes arrives after the other vessel passes. I give no avoidance credit for that timing. Neither detection probabilities nor those clearances establish safe operation.

In nominal rough water each controller finishes all six runs, yet only five visit every sampling cell at an eligible instant. Two runs per controller reach the provisional deck-contact limit. The motion screen admits 116 of 147 scheduled instants through termination. Water quality, depth and calibration remain unassessed. Placing a single development crossing of the reach on the 14-day monitoring calendar fills only one of 56 six-hour windows. No return, relaunch or human intervention is assumed. That missing coverage is the reason to test repeated sorties before drawing an endurance conclusion.

The [trial review](../reviews/sailing_loop/README.md) separates 336 held-out runs from 36 time-step checks, including fault responses, remaining energy, observation gaps and post-abort drift. A retrieval request ends sailing authority. It supplies no evidence of a successful rescue.

The [JONSWAP trial](../reviews/sailing_loop/browser.md) repeats those 336 paired jobs with a peaked directional sea and independent 0.12 m, 5 s swell. In nominal rough water each controller finishes five of six runs and reaches every sampling cell in just two. Each records 78 eligible instants in 154 attempts. Three runs per controller reach the deck limit. The sea spectrum and the added swell both change, so these results cannot isolate the effect of peak enhancement alone. For a useful river prediction I need synchronized motion, water-level and intake-quality measurements.

## How well can the controller estimate heave?

The [navigation comparison](../reviews/sailing_loop/heave.md) asks how steering and sampling change when the controller has to infer orientation and correct sensor bias. The primary estimator combines inertial, magnetic and satellite measurements. The comparison case receives angles and vertical acceleration directly from a simplified sensor model. Both estimate heave from vertical acceleration.

A constant sensor error of 0.03 m/s² shifts the earlier damped integrator’s estimate by 5 cm. The trial filter lets that offset decay, but it distorts slow motion. On a 5 s sinusoid with 10 cm amplitude, its steady response has 8 cm amplitude and peaks about 0.9 s early. I would test the response across the frequencies the boat actually encounters before using it to time a maneuver.

The [simulator](mission-simulation.md#what-happens-between-two-commands) compares each usable estimate with the hull at its observation time. While the estimate is missing, the controller cannot infer calm water. The observation screen still checks motion independently. Heave alone cannot confirm that an intake stayed submerged or that a water sample is valid.

On [480 matched ordinary routes](../reviews/sailing_loop/heave.md#held-out-results-on-nr-01-w105), the primary navigation path cut horizontal position error at steering time from 22.0 to 10.5 cm root mean square. Heading error rose from 0.43° to 0.60°. Both paths visited all sampling locations on 445 routes, yet the primary path lost at least one previously visited location in eight rough-water runs. Its drives averaged 1.013 W. In 240 separate traffic encounters, it finished 41 of 48 upwind intercepts and retained all previously sampled locations. All 21 passes within 5 m occurred during overtaking. Neither path collided in this trial.

## What can the boat infer while turning?

The [estimation trial](../reviews/sailing_loop/estimation_trial.md) keeps the same inertial, satellite, wind and traffic observations. It changes how the controller estimates vertical motion and follows nearby vessels. Two further estimates are recorded for analysis only. One predicts the boat’s height half a second after a reading. The other tries to separate river current from leeway, the boat’s sideways motion through the water.

On a straight course, the same speed over ground could come from different combinations of forward speed and current. Observing the boat on several headings constrains the current, provided it stays nearly steady through the turn. I still need to make an assumption about how far the wind pushes the hull sideways. The [current estimate](../models/verification-system/current-estimation.sysml) expires when the recent headings no longer constrain that estimate.

On [784 paired routes](../reviews/sailing_loop/estimation_trial.md#how-often-did-the-boat-have-a-usable-estimate), the boat could estimate current in 22.5% of control cycles. The error was 0.119 m/s root mean square for current and 6.7° for leeway. Each ordinary upwind route produced some estimates, but the median wait for the first was 23.6 s. On one six-tack run, the estimated westward flow was often double the simulated value. I would compare both tacks with an independent flow measurement before using this estimate in guidance.

The half-second forecast reduced vertical displacement error from 38 to 23 mm compared with holding the latest reading. The estimate of present height improved in rough water and deteriorated on ordinary upwind legs. In that upwind set the drives averaged 1.52 W against 0.92 W for the baseline. Across all routes the trial visited every sampling location on four more runs, yet lost six previously visited locations on four matched runs. Only 36 of 48 upwind intercepts finished. I would keep this combination experimental.

In [16 separate two-vessel crossings](../reviews/sailing_loop/contact_estimation.md), the tracker reduced position error from 48 to 37 cm root mean square. Passes within 5 m fell from four to three. With frequent false returns, only three of sixteen voyages finished, compared with twelve using the original tracker. When the sensor reported a loss of coverage both controllers requested retrieval in all sixteen cases. When it silently returned empty scans, both collided every time. Sensor health and false alarms need independent tests before I would trust these tracks on the river.

## Why did the drives use more power?

The [separate estimator comparisons](../reviews/sailing_loop/estimator_effects.md) reproduce the reference and joint outcomes on the same 784 routes. Across the 720 ordinary and traffic runs, including failures, the reference drives averaged 1.017 W. Changing only the heave input to trim raised that to 1.396 W, accounting for 98% of the increase to 1.403 W with all three changes. Changing only the tracker added about 0.0006 W. Computing current alone left the commands unchanged.

The quiet-water controller watches the change in estimated height between readings. A change above 26 mm restarts a wait before the drives can ignore small corrections. With the alternative heave input, the number of control cycles spent waiting rose from 57,809 to 257,606. A better estimate of height can make a poor trigger for motion. I can monitor the new estimate and its forecast while retaining the original input to trim. That choice alone reproduced the reference outcomes on all 60 checked routes.

On **224 fresh navigation runs**, monitoring the alternative heave estimate and using a [confidence check for sustained diversions](../reviews/sailing_loop/tracking_confidence.md) took drive demand back to 1.007 W. The reference and this combination both finished 36 of 40 upwind legs. The split matters. Ordinary upwind finishes rose from 22 to 24 of 24 while upwind intercepts fell from 14 to 12 of 16. Each approach covered all six sampling locations on 215 of 224 runs and passed within 5 m of traffic eleven times. One previously sampled location was lost in rough water. The unchanged average conceals a change in what the boat could observe.

I would keep the alternative motion estimate as a diagnostic. In 16 separate fault runs, every configuration requested retrieval on 14. A successful replay cannot establish the [onboard deadline and energy cost](../reviews/sailing_loop/estimator_effects.md#embedded-checks) of carrying multiple estimators.

## When should a traffic report sustain a diversion?

In a [separate 224-pair comparison](../reviews/sailing_loop/tracking_confidence.md), I kept the original trim signal and varied only the tracker. The guarded variant still responds to a close or overtaking report immediately. It looks for supporting observations before sustaining a diversion for a weak, distant report when the sensor is reporting normally.

Under frequent false alarms the longest uninterrupted diversion fell from 124.5 to 39.5 seconds. Four of sixteen runs finished, up from zero. In crossings with false alarms the count rose from three to seven. The only collision in that set disappeared, yet two previously clear passes became near misses. For simultaneous overtaking and crossing without false alarms, the smallest hull clearance rose from 1.42 to 2.53 m. All sixteen passes still came within 5 m.

Neither tracker avoided two early collisions when the stern approach, crossing and false alarms coincided. Both collided on every one of sixteen silently blind runs. A reported sensor outage led to retrieval requests instead. Distinguishing an empty river from missing coverage needs an independent sensor health check.

## What does it cost to sample a strip?

The [ship control experiment](../reviews/sailing_loop/state_power.md) uses 12 fresh weather draws across six traffic-free cases, both tacks and two estimates of wing performance. It compares [control choices](../reviews/sailing_loop/low_power_control.md) and [electrical models](../reviews/sailing_loop/drive_energy.md) separately. On identical reference motion, the original meter assigns 0.980 W to the drives and the model using shaft speed, torque and current assigns 0.566 W. That difference comes entirely from the calculation. I would measure the motors before treating either estimate as an installed budget.

Each pilot finished all 288 attempts, including 96 upwind. A covered strip also requires an eligible reading in every one of six cells. The table charges the energy of every attempt, including incomplete coverage, to the strips that met both conditions.

| Pilot | Covered strips | Eligible readings | Lost / gained locations against reference | Battery Wh per covered strip |
| --- | ---: | ---: | ---: | ---: |
| Reference | 270 | 14,566 / 16,626 | — | 1.041 |
| Damped steering | 268 | 14,597 / 16,661 | 16 / 13 | 1.050 |
| Adaptive steering and planning | 269 | 14,601 / 16,657 | 14 / 13 | 1.046 |

The adaptive option cut rough-water drive power from 1.376 to 1.222 W. Those 48 runs took 58.6 seconds longer in total. Battery demand rose from 26.08 to 26.45 Wh and one fewer strip had complete coverage. All fourteen losses of previously sampled locations came in rough water. Lower instantaneous demand can leave the rest of the boat running longer. I would retain the reference pilot and test the [hardware sensitivities](energy.md#what-does-ship-control-draw) first.

**A finish can conceal a jam.** In all 12 isolated wing seizures, the reference controller’s modeled 2 A stall current implied more than the trial’s 2.25 Nm rating. Exposure totaled 454.3 seconds. Seven attempts still finished without requesting retrieval. All 36 separate input-loss and combined cases requested retrieval. In a small traffic check, each controller finished and covered all 20 strips, with four passes within 5 m. This check covers one weather draw and supplies no basis for changing the sensing installation.

## Can a worm drive hold the wing between corrections?

A worm drive can hold an angle while the motor sleeps. The same friction that makes it hard for the wind to turn the wing backwards makes each correction more expensive. A [previous 200:1 design](../reviews/sailing_loop/worm_study.md) also exposed a failure of communication. The motor could shut itself down after a jam and the vessel could still declare a finish.

I tried a shallower thread, a larger motor and a different way to approach the requested angle. The [component study](../reviews/sailing_loop/worm_assembly.md) compares five windings and accounts for switching losses and the electronics that stay awake. A local controller [reports drive health](architecture.md) independently of the measured angle.

I replayed identical shaft loads to narrow the search. On the [coupled voyages](mission-simulation.md#what-happens-between-two-commands), the angle actually reached affects the boat's next move and where it samples. I fixed two speed responses before testing them alongside the W105 reference and previous drive on 16 fresh weather draws. Each setting sailed 384 unassisted W105 routes, including 128 upwind. A covered strip needs a finish and a motion-eligible reading in every one of six cells.

![Wing assembly comparison of average equipment power, paired sample losses, protection trips and battery cost per covered strip. The new assembly uses the 35 ms speed response.](../reviews/sailing_loop/assembly-study.svg)

**The more reliable drive met the average power target but still lost sampling locations.** On the same 108:1 gearing, a 45 ms speed response averaged 140.9 mW upwind. It also triggered nine local shutdowns on voyages without an injected fault. At 35 ms, the wing drew 144.3 mW upwind, had no such shutdowns and finished 127 of 128 upwind attempts. In separate fault tests, all 24 exercised jams led to a delivered local report and a retrieval request. With no demand to move, a jam can still be invisible.

The [paired comparison](../reviews/sailing_loop/worm_assembly_study.md) found that the 35 ms drive missed three previously sampled locations in rough water. Vertical acceleration exceeded the sampling limit twice in the last cell. Tilt cost one measurement in the middle of the strip. On a separate upwind leg in swell, the vessel requested retrieval after sampling all six cells. The drive covered 354 strips against 356 for W105, despite collecting 65 more eligible readings. The [model's combined check](../models/verification-system/worm-assembly.sysml) fails for both speed responses.

The installed limit also matters. A commanded 2.25 N m cannot overcome an opposing 2.25 N m plus drag. Without that limit, the modeled transmission reached 2.55 rad/s under full load. With it, the nominal drive reached 1.45 rad/s against 2.025 N m. Higher starting friction prevented even this lighter start. I would measure the wing's actual load and [energy use](energy.md#what-would-let-the-wing-sleep) under repeated short corrections before choosing a gearbox.

## Where should the wing turn?

The [NR-01 rig search](../reviews/sailing_loop/rig.md) evaluates 279 layouts on a fixed hull plus the inherited reference. The controller sees the same kinds of delayed measurements on every run. The search selected a mast 18 cm forward of midships, a pivot 62% along the chord and a rudder 40.8 cm aft. I then compared the frozen trial with the reference and four controls on separate wind, current, wave and fault cases.

| Layout | Finishes out of 288 | All six sampling cells visited | Time at high rudder angle |
| --- | ---: | ---: | ---: |
| NR-01, mast 17.8 cm aft | 202 | 189 | 17.9% |
| Midships, original pivot and rudder | 272 | 240 | 5.7% |
| 18 cm forward, original pivot and rudder | 267 | 238 | 7.7% |
| 18 cm forward, trial pivot and rudder | 267 | 246 | 12.5% |

These are eight navigation scenarios crossed with six seeds and six model brackets. High angle means at least 0.45 rad in magnitude while control is enabled. The trial gives the best full-cell coverage here but completes only 25 of 36 jibes against 30 for the reference. Midships requires less steering and is a useful first setting for an adjustable mount. Eligible observations have no chemical acceptance credit. Separate fault runs end in team retrieval requests. With detection removed, both the trial and reference collide in 18 of 36 runs and pass within 5 m in the other 18.

## Can the wing drive on both tacks?

I held the forward trial layout fixed and compared eleven amounts of camber, the bend in the wing's centreline. The [section study](../reviews/sailing_loop/section.md) uses the [finite-wing calculations](sail-trade.md#aerodynamic-evidence-and-sizing-assumptions) to search the available angles on each side at two speeds under two aerodynamic assumptions. The 4.8% camber section produced forward force in 14 of 24 conditions. Every more curved option managed 12. With unrestricted rotation each managed 24 and the 14.3% section had the strongest worst case. All the best static settings fit inside the same travel centred across the boat. Changing that centre would require a maneuver and recovery check.

The [paired challenge](../reviews/sailing_loop/section.md#independent-dynamic-challenge) kept the present controller. The 4.8% section covered all six sampling cells in 111 of 144 navigation runs, compared with 98 for 14.3%. Both had two near misses. All 48 fault runs per section ended awaiting retrieval. Only about one logged sample in twenty fell within the aerodynamic sizing limits. The other samples rely partly or entirely on approximate loads. This makes the trim schedule and measurements of both edges a higher priority than refining the camber grid.

## Can the crescent exchange leading edges?

In the [reversible crescent study](../reviews/sailing_loop/crescent.md), I kept the mast 18 cm forward of midships and fixed its shaft halfway along the chord. Each face mirrors onto itself across that shaft. The wing stays curved. When the wind changes sides, the other end leads. The trial sets the centre of the same ±90° drive travel across the boat. This would require checking the mechanical indexing and clearance on the actual installation.

I compared 108 combinations of twelve OpenVSP shapes, three glass weights and three drive ratings. Of 63 that met the initial sizing limits, I checked 33 for passive recovery and simulated their routes. None passed the sealed pitch check. The leading test case has 14.3% camber, 14.9% thickness and two nominal 5 mm edge radii. Its 2.25 N·m drive could reach a positive steady setting in all 24 wind cases. Centring its travel along the hull gave 12.

| Trial 105 under the same weather and model assumptions | Confirmed changes with both ends correct | Routes finished out of 144 | All six cells out of 144 | Requests for help |
| --- | ---: | ---: | ---: | ---: |
| Longitudinal travel and original trim | 0 of 241 | 131 | 108 | 12 |
| Transverse travel and edge exchange | 183 of 183 | 138 | 133 | 4 |
| Edge exchange at 0.25 rad/s | 1,749 of 1,749 | 103 | 98 | 19 |

Two seconds of clear wind on one side confirms a side. A slow drive can leave the boat repeatedly crossing the wind without making progress. Each row uses the same steering gains, two directions, six weather seeds and two aerodynamic assumptions. The first two rows assume 1.6 rad/s. The drive holds position under load in the simulation.

In the jibe cases the new setup finished 24 of 24 runs, up from 14. Upwind it finished 18, down from 21. At the slower rate it finished none of the 24 upwind runs. Replaying the earlier trial 413 with its original steering on the same conditions gave 131 finishes and 114 full sampling runs. Trial 105 had 5,654 eligible observations from 6,699 attempts. The simulation assumes motion eligibility is enough to count an observation. The [wet structure and recovery tests](structures-and-recovery.md#follow-buoyancy-and-mass-through-a-capsize) and water quality checks remain open.

## How fast must the wing turn?

On the [same crescent](../reviews/sailing_loop/upwind.md), I would test **0.60 and 1.45 rad/s under load**. Those speeds are about 34° and 83° per second at the wing shaft. The [first turn](../reviews/sailing_loop/upwind-turn.svg) explains why speed matters. At 0.25 rad/s the boat swings through the wind while the wing is still on the old side. It loses forward speed, overshoots the new heading and starts another swing. At 0.60 rad/s it also slides backwards briefly, then regains steering and settles on the new tack.

I tested 14 speeds, then compared selected settings on the same fresh winds, waves, currents and sensor errors. The controller points closer to the wind, leaves room for the turn and checks forward progress before counting a tack. The [speed comparison](../reviews/sailing_loop/upwind-comparison.svg) includes the failures. Faster drives sometimes had worse results.

| Guidance and loaded speed | Upwind finishes / 80 | All six cells / 480 navigation runs | Finished with all cells / 480 |
|---|---:|---:|---:|
| Earlier guidance at 1.60 rad/s | 58 | 430 | 421 |
| Revised at 0.25 rad/s | 0 | 338 | 336 |
| Revised at 0.50 rad/s | 58 | 424 | 419 |
| Revised at 0.55 rad/s | 78 | 443 | 441 |
| Revised at 0.60 rad/s | 78 | 444 | 443 |
| Revised at 1.45 rad/s | 80 | 443 | 443 |

At 0.55 rad/s the result cleared 90% overall but one crossing run lost a sampling cell. At 0.60 rad/s every route type matched or improved its full-coverage count against the earlier fast controller. Another 48 weather seeds gave 182 finishes in 192 upwind runs, including 87 of 96 under the more adverse aerodynamic assumptions. All 192 crossing runs sampled every cell. Two ran out of time. The closest pass left 8.21 m between the modeled hull envelopes.

I also checked whether the sampler kept every cell that the earlier controller reached on the **same run**. Across all six routes on those 48 seeds, 0.60 and 1.45 rad/s each covered the full strip in 1,066 of 1,152 runs. The slower drive lost at least one previously sampled cell in 22 runs, mostly in rough water. The faster drive kept every previously sampled cell and finished 189 of 192 upwind runs. I would test 1.45 rad/s first if missing a particular location matters more than collecting extra readings. It also used less [energy per upwind attempt](energy.md#what-does-a-turn-cost).

I added an intercept during the first upwind leg, reduced visibility, added swell and delayed reports. With the fixed avoidance turn, only **three of 48** finished at 1.45 rad/s and one at 0.60. At the higher speed projected boundary conflicts triggered 38 retrieval requests and seven runs timed out. There was no collision or pass within 5 m, but the closest clearance fell to 5.41 m and two runs lost coverage against the reference.

## Can the boat pass traffic and resume sampling?

In the [encounter comparison](../reviews/sailing_loop/avoidance_challenge.md), all 48 difficult upwind intercepts triggered avoidance as soon as the first nonempty scan arrived. The initial course carried the boat across the river fast enough to trip the 60-second boundary forecast in 38 cases. I tried turning farther away from the wind to reduce sideways speed. In the combined steering experiment 25 of 48 finished and 36 sampled every cell. Three runs lost locations the original controller had reached. This comparison reuses development cases.

I also tested drifting debris, head-on traffic and overtaking. Steering away from a slow obstacle when the boat detected it again eliminated four debris contacts in these runs. In the [independent check](../reviews/sailing_loop/avoidance_challenge.md#fresh-weather-and-shifted-tracks) the experimental controller finished 14 of 32 upwind intercepts, up from one. Both controllers collided in three of 32 overtaking cases. The experiment leaves the existing controller in place for ordinary runs.

The [predictive controller](../reviews/sailing_loop/predictive.md) uses the same delayed reports to estimate where the other boat will be when Blue Dog turns back. Across four weather blocks it eliminated the six overtaking contacts seen in 192 reference runs. Still, **117 passes left under 5 m**, including one at 1.42 m. With no visibility, both policies collided in 18 of 48 upwind controls.

In an independent block of 48 difficult upwind intercepts at 1.45 rad/s, predictive steering finished **37 of 48** and sampled every cell in 42. The reference finished one. All 24 nominal wing cases finished under predictive control, compared with 13 of 24 using the adverse coefficients. Those runs preserved every location the reference sampled. Two overtaking runs missed a previously sampled final cell. On the separate ordinary routes 190 of 192 upwind runs finished, but 15 of 1,152 runs across all routes lost previously sampled locations, mostly after false alerts in rough water. I still need a controller that protects both the passing distance and the science coverage.

![The boat turns away from traffic and returns to the sampling strip in two paired examples](../reviews/sailing_loop/predictive-return.svg)

## Can small corrections wait?

I compared the [energy-aware controller](../reviews/sailing_loop/actuator_energy.md) with predictive guidance at the same 1.45 rad/s. The [power comparison](energy.md#what-does-a-turn-cost) counts small corrections, tacks and aborted runs. On **480 reserved navigation runs**, the candidate finished 77 of 80 upwind legs, up from 72. It kept every location previously sampled and covered all six cells on 443 runs, up from 433. The upwind runs ended sooner and yielded 8,563 eligible readings, down from 8,624. Motion eligibility alone cannot establish water quality.

With 300 ms reports on a separate set of 240 encounters, the drives averaged 0.9996 W. Upwind intercept finishes improved from 36 to 39 of 48, below the 90% goal. All three runs that lost sampling locations used the less favorable wing coefficients. Neither controller made contact. Both passed within 5 m in the same 27 cases. When a scan arrives a full update period late, the experimental controller restores predictive tracking. I would test whether the wing can regain steering speed after a diversion before adopting the lower-power option.

## How does a wing trial change the budget?

I use [NR-01-W105](../models/verification-system/wing-feedback.sysml) to test whether fewer small corrections save energy while preserving sampling locations. This experiment pairs predictive guidance with and without energy-aware actuation on the same reversible wing at 1.45 rad/s under load. Each pair shares its route, weather, wing coefficients and sensor settings. The boat relies on team retrieval and carries no solar panels.

The simulator reports elapsed time and watt-hours for both drives, including unsuccessful attempts. The system model checks ordinary routes and encounters independently. Each group must average below 1 W overall and upwind, finish at least 90% of upwind legs and preserve every location sampled by the reference on the same run. I also check for new hazards and torque above the trial rating. A separate set of injected faults tests retrieval requests. Short runs ending in a fault cannot bring down the navigation average.

In a [small replayable comparison](../reviews/sailing_loop/wing_feedback.md), each group used one weather seed across mirrored routes and two estimates of wing performance. I kept the simplified V1 observations fixed with the independently timed heave estimate. The energy-aware controller finished all 44 navigation attempts and recorded an eligible reading in each of the six cells on every run. No new hazards appeared. The 24 ordinary attempts passed at 0.9946 W. The 20 encounters failed at 1.0741 W overall and 1.0512 W upwind. All 12 input-loss cases triggered retrieval requests. Only one of four jams did. The [navigation comparison](#how-well-can-the-controller-estimate-heave) changes the sensors and estimator in a separate set of 784 pairs.

I would keep the controller experimental. Four upwind attempts per group say little about the odds of completing a mission. The [budget comparison](energy.md#what-does-a-turn-cost) shows why even a pass on ordinary routes matters for battery sizing. The [bench test](validation-plan.md#start-with-measurements-that-change-a-decision) needs to capture the small commands that can leave a jam undetected.

## Can the installed wing recover?

The earlier camber comparison held thickness fixed. In the [earlier seven-position shaft study](../reviews/sailing_loop/wing.md) I generated twelve full-size sections in OpenVSP and solved for airflow from each edge with VSPAERO. I then varied the shaft position, glass reinforcement and drive rating. Of 756 installations, 323 met the initial fit, strength, stiffness, handling and trim checks. For each shape I took the best static drive and the lightest option, leaving 20 distinct boats for a recovery check. Even the best static result produced forward force in only 16 of 24 conditions with travel centred along the hull.

**None of those 20 passed sealed recovery.** Each boat had torque tending to roll it upright in all 24 poses. At 150° to either side, a small disturbance in pitch tended to grow at all four locked wing angles. Moving the leading trial's mast to midships or aft left the same eight unstable cases. The [recovery analysis](structures-and-recovery.md#follow-buoyancy-and-mass-through-a-capsize) explains why this leaves passive righting open. The other 303 installations that cleared sizing still lack this check.

The 4.8% camber wing has nearly interchangeable ends. I compared seven shaft positions with the same glass and drive. A shaft at 62% of chord from one edge is only 38% from the other. [Centering it](../reviews/sailing_loop/wing.md#why-start-at-midchord) increased six-cell coverage from 108 to 112 of 144 runs and removed five factored overloads, while finishes fell from 123 to 121. A 52.38% pivot also covered all six cells in 112 runs and finished 125. The reversible crescent study fixes this fraction at 50% and checks which end actually leads.

Trial 413 led that seven-position study. It uses a centered shaft. It has 9.6% camber and a larger drive. It finished 123 of 144 held-out navigation runs and sampled all six cells in 112. Reducing the drive rate from 1.6 to 0.25 rad/s cut those counts to 54 and 44. Only 6.7% of logged aerodynamic samples were fully within the sizing limits. I would measure both-edge loads and torque available at speed before selecting hardware. NR-01 remains unchanged.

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

## Does a water-speed log justify a service visit?

For repeated transects in Bonneville Pool, I want to compare mobile readings with a fixed reference and combine cleaning with planned manual charging. A [water-speed log](../reviews/sailing_loop/water_speed_trade.md) measures motion relative to the surrounding water. A paddlewheel offers a lower purchase-cost test of what one forward speed measurement buys. It leaves sideways slip unknown. A two-axis electromagnetic log can separate that motion from river current if it works in local freshwater.

I replayed 40 sailing trajectories with simulated instruments. A clean paddlewheel gave an estimate at 631 of 700 decision times, compared with 103 unaided and 676 with two axes. On the **102 times when all three reported**, current error was 0.136 m/s unaided, 0.154 m/s with the paddlewheel and 0.023 m/s with two axes. A 5° misalignment and 8% gain error together raised the two-axis error to 0.083 m/s on those same times.

The [offline decision study](../models/verification-system/water-speed-trade.sysml) asks whether to sail or use electric assistance on a hypothetical 1 km leg in either direction. The 700 forecasts overlap. They are alternative decisions on short traces, with no motor installed. At an assumed sailing speed of 0.5 m/s, using the clean two-axis log instead of defaulting to assistance when flow was unknown gained 14 arrivals within the corridor and time limit and lost seven. I credited energy savings only when both methods arrived, while charging all additional motor use. Four such opportunities per day would save 25.5 Wh before the sensor load. Defaulting to sail instead cuts that estimate to 1.7 Wh. Neither result establishes accepted water samples or a service interval.

The [reference log](energy.md#would-a-water-speed-instrument-save-energy) draws 60 Wh per day continuously. An instrument used only around departures might fit. If the boat needs manual service once a week but the log needs cleaning every three days, four scheduled visits in 28 days become twelve. I would [test a removable instrument](validation-plan.md#qualifying-the-firmware-simulation-environment) in local water before choosing a permanent installation.

## Sailing and recovery studies

> [Historical passage studies](archive.md) follow. Their success criteria and configurations apply only to their original experiments.

I use simulation to ask whether the boat's functions can work together over a voyage. Sailing performance affects exposure time; sensing consumes energy and determines when guidance can respond; a casualty changes both the available control and the route to safety. A useful result identifies the boat, conditions and assumptions behind that chain.

The [firmware simulation requirements](mission-simulation.md#firmware-and-full-mission-validation) define a broader capability than these studies: production decision and perception code, generated sensor scenes and complete Monte Carlo histories through recovery. Those capabilities have planned qualification objectives; the studies below remain evidence only for their stated configurations, abstractions and domains.

IC-01 allocates recovery to an independent onboard installation; NR-01 allocates retrieval to team members with a kayak. IC-03 adds solar to the IC-01 comparison. The current equipment and energy analyses evaluate those named configurations. Chronological sailing and casualty studies retain their own recorded configurations; they do not establish full-mission performance for the selected installations.

IC-01 and NR-01 use a 2,004.48 Wh selected main pack and estimated electronics/services demand of 16.55 W with sailing lamps on, or 13.21 W in daylight when visibility permits. The [energy account](energy.md) distinguishes operating modes, actuation, storage losses and the separately allocated recovery functions. Component estimates still need installed measurements.

Native mass and 55-hour energy cases distinguish hardware presence from sun availability: IC-01 and NR-01 carry no solar installation, while IC-03 carries its panel and support mass even with no sun. These are accounting results, not sailing or full-route evidence. The archived 1,300 Wh chronological integration and 1,450 Wh coupled sizing replay remain useful evidence for their recorded inputs; neither represents the current selected equipment.

The long-term purpose is affordable Columbia River environmental sampling, especially learning about harmful algal blooms. These studies address the sailing platform and its recovery. They contain no qualified scientific payload, sampling-quality model or cost comparison and cannot establish ecological usefulness or affordability. The next sampling investigation needs a defined measurement use case and an identified payload configuration before numerical results can answer those questions.

## Which study answers which question?

The [simulator technology investigation](reference/simulator-technology.md) asks
which architecture can support both control and camera-avoidance development.
Its subject is the proposed verification system, with current IC-01 selected for
the next vertical slice. It compares six architectural variants using separate
controls/perception priorities, hard constraints and explicit evidence ranges.
There is no supported numerical ranking or selected rendering engine. Its
source-level foiling-physics investigation remains incomplete; a demonstrated
browser scene does not establish usable dynamics or sensor validity.

| Engineering question | Configuration and method | What the evidence supports | Main limitation |
| --- | --- | --- | --- |
| Which electrical loads drive battery size, and how does recovery allocation change equipment? | [Component power and NR-01 study](../reviews/avionics-budget/README.md) executes named current/target power cases, chronological lighting/energy and explicit equipment-fit exclusion. | Conditional day/night power and mass accounting; no recovery-only mass, battery, standby or propulsion reserve in NR-01. | Selected assembly estimates with unmeasured pipeline/radio/signaling performance; NR-01 is an unchanged-geometry seed, not a converged smaller boat. |
| How did the shared-computer hypothesis affect the archived sizing case? | [IC-01 avoidance-budget replay](../reviews/avoidance-budget/README.md) evaluates its recorded 1,450 Wh configuration and explicit battery trials. | Conditional energy, mass, installation-volume and static-screen effects under the same passage policy. | Assumed compute feasibility and equipment mass; not a minimum-hull search or a new chronological mission qualification. |
| What camera/compute architecture and detector rate should I measure? | [Selected C6490 installation and compute comparisons](reference/sensing-configurations.md) execute resource rollups, observation timing, optical sampling and inference workload natively against their identified configuration assumptions. | Conditional 5/10 Hz timing, camera/compute subtotals and battery sensitivity; explicit hardware-support gaps. | Unmeasured pipeline power/latency and marine accuracy; hypothetical usable ranges, no installed detection or resized-vessel claim. |
| Can one candidate support sailing, observation and recovery? | [IC-01 integration](encounter-feasibility.md#close-the-candidate-loop) uses candidate-specific sailing performance and separate main/recovery energy accounts. | Bounded local encounters, casualty approaches and end-of-exposure reserve checks. | Hypothetical observation and propulsion capability; no installed sensing stack, full-course safety demonstration or measured recovery envelope. |
| Can a candidate balance its loads and make progress? | [Coupled sizing](sizing.md) solves geometry, mass, structure, operating states and power together. | Conditional operating solutions and constraint margins under named assumptions. | Local search, bounded aerodynamic and hydrodynamic validity, provisional material and equipment inputs. |
| How does the environment change performance? | [Environmental replays](reference/environmental-replays.md) hold identified candidate geometries fixed while varying wind profiles, waves and vessel response. | Sensitivity of forces, progress, loads and energy to environmental assumptions. | Prescribed or linear motion, provisional damping and limited operating coverage. |
| How early must a usable observation arrive? | [Encounter envelopes](reference/encounter-envelope.md) combine target motion, acquisition, decision, command and achieved-response timing. | Required response distance for supplied bounds and control states. | Accepted class margins and observation/whole-response reliability criteria still need evidence. |
| What happens after a command is unsafe or a capability is lost? | [Conceptual encounter continuation](reference/encounter-continuation.md) follows avoidance, powered recovery and drift in synthetic local corridors. | Conditional consequences and energy sensitivity for that fixture. | Conceptual polar, current-only drift and assumed maneuver/propulsion performance. |
| Can navigation-rule assessments guide an encounter? | [Mission rule assessment](mission-simulation.md#navigation-duties-in-the-local-replay) evaluates delivered tracks and supplied vessel/context facts. | Conditional permission and encounter behavior in bounded cases. | Vessel status, intent, channel context and achieved maneuvers are not demonstrated by supplied labels. |
| What can prevent the safety functions from working? | [Failure analysis](reliability.md#how-avoidance-can-fail) connects functional and concept-specific causes to qualitative fault trees. | A basis for choosing measurements and fault-injection trials. | No accepted failure rates, common-cause isolation or complete diagnostic coverage. |

## Read IC-01's results as one configuration

The [candidate results](results.md) identify IC-01's geometry, mass, equipment allowances and energy account. A solved sailing state is an operating point, not an observed voyage. The mission replay uses a bounded performance envelope from those states; behavior outside that envelope needs additional analysis or measurement.

The local integration includes ten completed courses, eight safely aborted encounter approaches and six casualty/end-of-exposure approaches. These outcomes belong to the [15 October integration record](../evidence/runs/2026-10-15-integrated-candidate/manifest.json), its synthetic reach and its declared capabilities. They do not establish full-course completion or safe recovery from every point on the river. The [current assessment](current-assessment.md) identifies which installation and environmental evidence is still missing.

The retained 440 Wh sizing reference has a different beam, mass and electronics allocation. Its small positive nominal energy margin cannot be transferred to IC-01 or used to credit an unmeasured sensing installation. The [energy account](energy.md) explains the separate configurations and the coupling between load, battery mass and passage duration.

## Compare observations, maneuvers and energy together

For the selected N1 mast node, the [single STM32WL33 experiment](../reviews/ais_rf/single/README.md) tests two simultaneous AIS bursts against noise, carrier errors, digitization and interference from a much stronger frame. Moving the tuning center protected the weaker signal from a simulated mirror image. At a 65 dB imbalance, even the shifted 12-bit model recovered at most two weak frames in 256 attempts per channel. The [streaming decoder test](../packages/n1/test_receiver.py) checks framing across buffer boundaries. In a separate [fixed-point replay](../reviews/ais_rf/node_replay.py), I tested 256 overlapping pairs per condition at 18 dB energy per bit relative to noise density. With three frequency hypotheses, the decoder recovered both payloads in 255 equal-power trials. With a 40 dB imbalance, it recovered 256 or 251 weak frames depending on the channel. At 65 dB it recovered none in either direction. The replay uses random payloads with position message identifiers, ±500 Hz carrier error, fixed gain and 12-bit quantization. Live gain changes and installed interference could change the result. The radio's actual dynamic range and the processor's ability to keep up remain unmeasured.

The [wing installation study](reference/sensing-configurations.md#can-the-antenna-and-both-radios-share-a-mast-board) compares 19 free-space wire models and checks two board orientations against the IC-01 outer profile. A 600 mm straight strip was less sensitive to tuning than the shorter wound option. Installed reception with the spar, wet skin, moving harness and nearby transmitters remains untested. The [counterpoise comparison](../reviews/ais_rf/counterpoise.md) adds 134 wire-grid cases and 37 openEMS field runs for the folded and separate radiators. The 150 mm folded assembly meets the proposed 1 dB relative screen at nominal values. Match bandwidth and the uncertain spring losses make bench tuning and over-the-air comparison necessary.

The [dual Si4362 benchmark study](reference/sensing-configurations.md#would-an-amplifier-compensate-for-a-short-antenna) compares a compact antenna, a longer mast installation and shared gain before the splitter. Its small-signal calculation estimates about 4.6 dB passive loss per channel. The encounter simulator still needs measured report losses and delays under interference before it can credit the receiver with timely detection.

A sensing hypothesis must identify the targets it can observe, the conditions, latency, error, dropouts and electrical demand. The controller receives those observations; independent simulated truth scores clearance and contact. Missing a target and passing it safely by chance are distinct outcomes.

The [conceptual perception experiment](../evidence/runs/2026-10-15-encounter-feasibility/manifest.json) includes 54 distance cases, 80 paired encounters and six casualty cases. It uses a synthetic corridor, conceptual sailing performance and allocated maneuver timing. The [continuation comparison](reference/encounter-continuation.md) follows casualties through powered recovery or drift. These studies expose unsupported capabilities and energy demands without selecting a sensor.

Scheduling, command delivery and maneuver completion have separate clocks. An observation arriving during an occupied maneuver can require more distance than one arriving when the boat is free to act. The [maneuver study](reference/maneuver-dynamics.md) also distinguishes elapsed time from achieved heading, speed and swept path. A finer numerical integration step must represent the same response assumptions.

The [physical sensing candidates](reference/sensing-configurations.md) and [acoustic comparison](reference/acoustic-sensing.md) identify installations to investigate. Their next inputs are synchronized measurements of usable tracks, missed targets, power, mass and thermal behavior. Those measurements can change the equipment choice, energy budget or admitted operating conditions.

## Carry recovery through the voyage

Recovery depends on position, current, casualty state and remaining usable energy. The [recovery propulsion trade](recovery-propulsion.md) supplies candidate capabilities; the mission assesses whether those capabilities can reach a suitable approach while preserving the required safety functions. Reaching a modeled water approach does not demonstrate shore retention or pickup.

IC-01's recovery path has its own allocated energy and backup functions, but separate model parts do not establish physical independence. Common water ingress, shared power or unavailable observations may defeat both sailing and recovery. Inverted observation, thrust, righting and restored control need configuration-specific tests.

The native [IC-01 demonstration](reference/model-runtime.md#run-the-named-integration-candidate) evaluates reserve against configured storage, standby, motor and essential loads. Route length, current and upright or inverted speed determine the conditional energy demand. Current at or above the assumed through-water speed removes upstream authority regardless of battery capacity. These are arithmetic and policy cases, not measured propulsion performance or approved shore approaches.

NR-01 uses the [team recovery allocation](../models/configurations/recovery-allocation.sysml). Its native supervisor latches a safety abort, requests team retrieval and attempts or queues an alert; it does not request onboard propulsion. Its main-bank budget protects a two-hour safety hold. That duration is an analysis assumption, not a demonstrated kayak arrival time. Crew, kayak capacity, access, locating the boat during a communications outage and weather/night limits still need an executable retrieval plan and trial evidence. The continuous onboard-recovery simulator does not predict kayak interception.

## Compare the open trades on common terms

The [planning study](../models/analyses/planning-study.sysml) asks whether moving-horizon reach planning and tactical maneuver feedback improve passage performance, and whether estimated-wave timing improves tack outcomes. Its [IC-01 and NR-01 profiles](../models/configurations/planning-study.sysml) keep configuration and recovery assumptions distinct. Graph search, MDP/belief planning, adaptive maneuver procedures and predictive tactics remain candidates. Compare them on paired scenarios and report completion/censoring, maneuver success, energy, clearance and target compute cost. No hierarchical-planner performance result is available; existing local guidance and bounded-rate turns are baselines, not evidence of swell-aware execution. See the [architecture](architecture.md#planning-reaches-and-executing-maneuvers) and [validation plan](validation-plan.md#planning-and-maneuver-evidence).

Soft sail, tail-controlled rigid wing and directly rotated fixed-camber wing remain equal development contenders for the Gorge mission. The wing geometry in a sizing case makes that calculation concrete; it does not supply comparative evidence for selecting the rig. The [rig trade](sail-trade.md) needs both-tack performance, trim energy, construction effort, durability and casualty behavior under comparable conditions.

Water and air recovery propulsion likewise need comparable installed thrust, demand, guarding, weed tolerance and inverted-operation evidence. A component advantage matters only if the resulting boat can carry it and use it through the voyage. I want each feasible alternative to face the same declared mission cases with its own mass, performance, energy and recovery capability.

## Establish what an analysis can support

An analysis definition and a configured run have different roles. The model's use
register identifies input exports, historical reviews, conditional physics screens,
rule assessments and evidence-readiness checks. Each declares its domain, excluded
interpretations and the evidence needed for further use. These declarations help
choose an investigation; they do not establish completed validation.

<details>
<summary>Analysis purposes, domains and limitations</summary>

```sysml-report BlueDogAnalysisDocuments::UseRegister
```

</details>

Before using a result, I need its actual configuration and inputs, suitable numerical
checks, relevant measurements, uncertainty and consequential sensitivities. Evidence
appropriate to a simple arithmetic check may be inadequate for a recovery safety
claim. A useful analysis can show that a candidate fails a criterion.

Archived CAD and aerodynamic data remain identified reference inputs. An old
solution can seed a new numerical solve, whose configuration and calculations must
still be current. Missing current results must be regenerated rather than silently
replaced with an archived design. Native execution records carry source, driver and
runtime fingerprints; their existence does not accept the resulting engineering claim.

## Keep assumptions visible when interpreting a result

The [environmental replays](reference/environmental-replays.md) illustrate why configuration identity matters. On the studied 1.4 m boat at 5 m/s reference wind, modeled downwind progress through the water is about 1.19 m/s with uniform wind and 0.66 m/s with the height-dependent profile. This is a sensitivity for that geometry, not IC-01's sailing prediction.

The bounded wave-performance study supplies 32 operating cases for regular waves 0.04 m high with a 3 s period. Its four Gorge replays stop at departure because their requested conditions lie outside that coverage. The [recorded summary](../evidence/runs/2026-10-13-wave-performance/summary.json) therefore supports a limited operating calculation, not a passage estimate.

For every result I need the named configuration, model inputs, environmental conditions, observed or predicted quantities and validity limits. Archive dates and source fingerprints identify those inputs. A completed calculation, a simulated outcome and a physical measurement answer different questions. The [measurement plan](validation-plan.md) turns the consequential uncertainties into the next experiments.
