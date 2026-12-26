# SC-01 physical and endurance baseline

**20 December 2026 · Software and analytical evidence only.** The [mission](../../models/science/mission.sysml#L4) withholds authorization for **any water trial**, including a supervised one, and for unattended operation. Removing the lab leaves those gates in place. The [long-duration objective](../../models/missions/persistent-monitoring.sysml#L3) is repeated reference-supported observations for weeks. The owner set service and coverage targets. Product, site, quality threshold, affordability, installed capability and safe operating envelope remain open.

## Where the power goes

The [sail comparison](../../models/science/budget.sysml#L5) assumes a 4S8P battery rated at 501.12 Wh. Its selected 70% usable fraction gives 350.784 Wh, including a 20% reserve of 70.157 Wh. Only 280.627 Wh is available **before** allowing for the way home. Capacity under load, ageing, temperature and reserve adequacy are unmeasured.

| 14-day arithmetic, zero generation and dock credit | Wh/day | Days to reserve | 14-day deficit | Average shortfall |
|---|---:|---:|---:|---:|
| [Scheduled sail case](../../models/science/budget.sysml#L337), four 300 s windows/day at 10 W | 59.707 | 4.70 | 555.27 Wh | 39.66 Wh/day |
| Omit only that scheduled lab duty, all else unchanged | 56.373 | 4.98 | 508.60 Wh | 36.33 Wh/day |

Those shortfalls reach break-even. Positive margin and the evidence gate remain outstanding. Even the lighter-duty case would require more than 36.33 Wh/day on average from charging over 14 days, and 56.37 Wh/day to replace daily consumption indefinitely. Cloudy sequences and full-pack spill matter.

The [integrated Rust solver](../../projects/simulation/src/river/integrated.rs) runs the 10 W load while navigation is powered and the lab is healthy. Continuous operation would draw **240 Wh/day for the lab alone**, versus 3.33 Wh/day scheduled. The default HAB-01A installation includes probe drag. A lab fault cannot establish no-lab mass, drag or power.

This applies to the loaded browser fleet too. Its lab needs 5 s continuously immersed at least 3 cm deep after power-up, uses a 3 s synthetic response, and restarts warm-up on loss of power or immersion. It still charges 10 W while warming or rejecting. The [sample gate](../../projects/simulation/src/river/main.rs#L1123) checks motion, position, deck immersion and settling before logging simulated response channels. Separately, the [station](../../projects/shore/web/sim/vessel.js#L353) can exercise transport and software credit with a wind estimate or operator-entered test values. Those records carry virtual commissioning and illustrative calibration. They do not establish a reference-supported science product. Its sealed-blank profile blocks lab records and keeps vital wind sensing.

The [inhibited controller exercise](duty.md) covers the four proposed duty windows separately. No exercised sailing path switches the fitted lab on and off to the service ledger. The 56 simulated starts consume 46.67 Wh in two weeks at 10 W, against 3,360 Wh continuously or zero lab draw with the blank. Five powered, immersed seconds within each 300 s slot leave at most 295 s per slot, or 16,520 s total. A separate three-second response allowance leaves 292 s per slot. No measurement tolerance has been established. If 300 s of useful readings are required, add startup and settling time, retries and charge for every failed attempt. Check rail current, depth, timing, interrupt behavior and independent reference agreement before claiming the saving.

The [2022–24 weather replay](../../docs/energy.md#L45) estimated PV2 availability of 108.4 Wh/day in summer and 25.6 in winter. At nominal production, 704 of 1,083 overlapping 14-day starts cleared reserve, including 31 of 258 winter starts. At 75% production, all 276 summer starts cleared it. These historical model cases give no departure credit. The 20 W charging limit, twelve strings versus eight PD1 inputs, hot voltage and shadow losses still need hardware reconciliation.

## Service-free science interval

Use [SC-033 through SC-037](../../models/science/requirements.sysml#L435) with the [commissioned configuration, timeline and acceptance rules](../../models/science/endurance.sysml). Start at deployment following commissioning. Follow three clocks independently to first required hands-on intervention, lost valid science, or loss of protected return and recovery. The earliest limits the service interval. Endpoints at the exact horizon meet the elapsed requirement, subject to full evidence and coverage. Retain tied causes. If follow-up ends with all three intact, right-censor at that instant. Incomplete or missing records earn no deployment success. Record the planned cohort and expected windows first.

| Horizon | Scheduled windows | Minimum eligible | Longest permitted run of missed visits | Rated science energy clear | Same duty without lab |
|---|---:|---:|---:|---:|---:|
| 72 hours | 12 | 12 | 0 | 1,094 / 1,094 | 1,094 / 1,094 |
| 7 days | 28 | 27 | 1 | 863 / 1,090 | 903 / 1,090 |
| 14 days | 56 | 54 | 1 | 659 / 1,083 | 680 / 1,083 |
| 30 days | 120 | 114 | 1 | 583 / 1,067 | 607 / 1,067 |
| 90 days | 360 | 342 | 1 | 397 / 1,007 | 425 / 1,007 |

The first three columns describe commissioning needs for a science kit. **No actual observations, service visits or deployments qualify.** The last two columns check energy alone. The blank is an upper bound on the effect of removing lab draw at the same four trips a day, not an authorized extended mission. The loaded ledger assumes the payload can shut down between visits. Running it continuously fails every horizon. The model has no installed basis for settling time, cleaning interval, consumable capacity or long-term calibration stability.

With evenly spaced visits the 14-day screen allows two isolated misses and 12 hours between surviving credits. A pair of consecutive invalid windows is disqualifying. Plan at least 56 uses for one consumable per attempt, plus blanks, reference checks and retries. Keep calibration and fouling within the method limits throughout the 336 hours. The last scheduled 300-second window finishes at 330 hours 5 minutes. Under the [synthetic instrument challenges](service-limits.json), cleaning at day seven, calibration expiration at day ten or a 40-use reservoir each ends the interval early. Combined with rated energy, 220 starts first lose power margin, 853 first need cleaning and 10 tie. These values are stress assumptions awaiting actual wet tests.

The [journal](../../projects/vessel/assembly/analysis/service_record.py) retains incidents, unsuccessful visits, downtime, relaunch, separate onsite and remote person-time, simultaneous causes and withdrawals after corrections. Only a valid product in an independently matched window earns credit, at most once. Preserve missed days through a repair and do not charge repeated packets as interventions. A one-hour visit by two people takes two person-hours. The cost comparison needs actual matching conventional and vessel costs in the same currency divided by the respective accepted observations. No denominator, maintenance log or conventional comparison exists for the physical boat.

## How the weather changes the result

The [chronological energy ledger](service-energy.json) starts each complete calendar block at local midnight UTC−8 with 350.784 Wh usable. Credit only earlier hours of harvest. Apply the 20 W cap and spill, charge the entire next hour and any excursion before crediting its panels. Keep the absolute 70.157 Wh reserve plus 12.009 Wh for a two-hour powered assistance wait. The two hours are an assumption, not a rescue response measurement. Repeated starts share the same weather. Restricting the rated fortnight to nonoverlapping blocks gives 46 clear of 78.

At 0.55 m/s through-water planning speed times a 0.55 upwind factor against 0.18 m/s on each leg, a 40 m trip takes 653.1 s of travel. Add 300 s dwell and two 0.01 Wh turns, equivalent to 12 s at the 6 W sailing allowance. That leaves a maximum **36.0 m** radius within the separate 900 s demonstration even before maneuver uncertainties. This deliberately adverse two-direction bound is physically different from one steady current. Helping the return reduces total time from 965.1 to 721.4 s and raises the equivalent radius to **57.4 m**. Neither case changes the five-second demonstration dwell or grants a passage.

The updated four-trip budget including incremental wind-head cost is 63.757 Wh/day scheduled, 60.423 Wh/day without lab and 300.423 Wh/day continuously powered, each before charger overhead. The 960 mm deck estimate after charger cost averages 110.25 Wh/day in June–August, 22.97 in December–February. A shorter shadow and year-round average of 64.05 Wh/day do not remove winter deficits.

| 14-day starts by first day | Energy clear / starts | Required count for 90% | Extra deployable Wh above reserve | Gross output multiplier | Change in continuous load, W |
|---|---:|---:|---:|---:|---:|
| All | 659 / 1,083 | 975 | >374.76 | 2.582 | −1.122 |
| June–August | 276 / 276 | 249 | 0 | 1.000 | +1.655 |
| December–February | 7 / 258 | 233 | >425.14 | 3.273 | −1.269 |
| Remaining months | 376 / 549 | 495 | >310.59 | 1.998 | −0.920 |
| 2022 | 222 / 365 | 329 | >355.40 | 2.349 | −1.053 |
| 2023 | 215 / 365 | 329 | >389.20 | 2.780 | −1.165 |
| 2024 | 222 / 353 | 318 | >384.54 | 2.657 | −1.141 |

Each column changes one parameter alone. The storage column is incremental usable energy beyond reserve and pickup, not nameplate. The yield trial scales the same hourly production before clipping, holding charger draw and daylight pattern fixed. The all-start multiplier makes 78.69 Wh/day more available before full-pack spill. Negative watts mean required cuts. Positive watts give an upper limit on extra parasitics, conditional on this energy model. **Do not add those parasitics to the installed budget.**

The fixed-current case clears 672 starts. Letting actuator electronics draw an estimated 0.189 W rather than their 1 W allocation outside four operating hours would clear 815, including 99 winter starts. Keep sensing, communication, four visits, powered return and reserve unchanged. Holding torque, manual availability and loaded backdrive still need proof. Eight strings clear 508 starts, the hot-voltage case 615, 75% production 567, a 0.45 W standby penalty 598, 80% retained pack energy 620 and a first-day charging outage 635. The combined penalties clear 246. Zero harvest clears none at 14 days. Connecting all twelve PV strings still requires resolving the PD1 eight-input interface. The prior array estimate cannot close that interface.

## What could force an earlier visit?

The [paired Monte Carlo](service-draws.json) selects 8,192 complete 90-day blocks with replacement from 1,007 midnight starts between January 2022 and 3 October 2024. Each shorter duration uses the prefix of exactly the same chronological weather and software stress history on each fit. The shorter deterministic fortnight above has **76 additional starts** late in 2024. The nested cohort has 657 of 1,007 distinct clear fortnights, including 276 of 276 summer and 7 of 240 winter starts. These are neither 8,192 independent weather histories nor evidence of winter qualification.

| Matched stress | 72 h | 7 d | 14 d | 30 d | 90 d |
|---|---:|---:|---:|---:|---:|
| Scheduled, energy alone | 8,192 | 6,810 | 5,331 | 4,712 | 3,207 |
| Platform, energy alone | 8,192 | 7,053 | 5,504 | 4,909 | 3,421 |
| Scheduled, varied power | 8,157 | 5,810 | 4,474 | 3,699 | 2,196 |
| Platform, varied power | 8,183 | 6,164 | 4,707 | 3,966 | 2,463 |
| Scheduled, combined challenges | 7,879 | 5,358 | 460 | 325 | 69 |
| Platform, combined challenges | 8,046 | 5,930 | 4,319 | 3,275 | 1,213 |

Each count is the number with no earlier modeled endpoint in that row. Counts at the horizon are censored there. PCG64 seed 20261219033 draws equally from rated, aged, eight-string, 75% yield, hot, standby, charging outage and combined power cases. The combined challenge independently switches on each of the three lab limits, one 24-hour missing-collection episode and one unscheduled repair. The last two start at a uniform second in the full 90-day history when enabled. Repair and power hazards are shared across the pair. No lab-only failure is assigned to the blank. This factorial sampling deliberately stresses the analysis, with no measured probabilities. Demand stays conservative during missing collections.

For the coupled 14-day science challenges, 2,707 first events include loss of energy margin, 4,707 require hands-on service and 4,710 involve science loss. Causes overlap, so adding those counts would overstate failures. Of 8,192 starts, 347 first reach an unscheduled repair and 350 first fail the window rule. The synthetic exposure cannot supply an operating intervention rate or cost. Across the cohort 246,391 of 458,752 planned slots remain possible before reviewing quality.

If all other conditions succeed with fraction *p*, independent constant-rate service demands would require **p × exp(−14 λ) ≥ 0.90** for daily rate λ. Even at *p* = 1 this allows at most **0.226 first demands per 30 vessel-days**, tighter than the separate one-intervention burden limit. At the full weather cohort's energy fraction, no nonnegative rate can reach 90%. The independence assumption is a design calculation. Storms can simultaneously affect generation, contamination and recovery.

## What can be tested

| Model commitment | Current evidence and remaining test |
|---|---|
| [SC-001–005](../../models/science/requirements.sysml#L20) campaign and science | Keep failed sorties, gaps and cost. A navigation-only run earns zero HAB windows. Wh per accepted window is undefined at zero. Confirm user, site, product and independent reference before science trials. |
| [SC-002, SC-006](../../models/science/mission.sysml#L506), [SC-021–027](../../models/science/requirements.sysml#L271) admission and safe return | Require reviewed reach, non-AIS watch, recovery team, operator, healthy systems and finite bounds. Before launch and each segment require usable Wh **strictly greater** than next leg plus home plus reserve. Include dwell. [900 s, 0.55 m/s, 6 W, 0.01 Wh per maneuver](../../models/science/mission.sysml#L68) are separate geographic sensitivities. Six watts cannot cover even the fitted continuous lab. Recalculate bounds on cost, chart clearance and stage uncertainty for the new load without assuming live soundings or gauge coverage. |
| [Installed wind sensor targets](../../models/science/hull.sysml#L278) | Test W1G against an independent reference at 2, 5, 10, 15 and 20 m/s, headings every 30° and heel −20°, 0°, +20°. Targets are 5° direction error, the larger of 0.5 m/s or 5% speed error and 1 s response. Reject missing or stale reports. |
| [SC-008–011](../../models/science/requirements.sysml#L104), [SC-013–018](../../models/science/requirements.sysml#L164) service and retrieval | Demonstrate protected battery exchange in 30 min with hand tools, staged supply recovery, working-link status every 30 s, backlog recovery and update rollback. Prove one-adult handling and retrieval after loss of link, control, drive or orientation. Keep lab exchange and identity checks for refit. Preserve a flush blank, swept weed path and independent sealed ballast retention now. |
| [SC-019–020](../../models/science/requirements.sysml#L240) flood and ingress | [Main flooded, unpowered](../../projects/vessel/assembly/candidates/reference/cad/README.md#L74) gives 3.60 L surplus and 27.7 mm stern freeboard with inserts. With only starboard inserts and both uptake charges, 6.5 mm remains at 11.5° list. Without inserts the stern submerges. Test isolation, pickup and inversion separately. Powered ingress must suspend sampling, log the gap and request recovery without a pump. |
| [SC-028](../../models/science/requirements.sysml#L355) provisional strength | [12 m/s apparent plus 1 g service, 20 m/s plus 3 g survival](../../models/science/hull.sysml#L368) are load screens. Ratios are 1.5 yield, 2 rupture/instability, 3 brittle failure, fatigue damage ≤0.25. [960 mm spar](../../projects/vessel/assembly/candidates/reference/cad/README.md#L38) fails stiffness at 17 GPa even with rigid supports. Only 0.103 mm movement margin remains at 30 GPa with fitted shims. Measure wet stiffness, joint motion, seal integrity and shock loads. |

## Which boat was tested

The [SC-01 PV2 K1 960 assembly](../../projects/vessel/assembly/candidates/reference/cad/README.md) has 23.984 kg of geometry and an installed estimate of 25.592 kg. The 1.000 kg laboratory allocation covers a 165 g fairing, a 190 g probe and a 645 g balance. The platform screening case removes that allocation, the optical drag term and 10 W lab duty together. It retains the 251 g dry trunk, ballast, recovery and navigation equipment, radio, battery and leak monitoring. It earns zero science credit.

The [unbored K1 fairing](../../projects/vessel/assembly/cad/K1/K1-Blank.sc) adds 194.93 g by design volume and assumed print density. Allowing 20 g for closure gives **24.807 kg**, including provisions. The [selection calculation](blank-fit.json) spans 0–100 g of closure allowance. Its conservative deepest-point draft is 0.4591 m with the blank and 0.4629 m loaded, using the same trimmed ballast shoe. At 1.000 m depth, after 0.07 m stage, 0.10 m survey and 0.18 m motion allowances, the older 0.444 m draft would pass a 0.20 m clearance test. Both fitted cases fail it. Verify trim, attachment, seals and an isolated unpowered lab feed before considering a physical test.

[Unpowered displacement](blank-float.json) with both inserts and the principal compartment open leaves 4.38 L surplus and 36.3 mm stern freeboard on the blank, versus 3.60 L and 27.7 mm loaded. Either loses positive reserve when the steering compartment floods as well. The [ingress timing exercise](pickup.json) uses equivalent compartments. It stops at first deck immersion, which occurs **58.6 s** after the blank requests recovery and **72.4 s** after the loaded request. These are limits of a synthetic calculation. They establish no minimum safe time to reach the boat.

## From a scheduled visit to a completed round trip

The [sailing evidence](navigation.md) separates the original 4 m course, current independent 3 m return check, wetting and wind electronics, and the first 60 reserved platform trials. **Five trips finished.** The [inhibited onboard bench](rust-baseline.md), [instrument replay](wet-bench.md) and [isolated public and private demonstrations](release.md) test different interfaces. A display of simulated uptime, a transmission receipt or a recovery request cannot substitute for an observation or a physical pickup.

Source check used [pinned OpenSysML](../../tools/boat_analysis/model/opensysml.json) `df402e904b2d227aef4718b908adcf3630241706`. The native `BlueDogScienceRequirements::Coverage` query now includes 37 planned verification objectives. Physical acceptance remains open.

## Check the service calculation

The [time-series adapter](../../projects/vessel/assembly/analysis/endurance.py) reads the prepared configuration, installed deck, hourly weather, head cost and departure assumptions. The [service record](../../projects/vessel/assembly/analysis/service_record.py) applies the modeled eligibility and burden limits. Use the pinned Python and model tools from the repository root in a disposable checkout. The following commands regenerate analytical records in this directory and detailed weather starts under `build/analysis/sea-trials`.

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m studies.steering.service_study
uv run python -m studies.steering.service_limits
uv run python -m studies.steering.service_draws
uv run python -m tools.testing tests/tooling/runtime/test_endurance.py projects/vessel/assembly/tests/test_endurance.py
```

The [separate flotation calculation](blank_float.py) first compares current hydrostatics with the installed baseline. The [trial configuration](../../projects/vessel/assembly/analysis/sea_trials.py) binds the derived mass and trim to the correct keel and sensor profile. A fitted blank is only a proposal until a physical assembly passes inspection and the fault tests. The [sailing procedure](navigation.md) keeps the reserved score separate from all further controls.
