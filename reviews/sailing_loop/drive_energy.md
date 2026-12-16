# What does each movement cost?

The [meter](../../packages/sailing/src/river/dynamic.rs) estimates electrical
demand of the state sensors, the vessel controller and two drives on
NR-01-W105. The [SysML experiment](../../models/verification-system/drive-energy.sysml)
records the provisional motor parameters and two executable checks.
[State power](state_power.md) compares component profiles and voyage
outcomes. [Control alternatives](low_power_control.md) explains how the
controller can avoid unnecessary motion.

## Which watts to compare

The V1 sailing budget charges a fixed moving overhead above 0.01 rad/s,
uses the magnitude of torque times speed and assigns a companion computer
allowance by operating mode. It remains available. The opt-in V2 meter
distinguishes the following boundaries.

- `dynamic_power.wh.drives` is wing and rudder energy at the equipment bus,
  including converters and quiescent drivers. Divide by elapsed hours for
  the [existing actuator screen](../../models/verification-system/actuator-energy.sysml).
- `state` adds the controller, GNSS board and antenna, accelerometer,
  gyroscope, magnetometer, wind sensor and interface and regulator idle
  loss. `scoped = state + drives`. The attitude board supplies real state
  information even when collision sensing is outside the comparison.
- The complete bus adds residual support and attitude-carrier demand, the
  unspent part of each original equipment allowance, retained loads,
  active payload, solar support and any disabled safety floor. Each of
  housekeeping, GNSS, wind and attitude draws the larger of its original
  allocation and its detailed estimate including associated residuals.
  This keeps the companion computer, perception devices, signaling, records
  and telemetry in the vessel budget. Overlap gets counted once. A
  hypothetical MCU saving below the housekeeping allocation does not
  reduce battery withdrawal.
- Battery withdrawal follows the existing direction-dependent efficiencies,
  self-discharge, charge and capacity limits and optional shadowed solar
  generation. Only the complete budget feeds simulated battery status.
  Neither the meter nor scenario truth enters the control law.

The controller reports packet counts including invalid envelopes, extra
inertial updates from delayed navigation fixes, and actual feedback and
planner invocations. Scan packet handling still counts as CPU work.
Collision sensing and companion processing remain outside the state
subtotal. The activity counts do not estimate the detailed work of a
contact solver, vision processor or radio. A conditional cycle budget converts this activity
to active time at the selected clock. Unfinished work carries forward.
Residual time is charged at sleep current. An overrun means the estimated
work queue exceeded one control period. Commands still run on schedule
in the simulator. Neither CPU occupancy nor control deadlines have been
measured on the board. Sensor supplies stay on across packet losses.
The acquisition current window is a power hypothesis independent of
synthetic fix availability.

The last grant has no following interval. The energy counts in
`dynamic_power.activity` therefore exclude any zero-duration terminal
grant. Each trace frame shows that grant's own `activity`, the preceding
interval's `watts` and cumulative `wh`. Peaks are maxima over integration
intervals, calculated separately for each component and simultaneous
total. They exclude switching transients, inrush and short circuit events.

## Drive physics

Take positive torque in the encoder direction. The simulator uses the
signed aerodynamic moment about the wing shaft. For the rudder it projects
force onto the chord normal and applies the stock-to-load offset with the
opposite sign, since increasing encoder angle turns the chord toward
negative body yaw. With external torque T and rate ω, moving drive torque
against the load is `max(0, friction − sign(ω) T)`. Water or wind doing
positive work can offset friction. Surplus work is dissipated, with no
battery regeneration. A backdrivable servo also pays copper loss for the
estimated braking effort.

The output torque constant K includes transmission efficiency η.
The output-speed back EMF is `K |ω| / η`. This follows the relationship
between SI torque constant and back EMF in
[maxon’s motor constants](https://support.maxongroup.com/hc/en-us/articles/360005873794-Motor-constants)
and the friction current in
[Portescap’s DC motor model](https://www.portescap.com/en/products/brush-dc-motors/brushed-dc-motor-basics).
Efficiency sweeps at fixed reduction scale K proportionally to η.
Motor current combines free-running and torque current. Below 0.01 rad/s
a continuous blend approaches static hold demand. An unpowered mechanical
lock needs no winding current but still pays the enabled driver cost.
An active hold draws `abs(T)/K`. Disabled drives pay only their specified
standby loss. This accounting retains the existing mechanically held
post-inhibit plant assumption.

The current cap is the lesser of the configured driver limit and available
voltage headroom divided by winding resistance, bounded below by zero.
A jam under command requests current limit at zero speed. Electrical rail
power is the output-equivalent motoring work rate divided by η plus
`I²R`. Convert that sum to bus power before adding driver overhead.
`mechanical_wh` includes equivalent free-running and friction losses.
It is the sum of `free_wh`, `friction_wh` and `opposed_wh` delivered by
the motor after the speed blend and any current clipping. `assist_wh`
records incoming mechanical work separately. It never appears as
electrical income. `peak_effort_nm` is the current-derived output torque
after subtracting moving free current. `above_rating_s` checks that
estimate against the installed wing rating, separately from external
load and voltage-limited time. No equivalent installed rudder rating is
asserted in this meter.
The electrical meter flags limited intervals. Those trajectories still
use the plant's original torque block and achieved motion. Exclude an
unsupported trajectory from any claim of drive feasibility. No voltage
sag, thermal foldback, winding inductance, lash or learned motor map
has been validated.

## Check against a published gearmotor

[Pololu 37D, item 2829](https://www.pololu.com/product/2829/specs) reports
67 rpm at 0.20 A unloaded at 12 V (2.40 W). Its maximum-efficiency point
is 58 rpm, 6.5 kgf cm and 0.72 A (8.64 W electrical). Its recommended
operating load is limited to 10 kgf cm, about 0.98 N m. An illustrative
additional 4.19:1 reduction at 85% efficiency would place the loaded
point near 1.45 rad/s and 2.27 N m. A mount, transmission, controller,
waterproofing and usable reverse holding are all unresolved. The vendor's
extrapolated 5.5 A stall value cannot establish safe jam operation.

For comparison the generic W105 hypothesis at 1.45 rad/s alone, without
external load or bearing friction, implies 0.17 A at 5.78 V or 0.98 W on
the motor rail. At 2.25 N m total resisting torque it implies 1.67 A at
8.78 V or 14.66 W. Both remain below its assumed 2 A current limit.
These differ substantially from the vendor example. The unloaded speeds
also differ. Matching torque and speed at one point cannot identify
the whole drive map.

The 37D sensitivity approximates resistance from 12 V / 5.5 A. Its
effective torque constant is the published load divided by the
0.52 A current rise and multiplied by the added reduction and efficiency.
This gives about 4.36 N m/A. Unloaded speed and voltage after winding loss
give about 6.90 V/(rad/s) referred to the final shaft. Their ratio sets
the effective gearbox efficiency. The meter assumes active holding for
this comparison. Substituting these parameters into the same equations
gives approximately 8.3 W at 2.25 N m and 1.45 rad/s. It is a sensitivity
fit through sparse catalog data, with no new design selection or field
credit.

## Why leave the driver floor in place?

Each enabled axis retains the provisional 0.10 W driver allocation,
even when an encoder holds still. As a scale check, the
[TI DRV8874 data sheet, pp. 5–6](https://www.ti.com/lit/ds/symlink/drv8874.pdf#page=5)
specifies 3 mA typical and 7 mA maximum active supply current at 24 V
with both control inputs low. That is 72–168 mW for the chip in this
condition. The data sheet also lists a 1 ms turn-on time and typical
100 milliohm resistance per conducting switch at 25 °C. At 2 A a full
path through two such switches could dissipate 0.8 W during conduction.
The model uses an aggregate conversion efficiency and does not add this
specific device's losses. Its 24 V chip figures cannot substitute for
the complete driver, encoder and inhibit circuit on a proposed 12 V
rail. Before crediting sleep, measure complete-board idle and wake
energy and establish how both axes hold position and respond on wake.

## What does a jam cost before detection?

In the [fault probes](../../tests/tooling/runtime/test_drive_energy.py),
the same straight MEMS economy reach at seed 21897 used 0.00238 Wh of
wing energy when healthy and 0.09859 Wh when the shaft seized at 12 s.
The latter run finished at 55.8 s without requesting retrieval.
The [pilot controller](../../packages/sailing/src/lib.rs) checks sustained
tracking error above 0.22 rad without measured progress for 3.5 s.
The [plant](../../packages/sailing/src/river/plant.rs) can already report
a blocked shaft under demand above 0.01 rad. Small repeated demands can
thus keep a jam energized without tripping the servo monitor.

The post-trim case accumulated **39.1 s stalled at the assumed 2 A cap**.
That is 8 W of winding heat and 8.99 W at the bus including conversion
and driver loss. The inferred 3.0 N m effort exceeds the 2.25 N m rating
throughout the stall. The meter flags this in `above_rating_s`.
`limited_s` is zero because the stalled drive requests exactly its
current cap and the supply can deliver it. In the early seizure probe
at 0.1 s, the controller eventually requested retrieval after accumulating
42.8 s of stall. These exposures call for measuring stall protection
and temperature, then reviewing a current or energy trip independently
of the tracking-error monitor. Neither run establishes a safe duty cycle.

## How sensitive are the estimates to integration time?

The [step check](drive_convergence.py) varies the maximum time step on
the two public swell scenarios at seed 6521. Each cell reports mean
wing / rudder bus watts over the entire voyage. Capture boundaries
and 100 ms controller grants stay fixed.

| Scenario and control | 20 ms | 10 ms | 5 ms |
| --- | ---: | ---: | ---: |
| Rough, economy | 0.376 / 0.643 | 0.376 / 0.644 | 0.376 / 0.644 |
| Rough, adaptive | 0.358 / 0.479 | 0.348 / 0.494 | 0.363 / 0.472 |
| Beat, economy | 0.275 / 0.268 | 0.279 / 0.260 | 0.276 / 0.270 |
| Beat, adaptive | 0.275 / 0.268 | 0.279 / 0.260 | 0.276 / 0.270 |

All 12 runs finished and sampled all six cells. From 10 to 5 ms,
combined actuator mean changed by +0.04% on rough economy, −0.83% on
rough adaptive and +1.43% on both beats. The individual axes on rough
adaptive moved in opposite directions. The rudder changed by 0.022 W.
The feedback trajectories diverged enough to move the finish by up to
0.5 s. These two cases cannot establish general convergence.

For the 10 ms adaptive beat, the native state subtotal was 0.262 W.
With drives it averaged 0.801 W and peaked at 7.04 W. The retained bus
averaged 27.58 W and battery draw averaged 30.67 W with no solar.
Native replay reproduced the job, metrics and trace exactly, including
6,626 received packets. The offline browser ran the same inputs to
150.5 s versus 150.6 s native. Both completed with 69 eligible samples
and no near miss or collision. The browser's subsystem mean was
0.80076 W versus 0.80100 W native. Their command histories differed.
Use one execution target for paired comparisons.

## Calibration

For calibration, synchronize winding current, bus current and voltage,
command, encoder rate, load-cell torque, temperature and enable state.
Measure both directions at no load, with resisting and assisting loads
and at static hold. Fit free current, K, resistance and efficiency on
one set of runs. Check reversals, disabled intervals, converter input
and thermally safe current-limited tests on separate runs. Validate
the controller current with instrumented wake timing, delayed observations
and mode transitions. Reconcile complete battery withdrawal and bus
imports over a held-out mission before transferring any result to the
[installation energy model](../../docs/energy.md).

## Reproduce the pilot

Run in the prepared checkout using new output paths. The browser computes
the voyage locally. In **Telemetry**, compare state and drive power against
the full bus. **Trial setup** offers the V1 budget and the original
economy controller for comparison. Switching to a policy without the
V2 economy experiment removes the optional power and control selectors.
The native replay shows shaft demand, state load and full bus power
against battery withdrawal at the same grant times.

```powershell
uv run python -m tools.boat_analysis.cli sail beat --dynamic-power --low-power-control adaptive --swell --policy economy --drive-rate 1.45 --step-ms 10 --replay --output build/analysis/sailing-loop/drive-replay
uv run python -m tools.boat_analysis.cli sail beat --dynamic-power --low-power-control adaptive --swell --policy economy --drive-rate 1.45 --step-ms 10 --browser --output build/analysis/sailing-loop/drive-live
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/drive-replay/batch.json --output build/analysis/sailing-loop/drive-repeat
uv run python -m reviews.sailing_loop.drive_convergence --output build/analysis/sailing-loop/drive-convergence
uv run python -m tools.testing tests/tooling/runtime/test_drive_energy.py
```
