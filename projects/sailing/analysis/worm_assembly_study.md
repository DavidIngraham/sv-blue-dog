# Can a sleeping wing drive hold, move and report a jam?

For the NR-01-W105 crescent, a drive needs enough torque to wake and
correct a small trim error. If the pilot still cannot see a seized
shaft, the local controller can save its windings and leave the vessel
sailing with the wrong wing angle. I want those failures to remain
visible beside power, coverage and loaded speed.

The [existing decision](../../../models/vehicle/decisions/design.sysml)
leaves non-backdrivable gearing open. The
[candidate model](../../../models/verification-system/worm-assembly.sysml)
defines a drive, a search grid and a verification on paired measurements.
The [local report](../../../models/verification-system/wing-health.sysml)
provides evidence of a detected failure. It never grants actuation.
The fixed installation, economy pilot and MEMS navigation come from
the [W105 comparison](wing_feedback.md). The reference uses the W105
rate-limited shaft and [electrical meter](drive_energy.md). The other
comparator reconstructs the [previous 200:1 drive](worm_study.md)
with the same motor, gear, 20 ms dwell and 0.012 rad wake band.
I rerun both on the new weather. Their original records remain separate.

## Did either drive meet the objective?

**No.** The native screen failed both frozen choices on completion
and paired coverage. The primary 45 ms setting also failed on local
shutdowns. The 35 ms alternative is the more useful bench candidate.
It met the average power and standby targets and did not shut down
during ordinary sailing. It still missed a finish and three locations
that W105 reached. The previous 200:1 assembly captured five locations
the 35 ms drive missed. A gain elsewhere cannot compensate.

![Wing comparison with 35 ms response](assembly-study.svg)

Each column uses the same 384 unassisted NR-01-W105 voyages. A
completed strip requires a finish and at least one motion-eligible
observation in each of six cells. These counts describe opportunities
for measurements. They do not establish sample quality or bloom
detection. The RMS route error averages the individual voyages'
root mean square cross-track errors. The angle statistics use
enabled time at the beginning of each hull integration interval.

| Ordinary group including upwind | W105 | Previous 200:1 | Primary 45 ms | Alternate 35 ms |
| --- | ---: | ---: | ---: | ---: |
| Finishes | 384 | 384 | 372 | 383 |
| Complete strips | 356 | 357 | 343 | 354 |
| Eligible readings / attempts | 19,362 / 22,177 | 19,367 / 22,184 | 18,917 / 21,800 | 19,427 / 22,242 |
| Lost / gained vs W105 | 0 / 0 | 1 / 3 | 37 / 2 | 3 / 2 |
| Longer maximum gap vs W105, runs | 0 | 29 | 40 | 32 |
| Mean largest gap, s | 106.8 | 106.8 | 109.4 | 106.6 |
| Maximum gap, s | 204 | 204 | 280 | 204 |
| Mean route RMS, m | 3.266 | 3.267 | 3.299 | 3.269 |
| Wing, mW | 262.7 | 156.7 | 131.4 | 133.9 |
| Both drives, mW | 566.6 | 461.6 | 437.1 | 439.8 |
| State estimation, planning and drives, mW | 829.1 | 724.1 | 699.6 | 702.4 |
| Complete bus, W | 27.607 | 27.502 | 27.449 | 27.478 |
| Battery Wh per complete strip | 1.0528 | 1.0465 | 1.0675 | 1.0568 |
| Minimum reserve margin, Wh | 1,386.24 | 1,386.31 | 1,386.26 | 1,386.22 |
| Wing travel vs W105, % | 100.0 | 101.3 | 97.4 | 98.9 |
| RMS command error, rad | 0.0904 | 0.0924 | 0.0999 | 0.0989 |
| Enabled time within 0.01 rad, % | 73.1 | 70.7 | 67.9 | 67.6 |
| Enabled time above 0.22 rad, % | 2.1 | 2.1 | 2.5 | 2.4 |
| Longest error above 0.22 rad, s | 1.57 | 1.63 | 1.78 | 1.78 |
| Peak wing power in 10 ms, W | 6.30 | 4.39 | 4.72 | 5.16 |
| Local shutdowns | — | 0 | 9 | 0 |
| **Upwind finishes / complete strips** | **128 / 128** | **128 / 128** | **120 / 120** | **127 / 127** |
| Upwind wing, mW | 270.1 | 167.0 | 140.9 | 144.3 |
| Upwind drives, mW | 513.8 | 411.4 | 386.9 | 389.9 |
| Upwind battery Wh per strip | 1.9200 | 1.9131 | 1.9892 | 1.9352 |
| Upwind sleep, % | — | 55.0 | 63.7 | 64.0 |

Reserve margin is the remaining charge above the reserve on a single
short attempt. Each run starts afresh. There is no charging credit
and no demonstration of daily endurance. Both upwind completion rates
exceed 90%. Both also lose finishes relative to W105, which independently
fails the completion criterion.

### Where did the samples go?

At 45 ms the nine spontaneous stall reports cost 23 paired locations.
Three separate turn failures on upwind legs in swell cost nine more.
Five rough runs reached the finish but each missed one location.
Against the previous 200:1 assembly the 45 ms drive lost 40 and
gained three.

At 35 ms all 64 ordinary upwind runs finished. The upwind runs in
swell finished 63 of 64. Seed 851641 collected all six locations
but requested retrieval after a failed turn at 306.5 s. That event
did not coincide with a local drive trip. All three W105 cell losses
came from rough-water runs that did finish. The other two previous-drive
losses occurred at 851646 and 851653, both in the final cell.

The [same-time trace replay](worm_losses.py) changes only trace
collection and reproduces every metric in the six source jobs.
The sampler checks the size of vertical acceleration against
1 m/s² and tilt against 0.15 rad. Cell numbers start at zero.

| Seed | Cell | Sample time | W105 motion | 35 ms motion | Position along strip, m |
| --- | ---: | ---: | ---: | ---: | ---: |
| 851640 | 5 | 62 s | −0.593 m/s² | −1.060 m/s² | 50.95 → 51.05 |
| 851649 | 2 | 38 s | 0.1433 rad | 0.1597 rad | 29.01 → 29.08 |
| 851652 | 5 | 66 s | −0.916 m/s² | −1.041 m/s² | 51.96 → 52.10 |

The 35 ms drive finished each strip 100 ms earlier. Both boats
were still sampling at the relevant times. The two last-cell
misses fail the vertical acceleration test and the interior miss
fails the tilt test. Changing when the pilot declares a finish
would not make those samples usable. I would test a new sampling
strategy on fresh conditions before considering a change to
route timing. The motion criteria stay fixed.

### What did the shaft actually deliver?

The 35 ms alternative uses the 3268G018BX4 winding, a 3.6:1
pregear, one start, 30 teeth and diameter quotient 34. Both
frozen drives have a 240 ms position response, a 0.003 rad
hold band, a 0.012 rad wake band and 10 ms delay to sleep.
The [component check](worm_assembly.md) explains the mass,
friction and electrical hypotheses. The motor and listed pregear
leave about 133 g for the rest of the installed assembly within
the current mass allowance. That fit remains unproven.

| External resistance, N m | Bench rad/s | Governed rad/s | Bench peak W |
| ---: | ---: | ---: | ---: |
| 0 | 3.067 | 1.45 | 18.75 |
| 1.125 | 2.806 | 1.45 | 22.23 |
| 2.025 | 2.600 | 1.45 | 28.10 |
| 2.25 | 2.549 | 0 | 29.38 |

Under 2.25 N m load the unrestricted drive reached 95% of target
speed in 77 ms and encountered voltage and current limits in the
final 500 ms. Peak phase current reached 2.90 A. The gross installed
torque limit leaves 2.184 N m external breakaway at rest and about
2.11 N m at target speed. It provides 0.159 N m at start above the
90% external load and does not support a full rated start. The
full-load governed test tripped. Neither test establishes continuous
operation.

From rest both drives took up 1.5 mrad of play without sustained
rotation. After a power cut at ±1.45 rad/s the wing coasted
11.4 mrad (0.65°). Reversing the full load took up 3.0 mrad. These
numbers held in both directions at both friction settings. At a
running coefficient of 0.030 the computed holding margin above
1/34 is only 0.00059. Any real safety claim needs wear, shock and
lubricant tests and consideration of whether locking the wing is
acceptable during recovery.

### Which power savings could disappear?

![Upwind actuator losses](assembly-upwind.svg)

Upwind the 35 ms alternative used 144.33 mW. The 43.74 mW mechanical
term after gear loss includes equivalent rotor and shaft friction.
The separate gear loss is 38.08 mW. Local electronics cost
29.68 mW, winding heat 19.53 mW and inverter loss 12.97 mW.
Wake and magnetic field energy add 0.33 mW. Reported braking
energy receives no credit. The sparse monitor is part of electronics
and winding ripple is part of winding heat. The complete standby
assumption is 3.10 mW.

On all 384 voyages the alternate slept 61.9% of the time and
woke 24,922 times. The largest 1 ms equipment demand was 5.16 W.
Peak winding temperature was 25.76 °C from 25 °C ambient. These
short trials cannot test a continuous high load or sealed enclosure.
The pooled power hides route differences. The 35 ms wing used
50.6 mW on starts from rest, 52.9 mW going straight, 76.7 mW on
jibes, 136.3 mW on ordinary beats, 152.2 mW beating in swell
and 268.4 mW in rough water. Combined wing and helm power in
rough water was 1.18 W.

The sensitivities use a **different mix**. Each row runs the same
32 attempts across the last two draws on straight, rough and both
upwind routes. The second average in each power column uses the 16
upwind attempts within them. Trip and loss counts show 45 ms then
35 ms, all relative to the same sampled locations on W105.

| Change | 45 ms mW, all / upwind | 35 ms mW, all / upwind | Trips | Locations lost |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 147.8 / 143.4 | 147.6 / 144.2 | 0 / 0 | 3 / 0 |
| Lower friction | 130.6 / 128.0 | 133.3 / 132.1 | 0 / 0 | 0 / 0 |
| Hot, high friction and low voltage | 210.0 / 202.6 | 206.3 / 200.9 | 3 / 0 | 7 / 0 |
| Double wing inertia | 151.1 / 145.0 | 155.5 / 152.4 | 0 / 0 | 3 / 0 |
| 30 mW complete standby | 163.7 / 160.7 | 163.7 / 161.6 | 0 / 0 | 3 / 0 |
| 0.5 ms inner step | 147.9 / 143.5 | 148.5 / 145.3 | 0 / 0 | 3 / 0 |
| 0.07 running, 0.10 starting friction | 169.3 / 163.9 | 168.7 / 164.4 | 1 / 0 | 3 / 0 |
| 10.8 V only | 145.4 / 141.0 | 149.7 / 147.1 | 0 / 0 | 0 / 0 |
| Higher electronic losses | 167.1 / 161.2 | 169.0 / 164.2 | 0 / 0 | 0 / 0 |
| Full ripple envelope | 156.2 / 150.6 | 156.8 / 152.4 | 1 / 0 | 2 / 0 |
| No series chokes | 158.8 / 152.2 | 161.2 / 156.5 | 1 / 0 | 4 / 0 |

Even with no loss in this small stress group, the 35 ms drive
cannot start at 90% rated load with 0.10 static friction. Its
breakaway estimate falls to 1.897 N m. At 50 °C, 10.8 V and
0.10/0.14 running/starting friction this falls to 1.445 N m.
I would measure breakaway, losses on repeated small corrections and
complete standby on the assembled transmission before considering
a change to the installation.

### When did the vessel learn about a jam?

The [wing health interface](../../../models/verification-system/wing-health.sysml)
conveys the local result independently of command permission.
The 35 ms drive detected and reported all 24 isolated, exercised
seizures. The pilot requested retrieval in the same control grant
that accepted each report. The 45 ms drive did likewise, with
a longest delay of 4.1 s from seizure. All 24 injected seizures
tested each earlier controller too. W105 still finished ten
without retrieval. The 200:1 assembly finished nine despite a
local shutdown.

| Seizure after launch | First blocked demand after seizure | Detection after demand | Receipt after detection | Request after seizure |
| --- | ---: | ---: | ---: | ---: |
| 0.1 s | 205 ms | 500 ms | 195 ms | 900 ms |
| 12 s | 0–3,205 ms | 498–500 ms | 102–195 ms | 600–3,900 ms |
| 20 s | 0–4,005 ms | 500 ms | 100–195 ms | 600–4,700 ms |

These are eight 35 ms runs per row. The timer can already be
running on a correction when seizure occurs. That explains why
the measured interval can be just under 500 ms. The total wing
energy across these 24 attempts was 0.0241 Wh. Total battery
withdrawal was 4.79 Wh, including waiting for the team. The
additional 24 ordinary input-loss or interacting faults all
requested retrieval. Seven of the eight interacting faults also
tripped the local drive.

Each controller with the report link requested retrieval on eight
corrupt reports within 100 ms of injection, eight prolonged outages
within 200 ms and eight combined seizures and report losses within
200 ms. In the combined test the stale report caused retrieval.
One missed report caused no false request in eight tests. With no
report for the first five seconds the pilot waited to arm and all
eight attempts subsequently finished.

**No demand means no reliable mechanical diagnosis.** In the
last-interval test the 35 ms drive had no blocked request in any
of eight seizures. The 45 ms drive saw two blocked requests and
six with no opportunity. None lasted long enough to trip. Those
attempts all finished. The 24/24 exercised result does not imply
immediate detection, fault isolation or successful physical recovery.

### How far can these results travel?

The complete profiles and simulation inputs are experimental. The
two confirmation runs produced identical jobs, metrics and traces
for all 864 repeated W105 and previous-drive controls. Across all
752 new-drive and stress jobs only the selected speed response
changed in the input record. Each run replayed 88 representative
jobs with a different worker count and identical recorded outputs
after excluding host timing. No traffic was generated. These tests
cannot demonstrate collision safety, component reliability or the
practicality of an unattended mission.

The experimental configuration was recorded under native model hash
`8fc9b17ed9e3490a3fed66c26cee380146658e6d8ce2263f9b42f4c9c1dc0345`.
Changes to receiver and processor definitions after the runs mean
the saved model fingerprints are historical. Re-evaluating under
a later model requires a new binding and new evidence.

A later live-model check found that the wing search, mass,
centre of gravity, hardware, health interface and verification
on the same measurements were unchanged. The archived W105
selection carries a reserve of 54.255 Wh, operating demand of
30.460 W and holding demand of 22.606 W. At the time of the
check those values had changed to 52.921 Wh, 29.904 W and
22.051 W. The original budget and reserve results belong to
the recorded configuration. The strict launcher rejects stale
selections. Use the corresponding configuration and source
records for reproduction. A [separate demonstration](assembly_current.md)
registers the same assembly against the revised electronics budget
for one voyage and provides the live and replay commands. It does
not update the paired evidence.

## Which assemblies should go on the boat model?

The [assembly assumptions](worm_assembly.md) set the friction and
loss brackets. The [optimizer](../../../tools/boat_analysis/optimization/worm_assembly.py)
enumerates physical layouts, then shares simulations where gear pairs
produce identical numerical transfers. The [study](worm_assembly_study.py)
keeps each tooth combination visible. All choices share the same mass,
trim geometry and wing inertia hypothesis. A larger motor receives no
assigned mass penalty. That simplification makes a physical fit and
weight check essential.

I first apply 2.25 N m of opposing torque on an unrestricted dynamometer.
The approved 2.25 N m output limit, plus a further 0.02 N m of mechanical
drag, leaves no starting margin against that external load in service.
I repeat the test under the actual command limits at 90% external load.
The comparison asks for at least 95% of 1.45 rad/s at this second
point. The separate full-load capability test keeps the 1.45 rad/s
target. The two-second fixture can reveal a stall during a loaded start.
It cannot establish continuous thermal performance.

To check holding, I apply the rated moment in both directions on
an unpowered shaft, then start a fresh run in each direction. I request
1.35 rad of motion against 0.10 N m for 250 ms before cutting power.
The load then helps motion at 2.25 N m for two seconds before reversing
for two seconds. A stopped wing is insufficient evidence. I check
for motion at the cut, no sustained rotation afterwards, room before
the mechanical stop, reverse travel inside the gear play and zero
modeled running backdrive efficiency. I report coasting separately.
No storm or capsize limit on this excursion has been established.

I repeat the hold test at running and static effective friction
coefficients of 0.030 and 0.035. A worm with one start and diameter
quotient 30 or 32 passes the static lead-angle comparison but has
positive reverse efficiency once moving. Only quotients 34 and 36 in
this search can pass both coefficient checks. Effective friction
combines materials, lubrication, tooth form and surface condition.
These brackets are hypotheses.

## Keeping the comparison independent

* Eight reference duty histories from seed 491720 cover a reach, an
  upwind leg, that leg in swell and rough water. Replay uses each
  10 ms demand, signed load and permission. I compare a common control
  setting first, then vary settling time, wake error and position
  response on retained families. The motion guards require at least
  90% of reference travel and root mean square error at most 0.25 rad.
  Within each motor, gear ratio, lead, speed response and position
  response I retain both the lowest-demand viable setting and the one
  with the smallest tracking error. They can coincide. An apparently
  cheap replay with a shutdown cannot advance.
* The coupled challenge repeats three known rough-water losses and
  their mirror images. The seeds are 491720, 712151 and 712155. A
  missed location stays lost even if another location is gained.
  Additional design runs on 491720–491722 include launching, jibing
  and injected faults. I rank the bench and holding screens, safety
  events, jam response, completion and paired cells before power.
  The [extended search](worm_gain.py) uses up to 12 development
  finalists and repeats the full comparison on 491723–491726 for
  up to six. Where the primary criteria tie, I keep different gear
  ratios and response times. I rank on the worst mean demand from
  ordinary and upwind groups on both sets. These seven weather draws
  all inform selection.
* I preserve the ranking and chosen profile before applying seeds
  851640–851655. Six routes, two mirrored headings and two aerodynamic
  brackets give 384 attempts per arm, including 128 upwind. I divide
  total energy by total elapsed time, including unsuccessful attempts.
  For battery energy per covered strip the denominator counts only
  finishes with a motion-eligible sample in every cell. Biological
  validity remains open. No actor or false traffic contact is present.
* The last two draws repeat the component stresses on matched voyages.
  Seizure tests start at 0.1, 12 and 20 seconds. Report corruption,
  health loss, combined loss and seizure, one dropped report and delayed
  startup are separate tests. A final seizure uses the paired healthy
  run to inject a fault one hull interval before the end. That last
  case tests how observation ends, outside the ordinary jam comparison.
  The onboard controller never receives the future finish time or
  seizure flag.

## Why test the combinations that were set aside?

The final grid has 404 physical layouts, including five windings and
the additional 3.6:1 pregear on just the large motor. At each of
three speed response times the solver needs 324 distinct shaft tests,
because several tooth counts give the same transfer. Seven qualify per
speed response. I replay 2,268 combinations of these transfers,
position responses, sleep delays and wake bands. Of those, 2,151
pass the fixed-history motion and shutdown checks.

The power and tracking preferences send 364 settings to all six
coupled rough-water cases. None preserves every paired location.
Of the 21 that do regain the last cell at 712151, all miss the
last cell at both 712155 and the mirrored 491720. To check whether
shortlisting alone explains this, the [coverage check](worm_coverage.py)
starts the other 1,787 viable settings on the development case with
the most misses. Any single loss rules out full retention. Only the
settings that preserve those locations need the remaining cases.
Only 118 additional settings got past 712151. None preserved all
six cases. This is a limit of the tested combinations. A different
feedback law or transmission could still behave differently.

A second risk emerges when the wing is moving. Across 72 ordinary
development voyages per finalist, six of nine drives with a 45 ms
speed response shut down at least once. That is ten shutdowns in
648 attempts. The two 35 ms settings and one 25 ms setting experienced
none in 144 and 72 attempts respectively. Those counts use different
position responses and transmissions and cannot isolate the effect of
the speed loop.

Four 45 ms settings shut down on the same straight run, positive crosswind
at seed 491722, at 9.176–9.182 s. Peak load was below 0.44 N m, the
model reported no electrical saturation and the windings remained below
25.1 °C. Each reported a stall to the pilot at 9.3 s. Their paired
12 and 20 s seizure tests reproduced this early failure before the
injected jam. I exclude those eight alarms from successful jam reports
and count all eight attempts as failures. A stall report means the
encoder did not show enough progress. The available measurements cannot
resolve whether gear play, static friction or a reversal caused it.

## Which options went to confirmation?

The six remaining assemblies all wait 10 ms before sleeping and wake
at an error of 0.012 rad. The numbers in each loss column are missed
locations relative to the matched W105 and previous 200:1 attempts,
respectively. The two columns come from different design draws.
All six also missed one W105 location in the rough-water regressions
and regained two of the previous drive's three misses.

| Ratio and quotient | Position and speed response, ms | Losses, 72 attempts | Losses, 96 attempts | Upwind mW in each set | Trips, 168 attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 108, 34 | 240, 45 | 0 / 0 | 0 / 1 | 142.0 / 140.4 | 0 |
| 108, 34 | 240, 35 | 0 / 0 | 0 / 0 | 144.9 / 143.7 | 0 |
| 108, 34 | 200, 25 | 0 / 0 | 0 / 0 | 146.5 / 144.5 | 0 |
| 108, 34 | 200, 35 | 0 / 0 | 0 / 1 | 146.0 / 146.9 | 0 |
| 108, 34 | 260, 45 | 4 / 4 | 0 / 0 | 143.3 / 143.6 | 0 |
| 120, 36 | 280, 45 | 0 / 0 | 3 / 3 | 149.9 / 148.1 | 1 |

The original ranking uses the W105 reference and selects the
240/45 ms combination. The 200:1 drive happened to collect a final
reading that W105 and that winner missed at seed 491723. In view
of the other 45 ms shutdowns and that difference, I also fixed a
[matched alternative](worm_challenger.py) using the same hardware
and a 35 ms speed response. Both choices and their source hashes
were frozen before running either on fresh weather.

For this decision I prefer successful control and full retention
against both baselines, then wing demand below 150 mW, ahead of
minimizing power within that allowance. The model's verification
itself uses the W105 baseline. The historical misses and extra paired
comparison remain visible outside that verdict.

## Why change the response time?

Five distinct transfers survived the loaded start and holding tests.
In the first search I tried position response times of 0.10, 0.14
and 0.18 s. A longer time reduces requested speed as the wing
approaches its target. It leaves the maximum speed and allowed
torque unchanged. At 0.18 s, 120:1 gearing and diameter quotient 34,
the pilot used 145.1 mW on 72 ordinary attempts and 153.8 mW on the
upwind subset. The same gear at 0.10 s used 205.7 mW upwind.

All 180 initial replay settings missed the last sampled cell on
the adverse rough-water case with seed 712151. The reference was
still sampling at 64 s and finished at 64.1 s. The first 64
alternatives reached the end in 63.8–64.0 s. An earlier finish can
cost a measurement even if it saves energy. I retained the finish
rule and sampling clock and extended the response-time grid in
0.02 s increments through 0.30 s. The extended search checks travel
and tracking separately on each design cohort. The six regression
cases also screen sensitivity to the last sample time. Results
from those six cases cannot establish performance on new weather.

Before changing the final approach to a requested angle, all 540
combinations in the expanded position search still lost the same
location. The slow approach reduced mechanical work but increased
the time spent awake with almost no motion. On fixed upwind histories
at 120:1, increasing the response time from 0.18 to 0.30 s reduced
rotor work after gear losses from 56.9 to 48.4 mW. Electronics grew
from 27.2 to 41.7 mW. The best coupled drive stayed at 0.18 s and
drew 153.8 and 155.1 mW upwind on the two development cohorts.

The revised approach keeps a minimum requested speed while a
correction is active and the wing is still outside its 0.003 rad
hold band. The speed depends on stopping time and encoder resolution.
It leaves the hold and wake thresholds, torque ceiling and 500 ms
stall timer intact. The drive checks for progress towards the
requested position so movement of a single encoder count cannot
keep resetting the stall timer.

I also compare 25, 35 and 45 ms speed response and include a 3.6:1
pregear with a 30-tooth wheel on the 32 mm motor. This gear has an
explicit input inertia of 274 g mm². The other stages are custom
hypotheses with unmeasured gear inertia omitted. A 90:1 exploratory
case failed the full-load bench. It was never a candidate on the final
grid.

## Reproduction

Run in a prepared checkout using fresh output directories.

```powershell
$env:OPENSYSML_RECORD_CACHE = '0'
uv run python -m tools.testing projects/sailing/tests/test_worm_assembly_study.py projects/sailing/tests/test_worm_assembly.py
uv run python -m projects.sailing.analysis.worm_gain --output build/analysis/sailing-loop/assembly-design-final
uv run python -m projects.sailing.analysis.worm_coverage --freeze build/analysis/sailing-loop/assembly-design-final --output build/analysis/sailing-loop/assembly-coverage
uv run python -m projects.sailing.analysis.worm_challenger --design build/analysis/sailing-loop/assembly-design-final --output build/analysis/sailing-loop/assembly-challenger
uv run python -m projects.sailing.analysis.worm_gain --freeze build/analysis/sailing-loop/assembly-design-final --output build/analysis/sailing-loop/assembly-confirmation
uv run python -m projects.sailing.analysis.worm_challenger --design build/analysis/sailing-loop/assembly-design-final --freeze build/analysis/sailing-loop/assembly-challenger --output build/analysis/sailing-loop/assembly-secondary
uv run python -m projects.sailing.analysis.worm_losses --comparison build/analysis/sailing-loop/assembly-secondary --output build/analysis/sailing-loop/assembly-losses
```

The first directory contains recorded duties, the complete hardware
table, control replays, paired regressions, ranking and selected profile.
The second contains the additional coverage cases and their paired
scores. The third fixes the alternative. The fourth and fifth contain
independent weather, monitor challenges, dynamometer results, plots
and native verification outputs for each candidate. The final folder
captures trace points from the paired losses and reports model drift.
The provenance records identify the model and client revision, runner,
compiler, sources and evidence files. The coverage check and confirmation
both verify the development record first. A software pass
demonstrates an executable assessment, with physical qualification
still requiring separate evidence.
