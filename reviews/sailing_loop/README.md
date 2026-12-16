# Can NR-01 keep sampling under sail?

The [encounter benchmark](avoidance_challenge.md) tests the reversible wing's passing decisions. The [deck study](solar_opportunities.md) compares panel layouts and shading on the same installation. The [navigation trial](heave.md) compares the primary inertial filter with the V1 observation path. It matches heave at the capture time. Keep the earlier grant-time measurements below separate.

**12 December 2026 · Software development evidence.** [Run and inspect the loop](../../packages/sailing/README.md) · [Trial rows](trials.csv) · [Summary](summary.json) · [Fingerprints](provenance.json)

These figures use the archived four-frequency wave grid. See the [JONSWAP and browser comparison](browser.md) for the live simulator and independent crossing swell. The [loaded speed trial](upwind.md) checks revised guidance, actual shaft motion and the equipment power budget on the reversible crescent.

I retain the line follower as the default. The bounded planner tracks the upwind corridor more closely, but its jibe failures and compute cost outweigh a small gain in sampled cells for this experiment. Neither is selected for field deployment.

![Course completion compared with motion-eligible coverage across two propulsion brackets](comparison.svg)

## Scope and comparison

The [study configuration](../../models/configurations/sailing-loop.sysml) uses the existing NR-01 profile, 1.2 m sailing hull, 0.4 m² wing proxy, 20.623 kg estimated total, 1,443.23 Wh initial usable storage and 54.25 Wh protected hold. The hypothetical payload adds power demand only. No solar, motor or charging source contributes. Controls, transport and parameters follow the [loop contract](../../models/verification-system/sailing-loop.sysml), [firmware allocation](../../models/vehicle/architecture/firmware.sysml), [planner hierarchy](../../models/vehicle/architecture/planning.sysml) and [operating policy](../../models/vehicle/behavior/mission-policy.sysml). In particular the recovery path requests team retrieval. IC-01's independent powered recovery remains outside this experiment.

The baseline follows the line and chooses a tack outside the no-go cone, informed by [Le Bars and Jaulin's line-following trials](https://webperso.ensta.fr/lebars/irsc2012_validation_swp50.pdf). [Wang and colleagues](https://eikonal-equation.github.io/Threshold-Aware-Sailing-Public/) motivate treating tack changes separately from continuous steering under uncertain wind. The bounded scenario search here is an approximation of the project's [graph candidate](../../models/vehicle/decisions/planning.sysml), with a mean plus worst-case distance objective. It does not solve their deadline-probability problem. I deferred nonlinear predictive control until transient identification and on-target timing are available. [Basin experiments with learning and domain randomization](https://research.tudelft.nl/en/publications/autonomous-sailing-with-sim-to-real-reinforcement-learning/) justify keeping learned inference eligible. A frozen residual or tack selector needs credible training distributions and an independent validation set. No training or learned comparison was performed. Both implemented policies compile into the MCU image.

The 336 held-out runs cross 14 scenarios, six seeds starting at 4294973817, two controllers and two parameter sets. Development used seed 6521. Held-out scenarios shift wind, add lateral current, change gusts, wave height, period and direction, shift traffic and delay fault onset. The second bracket scales the entire sail force by 0.75 and translational quadratic hull drag by 1.25. Neither bracket is a probability estimate. Paired trials share the realization, capture schedule and indexed noise. They see different observations after their paths diverge. No independent-season holdout or river measurements exist.

| Bracket and policy | Finishes | Team requests | Contacts | Timeouts | Eligible instants / checks | Cells visited / possible | Mean cross-track RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nominal line | 35 | 43 | 6 | 0 | 1448 / 2065 | 281 / 504 | 4.24 m |
| Nominal search | 34 | 40 | 6 | 4 | 1589 / 2251 | 289 / 504 | 3.91 m |
| Weaker drive line | 34 | 48 | 0 | 2 | 1642 / 2315 | 283 / 504 | 4.33 m |
| Weaker drive search | 31 | 50 | 0 | 3 | 1836 / 2456 | 290 / 504 | 3.36 m |

Each row includes 84 deliberately mixed runs, including mandatory aborts and blind controls. The mix has no operational frequency meaning. With nominal coefficients the line follower requests retrieval for 10 maneuver timeouts, 11 stale fixes, nine tracking errors, six reserve triggers, six safety losses and one domain event. Search has eight timeouts during turns, eight stale fixes, twelve tracking errors and six each for reserve and safety. The weaker-drive bracket has six near misses per policy. All contacts and near misses occur in blind controls. With detection enabled the smallest simulated clearance is 8.57 m, with zero contacts in 24 runs. This cannot establish perception performance or right-of-way compliance.

A nominal westward wind and current require beating east. Line finishes four of six, search five, mean cross-track RMS 9.01 and 6.07 m. With wind opposing current they also finish four and five. Nominal jibe outcomes reverse the ranking, four versus zero. No controller finishes from rest in either bracket. The model may overstate weather helm or understate low-speed steering. In the rough cases, deck wetting occurs twice per six runs for each controller and bracket. Keep these diagnostics outside any validated performance envelope.

In the 24 held-out rough runs, heave estimation has 30–36 mm root-mean-square error after the first five seconds, measured against vertical CG displacement from its rest level at the control grants. The accelerometer proxy assumes gravity compensation and lacks bias drift. The first avoidance command arrives 0.3 s after launch in 20 crossing runs and 0.8 s in four. Those are virtual elapsed times from the start of this encounter, not measured hardware reaction times. Detections are conditioned on range, bearing and visibility. The separate blind control suppresses both detections and false positives.

## What the counters mean

* A course ends when the estimate enters a 3 m goal disk and truth is within 4 m, otherwise a declared arrival is a false finish. Swept contact with the bank or moving disk, exhausted storage, unsupported motion or the horizon can end it earlier. Time limits are 360 s for upwind runs and their jam variants, 150 s otherwise. Each hull uses a conservative horizontal circle. Near miss means strictly positive vessel clearance below 5 m. The permitted strip is separate from physical shore.
* Missing safety confirmation, tracking error lasting 3.5 s, a stale fix over 5 s during sailing, or depleted reserve can latch retrieval. During the subsequent 15 s disabled observation window a moving boat drifts up to 19.98 m. Near-reserve injections finish as much as 0.096 Wh below the protected level while services continue. A request gives no response-time, rescue or physical safety credit. Actual interventions and accepted science samples are unknown.
* Checks occur every two seconds from zero through termination. Eligible means enabled sailing inside the 12 m half-width and 55 m transect, tilt at most 0.15 rad, vertical acceleration at most 1 m/s² and dry column tops at that instant. Six 10 m cells include the final partial cell. Slow progress can inflate raw counts. Median longest gap is 134 s across each mixed row, retaining time to the scheduled horizon after termination. The [monitoring ledger](../../tools/boat_analysis/mission/sailing_coverage.py) also places one 23-sample rough-water run on the existing 14-day calendar. The last eligible sample at 46 s leaves 1,209,554 s unobserved, with one of 56 windows reached. Explicit repositioning and independent sample acceptance records are required to claim either. This is a one-visit accounting check, not a multiweek dynamics prediction.

## Numerical and embedded checks

Thirty-six development runs compare maximum steps of 20, 10 and 5 ms on six scenarios and two policies, keeping 50 ms sensor boundaries fixed. All 24 adjacent pairs preserve terminal type/time, request time, fault, eligible times/cells, maneuver counts, contact and near-miss flags. Maximum endpoint position differences decrease from 4.52 to 2.09 mm, heading differences from 0.00785° to 0.00190°. Peak post-5 s heading error in sailing mode during the calm heading step is about 1.8°. Three opposed-current runs still abort. Stable failure is not feasibility. These checks do not establish general convergence, spectrum convergence or steady sailing solver agreement.

The rough trace repeated exactly excluding host timings. [Eight Rust checks](../../packages/sailing/tests/authority.rs) including two binary unit tests and [seven focused integration checks](../../tests/tooling/runtime/test_sailing_loop.py) cover equilibrium, reference frames, chronology, missing data, simultaneous faults, fallback, replay, contact and accounting. The browser sampler also rejects a 50 ms shift at a known frame. Native preparation succeeded. This is partial evidence for SIM-001–005, 009, 013–016, 022–023 and 026–028. The scoped verification objective stays inconclusive. The IC-01 camera slice, full Gorge mission, chart data, RTOS, installed detectors, communications and hardware parity are open.

The [STM32U575ZI](https://www.st.com/resource/en/datasheet/stm32u575zi.pdf) is a link fixture within the preferred family. Rust 1.99.0 release with LTO linked hard-float ARM EABI at entry 0x080007c1. The map reports 1,984 bytes vectors, 30,996 text and 656 read-only data, **33,636 bytes** total sections in 2 MiB flash. Static RAM is 2,136 bytes with zero initialized data, limited to 192 KiB SRAM1. The linker reserves room for 16 KiB of stack. Actual stack, interrupts, transport drivers and other workloads remain unmeasured. At 4 MHz the 100 ms grant represents 400,000 cycles. Search evaluates at most 150 leg transitions per grant. Nominal median per-run mean host grant times including transport are 0.273 and 3.958 µs, with observed maxima of 39.9 and 259.5 µs. These include OS scheduling and are not board timings. Measure cycle counts and high-water memory with navigation and peripheral load before deciding deadline fit. No flashing or deployment.

## Reproduce

After [setup](../../packages/sailing/README.md), run from the project root with fresh output names. The summarizer reads the four named directories and the local ELF and linker map, verifies artifact and current source digests, then regenerates this review's tables. Timings and build paths can change binary or file hashes.

```sh
uv run python -m tools.boat_analysis.cli sail batch --legacy-waves --count 6 --workers 4 --held-out --bracket --output build/analysis/sailing-loop/held
uv run python -m tools.boat_analysis.cli sail refine --legacy-waves --workers 4 --output build/analysis/sailing-loop/refine
uv run python -m tools.boat_analysis.cli sail rough --legacy-waves --replay --output build/analysis/sailing-loop/rough
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/rough/batch.json --output build/analysis/sailing-loop/repeat
uv run python -m reviews.sailing_loop.summarize
node reviews/sailing_loop/plot.mjs
```
