# Simulating a monitoring campaign

[Science mission](index.md) · [Gorge archive](archive.md)

## How should a campaign be simulated?

Begin with the schedule and retain it through every sortie. The [active model](../models/science/mission.sysml) checks admission, optional assistance, confirmed dock charging and matched-window acceptance. A favorable instant is insufficient without the agreed time, dwell, depth, position and reference.

The [monitoring simulations](simulation-studies.md#persistent-river-monitoring) exercise propulsion and station retention under comparable synthetic histories. They are separate from the SC-01 energy calculation. Connecting a measured payload and return model to repeated sorties and service interruptions remains open.

## How does the boat reach the first station?

I separate access from sampling. The [passage calculation](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) tests a launch upstream or downstream of the transect. It adds signed river current to through-water progress on the way out and reverses the sign for the trip home. A leg with no positive ground speed has no finite arrival time. The return check still applies when the outward trip looks easy.

I charge the continuous load for both trips. Assisted transits add the full trial motor load while moving. The on-station allowance already includes its own assistance duty. Treat this as a separate one-day sortie screen. Do not add a second full day to the fourteen-day budget. An arrival can miss a scheduled observation, and a timely arrival still needs a valid reference.

## How does the hull enter each tick?

For [H1](structures-and-recovery.md), I divide the loft into horizontal bands above and below the loaded waterline. Each band spans 32 transverse strips with two vertical columns per strip. The weights preserve volume, longitudinal centre and second moments in plan. The simulator samples wave height in four regions per band, clips each column to the water and applies buoyancy at the wet part’s centre. It also uses the projected keel area and its centroid for the lateral force, and the loaded mass, centre of gravity and approximate diagonal inertia for motion.

The controller still receives synthetic sensor observations. Hull drag, foil lift, damping and added mass remain experimental coefficients. A single mean sailing load represents electrical demand, including during holds. The [paired runs](simulation-studies.md#what-does-the-hull-change) compare the same steering logic and weather. They cannot establish science credit or endurance.

## Persistent observation execution

The [monitoring mission](../models/missions/persistent-monitoring.sysml) asks whether an observing system can remain useful within a river reach for weeks. The [monitoring execution mode](../tools/boat_analysis/mission/monitoring.py) shares the passage simulator's hourly weather histories, sailing-performance providers, route-current direction and native mission energy arithmetic. It adds bounded electric movement, hybrid assistance, fixed mooring and observation schedules. Its completion measures are independent of sailing qualification, so a permitted motor maneuver in a research scenario does not alter the passage rules.

The controller tracks either a station area or an ordered out-and-back transect within each revisit window. Motor power depends on speed through the water, including when ground speed is zero. Mooring retention has an explicit current envelope and latched failure; no relocation is credited. Missing sensor intervals reset continuous dwell. Reaching the protected reserve or leaving the analysis reach ends the deployment, with the remaining time retained as missing coverage. No restart, towing or recovery is silently inserted.

The first [configuration](../models/configurations/persistent-monitoring.sysml) uses the existing conceptual polar and a synthetic two-dimensional reach. Battery, solar, motor and payload assumptions belong to that configuration, not IC-01 or NR-01. Common resource allowances isolate mechanisms; they do not establish equal installed mass or cost. Instantaneous steering, idealized depowering and the cubic motor-power hypothesis need replacement with measured behavior. Waves, traffic, mooring dynamics, fouling and scientific sensor validity remain outside these runs.

The [campaign runner](../tools/boat_analysis/mission/monitoring_study.py) preserves paired weather histories, raw trajectories, the exact model snapshot and native AnalysisRecords. The [study guide](simulation-studies.md#persistent-river-monitoring) states what the executed comparison supports. Temporal resolution is refined separately from field validation.

### Dock-supported sorties

The [wave-coupled extension](../models/configurations/wave-monitoring.sysml) tests a more specific question: does assistance remain useful when the motor changes apparent wind and waves move the sail, hull and propeller? Its [numerical adapter](../tools/boat_analysis/mission/wave_monitoring.py) solves mean longitudinal force balance at the requested speed, or a lower speed when thrust saturates. Earth-relative wind is combined with ground velocity, including river current, and the rigid-body velocity at the sail's center. Sail trim stays fixed across each sampled wave cycle. The force law uses the sail-frame horizontal airflow components; vertical airflow is retained in diagnostics, without a three-dimensional aerodynamic solution. Attached-lift and broadside-drag hypotheses compete with furling; provisional keel and heel authority limit side force, and the associated induced drag is charged.

Local wave height and earth-frame period feed a deep-water dispersion calculation with current. A declared family of linear heave, pitch and roll responses supplies phase-dependent point velocities and clearances. The study reuses the existing response impedance and rigid-body geometry, but does not transfer coefficients from the separate 1.4 m boat's boundary-element analysis. Natural periods and damping are sensitivity inputs. Propeller thrust is reduced by a geometric immersed-disk hypothesis while motor power is charged on commanded thrust. This does not model ventilation onset or recovery, nonlinear slamming, surge oscillations or coupled sail-induced roll damping.

The same dock-cycle state machine accepts this force provider. Motion beyond the declared model guards stops the screen without implying a physical vessel failure. Instrument tilt and acceleration limits separately remove observation credit while navigation may continue. Those instrument limits remain provisional: a concentration sensor, a water sampler and a floating flux chamber need different motion and intake tests. The [paired operating map and cycle results](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) retain this distinction.

The following mean-force version remains available as a simpler comparison with its own retained evidence.

The [dock configuration](../models/configurations/dock-monitoring.sysml) compares electric propulsion with simultaneous motor-sailing on the same observation schedule. The [execution adapter](../tools/boat_analysis/mission/dock_monitoring.py) reuses the hourly weather, conceptual sailing polar, persistent directional sea history, native wave-resistance screen and storage equations. Its local frame has east along positive x and westward river current; this is an explicit configuration difference from the original undocked fixture.

Sail force is inferred from the unassisted polar and a quadratic resistance hypothesis. Motor thrust supplies the remaining longitudinal demand, bounded by a declared thrust limit. Both forces can act together. This avoids adding independent sail and motor speeds, but it does not solve apparent wind and lateral equilibrium again under motor assistance. Finite heading slew replaces instantaneous turns; acceleration, propeller ventilation, rig actuator demand and six-degree-of-freedom motion remain unresolved. Directional waves add resistance without surfing credit. The locally generated sea does not receive an invented current-transition amplification; ground motion still includes current.

One sortie may launch in each scheduled window. Transects visit start, end and start again; station sorties have a configured maximum duration. The boat returns at completion, the deadline or its return-energy allowance. Near the dock it furls the sail and approaches under motor. Capture requires continuous position, speed, weather and latch availability. Failed attempts consume time and energy; exhausting retries requires recovery. Charging requires confirmed capture, and a shore-power outage does not reset storage or release the latch. Dock waiting, charging and return passages earn no mobile observation credit. A fixed reference sensor is an architectural role, with no simulated scientific coverage credited to it.

The [dock campaign runner](../tools/boat_analysis/mission/dock_study.py) pairs baseline, no-wave, adverse upriver-wave and capture/charger-outage histories. Native assessments and exact source snapshots distinguish this mean-force sensitivity study from a qualified vessel, docking controller or gas instrument.
