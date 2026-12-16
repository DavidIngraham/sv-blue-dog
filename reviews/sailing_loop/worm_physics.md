# What can a worm-driven wing deliver?

The [W105 brushless drive model](../../models/verification-system/worm-drive.sysml) asks whether the equipment bus can support frequent short corrections, occasional full sweeps and long power-off holds. The [Rust shaft model](../../packages/sailing/src/river/worm.rs) drives the actual wing angle in the simulator, including its effect on aerodynamic force, yaw, measured encoder position, the next controller decision and battery reserve. Without a worm profile the original shaft model and meter remain available.

Three experiments use this same solver.

* The dynamometer measures the motor and transmission capability under specified opposing torque. It also runs separate points with the installed command limits.
* Duty replay reuses chronological command, external torque, permission and jam histories recorded from reference voyages. It provides a fast screen across motors and reductions. Changing the angle cannot change the recorded wind load or prompt a new command in replay.
* In a coupled voyage the [plant](../../packages/sailing/src/river/plant.rs) first predicts the midpoint wing angle on a temporary drive copy. It recomputes signed aerodynamic moment about the shaft at that angle and advances the real drive over the full hull interval. Only this corrected step contributes energy or state. The midpoint forces use the predicted angle. The hull retains its existing mass, center of gravity and rigid-body inertia. The drive sees the wing's polar inertia, but internal reaction torques from accelerating the rotor and wing are omitted from hull angular momentum.

The original profile below remains selectable. [The second assembly](../../models/verification-system/worm-assembly.sysml) adds explicit switching losses, a gated monitor and a separate health channel. Its differences are described under [the revised controller](#how-the-revised-controller-detects-a-stall).

## What the original motor controller knows

The motor receives an angle demand and permission. External moment and seizure affect the mechanical plant only. The averaged field-oriented controller uses ideal local rotor and output sensors, independent of the delayed noisy encoder report delivered to the sailing pilot. It assumes switched monitoring can detect a demand for motion while asleep. The millisecond solver resolution does not prove that the budgeted standby electronics could observe drift that fast.

For reduction $N$, output error $e$ and time constant $\tau_p$, commanded output speed is $e/\tau_p$ clipped at the installation rate. A proportional-integral loop uses the difference between that command and rotor speed divided by $N$. Its proportional gain is $(J_m N^2 + J_w/\eta)/(N K_t \tau_v)$ and the integral time is $3\tau_v$. Saturation inhibits further integration in the same direction. The torque command uses the measured rotor motion to select breakaway or running efficiency and limits current by both motor rating and allowable output effort. This is an idealized model of a sensored drive. No field-oriented controller code runs on the vessel board.

## Phase currents, voltage and energy

The surface permanent-magnet synchronous motor uses phase-peak axes, per-phase $R,L$, mechanical rotor speed $\omega_m$ and electrical speed $\omega_e=p\omega_m$ for $p$ pole pairs. The torque constant is in N m per peak q-axis ampere. The [PMSM equations](https://www.mathworks.com/help/simscape-electrical/ref/pmsmdq0.html) give

$$
v_d = R i_d + L\dot i_d - \omega_e L i_q,\qquad
v_q = R i_q + L\dot i_q + \omega_e L i_d + K_t \omega_m/1.5,
\qquad T_m=K_t i_q .
$$

The regulator moves the d-axis current toward zero and q-axis current toward the requested torque current by fraction $h/(h+\tau_i)$ in interval $h$. Inverting a backward-Euler step of these coupled equations gives the requested voltage. The inverter preserves vector direction and limits magnitude to $V_{dc}/\sqrt{3}$ in the linear space-vector modulation range. The plant then solves the coupled equations at the limited voltage and applies the ideal current protection bound. [Imperix describes decoupled current regulation](https://imperix.com/doc/wp-content/uploads/post_to_pdf/TN111.pdf) and [the space-vector limit](https://imperix.com/doc/implementation/space-vector-modulation). The trial uses averaged currents. Switching ripple, commutation delay, cogging, saturation maps, sensor errors, current-loop instability and field weakening remain unmodeled.

Each step charges the positive part of rotor work at mean rotor speed, winding loss $1.5R(i_d^2+i_q^2)$, and positive increases in magnetic energy $0.75L(i_d^2+i_q^2)$. Inverter losses apply to their sum. Active or standby electronics and a per-wake energy increment are added once at the equipment bus. This conservative convention dissipates braking and field collapse locally and gives no battery credit. The nominal standby includes the driver, encoder watch, local processor and regulator overhead. These are design estimates. No measured duty-cycle electronics current is available.

The per-run `worm.busWh` equals the sum of `mechanicalWh`, `gearLossWh`, `copperWh`, `magneticWh`, `inverterWh`, `driverWh` and `wakeWh`. The gear term allocates estimated mesh loss from positive rotor work, limited to that work. The remaining mechanical term includes rotor drag, speed changes, impact losses and shaft work. Motor drag, bearing friction, work against the environment, assistance and braking also have separate diagnostic integrals. Adding them again would double count energy. The legacy dynamic meter groups field energy with conversion and wake energy with electronics. Its wing peak is the largest hull-step mean. The worm peak resolves the shorter inner step.

The single thermal node receives winding loss, motor drag and dumped energy. Cooling is proportional to the temperature difference from ambient. Resistance and torque constant stay fixed. The model omits distinct winding, case and inverter temperatures and heat transfer from the gearbox.

## Backlash, breakaway and loss of power

The rotor and load have separate velocities. The output-referred rotor inertia is $J_m N^2$. The wing uses a provisional uniform strip about its midchord shaft, $J_w=mc^2/12$. The [design assumptions](worm_design.md) describe the source of the motor data and the effect of changes in inertia. The model includes constant motor drag and a separate term proportional to rotor speed. The output experiences a signed aerodynamic moment about the spindle plus 0.02 N m bearing friction opposing motion. Positive rotation increases the encoder angle.

The rotor and wing first advance as free inertias. Contact occurs when the motor-side position divided by reduction differs from wing position by half the specified backlash. The solver advances freely for the fraction of the interval before contact. Across a seated flank, output-referred free rotor and wing rates $u,v$ become the common rate

$$
\omega = \frac{J_m N^2 u + C J_w v}{J_m N^2 + C J_w}.
$$

For lead angle $\gamma$, friction angle $\phi=\arctan(\mu)$ and pregear efficiency $\eta_p$, the effective screw model uses

$$
\eta_f = \eta_p\,\tan(\gamma)/\tan(\gamma+\phi),\qquad
\eta_r = \eta_p\,\max(0,\tan(\gamma-\phi)/\tan(\gamma)).
$$

Choose $C=1/\eta_f$ for motion driven into the load and $C=\eta_r$ when the load drives the rotor. If neither direction is feasible, the seated pair holds. The solver uses the static coefficient when starting or picking up a stationary flank. A locked flank requires sufficient forward torque to break away, even after traversing backlash. The moving pair uses the running coefficient. The static screen $\tan(\gamma)\le\mu_s$ alone cannot guarantee holding under impact, lubrication changes or vibration. [KHK's worm gear technical notes](https://khkgears.net/pdf/2023/worm-gears.pdf#page=4) identify material, assembly and lubrication sensitivity. This effective model omits elasticity, lead errors, tooth bending, strength limits and wear.

Unpowered windings provide no active holding in the simulation. A locked drive can move through backlash or coast. A backdrivable combination can run to a mechanical stop. The powered rate governor clips excess motor speed under sailing authority without recovering energy. Unpowered or free-play motion can exceed a commanded speed. The governor approximates a speed limiter with adequate braking, so the peak torque diagnostic describes the electromagnetic effort mapped through the efficiency model. It excludes tooth-impact peaks, stop reactions and any extra braking effort needed by the ideal limiter. Supply sizing still needs real measurements.

The local controller switches off after a quiet interval inside the hold band with both shaft rates below 0.015 rad/s. A distinct larger error starts a wake interval. The motor can draw electronics and wake energy before producing torque. It also remains unpowered if permission is absent. The simulation imposes a mechanical jam in the plant. The controller instead observes stalled motion, using a persistent request, applied current above 5 mA and both shaft rates below 0.005 rad/s. A sustained stall or an overtemperature latches the drive off for the rest of the voyage, including across permission changes. There is no automatic reset of that latch. The vessel controller retains its separate encoder supervision. No local trip flag is fed through the test-permission bit. Check trip counts and finishes without retrieval independently.

## How the revised controller detects a stall

Adding `worm.v2` to a profile selects the [assembly model](../../models/verification-system/worm-assembly.sysml). The local output monitor quantizes a full turn to 14 bits, about 0.38 mrad per count. It samples each active solver step and otherwise polls every 20 ms. A changed request can wake the drive against the retained measurement. An unexpected position change while asleep has to wait for a poll. Encoder accuracy, runout and conversion time are unmeasured. The rotor velocity, commutation angle and current observations remain idealized.

The original velocity PI can take longer than the stall deadline to build enough torque for a small correction against static friction. The revised loop keeps the slew-limited exponential position demand and uses fixed nominal wing inertia and efficiency in the speed gain, 0.01547 kg m² and 0.45. When motion is requested but the output-referred rotor rate stays below 0.005 rad/s, a ramp establishes a minimum effort in the requested direction. It reaches the permitted motor current in 100 ms, subject to voltage and torque saturation. Movement releases the ramp. After at least 10 ms at rest the PI can retain 75% of the measured q current if that exceeds the proportional contribution before scaling and motion is in the requested direction. Reversing demand clears the buildup. These choices use no measured or simulated external torque. The independent **ideal** gross-effort governor still enforces 2.25 N m with the actual simulated transmission efficiency. This assumes a limiter whose physical realization and calibration remain open.

An exponential position command can leave the drive creeping near breakaway for hundreds of milliseconds. Outside the hold band the revised controller bounds the approach speed from below. A first-order speed loop at speed $v$ coasts approximately $v\tau_v$ after a zero command. The trial allows one encoder count $q$ for quantization and adds current response and a fixed 2 ms sampled delay allowance to the stopping time. The latter matches the longest supported integration interval and stays fixed under numerical refinement. For hold half-width $b$, the signed request outside the band is

$$
v^* = \operatorname{sign}(e)\min\left(v_{rated}, \max\left(\frac{|e|}{\tau_p}, \frac{\max(0,b-q)}{\tau_v+\tau_i+0.002\,\mathrm{s}}\right)\right).
$$

The nominal floor is 0.095 rad/s. At or inside the band the speed demand is zero. Actual motion still depends on current rise, inertia, friction, backlash and wind. The stopping distance estimate needs measurement under assisting loads.

With active motion demand, a 500 ms timer requires three measured output counts toward the request from a fixed anchor. A stopped encoder with one count of error either way can span two counts. Changing the requested direction cannot reset the timer. Three counts of progress establish the next anchor. At 14 bits, the threshold is about 1.15 mrad. It applies even between hold and wake thresholds. A break in effort or reaching the hold band ends that attempt. A mechanical seizure with no demand can remain undetected. Movement inside backlash without output motion gives no credit. The reported `stallS` sums individual active-demand intervals with identical consecutive encoder readings, so a healthy slow drive can accumulate stopped time while making sufficient progress. Larger encoder errors or a slipping coupling could mask a real failure. A diagnosed stall or thermal trip latches the drive off. No later commands or permission changes clear that trip.

### A separate local report

The [health contract](../../models/verification-system/wing-health.sysml) and [shared receiver](../../packages/sailing/src/drive_health.rs) use V2 channel 6. The receiver requires a valid report before arming. No initial reports leave the controller waiting. The status packet and its affirmative permission bit are unchanged. In the health trial, send a report every 100 ms in the control boot epoch with increasing capture time and sequence starting at one. Set valid to one, count to zero and the eight data words to schema 1, reason (0 clear, 1 stalled, 2 thermal), checksum and five zeros. The checksum is an integer encoded exactly as a float. CRC-16/CCITT-FALSE covers little-endian capture, epoch, sequence, the four envelope bytes and the first two float words in order. The receiver owns arrival time. This detects accidental errors within the channel and does not authenticate a sender.

The simulation adds 50 ms transport time before the next control grant. A report at age 250 ms is still eligible. One dropped period is tolerable, two consecutive drops after arming cause a retrieval request. Duplicated or reordered clears never renew freshness. A valid adverse report in the current epoch latches even when reordered. Corruption, expiry or a detected trip inhibits subsequent commands and takes precedence over finishing. Independent vetoes retain the first abort reason. Resetting needs a new explicitly initialized session. In `metrics.worm_health`, `firstDemandMs` is the first active attempt after simulated seizure, `tripMs` is the local diagnosis, `reportMs` is the control grant observing a trip, and `retrievalMs` records the first request for help from any cause. Seizure and trip truth remain confined to scoring. A trip just before a terminal event may never reach a grant.

For a repeatable disturbance use `worm_health` on the job. Optional `dropFromMs` and `dropToMs` skip a half-open capture interval. Optional `corruptMs` flips one checksum bit. Use multiples of 100 ms and keep corruption outside the dropped interval.

### What consumes the additional energy

The revised base includes heartbeat power. A nominal 2.3 mW base plus 16 µJ per idle poll at 50 Hz gives 3.1 mW standby. `monitorWh` is part of `driverWh`. The separate vessel processor accounts for each received report at the generic packet cost. The [assembly definition](../../models/verification-system/worm-assembly.sysml) provides the active budget. The millisecond dynamic model cannot establish that the proposed current-loop frequency or standby transitions are implementable.

In V2 the d/q equations and voltage headroom include series choke inductance and the choke, shunt and bridge resistances. Let $I$ be current-vector magnitude, $V$ the bus voltage, $f$ the switching frequency and $L$ total phase inductance. A triangular ripple hypothesis gives $D=\alpha V/(4Lf)$ peak-to-peak. The current allowance is reduced by $D/2$. Winding and series-path losses each use $(1.5 I^2 + D^2/4) R$ for the corresponding per-phase resistance. The last term sums the three triangular ripple variances. `rippleCopperWh` is included in winding loss. The nominal $\alpha=0.25$ needs scope measurements across modulation and speed, with $\alpha=1$ as a sensitivity.

While PWM is active, the series loss, average switching overlap and dead time $6 I f (V t_{edge}/2+2t_{dead}V_d)/\pi$, six gate loads $6Q_g V_g f/\eta_g$ and three effective capacitances $3 C V^2 f$ sum to `inverterWh`. The scalar inverter efficiency must be one. This is an engineering estimate with assumed averaged waveforms. It does not resolve individual switch events, saturation, diode recovery or current-loop stability.

## What the speed test means

The capability test commands a positive spin above the motor's nominal no-load speed. Current, voltage, inertia, drag, heating, wake and trip behavior still apply. Only this dynamometer bypasses the operational torque and speed governors. Its angle can increase continuously. Each load point starts from rest. A separate governed point also uses an unbounded angle but obeys both operational limits. The opposing load is additional to output bearing friction, motor drag and transmission loss.

For the nominal two-second fixture, speed is mean actual displacement rate over the last quarter. Rise time marks the first crossing of 95% of 1.45 rad/s. The output flags indicate whether current or voltage reached limits at any time in that last quarter. The two-second test does not establish a continuous thermal rating. A separate disabled interval under the rated external load reports standby draw and output slip from rest.

The model also computes a steady-speed torque ceiling with zero d-axis current. For target rotor speed $\omega_m$, it finds the largest nonnegative $i_q$ satisfying both the current bound and

$$
(R i_q + K_t\omega_m/1.5)^2 + (p\omega_m L i_q)^2 \le V_{dc}^2/3.
$$

The result `availableNmAtTarget` subtracts rotor drag before reduction and bearing friction afterward. It describes an already moving mechanism. `breakawayNm` uses static efficiency and the lower of the current and zero-speed voltage bounds. `governedBreakawayNm` additionally enforces the 2.25 N m output effort limit. **A 2.25 N m external load leaves no torque for friction under that same installed limit.** Achieving the speed in the unrestricted motor test cannot establish installed speed at rated torque.

## Reproduction and original checks

See the [design note](worm_design.md) for the public sailing command and the [paired study](worm_study.md) for actual candidate selection. The native extension accepts a schema-1 batch through standard input on `river worm`. Give it `workers`, a list of `profiles`, a list of `duties` and optionally `compact`. Each profile is the complete flat `job.worm` object. An empty duty list runs the dynamometer alone. Compact mode skips the extra envelope table. Each returned entry contains `dyno` and ordered `runs` in the original profile order.

On regular sailing batches, `worm_duty=true` records `metrics.worm_duty` with `initialRad`, a uniform `stepMs` and `samples`. Each sample contains commanded encoder radians, signed midpoint external moment in N m, permission as 0 or 1 and a mechanical jam injection as 0 or 1. Choose a step dividing the 50 ms inertial capture interval. Only the mechanical solver reads the moment and jam inputs. The coupled pilot sees the usual measurements. `worm_tracking=true` retains common interval-start error statistics without the full command history. These statistics are enabled-only. The solver's separate RMS diagnostic covers all inner steps including disabled motion.

The rounded unit-test motor uses a 200:1 reduction and approximately the initial 2250 winding constants. It is a repeatable numerical check, separate from the native-model search. At an inner step of 1 ms, this fixture gave the following envelope.

| Opposing external N m | Capability rad/s | Governed rad/s |
|---:|---:|---:|
| 0 | 2.970 | 1.450 |
| 1.125 | 2.727 | 1.450 |
| 2.025 | 2.533 | 1.450 |
| 2.250 | 2.485 | 0, tripped |

For this fixture only, available moving torque at target speed was 2.693 N m. Breakaway fell to 2.267 N m and the governed value was 2.170 N m. A larger assumed static friction coefficient of 0.14 prevented startup at 2.25 N m even though an already moving drive could continue. With reduced friction the motor-off test moved past the clearance that a locked gearbox could traverse.

| Inner step | Full-load capability rad/s | Rise ms | Nine-second reversing fixture mean W | Reversing travel rad |
|---|---:|---:|---:|---:|
| 1 ms | 2.48454 | 108.0 | 0.25394 | 1.58542 |
| 0.5 ms | 2.48515 | 106.5 | 0.25307 | 1.58538 |
| 0.25 ms | — | — | 0.25260 | 1.58537 |

The reversal fixture requests 0, 0.35, −0.35, 0.1 and 0 rad, each for 1.8 seconds under a constant −0.15 N m moment. Its numerical convergence does not establish accuracy on real waves. Calibration needs synchronized bus and phase currents, voltage, shaft and rotor positions, applied torque, winding temperature, breakaway and coast-down tests across gear orientations and lubrication states. Include short corrections, cold starts, reversals and repeated wake and fault cycles.

The original experiment passed 77 host Rust tests, including seven shaft tests. Its local logs and hashes are in `build/analysis/sailing-loop/worm-link`.

## Revised fixture checks and build evidence

For a focused controller regression the rounded 200:1 fixture retains the **original** motor and gearing while adding V2 control and electronics. After 100 ms of seated contact against 0.8 N m, command an 8 mrad correction in each direction. The original solver latched at 605 ms in both cases. The revised one reached 5.302 mrad in the requested direction, within the 3 mrad hold band, without a trip. Adding the approach floor to the breakaway controller cut stopped time in this test from 249 to 124 ms. The following table compares solutions at two integration intervals.

| Revised fixture, same original motor and gearing | 1 ms step | 0.5 ms step |
|---|---:|---:|
| Disabled mean at the bus | 3.100 mW | 3.100 mW |
| Nine-second reversal mean | 206.43 mW | 205.43 mW |
| Reversing travel | 1.58502 rad | 1.58505 rad |
| Peak overshoot during small reversals | 0.577 mrad | 0.541 mrad |
| Governed rate at 2.025 N m | 1.450 rad/s | 1.450 rad/s |
| Ungoverned rate from rest at 2.25 N m | 0, tripped | 0, tripped |

The revised fixture's ripple allowance reduces breakaway to 2.201 N m despite 2.613 N m predicted at speed. This is a different result from the original lumped loss model. It motivates checking both startup and moving torque. The reversal fixture provides a numerical comparison only. Mission-average power and coverage require coupled voyages.

The small-reversal fixture commands ±12 mrad with a 0.30 s position time constant. It exercised 36 steps across two integration intervals, both initial directions and constant loads of −0.15, zero and +0.15 N m. Every step woke once, remained active at most 368 ms excluding wake latency and returned to sleep without chatter.

A dormant seizure below the wake threshold remained unobserved. After a larger demand woke the drive, a persistent 5 mrad error against a seized shaft tripped after 500 ms of attempted motion. Alternating one-count measurement errors in either direction, repeated command reversals every 50 ms with no output motion and slow movement away from the requested angle all reached the deadline. Synthetic progress of one count every 150 ms toward the request avoided a trip. Other checks cover interrupted attempts, thermal shutdown, power loss with both signs of load and reacquisition of reports without clearing an inhibit.

Run `cargo test --locked` in `packages/sailing`. All 91 host tests passed. Focused tests include the shaft and transport in `src/river/worm.rs` and `src/river/sensors.rs` and the shared pilot in `tests/mems.rs`. Native and WebAssembly releases linked with Rust 1.99.0. The STM32 bench link command is

```sh
cargo build --locked --release --no-default-features --features board,economy,drive-health --bin u575 --target thumbv8m.main-none-eabihf
```

| STM32 debugger fixture | Loaded flash B | Static RAM B | Estimated visible stack B |
|---|---:|---:|---:|
| `board,economy` | 115,856 | 16,404 | 9,448 |
| `board,economy,drive-health` | 116,040 | 16,460 | 9,504 |

The original economy binary is byte-identical. The optional feature requires channel 6 on the W105 economy bench under policy word zero. The existing mailbox, clock and 16 KiB stack guard remain unchanged. The visible estimate sums direct-call frames from entry through control, predictive guidance and trigonometric helpers in the release disassembly. Indirect calls, interrupt nesting and actual stack high water need a board measurement. The 4 MHz timing budget still needs hardware evidence. Local logs and hashes under `build/analysis/sailing-loop` separate the board maps and pre-floor fixture in `worm-health-link`, the approach-only check in `worm-approach-link` and the final host and WebAssembly releases in `worm-progress-link`. The final changes affect only the simulator's local motor model. Only the shared vessel controller and health receiver run in the bench image. No local motor firmware, hardware testing or deployment is implied.
