# SC-01 first-trial software review

For current swell performance, start with the [isolated moment forecasts](moments.md), the [sail-assisted turning study](assist.md) and its [progress-aware baseline](progress.md). The comparison reports time under control, useful progress and drive energy, recovery after disturbances and safety events. Earlier finish counts retain their original clocks and provide a comparison.

## Handoff · 20 December 2026

**Keep the boat ashore.** In the [reserved navigation test](navigation.md), the simulated sealed platform reached home within 3 m in **5 of 60** runs. Fourteen attempts never started the assignment and 41 called for retrieval after accepting it. The [wet wind-sensor bench](wet-bench.md) identifies a further risk. The firmware can reject raw acoustic readings before the simulator's motion correction. I would measure that rejection on the bench before trusting a recovery maneuver. See the [current assessment](../../docs/current-assessment.md) for the remaining physical work.

The [service interval analysis](physical-baseline.md#service-free-science-interval) found enough modeled energy for 14 days in **659 of 1,083** overlapping science starts. That is one prerequisite for service. No deployment has demonstrated 14 days of valid science and protected recovery. The [lab duty replay](duty.md) tested the proposed switching schedule with outputs inhibited. The [Rust and onboard checks](rust-baseline.md) exercised command handling, interruption and restart without actuating hardware.

The [release record](release.md) covers two anonymous browser demonstrations. **Watch a fleet** replays a fixed simulation. **Sail a fleet** runs a session-local station and simulated boats, with a separate journal for the no-lab option. Neither requires a login or connects to equipment. The local review does not certify what is currently online.

## Original plan and starting evidence

**Approved work plan · 19 December 2026 · Eight-hour target from 21:49 Pacific**

The first question is whether the boat can sail out, hold a mark and come home within its existing limits. **All three recent loiter trials ended awaiting recovery.** Direct controller playback matched all 9,385 samples. That makes the final approach and its sensor history the first things to investigate. A green command receipt, five seconds on station and a change to Return each fall short of arrival.

| Trial at Hood River Bridge, seed 4201 | Closest sampled home estimate against 3 m | Trigger for retrieval |
|---|---:|---|
| Installed, 6.7 m/s wind | 5.14 m | Stale navigation at 262.6 s |
| Flat water, 6.7 m/s | 20.86 m | Navigation domain guard, reason 9 at 545.9 s |
| Flat water, 3 m/s | 12.21 m | Turn fault at 109.0 s |

The target for the session is a tested software candidate and a reproducible dry-bench package. There is no physical boat. [SC-01](../../models/science/mission.sysml) withholds authority for any water trial, including supervised trials. No run grants hardware acceptance.

## Approved scope

| Decision | Working decision |
|---|---|
| First fit | One SC-01 with PV2, W1G, the 960 mm wing and the current steering and drive equipment. Remove the lab and its duty. Model a sealed blank, plumbing state and actual provisions. Keep navigation, sensing, traffic, communications, alarms, solar and protection. Retain the loaded control. |
| Exercise | One guarded departure, loiter and home leg per run, up to 900 s in the geographic fixture. Separate virtual 24-hour outage tests and a 14-day power ledger. These test horizons set no mission duration. |
| Work scope | Three coordinated workstreams in this checkout. The lead owns priorities, configuration freeze, serial shared validation and handoffs. Keep candidate fixes separate from locked controls. |
| Delivery | Local work and reviewed Pages release. The initial review covers 441 pending paths, including earlier unstaged work, with 97 modified, 16 deleted and 328 untracked. Reconcile the final diff against that inventory. Keep unrelated work untouched and out of the release. No other hosting, upstream changes, physical commands, firmware installation or purchases. |

Owner approval includes selective reviewed commits, earlier work needed for this release, a push to `main`, monitoring CI through completion, fixes within scope, public verification and rollback if necessary. The approval excludes unrelated changes and hardware operation.

## Service interval and cost

Count time from commissioning at launch until the earliest required hands-on intervention, loss of valid science or loss of recovery reserve. Keep the cause, elapsed time, configuration and evidence for each endpoint. A run still healthy when observation stops is right-censored at that time. Do not count it as a later success. Compare matched weather, mission windows, payloads and recovery rules.

| Owner objective | Evidence needed |
|---|---|
| 72 hours initially, 7 days minimum viable, 14 days in at least 90% of science deployments, 30 days for design and 90 days as a stretch | Report the population, qualifying intervals, failures by cause, censored runs and uncertainty. A platform-only trial can establish recovery or servicing bounds but cannot earn science coverage. |
| At least 95% of scheduled windows, at most one consecutive miss | Count missing, invalid and unverified windows against the scheduled denominator. Record the longest run of misses. |
| At most one unscheduled intervention per 30 vessel-days and one person-hour per routine visit | Separate unscheduled actions, remote effort and time on site. Report the observation period and the number of vessels at risk. |
| Cost per accepted observation | Use matched windows and full cost against the conventional method. Show no ratio where counts, cost, currency or comparator are missing. |

The operational station may show only received, current private service records. A missing forecast stays unknown. Acquisition uptime, raw sample counts and virtual credits cannot establish either a qualified service interval or a field forecast.

## What would count as progress?

**Keep the existing gates.** [SC-006](../../models/science/requirements.sysml) requires valid evidence and usable energy strictly above the next leg, conservative home cost and positive reserve. Give no advance credit for uncertain sunlight, dock power or motor rescue. Preserve the 3 m home criterion, chart and turn limits, stall protection, stale-input responses and recovery latches. An unresolved violation stops that run. Record its cause and preserve the trace.

**Engineering screens for this session** guide software decisions. They do not establish field reliability.

- Reproduce the three [failed trials](../fleet/return-trials.json) and compare the simulator against direct control on matched inputs. Separate approach geometry, sensor loss, turn response, current, loading and interpolation effects before changing the controller. Inspect closest estimate and physical truth independently. Recheck rejected commands and state across a controller restart.
- Tune on development seeds only. Freeze a candidate, then run 60 previously declared, unused nominal cases over six chart origins, two directions and five distinct draws per pair. Aim for **60/60 complete returns** within the original home limit, with reserve intact and no retrieval, collision or stall. Count every refusal, timeout and unfinished run. Keep the first score if a fix needs a new holdout. Test stress and injected faults separately for timely inhibition and safe recovery behavior.
- Compare upwind, downwind and cross-current speeds, successful tacks and time lost, cross-track error, closest approach, duration, minimum reserve, gross and net Wh, and Wh/km by channel. Check for zero lab draw in the blank configuration and reconcile independent battery accounting within 1%. Keep solar yield, conversion losses and battery flows distinct.

**Provisional performance screen.** Repeat the [eight 55 m upwind passages](../../projects/vessel/actuation/servo/cad/Installed-Checks.json) with their original loaded configuration, seeds, sampling holds and eligibility rules. Keep 8/8 returns, at most 2,373 s summed outward and at most 3.729 Wh summed net round-trip draw. The loaded boat took 296.6 s per outward leg and 40 tacks in total, versus 249.9 s and 34 tacks at the earlier loading, which used 3.000 Wh. A stretch goal is to regain half the lost time, reaching 2,186 s total or 273.25 s per leg without increasing energy or weakening authority. These are passage times with holds. They establish neither wind-axis speed nor no-lab performance.

**Energy sanity check.** The [sizing assumptions](../../docs/energy.md) give 501.12 Wh nameplate, 350.784 Wh usable and 70.1568 Wh protected, leaving 280.6272 Wh. Removing the scheduled laboratory duty alone changes 59.707 to 56.373 Wh/day. That implies 4.98 days without harvest or 36.33 Wh/day of retained solar contribution to reach 14 days before extra margins. The integrated solver currently charges 10 W whenever navigation is powered. The route screen separately uses 6 W. Reconcile these durations and loads before interpreting any no-lab prediction.

## Who owns the work?

| Stream | First deliverable | Evidence and next work |
|---|---|---|
| A · [Sailing and physical configuration](physical-baseline.md) | Own the active configuration, hull and drive bindings, native sailing control and WASM parity. Establish loaded control and sealed-blank mass, center of gravity, inertia, trim, drag and power. | Compare terminal approaches on matched draws. Preserve the failed traces and replay the frozen candidate. Investigate the highest remaining loss of control or energy discrepancy. |
| B · [Rust and onboard evidence](rust-baseline.md) | Inventory all nine Rust crates and missing board applications. Connect time-tagged navigation and W1 measurements through the U575 decision to the S1 bus and observed telemetry, with outputs inhibited. | Cross-compile the target, distinguish real drivers from deterministic test doubles, and exercise missing, corrupt, delayed and repeated messages, restart, power supervision and partial updates. No production bypass. |
| C · [Public examples and shore integration](web-baseline.md) | Repair the failed PV1/PV2 gate. Stage **Watch a fleet** at `/sv-blue-dog/watch/` with read-only synthetic playback and **Sail a fleet** at `/sv-blue-dog/fleet/?boats=3` with 3–12 isolated boats. Retain both research labs. | Test the exact Pages artifact, local roles, Cat-M loss, shared LoRa congestion, replay, signed transfer, activation veto and rollback. Prepare repeatable simulated-bus and hardware-in-the-loop procedures for the unbuilt equipment. |

## Checkpoints after approval

| Elapsed | Evidence expected at handoff |
|---|---|
| 30 min | Record `main` at `66bf423`, last live `ac666af`, existing edits, source and tool pins, baseline hashes, trial matrix and file ownership. Freeze shared interfaces and agree the serial test queue. |
| 2 h | Replay the three misses, isolate the energy discrepancy, document board build and driver gaps, reproduce the failed deck gate and stage both browser entry points locally. |
| 4 h | Show a candidate approach against its control, one inhibited sensor-to-command trace with feedback, and isolated public replay and simulation under the real Pages subpath. Flag missing dependencies before claiming integration. |
| 6 h | Freeze the candidate inputs. Run the nominal and fault screens, cross-target tests, outage and energy ledgers. Generate one versioned site from the tested inputs, verify manifests, privacy, links and rollback. |
| 8 h | Report exact runs, failures, timings, configuration hashes, impact and unresolved hazards. Hand over the bench sequence, release status, owners and next measurements. If authorized, distinguish a push from a verified deployment. |

Keep shared model preparation, tests and publication builds serial. If a stream blocks, continue independent work on fault coverage, trace review, recovery steps or trial instrumentation. If a design choice would change a mission guard, physical interface or public-data boundary, leave that choice open for approval. Record each unimplemented driver or missing measurement with its owner, current substitute and next bench action. If scope overruns, preserve the recovery evidence and inhibited control path first.

The [release record](release.md) distinguishes local tests from a deployed revision. Only a reviewed, green Pages artifact may replace the public site. No hardware trial follows from a successful software run.
