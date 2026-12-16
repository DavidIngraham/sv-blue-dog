# Can the wing hold position with the motor asleep?

The [holding-drive decision](../../models/vehicle/decisions/design.sysml)
keeps self-locking gears open as an option. The test article is the
virtual NR-01-W105 crescent on the existing economy
pilot. Its sailing authority, geometry, inertia hypothesis for the wing,
MEMS navigation, sampling screen and rudder model stay common across worm
designs. The previous [electrical meter](drive_energy.md) and rate-limited
mechanical plant supply the reference voyage. Its assumed holding lock
and 0.10 W enabled driver are benchmarks. There is no measured waste
current or endurance gain to claim.

The [model](../../models/verification-system/worm-drive.sysml) identifies
four motor windings, effective worm coefficients, assembly overheads and
test limits. The [component analysis](worm_design.md) explains the
catalogue conversions. The [physical model](worm_physics.md) covers
electrical and mechanical limits. The [numerical drive](../../packages/sailing/src/river/worm.rs)
uses the rotor and wing angles to control the actuator. Motor electronics,
power conversion and wake events count against the wing bus. Collision
sensing stays outside this comparison. Other services remain in the complete
vessel and battery totals.

## Search and independent challenge

The [optimizer](../../tools/boat_analysis/optimization/worm.py) visits
four motor windings, four wheel tooth counts, six integer pre-reductions
and three worm diameter quotients. One worm start ties output ratio to
wheel teeth and pre-reduction. The lead angle is the arctangent of starts
divided by diameter quotient. Gear pairs with identical modeled transfer
functions share a simulation. The retained alternatives preserve their
tooth counts. Mounting, tooth strength, envelope, additional mass and cost
could distinguish them in practice.

First, compare the ungoverned loaded dynamometer speed, rise, complete
standby, predicted static hold and trips. For a motor with no passing
combination keep one diagnostic alternative. Sweep 10, 20 and 50 ms
settling times and 0.004, 0.007 and 0.012 rad wake bands on each retained
drive. The simulation replays every 10 ms command, signed torque and
enable state on 32 recorded duties. Those runs use seeds 491720–491721,
both mirrored routes, both aerodynamic brackets and four cases. The
cases are a reach, rough water, an upwind leg and that leg with added swell.
A replay holds the input load sequence fixed even when a shaft lags.

A trip, inadequate travel or excessive tracking error blocks an energy
win in replay. The provisional motion guards use 90% of aggregate reference
travel and 0.25 rad root mean square error, with the weakest individual
travel ratio also reported. Minimize the larger of the ordinary and upwind
mean watts, breaking ties by ordinary mean, tracking error and peak current.
Shortlist the motor leaders, the first four distinct transmission choices,
the three leading replays, the best tracking case and a shallow-lead case.

Next, rerun those finalists with the hull and controller in the loop.
Compare the bench flags, new hazards, uncommanded trips and mast overloads,
upwind completion, lost finishes and lost paired cells before using tracking
quality and power to rank them. Prefer keeping at least 90% of travel and
no higher command error or fraction above 0.22 rad than the reference in
both groups. These relative tracking preferences diagnose extra lag.
Only the native verification evaluates the stated virtual objectives.
Keep the whole ranking, including unfavorable outcomes, before reading
the reserved weather.

The [study](worm_study.py) freezes the motor and wake settings in
`selected.json` and the ranking and matched evidence separately.
Of 288 layouts, 204 had distinct transfer functions and 29 passed the
bench screen. Including a diagnostic near miss gave 270 variants.
Of these, 160 completed all 32 fixed-input replays without a trip.

The first nine coupled finalists included just one with no lost reference
cells or trips. It used 320:1 reduction, an 8:1 pregear, 40 teeth and
diameter quotient 16. The wake band was 0.007 rad and the settling time
50 ms. It drew 0.2012 W on development, up from 0.1689 W for a 200:1
combination that lost one cell. The 320:1 drive tracked 102% of the
reference travel. Its enabled root mean square error was 0.0997 rad,
compared with 0.0976 rad in the reference. It spent 69.8% of enabled
time within 0.01 rad and 2.50% above 0.22 rad, compared with 70.9%
and 2.40% respectively. Both had a longest high-error interval of
1.46 s. The broader replay guard alone would conceal that extra lag.

The 320:1 drive reached only 0.819 rad/s with 90% external load under
the installed limit. Before confirmation, a [second search](worm_margin.py)
kept every clean, adequately tracking replay that also reached 95% of
target speed at that load. This diagnostic threshold supplements the
full-load requirement. Of 58 qualifying alternatives seven were already
tested. The additional 51 each faced the same 32 development voyages.
The best high-load option was the same 200:1 low-demand combination
from the first shortlist. Of the 58, 52 had no trip and lost one paired
cell each. The other six tripped and lost two to five cells.

One loss makes a useful diagnostic. In the mirrored rough-water case
at seed 491720 with nominal aerodynamics, the 200:1 challenger reached
the finish in 58.4 s and returned 18 eligible samples. The reference
finished in 58.2 s with only 17. The challenger missed the last spatial
cell that the reference had sampled. Counting readings alone would
reward that substitution.

Both frozen profiles use the 2250S012BX4 motor. Low demand uses a
40-tooth wheel and 5:1 pre-reduction or a 50-tooth wheel and 4:1
pre-reduction. It has diameter quotient 12, a 20 ms settling time
and a 0.012 rad wake band. The two reductions remain indistinguishable
within the assumed pregear efficiency. The first freeze uses a custom
8:1 stage. The [motor and gearbox evidence](worm_design.md) limits
what these combinations can establish.

| Drive | Bench speed at 2.25 N m | Governed speed at 2.025 N m | Governed speed at 2.25 N m | Governed breakaway |
| --- | ---: | ---: | ---: | ---: |
| Initial, 200:1 | 2.484 rad/s | 1.450 rad/s | 0 | 2.170 N m |
| First freeze, 320:1 | 1.654 rad/s | 0.819 rad/s | 0 | 2.142 N m |
| Low demand, 200:1 | 2.518 rad/s | 1.450 rad/s | 0 | 2.165 N m |

The two freezes had 0.204 and 1.068 rad/s margin over 1.45 rad/s
on the ungoverned bench. At the 2.25 N m load the full-power peaks
were 17.80 and 21.32 W. The rearward load can take up 0.0015 rad of
gear play even while the worm resists rotation. Neither frozen drive
can start at the full opposing load under the installed authority.

Confirmation verifies the model, source files, solver, development records,
selection and ordering before running on 16 different seeds,
712140–712155. Launch from rest and jibe now join the other four routes.
The ordinary group contains all 384 trials per arm. The 128 upwind trials
are a subset. Mirrored paths and aerodynamic brackets share weather.
The initial-drive integration test used a beat and a rough-water run on
the first weather draw, 712140. That draw played no role in ranking.
I report the registered comparison intact and separately check the
remaining 15 untouched draws. Completion frequencies are descriptive.
No result updates the sustained energy
evidence for [E-200](../../models/vehicle/requirements/energy.sysml).

The final two seeds also drive separate fault and sensitivity comparisons.
Each stress changes one assumption or one identified combination on the
same 32 voyages. No actor or false traffic alarm is present. The controller
keeps the original report freshness and abort logic. The two seizure
onsets, GNSS loss, scan loss and combined loss are evaluated separately
from the ordinary energy screen. A local protection trip latches without
adding a new supervised fault signal. Retrieval is counted only if
the vessel actually asks for it.

## Reading the results

**Neither design meets all the objectives.** The low-demand assembly
used 40.4% less wing energy per second than the reference. It still
missed the 150 mW goal by 6.1 mW across the ordinary voyages and
16.6 mW upwind. Its equipment-bus saving reduced state and drive
power from 0.828 to 0.722 W. The entire bus fell from 27.606 to
27.500 W. The 384 voyages took 147.8 seconds longer in aggregate
and covered one fewer complete strip.

![Held-out power, faults and coverage by transmission](worm-study.svg)

| Drive | Ordinary wing mW | Upwind mW | Upwind finishes | Eligible / attempted | Covered | Paired cells lost | Battery Wh / covered strip |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| W105 reference | 261.8 | 269.3 | 128 / 128 | 19,350 / 22,170 | 350 | 0 | 1.0701 |
| Initial | 157.6 | 168.2 | 103 / 128 | 18,087 / 20,935 | 324 | 81 | 1.0845 |
| First freeze | 183.1 | 196.1 | 128 / 128 | 19,408 / 22,200 | 348 | 2 | 1.0749 |
| Low demand | 156.1 | 166.6 | 128 / 128 | 19,420 / 22,233 | 349 | 2 | 1.0726 |

The initial drive tripped on 27 ordinary voyages. Both tuned drives
finished every ordinary run with zero trips. Neither lost a location
upwind. Both lost two locations in rough water. For low demand the
losses were in the last cell on seeds 712151 and 712155 with the
adverse wing coefficients. The two designs also missed the recovery
criterion in separate fault tests. There were no collisions or new
hazards in this traffic-free comparison.

The average of the per-voyage root mean square cross-track errors
was 3.274 m for both low demand and the reference. The smallest
end-of-run margins above the battery reserve were 1,386.22 and
1,386.20 Wh respectively. The longest sampling gap over
the scheduled horizon averaged 106.6 s for low demand and 106.9 s
for the reference. It grew on 20 paired attempts. The worst gaps
were 202 and 204 s respectively.

On the 15 untouched draws both tuned drives finished 120/120 upwind,
against 98/120 initially. The first freeze and low-demand drive covered
326 and 327 of 360 strips respectively, versus 328 in the reference.
The low-demand mean stayed at 156.1 mW overall and 166.6 mW upwind.
Neither loss disappeared.

### Where the power went

The low-demand wing averaged 73.75 mW electronics, 37.06 mW net
motor-side work including friction and speed changes, 18.21 mW mesh
losses, 18.60 mW winding heat, 8.21 mW inverter losses and 0.23 mW
wake energy. Positive field energy added less than 0.01 mW. Estimated
motor drag accounts for 22.57 mW within the work term. The drive
slept 54.9% of elapsed time, woke 20,052 times and peaked at 4.695 W
over an inner step. Estimated peak winding current was 1.34 A and
peak temperature 26.3 °C. These figures omit switching transients.

The 200:1 wing used 71.4 mW from rest, 75.7 mW reaching, 88.9 mW
jibing, 156.8 mW beating, 176.3 mW beating in swell and 299.1 mW
in rough water. Together the wing and helm used 0.460 W overall,
0.411 W upwind and 1.208 W in rough water. The aggregate obscures
that last case.

Only 6 of the 128 low-demand upwind runs drew less than 150 mW.
All 192 launches, reaches and jibes beat the target and none of
the 64 rough-water runs did. For each weather seed, dividing that
seed’s total wing energy by its total duration gave 154.2–158.8 mW
across all six routes and 163.7–170.2 mW for the two upwind routes.
No single weather draw explains the miss.

Peak external load in those 384 runs was 1.506 N m. The modeled
current and voltage limits never bound. The torque limiter acted for
15 ms in total, with applied torque reaching 2.250 N m. Peak wing
speed was 1.888 rad/s. The motor speed governor does not constrain
unpowered output motion or the angle traversed in free play.

The 320:1 drive slept 56.5% and peaked at 6.36 W. Its travel was 4,313 rad
across the group. The low-demand drive moved 4,334 rad versus 4,252 rad
in the reference. Enabled root mean square tracking errors were 0.0917,
0.0926 and 0.0900 rad respectively. Time inside 0.01 rad was 71.9%,
70.7% and 73.2% respectively. The low-demand arm spent 2.11% of
enabled time above 0.22 rad, versus 2.06% in the reference.

At fixed motion the allowable active electronics power is
`160 mW + (target − simulated mean) / awake fraction`.
Compute the fraction as
`(driverWh × 3600 / seconds − standbyW) / (activeW − standbyW)`.
It includes the wake interval. The low-demand arm needs **less than
146.5 mW overall and 122.8 mW upwind**. The first freeze needs less
than 83.4 and 48.7 mW. These are break-even estimates. The
[component check](worm_design.md) examines whether the electronics
can plausibly deliver them.

### Fault response and uncertainty

Of 16 isolated jams the low-demand wing tripped locally on all 16.
Seven still reached the finish without requesting retrieval, compared
with five in the reference. The first freeze also tripped on all 16 and
six finished silently. In the 24 separate observation-loss cases including
combined faults every arm requested retrieval. A local latch limits
heating, but its benefit cannot compensate for lost retrieval requests.
I would require an explicit health report to distinguish loss of
actuation from a healthy wing that is already at the requested angle.

The last two reserved weather draws supply the same 32 ordinary
cases for each component sensitivity. All finished. The low-demand
drive used 170.4 mW in this subset. With reduced friction it used
174.2 mW and lost static locking. Hotter, higher-friction operation
at reduced voltage gave
184.9 mW, double wing inertia gave 184.8 mW and standby raised to
30 mW gave 184.0 mW. Halving the motor step from 1 to 0.5 ms gave
169.0 mW. These are sensitivity brackets. No probability is assigned.

At 10.8 V, 50 °C and running and static friction coefficients of
0.10 and 0.14, the low-demand drive could no longer start at 90%
governed load or at full load on the ungoverned bench. The 320:1
drive managed 1.215 rad/s and 1.420 rad/s respectively. Reducing
the coefficients to 0.030 and 0.035 let the disabled shaft turn
1.57 rad to its stop on both drives, compared with only 0.0015 rad
of gear play under nominal friction. The simulated voyages alone
would miss the severity of both failures.

### Limits on interpretation

Power means are total bus energy divided by total elapsed time, including
unproductive and disabled intervals. The installed torque limit remains
2.25 N m. An opposing external moment of 2.25 N m **plus** 0.02 N m of
bearing drag already exceeds that limit. An ungoverned drive can have
sufficient motor torque at this speed even if the installed command cannot
turn the wing. The bench averages speed over the last quarter of a two-second
step. It checks a short response, without establishing continuous thermal
capacity. The separate 90% point measures governed speed at 2.025 N m.

A covered strip requires a finish and an eligible reading in every one of
six cells. Divide all energy, including failed attempts, by this count.
Paired losses count every cell sampled by the reference and missed by the
candidate on the corresponding attempt. A gain elsewhere cannot cancel a
loss. Eligibility screens motion and position. Biological validity remains
unmeasured.

A worm can resist a static load yet move under vibration, after warming
or as lubricant and wear change. [BJ-Gear's self-locking guidance](https://www.bj-gear.com/about-bj-gear/information-centre/technical-knowledge-base/how-to-interpret-the-self-locking-mechanism-of-worm-gearboxes)
describes that dependence. [SEW-EURODRIVE's project-planning guide](https://download.sew-eurodrive.com/download/pdf/30587263.pdf#page=26)
also distinguishes worm friction from the complete gearbox. Before giving
credit for holding, measure angle drift, wake response and survival under
a reversing load. Check the complete driver, regulators, encoder watch and
wiring at standby. Replay motor and load histories on a protected fixture,
then test independent shutdown, fault indication, retrieval and temperature
on separate traces. None of the model runs selects installed hardware.

## A small request can trigger shutdown

The [integration probe](../../tests/tooling/runtime/test_worm_study.py)
retains the first beat, seed 712140, on the initial 200:1 assembly.
The shaft was free of imposed faults. At 108.6 s the requested angle
was −0.85988 rad and the shaft had stopped at −0.85049 rad.
The remaining 0.00940 rad error requested only −0.052 rad/s.
The current controller increased torque slowly while the opposing
aerodynamic load grew from 0.51 to 0.73 N m. The estimated available
starting torque at 0.571 A was about 0.73 N m before approximately
0.08 N m of rotor and bearing losses. The 500 ms stall timer expired.
The local trip appeared by 109.1 s, at an estimated 25.8 °C.
The vessel requested retrieval at 117.7 s. The local controller and
the supervisory position monitor see different indications of lost motion.
I would reproduce small loaded corrections on the bench before treating
this protection rule as reliable.

## Reproduction

Use the prepared checkout and new output folders. Retain the first folder
unchanged through confirmation.

```powershell
uv run python -m tools.testing tests/tooling/runtime/test_worm_study.py
uv run python -m reviews.sailing_loop.worm_study --output build/analysis/sailing-loop/worm-selection
uv run python -m reviews.sailing_loop.worm_margin --freeze build/analysis/sailing-loop/worm-selection --output build/analysis/sailing-loop/worm-margin-final
uv run python -m reviews.sailing_loop.worm_margin --freeze build/analysis/sailing-loop/worm-selection --margin build/analysis/sailing-loop/worm-margin-final --output build/analysis/sailing-loop/worm-confirmation-final
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 712140 --swell --step-ms 10 --worm-drive build/analysis/sailing-loop/worm-selection/selected.json --browser --output build/analysis/sailing-loop/worm-live
```

Each folder includes a provenance file with the actual runner digest,
native model revision and source hashes. The confirmation plot and
per-group measurements are `worm-study.svg` and `summary.json`.
The batch, ordered pair index and full raw metrics support a separate
review of any anomalous run.

In the summary `selected` identifies the first 320:1 freeze and
`energy` identifies the low-demand 200:1 challenger. The latter
coincided with the speed search winner. The files `fast.json` and
`energy.json` therefore represent the same drive, with `fast_`
marking its sensitivities. The review plot updates the accessible
title to identify all 16 weather draws. The original export stays
with the frozen evidence. A separate repeat with different worker
counts reproduced the jobs, metrics and trace fields on 100 cases.
Host timing is excluded from that comparison.
