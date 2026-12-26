# Simulation studies and their limits

[Series guide](index.md) · Previous · [Simulating a campaign](mission-simulation.md)

Will the lab fit? Can the boat get to a scheduled visit and back? Can it steer efficiently while the instrument takes a reading? And what happens to the schedule over weeks of wind, current and interruptions? Each study answers only part of that story.

The [HAB and methane research study](ecological-sampling.md) uses literature and a bounded HAB dataset snapshot to identify sampling needs. Its methane extension compares mobile dissolved-gas maps, floating chambers and fixed stations, with no methane dataset reanalysis or numerical ranking. It is a qualitative scientific-system analysis, not an ecological simulation or evidence of a vessel payload's performance.

## How much does the chart change a sampling leg?

The [installed experiment in Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) opens on the selected simulated boat’s starting site, initially near the Hood River bridge. The [regional dataset](../evidence/course/hood-lyle/sources.json) combines NOAA electronic chart features, a US Geological Survey elevation model and aerial imagery from the National Agriculture Imagery Program. The six 50 m trial lines sample different parts of the reach toward Lyle. Each line starts in local charted water near its namesake. The bridge spans come from chart footprints. Their steelwork is illustrative. The charted drying areas near the Klickitat mouth give a reference outline for Lyle Sandbar. Today's exposed sand can differ with pool level and sediment.

The [offline package](../evidence/course/hood-lyle/columbia.json) spans seven NOAA cells. A directory of 120,558 tile addresses points to 60,505 stored tiles in a 2,254,064-byte file. Each available tile covers 64 by 64 metres at 2 m spacing. The full package belongs on external storage. The [target reader](../libraries/autonomy/src/region.rs) checks the approved identity and digest before loading a bounded set of tiles. The controller bench image uses 181,256 bytes of program text and 113,288 bytes of static memory against a 192 KiB working budget. I still need measured stack use, storage timing and energy on the actual board.

The six trial lines exercise local starts while a 16.85 km preview tests continuity across the reach. That preview crosses a fairway. It fails the 900-second mission screen before it can authorize a passage. The package has a synthetic clock and no qualified relationship to a live gauge. The [local station trial](architecture.md#what-if-the-cellular-link-disappears) added a small synthetic exclusion near Koberg Beach. The revised package closed 306 previously wet cells. I would still check the source survey, seasonal vegetation and level reference independently.

### How large are the waves in the chart trial?

The [six fleet starts](mission-simulation.md#why-do-waves-look-different-from-the-boat) can have different waves in the same wind. The river narrows at Stanley Rock and opens out near Mosier, as the [Oregon State Marine Board guide](https://www.oregon.gov/osmb/forms-library/Documents/Publications/Middle%20Columbia%20Boating%20Guide.pdf#page=12) describes. I separate short waves growing in the wind near each boat from waves arriving along the channel. A straight line west from a sheltered launch can hit the shore long before it reaches the source of the incoming waves.

For **Installed** and **Gorge blow** the [reach calculation](../projects/vessel/assembly/analysis/reach_waves.py) uses ten consecutive [NOAA hourly winds](https://www.ncei.noaa.gov/pub/data/noaa/isd-lite/) from The Dalles. The episodes end at 23 UTC on 16 June 2024 and 02 UTC on 12 August 2023. The last west winds were 6.7 and 10.8 m/s. I use the station as a regional proxy. In 61 directions I measure the uninterrupted water distance, or *fetch*, available for local growth. I limit growth by that distance and how long the wind has blown along it, using [Army Corps of Engineers guidance](https://www.publications.usace.army.mil/Portals/76/Users/182/86/2486/EM_1110-2-1420.pdf#page=214). The local peak period has a 1 s lower limit in the simulator.

For incoming waves I start near Spring Creek Hatchery, with about 8 km of fetch toward 252°. For **Installed** and **Gorge blow** I use the [configured reference periods](../models/configurations/gorge-waves.sysml) to scale the growth estimate for mature waves there. The paths to the launches follow 5.3 to 21.4 km of connected charted water. Each frequency travels at its own [group speed](https://swanmodel.sourceforge.io/online_doc/swantech/node11.html), adjusted for depth and an assumed 0.18 m/s westward current. Faster groups sample a more recent part of the wind history. Bends reduce the transmitted energy according to how much the directional spreads overlap. [Measurements in a narrow bay](https://journals.ametsoc.org/view/journals/phoc/40/1/2009jpo4220.1.xml) illustrate why wave direction matters. The bend losses here are assumptions.

**Swell** uses the August history with a 10 m/s west wind in the final hour. I calculate source height and period from fetch and wind duration at the departure time of each frequency. The Classic reference supplies spectral shape and spread only. The incoming and local peaks can overlap. At Mosier the incoming peak is shorter than the local one. Each pair below gives the incoming peak period relative to the water and the significant height at the launch. Travel time follows the group that supplies the peak in **Installed**.

| Fleet start | Installed · period / height | Travel time | Swell · period / height |
| --- | ---: | ---: | ---: |
| Hood River Bridge | 2.20 s / 0.134 m | 0.97 h | 1.89 s / 0.249 m |
| Koberg Beach | 2.12 s / 0.129 m | 1.53 h | 1.66 s / 0.193 m |
| Eighteenmile Island | 2.02 s / 0.121 m | 2.21 h | 1.63 s / 0.141 m |
| Mosier | 2.02 s / 0.123 m | 2.65 h | 1.35 s / 0.111 m |
| Memaloose Island | 1.88 s / 0.069 m | 3.76 h | 1.38 s / 0.089 m |
| Lyle Sandbar | 2.25 s / 0.030 m | 3.72 h | 1.34 s / 0.056 m |

The timing matters at Lyle. The incoming peak in **Installed** depends on wind almost four hours earlier. The stronger **Gorge blow** produced a higher incoming wave estimate there, 0.10 m, but a shorter 1.95 s period. Doubling the frequency resolution moved the 2.249 s estimate to 2.255 s. Halving the channel grid spacing instead gave 2.264 s. Those small numerical differences say little about the actual losses at a bend.

**Dry calm** and **Light** use the June wind history at the source and a local 3 m/s wind. The incoming peak comes from the unscaled growth estimate, from 1.31 s at Eighteenmile Island to 2.12 s at Lyle. In **Dry calm** I specify 0.03 m of local waves and 0.02 m of incoming waves at the boat. The combined significant height is about 0.036 m because the two independent trains add in variance. All named fleet cases leave the passing wake off. I have no local wave record to check these estimates against.

### Can the wing stay trimmed in a following sea?

For the [direct-wind comparison](../studies/steering/swell-trim.md) I [replayed an 80 m eastbound departure](../studies/steering/swell_trim.mjs) with the 960 mm installation, the compensated wind head and the **Swell** preset. The pilot had its route at launch. I used four wave and sensor draws per site, including the first six runs used during tuning. I [paired the 100 ms observations](../studies/steering/compare_trim.mjs) when both drives had permission to move, ending each comparison at the first stop of either boat.

Across 671 paired observations, the [motion correction and downwind trim](mission-simulation.md#how-do-the-wing-and-drives-respond-to-swell) reduced root mean square heel from 34.6° to 17.5°. Heel improved in 23 of 24 pairs. Commands jumping more than 90° in a single step fell from 31 to zero. The boats advanced a combined 74.5 m east over those shared intervals, compared with 53.0 m. The broadside wing operates outside the range of the calculated lift and drag tables, so the size of the gain remains uncertain.

**Neither controller finished a leg.** With the correction, 23 runs stopped on stale observations and one reached a model limit. In a separate fleet start, seven boats reached the tilt limit during the seven seconds in Hold, twelve could not accept the order and the other five lost fresh observations. The pilot cannot correct the trim while drive authority is absent.

### Can heel help when the wind head loses the flow?

In the [960 mm fleet trial](../models/configurations/gorge-waves.sysml), I keep the capture time of the last accepted wind vector. I project it onto the moving wing using measured attitude, angular velocity and boat speed. I also estimate the angle of the flow through the acoustic head. A sustained roll under an exposed wing supports a high-load indication. Heel alone cannot tell me wind direction or speed. A wave or a turn can also heel the hull.

I [replayed 48 eastbound Swell departures](../studies/steering/wind_integrity.mjs) with the compensated head, eight draws at each start. A separate run with the same seeds withdrew at the first missed one-second limit. The trial controller could [coast briefly with the drives off](mission-simulation.md#how-do-the-wing-and-drives-respond-to-swell). It checked the projected roll and pitch over the next 150 ms as well as the existing chart and traffic limits. I used these runs to develop the checks, including one case where the boat was rolling too fast to wait.

Twenty boats coasted through 23 gaps. Seven gaps on five boats ended with a usable reading and renewed steering. Across 210 coast samples taken 100 ms apart, keeping the old apparent angle gave 80.0° mean absolute error against simulated wind at the rig. Projecting the wind into the moving rig gave 4.5°. Mean absolute speed error fell from 1.37 to 0.54 m/s. The angle error still exceeded 5° on 65 samples and reached 23.3°. These correlated, selected samples cannot establish sensor accuracy.

**No boat finished.** Both versions ended with 45 stale stops and three tilt-domain stops. The extra time sometimes bought another clean reading. It did little for progress. Total eastward travel to the individual stops was 305 m with the estimate and 303 m with immediate withdrawal. These runs used the compensated acoustic paths. With the [serial head](#what-wind-does-the-wing-tip-see) I repeated the first 24 draws in each of the Behavioral and Firmware modes. In each set nine boats never received a drive grant. Only one of three coasts ended in renewed steering. None finished.

### What can motion tell me with W1G disconnected?

A gust and a passing wave can produce the same heel. I want to know how hard the air is turning the boat about its long axis. The [roll observer](../libraries/autonomy/src/roll.rs) uses the installed mass distribution, changes in rotation and acceleration measured over 0.3 seconds. It corrects for the sensor’s offset from the center of gravity. I used the way the boat rolls, heaves and turns to estimate how much of that motion comes from the water. The result is an estimate of sail torque in newton metres. Different combinations of wind and wing angle can give the same torque.

I [withheld every wind report](../studies/steering/roll_observer.mjs) during short simulated launches with the drives off. I varied wing angle, wind, waves and whether the lab was installed. I [fitted the coefficients](../studies/steering/roll_fit.py) at Hood River Bridge, Koberg Beach and Eighteenmile Island. At Mosier I rounded the 99th percentile of absolute error up to **5.5 N·m**. I mark estimates inside that range uncertain. Larger errors remain possible.

At Memaloose Island and Lyle Sandbar, 32 launches gave 1,227 overlapping measurement windows. Mean absolute error against the simulated sail torque fell from **1.34 N·m with heel alone to 1.04 N·m**. In Swell it fell from 1.56 to 1.37 N·m, with a worst error of 6.97 N·m. Before screening for wave motion, 40 estimates cleared the threshold. All 40 had the correct sign. None of the 360 windows with zero imposed wind cleared it. One estimate at the fitting sites cleared it in the wrong direction.

**A wave can still look like a gust.** In 24 additional Swell launches at zero or 12 m/s, the unscreened estimate exceeded 5.5 N·m in 68 of 852 windows. Six came from a single zero-wind launch at Memaloose Island. The estimated torque changed sign as the wave passed. I therefore withhold direction whenever the correction for vertical acceleration alone reaches half the threshold. I wait for a full 300 ms clear window so the reversal cannot immediately restore the indication. This also suppresses some genuine loads.

These are correlated samples from the simulator used for calibration. I used the comparisons to choose the method. The [display](mission-simulation.md#how-do-the-wing-and-drives-respond-to-swell) can show load while wind is missing. I would need independent load measurements during maneuvers and in crossing waves before using it to command the wing.

### Can better sensing and predictive control keep the boat sailing?

I repeated the same 80 m eastbound Swell departure at six sites with [ten combinations of sensing, launch and control](../studies/steering/stability.md). I held the site and random seed fixed across combinations. An ideal wind measurement at the moving rig lets me ask how often the boat would still stop if the head always returned a reading. In the supported launch, an ideal carriage keeps the moving hull level until steering is available, for at most two seconds.

The [pilot](../libraries/autonomy/src/stability.rs) considers 36 pairs of wing and rudder targets. It reduces the size of corrections in high apparent wind to keep the pilot from reversing its demands faster than the drives can respond. It estimates how soon the drives can reach the targets and predicts heel and heading over 0.6 s under two wind disturbances. It estimates the effect of a passing wave from changes in roll rate. The pilot now keeps predicting during a jibe. It uses the estimated turn rate, speed and the depth of the keel to predict how far the turn will heel the boat. It estimates how much rudder will be underwater after 0.3 s using installed trim, pitch, roll and vertical motion. It allows steering to recover gradually when the blade goes back underwater. The optional balance adds noise, bias and delay to the simulated sail torque. A real balance would also feel the moving rig.

**The standard pilot lost fresh wind at all six sites.** With ideal wind alone, four stops came from tilt and two from turning. The combined pilot uses compensated W1G, a backup head, launch support and the balance. With prediction through jibes it finished at Memaloose Island in **46 s**. The other five runs ended with two tilt stops, two incomplete turns and one recording timeout. Using the firmware estimator on W1G gave one incomplete turn and five tilt stops.

The combined pilot covered 174.5 m in total, up from 95.5 m when prediction stopped at a jibe. Three of six departures went farther. Koberg Beach accounted for 45.8 m of the gain and reached the one-minute cutoff without finishing. At Hood River the pilot kept the boat within the tilt limit for 20.5 s and still ended slightly west of the start. Across all six sites, the rudder spent 26% of enabled samples at or beyond 0.5 radians in either direction, up from 24%. A boat with the helm hard over can still lose the turn.

The combined pilot finished **six of 16** wind and wave cases. The earlier version finished four and the standard pilot finished none. At Hood River in a 10 m/s following wind, the two gains came at 0.25 m combined significant wave height and a 2 s incoming period. The boat finished with waves traveling east and at 45 degrees to the route. With waves from the side it reached 41.3 m and failed to finish the turn. The six successful runs never entered Jibe mode. The change in ordinary steering and trim matters here.

I also paired 15 starts at Hood River with the earlier pilot. In a small following sea with 0.10 m combined height and a 2 s incoming period, both pilots finished all three draws at 13 and 15 m/s. At 16 m/s each finished only one of three. At 10 m/s with 0.25 m waves the revised pilot missed an arrival the earlier one made. The revised pilot finished eight of the 15 compared with nine previously. I used ten starts for development and held back five. In those five the revised pilot finished two and the earlier one finished three. The extra finishes in the original screen have yet to repeat reliably.

Across 1,697 overlapping forecasts on the six combined starts, the estimated peak heel missed by 4.8 degrees on average. Assuming the drives held each target for the full 0.6 s gave 6.0 degrees on the same trajectories. At Eighteenmile the pilot still predicted 27.6 degrees before a roll to 71.2 degrees. In 565 jibe windows, mean absolute error in the fraction of rudder underwater fell from 10.7 to 10.3 percentage points. Over all windows it rose from 4.9 to 5.2 points. When the blade actually lost more than half its area in the water, both estimates often missed the event.

I measured displacement when each run stopped. That includes motion on the carriage and any drift. A single successful departure cannot establish an operating limit. I would measure the force at the blade and the response of each drive through slow turns, then repeat the [Swell trial](mission-simulation.md#how-do-the-wing-and-drives-respond-to-swell) with independently measured loads.

### Does more beam solve the steering problem?

On the installed reference, forcing the rudder fully underwater and suppressing ventilation still gave one arrival in six. Giving both drives instant response alone gave none. Applying both together gave five with the backup wind head and two with ideal wind. That interaction makes blade loading during a reversal a useful measurement. Idealized shafts earn no endurance credit.

The [compact study](../studies/steering/compact.md) compares seven beams and two rudder spans under a 1.20 m overall limit. I repeated six departures with a second wave draw for every geometry and both pilot settings. With power planning the widest hull and longer blade averaged 16 degrees of root-mean-square roll, down from 19 degrees on the narrowest hull with that blade. It finished once in twelve attempts. The 505 mm beam with the shorter blade finished at two different sites.

Across 168 matched pairs, limiting predicted drive power reduced simulated mean drive demand from 1.32 to 0.79 W. Arrivals fell from 15 to 14. Servo stops fell from 29 to 13, but incomplete turns rose from 36 to 49. I would test a short allowance for simultaneous corrections during the turn before adopting this limit. The [energy replay](energy.md#how-much-extra-power-can-the-lab-use) charges the measured duty against the scheduled service profile.

### Does a smaller wing help in Swell?

I compared [54 combinations of hull, blade and wing](../studies/steering/reach.md) at Mosier and Lyle Sandbar. Each boat sailed the same 80 m leg with a 150-second limit. The experimental pilot predicts how much thrust it will retain through a turn. It can start unloading the wing before the next roll peak and can aim 20 degrees either side of downwind.

| Wing area | 4 m/s, 6 cm waves | 7 m/s, 14 cm waves | 10 m/s, local Swell |
| --- | ---: | ---: | ---: |
| 0.24 m² | 0 of 36 | 36 of 36 | 12 of 36 |
| 0.28 m² | 15 of 36 | 36 of 36 | 10 of 36 |
| 0.32 m² | 35 of 36 | 35 of 36 | 4 of 36 |

The light-air problem was usually time. Of 58 incomplete crossings, 57 reached the deadline. In Swell, 55 of the 82 failures were unfinished turns. An aggregate score would obscure the cost of taking sail off in light air.

The two leading boats both had a 530 mm beam, a 200 mm blade and the mast 165 mm forward of midships. The 0.28 m² wing finished five of six departures, including both Swell runs. When I changed the draw and used all six sites, the same reach strategy finished **zero of six** in Swell. Keeping thrust prediction and early unloading but allowing a direct course finished **three of six**. In light air the same switch raised arrivals from two to five. I would test a reach only when predicted progress pays for the extra distance and the next jibe.

### Can feathering extend the downwind envelope?

I [kept the 0.28 m² wing and the course fixed](../studies/steering/continuous.md). The new pilot rotates the wing to manage side force and preserve steering speed. It finished 14 of 24 development runs in local Swell at 10 m/s, compared with ten for the earlier pilot. On new draws that advantage disappeared.

| Wind | Local wave height | Earlier pilot | Continuous feathering |
| --- | --- | ---: | ---: |
| 10 m/s | 62.5% | 12 of 12 | 12 of 12 |
| 10 m/s | 75% | 10 of 12 | 11 of 12 |
| 10 m/s | 81.25% | 8 of 12 | 8 of 12 |
| 10 m/s | 87.5% | 10 of 12 | 10 of 12 |
| 10 m/s | 100% | 5 of 12 | 3 of 12 |
| 12 m/s | 100% | 2 of 12 | 0 of 12 |

For that comparison I used five arrivals at six sites on each draw as a screening rule. At 75% continuous feathering met that screen. At 87.5% only the earlier pilot did, with five on both draws against four and six. At full height the wing absorbed energy from roll on average but added more energy to yaw.

I then [limited the predicted energy the sail could add to a turn](../studies/steering/yaw.md) and allowed time for both drives to reverse. At 10 m/s and 81.25% of local height this pilot finished six and five, then five and five on the repeat. It was the only pilot to meet the screen on all four draws at this height. Yet it missed at 75% on one draw. I cannot assign a single limiting height.

At full height on the repeat draws, the yaw limit reduced average sail power into yaw from 0.153 to 0.088 W at 10 m/s and from 0.268 to 0.028 W at 12 m/s. Finishes fell from six to five and from four to three respectively. At 12 m/s the boat spent half the time below the 0.65 m/s steering target. Better control of a turn did not guarantee enough speed to steer.

### What happens when the antenna moves in a turn?

The receiver reports motion at its antenna. When the boat heels, that point moves even if the center of gravity stays put. I [corrected the navigation filter and required a minimum predicted steering speed](../studies/steering/steerage.md). If the boat starts below 0.65 m/s, the pilot tries to restore that speed within 600 ms. When every available angle misses the target, the pilot also considers heading and heel in choosing a recovery.

On two unused wave draws across five settings, the combined pilot finished 36 of 60 versus 27 for the yaw pilot. The root-mean-square horizontal position error fell from 0.47 to 0.11 m. Time below steering speed fell from 32.0% to 29.4%. Testing the changes separately at 10 m/s in full Swell showed a clear navigation improvement. Each of the four pilot variants finished five of those 12 legs.

At 10 m/s and 75% wave height the combined pilot finished all 12 on the unused draws, but it missed the screen on an earlier draw. At 81.25% both pilots finished five and four on the unused draws. At full height the combined pilot improved from 14 to 21 finishes across all 36 departures. Only one draw reached the required five of six. At 12 m/s in full Swell finishes fell from four of 36 to two, so I cannot extend the wind limit either.

### How much does the time limit matter?

I [kept the same departures and varied the clocks](../studies/steering/time-limits.md). The original 150-second figure is the time I stopped recording. The fixed pilot separately requests recovery if a turn lasts more than 18 seconds. The first clock can hide a slow arrival. Changing the second asks the boat to continue steering in a situation where it would normally stop.

| Recording window | Arrivals | Recorded stops | Still open |
| --- | ---: | ---: | ---: |
| 150 s | 154 | 88 | 10 |
| 300 s | 162 | 90 | 0 |

At 10 m/s in full Swell, two more boats finished with the extra time, bringing the total to 23 of 36. At 12 m/s in full Swell there were no extra finishes. I also tried a 36-second turn allowance in an isolated simulation. With both windows doubled, 168 of 252 arrived. That comparison gave every turn the same extra time, even if the heading error grew.

### Does more turn time buy control?

I [compared the same pilot with two turn clocks](../studies/steering/progress.md). Both had 300 seconds of recording. After 18 seconds the experimental pilot could earn four more seconds by closing at least 4.6 degrees of heading error over the preceding four seconds. Each extension required another improvement, valid observations and continuing chart and energy clearance. The absolute limit was 36 seconds.

On the original 252 departures the pilot completed four of 13 extended turns. Two boats arrived and two later stopped for a drive fault. Arrivals rose from 162 to 164. The boat gained 29 seconds in control over 146 additional seconds underway. Its share of time in control slid from 55.8% to 55.5%.

I also tested two new wave draws at five settings, adding 60 departures. I measured time tracking the commanded heading within 13.2 degrees with steering speed of at least 0.65 m/s through the water, heel within 20 degrees and the drives enabled. Recovery means regaining all those conditions for a second after a sustained loss. The table includes both the original and new draws with the progress-aware pilot.

| Wind and waves | Legs | In control | East m/s | Recovered | Stops | Knockdowns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 m/s, 75% | 48 | 69.8% | 1.15 | 76/80 | 2 | 0 |
| 10 m/s, 81.25% | 48 | 58.0% | 0.98 | 81/94 | 8 | 1 |
| 10 m/s, 87.5% | 48 | 49.1% | 0.84 | 118/131 | 10 | 0 |
| 10 m/s, full | 48 | 42.1% | 0.74 | 106/128 | 20 | 5 |
| 12 m/s, full | 48 | 28.9% | 0.65 | 25/58 | 44 | 10 |

The pilot completed four of 11 extended maneuvers on the new draws, bringing arrivals from 33 to 36 of 60. Across all eight draws at 10 m/s and 75% wave height, the boat finished 46 of 48 legs, with at least five of six on each draw. At 81.25% one draw produced only three arrivals. At full height, heading tracked the command for just 43.5% of the time even though heel was in bounds for 83.3%. At 12 m/s and full height there were 17 servo stops and ten knockdowns. I would use 75% as a repeatable reference for the next simulation. I see no basis for raising an operating limit.

I counted a knockdown when the simulated tilt first crossed 1.1 radians. The earlier batch recorder sometimes reported a different stop after that event. The two clocks produced the same 26 knockdowns over all 312 departures. Safety events, exposure and progress together explain more than finishes alone.

### Can the wing save a turn before the rudder loses its grip?

I [compared sail assistance with the progress-aware pilot](../studies/steering/assist.md) on 372 matched departures, including 60 new ones. Both pilots could use the same control time and energy. The assisted pilot forecast how much turning moment the rudder could supply as the boat slowed, pitched or reversed the helm. It could use the wing to cover a shortfall, even before the boat slowed below 0.65 m/s.

The new pilot stopped for 42 unfinished turns instead of 50. It held control for 53.5% of observed time, essentially unchanged, and used 0.93 drive joules per eastward metre against 0.97. It recovered from 82.1% of sustained losses against 82.6%. The safety cost was larger. It avoided 15 knockdowns on the same departures and introduced 23 others, taking the total from 30 to 38.

At 10 m/s and 81.25% of local wave height, time in control rose from 58.8% to 60.6%. At full height it fell from 41.5% to 36.4%, and knockdowns rose from six to ten in 60 departures. At 12 m/s in full waves, both pilots arrived seven times in 60. The simulated wing moment pointed in the requested direction on only 55% of comparisons. The pilot can change commands during the forecast, so I still need a separate check of the load model.

I then projected the measured slowdown and used a less favorable estimate of rudder immersion. I repeated 60 boundary cases and added 60 new ones. The [revised forecast](../studies/steering/assist.md#did-earlier-warning-help) reduced turn stops from 21 to 12. Servo faults rose from six to 11 and knockdowns from eight to ten. Both pilots reached the mark 82 times. At 10 m/s and 75% wave height the revised pilot finished all 24 legs. At 81.25% it finished 22, the same as the previous pilot, while time in control fell from 63.8% to 57.0%. Those results keep 75% as my reference for the next simulation.

### Can the pilot predict the turning moment?

I [held the sail and rudder targets on a copy of the boat](../studies/steering/moments.md) while the original continued steering. This let me separate errors in the force estimate from errors in how far the shafts moved. The pilot accounts for the moving stern, limited rudder lift and torque about the wing shaft. On two fresh wave draws, its average error at 600 milliseconds fell from 0.79 to 0.70 N·m for the wing and from 1.09 to 0.92 N·m for the rudder. At that point the simulated wing load had changed by 0.57 N·m on average because the pilot kept issuing commands. The effect of the remaining distance between target and achieved wing angle was only 0.05 N·m.

Better predictions did not extend the range of controllable swell. On 492 matched departures, time in control fell from 52.4% to 47.2% and eastward speed from 0.845 to 0.761 m/s. Recovery changed little. Turn stops fell from 71 to 62, but knockdowns rose from 39 to 57. The two fresh draws alone gave seven more arrivals and the same five knockdowns per pilot. At 10 m/s and 75% of local wave height, the new forecast still finished at least five of six legs on all 14 draws. It also introduced two knockdowns. I would keep the progress-aware pilot as my reference.

I then restricted the new forecast to command selection when the rudder was expected to fall short. Across the 120 common boundary departures, both the restricted and progress-aware pilots held control for 49.5% of the time with eight knockdowns each. The restricted version used about 5% less drive energy per metre, but recovered less often. I want to check whether the pilot can consistently choose the better of two sail settings when more turning force also increases heel.

### How does the Hatchery reference compare?

I used the [Hood River foil simulator](https://usedwatersports.com/downwind-sim/hood-river/) as a separate high-wave benchmark. Its [published JavaScript](https://usedwatersports.com/downwind-sim/hood-river/assets/index-CFMXxsyn.js) uses a JONSWAP wind-wave spectrum. Significant height here means four times the standard deviation of the linear surface. The peak factor γ controls how tightly energy concentrates near the peak period. Frequency limits are multiples of the peak frequency.

| Reference case | Wind / opposing current (m/s) | Significant height | Peak period | γ | Angular spread at peak | Frequency band |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Marginal | 9.3 / 0.60 | 0.95 m | 2.9 s | 2.5 | 20° | 0.80–1.50 |
| Classic | 12.9 / 0.85 | 1.30 m | 3.2 s | 3.0 | 17° | 0.78–1.45 |
| Extreme | 17.0 / 1.30 | 1.65 m | 3.6 s | 3.3 | 15° | 0.80–1.35 |

For each reference the [sailing model](../projects/simulation/src/river/world.rs) draws 16 primary waves, one per frequency interval. Energy accounts for the width of each interval. The spread of headings grows with the square root of frequency relative to the peak. Pairs of waves add a smaller contribution that sharpens and tilts the crests. These contributions follow the original phases and affect both the visible water and the motion calculation. I keep the specified significant height on the linear waves. Neither the modeled water motion nor the visual foam establishes breaking loads. The three references stay outside mission release. Ordinary trials retain the 0.60 m combined linear limit.

I sampled the [packaged waves at a fixed point](../studies/steering/wave_periods.mjs) for twelve draws per reference, with and without the crest correction. Each record spans 256 seconds at eight samples per second. Averaging the spectra of overlapping 64-second intervals gave dominant periods of **3.20, 3.76 and 4.57 s** at the bank, in table order. Classic ranged from 3.56 to 4.00 s across draws. The theoretical 3.85 s for one crest direction falls inside that range. The frequency bins are 1/64 Hz apart.

For Classic, the linear waves have exactly the energy prescribed by the 1.30 m input. The finite records gave 1.28 m by the same four-standard-deviation measure, rising to 1.31 m with sharper crests. The change mattered more to vertical water acceleration. Its root mean square rose from 1.45 to 1.92 m/s². That is a calculation of water motion at mean surface level. Measuring the [boat’s response](validation-plan.md#how-would-i-check-the-gorge-model) is a separate test.

### What did the separate chart comparisons show?

The earlier **Gorge breeze** comparison uses a [single NOAA chart window](../evidence/course/2026-10-11/sources.json) near 45.694785° N, 121.682784° W. Of 3,072 two-metre cells, 1,076 were dry and 1,996 had lower depth bounds of 1.8 or 3.6 m. I tested a shoreline shifted 3 m west and 2 m north, a 25 cm depth reduction, a 15 cm stage overestimate and unreported vegetation. The true errors and local gauge transfer remain unknown.

That [single-chart calculation](../projects/vessel/assembly/analysis/gorge.py) uses two successive hours of wind and three straight fetches. Water extends 8.66 km west but only 2.73 and 1.81 km ten degrees either side. With equal variance weights on the central and flanking estimates, the two wind episodes gave combined heights of 0.25 and 0.42 m and longer periods of 2.42 and 2.88 s. Those numbers belong to that chart and [growth law](https://personalpages.manchester.ac.uk/staff/david.d.apsley/lectures/hydraulics3/WavesStatistics.pdf#page=15).

**Hatchery sets** uses a separate chart 115 m south of the [Spring Creek Hatchery park marker](https://wa.gov/parks/spring-creek-hatchery-state-park). The longest of three tested fetches spans 7.40 km toward 250°. The 04 UTC wind on 20 July 2021 was 12.9 m/s after 13.4 m/s. The two peaks are 2.09 and 2.89 s, crossing at 10°, with 0.49 m combined height, 5.4 m depth and 0.40 m/s of assumed opposing flow.

In the earlier PV2 study I compared four pilots and four matched seeds per mode over a 50 m eastbound leg. In the breeze, ordinary guidance finished clear in 16 of 16 cases and chart guidance in 12 of 16, with four maneuver vetoes. The shifted chart gave the same counts. Both modes encountered the hidden vegetation on all 16 attempts. On both Hatchery maps all attempts with the wind-based forcing left the boat model's validity range. In another 96 runs with the earlier linear reference spectra the release check refused all three configurations. The marginal case ended with 24 waits for assistance and eight model-limit stops. All 64 classic and extreme attempts left the model range. These stops cannot predict capsizing or survival.

I compared the [PV1 installation with and without geographic guidance](../projects/vessel/assembly/analysis/geographic.md) on 13 synthetic reaches. Each pair used the same pilot, weather, hazards and seed. Eight seeds and four pilots gave 416 pairs. These are deliberately difficult short legs. The proportions describe this experiment and cannot predict the probability of a river accident. I ran the challenge even when the geographic screen would have withheld release.

| PV1 challenge | Original finishes clear of hazards | With geographic guidance |
| --- | ---: | ---: |
| Open water | 32/32 | 32/32 |
| Mapped sandbar, island and vegetation | 0/96 | 96/96 |
| Falling level | 0/32 | 30/32 |
| Expired report with a low-water fallback | 0/32 | 32/32 |
| Traffic crossing beside vegetation | 0/32 | 32/32 |
| Chart gap | 0/32 | 32/32 |
| Shoal missing from otherwise clear chart | 0/32 | 0/32 |
| Prohibited crossing and lost navigation | 0/64 | 0/64 |
| Current preventing the return | 32/32 | 0/32 |
| Upwind beside a bank | 31/32 | 32/32 |

A finish requires reaching the station without grounding, crossing an exclusion, encountering vegetation or hitting traffic. The current case illustrates why this score alone can mislead. All 32 original runs arrived at the station. The geographic planner rejected the route because it could not establish a way home. In the prohibited crossing it also withheld permission. When a chart incorrectly reported deep water over a shoal, both arms grounded on every attempt.

Across that matrix, recorded groundings fell from 192 to 32 and vegetation contacts from 64 to zero. Mean net battery use rose from 0.101 to 0.129 Wh per attempt. The successful detours cost energy and the original boat often stopped early on contact. Counting energy from every attempt against valid simulated readings on clear finishes gave 74.6 and 17.1 mWh per reading respectively. Many scenarios share the same geometry and seeds. These readings have no matched reference or recovery credit.

In a separate release check on seed 1, the open-water boat completed both legs. The planner withheld the prohibited and adverse-current routes. The sandbar looked passable on the chart, but one of four independent return forecasts needed retrieval. SC-006 withheld that departure too. This is why a successful outward simulation cannot establish that a sampling mission is feasible.

Upwind, the controller starts a tack earlier when the bank leaves too little room to turn. Only the selective sampling policy obtained valid readings in these eight seeds per pilot. It collected 78 readings on eight clear finishes, compared with 59 on seven for the same policy without geographic guidance. Including the interrupted attempt, net battery energy per such reading fell from 68.3 to 55.9 mWh. I would repeat this comparison on independent reaches and winds before changing the sampling policy. The same seeds informed the tack adjustment.

### Which rig would I test in the Gorge?

The [960 mm interchangeable rig](../projects/vessel/assembly/candidates/reference/cad/README.md#interchangeable-gorge-trial) is my ordinary trial candidate. The 1,200 mm reference remains a numerical control. In the [matched comparison](../projects/vessel/assembly/analysis/fixtures/sea/load-cases.json) I held chord, total rig mass, K1 hull, PV2 panels, S1 planetary drive and stall protection fixed. The current manufacturing fit has a different mass and trim. The shorter wing has 0.32 m² of sail. I lowered the spar and W1G together and used the chord orientation from the assembly to cast the moving solar shadow.

The [trial configuration](../models/science/hull.sysml) uses the exterior of the assembled hull, keel and steering surfaces for buoyancy. Water can collect and drain, foils can lose lift after leaving the water and a submerged rig displaces water and resists motion. The waves retain the station and fetch assumptions above. I added crest sharpening, opposing flow, depth-dependent current, spatial gusts and a synthetic crossing wake. Launch attitude follows the wave phase. These effects have yet to be measured locally.

I ranked three spans and four control settings on four matched seeds per course. First I counted finishes clear of hazards with reserve intact, then tilt and stall trips, valid synthetic readings and battery withdrawal. The [ranking and checks](../studies/sailing/gorge.json) distinguish those seeds from eight fresh draws per case. Each pilot saw the same forcing for a given seed. A full-height run with the earlier physics produced 79 readings on eight upwind legs. With the new loads, [wind estimation](#what-wind-does-the-wing-tip-see), gust relief and fouling, that became five. Even the direction of a benefit can depend on the model.

I checked a 55 m upwind line in 5.5 m/s wind, a 0.12 m swell and crossing traffic. I applied a separate energy and headway decision before each leg, carrying charge and fouling through the turn. I crossed the two spans and hold times to separate their effects. All four combinations brought all eight boats home. Section counts give each section at most one credit per outward pass. Energy includes both legs.

| Wing, sampling hold / cycle | Readings | Sections of 48 | Mean round trip | Gross draw | Solar input | Net battery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,200 mm, 6 / 14 s | 5 | 5 | 269 s | 6.925 Wh | 3.892 Wh | 3.033 Wh |
| 1,200 mm, 8 / 16 s | 4 | 4 | 269 s | 6.919 Wh | 3.895 Wh | 3.025 Wh |
| 960 mm, 6 / 14 s | 92 | 31 | 284 s | 7.348 Wh | 4.509 Wh | 2.839 Wh |
| 960 mm, 8 / 16 s | 108 | 32 | 301 s | 7.803 Wh | 4.794 Wh | 3.009 Wh |

The shorter wing accounts for most of the gain. I would use the longer hold for repeated readings and keep the shorter hold available for low charge. At 8 seconds, the four middle sections yielded data on every pass. Neither endpoint did. The lab consumed 6.692 Wh and the drives 0.232 Wh across those eight trips. Extra sunlight during the longer passages offset the increase in gross demand. Net withdrawal fell just 0.8% relative to the full-height reference. Holding the recorded trajectories and loads fixed, a 2.7% reduction in solar input to both boats would erase that margin. The shorter hold on the 960 mm rig could tolerate a 31% reduction on the same basis. I would budget for the higher gross demand until shadow and charging measurements support the credit.

On the [single-leg draws](../studies/sailing/gorge.csv), both rigs completed eight clear runs. The shorter rig yielded 279 readings against 294. On **Gorge breeze** the selective pilot improved from one to five clear finishes out of eight. Damped steering finished six on the shorter rig, but yielded only one reading across the eight upwind attempts. The optimized selective pilot spent about 70% of its upwind time outside the supported aerodynamic range. I need measured forces for the shorter aspect ratio before I can rely on this ranking.

I also [replayed the 16 upwind legs in the browser solver](../studies/sailing/gorge-web.json). At full height the native and browser totals were five and two readings. With the 960 mm wing they were 108 and 104. These are single legs without a return. On seed 4203 the starting water heights differed by less than a trillionth of a meter. By 80.6 seconds rudder commands differed slightly. At 125.1 seconds one boat was tacking while the other was still sailing. The directional result survived this test. Exact reading counts depend on the executable and the feedback trajectory.

Neither rig finished a 25-second Hatchery challenge. In **Hatchery sets**, the full-height rig crossed the 63° tilt threshold eight times in eight trials and the shorter rig seven times. The other attempt requested assistance. That threshold stops steering. A diagnostic run can continue to record inversion and recovery. It cannot earn mission credit. The threshold does not predict a capsize. On four shorter-duration checks, increasing the hull integration from 405 to 1,007 cells changed the number of tilt trips from four to three. In **Hatchery classic**, all four tripped within 4.13 seconds and changing the time step from 10 to 5 milliseconds shifted each first trip by at most 10 milliseconds.

The independent static calculation gives a righting arm at 20° heel of 11.3 mm with the tall wing and 13.6 mm with the shorter wing. With a fully sealed rig the calculation found no stable pitch solution from 130° through inversion on the sampled grid. None of six inverted full-height launches in the classic case returned below 20° for two seconds. Self-righting remains open.

Spray and persistent wetting interrupted wind observations. Vegetation added drag and steering load after contact and could shed gradually. A separate surface film attenuated the lab signal and dirt reduced charging. Every hidden weed encounter disqualified the pass even when the boat reached the finish. The combined low-charge and weed cases all requested assistance. I have no field frequencies for these events. The [repeat procedure](../projects/vessel/assembly/analysis/README.md#repeat-the-gorge-comparison) preserves the assumptions for a future comparison with measurements.

### What happens after the pilot stops?

A steering trip ends the usable trial. I can still follow the passive roll to ask whether a different rig would help after that trip. The [shoulder-float study](../studies/sailing/storm.md) contains 608 simulated attempts including design screening, ordinary service, stress comparisons, sensitivity checks and passive starts. The matched stress subset uses eight common seeds per condition and a 25-second exposure. The table uses the same revised hydrodynamics for all three configurations.

| Knockdowns in eight attempts | 960 mm | 720 mm | 720 mm with shoulders |
| --- | ---: | ---: | ---: |
| Hatchery sets | 5 | 1 | 1 |
| Marginal | 2 | 0 | 0 |
| Classic | 8 | 5 | 1 |
| Extreme | 8 | 6 | 3 |

The two 50 × 70 mm shoulders improved the calculated 20° righting arm of the 720 mm wing from 15.9 to 28.5 mm. Wider floats could trap the boat upside down. At 178° without retained wing air, only 2.24 mm of righting arm remained with the selected pair. I would start with a restrained inversion test. Neither this calculation nor the knockdown count demonstrates recovery at the new [manufacturing weight](../projects/vessel/assembly/candidates/reference/cad/README.md).

**No stress run earned a valid observation.** Every marginal, classic and extreme run with shoulders crossed the operating limit. Refining the time step and wet-volume calculation moved one peak by 4.39°. Removing the assumed incident pressure gradient changed some peaks by more than 12°. A longer classic exposure produced an additional knockdown. These differences are large enough to require measured wave and motion records before setting an operating limit.

## What happens when the equipment sails together?

I tried the [SC-01-I1 installation](../projects/vessel/assembly/analysis/integrated.md) in a synthetic reach with swell. Its 20.99 kg loading includes the K1 joint changes and deck solar. The hull, instrument mounting and paired drives share a clock and battery. One matched weather draw (seed 6521) tests the logic. It gives no estimate of reliability.

| Encounter | Outward result | Return result |
| --- | --- | --- |
| Clear | 35 usable synthetic readings, 0.139 Wh net draw | Finished, 0.091 Wh |
| Crossing vessel | 8.2 m closest separation, five readings, 0.109 Wh | Finished, 0.091 Wh |
| Two transmitting vessels | 8.2 m closest separation, four readings, 0.111 Wh | Finished, 0.091 Wh |
| Upwind | Servo retrieval request at 43.6 s, no usable readings | No return leg |
| Receiver restart or loss of watch | Retrieval request at 8 s | No return leg |
| Low battery or absent watch before departure | Departure withheld | No return leg |

On the clear outward leg, the laboratory consumed 0.217 Wh of the 0.257 Wh gross draw. Both drives together used 0.005 Wh. Solar supplied 0.118 Wh. Shading the deck after departure raised net draw from 0.139 to 0.243 Wh in the paired single-leg trial. I would measure laboratory warmup time and deck shading before trying to save energy by reducing steering activity.

The crossing took less time and energy than the clear run, but delivered far fewer readings. I would compare usable coverage and return margin together. None of these samples earns science credit without commissioning and a matched reference. Replaying synthetic radio and acoustic signals through the prototype firmware changed the two-vessel single-leg trial from 68 to 76 reports and from four to seven usable readings. A vessel sending no reports passed within 3.9 m in a separate single-leg trial. Silence leaves a gap that requires independent watch.

The most misleading finish involved a detector stuck dry. Water accumulated from 18.8 kg at the turn to 27.3 kg at home without a retrieval request. In a separate 150 s leak trial the optional pump removed 2.30 L and left 29.6 kg aboard. Blocking discharge left 31.2 kg aboard while still drawing power. The opening and pump curve are hypothetical. At these flood loads the compartment approximation is useful for exposing missed alarms, and cannot establish survival or a recoverable attitude.

### Why does the wing stop upwind?

I ran [matched single legs](../projects/vessel/assembly/analysis/integrated.md#repeat-the-matched-study) on 24 wind, swell and sensor draws per case. The four I1 pilots shared each seed. A clear reach, a crossing vessel and two vessels each produced 24 finishes per pilot. Upwind, every pilot finished once and stalled on the same 23 draws. The H1 reference with selective control finished all 24 upwind legs. Several things change together between boats, including loading, sensors and energy accounting. I therefore varied individual I1 assumptions to investigate the cause.

| Upwind test with selective control | Wing stalls | Finishes |
| --- | --- | --- |
| Installed I1 assumptions | 23 | 1 |
| Gentler position response | 24 | 0 |
| No crossing vessel | 24 | 0 |
| Halve the hull step from 10 to 5 ms | 21 | 3 |
| Use running friction at startup | 0 | 22 |
| Model 65% total forward efficiency | 0 | 24 |

At 43.497 s on seed 6521, the drive had spent half a second without the required encoder progress. The winding was at 25.8 °C and the drive reached its 0.45 A command ceiling. The opposing load was 0.760 N·m. After motor drag, static worm loss and shaft friction, only 0.631 N·m was available to start moving. All 23 trips reached the current limit and none reached the voltage limit. In 21 cases the load still exceeded static capacity at the instant of the trip. A finer hull step changed two counts in the total, so I would use this test to identify a mechanism rather than estimate a failure probability.

The [sizing calculation](../models/science/budget.sysml) assumes 80% efficiency for the whole transmission. I1 passes that value to the stage ahead of the inherited worm, which reduces combined efficiency to 23.6% at rest and 29.6% in motion. I use this as a comparison for the [S1 cartridge design](../projects/vessel/actuation/servo/cad/README.md). The 65% sensitivity also permits backdriving. I would measure breakaway torque, running loss and holding slip under load before choosing a larger motor.

### Which pilot makes better use of the battery?

On the clear reach, selective control averaged 34.5 valid synthetic readings for 0.139 Wh. Economy and damped each averaged 2.6 for 0.099 Wh, and adaptive averaged 2.9 for 0.099 Wh. Selective control spent longer collecting readings and used about 89% less energy per valid reading than economy. The advantage disappeared in traffic. All four averaged 5.7 readings in the crossing and 5.4 with two vessels.

Even the 65% transmission case produced zero valid upwind readings across 24 finishes. Of 2,136 scheduled attempts, 67 passed the instantaneous gates. None met the one-second continuous dwell. These are single-leg experiments without sortie admission, return or scientific acceptance. An early retrieval can reduce energy use by ending a trial.

### Can the boat collect useful readings between tacks?

I tried a [different reduction and two control changes](../projects/vessel/assembly/analysis/integrated.md#compare-upwind-drives-and-control) on the same hull. The Q16 worm has a steeper lead than the inherited Q34. It retains the 180∶1 total reduction and raises modeled starting torque from 0.63 to 1.02 N·m. The pilot eases the wing toward neutral as a tack starts, then bounds the change requested from the measured shaft position. Between tacks it aims for a four-second interval of lower heel and allows time to regain steerage. An opening contact beyond 25 m can permit sampling if the scan is fresh. The usual avoidance, boundary and retrieval logic takes priority.

Gear alone finished 24 of 24 development legs with no valid samples. New controls with the inherited gear finished none. The combination finished 23 and returned 186 valid synthetic readings at the outward endpoint. A second block of 24 new seeds gave 22 finishes with 212 readings. Both blocks kept the original 500 ms progress monitor.

| Upwind arrangement over 48 seeds | Finishes | Valid readings on finishes | Net Wh per valid reading |
| --- | ---: | ---: | ---: |
| Original selective pilot and worm | 2 | 0 | Undefined |
| FIT1034, Q16, both assists | 45 | 398 | 0.0449 |
| Same with 0.32 A moving cap | 42 | 353 | 0.0503 |
| FIT1034, Q6, moving cap | 42 | 381 | 0.0455 |
| EC32 high-torque winding, Q16, moving cap | 48 | 384 | 0.0487 |

I count energy spent on interrupted attempts against the readings from finished legs. The additional moving cap saved less than 1% of total battery energy while losing 45 readings. I would retain the ordinary current ceiling and the bounded tack commands. The three remaining Q16 trips without the extra cap occurred at small position errors and below the current ceiling. The next control check is encoder progress through small reversals.

On the 24 development seeds, adding the bounded tack to settled sampling cut energy per valid reading by 21.6% and raised the count from 151 to 186. In a separate virtual mission with the SC-006 energy check before each leg, 23 boats reached the endpoint and all 23 returned. One attempt ended awaiting recovery. Including that attempt and the returns, the battery supplied 10.67 Wh, or 0.0574 Wh per valid outward reading. None earned scientific credit.

The result is sensitive to friction and numerical resolution. With the moving cap, increasing friction by 20% reduced finishes from 22 to 18 of 24. Halving the hull step gave 21. Every pilot finished the clear reach and both traffic cases. The original and revised selective arrangements produced the same 828 clear-reach readings. The revised arrangement lost one reading across each 24-run traffic set.

### Would a larger motor save power?

On the 45 completed Q16 legs with the FIT1034 and both assists, the laboratory averaged 0.590 Wh of the 0.692 Wh gross consumption. The wing used 0.0176 Wh and the two drives together used 0.0238 Wh. Net battery draw averaged 0.388 Wh after solar input. A quicker tack can save more by shortening the time the laboratory stays on than by reducing motor current alone.

I replayed the same 23 complete shaft histories at 16 V under a common current ceiling. The FIT1034 on Q16 averaged 17.65 mWh per history. The higher-torque EC32 used 19.47 mWh, including 8.76 mWh of winding loss against 5.31 mWh for the FIT1034. Both completed every replay. The larger EC45 tripped on all 23. Its winding inductance left little current headroom on this drive. A different inverter or winding could change that result.

I would keep the FIT1034 for the [gearbox comparison](#which-gearbox-should-drive-the-wing). The EC32 finished more legs but could not sustain the target speed under the modeled voltage limit. The faster Q6 worm gave up passive holding. The [drive comparison](../projects/vessel/assembly/analysis/integrated.md#electrical-choices) keeps the alternate motor mass and thermal assumptions separate from any claim of fit. All three still need measured torque, backlash and holding tests.

### Which gearbox should drive the wing?

I held the S1 2804 motor, 180∶1 reduction, sampling pilot and 500 ms protection fixed. The [transmission and control options](../projects/vessel/assembly/analysis/integrated.md#compare-s1-gearbox-architectures) differ in friction, backlash and how they hold the wing. The older Q34 worm provides a reference. These are the same 48 upwind draws as the motor study.

| Transmission | Finished | Stalls | Valid on finishes | Wing mWh per attempt | Net Wh per valid reading |
| --- | ---: | ---: | ---: | ---: | ---: |
| Q16 worm | 45 | 3 | 398 | 16.91 | 0.0449 |
| Planetary, powered hold | 44 | 4 | 282 | 14.51 | 0.0603 |
| Planetary, phase shorting and intermittent control | 41 | 7 | 359 | 13.59 | 0.0474 |
| Planetary, spring brake | 41 | 7 | 338 | 70.29 | 0.0584 |
| Planetary and Q16 worm | 36 | 12 | 322 | 14.61 | 0.0513 |
| Q34 reference | 0 | 48 | 0 | 3.87 | Undefined |

The continuously powered planetary saved wing energy, but averaged only 6.4 valid readings on completed legs against 8.8 for Q16. Slight differences in trim can interrupt the continuous dwell. The difference was small on the clear reach, where all five contenders finished every leg and returned 825 to 830 valid readings across 24 seeds.

I applied 0.75 N·m for ten seconds to a stationary wing. Powered planetary holding drew 0.241 W. Without power it reached the 90° travel stop. The spring brake held at 0.0037 W of electronics standby. Its release coil consumed 58.1 mWh per upwind attempt, included in the table. That result depends on the assumed 1.5 W coil and the time the servo stays awake. The Q16 worm held within 0.09° of its initial position at standby power. Its static friction margin is small.

The planetary designs provided 1.78 N·m at 1.45 rad/s against 1.11 for the hybrid and 0.98 for Q16. All missed the 2.25 N·m sizing challenge. The [housing](../projects/vessel/actuation/servo/cad/README.md) also changes the choice. The 24 mm worm wheel intrudes 0.5 mm into the assumed wall at the pitch circle. Estimated planetary stacks need 19 mm without a brake and 24 mm with one in an 18 mm bay. The hybrid's smaller wheel clears that screen, but the input stage and right-angle transfer still need a layout.

I ran the first 24 draws again with a return-energy decision before each leg. Every boat that reached the outward endpoint returned. Including all attempts and returns, Q16 used 0.0573 Wh per valid reading (23 returns), the spring brake 0.0645 (22), the hybrid 0.0682 (15) and the powered planetary 0.0790 (21). These virtual missions earned no scientific credit.

The nominal result favors Q16, but the ordering changes. At a 5 ms hull step instead of 10 ms, the hybrid finished 21 of 24 against 18 for Q16 and used 0.0515 Wh per valid outward reading against 0.0541. Increasing worm friction by 20% also favored the hybrid, 19 finishes against 17. I would retain both for a physical comparison. Measure breakaway, coast during a power cut and small reversals under load before relying on either drive.

I replayed 45 Q16 command and load histories on each drive. All five contenders completed them. Average wing energy was 14.82 mWh for the intermittent planetary, 16.13 for continuously powered planetary, 16.50 for the hybrid, 17.58 for Q16 and 77.44 for the braked planetary. The shaft could follow a different path on each replay, but the applied loads could no longer change with the boat. The lowest wing consumption did not give the lowest net energy per reading in the sailing trials.

Holding a stationary wing also differs from stopping it. Cutting power at 1.45 rad/s under a 0.75 N·m assisting load produced 0.91° of travel for Q16, 0.94° for the hybrid and 4.83° for the spring brake. The unbraked planetary went to the travel stop. The brake model assumes immediate engagement, and the worm model depends on when backlash closes. These angles need a physical coast test.

### What can the installed drives deliver?

I would test the [direct helm and hollow mast drive](../projects/vessel/actuation/servo/cad/README.md) with the same 2804 motor and board on both axes. Three planetary stages drive the rudder stock at 99.021∶1. The wing adds one spur pair to leave space for the rotary cables and reaches 182.776∶1. Both drives retain the 500 ms no-progress trip.

For the [matched comparison](../projects/vessel/actuation/servo/cad/Drive-Checks.json) I held the 960 mm rig, 21.043 kg reference loading, eight weather draws and sampling controller fixed. The second row adds a trial 0.05 N·m of rotary seal resistance at both outputs. The third keeps that resistance and changes the transmissions. Each passage had to authorize an outward leg and reassess its return.

| Transmission assumption | Returns in eight attempts | Valid outward readings on safe returns | Total net Wh | Wh per valid reading |
|---|---:|---:|---:|---:|
| 180∶1 wing and 60∶1 worm helm | 8 | 108 | 3.009 | 0.0279 |
| Same pair with extra seal load | 7 | 77 | 2.741 | 0.0356 |
| Drawn drives with extra seal load | 8 | 107 | 3.000 | 0.0280 |

The drawn drives recovered the eighth return. The shortfall of one reading relative to the original control is too small to support a ranking. On the separate matched upwind leg, mean drive energy rose from 0.0259 to 0.0296 Wh while mean duration fell from 254 to 250 seconds. Using less total energy on a failed passage would give a misleading impression of efficiency.

Holding 0.1875 N·m at the helm in the ten-second fixture takes an estimated 153 mW against 4 mW for the assumed self-locking worm. The new helm slips and trips at 0.75 N·m. At 0.75 N·m the wing uses 151 mW against 163 mW for the earlier planetary. Both new axes coast to the simulated fixture stops after a power cut. The test uses wider stops than the physical rudder. I need to measure actual coast speed and impact before accepting the loss of passive retention.

I would reduce requested speed before increasing current. At 25 °C and the model's lowest bus voltage, a 1 N·m wing load allows about 1.01 rad/s against a 1.45 rad/s request. At 55 °C the same move cannot start. At the helm, 0.4 N·m allows about 1.73 rad/s at 25 °C and 1.09 at 55 °C. The [loaded calculation](../projects/vessel/actuation/servo/analysis/drive_margin.py) uses provisional winding parameters and another motor's drag and heat capacity. The 3.79 and 10.56 N·m wing moments used to check the structure are broadside exposures. I want to shed those loads before the drive reaches its limit.

### How much science can the loaded boat bring home?

I ran the [same passages with the drawn drives](../projects/vessel/actuation/servo/cad/Installed-Checks.json) in both boats. Both have the 960 mm wing, the same seal allowance, a 55 m upwind line, the same eight weather draws, eight-second sampling holds and a fresh return decision before each leg. The second case uses the [provisioned assembly](../projects/vessel/assembly/candidates/reference/cad/Checks.json) to set displacement, center of gravity, whole-boat and shaft inertia, trim and the sampling probe's position relative to the center of gravity. These are historical comparisons on a synthetic course. The mark tolerance is 4 m. Only one of those eight provisioned returns ended within 3 m by simulated position.

| Loading | Returns | Valid readings | Total net Wh including returns | Valid readings per net Wh |
|---|---:|---:|---:|---:|
| 21.043 kg control | 8/8 | 107 | 3.000 | 35.7 |
| 25.592 kg installed estimate | 8/8 | 72 | 3.729 | 19.3 |

The largest loss came at the tilt check. The controller tried to sample 1,190 times. It rejected 1,014 for tilt and 38 for other reasons. Of the 138 eligible readings, only 72 met the dwell requirement. The control had 213 eligible readings from 1,004 attempts. The loaded boat took 40 tacks and 2,373 seconds across the eight outward legs, compared with 34 tacks and 1,999 seconds. None of those outward legs tripped the wing servo.

The extra time mattered more than drive power. On the outward legs the lab used 6.591 Wh against 5.553 Wh. The drives used 0.272 Wh against 0.237 Wh. Those figures are gross consumption by equipment. The table charges battery withdrawal after solar generation on both legs. I would check tilt and actual water flow past the sensor before increasing motor size or relaxing any sample criterion.

The [steering comparison](../projects/vessel/actuation/servo/cad/Steering-Checks.json) kept the selective survey running while switching between economy, damped and adaptive steering. The three produced matching command histories for every outward draw. In the adaptive trace for seed 4201, 562 of 563 valid traffic scans reported a contact. The pilot needs a clear scan before it will soften steering or reuse its previous route. No damping appeared in the 2,815 frames. This is a poor test of their differences in clear water. Moving gust relief earlier under the same survey left seven returns and 38 valid readings.

The 720 mm wing **with shoulders** deserves a separate handling trial. It rejected only 242 of 1,125 attempts for tilt and yielded 524 valid readings on seven completed outward legs. The eighth boat failed a turn after 26.1 seconds, requested retrieval and drifted 72.6 m during the rest of the six-minute observation. The smaller kit cannot authorize a passage in this model. I gave it no return or mission credit. The kit changes buoyancy, center of gravity and inertia together. Eight draws cannot isolate any one of those effects or establish a reliable field rate.

In the 25-second **Hatchery sets** trial every loaded boat crossed the knockdown threshold. Starting with the wing already turned into the wind raised the number of wing stalls from one to five in eight draws. On the ordinary start, the stalled wing moved another 0.286 rad to the simulation stop within 0.8 seconds after the trip. All 224 subsequent observations showed the motor disabled. I would keep the protection and exclude these conditions. Inhibition alone cannot hold a reversible gearbox.

### Can electrical braking replace the spring brake?

I tried [phase shorting with intermittent field-oriented control](../projects/vessel/assembly/analysis/integrated.md#how-phase-shorting-works) on the same planetary drive. The bridge stays awake and connects the windings together at low speed near the target angle. Motion generates a current that opposes rotation. The servo corrects drift when the error reaches about 0.69°. This mode uses no release coil.

Under 0.75 N·m for ten seconds, this reduced average holding power from 241 to 168 mW. The price was more movement. Peak error rose from 0.18° to 0.71°. The controller entered the shorted state 16 times and spent 6.50 seconds there. Both unbraked drives ran to the travel stop without permission. A position that must be retained through a power cut still needs a passive mechanism.

Reducing the electrical step from 1 to 0.1 ms gave 170 mW and 0.70° peak error. The wing still reached the travel stop when permission was removed after the loaded hold. Actual switching current, shaft friction and impact at the stop remain unmeasured.

The intermittent option and the spring brake each finished 41 of 48 upwind legs. Intermittent control used 18.7% less net energy per valid reading. All seven of its stops reached the 500 ms progress limit below current saturation. I would examine the encoder trace at small reversals before changing the motor or relaxing protection.

In the 24 round trips with energy checks, intermittent control returned 19 boats with 149 valid readings at 0.0629 Wh each. The spring brake returned 22 with 179 at 0.0645 Wh each. The 2.6% saving per reading came with three fewer returns. Removing the brake frees an estimated 5 mm but still leaves the planetary stack 1 mm over the housing allowance. I would keep intermittent control as a powered option and resolve how the wing should move after loss of power before giving up passive retention.

### Does the wing turn into the wind by itself?

I cut drive permission after 10 and 40 seconds on the original intermittent profile. The [power-loss experiment](../projects/vessel/assembly/analysis/integrated.md#power-loss-and-recapture) continued each state for ten seconds with the planetary drive coupled, an ideal clutch released, or the wing held at its starting angle. I counted alignment when either edge remained within 10° of apparent wind throughout the final two seconds.

| Course | Available cuts | Aligned with drive coupled | Aligned with clutch released | Stops with clutch released |
| --- | ---: | ---: | ---: | ---: |
| Upwind | 44 | 2 | 0 | 44 |
| Clear reach | 48 | 2 | 0 | 48 |

Four upwind cuts lacked an enabled running boat. Of the 92 usable cuts, 81 started within the alignment band. None of the 11 starting outside it achieved sustained alignment with the drive coupled. The coupled shaft never reached a stop here. The constant-load bench experiment had driven it to the stop because torque persisted even as the shaft rotated. These two tests answer different questions.

On the upwind cuts the coupled wing averaged 1.65 N of force over the final two seconds, against 2.45 N when held and 2.50 N when disconnected. The disconnected wing reached the stop at up to 8.06 rad/s. The model has no compliant contact or measured impact response. I would reject a simple free release as a way to feather this wing. Test a restoring mechanism or a different pivot before relying on passive alignment.

### How often should the servo correct drift?

I screened six settings on 24 upwind draws. All kept the 3 mrad inner band, current limits and 500 ms stall protection. I prioritized completed legs, then energy per valid reading. The setting that finished all 24 allowed 18 mrad of drift (about 1°) and used a 90 ms position response near target. The original allowed 12 mrad and used 240 ms. The faster correction tapers away on larger movements.

I froze the choice before testing 24 new seeds. Each row counts readings on finished legs and includes energy spent on interrupted attempts.

| Upwind profile | Finished | Valid readings | Net Wh per reading |
| --- | ---: | ---: | ---: |
| Original intermittent control | 17 | 147 | 0.0531 |
| Wider band and quicker correction | 24 | 176 | 0.0519 |
| Q16 worm | 20 | 162 | 0.0519 |
| Spring brake | 17 | 137 | 0.0677 |

At a 5 ms hull step the tuned pilot still finished 24 against 19 for the original, but energy per reading rose to 0.0532 against 0.0473. The completion gain held up better than the energy ranking. All six settings tripped at 500 ms under a hard jam. At 0.75 N·m the tuned setting allowed 1.03° peak error against 0.71° originally. The [instrumented dropout procedure](../projects/vessel/actuation/servo/analysis/backdrive.md) is ready for planning. No hardware has been tested.

With an energy decision before each leg on the fresh draws, the tuned setting returned all 24 boats with 176 valid outward readings. The original returned 17 with 147. Including the return, energy per reading increased by 0.7%, from 0.0619 to 0.0623 Wh. I would take the tuned setting into a controlled bench comparison for its completion rate. None of the synthetic readings earned scientific credit.

### Can a sealed boat return from a charted goal?

The [blank configuration](../studies/steering/blank-fit.json) replaces the optical instrument and its port with an unbored fairing. The dry trunk, solar deck and recovery systems stay aboard. Allowing 20 g for sealing puts the estimated boat at 24.807 kg. There is no lab load or sampling credit. The deepest end of the keel moves with trim. I used 0.463 m draft for the provisioned boat and at least 0.459 m for the blank, including the heavier closure case. A 1.00 m sounding in the boundary test no longer clears every uncertainty and motion allowance.

I kept the same mark test as a regression. With the current wind sampling schedule, [seven provisioned runs and four blank runs](../studies/steering/upwind.json) reached both marks. None of those returns finished within 3 m. The blank suffered two timeouts, a servo trip and one shore contact after losing wind information. This course has no operational chart or authority. It cannot substitute for a charted return.

In the [charted test](../studies/steering/holdout.json) the pilot had to accept a goal 40 m east or west at eight seconds. The boat then had to spend five continuous seconds inside a 20 m circle, return on a protected leg and finish within 3 m of the launch origin by both estimate and simulated position. Every rejected departure or assignment, interrupted dwell, exhausted margin and request for help counted against it.

The blank managed [five complete trips out of sixty](../studies/steering/nominal.csv). The test used six places in the Gorge, 3 m/s wind towards the east, 0.18 m/s westward current and 0.08 m wind waves with 0.05 m swell. One boat never acquired wind before the decision. Thirteen lost it before dispatch, 32 on the way out and nine returning. Each loss led to a retrieval request at the first 100 ms control check after the one-second age limit.

The [separate weather comparison](../studies/steering/physical-baseline.md) used new draws at the same places. Reducing the two wave heights to 0.03 and 0.02 m and turning rain off raised the blank from three to 53 complete trips in 60. Six fresh-wind failures and a failed turn remained. I would test the wet acoustic paths, time from capture to receipt and the ability to recover an inhibited boat before relying on a dry replay.

Those trials assume the controller receives the acoustic paths it needs to compensate for motion. In a [diagnostic replay](../studies/steering/wet-bench.md), the head firmware rejected six readings the simulator had used. When I imposed its earlier disagreement check on the [wet comparison](../studies/steering/navigation.md), neither loading completed a trip. I would verify the signal path and collection timing on the moving rig before selecting a sampling interval.

## SC-01 campaign screen

The [battery-only comparison](energy.md) asks whether the boat can serve 56 planned windows in 14 days without replenishment. Both lab and blank reach reserve within five days on the constant daily allowances. With solar, scheduled lab duty and protected assistance energy, 659 of 1,083 two-week starts clear the chronological energy test. Only seven of 258 winter starts do. The blank can isolate platform demand but cannot conduct the campaign.

The [960 mm wing shadow study](../projects/vessel/assembly/candidates/compact/README.md) keeps the same duty and silicon area. Refining the grid from 16 to 64 rays per cell changes the PV2 result from 659 to 658 starts. Moving two pairs of panels outboard gives 672 on either grid. Both layouts clear every summer start in this record. The comparison assumes an upright boat and leaves the mounting hardware and access paths to be checked.

I would track the time to first required service, first loss of qualifying observations and first loss of recovery margin separately. The earliest event limits the useful interval. The [paired endurance trials](../studies/steering/service-draws.json) use the same weather blocks for both loads and deliberately vary equipment condition. Their stress cases help size the next experiment. No measured repair rate, field calibration life or affordability result follows from those draws.

The [wet-lab model](../models/science/wet-labs.sysml) compares one installed load with the example allowance. It also checks whether a reported installation can supply a record for a given window. These are decisions on supplied inputs. No lab has demonstrated a full day of energy use or a completed [workshop exchange](validation-plan.md#can-two-labs-share-the-same-boat).

The [persistent reach](#persistent-river-monitoring), [dock cycles](#dock-supported-electric-and-motor-sailing) and [wave studies](#waves-apparent-wind-and-the-assistance-envelope) use their own synthetic trial inputs. A circuit in those studies counts a navigation opportunity. To count a scientific result I also need a matched reference and an accepted instrument record.

## How often would solar keep the pack above reserve?

The [H1 solar comparison](energy.md#can-solar-carry-a-two-week-survey) uses hourly direct and diffuse sunlight and wind direction from [ERA5 via Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) for 2022–24 near the Columbia River. I split each hour between two wind-relative headings, projected the moving wing and mast onto the deck and charged the same four visits each day. I started every fortnight with a full usable pack and discarded surplus at capacity. Overlapping starts share weather. Their counts describe this record alone.

Under sail the eight-section deck kept at least 179 Wh above reserve across summer starts. A finer shadow grid reduced this to 176 Wh. Cutting generation by a quarter on that grid left 36 Wh. Adding another 0.25 W of continuous demand at the same time exhausted the margin on 9 of 276 starts. Separately, daily motor assistance on the original grid left 7 summer starts short with the deck alone. The combined array cleared all 276 with assistance.

The [trial assumptions](../models/science/solar.sysml) and [reproduction notes](../projects/vessel/assembly/analysis/solar.md) describe the panel wiring, losses and failed branches. The upright trial omits riverbank shadows, heel, actual maneuvers and charger transients. It cannot establish the energy needed to get home or whether the boat can collect the observations.

The [deck cell study](../projects/vessel/power/distribution/cad/README.md) replaces the uniform coverage assumption with rectangles for individual silicon strips and rejects operating points outside the charger voltage range. Four paired catalogue strings cleared 580 of the 1,083 starts. Eight independently wired custom strings cleared 578. Both cleared all 276 summer starts at nominal voltage and 265 after a quarter of the production was lost. The small difference gives little basis for choosing a supplier. The low voltage of the paired strings makes hot-panel measurements especially important.

## How does PV1 change the survey?

The solar comparison uses the one-metre wind sensor assumption. The [fixed wing-tip experiment](#what-wind-does-the-wing-tip-see) evaluates the installed sensor separately on the same outbound seeds.

The archived PV1 comparison used eight independent strings and one tracker. The current [PV2 installation](energy.md#how-many-panels-need-separate-tracking) carries twelve strings and W1G. Keep the comparison below tied to PV1.

The [PV1 experiment](../projects/vessel/assembly/analysis/integrated.md#solar-candidate) used the resulting 18.17 W bare-cell estimate. Blocking, derating and conversion leave 13.81 W at normal incidence and 1,000 W/m² before shade. The short trials use 600 W/m² with changing attitude and a simplified wing shadow. The weather replay above resolves individual cell shadows. Neither captures the charger's startup dynamics.

I compared five drive and sampling settings on twelve upwind seeds. Three finished every leg without a stall. Holding the sampling trim for six seconds and rebuilding speed for eight used the least pack energy per valid reading among those three. I then ran twelve fresh seeds through both departure and return decisions. Both boats carried PV1 and the same S1 planetary drive with phase shorting, intermittent powered holding and stall protection.

| Fresh virtual sorties | Reference | Longer hold and faster correction |
|---|---:|---:|
| Shaft wake threshold and correction time | 12 mrad, 240 ms | 18 mrad, 90 ms |
| Sampling hold and recovery | 4 s, 8 s | 6 s, 8 s |
| Returns | 10/12 | 12/12 |
| Valid simulated readings on returned boats | 82 | 129 |
| Solar generation across attempts | 3.48 Wh | 4.05 Wh |
| Net pack draw across attempts | 5.88 Wh | 6.70 Wh |
| Net pack draw per returned reading | 71.7 mWh | 52.0 mWh |

The tuned boat spent 9.21 Wh on the lab, 0.91 Wh on services, 0.32 Wh on drives, 0.30 Wh on radio and 0.02 Wh on internal losses. It used **28% less pack energy per returned reading** and 14% more total energy while finishing two more trips. I counted energy spent on interrupted attempts and excluded eleven readings from those boats. No reading received scientific credit.

To isolate sunlight, I also ran just the tuned outbound leg on the same seeds with the panels aboard. Mean net draw fell from 0.740 Wh in darkness to 0.472 Wh in daylight. All twelve legs finished in each case, with 117 and 129 simulated readings respectively. The battery state can change drive response, so the two trajectories can differ. This short sample cannot predict winter endurance or the probability of a safe return.

## Can the boat get to the reach and back?

I might have a good launch point several kilometres from the transect. A quick trip downstream could leave the boat unable to get home. I want to know whether to sail from there, pay for motor assistance, or move the launch closer.

The [self-deployment study](../models/science/passage.sysml) uses a **synthetic 5 km leg** each way. It assumes 0.7 m/s through the water along the route under sail, or 1.0 m/s with assistance. The nominal downstream current is 0.4 m/s. The first appointment is six hours after launch. The budget includes both transit legs and a full day at the reach, with no charge credit. It keeps the [return reserve](energy.md) separate.

```sysml-report BlueDogSciencePassage::Comparison
```

The value −1 marks unavailable travel time or energy on a blocked route. A negative energy margin on a traversable route means the trip would eat into the reserve. The final column requires both headway and energy for the complete trip. It does not award a sample.

Under nominal conditions assistance saves 2.31 hours outbound but costs about 126 Wh more across both passages. Both cases reach the first slot. At 0.55 m/s current an upstream sail takes 9.26 hours, missing that slot even though the trip fits the energy budget. At 0.8 m/s the assisted case runs short by about 126 Wh. At 0.7 m/s a downstream sail reaches the site in under an hour but cannot get back under the same conditions.

I would test a closer launch before upsizing the motor or battery. [Measure both directions](validation-plan.md#can-the-boat-deploy-itself) with the actual payload. The calculation omits wind shifts, adverse return conditions, obstacles, waiting, handling, docking and model uncertainty. The speeds are sensitivity inputs. No Columbia River route has been cleared.

## What does the hull change?

In the [interactive hull comparison](restarting-sv-blue-dog.md#try-fitting-the-lab-into-the-boat) you can inspect each load and waterline. The [H1 parent](structures-and-recovery.md) uses the C1 chassis in a sail-only study with the [SC-01 loading assumptions](sizing.md). I screened 27 combinations of 355, 380 and 405 mm beam, 320, 360 and 400 mm keel span and 32°, 36° and 40° sweep from vertical. Eighteen had enough estimated ballast space, room for the trial lab, a reachable equipment centroid and positive initial stability. The other nine ran out of ballast space.

The parent needs the non-lab equipment centred 48 mm forward of mid-length. Its estimated transverse metacentric height, a measure of how strongly small heels restore, is 47 mm. This says little about recovery after inversion. Doubling shell resolution changed mass by less than a gram. The SolidCraft loft and the numerical sections agree within 0.01% on enclosed volume to the deck. Neither comparison validates the assumed material weights.

I also [cut the exported CAD numerically](../projects/vessel/assembly/analysis/check.py) at different heel angles and solved for immersion at constant mass and fixed fore-and-aft trim. At 49° the parent’s righting arm, the horizontal lever between buoyancy and weight, is 37.4 mm. The simulator’s reduced geometry gives 36.8 mm. Across both hulls the largest difference was under 1 mm at the 11 comparable angles. At 90° the vertical columns are horizontal and this comparison is undefined. This checks the geometry approximation. The separate [flooded study](#will-it-come-back-upright) allows the boat to pitch.

I ran the [full controller loop](mission-simulation.md#how-does-the-hull-enter-each-tick) with a 10 ms plant step and seed 6521. The lighter alternative uses 355 mm beam, 320 mm span and 40° sweep. Both reached the finish in each synthetic case.

| Course | H1 time | Lighter hull time | H1 peak tilt | Lighter hull peak tilt |
| --- | ---: | ---: | ---: | ---: |
| Straight | 55.0 s | 54.2 s | 14.3° | 14.9° |
| Rough water | 64.5 s | 63.6 s | 35.6° | 34.9° |
| Upwind | 151.5 s | 151.1 s | 43.4° | 44.8° |

With a 5 ms step the parent’s reported times stayed the same and peak tilt changed by less than 0.18°. Both hulls tacked five times upwind. The lighter option saves 183 g and draws 34 mm less. I would keep both in the comparison until I have measured drag, ballast fit and righting curves. One weather seed and borrowed force coefficients cannot settle the choice. The [regeneration instructions](../projects/vessel/assembly/cad/H1/README.md) identify the inputs and outputs.

## When does steering save energy?

With the simple foil and actively held drives I would try damped steering first in rough water. It reduces the rudder response to rapid yaw when the boat can tolerate a small heading error. Adaptive steering also filters small changes on steady courses and sometimes reuses a course calculation. Both retain the economy pilot's feedback and safety checks. The choice depends on [how the drives hold position](#can-a-faster-wing-cost-more-per-reading).

The [H1 experiment](../projects/vessel/assembly/analysis/README.md#compare-h1-steering) pairs the three pilots on 55 m passes with identical weather and sensor noise seeds. Each gets eight draws on each of four courses. All 96 passes finished. I charge every attempt and check for a sampling opportunity every two seconds, including in the short final section. Full coverage requires at least one opportunity in each of six sections.

| Across 32 passes per pilot | Economy | Damped | Adaptive |
| --- | ---: | ---: | ---: |
| Mean wing and rudder power | 655 mW | 598 mW | 597 mW |
| Battery withdrawal | 2.067 Wh | 2.029 Wh | 2.022 Wh |
| Elapsed time | 3,473 s | 3,503 s | 3,492 s |
| Mean of each pass's root mean square distance across the line | 2.11 m | 2.11 m | 2.12 m |
| Passes with full coverage | 12 | 15 | 15 |
| Opportunities / checks | 634 / 1,754 | 651 / 1,769 | 653 / 1,761 |
| Battery energy per opportunity | 3.26 mWh | 3.12 mWh | 3.10 mWh |

The [drive model](mission-simulation.md#how-much-does-a-correction-cost) puts most of the saving in winding heat. Adaptive reduced it from 329 to 278 mW. Electronics consumed 144 mW with either pilot. Motion used 555 mW with economy and 478 mW with adaptive, while holding rose from 100 to 118 mW. Those last two numbers for each pilot include the electronics and losses.

| Course | Economy drives | Damped drives | Adaptive drives | Full passes out of eight, in that order |
| --- | ---: | ---: | ---: | --- |
| Straight | 377 mW | 377 mW | 388 mW | 8 / 8 / 8 |
| Rough | 884 mW | 623 mW | 616 mW | 4 / 7 / 7 |
| Upwind | 693 mW | 690 mW | 690 mW | 0 / 0 / 0 |
| Downwind | 562 mW | 562 mW | 548 mW | 0 / 0 / 0 |

In rough water adaptive cut the time the rudder moved from 92% to 44% and saved 8.4% of battery energy. Over all four courses it saved 2.2% and took 18.7 seconds longer. It gained seven section visits and lost one at the end of a downwind pass. Damped gained four and lost none. The largest simultaneous drive demand was 5.84 W for all three.

**Tilt limited sampling.** With adaptive steering the 8.6° tilt check was the first failure on 711 of 792 upwind checks and 233 of 247 downwind checks. That threshold is a simulator assumption. I need to measure the [instrument response](#will-the-optics-stay-underwater) before deciding how much to slow or turn for a reading. No simulated opportunity has a matched reference or earns science credit.

The [trial](../models/science/hull.sysml) uses a transverse mount on the H1 foil and provisional electrical constants. In the recorded runs, raising each enabled controller from 72 to 120 mW added about 96 mW in eight matched passes per pilot. Halving the 10 ms step on those same draws changed mean drive power by less than 7 mW per pilot but changed some section visits. The small advantage between adaptive and damped depends on the draw and the numerical step. No ordinary pass hit the modeled electrical limit.

The [current S1 calculation](../projects/vessel/power/distribution/analysis/quiescent.py) gives 88.94 or 146.54 mW per enabled axis at 14.4 V, including half of the shared feed. New steering runs use these inputs. The recorded trajectories above retain their original assumptions. The [2804 sizing points](../projects/vessel/actuation/servo/cad/S1/README.md) require separate checks of phase current, loaded bus voltage and regenerative braking. Neither a steady torque calculation nor the earlier worm-drive replay establishes control of the assembled system.

### How much current can S1 command?

The [direct 4S calculation](../projects/vessel/actuation/servo/analysis/fit1034.py) integrates current ripple between switching edges at 101 modulation levels. Both 360 and 1,440 rotor angles give a worst peak excursion of 81.4 mA with 16.8 V and 20% less inductance than nominal. I selected 25 kHz because at 20 kHz the same sensitivity would consume more than the full 100 mA reserve. Above the 0.46 A sampled trip, only 8.6 mA remains for error and transients after allowing for ripple. I need to measure that margin on the winding.

With the current reductions and a nominal 80% gear efficiency the simple sizing points require 0.413 A for the wing and 0.259 A for the helm. At 65% they require 0.508 and 0.318 A. Those figures exclude motor drag, the extra seal load and the gross torque governor. The [loaded shaft calculation](../projects/vessel/actuation/servo/cad/README.md) shows why meeting a current figure alone cannot guarantee a move.

At the command ceiling I estimate 0.85 W of winding heat and 0.31 W in the bridge. With 40 °C local air the winding needs a thermal resistance below about 23.6 °C/W to stay under the proposed 60 °C cutoff. Derating begins at 50 °C. A stationary motor can concentrate current in one phase, so the [firmware](../projects/vessel/actuation/servo/firmware/README.md) also monitors each phase separately. I have no sealed-housing thermal measurement or continuous torque rating.

### Would the controller stop in time?

Each pilot completed four simulated crossings without a near encounter and requested retrieval in all 20 fault cases. Losing satellite fixes or traffic scans interrupted sailing. A wing jam alone took 19 to 23.7 seconds from seizure to the request and the drives peaked at 10.34 W. With simultaneous loss of fixes, stale navigation triggered retrieval first. A request gives no evidence of successful recovery.

All twelve low-energy starts exposed a gap in the standalone pilot. It allowed steering for 65.6 to 67.2 seconds with just 0.035 Wh above reserve. The corresponding straight passes alone cost 0.042 to 0.044 Wh. The [sortie rule](../models/science/mission.sysml) rejected every start when tested separately with an equally costly trip home. The [two-leg trial](#can-the-boat-protect-the-return) applies that rule before dispatch.

## Can a faster wing cost more per reading?

Yes, in the [coupled H1 experiment](../projects/vessel/assembly/analysis/README.md#compare-the-crescent-and-the-two-drives). The boat sailed the line faster and spent less battery energy, but it tilted too far for many of the same sampling checks. I kept the H1 loading, route, sensors and weather draws fixed. Each row covers the adaptive pilot's 32 passes. The rough course includes local waves throughout.

| Configuration | Drives | Time | Battery | Eligible checks | Full passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple foil and drives | 597 mW | 3,492 s | 2.022 Wh | 653 | 15 |
| Crescent and its loaded wing limits | 785 mW | 2,778 s | 1.754 Wh | 130 | 2 |
| Add both worm drives | 245 mW | 2,770 s | 1.334 Wh | 127 | 2 |
| Add sectional loads and wave acceleration | 236 mW | 2,774 s | 1.329 Wh | 122 | 0 |
| Add independent swell | 246 mW | 2,788 s | 1.342 Wh | 122 | 0 |

The crescent installation accounted for most of the change in speed and coverage. Its loaded wing speed is 1.45 rad/s against 1.6 in the simple trial. The two [electromechanical drives](mission-simulation.md#how-do-the-wing-and-drives-respond-to-swell) account for most of the reduction in average steering power. Their worm gears can hold position while the electronics sleep. The wing slept for 48% of the swell runs and the rudder for 38%. These are candidate drives with assumed inertia and unchanged installed mass. A drive that turns freely under load needs a separate trial.

### What changed in swell?

I added a 0.12 m significant wave height, 5 s peak period swell propagating about 30° south of east. On the rough course it crossed a 0.23 m, 2.8 s wind sea. All three pilots finished every ordinary pass.

| Pilot with sectional loads | Drives without added swell | Drives with swell | Battery with swell | Eligible checks with swell | Full passes with swell |
| --- | ---: | ---: | ---: | ---: | ---: |
| Economy | 236 mW | 248 mW | 1.342 Wh | 117 | 1 |
| Damped | 234 mW | 246 mW | 1.344 Wh | 123 | 1 |
| Adaptive | 236 mW | 246 mW | 1.342 Wh | 122 | 0 |

The adaptive pilot's largest combined 10 ms demand rose from 7.13 to 8.40 W. In the same swell, using one load point per foil and the original hull response gave 260 mW, a 7.10 W peak and 146 eligible checks. The sectional model brings that down to 122 checks even though mean drive power falls. Rotating the swell to follow the route, cross it or oppose it gave adaptive peaks of 8.35, 8.11 and 6.63 W on two draws per course. That small set cannot establish a worst direction.

With swell the simple boat used 3.15 mWh per eligible check and the coupled boat used 11.00 mWh. Tilt was the first failed check on 1,252 of the coupled adaptive pilot's 1,289 misses. That makes wing loading during observations a more promising control target than a difference of less than 2 mW between pilots.

### What can I trust?

Only 20% of adaptive control instants in swell fell inside the [crescent tables](../projects/vessel/assembly/analysis/h1-polars.json)' operating limits, including 4% upwind and none downwind. The simulator blended or used the simple model elsewhere. The two meshes differed by up to 0.039 in lift coefficient within the nominal angle range. On eight matched passes per pilot, halving the hull step or doubling the strips changed average drive demand by less than 4 mW but shifted some sampling outcomes. Adding 48 mW per active controller raised average demand by 53–55 mW. The precision of the power ranking exceeds the evidence.

In swell the wing monitor cut the delay from a jam to a retrieval request to 0.7–1.0 seconds in the isolated jam cases. All twelve low-energy cases with the standalone pilots reached the line's end with about 0.008 Wh above reserve. Even another identical passage would cost more than that.

## Can heel control improve coverage?

I want a reading along each part of the line. A boat that lingers in one place can collect many readings while missing most of the route. In this [paired trial](../projects/vessel/assembly/analysis/README.md#check-heel-control-and-survey-routing), I divide each 55 m pass into five 10 m sections and a final 5 m section. I count a section once per pass. Each two-second check must also pass the motion, position, immersion and control checks throughout the preceding second. This settling time is a trial assumption. The instrument still needs a reference, quality checks and traceable timing.

I first held the adaptive pilot fixed and changed the [wing response](mission-simulation.md#can-the-pilot-make-time-for-a-measurement). The new calculations span −20° to 24° incidence on both edges, at 1.8 and 5 m/s with 0° and 30° spanwise flow angles. I also changed the approximation for separated flow and recovery after an edge change. Together those assumptions more than doubled settled coverage in swell, from 43 to 98 sections. The average drive load fell while the longer sailing time raised pack energy by 5%.

Each row includes all 32 ordinary attempts in the same swell. Each pilot finished all 32. A complete pass has settled readings in all six sections. The last column charges the battery energy of every attempt, including gaps.

| Pilot | Mean drives | Pack energy | Settled readings | Sections of 192 | Complete passes | mWh per section |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive with earlier wing response | 246 mW | 1.342 Wh | 71 | 43 | 0 | 31.22 |
| Economy | 227 mW | 1.407 Wh | 311 | 94 | 8 | 14.97 |
| Damped | 224 mW | 1.409 Wh | 312 | 97 | 8 | 14.52 |
| Adaptive | 227 mW | 1.410 Wh | 313 | 98 | 8 | 14.39 |
| Adaptive with heel control | 330 mW | 1.850 Wh | 613 | 130 | 15 | 14.23 |
| Survey trim and routing | 332 mW | 1.875 Wh | 630 | 132 | 15 | 14.21 |
| Selective survey | 348 mW | 1.794 Wh | 726 | 147 | 22 | 12.20 |
| Selective with upwind intervals | 364 mW | 1.941 Wh | 767 | 172 | 22 | 11.28 |

**The best steering choice depends on the course.** On the straight course heel control raised coverage from 16 to 48 sections. In crossing seas it raised coverage from 33 to 46. Downwind it dropped coverage from 48 to 34. On the upwind course even the survey pilot spent 0.900 Wh to reach five sections out of 48. No pilot covered an entire upwind pass.

I kept adaptive trim downwind in the selective variant. That restored all 48 downwind sections. Without added swell the selective pilot covered 151 sections and completed 24 passes, against 97 and eight for adaptive. In swell it spent 0.082 Wh per complete pass against 0.176 for adaptive, including the cost of incomplete passes. The [power breakdown](energy.md#how-much-of-the-load-comes-from-steering) shows how much of the extra demand comes from taking longer.

Heel exceeded 20° at 27% of selective control updates in swell, down from 47% with adaptive. On four fresh draws per course the selective pilot covered 72 of 96 sections and completed 12 of 16 passes. Adaptive covered 50 sections and completed four passes. The pack cost per covered section fell from 14.25 to 12.40 mWh on those new draws.

On eight matched passes, halving the hull step from 10 to 5 ms raised selective drive demand from 345 to 352 mW and changed coverage from 35 sections to 34. Adaptive covered 23 sections at both steps. I would give little weight to small differences between pilots.

The standalone selective pilot finished all four crossing trials without a near encounter and requested retrieval in all 16 sensor and drive fault trials. It also requested retrieval on all four low-energy starts. The worst ended 6.3 mWh below reserve.

Only 37% of selective control updates in swell fell inside the original aerodynamic limits. Downwind the fraction was zero. The wider grid and the assumed recovery of lift let me explore sensitivity beyond those limits. I still need [measured loads through stall and reversal](validation-plan.md#how-would-i-check-a-steering-decision) before choosing a pilot for the boat.

### Can the boat sample while sailing upwind?

The boat can move diagonally fast enough to steer while making little progress along the line. On the [upwind pilot](mission-simulation.md#how-does-an-upwind-pass-work) I use that speed to coast briefly under reduced wing load. In development, stronger corrections sometimes left the boat unable to complete the next tack. I kept a short interval and allowed time to regain speed before turning.

| Eight upwind passes in swell | Selective | With upwind intervals |
| --- | ---: | ---: |
| Time on course | 1,653 s | 1,909 s |
| Pack energy | 0.900 Wh | 1.047 Wh |
| Settled readings | 5 | 46 |
| Sections covered out of 48 | 5 | 30 |
| Pack energy per covered section | 180 mWh | 35 mWh |

The improvement reaches the middle of the line. Only one pass sampled the first section and only one sampled the last. Neither pilot covered a full upwind line. Without added swell coverage rose from 7 to 28 sections. Across all four courses in swell the additional 25 sections cost 0.147 Wh and the number of fully covered passes stayed at 22. I would use the intervals when partial coverage matters. For a product requiring the whole line I would first test starting the first tack before the line and moving the finishing manoeuvre beyond it, subject to the available reach.

On four fresh upwind draws the interval pilot covered 14 of 24 sections against zero for selective. All 14 were in the middle four sections. The brief quiet intervals came at the expense of more time under load. In the eight main upwind trials, heel exceeded 20° on 58% of control updates with intervals and 56% without them. Only 16% of upwind updates with intervals fell within the nominal aerodynamic range. I need measured wing loads and instrument response before relying on this result.

I repeated two draws per course at a 5 ms hull step. The interval pilot covered 43 sections at both steps, but energy fell from 0.491 to 0.453 Wh. Almost all of that change came from the two upwind legs. I trust the direction of the coverage change more than the exact energy per section.

### Can the pilot cover both ends of the line?

In the [endpoint comparison](../projects/vessel/assembly/analysis/README.md#check-endpoint-trim-tack-recovery-and-return-headway) I kept the same 55 m line, time limits and one-second settling test. I allowed the pilot to ease the wing earlier on entry and prepare for the final section before crossing its boundary. It can also move the wing towards neutral during a stalled turn. These changes work together.

| Eight upwind passes in swell | Upwind intervals | Endpoint pilot |
| --- | ---: | ---: |
| First section sampled | 1 | 8 |
| Last section sampled | 1 | 6 |
| Sections covered out of 48 | 30 | 41 |
| Fully sampled passes | 0 | 3 |
| Pack energy | 1.047 Wh | 1.206 Wh |
| Energy per covered section | 35 mWh | 29 mWh |

Only 14% of the endpoint pilot's upwind control updates were inside the nominal aerodynamic range. On four additional upwind draws it covered 16 of 24 sections and one whole line. One turn failed. Without added swell the pilot covered 43 of 48 upwind sections, but one passage timed out. On two draws per course in swell, halving the hull step changed coverage from 46 to 43 of 48 sections and complete passes from six to five. These are simulation opportunities. The instrument response remains unmeasured.

### Can the boat protect the return?

I applied the [SC-006 return rule](../models/science/requirements.sysml) to each pilot before each 55 m leg. The [trial supervisor](../projects/vessel/assembly/analysis/README.md#how-are-legs-released) reserves 8 Wh for the return in addition to the battery reserve. It budgets the full duration of the next leg at 80 W. This deliberately high screening value allows both drives to draw their nominal current limits together with other loads. I assume an available return route and a six-minute limit. The budget cannot establish that the boat can make headway.

All eight pilot variants refused all four starts with only 0.035 Wh above reserve. None of these 32 refusals earned coverage or counted as a completed pass. The interval pilot finished the four crossing trials without a near encounter. It requested retrieval in all 16 trials with lost fixes, missing traffic scans, jammed steering equipment or combined faults. A retrieval request still needs a team able to respond.

For the main swell runs I then [started a home leg](mission-simulation.md#how-much-energy-stays-available-for-the-way-home) with each boat's remaining charge. All 256 ordinary departures had enough energy for the outward and return allowances. All 256 second decisions released the home leg. Each pilot retained its own steering logic on the way back. Only the outward leg counts towards coverage. The energy totals include unsuccessful attempts up to timeout or retrieval request. They omit turnaround and retrieval costs.

| Pilot in swell | Returns out of 32 | Fully sampled and returned | Both legs, total Wh |
| --- | ---: | ---: | ---: |
| Adaptive with earlier wing response | 25 | 0 | 3.231 |
| Economy | 25 | 1 | 3.191 |
| Damped | 25 | 1 | 3.187 |
| Adaptive | 25 | 1 | 3.187 |
| Heel control | 27 | 15 | 3.126 |
| Survey | 26 | 14 | 2.917 |
| Selective survey | 26 | 16 | 2.810 |
| With upwind intervals | 25 | 15 | 3.303 |

**The boat can have energy to spare and still fail to get home.** After sailing outward downwind, the interval pilot made only one of eight upwind returns. Six turns failed and one leg reached the six-minute limit. The other three courses accounted for 24 successful returns. Every interval trial ended with more than 280 Wh above reserve.

### What changes when the pilot checks headway?

I compared selective survey and the interval pilot with the endpoint pilot on the same courses. The [return forecast](mission-simulation.md#how-much-energy-stays-available-for-the-way-home) checks progress over the ground, including time spent turning. In a separate challenge I increased the following current on the outward run to 1 m/s. All four forecasts failed on the opposing return. The supervisor refused all eight starts despite ample charge. It also refused the four low-charge starts for the endpoint pilot. These challenge cases earn no coverage.

| Main swell trials | Selective | Upwind intervals | Endpoint pilot |
| --- | ---: | ---: | ---: |
| Outward sections covered out of 192 | 147 | 172 | 183 |
| Outward energy | 1.794 Wh | 1.941 Wh | 2.100 Wh |
| Successful returns out of 32 | 26 | 25 | 32 |
| Fully sampled and returned | 16 | 15 | 25 |
| Total energy for both legs | 2.810 Wh | 3.303 Wh | 3.011 Wh |
| Energy per fully sampled line with return | 0.176 Wh | 0.220 Wh | 0.120 Wh |

The endpoint pilot made all eight upwind returns in 94–103 seconds. Only two of those runs used the wing correction. The pilot also changed its course planning and stopped trying to settle for readings on the return leg. The energy saving came on the way home. The headway check alone cannot explain the improvement because it released every ordinary leg.

On the 16 additional draws the endpoint pilot finished 15 outward passes and returned from all 15. Thirteen had full coverage. The interval pilot sampled the whole line and returned ten times. Some of these home draws were used during development. I would use the endpoint pilot for further simulation. I still need independent return trials, continuous turnaround, current forecast errors and actual instrument quality before using this result for a deployment decision.

### Which assumptions matter most before building H1?

I ran [twelve new draws per case](../projects/vessel/assembly/analysis/README.md#repeat-the-prebuild-checks) in swell. I kept the endpoint controller fixed and varied one assumption at a time. The first comparison uses upwind sampling runs. The wing changes scale aerodynamic force and shaft moment together. The 20% perturbation tests sensitivity. I have no measured error distribution for this wing.

| Upwind sampling | Finished out of 12 | Fully covered | Sections out of 72 | Total Wh | Wh per finish |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal | 11 | 5 | 57 | 1.794 | 0.163 |
| Neutral command disabled | 7 | 4 | 42 | 1.318 | 0.188 |
| Wing loads reduced 20% | 12 | 10 | 70 | 1.371 | 0.114 |
| Wing loads increased 20% | 7 | 1 | 45 | 2.502 | 0.357 |

The neutral command helped all five draws that otherwise failed a turn. A different draw timed out with assistance. The lower energy total without assistance reflects early stops. With higher loads the pilot assisted 83 turns and five runs timed out. Only 12% of nominal upwind updates were within the aerodynamic range. I would measure the wing before committing to its size or choosing gains from these runs.

The second comparison uses the **upwind return after a downwind survey**. I carried charge from the same outward run into each paired return. Only home energy appears below. Each disturbance began after authorization. The return forecast assumed 0.16 m/s of following current and predicted at least 0.497 m/s over the ground.

| Change on the way home | Returns out of 12 | Slower than predicted | Total home Wh |
| --- | ---: | ---: | ---: |
| None | 12 | 0 | 0.569 |
| Neutral command disabled | 12 | 0 | 0.568 |
| Current 0.15 m/s less favourable | 12 | 12 | 0.841 |
| Current 0.30 m/s less favourable | 12 | 12 | 1.353 |
| Current 0.30 m/s less favourable and wing loads down 20% | 12 | 12 | 1.375 |

Every boat returned within six minutes. Even the smaller current error defeated the 10% speed allowance on every draw. I would keep the neutral command for sampling and test current uncertainty explicitly in the return forecast. There is no physical evidence yet that the allowance protects an actual sortie.

## What changes when the instrument moves to port?

The [F1 comparison](../projects/vessel/assembly/cad/F1/comparison.json) estimates about 0.71° of list if 200 g of the existing lab mass moves sideways from the centreline to the optical window. That calculation uses the parent’s small-angle stability and holds the vertical centre fixed. The wet pocket, actual layup and dry equipment distribution still need measuring. The 27 hulls above share the gross packaging check. Only the parent has an F1 fit assembly.

## Will the optics stay underwater?

On the high side, **the top of the F1 window breaks the surface between 35° and 40° of heel** in still water. Even at 30° it has only 23 mm of water over it. A local fall of 25 mm would expose it. At 40° its centre is still 3 mm underwater. Checking only the centre would miss the problem.

![Minimum cover in millimetres for the F1 window and two deeper positions over 60 degrees of heel in both directions.](figures/hab-immersion.png)

For this [position comparison](../projects/vessel/assembly/cad/F1/README.md#does-it-stay-underwater) I held the intact sail boat at each angle and let it settle vertically and pitch. Negative cover means some part of the face or path is in air. The dashed line asks what happens if the optics also need 50 mm of water straight out from the window. That length is a sensitivity test. The real instrument determines the sampled volume.

At 45° the same window has 67 mm of cover with port down and emerges by 17 mm with port up. Throwing away readings only on one tack could leave systematic gaps across the river. Moving the window 121 mm lower gives 74 mm on the high side, but puts it alongside the sealed ballast compartment. A [trial probe behind the keel](results.md#can-i-fit-the-bloom-sensors) retains 129 mm on either tack. Even that probe changes from 245 mm of cover upright. I need to agree which layer of water to measure before I choose a position.

The [calculation](../projects/vessel/assembly/cad/F1/immersion.json) holds hull shape and loading constant. The short sailing runs above report peak tilt. They cannot tell me how long the head is wet, how much air reaches the optics or which windows are usable. I would [measure all three](validation-plan.md#can-two-labs-share-the-same-boat) with the actual fairing.

## Can the controller recognize a leak?

[Run these experiments in Fleet’s H1 reference](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1). Under **Coverage → Probes**, compare **Leak** with **StuckDry** to see how a silent detector changes the outcome.

I ran [nine matched H1 probes](../projects/vessel/assembly/analysis/twin.py) lasting 24 seconds in still fresh water. The powered boat started at 0.30 m/s. The [trial settings](../models/science/mission.sysml) assume a 350 mm² opening at four seconds, a 2 mm wet threshold and 300 ms confirmation. The detector receives the local level at the sump. The controller receives a contact signal or observes a missing report.

| Powered case | Virtual observation |
| --- | --- |
| Dry | All 12 sampling opportunities remained eligible. |
| Leak | Confirmation and retrieval request at 6.1 s. The three earlier opportunities remained eligible and the next nine were missed. |
| Detector disconnected | Retrieval at 4 s for detector loss, before the coincident sample. Water was never confirmed. |
| Reporting link lost | Local request and gap retained. No delivery. |
| Restart while wet | The interruption from 10 to 11 s preserved the gap and retrieval state. |
| Stuck dry | All 12 opportunities remained eligible with about 5.3 kg of water aboard at the end. |
| Stuck wet | A false request at 4.3 s with a dry bay. |

The two unpowered probes started with water already in the main bay. Opening a 150 mm² path to steering transferred about 2.37 L during the trial. Both runs ended with the centre of the deck above water. The separate fully flooded calculation on the coarse mesh gives about 4.5 kg of additional displacement with steering sealed and a 3.4 kg deficit if both spaces flood. A short trajectory can end before the floatation margin disappears.

The [dynamic model](../projects/simulation/src/river/ingress.rs) represents two vented rectangular spaces with volumes derived from the hull loft. A pressure difference drives flow in either direction. The water surface stays horizontal as the boat tilts, changing the carried mass, gravity moment and diagonal inertia. Internal waves, intake momentum, trapped air and detailed obstructions remain unresolved. The alarm thresholds, link response and retained memory are hypotheses. Eligibility refers to a simulated sampling instant. No instrument record, physical rescue or verified stability follows from these runs.

In a [separate response check](../studies/steering/pickup.json) I applied the two-tank approximation to both 960 mm configurations. I opened the inlet at 12 seconds. The loaded detector stayed wet from 13.5 seconds and confirmed at 13.8. In the blank, the first wet indication at 17.6 seconds cleared before confirmation. A new indication at 18.8 seconds held and confirmed at 19.1. Both software runs suspended sampling, recorded the gap and requested retrieval at confirmation.

I stopped interpreting the leak trajectory at the first sampled deck immersion. That occurred just 72.4 seconds after the loaded request and 58.6 seconds after the blank request. These are cutoffs in a simplified simulation. The calculation cannot establish even a minute of safe physical waiting. The [separate flotation check](../studies/steering/blank-float.json) uses the actual partition shapes and buoyancy inserts. Both loadings lose enough displacement to sink if the main and steering spaces flood together. I need to verify the barrier and physically capture the test article before relying on its alarm.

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

A sealed elliptical wing of the trial area and span can displace about 12.6 L. With that shape locked fore and aft, I found no stable pitch solution at the sampled heel angles from 124° through inversion. This can drive a large pitch motion even while the roll moment points towards upright. The [numerical review](../projects/vessel/assembly/analysis/C1.md) covers mesh sensitivity, loaded centres and the finite search. I need measured wing displacement at several shaft angles and [supported inversion trials](validation-plan.md#what-happens-if-the-main-bay-floods) before relying on self-righting.

## What changes with a separate keel?

I compared [two SolidCraft assemblies](../projects/vessel/assembly/cad/K1/README.md#does-independent-sealing-help) with the same downward-looking laboratory. K0 keeps the ballast inside a permanent keel. K1 closes the hull at the shoulder and the blade and shoe separately. Both carry the same dense mass. The K1 insert sits about 16 mm higher and the complete mass centre rises 3.3 mm.

| Freshwater calculation | K0 integral | K1 modular |
| --- | ---: | ---: |
| Intact restoring moment at 90° | 31.84 N·m | 31.82 N·m |
| Bow clearance with the main bay flooded | 31 mm | 45 mm |
| Surplus displacement with the main bay flooded | 4.42 L | 6.06 L |
| Restoring moment at 90° with the main bay flooded | 11.45 N·m | 9.22 N·m |

The higher boundary keeps more water out when the main bay floods. The flooded boat also has a weaker restoring moment on its side. If I remove the blade’s buoyancy as well, the model falls 0.90 L short even with the shoe sealed. Losing only the shoe’s buoyancy alongside the main bay leaves 3.88 L spare. I retain the installed mass in each case and ignore displacement by solid contents of failed compartments.

I used the exported displacement surfaces, balanced heave and pitch every 15° of heel and gave no buoyancy credit to the wing or instrument. The intermediate samples have positive restoring arms. This calculation does not inherit the full equilibrium search of the original hull. I need the [joint and flotation tests](validation-plan.md#can-i-transfer-the-ballast) before relying on recovery.

## Waves, apparent wind and the assistance envelope

The [wave-coupled monitoring configuration](../models/configurations/wave-monitoring.sysml) asks where motor-sailing changes useful river-monitoring performance relative to the same dock-supported electric boat. Apparent wind is the airflow seen by the moving sail; the model recalculates it as propulsion changes speed. It samples heave (vertical motion), pitch (bow-up/down rotation) and roll (side-to-side rotation) over a representative regular-wave cycle. Motion changes the velocity and orientation at the sail, hull clearance and propeller immersion. Mean sail and effective motor thrust balance hull resistance, rig penalty, lateral-force drag and added wave resistance. The [method](mission-simulation.md#dock-supported-sorties) explains the force, motion and docking boundaries.

The paired map separates upriver travel, downriver return and station holding. It varies local wave height and period, wind speed/direction and current. A second comparison changes response periods, damping, sail-force scale and rig drag, while a motion-off control isolates the effect of the assumed response. These are sensitivity cases, not calibrated uncertainty distributions or seasonal river statistics. The same cycle engine evaluates 14 days of return, capture and shore charging; no battery or position reset is introduced.

This experiment uses a 1.2 m monitoring concept with assumed linear motion responses. The H1 hull above is 1.32 m long and needs its own tests. The significant wave height, Hs, is represented by a regular wave of the same height; no spectrum or extreme-crest claim follows. Wave steepness, motion angle, contact and force-balance guards bound interpretation. Separate provisional tilt and vertical-acceleration limits at the hull reference point bound observation opportunity. The calculation can remove sail force when heel would spoil a reading. I still have to measure what happens when the rigid wing turns into the wind. Actual instrument mounting, intake behavior and chemical quality remain unmodeled.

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

The [retained review](../studies/wave_monitoring/README.md) links the 840-run operating map, 96 phase refinements, 864 sensitivity runs, 16 dock campaigns and eight timestep repeats. All 1,824 native consistency assessments replay successfully against their saved model and inputs; physical acceptance remains false. The 48 focused physics, docking and monitoring tests pass. These are virtual and software checks, separate from the planned physical tests.

For a survey near shore I would use a dock-supported electric boat as the reference and let a rig earn credit through accepted measurements delivered, reduced shore energy or fewer missed surveys. Both directions, weak-wind periods and capture/charging cycles belong in the comparison. The next physical test should measure simultaneous thrust and power with synchronized mast wind and motion, then test instrument/intake quality and repeated docking. The [validation plan](validation-plan.md#validating-the-sampling-purpose) and [planned native verification](../models/vehicle/verification/wave-monitoring.sysml) keep those objectives separate from numerical consistency.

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

In this simpler screen, apparent wind under combined propulsion and wave-induced motions remain unresolved; the wave-coupled comparison above examines those mechanisms. Full lateral balance, surge acceleration, propeller ventilation, latch mechanics, water-level changes, solar shading and payload maintenance remain open in both comparisons. The docked boat uses a reduced idle-load allowance; payload warm-up and intake flushing after release are not simulated. The wave resistance, shelter factors, rig penalty and capture limits are uncalibrated. These studies can identify useful measurements and conditional coverage differences; they cannot select a propulsion system or establish physical dock reliability. See the [review and reproduction notes](../studies/dock_monitoring/README.md).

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

The [retained campaign](../evidence/runs/2026-12-11-persistent-monitoring/provenance.json) contains 48 runs, their exact model/source snapshots, environment histories and [native analysis records](../evidence/runs/2026-12-11-persistent-monitoring/records.sysml). The [review and reproduction notes](../studies/persistent_monitoring/README.md) distinguish virtual coverage, model checks and missing physical evidence. The run uses one synthetic seed and a seven-day weather-history offset; it supplies no occurrence probability for the stress or fault cases.

The [30-second-step repeat](../evidence/runs/2026-12-11-persistent-monitoring-refinement/provenance.json) covers the eight 14-day baseline cases. Station opportunity and all circuit counts are unchanged. However, hybrid transect motor demand changes from 1,085.72 to 798.34 Wh, a 26.5% reduction, while transect opportunity increases from 38.98 to 43.42 hours. **The hybrid operating metrics are not numerically converged.** They must not size a battery or support a precise energy ranking. Controller switching and maneuver dynamics need further work; the stress and fault cases have not received this step-refinement check.

## Can the mast receiver keep up?

The mast node listens for Automatic Identification System (AIS) position reports on two channels at once. I need both reports even when the frequencies drift or one ship is much closer. In a [paired replay](../projects/vessel/sensors/ais/firmware/README.md) the lean receiver decoded both reports in 505 of 512 equal-power trials at 18 dB. With a common +2 kHz shift on top of independent errors up to 500 Hz it recovered 506 pairs. The full detector recovered 504 and 363 respectively.

To compare sensitivity I looked for the lowest signal energy per bit relative to noise density at which both reports arrived in at least 90% of the trials. On a 0.25 dB grid, reducing interference between neighboring bits and locking the carrier earlier moved that point from 16.5 to 15.25 dB. On fresh inputs at 15.25 dB, 472 of 512 pairs arrived compared with 345 previously. At 24 dB the revised receiver lost a few reports. I still need calibrated radio measurements to translate these results into minimum input power.

With a 60 dB difference between transmitters, the lean firmware recovered 181 weak reports on one channel and 188 on the other, each out of 512. The previous version recovered 95 and 104. A separate simulation with [automatic gain control](../projects/vessel/sensors/ais/analysis/near_far.py) recovered 286 and 317 compared with 179 and 205 on the same inputs at fixed gain. That result depends on how quickly and smoothly the radio can change gain.

Clipping sometimes made the stronger ship appear on both channels with a valid checksum. I now discard partial weak reports during sustained overload and reject contradictory payloads from different sampling phases. Both checks caught the failures seen in replay. A single incorrect report can still pass a checksum.

The processor has 4.096 milliseconds to consume a buffer. At 64 MHz that allows 262,144 clock cycles. Across 466 emulated buffers the earlier C receiver with hand-tuned Thumb instructions peaked at 129,817 instructions on aligned input and 142,261 with unaligned input included. The tests include simultaneous long reports. Instructions can take multiple cycles. I would try the lean build on the board first and [measure timing, overload recovery and power](../projects/vessel/sensors/ais/analysis/bench.md) before relying on continuous reception.

In a [matched comparison](../projects/vessel/sensors/ais/firmware/README.md#matched-receiver-replay) of 178 buffers, Rust and both C builds emitted the same 32 reports. The Rust decoder peaked at 128,987 instructions with aligned data and 136,061 including odd addresses. Eight of the 18 runs had a higher peak than the tuned C version. With the output queue and an immediately ready writer, Rust reached 140,651. The next test needs a busy serial link and a clock on the receiver board.

---

## Would a nearby ship hide a distant one?

I [simulated passing traffic](../projects/vessel/sensors/ais/firmware/README.md#how-often-does-a-weak-vessel-lose-a-report) with the two receivers seeing identical transmissions. I gave the two-radio reference the same quiet sensitivity and perfect rejection of the other channel. This isolates the effect of sharing a radio. I still need to measure both receivers.

In 10,000 simulated river days, 14,012 position reports fell in a ten-second interval with another transmission at least 60 dB stronger. Only 15 shared the same radio time slot on opposite channels. Across all power differences, the single radio lost 57 extra reports without delaying first detection in 149,747 passages. Adding one anchored transmitter 50 m away raised the severe overlap count to 246 in just 1,000 days.

The larger uncertainty is how faint a signal each receiver can hear. If the single radio needed 3 dB more signal, the fraction of passages taking over a minute to detect rose from 3.3% to 8.8%. I would measure that difference and record traffic at the proposed line before choosing between receivers. These synthetic arrivals and radio conditions cannot establish local encounter rates or cover boats without AIS.

## What wind does the wing tip see?

The [W1G reference head](../projects/vessel/sensors/wind/cad/up/README.md) places the upward faces 62 mm above the wing and the reflector 29 mm higher. The acoustic midpoint remains 76.5 mm above the wing. The shaft turns with the crescent. The [Gorge trial](#which-rig-would-i-test-in-the-gorge) includes the 4 mm central post, head, reflector and nearby wing in a [local air-flow calculation](../projects/vessel/assembly/analysis/head_flow.json). I sampled both reflected legs of four paths at twelve headings and three elevations. I also checked empty flow, two finer-grid directions and 28 and 30 mm gaps. The calculation uses a Reynolds number near 145 based on the 56 mm reflector. The 4 mm post spans only 1.6 cells on that grid. It cannot establish the full-speed boundary layer or the evolution of the wing-tip vortex. I varied installed path gains by up to 8% and used the nominal map for correction. Sharing the underlying map makes the result optimistic.

In the fleet simulator I can compare three versions of the same head under **Simulation → Conditions → W1G**. **Compensated** retains the correction used in the sailing studies. **Behavioral** forms a serial report from the modeled paths and checks their agreement before compensation. **Firmware** generates paired electrical samples from the eight delays and runs the [Rust estimator](../projects/vessel/sensors/wind/firmware/src/lib.rs). A rejected reply supplies no new wind. The echo shape is synthetic. Matching a few readings cannot establish accuracy on a moving, wet wing.

The [path comparison](../studies/steering/navigation.md#is-constant-wetness-the-whole-problem) changed my test priorities. At zero elevation and 0° to the head, two nominally redundant paths differ enough in the calculation to exceed the firmware threshold at just 1.68 m/s of apparent wind. A finer grid gives 1.47 m/s. In a dry simulation with the receiver check applied before compensation, all 120 boats requested recovery. The strongest effect came from the unequal flow predicted along paired paths. I need to separate flow obstruction from electronic delay and motion with independent measurements before changing the head.

Eight directed times include head motion, shot timing, timer resolution, wet attenuation and echo errors. The [experimental estimator](../libraries/autonomy/src/sonic.rs) aligns the shaft encoder and navigation measurements with capture time. It corrects for shaft rotation, heel, pitch and motion of the sensor about the center of gravity. It estimates horizontal true wind and the apparent wind at the wing. A near-horizontal ambient flow and the assumed wind gradient limit the reconstruction. [Motion correction at sea](https://journals.ametsoc.org/view/journals/atot/15/2/1520-0426_1998_015_0547_dcfefm_2_0_co_2.xml) and [flow distortion at a sonic anemometer](https://amt.copernicus.org/articles/12/237/2019/) motivate separate checks of these two effects.

On the 1.20 m upwind passes, motion correction alone completed none of eight. Correction for the predicted path distortion allowed seven finishes. Adaptive acquisition reduced the burst count from 10,762 to 4,578 and restored the eighth finish. With the complete shorter rig, the estimator accepted 4,006 of 4,471 bursts. Accepted true-wind errors averaged 0.95° and 0.27 m/s in absolute value. Of those, 175 exceeded at least one trial target. Missing estimates are additional failures. In the intense spray case, only 113 of 14,349 attempts produced an estimate and all runs timed out.

The [reference waveform replay](../projects/vessel/sensors/wind/firmware/README.md) combines the paths. At the nominal gap it reported clean status on 58 of 180 dry inputs and 20 of 180 wet inputs. This replay uses synthetic receiver signals. The experimental four-path interface runs in simulation. The Rust head can return those paths under a bench command. The ordinary reply remains a combined vector. The diagnostic cannot authorize steering. I need to [test the actual link and head](validation-plan.md#how-would-i-check-the-gorge-model) before using its results to plan a mission.

The following PV1 comparison used the downward W1F control.

I used four adjustable [trial inputs](../models/science/hull.sysml) to test sensitivity. A height exponent of 0.10 changes true wind relative to midspan. Exponential velocity deficits near the reflector and housing use a 2 mm length scale, reducing path-averaged speed by 13.8%. A crossflow deficit that decays with distance above the tip removes 2.9% of the component across the chord. A directional wake behind the centre post affects the four paths differently. These are assumed flow profiles. They omit resolved vortices, separation, spray and changes in wing loading from the fairing.

On [12 matched upwind legs](../studies/sailing/wind_tip.py) with PV1 and the long sampling hold, all 12 finished without stalls both with the four effects enabled and with them disabled at the same mounting height. The pilot collected 108 valid simulated readings with the trial profiles and 68 in uniform flow. Net draw averaged 0.529 and 0.502 Wh per leg respectively. The changed readings show how sensitive the pilot is to measurement bias. They cannot establish which flow model is more accurate. The Q16 worm comparison stalled on three of six seeds with the effects enabled and all six with them disabled.

These are outbound legs only. I would compare an independent reference at head height against the installed instrument through both tacks before tuning a correction. The [electrical replay](#can-the-wind-head-distinguish-an-echo-during-transmission) tests a different uncertainty.

## Can the wind head distinguish an echo during transmission?

At the proposed 29 mm reflector gap, the sound returns about 180 µs into a 200 µs burst. I [replayed synthetic waveforms through the wind firmware](../projects/vessel/sensors/wind/firmware/README.md#synthetic-replay-on-17-december-2026) to see whether subtracting a recording with the reflector removed would expose the echo. Moving the reflector out 4 mm shifted all 64 simulated arrivals by about 22 µs across four fixtures and both receiver assignments.

All 480 nominal estimates met the speed and direction limits. A new reflection at 5% of the main signal caused the single-echo estimator to reject every reading. Fitting a second arrival recovered 360 accurate readings from the same recordings. With extra noise and timing variation, the fit recovered 287 accurate readings but accepted five outside the limits. A check for unexplained energy rejected every frame in a more distant reflection test, preventing ten wrong readings at the cost of fifty good ones.

The transmit timer now starts the sampling timer directly. The actual timing variation matters. Adding 50 ns of random delay to both channels on each shot led to 21 inaccurate readings passing the checks. In a separate [one-second energy estimate](../projects/vessel/sensors/wind/firmware/README.md#one-second-input-energy), a head drawing 250 µA between observations would average about 2.52 mW at 5 V. I need measured current during sleep, wake and acquisition to judge the 5 mW target.

I would measure timing repeatability and repeat the reflector test with the channels exchanged before building a batch. The simulated echoes have yet to be fitted to real transducers. These trials cannot establish how often spray, vibration or changing temperature will interrupt observations.

## How much air can one propeller move through the wind stand?

I compared [one guarded propeller with four in parallel](../projects/test_equipment/flow_stand/cad/Airflow.md) behind the same 200 mm square test lane. At 10,000 loaded revolutions per minute on each shaft, the central estimates were 2.7 and 6.5 m/s. At the same total mechanical power of 40 W, the estimates were 4.0 and 6.0 m/s. The motor speed at the controller's limit is unknown.

The simulated empty lane showed little difference in uniformity between the outlets. Inlet pressure differences and a leaking seam mattered more. I would keep one fan and add the [adjustable cardboard bypass](../projects/test_equipment/flow_stand/cad/Airflow.md#low-speed-bypass). At 6,000 revolutions per minute the estimated speed falls to 0.24 m/s with the plate and both windows open. A residual crossflow of just 5 mm/s pushes the estimated minimum for a 1° flow angle to about 0.31 m/s with uneven extraction. The steady model omits turbulence, separated flow and the sensor wake. Checking uniformity below 1 m/s needs an independent low-speed reference. The detachable lane also supports still-air drift tests. The [short box](../projects/test_equipment/flow_stand/cad/README.md#first-session) is enough for the first response checks. The flow estimates here assume the longer inlet.

For the short carton I compared [22 and 36 mm deep straighteners](../projects/test_equipment/flow_stand/cad/Light-flow.md) at equal mean speed. The shorter passages left smaller periodic speed variations in two idealized calculations. At 0.10 m/s with a 0.02 m/s inlet cross-draft, the slot calculation put the peak local angle at 0.52° for the short grid and 0.32° for the long one. The actual mixing rate and the disturbance from the sensor are unknown. I would start with the short grid and measure across several cells before interpreting a reading as a calibration reference.

The [head comparison](../projects/test_equipment/flow_stand/cad/Head-flow.md) puts the two inverted instruments in the same position in separate runs with uniform inflow. The Mini’s central support appears wider than W1F’s tube and its gap narrower. Rotating a common set of virtual acoustic paths through the two wakes changed their speed difference substantially. The result is sensitive to the estimated Mini dimensions, numerical damping and grid resolution. I would match the clock angles and monitor approach speed independently before interpreting a difference as sensor error.

Continue with [From the bench to the river](validation-plan.md).
