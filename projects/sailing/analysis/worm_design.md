# Selecting a brushless wing drive for W105

A worm can cut idle current only if the gear holds without the motor **and**
the electronics actually go to sleep. Friction that helps hold can prevent
starting. The most important test is a loaded start at the wing spindle,
including the existing torque governor.

The [design decision](../../../models/vehicle/decisions/design.sysml) keeps a
holding drive open pending shock, wear, storm, capsize and recovery tests.
[BlueDogWormDrive](../../../models/verification-system/worm-drive.sysml) defines
a host-only candidate for [NR-01-W105](wing_feedback.md), the reversible
midchord crescent. Its `Inputs` and `Motors` are the source of every initial
drive profile. `Search` defines variations, challenges and cohort boundaries.
`Screen` checks paired virtual observations, including the previous
combined-drive and upwind screens. Its speed input describes motor capability
on a dynamometer. Even a virtual pass would leave governed authority, physical
holding and endurance open. See the [coupled results](worm_study.md) and
[dynamic equations](worm_physics.md).

## Motor conventions and operating point

The [2250 BX4](https://www.faulhaber.com/fileadmin/Import/Media/EN_2250_BX4_DFF.pdf)
and [2232 BX4](https://www.faulhaber.com/fileadmin/Import/Media/EN_2232_BX4_DFF.pdf)
are four-pole, 22 mm brushless motors. These are component bounds at 22 °C.
All variants use the same hypothetical 12 V bus. Higher-voltage windings
lose speed headroom at this supply.

| Winding | Terminal Ω | Terminal µH | Catalogue mN m/A | Rated A | Peak q-axis mN m/A | Trial limit A peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2250S012BX4 | 1.55 | 62.8 | 19.0 | 1.66 | 17.22 | 1.831 |
| 2250S018BX4 | 3.17 | 126 | 27.0 | 1.15 | 24.48 | 1.269 |
| 2232S012BX4 | 3.50 | 115 | 17.0 | 1.00 | 15.41 | 1.103 |
| 2232S015BX4 | 4.58 | 156 | 19.9 | 0.89 | 18.04 | 0.982 |

For the balanced star equivalent use half the phase-to-phase resistance
and inductance. Following [FAULHABER AN190, p. 4](https://www.faulhaber.com/fileadmin/Import/Media/AN190_EN.pdf#page=4),
peak sinusoidal phase current is $0.78\sqrt{2}$ times the DC equivalent.
Divide the catalogue torque constant by that factor to preserve torque.
The q-axis carries the torque-producing component of current. Dividing
$K_t$ by 1.5 gives peak phase back EMF per mechanical rad/s with this
coordinate convention. The change in torque constant agrees approximately
with [maxon's independent comparison](https://support.maxongroup.com/hc/en-us/articles/360006288554-Strength-of-BLDC-EC-motor-with-sinusoidal-commutation).
Rated currents assume reduced housing thermal resistance. The model caps
current at that converted value and uses full catalogue thermal resistances
for heating, winding heat capacity alone, and a 125 °C cutout. It neglects
temperature-dependent winding resistance, magnetic saturation, current
ripple and heating in adjacent electronics. A short trial cannot establish
continuous rating or safe repeated starts.

Motor drag is a constant plus a term linear in absolute motor speed.
For the 2250, 0.80 mN m plus 0.00026 mN m per rpm totals 1.52 mN m at
200:1 and 1.45 rad/s. The 2232 uses 0.46 plus 0.00011 in the same units.
Use rotor inertias of 1.00 and 0.51 × 10⁻⁶ kg m² respectively. The
[existing row 105](crescent-study.json) gives a provisional 1.087 kg wing.
With area 0.40 m² and aspect ratio 2.342, the uniform midchord estimate
$J=m A/(12 AR)$ is 0.01547 kg m². The 2250 rotor reflected through
200:1 adds 0.040 kg m². Doubling wing inertia tests uncertainty in the
mass distribution. Gear inertias remain excluded.

## Why use a pregear?

A direct single-start worm with the largest wheel tested, 60 teeth,
could transmit at most 1.89 N m before any loss using the highest
catalogue torque-current product in the table. The 2.25 N m external
load alone rules that out at the chosen current limits. The search
therefore adds a 3–8:1 pregear. The [FAULHABER 22GPT](https://www.faulhaber.com/fileadmin/Import/Media/EN_22GPT_FMM.pdf)
single stage offers nearby rounded ratios 3, 3.6, 4.5 and 6.6, maximum
efficiency 92% and a continuous 0.45 N m output rating. The 90% constant
in the model is optimistic at light loads. The integer grid represents
possible reductions, including custom gearing. A two-stage or unavailable
ratio would need repricing, revised efficiency and a new trial. The bare
motors weigh 65–105 g and this pregear about 44 g. Wheel, worm, bearings,
seals, electronics and enclosure must all fit within the provisional
0.538 kg drive allowance or the boat mass and stability must be rerun.

The quotient is worm pitch diameter divided by module. The table gives
effective worm efficiency before the pregear for one start and assumed
coefficients of 0.10 at breakaway and 0.07 running.

| Diameter quotient | Lead | Breakaway | Running | Below 4° |
| ---: | ---: | ---: | ---: | :--- |
| 12 | 4.76° | 45% | 54% | No |
| 14 | 4.09° | 41% | 50% | No |
| 16 | 3.58° | 38% | 47% | Yes |

[KHK's worm tables, p. 4](https://khkgears.net/pdf/worm-tech.pdf#page=4)
give 40%, 45% and 48% for the SWG1-R1 at 300, 600 and 900 worm rpm.
The trials span about 415–831 rpm at the target rate. The optimistic 54%
case needs particular scrutiny on small trim movements. The starting/running split approximates speed dependence
with two regimes. KHK describes 4° or less as a typical single-start
self-locking region subject to materials and lubrication. All three
pass the nominal static inequality, only one is below 4°, and none
satisfies it with the degraded coefficient 0.035. A separate restraint
would add mass and likely affect release, power use and emergency response.
Tooth contact stress, service factor, manufacturer torque rating for the
exact pair, lubrication and ingress resistance are still unresolved.

For the initial 2250S012BX4 at 200:1 and quotient 14, setting current
to the provisional motor limit gives about 2.27 N m external breakaway
after drag. This leaves only 0.02 N m margin on the demand. The pilot's
unchanged 2.25 N m torque command cap reduces breakaway to about 2.17 N m.
An ungoverned target-speed pass cannot resolve that discrepancy. The
governed 90% point at 2.025 N m tests a lower demand. Increasing authority
would require separate mechanical, overload and safety review.

### Independent check on the search leader

The [duty study](worm_study.md) carried the 2250S012BX4, 40 teeth,
quotient 16 and **8:1 pregear** forward. This 320:1 design needs a
custom stage or a new search on available ratios. At 1.45 rad/s the
rotor turns at 464 rad/s. Running efficiency is 42.27% including the
pregear. W105 specifies a 2.25 N m shaft rating. This trial conservatively
caps gross geared electromagnetic effort there, before internal losses.
The mapping needs load-cell validation. No higher effort is authorized.
Subtracting
0.020 N m of bearing loss and 0.264 N m of reflected rotor drag leaves
**1.966 N m** for the external load at this rate. The analytical
breakaway limit is 2.142 N m. This explains the dynamometer's 0.819 rad/s
at 2.025 N m and trip at 2.25 N m despite adequate raw motor capability.
The gross ceiling in this simulation cannot be interpreted as available net output.

For an independent steady calculation with the governor removed, set
the q-axis current to the sum of motor drag and reflected external
and bearing torque, divided by the peak torque constant. Include the
d-axis voltage for inductive cross-coupling and multiply the phase
voltage magnitude by the square root of three for minimum bus voltage.
The second line changes efficiency alone to the 22GPT maximum for its
first two-stage option, holding ratio fixed. This isolates conversion
loss without pretending that the catalogue 9:1 unit fits.

| Pregear efficiency | Net start N m | Current at 2.25 N m and 1.45 rad/s | Minimum bus V | Steady bus W |
| --- | ---: | ---: | ---: | ---: |
| 90% | 3.364 | 1.088 A | 10.689 | 11.35 |
| 84% | 3.138 | 1.157 A | 10.782 | 12.17 |

Only 18 mV separates the latter estimate from the trial's 10.8 V sag
before hot copper, switch drops or further wiring loss. Instantaneous
mechanical output at this demand is 3.26 W. With all other time spent
at 3.6 mW standby, 11.35 W bursts could occupy at most about 1.29% of
elapsed time under the 150 mW target. Actual trim histories have
variable loads, repeated wakeups and varying duty.

The independently identified faster option keeps the 2250S012BX4
but uses 200:1 with quotient 12. Nominal equivalent pairs are 40 teeth
with 5:1 or 50 with 4:1. The same calculation gives 2.165 N m governed
breakaway and 2.082 N m governed at 1.45 rad/s. That leaves 57 mN m
at the reduced 2.025 N m point and a deficit at full demand.
The 4.76° lead is above the supplier's usual static-lock region.
The lower reduction also cuts reflected rotor inertia from 0.1024 to
0.0400 kg m². Recheck tooth rating, backlash, noise and slip before
trusting that speed or the 0.012 rad wake threshold.

## What has to sleep?

The [power meter](drive_energy.md) substitutes the worm assembly at the
equipment bus once. Keep the central vessel controller, instruments and
battery reserve separate. The local field-oriented controller belongs
to the drive.

| Wing assembly at rest | Bus allocation | Assumption to test |
| --- | ---: | --- |
| Bridge and interface | 0.12 mW | Deep sleep, no periodic PWM |
| Angle monitoring | 1.20 mW | Rotor channel gated, duty-cycled wing watch |
| Local controller | 0.48 mW | Sleep with command and alarm wake |
| Local supply and leakage | 1.80 mW | 150 µA total bus input at 12 V |
| Complete standby | 3.60 mW | Leaves 1.40 mW against a strict 5 mW target |

The [TI DRV8316 data sheet, pp. 7–8](https://www.ti.com/lit/ds/symlink/drv8316.pdf#page=7)
gives a 1 ms wake time and the following supply-current bounds with
the on-chip buck disabled in active operation. Typical values use
TI's test conditions, including 24 V where unspecified. Multiplication
by 12 V shows the budget scale if those currents carry over to W105.

| Driver mode | Typical at 25 °C | Maximum at 25 °C | Broader maximum | Bus estimate at 12 V, typical to broad maximum |
| --- | ---: | ---: | ---: | ---: |
| Deep sleep | 1.5 µA | 2.5 µA | 5 µA | 0.018–0.060 mW |
| Enabled, inputs low and SPI off | 4 mA | 5 mA | 10 mA | 48–120 mW |
| Driving at 25 kHz PWM | 10 mA | 13 mA | 16 mA | 120–192 mW |

Only the sleep case fits the allocated standby. At the broad operating
maximum, the bridge alone exceeds the assumed active electronics budget.
The 25 kHz example sets a scale for pulse-width modulation (PWM).
The numerical motor step and the physical switching period are distinct.

[TI application brief SLYA071, Table 1](https://www.ti.com/document-viewer/lit/html/slya071)
estimates 297 µA for a dual-channel TMAG5170-Q1 with a 1 ms watch
interval. Using that current at an assumed 3.3 V and 90% local conversion
would consume about 1.09 mW of the 1.20 mW monitoring allowance. At
5 V the same calculation gives 1.65 mW. The sensor's
[data sheet, pp. 5–6](https://www.ti.com/lit/ds/symlink/tmag5170-q1.pdf#page=5)
lists 292 µA at 5 V, two channels, 1 kHz and averaging code 000.
It lists 3.4 mA in active mode at 5.5 V. One continuously powered
angle sensor can exceed the entire standby budget. Rotor alignment on
wake, angular precision, valid sampling rate, filtering, alarm latency
and real combined rail currents still need a fixture. The simulator
has ideal local angle and speed observations. In particular,
[the A2 variant's X–Y specification](https://www.ti.com/lit/ds/symlink/tmag5170-q1.pdf#page=9)
gives ±0.40° at 25 °C with averaging code 101. That is comparable to
the 0.40° wake band and larger than the 0.17° hold band. Those accuracy
and low-power entries use different averaging. Calibrate fixed error
and measure jitter, false wakes and missed slip under actuator fields.

The 160 mW active overhead is ambitious. For example, two sensors at an
assumed 3.4 mA each on 3.3 V with 90% conversion would leave only 15 mW
for the local controller and other active services after the bridge.
Measure PWM-dependent drain and no-load torque independently to avoid
charging the same loss twice. At these provisional overheads the
energized fraction must stay below 93.6% even at zero shaft power.
Charge 0.5 mJ extra per wake and 5 ms of wake delay. A separate 30 mW
idle case exposes the effect of leaving more circuitry powered. The
model treats these budgets as assumptions, with no component selection
or measured standby implied.

### Can a bridge substitution close the gap?

With the [paired study's](worm_study.md) motion, loss terms, wake energy
and standby fixed, the 320:1 drive needs the **entire** powered electronics
package below about 83 mW in the ordinary mix and 49 mW upwind. For the
faster 200:1 option the ceilings are 146.5 and 122.8 mW respectively.
Subtract 120 mW typical for the DRV8316 and the faster upwind case
leaves under 3 mW for both sensors, processing and rails. The
illustrative 145 mW bridge-plus-sensors sum would already mean
149.3 mW ordinary and 159.9 mW upwind, before local processing.
The assumed set cannot credibly clear both thresholds. These are
sensitivities at unchanged duty, with no physical power measurement.

The [STSPIN830, Table 5](https://www.st.com/resource/en/datasheet/stspin830.pdf#page=5)
illustrates why a lower quiescent current alone is insufficient. The
2.7 mA enabled figure is specified **without commutation** at 36 V,
25 °C. It also lists 1 Ω typical for a high-side and low-side pair at
21 V and 1 A, versus 95 mΩ for the DRV8316 under its own conditions.
For balanced sinusoidal currents the first-order conduction loss is
$0.75 I_{peak}^2 R_{pair}$. At the faster option's hypothetical
1.44 A peak steady loaded point this gives roughly 1.56 W versus
0.15 W before switching losses. Those estimates would replace part
of the current efficiency assumption. Adding them to the existing
conversion losses would count some losses twice. A useful fixture
should measure total supply power during representative reversals,
low-speed tracking, wake and sleep while retaining the same demands.

## Reproduce the hardware hypothesis

After [preparing the model](../../../README.md), any motor code above runs at
the initial 200:1, quotient 14 setting. The CLI binds the W105 1.45 rad/s
rate and enables V2 dynamic power. The ordinary `sail` command retains
its original plant. Run the [selection study](worm_study.md) before
using `selected.json`. The margin comparison also produces `fast.json`.
Use new output folders.

```powershell
uv run python -m tools.testing projects/sailing/tests/test_worm_drive.py
uv run python -m tools.boat_analysis.cli sail straight --policy economy --worm-drive 2250S012BX4 --step-ms 10 --replay
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 712140 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/worm-selection/selected.json --replay --output build/analysis/sailing-loop/worm-replay
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/worm-replay/batch.json --output build/analysis/sailing-loop/worm-repeat
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 712140 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/worm-selection/selected.json --browser --output build/analysis/sailing-loop/worm-live
node projects/sailing/replay/check.mjs build/analysis/sailing-loop/worm-live
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 712140 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/worm-margin-final/fast.json --replay --output build/analysis/sailing-loop/worm-fast
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 712140 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/worm-margin-final/fast.json --browser --output build/analysis/sailing-loop/worm-fast-live
node projects/sailing/replay/check.mjs build/analysis/sailing-loop/worm-fast-live
uv run python -m projects.sailing.analysis.worm_steps --selected build/analysis/sailing-loop/worm-selection/selected.json --fast build/analysis/sailing-loop/worm-margin-final/fast.json --output build/analysis/sailing-loop/worm-steps
```

A profile file must contain one complete grid point or an identified
sensitivity, in the same flat SI format as `job.worm`. The CLI rejects
partial motor changes. The browser's **Telemetry** panel and exported
trace contain drive states. The native replay plots requested and achieved
motion, q-axis current and torque. Use integrated `metrics.worm.busWh`
for energy and the motor summary for inner-step peaks. The plotted frames
are samples. A repeat checks the original jobs, metrics and traces when
sibling results are present.

## Numerical sensitivity

The [step pilot](worm_steps.py) compares the standard CLI upwind and
rough-water cases with swell, seed 712140. It crosses hull steps of
20, 10 and 5 ms with 1 and 0.5 ms drive steps. The existing reference
plant has only the three hull resolutions. All 30 runs finish with six
sampled cells. No worm drive trips. The table gives the range of
elapsed-time mean wing demand across resolutions.

| Route | W105 meter | First freeze, 320:1 | Faster, 200:1 |
| --- | ---: | ---: | ---: |
| Upwind | 299.9–303.8 mW | 222.1–233.4 mW | 183.8–191.2 mW |
| Rough | 318.8–320.8 mW | 225.2–227.4 mW | 197.3–207.8 mW |

The ranking holds on these two jobs. Upwind eligibility varies between
72 and 74 readings, including the reference. Mean power does not
converge monotonically. The 10.5 mW rough-water spread on the faster
drive is material compared with its 6.1 mW miss on the separate
ordinary cohort. This two-route pilot supplies neither a confidence
interval nor an error bound for that cohort.

The first-freeze upwind native repeat exactly reproduced the job,
metrics and 6,900-packet trace. With the same 10 ms job, live Chrome
and WebAssembly finished at 156.6 s, 73 eligible readings and 220.90 mW
versus 156.8 s, 74 and 222.14 mW in the native run. Both covered all
six cells. The first differing recorded heading command at 48.3 s
differs by 0.000000119 rad. For the 200:1 option the browser and
native jobs both produced 74 readings and six cells. Browser mean
was 192.51 mW over 156.8 s versus 189.15 mW over 157.0 s natively.
Feedback can amplify small numerical differences. Use the native
replay for the recorded quantitative
comparison. The live browser computes its own trajectory.

## Bench evidence still needed

For calibration, log time-aligned bus voltage and current upstream of
the complete assembly, phase currents, both angles, local permit and
trip state, shaft load and winding temperature. Identify static
breakaway and reverse slip at both load signs, then moving efficiency
versus speed and load, before fitting residual drag or wake loss.
Repeat cold, hot, lubricated, worn and vibrated. Use separate starts,
reversals and recorded sailing histories to challenge the fit. Require
evidence that the drive detects a jam, reports it to the vessel and
leaves a recoverable wing angle on loss of power. A simulated local
trip alone cannot demonstrate that behavior.
