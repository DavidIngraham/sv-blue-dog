# Why did the drive demand change?

The [combined experiment](estimation_trial.md) changed the signal driving quiet-water trim, the passing algorithm and the current diagnostic at once. The [matched experiment](../../models/verification-system/estimator-effects.sysml) separates those changes on the same NR-01-W105 wing installation. The command, safety and sampling rules remain in force.

**Use wave monitoring to inspect the new forecast while retaining the reference trim signal.** Feeding modal heave into the existing trim logic accounted for 98.1% of the increase in mean drive demand on 720 matched, non-fault routes. Monitoring alone preserved the reference commands and physical outcomes on 60 checks, including four rough runs. The guarded tracking combination remains experimental. On fresh routes it averaged 1.007 W and completed 36 of 40 upwind voyages, with a weaker result in traffic and a lost rough-water sample location. This misses the strict [energy and paired coverage screen](../../models/verification-system/actuator-energy.sysml).

## Which change matters?

The original weather draws generated 4,764 voyages. Each non-fault arm includes 480 ordinary and 240 traffic attempts, including timeouts, collisions and early retrievals. The table pools joules and seconds across these groups. Compare the 64 faults separately below. Locations lost or gained are sums of differences in the sets of eligible cells on matched routes.

| Choice | Ordinary W | Traffic W | Wing + helm W across 720 | Both drives W | Finished | Upwind | Eligible / attempts | Locations lost / gained |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Reference | 1.046 | 0.970 | 0.523 + 0.495 | 1.0174 | 709 | 118/128 | 31,060 / 35,291 | 0 / 0 |
| Wave in trim only | 1.490 | 1.239 | 0.718 + 0.678 | 1.3958 | 708 | 117/128 | 31,028 / 35,455 | 0 / 1 |
| Trial tracking only | 1.045 | 0.974 | 0.521 + 0.496 | 1.0179 | 712 | 120/128 | 31,006 / 35,365 | 2 / 10 |
| Current diagnostic only | 1.046 | 0.970 | 0.523 + 0.495 | 1.0174 | 709 | 118/128 | 31,060 / 35,291 | 0 / 0 |
| Original joint settings | 1.498 | 1.248 | 0.720 + 0.683 | 1.4031 | 704 | 112/128 | 30,956 / 35,482 | 6 / 10 |
| Monitor, trial tracking and current | 1.045 | 0.974 | 0.521 + 0.496 | 1.0179 | 712 | 120/128 | 31,006 / 35,365 | 2 / 10 |

The joint increase of 0.38576 W comprises 0.37844 W from wave displacement in trim, 0.00056 W from tracking, zero from current and a 0.00676 W interaction. Wave-only demand rose on all 20 ordinary weather draws by 0.240–0.671 W and all 12 traffic draws by 0.211–0.349 W. Current inference left the entire reference command and outcome record unchanged on all 784 routes. Wave monitoring plus current matched trial tracking alone on all 784.

The reference, current-only and wave-only arms each had one collision and 35 near misses. Trial tracking, alone or combined, cleared that collision but produced 37 near misses and three paired runs with an added hazard. Minimum signed clearance changed from −0.006 m to 0.351 m. With trial tracking alone 75 routes had longer gaps than the reference. The joint setting increased that count to 170. Upwind-only drive means were 0.939 W for the reference, 1.426 W jointly and 0.934 W with monitoring plus trial tracking and current.

### Why waiting costs energy

The [economy filter](../../packages/sailing/src/energy.rs) restarts its 32.3 s quiet timer when consecutive height estimates change by more than 26 mm. A corroborated extended diversion shortens the subsequent wait to eight seconds. During the wait, the controller follows more of the small changes in the raw steering and trim proposals. The filter cannot distinguish a change from a physical wave from a change introduced by an observer correction.

The important difference is **where the resets occur**. All 11,879 reference resets came from the 80 rough voyages. Wave-only trim reduced that count to 10,809 there, but added 1,755 scattered resets on the other 640 routes. On the 80 ordinary upwind routes, resets rose from zero to 448, grants waiting for quiet from 3,120 to 92,588 and drive demand from 0.919 to 1.501 W. The test does not identify the particular sensor correction behind every threshold crossing.

| Non-fault control telemetry | Reference | Wave in trim only |
|---|---:|---:|
| Grants waiting for quiet / enabled | 57,809 / 695,687 | 257,606 / 698,827 |
| Grants using steady command shaping | 479,808 | 319,790 |
| Wing holds / helm holds during shaping | 453,219 / 429,693 | 302,224 / 285,989 |
| Wing / helm command changes | 240,765 / 261,532 | 395,846 / 397,375 |
| Wing moving fraction of elapsed time | 33.8% | 52.8% |
| Physical wing / helm travel, rad per elapsed s | 0.099 / 0.148 | 0.108 / 0.150 |
| Active / disabled drive W | 1.020 / 0.220 | 1.400 / 0.220 |
| Drive W during sail / tack / jibe / avoidance | 0.799 / 2.252 / 2.499 / 2.150 | 1.238 / 2.301 / 2.507 / 2.153 |

The sail mode occupied 84.1% and 83.7% of elapsed time. Its contribution to the whole-run average rose from 0.672 to 1.036 W. Disabled intervals contributed less than 0.001 W to each whole-run average. The large increase in time moving relative to total travel matters because the [electrical model](../../packages/sailing/src/river/power.rs) charges a no-load draw when an axis exceeds its motion threshold. Actual motor losses and incremental processor draw require measurement.

## Fresh weather and traffic

The 960 fresh voyages cover 144 ordinary, 80 traffic and 16 fault attempts per arm. The guarded tracker alone produced the same command checksums, physical metrics and mode energy as the candidate with both diagnostics on all 240. The following figures exclude faults.

| Choice | Ordinary W | Traffic W | Wing + helm W | Pooled W | Upwind W | Upwind ordinary / traffic | Finished / 224 | Eligible / attempts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Reference | 1.045 | 0.951 | 0.516 + 0.491 | 1.0072 | 0.950 | 22/24 and 14/16 | 220 | 9,649 / 10,949 |
| Original joint | 1.543 | 1.232 | 0.727 + 0.690 | 1.4174 | 1.441 | 22/24 and 10/16 | 216 | 9,709 / 11,124 |
| Guarded, with or without diagnostics | 1.037 | 0.962 | 0.516 + 0.491 | 1.0070 | 0.949 | 24/24 and 12/16 | 220 | 9,726 / 11,078 |

Each choice had zero collisions, eleven near misses, minimum clearance 2.893 m and no newly classified hazards. The guarded candidate had less clearance on 16 of 104 routes with an actor. Four traffic intercepts timed out, compared with two on the reference. Mean root mean square cross-track error rose from 2.37 to 2.42 m in ordinary sailing and from 4.80 to 4.81 m in traffic. Minimum simulated reserve margin exceeded 1,385 Wh in each arm. These short routes do not establish endurance.

The guarded candidate had longer gaps on 29 routes, gained three ordinary upwind locations and lost one location in rough water. All 24 fresh rough voyages finished, with 431 eligible readings from 753 opportunities versus 427 on the reference. Full coverage fell from 18 to 17 routes. Rough-water drive demand remained high at 2.422 W versus 2.421 W. The earlier 80 rough voyages also showed nearly identical power around 2.429 W across all arms. Shaping rarely engaged in that condition.

The candidate's 500 ms local motion prediction had 23.1 mm root mean square error against 37.4 mm for holding the latest estimated displacement. Of 225,635 grants including fault cases, 208,037 forecasts matched, 16,438 were unavailable and 1,160 extended past termination. Of the matches, 207,641 fell inside twice the predicted deviation. The observations are highly correlated and the scale remains uncalibrated.

### Fault behavior

Historically, all arms requested retrieval on all 48 navigation loss, scan loss and combined cases. For 16 stuck-wing cases, eight reference runs and five wave-in-trim runs requested retrieval. The remaining cases finished despite the fault. Across the 64 faults the reference averaged 3.826 W, wave-only 4.080 W, original joint 4.075 W and trial tracking with diagnostics 3.820 W. This difference in fault response needs attention even where completion improves.

On fresh faults all four arms requested retrieval on 14 of 16 routes, including every navigation loss, scan loss and combined case and two of four stuck wings. The other two stuck-wing runs finished. Fault means were 3.984 W for the reference, 4.108 W for the original joint and 3.986 W for the guarded alternatives. Simulated requests do not establish physical recovery.

## Reproduce a single voyage

Use the [sailing package setup](../../packages/sailing/README.md) from the repository root. Each new run needs an unused output directory. Replace `--browser` with `--replay` for an offline replay of the native run.

```sh
uv run python -m tools.boat_analysis.cli sail rough --policy economy --wave-estimator monitor --swell --browser --output build/analysis/effects-live
uv run python -m tools.boat_analysis.cli sail beat --policy economy --tracking-estimator guarded --wave-estimator monitor --current-estimator trial --output build/analysis/effects-beat
```

The default retains the original MEMS V2 navigation and three-pole heave. Each selector defaults to `baseline` when another family is chosen. A saved job without explicit selectors keeps its existing meaning. The older `--estimation-trial` flag still selects all three `trial` settings together. A job cannot mix that flag with individual choices. These trials require V2 observations.

| Selector | Effect on the shared controller |
|---|---|
| `--wave-estimator trial` | Publish the [modal response](wave_estimation.md) and feed its current displacement to the economy controller. |
| `--wave-estimator monitor` | Publish the same estimate and forecast while feeding the original three-pole displacement to command shaping. |
| `--tracking-estimator trial` | Use the earlier experimental [contact bank](contact_estimation.md) and its passing logic. |
| `--tracking-estimator guarded` | Use the new confidence check for sustained action. Tracking selectors require the predictive or economy controller. |
| `--current-estimator trial` | Publish the estimated current and leeway when observable. Neither quantity enters steering. |

The [receiver](../../packages/sailing/src/observation.rs) sends the same corrected inertial acceleration to both heave filters in monitor mode. Each has its own state, warmup, sample time and reset. The [controller](../../packages/sailing/src/lib.rs) gives the baseline result only to the local copy used by command shaping. Missing or stale height cannot establish calm. The motion forecast has no steering authority. The controller sees no simulated wave phases, vessel identities or future motion.

## Measure the effect on a route

The [study driver](estimator_effects.py) obtains the selector combinations and weather draws from OpenSysML. It reuses the signed trial 105 section profiles, mirrored headings, 10 ms physics clock, 100 ms grants, 1.45 rad/s loaded rate and equipment budget. Neither the sensor settings nor the seeds vary between arms. The actual observations can diverge after different commands move the hull. Mirrored headings and alternative aerodynamic coefficients share weather and cannot count as independent evidence.

```sh
uv run python -m reviews.sailing_loop.estimator_effects --phase historical --workers 6 --output build/analysis/sailing-loop/effects-historical
uv run python -m reviews.sailing_loop.estimator_effects --phase reserved --workers 6 --output build/analysis/sailing-loop/effects-reserved
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/effects-reserved/batch.json --browser --job-index 3 --output build/analysis/effects-inspect
```

For an independent check against the previous local record, add `--against build/analysis/sailing-loop/estimation-pairs` to the historical command. This reads the earlier outputs only after running the new simulations and checks their recorded digest. The historical comparison covers six ordinary routes × 20 weather draws × four heading and aerodynamic combinations, five traffic routes × 12 draws × four combinations and four fault cases × four draws × four combinations. The fresh comparison uses six, four and one new draws per class, respectively. Fault denominators are small, especially in the fresh set.

Each directory contains the replayable batch, ordered results, per-route arm indices, summary and provenance. The index links every loss or new hazard to its case, seed, heading and coefficient assumption. Its `arms` fields are zero-based indices in this batch. The top-level `reference` and `candidate` indices refer to the earlier schedule. Every outcome, including an early retrieval request, contributes to its class. An eligible cell means a modeled sampling opportunity. No water-quality measurement is certified.

For the tables, sum `wingWh`, `rudderWh` and `elapsedS` from the `ordinary` and `traffic` arms in `summary.json`. Multiply the energy sum in Wh by 3,600 and divide by the elapsed seconds. The file's `all` group also includes faults. This reproduces 1.112 W for the earlier reference and 1.492 W for the earlier joint settings. With the optional archive comparison, all 784 reference and 784 joint physical results matched the recorded outcomes. The script checks independent repeats at another worker count for one matched route per case. All 105 historical and 60 fresh repeats matched the jobs and outputs exactly, excluding wall-clock timing.

The 13 December 2026 runs used six workers, the native OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`, historical first seed 549755988911 and fresh first seed 1099511722276. The first traffic and fault seeds add 100 and 200 respectively. Each local provenance file records configuration, section selection, source hashes and build identity.

| Study | SHA-256 of batch.json | SHA-256 of provenance.json |
|---|---|---|
| Historical | `1648aa6d8b763d3c87092c2d656883008b06a7a28e851f51d3f449e1b1aa57da` | `73eb1edf0a868a3bba108198c25c70a0fa89850fdc784881b8b514a026a7338c` |
| Reserved | `cab60256ec73243be06176b61657c168347cbd33750884917171cb9d2e2ff6d6` | `1556dca978339cd774215d03deb1be999f08b0fecd5ae966eea75824d9d0f24e` |

### Reading the power records

The [meter](../../packages/sailing/src/river/power.rs) integrates wing and rudder electrical power by the active steering mode, including the disabled intervals. Their duration and energy sums must reconcile with each run. Each group mean divides total joules by total elapsed seconds. The controller counts grants, actual changes in encoder setpoints, absolute commanded angle changes between enabled grants and holds by axis. The plant separately supplies physical shaft travel. The diagnostic command checksum complements the exact outcome comparisons.

The economy stage initially waits four seconds. The decision bins separate resets from the subsequent wait, unavailable height, other overrides, shaping during turns, steady shaping and grants outside the filter.

For historical attribution, subtract the reference mean from each single change. Report the joint change remaining after subtracting these single changes separately. This residual includes nonlinear interactions and route duration changes. The held-out comparison uses the baseline, original joint choice, guarded tracker alone and guarded tracker with wave monitoring and current diagnostics.

## Embedded checks

From `packages/sailing`, run the repeatable controller checks and link a bench configuration.

```sh
cargo test --locked --test estimators
cargo build --locked --release --no-default-features --features board,economy,monitor-wave,guarded-tracking,trial-current --bin u575 --target thumbv8m.main-none-eabihf
```

The original `estimation-trial` feature retains its joint selection. Alternatives are `monitor-wave` or `trial-wave`, `guarded-tracking` or `trial-tracking`, and `trial-current`. Use bench mission policy 0 to exercise the economy path. The independent permit, deadline and recovery checks are unchanged. The [debugger readout](wave_estimation.md) is separate from the command mailbox. Per-run effect counters and per-mode energy integration are host diagnostics. Additional processor demand and interrupt headroom need hardware measurements.

All 65 focused Rust tests passed, including [selector round trips, command equivalence and invalid-sensor response](../../packages/sailing/tests/estimators.rs). The following STM32U575 Cortex-M33 release links used Rust 1.99.0. Flash sums vector table, text and read-only data. Static RAM includes controller state and the bench mailbox.

| Link | Flash bytes | Static RAM bytes | Direct-call stack estimate, bytes |
|---|---:|---:|---:|
| Default board | 112,536 | 16,372 | 9,448 |
| Economy reference | 111,976 | 16,372 | 9,448 |
| Economy with original joint flag | 113,392 | 16,432 | 9,328 |
| Economy with wave monitor only | 113,408 | 16,432 | 9,328 |
| Economy with trial tracker, trial current or guarded tracker individually | 113,320 | 16,432 | 9,328 |
| Economy with wave trial only | 113,400 | 16,432 | 9,328 |
| Economy with wave monitor and trial current, with either trial or guarded tracker | 113,400 | 16,432 | 9,328 |

All ten binaries reserve 14,232 bytes of controller state. The runtime-selectable families still cost memory in the default build. Relative to the [first combined study](wave_estimation.md), its default board link added 3,592 flash and 40 static RAM bytes. The largest direct path seen in the disassembly runs through control, passing, guidance and trigonometric argument reduction. This estimate excludes indirect calls and interrupts. The existing 16 KiB linker allowance and 4 MHz bench clock are unchanged. There is no measured stack high-water level or proof of completing a 100 ms grant within 400,000 cycles.

Local maps, disassembly, section sizes, hashes and test logs are under `build/analysis/sailing-loop/effects-link`. The native runner SHA-256 is `20e5d49d551b79d3de237c69cc9e75a053ab75c0ebadf34a1bf9e3a5ad723516`. The 653,727-byte WebAssembly module has SHA-256 `0f13bbc34785fbabc41e86d705b964811233e37e871def30e63df51356fc1c34`. The monitor, guarded tracking and trial current STM32 ELF has SHA-256 `bc797ed5e2fed4d05320d7b5603531111e15bca4e6ce85d20550530106d0a03b`. No device was flashed.
