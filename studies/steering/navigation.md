# Can the boat get back after collecting a sample?

**20 December 2026 · Onshore software study.** The [mission](../../models/science/mission.sysml) still withholds launch authority. I would resolve wind acquisition and the ability to recover a drifting boat first. The [service interval](physical-baseline.md) can only count deployments that maintain valid science and recovery margin. This short exercise qualifies neither.

## One reserved test

I fixed [60 inputs](holdout.json) before tuning and [froze the controller, scoring rule, sensor settings, model and configuration](first-freeze.json) before the first reserved run. All cases use the same simulated **SC-01-PV2-960-BLANK** configuration and chart, with one vessel per trial. Each of six launch sites has five separate draws each to the east and west. The 40 m objective is sent eight seconds after starting. Enter a 20 m disk, dwell continuously for five seconds, authorize return, then reach home within 3 m with protected energy. A successful score requires the estimator and an independent simulated position check. The pilot never sees the latter. An early refusal or a retrieval alert remains in the denominator.

| First disposition | Trials | Interpretation |
|---|---:|---|
| Never acquired at dispatch | 1 | At Koberg Beach, seed 17482884 made 25 attempts. Twenty-two failed the acoustic checks, two more failed at the receiver. No new solution armed the boat by eight seconds. |
| Retrieval before dispatch | 13 | Already inhibited by the time the objective arrived. Requests occurred 2.1–7.1 s after start. |
| Retrieval in transit | 32 | Objective accepted, then no reviewed maneuver remained. |
| Retrieval on return | 9 | Home leg requested. A request is insufficient to credit arrival. |
| Completed | 5 | Two at Eighteenmile Island, one at Mosier and two at Memaloose Island. Actual simulated endpoints were 2.59–2.75 m from home. |

The [per-trial records](nominal.csv) include the first loss, request time, validity, closest estimated and actual home distances, energy by branch, clearance and eligibility. **5 of 60** passed, against 60 required by the development screen. All 54 retrievals followed loss of timely wind at the first 100 ms control decision past 1 s age. Their median request was at 17.8 s. Requests after admission occurred from 8.7 to 124.9 s. In 40 cases the last query returned no capture, in 14 it produced no new solution. Forty-nine histories included rejections during wet conditions, 22 crossed the modeled acoustic incidence boundary. Those histories overlap. The controller latched the request and stopped commanding the drives. No remote receipt or rescue is implied. The aerodynamic section model reported 2,222.7 of 2,827.1 simulation seconds beyond its supported range. Even successes require better physical evidence.

The wind, waves and optical signal are synthetic. The three settings share a westward 0.18 m/s current, a 20°C input, nominal 600 W/m² irradiance and fixed sun azimuth and elevation. The chart package uses its own clock near 1800000000 UTC seconds. It carries no live gauge or measured weather. Each run is limited to 900 s. A 120 m departure preview can fall back to 80 or 50 m on the same chart. No fallback permits a route without chart coverage.

| Six-site software comparison | Eastward wind | Wind waves / swell | Rain index | Loaded | Blank |
|---|---:|---:|---:|---:|---:|
| Reserved Light | 3 m/s | 0.08 / 0.05 m | 0.15 | Excluded | 5/60 |
| Separate Light | 3 m/s | 0.08 / 0.05 m | 0.15 | 7/60 | 3/60 |
| Separate Dry calm | 3 m/s | 0.03 / 0.02 m | 0 | 58/60 | 53/60 |

The last two rows share the same 60 draw IDs, 4230–4289. The blank completed 3 of 30 eastbound approaches and none westbound in Light. Dry calm raised these to 29 and 24. Six wind losses and a turn failure remain. All draws share geometry and parameter assumptions. See the [compressed results](screen.csv.gz) and [controller summary](envelope.json) for the other environments. This matrix describes conditions actually simulated. It defines no safe operating envelope.

## Can the head supply corrected wind in time?

The [W1G timing study](head-fit.json) charges a 3-byte request and 60-byte individual-path reply in command mode. The original 32-byte assumption was 1.267 mJ per attempt. Additional serial time and a hypothetical 0.5 ms wake bring this to 1.388 mJ per attempt. Including 14 ms acquisition, 6 ms processing and 5.469 ms serial time gives 25.969 ms, leaving 74 ms within the nominal 100 ms delivery budget. A 300 ms estimate-age trigger normally yields a request every 400 ms. Allow at most three attempts per sliding second, separated by at least 200 ms. A missing reply can exhaust this allowance before a fresh estimate. At that cap and assumed 0.15 mW idle the head costs **4.315 mW**, within its 5 mW target. Idle, wake and processing time remain unmeasured. The broader 60 mW vessel allowance is separate.

The [software trial](../../projects/simulation/src/river/integrated.rs#L875) lets the motion correction use individual acoustic paths before rejecting a disagreeing pair. The real diagnostic protocol checks raw disagreement first. In an [output-inhibited replay](wet-bench.md), 240 of 246 model solutions also passed the wire check. Six failed. Their loss cannot be evaluated by simply subtracting six from a moving boat’s results. It can change retries, motion, later contamination and the next estimate.

I modeled [deposition](../../projects/simulation/src/river/sea.rs#L372) and [reception](../../projects/simulation/src/river/integrated.rs#L832) separately. At each 50 ms interval the spray rate combines overtopping, crest and one quarter of rain index, scaled by 0.4/s. Rain alone at 0.15 contributes 0.015/s and a background wetness of 0.027. A deposit adds 0.20–0.85, capped at full wetness. The nominal 6 s decay can triple at the modeled pooling angle. The wetness index has no calibrated link to rainfall or film thickness. Turning rain off leaves wave-driven deposits. Suppressing both spray and unrelated contaminants at once would confound the comparison.

At Hood River Bridge with the same 40 m east goal on eight starting draws per fit, Light gave 0/8 on each. Removing rain alone gave 0/8 loaded and 1/8 blank. Turning off spray gave 4/8 and 6/8. Turning off all fouling together gave 6/8 and 7/8. Dry calm gave 8/8 on each. The [single-vessel instrument histories](wet-control.json) retain timestamped diagnostic attempts. These experiments do not establish a physical failure rate.

## Home, leeway and the old marks

The controller uses a signed bearing to the remaining point, including after an overshoot. A sighted geographic return needs a valid chart, current level, protected energy and a route. Home is the surveyed synthetic origin of the local east/north frame. The receiver is displaced from the hull reference. The [onboard decision](../../libraries/autonomy/src/guidance.rs) adds the norm of the modeled displacement, about 0.257 m loaded and 0.249 m blank, a declared datum error and twice the position and age-propagated velocity uncertainty. A measured launch fix would also need its own bound. The dry example does not establish physical antenna location or survey accuracy.

On the Dry calm comparison, 113 attempted the return. Among 111 histories with a qualifying declaration, ignoring the antenna offset would give 11 false 3 m arrivals, up to 3.126 m. A retrospective rotation using synchronized estimated attitude and rate made none. The norm bound also made none and was about 0.2 s later at the median. The two corrections must never be added together. On separate changes in wetting and weather the norm still declared arrival at 3.032 m and 3.023 m true range. Both cases fail the independent score. I would check the antenna mount, attitude alignment, propagation delay and position error on rotated and reciprocal traverses before relying on any such margin.

## The older 55 m regression

This [reciprocal course](upwind.json) uses a synthetic straight reach with a 4 m mark tolerance. It cannot stand in for a BD02 chart, survey coverage, or the 3 m home rule. The uncharted fixture has no fallback authority in the [onboard integration](../../projects/vessel/avionics/controller/firmware/tests/signed.rs). The [station rehearsal](rehearsal.py) distinguishes accepting an authenticated request from being allowed to move.

| Eight outbound attempts | Outbound marks | Return marks | Actual final position ≤3 m | Outward seconds | Usable proxy readings |
|---|---:|---:|---:|---:|---:|
| Earlier provisioned comparison | 8 | 8 | 1 | 2,372.9 | 72 |
| Current provisioned fit | 8 | 7 | 0 | 2,137.1 | 44 |
| Current blank | 4 | 4 | 0 | 2,236.1 | 0 |
| Separate draws, provisioned | 6 | 6 | 0 | 2,135.4 | 36 |
| Separate draws, blank | 5 | 5 | 0 | 2,278.6 | 0 |

The [course records](controls.json.gz) keep the original and final host identities, individual outcomes, and earlier timing variants. The current [guidance](../../libraries/autonomy/src/guidance.rs) deliberately limits the change in arrival decision to a charted return. The final host reproduced the earlier development comparison at its 4 m benchmark, including failures. Loaded draw 4201 finished its outward leg, but the return forecast timed out. Blank draws 4203 and 4206 timed out, 4205 suffered a servo trip and 4208 reached shore. On separate draws 4218 timed out and 4221 tripped the loaded servo. Blank runs 4218 and 4221 timed out and 4222 failed the turn.

Comparing the same seven provisioned round trips, 4202–4208, total gross demand decreased from 7.904 to 7.276 Wh and net withdrawal from 3.284 to 3.020 Wh. Total leg time fell from 2,434.6 to 2,243.4 s, but the usable synthetic reading count fell from 59 to 44. The shorter result fails the required eight returns. No science energy efficiency can be inferred from the blank.

Draw 4208 last powered the boat at 35.6 s. It inhibited motion at 35.7 s, then drifted 105.1 m in net displacement before modeled contact at 179.36 s. At a slower request cadence another blank, draw 4203, drifted 90.5 m in 137.12 s after inhibition. This fixture had no chart-based operator call. A shorter drift projection or a reserve-energy allowance cannot demonstrate safe pickup.

## Cost of a timely decision

The earlier [cadence exercise](cadence.py) compared ordinary request intervals of 400, 600 and 800 ms, with the same diagnostic energy, retry ceiling and wind age limit. No alternate interval won reliably. At the initial 55 m marks all three returned 7/8 provisioned boats and 4, 7 and 6 blank boats. In the second block those counts became 8, 8 and 7 provisioned boats and 6 each with a blank. Both shorter intervals had a blank shoreline contact in the first block. At a normal 100 ms delivery time the earliest retry after one failed request can deliver at roughly 700, 900 or 1,100 ms after the prior capture, before considering budget or clock conflicts. The last misses the one-second bound. I retained 400 ms for these software tests. The diagnostic commands do not establish a continuous production interface.

The [direction comparison](controls.json.gz) records five seconds after dispatch on the Bridge draws, in m/s made good over ground toward the requested point. A negative westbound value means movement east, away from the request. The sample counts show which attempts retained a complete five-second interval. This start includes the initial turn.

| Current | Loaded east / west | Blank east / west |
|---|---|---|
| 0.18 m/s west | +0.39 (6), −0.09 (6) | +0.36 (5), −0.10 (4) |
| 0.18 m/s south | +0.54 (6), −0.26 (6) | +0.55 (6), −0.31 (6) |
| 0.18 m/s east | +0.68 (6), −0.46 (6) | +0.69 (6), −0.47 (6) |

Each cell has eight attempts. None of the 96 completed a round trip. Waiting longer to turn or sailing farther along the approach does not repair missing wind data. Report per-kilometre charge with each outcome. For an interrupted run, energy extends through the reported stop while the denominator counts sailed distance only through loss of authority.

For the separate six-site Light matrix I paired both fits through the earlier decision to stop, request help or finish. Those 60 pairs provided 1,560.9 seconds of shared exposure. The loaded boat used 5.235 Wh gross and 2.050 Wh net, including **4.336 Wh** for a 10 W lab operating through the entire interval. The blank used 0.810 Wh gross, including zero lab draw. Its modeled net withdrawal was zero to reporting precision. The full pack rejected 2.395 Wh under the imposed daylight. Motor and radio charges also changed, so simply subtracting the lab would not reproduce the blank.

Only three pairs both finished. The loaded member covered 144.90 m in aggregate and used 0.994 Wh gross, 0.364 Wh net. The blank covered 144.94 m and used 0.148 Wh gross, effectively zero net. Both arms reconciled service, drive, radio, pump, laboratory, conversion loss, panel contribution and rejected harvest against independent battery change within 0.000001 Wh. A short full-battery daytime trial cannot determine overnight endurance.

## Is there time to collect a disabled boat?

A [leak challenge](pickup.json) began at 12 s using a 350 mm² opening and a 200 mm² transfer path. The wet input trips at 2 mm and releases at 1 mm. The loaded fit saw first wet at 13.5 s. At 13.8 s it confirmed ingress, recorded the gap, requested help and inhibited motion. The blank saw wet at 17.6 s, dry at 17.9 s and wet again at 18.8 s. Confirmation and inhibition at 19.1 s follow the same 300 ms rule. Local delivery does not demonstrate operator receipt. No further science was credited.

The equivalent-compartment model first immersed the deck at 86.2 s loaded and 77.7 s with the blank. From the local request, that leaves 72.4 s and 58.6 s respectively until this calculation loses its basis. Net displacements were 19.5 m and 9.0 m. From the first wet contact the intervals are 72.7 s and 60.1 s. All later times to contact or shore are unknown. Section loads already exceed their supported range on these trajectories. No dynamic hull or pumping credit follows from the separate [static flooding and insert sensitivity](physical-baseline.md#which-boat-was-tested). There is no browser flood control.

I would insist on a restrained physical test with an independent pickup method. Time the alarm, link, recognition, travel and capture under both isolated and communicating failures. A nominal minute to reach the blank would already exceed the software interval to immersion. If the team cannot establish a tested margin with the worst movement, loss of communications, flooded list and loss of a flotation insert, restrict exposure to mechanically restrained tests. The energy allowance for two hours of assistance says nothing about time to capsize or ground.

## What the browser and native host agreed on

The [implementation comparison](parity.json) used the actual offline WebAssembly sailing code on the same trial inputs as the native pilot. I checked the release job contents and numerical tables independently, retaining the two different model fingerprints. Rebinding the release metadata changed no native reference frame. Both fits then received the identical goal at eight seconds. The 3,144 paired samples agreed on decision time, mode, observation validity, motion enable, phase and terminal cause. The largest coordinate difference was below 0.000001 m. This tests a deterministic solver with no wall clock or radio. The [station](release.md) tests real message handling separately.

| Hood River Bridge, draw 4201 | Loaded | Blank |
|---|---:|---:|
| Installed setting, 6.7 m/s east, 0.071 m waves and 0.068 m swell | Retrieval 27.5 s | Retrieval 11.1 s |
| Light, 3 m/s east | Retrieval 8.5 s | Retrieval 8.5 s |
| Dry calm, 3 m/s east | Returned 101.3 s | Returned 97.5 s |

In the [earlier Bridge experiment](../fleet/return-trials.json), only the estimate came as close as 5.14 m, with a late wind loss at 262.6 s. The earlier three trials all ended awaiting recovery, including the two flat-water cases. Requiring immediate retrieval under the current policy makes an earlier loss visible. In the current fixed high-wind replay, the passive extension remained unpowered to 900 s. Estimated time to rescue is unknown. Modeled net drift during that extension reached about 561 m loaded and 495 m with the blank. These are sensitivity cases without a pickup or independent environmental validation. The separate flat 3 m/s reference now finishes in 107.1 s and 111.0 s respectively.

## Is constant wetness the whole problem?

No. I varied the contribution of water on the acoustic paths and the order of the validity checks separately. The [paired draws](passive-pairs.json.gz) use development seeds 4230–4289, five draws in each direction at each of six sites. Each boat gets a 40 m goal east or west. Both fits see matching conditions, with the same 3 m/s eastward wind and 0.18 m/s westward current. These draws share sites and forcing. They add nothing to the registered first score.

| [Separate sensitivity](passive.json) | Loaded returns / 60 | Blank returns / 60 |
|---|---:|---:|
| Light, 0.08 m chop and 0.05 m swell, rain input 0.15 | 7 | 3 |
| Light, quarter wet-film contribution to echo and dropout | 32 | 29 |
| Light, zero wet-film contribution | 39 | 45 |
| Dry calm, 0.03 m chop and 0.02 m swell, no rain | 58 | 53 |
| Light with the early disagreement gate | 0 | 0 |
| Dry calm with the early gate | 0 | 0 |
| Light with zero film and the early gate | 0 | 0 |

A quarter of the film effect still left 38 stale-wind and 21 turn failures. With none, eight wind and 27 turn failures remained, plus one blank servo loss. Even that idealization leaves a recovery problem. Dry calm also reduces motion, so its improvement cannot be assigned to rain alone. In a separate [preventive trim comparison](controls.json.gz) on draws 4201–4208, the original setting produced ten returns from 64 comparisons across the two fits, two wind strengths and two sea states. Four earlier easing rules gave 10, 11, 10 and 10. The extra return at 0.16 radians was in Light with the blank. There was no high-wind gain to justify adopting that change.

The [wire comparison](wet-bench.md) explains the order effect. A diagnostic command to the W1G checks how far duplicate signed path velocities disagree **before** the pilot can compensate for motion or installation. The compensated model assumes it can see those paths. Six of its 246 solutions in eight fixed traces fail the earlier frame check. I repeated the closed loop with a raw limit of 0.4 m/s on the larger pair difference. There was no change to calibration or freshness thresholds.

In Dry calm all 120 requested wind recovery, from 4.7 to 56.1 s with a median of 30.9 s. The loaded Lyle Sandbar case 4288 requested it before dispatch at 8 s, so it also counts as a refused preview. The other 119 did so after accepting the goal, including 60 on return. In Light, 30 previews failed, 29 after a retrieval request. A further 89 wind retrievals and one stall followed acceptance. These early failures are why adding a water shield alone is unlikely to settle the issue.

### Which physical effect should I measure?

The [airflow table](../../libraries/autonomy/src/head_table.rs) approximates how the wing tip, central post and overhead reflector distort the four acoustic paths. The [local flow model](../../projects/vessel/assembly/analysis/head_flow.cpp) represents the 4 mm post with just 1.6 cells on a 2.5 mm grid. Its Reynolds number of about 145 uses the 56 mm reflector diameter. The [sampling and viscosity calculation](../../projects/vessel/assembly/analysis/head_flow.py) uses 48 midpoints per leg of each reflected path. I used the [retained means and scatter](../../projects/vessel/assembly/analysis/head_flow.json) at twelve directions and three elevations. The [acoustic model](../../libraries/autonomy/src/sonic.rs) interpolates within the table and limits its elevation input to ±20°. It also uses the nominal map for correction, which can mask actual installation errors. This is a smooth flow surrogate at a low Reynolds number. The installed wing, turbulent separation, surface water and higher wind speeds still need measurements. The [table check](path-effects.json) reproduces all 288 rounded coefficients. The retained surface and flow source match. The Python generator fingerprint differs, so the check establishes which table was used without claiming a new flow solution.

At zero elevation and 0° in the head frame the modeled velocities for 1 m/s apparent flow are 0.586, 0.824, 0.596 and 0.835 m/s. At nominal gain the 0.238 m/s difference alone would reach 0.4 m/s at about **1.68 m/s**. The finer 1.875 mm calculation puts that crossing at 1.47 m/s. At 90° the modeled difference drops to 0.068 m/s per m/s on the coarse grid and 0.099 on the fine grid. The speed is relative to the moving head. These are numerical sensitivities, with no experimental confidence interval or established onset speed.

I [instrumented a separate solver](acoustic.py) to compare the same timed shots, preserving the random draws. The [104 trajectories](paths.json.gz) include the first two draws per site, direction and fit in both weather cases plus the eight wire comparisons. The [checks](path_effects.py) repeat the pair arithmetic and bound the request schedule. I counted the shots **after the last good solution and before retrieval**. Of 141 Light and 144 Dry calm shots, 89 and 138 failed the raw difference despite clearing the other modeled acoustic tests.

| Change one term on those recorded shots | Light, differences cleared / new crossings | Dry calm, cleared / new |
|---|---:|---:|
| Give paired paths equal mean flow factors | 80 / 2 | 138 / 0 |
| Remove timing offsets between shots | 1 / 0 | 5 / 0 |
| Remove head rotation | 8 / 6 | 14 / 1 |
| Remove shear | 13 / 1 | 34 / 0 |
| Remove path noise | 1 / 0 | 2 / 0 |
| Remove base echo bias | 4 / 1 | 23 / 1 |
| Remove film effect | 20 / 0 | 0 / 0 |
| Remove timing quantization | 3 / 1 | 4 / 1 |

The unequal modeled mean flow along nominally redundant paths had the largest effect. These terms interact. Each change leaves all other terms in place and only rechecks the difference. The samples are correlated within a boat. No adjustment produced additional accepted solutions or changed the control inputs. Equalizing real echoes could hide a fault.

I would run the following paired test before changing the head, firmware or estimator.

1. Measure channel delay at zero flow with a common electronic timing reference, swap transmitter and receiver connections, and repeat at several temperatures. Preserve both travel times, trigger times, amplitudes, rejected echoes and diagnostic flags.
2. Repeat the same yaw sweep in 30° steps at level and ±20° using a calibrated independent wind reference. Include speeds on both sides of the predicted crossing and the operating range. Compare an isolated head to the wing installation, then vary the post or reflector gap on a fixture. A bias following an electronics channel suggests calibration. A difference rotating with the geometry and changing with the gap suggests local obstruction.
3. Repeat dry, under metered spray and while draining. Compare stationary and imposed roll, yaw and shaft motion in both directions with independent timestamps. Reverse shot order where the fixture permits it. A difference that reverses with timing or rotation under the same flow distinguishes sequential sampling from a steady flow bias.
4. Freeze any calibration and test separate unseen repeats, tracking disagreement, rejected runs, contiguous blind time, direction, speed and response against the [instrument objectives](../../models/science/hull.sysml). Keep the raw gate. If the receiver cannot supply valid paths within the freshness limit, require new physical evidence and a reviewed failure response before relying on the head.

### Would an unpowered alternative buy time?

The active pilot inhibits motion and latches a retrieval request when it has no reviewed option. I attached a [read-only observer](passive.rs) to a separate copy of the simulation. It screened six seconds of **unpowered** drift after a request in 0.1 s increments. The six seconds come from the projected sweep. They create no waiting authority. A possible return required fresh inputs, a clear scan, chart and level coverage, a protected energy margin and a fresh plan through the BD02 regional chart on a scratch copy, or a position already inside the guarded home disk. I left the live latch and outputs untouched.

All 110 Light wind retrievals initially passed the drift sweep. The largest modeled net movement in the interval was 5.24 m. Of 53 loaded cases, 42 regained timely wind and 41 showed a possible return, at a median 2.4 s. Of 57 blanks, 46 did both at a median 1.8 s. **60 of those 87 opportunities disappeared again** before the screen ended. Even the 120 Dry calm raw-gate cases showed brief openings. Nothing here proves that a maneuver could be completed.

The [18 fault interactions](passive.json) include delayed initial acquisition, a brief drop and a three-second outage at 12 s. The longer outage triggered retrieval at 12.7 s and a possible return 2.4 s later. Traffic prevented an immediate option when the wind returned. Restart retained the latch. A missing position, lost power authority, expired level or blocked sweep prevents taking credit for passive containment. I would require measured safe drift, traffic clearance and a sustained usable wind interval long enough for a measured turn before even proposing a degraded maneuver. No operational or browser command enables this observer.

## Why did the wing stop during an older upwind test?

The [combined wing test](../../projects/vessel/assembly/tests/test_beat.py) exercises the H1 worm-drive option and its two pilot assists on a **single uncharted 55 m leg**. It uses 5.5 m/s headwind, a 0.1 m/s opposing current, gusts, 0.12 m swell and crossing traffic. It is separate from draws 4201–4208, the fitted geared cartridges, and every BD02 trip. The older W1F comparison (template `37a0614c29c3ba44…`, solver `f02028ecd0faf119…`) finished draw 6523 at 214.2 s after four tacks, with seven proxy readings in four cells. Several inputs have changed since then. The difference cannot be attributed to the wind instrument alone.

I replayed the same course on the frozen host `0c20c931a4a378a8…` with the W1G profile, all draws 6521–6528. Only 6522 finished, at 241.5 s with four tacks and ten readings in four cells. The other seven tripped the **wing** progress monitor. All requested retrieval 100 ms after the trip. None hit a vessel or entered an exclusion. This comparison earns no science or return credit.

The table uses signed shaft angles in radians and simulated shaft speed in rad/s. The first angle and rate are snapshots 500 ms before the trip. The request reverses, then stays fixed in all five remaining 100 ms samples. The intermediate angle is 100 ms into this interval. Error is requested minus actual at the trip, in milliradians. The final pair is requested and achieved drive torque in N·m.

| Draw | Trip s | Request | Initial angle | At +100 ms | Trip angle | Initial → trip rate | Error | Torque |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 6521 | 73.8 | -0.458 → 0.150 | 0.1397 | 0.0786 | 0.1390 | -1.45 → 0.0637 | 10.60 | 0.131 / 0.131 |
| 6523 | 165.9 | 0.243 → -0.241 | -0.2350 | -0.1736 | -0.2319 | 1.45 → -0.0645 | -9.13 | -0.138 / -0.138 |
| 6524 | 89.7 | -0.343 → 0.131 | 0.1216 | 0.0604 | 0.1202 | -1.45 → 0.0638 | 10.33 | 0.134 / 0.134 |
| 6525 | 110.7 | -0.246 → 0.206 | 0.1958 | 0.1344 | 0.1951 | -1.45 → 0.0637 | 10.43 | 0.135 / 0.135 |
| 6526 | 113.5 | -0.766 → 0.070 | 0.0621 | -0.0008 | 0.0591 | -1.44 → 0.0635 | 10.54 | 0.129 / 0.129 |
| 6527 | 165.3 | 0.383 → -0.153 | -0.1453 | -0.0840 | -0.1429 | 1.45 → -0.0642 | -10.02 | -0.132 / -0.132 |
| 6528 | 7.0 | 0.526 → 0.815 | 0.8115 | 0.7579 | 0.8050 | -1.35 → 0.0704 | 9.56 | 0.324 / 0.324 |

The [watchdog](../../projects/simulation/src/river/worm.rs#L792) requires three counts of progress toward the demand from a fixed anchor within 500 ms. With the [14-bit output encoder](../../libraries/autonomy/src/drive_health.rs), this is about 1.15 mrad. Changing direction alone cannot reset the clock. The moving shaft initially carries 54–63 mrad farther **away** from the new target. It then reverses but is still on the wrong side of its starting position at the cutoff. The final error exceeds the 3 mrad active hold band in every case. The 12 mrad wake band does not apply to a drive already awake.

On draw 6523 the monitor trips at 165.9 s. The pilot requests recovery at 166.0 s and ends awaiting pickup at 181.0 s despite eight readings. Torque follows the demand at the trip, and the sampled frames show no voltage or current limit. The evidence supports a reversal and settling problem. These 100 ms snapshots cannot exclude shorter saturation or isolate every quantized reading. They show why the progress check can trip while the output is moving. They do not establish a seized gear or a safe reason to extend the timer.

For reproduction, use the test's combined arm with `trace=True` one seed at a time. Inspect `trace.frames[].worm` from 500 ms before `worm_health.tripMs` through the first trip and verify the signed errors against `metrics.worm.tripSample`. Before any powered trial I would reproduce those reversals with the proposed drive on a restrained bench. Synchronize phase current, output counts, position demand and feedback times. Include true obstruction, sensor loss and a successful crossing. Preserve the stop and its reporting deadline.

## Reproducing the comparisons

The [departure jobs](departure-inputs.json.gz), [first result](nominal.json), [individual operating points](screen.csv.gz) and [control ledger](controls.json.gz) retain the first score and earlier comparisons. Do not recapture departures or replace the registration or first results. For an independent replay, use a disposable copy, the pinned prepared model and the Linux toolchain in [the manifest](first-freeze.json). Use the locked release build of the native `river` binary at `$R` and check its SHA-256 against the manifest. A different executable or source needs a separate comparison record. The build scripts expect dependencies already cached.

```sh
for w in sensors directions replay challenges trim
do
    uv run python -m studies.steering.voyages "$w" --binary "$R"
done
uv run python -m studies.steering.validation geographic --binary "$R"
uv run python -m studies.steering.validation reciprocal --binary "$R"
uv run python -m studies.steering.cross_site --binary "$R" nominal calm
uv run python -m studies.steering.sensitivity
P=build/analysis/sea-trials/paired/observer
uv run python -m studies.steering.cross_site --binary "$P" nominal calm film-25 film-00 raw-wet raw-calm raw-00
uv run python -m studies.steering.observer --interactions
uv run python -m studies.steering.observer
uv run python -m studies.steering.acoustic build
uv run python -m studies.steering.acoustic capture
uv run python -m studies.steering.path_effects
```

The detached sources and binaries stay under the analysis directory. The [control collector](control_record.py) also used retained earlier runs, including earlier software timings. Current binaries cannot recreate those older observations. For the browser comparison after a matching site build use `uv run python -m studies.steering.parity build/site/fleet/sim --binary "$R"`. Browser presentation is outside the solver comparison.
