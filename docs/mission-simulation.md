# Simulating a monitoring campaign

[Series guide](index.md) · Previous · [Finding gaps in the record](reliability.md)

## How should a campaign be simulated?

Begin with the schedule and retain it through every sortie. The [active model](../models/science/mission.sysml) checks admission, optional assistance, confirmed dock charging and matched-window acceptance. A favorable instant is insufficient without the agreed time, dwell, depth, position and reference.

The [monitoring simulations](simulation-studies.md#persistent-river-monitoring) exercise propulsion and station retention under comparable synthetic histories. They are separate from the SC-01 energy calculation. Connecting a measured payload and return model to repeated sorties and service interruptions remains open.

## How does the boat reach the first station?

I separate access from sampling. The [passage calculation](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) tests a launch upstream or downstream of the transect. It adds signed river current to through-water progress on the way out and reverses the sign for the trip home. A leg with no positive ground speed has no finite arrival time. The return check still applies when the outward trip looks easy.

I charge the continuous load for both trips. Assisted transits add the full trial motor load while moving. The on-station allowance already includes its own assistance duty. Treat this as a separate one-day sortie screen. Do not add a second full day to the fourteen-day budget. An arrival can miss a scheduled observation, and a timely arrival still needs a valid reference.

Try a launch 5 km from the survey line with a full day on site and no charging. Compare the two upstream departures at 0.4 m/s, then try leaving with the current at 0.7 m/s. The last boat reaches the site in under an hour but makes no headway on the return. These are six synthetic trials with fixed speeds. A reachable appointment still needs a matching observation.

```science-explorer
{"view":"passage"}
```

## What can the simulator exercise?

Choose **W1G** or press **5** for a close view of the ultrasonic head rotating with the wing. The boat has no assumed deck antenna or GPS mast. Navigation and vessel reception still run in the simulation. In the installed lab, **Twin → Wind → wing** compares free, local and reported apparent wind. **Wing tip → acoustic paths** plots height and individual distortion factors. The [wind study](simulation-studies.md#what-wind-does-the-wing-tip-see) explains how to interpret them.

In **Trial setup → Simulation model**, choose **Reference · 1.20 m wing** or **CAD · 0.96 m wing** to try the [Gorge comparison](simulation-studies.md#which-rig-would-i-test-in-the-gorge). For the upwind experiment, **Sampling window** switches between the two hold times independently of the rig. Start the trial and open **Twin → Air → four paths**. Compare individual path speeds with rejected bursts, wetting and the last estimate. Each new browser trial starts clean. In the native round trip, the boat carries water, contamination and weed through the turnaround. The experimental 0.72 m fit adds removable shoulders for the [stress comparison](simulation-studies.md#what-happens-after-the-pilot-stops). A tilt trip disables control. Any motion shown after the trip is diagnostic only.

In Fleet → Simulation → **Experiments**, select the [solar I1 trial](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar). **Twin** overlays last received positions on actual traffic and shows the power account, wing load, observations and floodwater at the selected time. Choose a flow to plot it. The equipment list opens individual signals and the requirement list launches fault scenarios. **Monte Carlo** can run four pilots against each seed and replay a particular result. The matched summary counts only complete sets.

In **Trial setup**, select **Upwind** and leave the wing experiment on PV2. Run a seed in daylight and again at zero irradiance. **Twin → Pack → branches** plots deck generation and battery draw together. Both runs carry the same panels. The browser runs single legs. The [native comparison](simulation-studies.md#how-does-pv1-change-the-survey) checks the return decision too.

The [physical drive assemblies](../projects/vessel/actuation/servo/cad/README.md) use the reductions defined by the selected gears. Their [shaft inertia calculation](../projects/vessel/actuation/servo/cad/Inertia.json) follows the deployed rig, the radio and W1G, the rotating mast parts, the pinion and the covered R1 steering blade. I keep the earlier 180∶1 and 60∶1 pair as experimental controls. A chart trial with the production loading also changes displacement, trim, the probe arm and inertia of the boat. Choose the same load and the same drive configuration for a fair comparison.

In the [wing study](simulation-studies.md#can-the-boat-collect-useful-readings-between-tacks), choose **Upwind** and then **Wing experiment** to compare drive and pilot settings. The [gearbox simulator](../projects/vessel/assembly/analysis/integrated.md#compare-s1-gearbox-architectures) shows release energy, time spent shorting the motor phases and travel during sleep or disable. Choose **Twin → Wing → stall monitor** to plot the shorted state alongside current and encoder progress. Keep each comparison on one runtime. On seed 6521 the browser and native runner agreed on finish or recovery for all six gearbox profiles, but valid counts differed by up to three readings. The tables use native runs throughout.

In the [power-loss report and tuning simulator](../projects/vessel/assembly/analysis/integrated.md#power-loss-and-recapture), compare the 12 mrad / 240 ms reference with 18 mrad / 90 ms. The first number controls how far the shaft may drift before the servo corrects it. The second controls how quickly it responds near the target. The report overlays three possible mechanical responses to the same loss of power.

[Open the H1 reference in Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1). Try **Coverage → Probes → Run Leak**, then open **Signals** to compare the actual water level with the detector report.

I start with the parts of the [SC-01 vessel](../models/science/mission.sysml), including the members inherited from reusable designs. A sealed case on each of four assemblies appears four times. Each occurrence can fail independently. The count includes references and reserved spaces, so it is unsuitable as a count of installed devices.

The [coverage inventory](../projects/vessel/assembly/analysis/twin.py) records a disposition for each of 101 part occurrences. Nine link directly to executable Rust components. One additional binding represents the ingress response. The cellular and local radio rows refer to a separate transport exercise. They supply no evidence of signal range or radio power. Other rows identify approximations, separate studies, missing behavior or features outside the selected configuration. For example, the chassis reserves space for a pump. The sailing trial has no pump, discharge or pumping credit. Its leak monitor does have a simulated contact.

The published H1 trial accounts for energy at the bus and actuator. It cannot tell me whether an individual [PD1 power board](../projects/vessel/power/distribution/analysis/README.md) switch opens or an [S1 servo](../projects/vessel/actuation/servo/cad/README.md) brake absorbs returned energy. The [deck study](../projects/vessel/assembly/analysis/solar.md) evaluates solar collection separately.

I use the installed configuration, [SC-01-I1](../projects/vessel/assembly/analysis/integrated.md), to ask how one failure changes the rest of the boat. A shared battery supplies both drives, the mast, the sampling head and communications. Solar input varies with attitude and shade. A power interruption can leave the host running again while motion remains inhibited. Injecting a brake or branch fault exercises the controller response. Switch transients and brake dissipation still need bench measurements.

The [encounter study](simulation-studies.md#what-happens-when-the-equipment-sails-together) separates where other vessels actually travel from what their Automatic Identification System (AIS) messages reveal. It also follows the sampling head through the waves. Signals include report age, pack voltage, submergence and queued observations. Its separate coverage file checks ten equipment links against live signals, or eleven with a trial pump fitted. These overlap the H1 inventory. Adding the two counts would overstate coverage.

I can follow a part to its implementation, select a signal and inspect its history. The reverse path starts at a block in the diagram. The [verification plan](validation-plan.md#what-happens-if-the-main-bay-floods) identifies intended tests. Only the two objectives with virtual ingress probes have run records in this coverage report. The other thirty remain visible even when a related analysis exists elsewhere.

## What does the operator actually see?

[Watch a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch) replays a recording from three simulated boats. Select **Follow vessel** to see the individual fixes. The points below the chart show simulated W1G wind estimates. They exercise the public data path without claiming an accepted algal sample.

The [ground control station](../projects/shore/README.md) has two views of a trial. The simulation panel can follow each boat continuously, including while it is out of contact. The operator’s chart advances only when a report arrives. I can select one boat, inspect estimated motion and steering feedback, then move the focus to another without losing the fleet display.

[Sail a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3) starts three independent sailing models. The browser also runs the station software and keeps the journal locally. The demonstration has its own vessels and no field credentials. A [paired software test](../projects/shore/backend/tests/fleet.py) checks the same requests against the native station and the browser build. It includes a lost connection, a rejected recipient and a repeated confirmation.

Once the first position arrives, select a boat in Operations and choose **Loiter**. Place the marker close to the reported position, review the destination and confirm. A fresh exercise starts with both radio paths available. The station checks the assignment and the boat checks the route. Look for the boat’s next guidance report and the time it has spent inside the circle. A receipt alone cannot establish arrival or continuous dwell.

Try a destination farther away. The route has to leave enough time for the outward leg, the dwell and the trip home. A station refusal appears against the affected boat before dispatch. A vessel can still reject a signed instruction and report why. A completed trial needs a fresh start in Simulation. An abort or steering fault stays latched across a controller restart.

To cancel the passage, select **Hold SC-01** in the live header and confirm the named boat. This also works while drawing another assignment. A Hold withdraws the current maneuver when it reaches the boat. Waves and current can still move the hull. Look for the receipt and then a fresh report of **Hold** from that boat. Reopening the exercise or changing conditions starts a new controller in Hold. To sail again, review a new order. **Review latched Abort** also blocks new movement across a restart. Dismissing a draft leaves the active passage alone.

Now interrupt the cellular connection. The simulated LoRa gateway has room for 1,536 bytes in five seconds including frame headers. If both paths fail, the boat keeps sailing and the station holds the last position. Its age keeps increasing. A motion command can expire well before the two-minute stale alarm.

After reconnecting, compare the first new fix with the older reports arriving from the queue. I want to see whether a decision survived the outage and whether the science record has holes. An accepted transfer alone cannot answer either question. The [radio exercise](../projects/shore/gateway/README.md) uses assumed data rates, delays and losses. It cannot predict coverage at a specific bend in the river.

## Why do waves look different from the boat?

In [Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3), open **Simulation → Conditions**. Choose **Start** and **Swell**, then **Restart with conditions**. Compare waves growing locally with those arriving from farther west. Either train can have the shorter period. To isolate one train, set the other significant height (**Hs**) to zero. A manual edit stays in place when you change starts. Selecting a named case again restores its settings. **Passing wake** adds one crossing to the trial.

The peak period (**Tp**) describes the dominant waves relative to the water. An opposing current slows the crests past a fixed point on the bank. A boat sailing along with them meets them less often still. For the [Classic reference](simulation-studies.md#how-does-the-hatchery-reference-compare), a 3.2 s wave travels about 16 m per cycle relative to the water. At the mean heading, a crest of that wavelength passes the bank about every 3.85 s. A boat holding 0.85 m/s east over ground would encounter it about every 4.85 s. Individual intervals vary as waves overlap.

Try **Simulation → Hatchery · Virtual stress only → Classic**. This separate experiment applies the reference waves at the selected start while the fleet continues on its own clock. If the hull calculation stops, **Waves only** shows the water from a fixed viewpoint for another minute. Vessel motion ends with the last valid frame. Use **Return to fleet simulator** to resume viewing the fleet.

## Can the boat get around a shallow patch?

The [solar experiment](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) starts from a copy of the selected boat’s departure, initially **Hood River Bridge**. Its elapsed clock, controls and exports belong to that trial. Switching boats starts a fresh experiment and leaves the fleet’s commands alone. The [reach data](../evidence/course/hood-lyle/sources.json) covers the river upstream to the **Lyle Sandbar** at the Klickitat mouth.

For the separate 50 m chart off Spring Creek, choose **Trial setup → Weather presets → Hatchery sets**. This case uses station winds. Use **Chart** to compare the electronic navigational chart (ENC) with a displaced shore. The **Hatchery · stress tests only** choices apply the three stronger reference spectra to this same chart. Inspect the motion trace only up to the point where the model stops.

The regional view places the vessel, banks and islands in the same geographic frame. The [complete regional chart](../evidence/course/hood-lyle/columbia.json) stays onboard in external storage. A bounded planner reads tiles as needed, including across a starting area's boundary. Selecting another origin changes the local coordinate frame for a new trial. The 2 m depth grid uses lower depth bounds from the electronic navigational charts. The terrain model and aerial photographs show the surrounding land and may depict another river level. A gap in the chart remains unknown.

A [route preview](simulation-studies.md#how-much-does-the-chart-change-a-sampling-leg) can connect the bridge and Lyle over about 16.85 km. It crosses a fairway and exceeds the 900-second trial limit. The controller withholds the leg. Neither the preview nor the photographs establish traffic clearance, a safe river level or a return plan.

In either sailing lab, choose a straight course in **Trial setup**, then open **Chart**. Select **bar** and **Run guarded**. Reopen the chart during the run to see the recorded track, planned path and return corridor. Use **Compare unguarded** to replay the same weather and map with the original guidance. The white outlines under **Show truth** belong to the scoring model. Try **unmapped** to see why an incorrect survey is more dangerous than a known gap.

The chart editor can add a local exclusion or mark vegetation without moving the obstacle in the simulated river. The fixture changes geography while the trial controls the wind, traffic, current and faults. **Plot navigation** compares the controller’s conservative estimate against simulated bottom clearance. Follow the return energy estimate and maneuver vetoes on the same timeline. The pink line shows the first rejected path from the last search. The violet line shows the short steering projection, including drift. The route preview is a planning estimate. The browser runs one leg and does not authorize a mission.

Use one execution platform for both arms of a numerical comparison. In the selective upwind trial on seed 1, the initial simulated water elevations differed by about 2 × 10⁻¹⁷ m between native and browser builds. The steering histories diverged later in the run. Both cleared the bank and finished, but the native run counted five valid readings and the browser counted seven. The [paired study](simulation-studies.md#how-much-does-the-chart-change-a-sampling-leg) uses native results throughout.

## How can I trace a missed reading?

In the [H1 experiment](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1) I can hold the seed fixed and change the pilot, compass heading or individual shaft commands. I start with the sampling counters. If the tilt check fails, I line up the wave motion and heel with the requested and measured wing angles. The power traces show what the correction cost. The diagram separates simulated motion from delayed sensor packets and the controller's estimate.

Repeating the same setup over consecutive seeds varies wave phases, gusts and observations. Replaying one seed helps explain an unusual result. The experiment covers one eastbound line. I still need the separate return check before admitting a sortie. A simulated opportunity alone cannot establish that a reading meets the scientific acceptance criteria.

## How does the hull enter each tick?

For [H1](structures-and-recovery.md), I divide the loft into horizontal bands above and below the loaded waterline. Each band spans 32 transverse strips with two vertical columns per strip. The weights preserve volume, longitudinal centre and second moments in plan. The simulator samples wave height in four regions per band, clips each column to the water and applies buoyancy at the wet part’s centre. It also uses the projected keel area and its centroid for the lateral force, and the loaded mass, centre of gravity and approximate diagonal inertia for motion.

The controller receives synthetic sensor observations. Hull drag, foil lift, damping and added mass remain experimental coefficients. The [hull comparison](simulation-studies.md#what-does-the-hull-change) holds steering logic and weather fixed and uses a mean sailing load throughout.

## How much does a correction cost?

In the [steering comparison](simulation-studies.md#when-does-steering-save-energy) I keep the parent hull and change the pilot. The wing sits across the boat at encoder zero. The simulated pressure centre moves with wind angle, so even a stationary wing can need current to hold its position. On the rudder, the water force and the offset from its stock set the load.

Every simulation step I charge both drives for motion, winding losses, transmission losses, conversion and electronics. The [trial settings](../models/science/hull.sysml) replace the 1 W actuator allowance. The rest of the boat retains its average load, including the lab duty cycle. The next battery report reflects the resulting withdrawal. A slower passage costs more time running every other load.

The simple motor model flags electrical limits without slowing the simulated shaft. It freezes a disabled shaft even though a real drive could turn under load.

## How do the wing and drives respond to swell?

In Fleet, select **Simulation → Run Swell trim trial**. A separate copy of the active boat starts with an 80 m eastbound route and the site's standard Swell conditions. Watch at quarter speed for the shaft angle, target, heel and age of the last accepted wind measurement. Zero shaft angle puts the wing across the boat. The display shows the projected wind at the rig and the angle of flow out of the acoustic head’s plane. It freezes at retrieval, finish or the recording limit. The fleet continues independently.

To [compare pilots](simulation-studies.md#can-better-sensing-and-predictive-control-keep-the-boat-sailing), choose **Swell comparison** before starting the trial. **Reference** gives the boat ideal wind at the rig. **Reference + launch** holds the moving boat level until it can steer. Both **+ control** options include this launch and predict heel over the next 0.6 s. **Reference + balance** adds a simulated mast load. **W1G + backup** tries a second wind sensor when the primary report fails. **Combined** uses both sensors, the balance, launch restraint and predictive control. In **Jibe**, watch the predicted peak heel and the estimated percentage of rudder underwater in 0.3 s. A submerged blade can still lose steering when the boat slows. A proposed correction shown after wind expires has no drive permission. Select **Standard** to repeat the ordinary departure.

To isolate the [motion estimate](simulation-studies.md#what-can-motion-tell-me-with-w1g-disconnected), choose **Simulation → Conditions → W1G → Disconnected**, then **Restart with conditions**. Try **Dry calm** first. The wing readout can show an estimated roll moment while wind is missing. Positive torque lowers the starboard side. “Uncertain” marks estimates within the empirical error band. When wave motion could dominate, the display hides the torque through the reversal. Invalid or interrupted motion data clear the estimate. The torque cannot refresh wind or enable either drive.

In strong gusts the pilot uses the latest boat motion to estimate how the last accepted wind meets the rig. With the wind nearly astern, pointing the wing into the wind can send it from one stop to the other as the boat rolls. When the wing is already near broadside the pilot keeps it there and makes a small correction for heel and roll rate. The [departure comparison](simulation-studies.md#can-the-wing-stay-trimmed-in-a-following-sea) shows why that helps briefly. Recalculating the wind angle cannot make an old observation fresh.

A passing wave can heel the boat without a gust. I use heel as evidence of high wind loading only when successive wind directions agree, the latest speed reaches 9 m/s and the measured wing was exposed to the flow. The boat must stay at least 20° over on the same side for 0.3 s. A wing that has turned edge-on can unload before the boat rights itself. The [wind trial](simulation-studies.md#can-heel-help-when-the-wind-head-loses-the-flow) tracks that difference.

After one second without a usable wind reading, both drives lose authority. In the virtual fleet, a boat already sailing under high load can coast while the controller checks the chart, reserve, traffic and tilt. The wait ends at two seconds from the last wind capture, even if the boat remains heeled. Another sailing command requires fresh wind and the usual checks. A latched retrieval stays latched.

In the [coupled study](simulation-studies.md#can-a-faster-wing-cost-more-per-reading) both shafts have motors with winding current, rotor inertia, friction, gear play, heating, wake delay and a current limit. Every millisecond the simulated drives respond to the pilot and the external load. I estimate the load halfway through the hull step using temporary copies of the drives. Only the final motion and electrical demand count. The achieved angles determine the next forces. A local monitor can report a wing fault to the pilot.

A polar is a table of lift, drag and turning moment against wind angle. I solved both edges of the crescent wing at H1's aspect ratio of 3.6. The simulator chooses the incoming edge and shifts its moment to the shaft. As the boat heels or the flow leaves the table's range, it blends back toward the simpler foil model.

For the sectional water loads I split each appendage into four bands. Their weights preserve area and the centre of effort at full immersion. At each band I estimate the wetted fraction from the local wave slope and height. Water velocity varies with depth and the boat's rotation changes the flow at the tip. I apply each force at the wet portion's centre. The hull also responds to local water acceleration through its assumed added mass, the water that accelerates along with the hull.

This coupled comparison uses deep-water waves with uniform current. The [Gorge comparison](simulation-studies.md#which-rig-would-i-test-in-the-gorge) also exercises changing current, foil ventilation and water carried on board. Neither resolves individual breakers or uses a measured dependence of damping on wave frequency. Bench currents and simultaneous wave, heel and shaft measurements are still needed.

### Can the pilot make time for a measurement?

The [survey trial](simulation-studies.md#can-heel-control-improve-coverage) adds one decision to the adaptive pilot. Every tenth of a second it uses estimated roll and pitch to ease the wing towards a tilt target of 0.10 radians (5.7°). It limits the correction at low forward speed. A turn, a contact or a missing motion update interrupts the adjustment.

The routing variant aims for 0.08 radians while seeking a reading. It considers the planned heading and offsets of about 8° to either side. It estimates time to cross the current section and another 10 m, adds penalties for helm motion and lateral error, and favours a course that can also capture the current section. This approximates energy per section at constant mean power. The pilot tracks estimated tilt and the sampling clock. Only the simulator sees the actual gate history and measures pack energy.

The selective variant keeps the adaptive pilot's original trim and route when the estimated wind comes from more than about 135° off the survey line. This lets me check whether easing the wing helps when the wind is already pushing the boat along the route.

I also varied wind along the wing span and airspeed in the [expanded polar grid](../projects/vessel/assembly/analysis/h1-flow.json). I applied changes from the coarse mesh to the finer reference where they overlap. At high incidence I approximate the load with pressure normal to the chord and drag along the flow. Lift recovers over roughly the time it takes air to pass one chord after an edge change. These are hypotheses about separated flow. Changing speed in a panel calculation leaves the onset of viscous stall unresolved.

### How does an upwind pass work?

When sailing diagonally into the wind, the boat can have enough speed to steer even though progress along the line is slow. The [upwind pilot](../libraries/autonomy/src/survey.rs) projects estimated ground velocity onto the bow direction. At 0.35 m/s or faster it can ease the wing by 0.245 radians (14°) for up to four seconds. It releases the correction after an estimated reading or at low speed. It leaves room to accelerate before a tack and switches to the ordinary selective approach for the last 5 m. The estimate uses the sample clock and tilt. The simulator checks actual motion and deck immersion independently.

The endpoint variant starts preparing 0.6 m before the final section. It also uses a slightly larger easing angle of 0.255 radians in the first and last sections and can start an interval with less speed. Both operate inside the same 55 m line. No extra space or time is available outside the original scoring window.

During a slow tack the controller can bring the wing shaft to neutral when the bow remains on the original side of the wind. It intervenes only between 1.5 and 9.5 seconds into the turn, with live motion estimates and a clear traffic scan. The 18 second turn deadline still applies. The home pilot stops sampling and aims at the recovery point even if the boat has sailed past it.

### How much energy stays available for the way home?

I treat each 55 m line as one leg. The [mission supervisor](../projects/vessel/assembly/analysis/passage.py) checks the current charge, leg estimate, return allowance and reserve with [AdmitSortie](../models/science/mission.sysml) before dispatch. It also requires a valid estimate for the entire leg and positive indications for the reach, watch, recovery, vessel and operator. Those five indications are assumptions in these trials. The sailing controller protects the return allowance together with reserve while the boat is outbound.

The endpoint pilot also requires [four simulations of the home course](../projects/vessel/assembly/analysis/headway.py) with separate weather draws. I divide actual displacement along the route by elapsed time, including time lost in turns. I reduce the slowest progress by 10% and use the [passage calculation](../models/science/passage.sysml) to check whether 55 m fits within six minutes. A failed forecast, missing estimate or excessive duration blocks release. The reduction is a sensitivity assumption. It needs calibration against local weather and water trials.

For the main swell comparison I carry the remaining charge into a fresh decision for the home leg. I reverse the route relative to wind, current and waves. The endpoint pilot repeats the forecast with different draws. The return trial starts in sailing trim, with a new wave realization. The energy cost of turning around, thermal history and continuity of the position estimate remain open. This tests the two energy decisions and the ability to sail both directions under the assumed conditions.

## Persistent observation execution

The [monitoring simulation](../tools/boat_analysis/mission/monitoring.py) compares an untethered boat with a moored instrument over the same weather history. A mooring can provide an excellent time series at one point. It cannot repeat a survey line. I report time within the station area separately from the number of complete circuits.

The controller tracks either a station area or an ordered out-and-back transect within each revisit window. Motor power depends on speed through the water, including when ground speed is zero. Mooring retention has an explicit current envelope and latched failure; no relocation is credited. Missing sensor intervals reset continuous dwell. Reaching the protected reserve or leaving the analysis reach ends the deployment, with the remaining time retained as missing coverage. No restart, towing or recovery is silently inserted.

This [comparison](../models/configurations/persistent-monitoring.sysml) uses a synthetic reach and a polar, a table of assumed boat speeds at different wind angles and strengths. It has its own battery, solar, motor and payload assumptions. I keep those estimates separate from the H1 loading and SC-01 power budget. Common resource allowances isolate mechanisms; they do not establish equal installed mass or cost. Instantaneous steering, idealized depowering and the cubic motor-power hypothesis need replacement with measured behavior. Waves, traffic, mooring dynamics, fouling and scientific sensor validity remain outside these runs.

The [campaign runner](../tools/boat_analysis/mission/monitoring_study.py) preserves paired weather histories, raw trajectories, the exact model snapshot and native AnalysisRecords. The [study guide](simulation-studies.md#persistent-river-monitoring) states what the executed comparison supports. Temporal resolution is refined separately from field validation.

### Dock-supported sorties

The [wave-coupled extension](../models/configurations/wave-monitoring.sysml) tests a more specific question: does assistance remain useful when the motor changes apparent wind and waves move the sail, hull and propeller? Its [numerical adapter](../tools/boat_analysis/mission/wave_monitoring.py) solves mean longitudinal force balance at the requested speed, or a lower speed when thrust saturates. Earth-relative wind is combined with ground velocity, including river current, and the rigid-body velocity at the sail's center. Sail trim stays fixed across each sampled wave cycle. The force law uses the sail-frame horizontal airflow components; vertical airflow is retained in diagnostics, without a three-dimensional aerodynamic solution. Attached-lift and broadside-drag hypotheses compete with furling; provisional keel and heel authority limit side force, and the associated induced drag is charged.

Local wave height and earth-frame period feed a deep-water dispersion calculation with current. A declared family of linear heave, pitch and roll responses supplies phase-dependent point velocities and clearances. This comparison uses the 1.2 m monitoring concept. I would need measured responses for the loaded 1.32 m H1 before applying these estimates to my boat. Natural periods and damping are sensitivity inputs. Propeller thrust is reduced by a geometric immersed-disk hypothesis while motor power is charged on commanded thrust. This does not model ventilation onset or recovery, nonlinear slamming, surge oscillations or coupled sail-induced roll damping.

The same dock-cycle state machine accepts this force provider. Motion beyond the declared model guards stops the screen without implying a physical vessel failure. Instrument tilt and acceleration limits separately remove observation credit while navigation may continue. Those instrument limits remain provisional: a concentration sensor, a water sampler and a floating flux chamber need different motion and intake tests. The [paired operating map and cycle results](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) retain this distinction.

The following mean-force version remains available as a simpler comparison with its own retained evidence.

The [dock configuration](../models/configurations/dock-monitoring.sysml) compares electric propulsion with simultaneous motor-sailing on the same observation schedule. The [execution adapter](../tools/boat_analysis/mission/dock_monitoring.py) reuses the hourly weather, conceptual sailing polar, persistent directional sea history, native wave-resistance screen and storage equations. Here the current flows west and the positive horizontal axis points east. I check the sign of current before comparing these trips with the undocked study.

Sail force is inferred from the unassisted polar and a quadratic resistance hypothesis. Motor thrust supplies the remaining longitudinal demand, bounded by a declared thrust limit. Both forces can act together. This avoids adding independent sail and motor speeds, but it does not solve apparent wind and lateral equilibrium again under motor assistance. Finite heading slew replaces instantaneous turns; acceleration, propeller ventilation, rig actuator demand and six-degree-of-freedom motion remain unresolved. Directional waves add resistance without surfing credit. The locally generated sea does not receive an invented current-transition amplification; ground motion still includes current.

One sortie may launch in each scheduled window. Transects visit start, end and start again; station sorties have a configured maximum duration. The boat returns at completion, the deadline or its return-energy allowance. This simulation switches off sail force near the dock and approaches under motor. On the rigid wing I need to measure the residual load with the wing turned into the wind. Capture requires continuous position, speed, weather and latch availability. Failed attempts consume time and energy; exhausting retries requires recovery. Charging requires confirmed capture, and a shore-power outage does not reset storage or release the latch. Dock waiting, charging and return passages earn no mobile observation credit. A fixed reference sensor is an architectural role, with no simulated scientific coverage credited to it.

The [dock campaign runner](../tools/boat_analysis/mission/dock_study.py) pairs baseline, no-wave, adverse upriver-wave and capture/charger-outage histories. Native assessments and exact source snapshots distinguish this mean-force sensitivity study from a qualified vessel, docking controller or gas instrument.

---

Continue with [What the studies show](simulation-studies.md).
