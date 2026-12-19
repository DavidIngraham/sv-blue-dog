# Can a low-lead worm hold W105 without spending the savings in motion?

The [first search](worm_design.md) exposed two different shortfalls.
The low-demand 200∶1 gear needed 166.65 mW upwind, and its diameter
quotient of 12 allowed it to backdrive under low friction. Lower driver
loss alone cannot preserve the wing angle. This trial pairs a shallower
worm with power gating, explicit switching losses and a
[drive-health link](../../../models/verification-system/wing-health.sysml).
See the [paired scientific and fault results](worm_assembly_study.md)
and the [coupled equations and software tests](worm_physics.md).

[BlueDogWormAssembly](../../../models/verification-system/worm-assembly.sysml)
links the [holding-drive decision](../../../models/vehicle/decisions/design.sysml)
to [NR-01-W105](wing_feedback.md), its unchanged mass and the existing
combined-drive and paired coverage criteria. Its `Hardware`, `Inputs`,
`LargerMotor` and `Search` analyses extend [the original motor
columns](../../../models/verification-system/worm-drive.sysml). The comparison
screens both overall and upwind mean wing bus power below 150 mW, complete
idle power below 5 mW, holding, starting, coverage, retrieval and delivered
jam indications. A virtual screen cannot establish an installed rating.

## Start, move and hold

For a single start the tangent of the lead angle is the reciprocal of the
diameter quotient $q$. Reverse motion under load becomes possible in this
model when the effective coefficient of friction falls below $1/q$.
Once the gear is moving, use running friction. A successful static test
can hide reverse movement after power loss. Efficiencies below include
the assumed 90% pregear.

| $q$ | Lead | Critical coefficient | Start, 0.07 | Run, 0.05 | Hold from motion at 0.030 |
|---:|---:|---:|---:|---:|:---|
| 30 | 1.91° | 0.03333 | 29.0% | 35.9% | No |
| 32 | 1.79° | 0.03125 | 27.7% | 34.6% | No |
| 34 | 1.68° | 0.02941 | 26.6% | 33.3% | Yes |
| 36 | 1.59° | 0.02778 | 25.5% | 32.1% | Yes |

All four pass the **static** 0.035 inequality. The moving margin for
$q=34$ is just 0.00059. [Tests on a steel and bronze pair, pp. 5–6](https://scidar.kg.ac.rs/bitstream/123456789/20623/1/TM-2024-01-02.pdf#page=5)
inferred 0.047–0.080 for 42CrMo4/CuSn12, with the lowest friction at
2,500 rpm and the highest tested load. The wing drive would turn the
worm at only 415–831 rpm at target shaft speed. Using 0.05 running and
0.07 starting for a polished, lubricated pair is optimistic. Compare
0.07/0.10 and an adverse 0.10/0.14 at 50 °C and 10.8 V. The slippery
case 0.030/0.035 deliberately goes beyond those measurements.
Lubrication, vibration, shocks and wear can invalidate holding. No
independent restraint receives credit.

The [same experiments](https://scidar.kg.ac.rs/bitstream/123456789/20623/1/TM-2024-01-02.pdf#page=5)
also tested an aluminium alloy wheel. For each material, insert the
reported running range into $0.90(1-μ/q)/(1+qμ)$ with the same pregear.
These independent calculations describe moving efficiency, including
the pregear. They do not infer static coefficients from dynamic data.

| Steel worm and wheel material | Measured study range of inferred running μ | $q=34$ | $q=36$ |
|---|---:|---:|---:|
| 42CrMo4 / CuSn12 bronze | 0.047–0.080 | 24.1–34.6% | 23.1–33.4% |
| 42CrMo4 / A356 aluminium | 0.055–0.095 | 21.2–31.3% | 20.3–30.2% |

Both ranges lie above the running lock threshold on this geometry.
The higher losses of the aluminium pair can prevent a loaded turn.
The polished case is inside the bronze range. The 0.07 running case
is inside both. Neither pairing establishes breakaway, pitting, tooth
strength, corrosion resistance or wear under repeated small reversals
after long immersion. Test both pairs on the same geometry and grease
before taking any mass credit for aluminium.

The search keeps the 30–60 tooth wheels and tests 4–8∶1 pregears.
The [22GPT data](https://www.faulhaber.com/fileadmin/Import/Media/EN_22GPT_FMM.pdf)
suggest nearby single-stage ratios and up to 92% efficiency. Actual
ratios, fit, bearing losses, wheel strength and cold-start friction need
a drawing and tests. In particular, an integer ratio on this grid can
require a custom or multistage reduction.

The four 22 mm windings retain their [phase conventions](worm_design.md).
The larger [FAULHABER 3268G018BX4](https://www.faulhaber.com/fileadmin/Import/Media/EN_3268_BX4_DFF.pdf)
adds an 18 V winding operated at 10.8–12 V. Its 0.92 Ω and 67.6 µH
terminal values give 0.46 Ω and 33.8 µH per equivalent phase. Its
34.3 mN m/A and 2.63 A become 31.1 mN m/A and 2.90 A peak-phase
before ripple allowance. Its 63 g cm² rotor inertia reflects as
0.091 kg m² at 120∶1, versus 0.0155 kg m² for the wing. The
[mass calculation](../../../models/libraries/mechanics/mass.sysml)
with the [sizing parameters](../../../models/configurations/common.sysml)
gives $0.2 + 0.15 × 2.25 = 0.5375$ kg. The 290 g motor
leaves about 248 g for both reductions, three chokes, driver,
seals, wiring and housing. A matching single-stage
[32GPT](https://www.faulhaber.com/fileadmin/Import/Media/EN_32GPT_FMM.pdf)
is another 115 g before its flange. Its catalogue ratios of 3.6 and 4.5
bracket the modeled 4.0, with up to 93% efficiency. The remaining 133 g
is an integration risk. Space and stability remain open.

The additional 32 mm candidate pairs the supplier's **rounded** 3.6 ratio with
30 teeth, nominally 108∶1. The maximum input inertia with pinion of
274 g mm² adds 0.274 × 10⁻⁶ kg m² on the motor side. The total reflected
through 108∶1 is about 0.077 kg m². Only this combination includes
catalogue pinion inertia. The 22 mm motors and custom integer stages
retain the original omission. The 32GPT's typical no-load backlash of
0.6° contributes about 0.35 mrad after the worm. Confirm the exact
ratio, reflected inertia and combined 3 mrad clearance. At $q=34$ the
modeled running load requires about 0.205 N m from the pregear, below
its stated 1 N m continuous rating. The custom worm and its bearings
still need independent sizing.

The test separates ungoverned capability at 2.25 N m from governed
operation. The trial conservatively limits **gross** geared effort to
2.25 N m. The external 2.25 N m demand plus 0.02 N m bearing friction
already exceeds that, even before motor drag. A 1.45 rad/s capability
pass cannot establish delivery at full load under the installed rules.
The separate governed check asks for at least 1.3775 rad/s at 2.025 N m.
Resolving that gross-to-net mapping needs measured shaft loads. No
limit changes here.

For an independent check of the 3268 at 120∶1 and $q=34$, the
1.45 rad/s target corresponds to 1,662 motor rpm. Drag is 3.43 mN m.
At full external load with no governor, the required peak phase current
is $(2.27/(120 × 0.33284)+0.00343)/0.031095=1.94$ A. This requires
4.70 V peak phase including series resistance and cross-coupling, below
the 6.24 V ideal limit even at 10.8 V. At rest, allowing for ripple and
breakaway friction gives about 2.75 N m external before governance and
2.18 N m governed. At target speed the governed ceiling drops to
$2.25-0.02-120 × 0.33284 × 0.00343=2.09$ N m. The remaining 0.068 N m
margin at 90% load is small. This is a steady check. The rate governor
limits driven motion, while free movement across backlash can be faster.
The disabled-hold fixture checks settlement after power removal in
both directions. Compare coast distance separately. Voyage
`holdSlipRad` sums unpowered travel across many events.

Before the governor, the same 120∶1 calculation needs at least 21.74%
efficiency at rest and 22.20% while moving at target speed. This uses
the peak-current allowance after ripple and subtracts speed-dependent
rotor drag. For $q=34$ these are upper friction bounds of 0.0920 at
breakaway and 0.0895 while moving. For $q=36$ they fall to 0.0870 and
0.0846. The adverse static case of 0.14 exceeds both breakaway bounds.
Even the upper measured running value for A356 exceeds both moving
bounds. Cold static friction and low-grip coasting are separate risks.

At 108∶1 and $q=34$ the lower speed reduces drag but increases current
at target load to 2.14 A. Ungoverned breakaway falls to 2.48 N m.
The governed external ceiling at target speed is 2.11 N m. For 108∶1
the calculated upper friction bounds (start, moving) are 0.0799 and
0.0779 at $q=34$, or 0.0755 and 0.0736 at $q=36$. Even the high end
of the bronze range can defeat this option. A 3∶1 stage with 30 teeth
and $q=34$ gives only 2.06 N m nominal ungoverned breakaway. A lighter
or lower ratio drive must still start at load.

## Response time and jam indication

The search varies position response from 0.10 to 0.30 s and speed
response over 25, 35 and 45 ms. A proportional position loop can
keep the bridge awake while it creeps toward the final 3 mrad. Once
awake and outside that band, the [local servo](../src/river/worm.rs)
requests at least the hold band less one encoder count, divided by the
speed lag, 0.5 ms current lag and a fixed 2 ms integration guard combined.
That is about 0.095, 0.070 or 0.055 rad/s respectively. The request
still obeys the loaded rate limit and drops to zero inside the band.
The fixed guard is independent of the numerical step used in a trial.
To restart the stall timer the shaft must advance at least three counts
in the requested direction. A one-count jitter in either direction
cannot sustain the appearance of progress. The [fault tests](worm_physics.md)
cover the local latch, observation timing and recovery decisions.

## Local electronics at the drive supply

These are engineering allocations for an independent drive processor.
The ship's U575, wind, attitude and navigation electronics stay in their
existing [meter](drive_energy.md). The new profile replaces the old
160 mW active allowance and lumped inverter factor with this base and
the explicit losses below. Local 3.3 V and 6 V rails each assume 85%
efficiency at active load.

| Active load | Rail assumption | Wing bus mW |
|---|---:|---:|
| Local processor | 2.85 mA at 3.3 V | 11.06 |
| Analog amplifiers and converters | 5 mA at 3.3 V | 19.41 |
| Timers, clocks and I/O | 1.5 mA at 3.3 V | 5.82 |
| Rotor and output sensing | 2 × 3.4 mA at 3.3 V | 26.40 |
| Bridge control and bootstraps | 1.25 + 3 × 0.21 mA at 6 V | 13.27 |
| Health reporting and distribution | Bus allowance | 1.40 |
| **Awake base** | | **77.37** |

[STM32G431 tables 22, 60 and 74](https://www.st.com/resource/en/datasheet/stm32g431cb.pdf#page=78)
give the 26 MHz figure at 25 °C from SRAM with peripherals disabled.
At 85 °C that row reaches 6.9 mA maximum. Three normal-mode amplifiers
at 1.3 mA typical and two converters at 1 MS/s at about 0.19 mA each
including reference draw fit the analog allocation. Three amplifiers
at 2.2 mA maximum alone exceed it. A 10 mΩ shunt produces 10 mV/A.
Check offset and noise near zero, sampling during valid low-side windows,
settling and phase-current reconstruction. The assumed field-oriented
control loop at 20 kHz gets just 1,300 processor cycles per update.
The simulated 1 ms averaged solver proves neither timing nor stability.
There is no G431 firmware or board measurement.

[TI TMAG5170-Q1, pp. 5 and 27](https://www.ti.com/lit/ds/symlink/tmag5170-q1.pdf#page=5)
provides the 3.4 mA sensor current reference at 5.5 V. Applying that
current at 3.3 V is a proxy. Its native 1/16° output is coarser than the
model's ideal 14-bit wing encoder, about 0.022° per count. A switched
[Infineon TLE5501 bridge](https://www.infineon.com/assets/row/public/documents/30/49/infineon-infineon-tle5501-ds--datasheet-en.pdf#page=11)
at 1.67 mA typical at 5 V leaves some room for signal conditioning, but
its specified temperature error can reach 1° even with compensation.
The 3 mrad hold band is just 0.172°. Demonstrate *relative* precision
and absolute alignment, rotor phase delay and wake settling before
trusting the modeled duty cycle. Two direct 14-bit
[MT6701 devices](https://www.magntek.com.cn/upload/pdf/202407/MT6701_Rev.1.8.pdf#page=7)
at 10 mA typical would add 51 mW while active and require a fresh
wake-time study.

[TI DRV8300, pp. 7–8](https://www.ti.com/lit/ds/symlink/drv8300.pdf#page=7)
gives 825 µA typical, 1.4 mA maximum without external switches at
20 kHz plus 105 µA typical per switching bootstrap. The table uses
a provisional extrapolation to 40 kHz. Check the low-voltage version,
gate and bootstrap margin at 6 V. The higher-threshold variant would
not work here. With the driver powered but inputs low, even the
typical 800 µA would cost 5.65 mW through this converter. The driver
rail must switch off.

Complete standby assumes 1 mW distribution, 0.6 mW retention, 0.3 mW
shutdown leakage and 0.4 mW for 10 reports per second. A 16 µJ wing
poll every 20 ms adds 0.8 mW for **3.10 mW**. Poll energy must stay
below 54 µJ if those other loads hold. Each report gets 40 µJ, including
local transport. The separate vessel processor pays for each arrival.
A drive wake costs another 0.5 mJ and takes 5 ms. Include rail charging,
oscillator start and encoder acquisition when measuring those numbers.
The model can wait for the first valid health report without arming.
Stale reports after arming or detected trips lead to retrieval.
A jam without a motion request can remain latent.

## Why the phase inductors matter

[TI CSD17313Q2, p. 3](https://www.ti.com/lit/ds/symlink/csd17313q2.pdf#page=3)
bounds a 30 V switching device. At 4.5 V gate drive the specified
maximum resistance is 32 mΩ and maximum gate charge 2.7 nC. At 6 V
the trial uses 3 nC. Six gates cost 5.08 mW at 40 kHz and the assumed
500 pF effective capacitance per leg costs 8.64 mW at 12 V.
The latter is a proxy for nonlinear capacitance and recovery. The
supplier gives 140 pF typical output capacitance at 15 V and 6.4 nC
typical recovery at 4 A. Measure switching energy at actual currents,
edge rates, dead time and rail transients. At a 1 A current vector the
50 ns total edge and 200 ns dead interval add about 49 mW. Series
conduction adds about 153 mW at that instant before ripple, including
the shunt and a 60 mΩ choke per phase. Neither figure is a voyage mean.

The 150 mW average is 3.6 Wh per day of the same duty. At 1.45 rad/s
against **90%** load, a 108∶1, $q=34$ drive would require about 1.93 A
peak phase. The steady estimate at 12 V is 9.42 W mechanical including
drag and gear losses, 2.58 W winding, 0.57 W conduction and 0.19 W other
electronics, about 12.76 W at the bus. That would use the daily allowance
in **16.6 minutes** if every other second were at 3.1 mW. Size rails for
measured transients. Judge average energy from real trim duration and
load histories, including failed attempts.

Following [maxon's ripple discussion](https://support.maxongroup.com/hc/en-us/articles/360005046213-PWM-power-stage-Current-ripple-Motor-chokes),
bound triangular peak-to-peak current by $V/(4Lf)$ with total phase
inductance $L$. The nominal model uses a quarter of this envelope,
an unverified assumption about modulation. Reserve half the ripple
in peak current and charge its mean-square winding and path losses.
For the 2250S012BX4 at 12 V and 40 kHz the calculation gives

| Per-phase addition | Nominal ripple A | Full ripple A | Extra winding W at full ripple while active |
|---|---:|---:|---:|
| None | 0.597 | 2.389 | 1.105 |
| 84.3 µH | 0.162 | 0.648 | 0.081 |
| 150 µH | 0.103 | 0.413 | 0.033 |

Without chokes, moving to 20 kHz would double that 2.389 A excursion.
The [Bourns 2114-RC](https://www.bourns.com/docs/product-datasheets/2100_series.pdf#page=1)
gives 150 µH and 62 mΩ but only 84.3 µH at rated current. A
[Würth WE-HCF](https://www.we-online.com/components/products/datasheet/74437429203151.pdf)
150 µH part lists 42.74 mΩ maximum and typically loses 10% at 6 A.
Three 28 × 25 × 20.5 mm bounding boxes take about 43 cm³ before
clearance or routing. These are size and resistance references, with
application suitability still to establish. The assumed 150 µH
must be *effective* under bias. The adverse electronics case uses
108 µH, 80 mΩ chokes, 50 mΩ switches, slower edges, 100 mW active
base and poorer gate conversion. Full ripple and no choke are separate
sensitivities. They cannot exclude a worse combination, core losses,
or temperature rise inside a sealed drive.

## What to measure first

Begin with a weighed, isolated drive fixture. Measure complete supply
power during idle, individual polls, wake, stopped commands, full-load
starts and reversals. Record phase ripple and bus transients alongside
torque, rotor and wing angles, temperatures and health packet capture
and arrival. Include broadcasts, leakage and converter overhead in the
idle mean. Measure start, running and reverse friction independently
before fitting the remaining losses. Challenge the fit on withheld
electrical duties and on both signs of moment after disabling a moving
drive. Hold long enough to distinguish coast from creep. Repeat cold,
warm, lubricated and under vibration. Survey sensor alignment and
fault timing at low rail voltage before interpreting the recovery count.

## Checks to reproduce

For this checkout use a fresh parse in the pinned OpenSysML tools.
From PowerShell, set this variable in the current process before
preparing or running the studies.

```powershell
$env:OPENSYSML_RECORD_CACHE = '0'
uv run python -m tools.boat_analysis.cli prepare
```

On the same inputs the default CLI reported four uniqueness errors
in the [simulator trade regression](../../../models/vehicle/verification/regression/simulator-trade-cases.sysml)
where the [parent features](../../../models/analyses/simulator-trade.sysml)
are ordered and nonunique. The pinned CLI with `-no-record-cache` and the
strict native service accepted them. Disabling the interface-record cache
keeps semantic checks enabled. The existing duplicate-name warnings
in the wave monitoring objective remain.

Use a fresh folder for each run. The `v2:2250S012BX4` preset exercises
the interface without a prior optimization. The commands below use the
separately frozen 35 ms alternate from the
[paired study](worm_assembly_study.md). Its 108∶1, $q=34$ drive has
0.24 s position response, a 12 mrad wake threshold and 10 ms dwell.
It avoided the primary 45 ms candidate's spontaneous trips on the
reserved ordinary jobs. It still missed three paired sampling locations.
These are demonstration inputs, with no promotion to the operating
configuration. An unprefixed winding still selects the original drive.

```sh
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 851640 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/assembly-challenger/selected.json --replay --output build/analysis/sailing-loop/assembly-replay
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/assembly-replay/batch.json --output build/analysis/sailing-loop/assembly-repeat
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 851640 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/assembly-challenger/selected.json --browser --output build/analysis/sailing-loop/assembly-live
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 851640 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/assembly-challenger/selected.json --wing-health-gap-ms 2000 3000 --replay --output build/analysis/sailing-loop/assembly-outage
uv run python -m projects.sailing.analysis.assembly_steps --evidence build/analysis/sailing-loop/assembly-secondary --output build/analysis/sailing-loop/assembly-steps --jam build/analysis/sailing-loop/assembly-jam
```

The [step check](assembly_steps.py) uses the exact recorded solver,
the first beat, rough-water and jam jobs from the confirmed alternate,
and the original source record. It verifies the input and binary hashes
and exact 10 ms outcomes before comparing 20, 10 and 5 ms hull steps
with the nominal and halved inner steps. Control and reporting rates
stay fixed. Enabling the jam trace must preserve its recorded metrics.
The earlier public runs bound their own model snapshots. An extra
jam command met an intermediate processor-selection binding error
during unrelated AIS changes. The binding has since changed to a
default. To keep the same installation and loads, the jam replay above
uses the verified original input and executable. Preserve those
receipts when preparing new studies.

## Replay observations for the 35 ms alternate

The public upwind example finished with all six cells and 70 eligible
readings in both engines. Native execution took 159.9 simulated seconds
at 171.75 mW mean wing power. Its repeat reproduced the full job,
metrics and 8,636-packet trace exactly. The offline browser ran for
159.8 simulated seconds at 176.32 mW. Use the native record for
quantitative comparisons. The browser recomputes the trajectory.
At matching 100 ms frames the recorded heading command first differs
by 0.000000119 rad at 25.7 s, the sail command by 0.000000238 rad at
28.7 s. At 106.5 s the browser has already entered a tack. It records
97 wakes and 55.82 s active against 88 wakes and 53.05 s natively.
The extra 0.198 mWh includes higher driver, mechanical, copper and
switching losses. Feedback can amplify small numerical differences.
The first underlying floating-point discrepancy is unresolved. Both
single-voyage means exceed 150 mW despite the lower upwind cohort mean.

Interrupting health captures from 2 to 5 s triggered retrieval at
2.2 s. Restoring reports did not restore authority. The separate sealed
jam example, seed 851654, first demanded motion at 13.705 s, latched
at 14.205 s and requested retrieval on receipt at 14.400 s. Both ended
waiting for the team. Live, recorded, jam and outage displays were
checked offline in Chrome.

The step pilot uses the first paired weather jobs in the study. They
have different forcing from the public upwind example even where the
seed matches. All 18 runs finished with six cells. Across the six
resolution pairs, the alternate averaged 135.56–140.09 mW on the
beat and 283.20–285.27 mW in rough water. Upwind eligibility ranged
from 75 to 76. The reference wing ranged from 267.32 to 271.44 mW
and 472.96 to 474.04 mW respectively. These ranges preserve the
ranking on two trips. They do not establish monotonic convergence
or statistical bounds on the campaign.
