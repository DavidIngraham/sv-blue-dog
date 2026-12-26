# Fleet station implementation and verification

20 December 2026 · [Owner outcomes and challenges](requirements.md) · [Original interaction study](README.md) · [Earlier continuity audit](continuity.md)

The working ground control station (GCS) is in [projects/shore](../../projects/shore/README.md). The [chart workspace](../../projects/shore/web/ops/workspace.js) uses the Gorge reach and separate simulation instruments. The [hosted service](../../projects/shore/backend/src/fleet.rs) resolves login, assignments, clock and SQLite state. The [browser worker](../../projects/shore/web/station-worker.js) hosts the same [Rust station](../../projects/shore/station/src/application.rs) with simulated devices and IndexedDB. The illustrative pages in this review directory remain a record of the original design.

**What the evidence supports.** A check below means a particular software case ran. Inspection means the named source supports the behavior, with the proposed challenge still open. Partial identifies a narrower capability or a material evidence gap. These labels concern the [review IDs](requirements.md), not physical qualification or a change in vessel authority. SC-005 and the independent chart, update and launch rules still apply.

## Seven steps to the integrated bench

The [SC-01 command path](../../models/science/command-boundary.sysml) assigns operator review and signing to shore, admission to the vessel and experiment controls to the simulation plugin. Each independently executing microcontroller owns its hardware abstraction layer (HAL). The [verification objectives](../../models/verification-system/verification.sysml) distinguish portable functional replay, linked ARM emulation and measured board timing.

1. **Specify interfaces.** The [native checks](../../tests/tooling/runtime/test_command_boundary.py) cover operator, station, radio, plugin, vessel HAL, head HAL and serial directions. A typed path does not establish timing or hardware acceptance.
2. **Exercise both endpoints.** [Browser radio queues](../../projects/shore/web/sim/link.js) carry signed tasks and return frames. [Paired stations](../../projects/shore/backend/tests/fleet.py) test lost receipts, altered commands, retries and field isolation. Hosted and static device journals still share a process or service with shore. Link budgets and local record retention remain in Rust.
3. **Consolidate the vessel application.** Move remaining [browser guidance and status assembly](../../projects/shore/web/sim/vessel.js) into the common Rust vessel runtime. Compare a transit, Hold and new objective from the same inputs on native and WASM builds.
4. **Substitute peripherals individually.** [W1G](../../projects/simulation/src/river/wind_head.rs) exercises modeled serial reports and real Rust processing behind a paired capture fixture. Compare timing and rejection against bench captures. S1 needs separate wing and rudder instances, with encoder, current and PWM events at drive cadence. N1 currently has separate receiver replays.
5. **Keep simulation controls isolated.** The plugin owns trial conditions. Check stale operational reports through outages with the dock closed, while the simulated world advances. Complete separation of maintenance and telemetry transport from the shared adapter remains open.
6. **Repeat on the inhibited bench.** Use the same signed tasks, replies and device traces on VC1. Emulate linked target paths for reset and resource regressions. Measure release-to-output latency, stack and missed deadlines under concurrent load on each actual board.
7. **Retire compatibility paths after parity.** The live simulator uses the radio and device operations. Keep legacy step fixtures until their remaining bulk update and journal checks have equivalent coverage. Gate the packaged station, solver, cross-build and receiver replay independently.

## Evidence used

* [Paired trace](../../projects/shore/backend/tests/fleet.py) runs the same events and operator actions against a disposable authenticated server and the compiled WebAssembly station. Twelve enrolled IDs include missing reports, mixed decisions, retry, replay, conflicting destinations and revoked scope. A second station tests field access and rejects demo ingestion.
* [Service tests](../../projects/shore/backend/tests/smoke.py) exercise storage, credentials, review, corrections, receipts, chart delivery, release and rollback. The [read-only preflight](../../projects/shore/station/src/preflight.rs) uses the same edge limits in each host. Only an isolated simulated trust domain exists in the browser.
* [Fleet browser checks](../../projects/shore/web/tests/fleet.mjs), [static sessions](../../projects/shore/web/tests/static.mjs) and [solver exercises](../../projects/shore/web/tests/solvers.mjs) separate operator interaction, persistence and actual sailing logic. The static timing observations cover short sessions on one machine. Disk use, journal growth and responsiveness for a full campaign remain open.
* The [mixed gateway exercise](../../projects/shore/web/tests/gateway.mjs) used nine seconds offline followed by 81 seconds on the simulated LoRa link. The observation taken at three seconds arrived at 27 seconds. The newest received status reached an age of 16 seconds. The queue peaked at three records. The [edge test](../../projects/shore/gateway/tests/edge.rs) also exercised repeated competition for the next transmission, retries and urgent status priority. These timings apply to the synthetic workload only.
* [Display calculations](../../projects/shore/web/ops/sailing.js), [weather](../../projects/shore/web/ops/weather.js) and [reported motion](../../projects/shore/web/ops/telemetry-panel.js) supply operator instruments. Earlier [sailing examples](sailing.test.mjs) exercise the same arithmetic. The legacy concept’s sample feeds do not establish production delivery.

## Who can authorize a command?

The question for SC-01 with the 960 mm wing, in both the science and sealed-blank exercises, is whether a simulation action can stand in for an operator decision or an onboard check. A virtual boat supplies the local observations and exercises the pilot. Only the station can sign the reviewed request. The onboard receiver can still refuse it. An operator must be able to tell which step failed and on which boat.

The [native model](../../models/science/command-boundary.sysml) places a common review, delivery, observation and public projection path on all three configurations. Only the two virtual configurations add disturbance and truth flows. The field and local hosted configurations have a separate maintenance path. The hosted exercise uses isolated keys, clocks, operator sessions and storage. A static exercise runs the station locally as a scoped visitor. Its record decisions stay in the visitor’s journal. The browser cannot attest real equipment state.

The following scopes refine existing SC-01 obligations. Each inherits the matching V-SC verification objective. The [native plan](../../tools/boat_analysis/science.py) records the owner, check and project paths under each parent. A referenced procedure identifies where to look for evidence, without implying physical acceptance.

| SysML scope and planned check | Finding and enforced boundary | Regression or remaining challenge |
| --- | --- | --- |
| SC-030 · `dispatchAuthority` → `reviewDispatch` | A direct task could skip fleet review. The [station](../../projects/shore/station/src/application.rs) rechecks role, vessel assignment, identity, reviewed revisions and destinations. The [native task API](../../projects/shore/backend/src/delivery.rs) restricts direct commands to bound Hold and Abort. | [Paired station trace](../../projects/shore/backend/tests/fleet.py) and [HTTP requests](../../projects/shore/backend/tests/smoke.py) cover mixed recipients, replay, revoked scope and repeated requests. |
| SC-030 · `localAcceptance` → `rejectReplay` | A change of boat, source, boot or chart invalidates the [signed movement binding](../../projects/shore/API.md#commands-and-packages). The device checks its own evidence. A stop still needs an authentic, unexpired instruction for this owner and boot. | [Edge checks](../../projects/shore/gateway/tests/edge.rs) and the [inhibited VC1 loop](../steering/rehearsal.py). Check operational link timing and actual inhibit hardware before deployment. |
| SC-030 · `operatorFeedback` → `explainDecision` | A generic block or numeric veto hid the deciding stage. The [inspector](../../projects/shore/web/ops/fleet.js) uses the station’s per-command reasons and delivered receipts. The [publisher](../../projects/shore/web/sim/vessel.js) withholds the physical finish score. | [Browser commands](../../projects/shore/web/tests/commands.mjs) exercise the report, review, refusal and subsequent guidance. A receipt alone gives no arrival evidence. |
| SC-030 · `virtualReadiness` → `isolateDemo` | A client could request local permission or inject a receipt. The [browser](../../projects/shore/station/src/demo.rs) and [hosted adapter](../../projects/shore/backend/src/simulation.rs) derive readiness in Rust and require an onboard preview matched to the task, boot and session. A heartbeat cannot advance the age of a held fix. | [Paired trace](../../projects/shore/backend/tests/fleet.py) and [field station checks](../../projects/shore/backend/tests/smoke.py). The field service rejects simulated steps and the hosted demo has no field device routes. |
| SC-026 · `retainInhibit` → `restartInhibited` | A restart can supply new observations but cannot clear an abort or a latched helm fault. The [controller adapter](../../projects/vessel/avionics/controller/firmware/src/bridge.rs) remains output inhibited. | [Signed VC1 tests](../../projects/vessel/avionics/controller/firmware/tests/signed.rs) and [station rehearsal](../steering/rehearsal.py). Actual retrieval and persistence through power loss on installed hardware remain open. |
| SC-011 · `activationSeparation` → `challengeActivation` | The [update journal](../../projects/shore/gateway/src/journal.rs) checks activation separately from steering. The hosted exercise additionally needs an applied Hold on the current boot at Dock. A boot into idle cannot meet that condition. | [Hosted station exercise](../../projects/shore/web/tests/station.mjs) covers signed approval, failure and rollback. No installed image has been accepted on that basis. |
| SC-031 · `chartSeparation` → `challengeChart` | Staging and installing a chart leave fresh route admission with the controller. The simulator reports the solver chart separately from the installed package. | [Hosted transfer exercise](../../projects/shore/web/tests/station.mjs). The solver still uses its pinned cartridge. Test replacement and readmission against the actual navigation reader. |
| SC-032 · `projectionOnly` → `challengeProjection` | [River Watch](../../projects/shore/station/src/public.rs) publishes the approved projection only. A public read cannot acquire a control credential or see the private disposition. | [Publication and withdrawal](../../projects/shore/backend/tests/smoke.py). Repeat with commissioned data and check downstream copies. |

The [model tests](../../tests/tooling/runtime/test_command_boundary.py) follow native relationship endpoints, types and verification owners. Counterexamples move authority to the simulator, substitute an existing but unrelated test file, change a verification objective and challenge the exact expiry instant. The check distinguishes a successful query from a correct correspondence. The tests cover software decisions and interface identities. They cannot measure radio delay, human response, battery reserve accuracy or the physical response of a rudder.

### Interrupt a passage

The [interruption scenario](../../models/science/command-boundary.sysml) follows one assigned hull through review, priority delivery and reported guidance. The station can issue a stop with stale navigation if the command identity is still known. Equally recent observations from different streams cannot authorize movement. They can support a stop only when every report agrees on the vessel, configuration and controller boot. Only the live operator can request it. Discarding a draft and pausing simulated time have no such effect.

The [paired station exercise](../../projects/shore/backend/tests/fleet.py) interrupts an active loiter while a movement preview is outstanding. A Hold supersedes pending motion even with the link down. The prior passage may continue until delivery. A new movement requires another review. A pending Abort takes priority over Hold. The [inhibited controller rehearsal](../steering/rehearsal.py) gives the controller a 40 m test route, then presents a signed stop and retries the earlier objective. No physical output is enabled. The [solver check](../../projects/shore/web/tests/guidance.mjs) separately checks passive drift, cancellation before a control tick, failure of stale observations and renewed steering after a valid review. A manual takeover uses a fresh course reference over the chart guard’s eight-second look-ahead. That point supplies a local chart and return check. It cannot count as mission arrival.

To repeat the operator exercise, build the site with `uv run python -m tools.publishing.build` and run `node projects/shore/web/tests/pages.mjs build/site build/analysis/browser/commands commands` with `BLUE_BROWSER=chrome`. The two SC-01 configurations use three vessels and the default 45 m radius with 120 s dwell. The near target received an applied receipt and a matching guidance report. The longer trip received BD02 reason 9 for insufficient time to complete passage, dwell and return. This exercise measures command behavior. It provides no physical hold-distance or arrival guarantee.

The [status checks](../../projects/shore/gateway/src/admission.rs) use acquisition UTC. Equal timestamps from different streams cannot be ordered by sequence. A newly received heartbeat does not refresh an earlier fix. The simulation dock can show a calculated panel output from the modeled sun and attitude. Operations leaves solar power unknown without an actual measurement channel. The same separation applies to a controller reporting completion and an independent physical finish score.

## Disposition of the 35 proposed checks

The ID column abbreviates `PROPOSED-GCS-`. The implementation and remaining work refer to the actual [fleet interface](../../projects/shore/web/ops/fleet.js) and [API](../../projects/shore/API.md#fleet-operations).

| ID | Evidence | Demonstrated behavior and next check |
|---|---|---|
| 01 | Browser | Independent 3, 6 and 12 boat static sessions ran. The list retains focus and flags other vessels. Measure workload during simultaneous alarms before assigning one person twelve boats. |
| 02 | Browser and inspection | Planning saves a collection site and zone. The same drawing and revision path accepts hazards and transects. Exercise each edit with touch. |
| 03 | Paired trace | Missions can reference a saved shared site. A user outside its scope cannot see it. Verify coordination between two authorized operators working concurrently. |
| 04 | Browser | The chart remained visible at 390, 980, 1,120 and 1,600 pixels. Swapping fleet and inspector sides and moving the simulation dock cleared a pending hold review. The station had zero new tasks. Exercise planning drafts during competing alarms. |
| 05 | Browser | Hovering over wind VMG exposed the sign convention. Keyboard focus on Closing revealed an explanation of speed toward the target. A full touch and keyboard audit across maintenance dialogs remains open. |
| 06 | Browser | Link interruption ages delivered information while a separate simulation panel shows continuing motion. Hold permits physical drift. |
| 07 | Partial | The native service supports scoped device credentials and denies injected simulator traffic in field mode. Physical radio drivers, gateway transitions and end-to-end vessel commissioning remain open. |
| 08 | Browser | After same-origin loading, the static fleet continued offline through dispatch, delayed delivery, recovery and replay. Storage is local to the browser. No public deployment is implied. |
| 09 | Paired trace | Equivalent station decisions were exercised across both hosts, including mixed recipients and transfer eligibility. Real credentials and administrative release actions exist only on the native host. |
| 10 | Partial | Simulation, inspector and fleet widths of 342, 302 and 272 pixels survived sign-in and reload with the selected dock sides, leading instrument group and knots. Reset restored 294, 292 and 246 pixels. Independent tab groups remain a proposed convenience. |
| 11 | Paired trace | The [library](../../projects/shore/station/src/library.rs) rejects an obsolete base revision and unauthorized scope. Drafts remain local until save. Test recovery from simultaneous edits. |
| 12 | Paired trace | A changed site blocks confirmation through a mission reference. Historical revisions survive archival. Saving a plan has no chart or dispatch effect. |
| 13 | Paired trace | Confirmation rechecks session, membership, reviewed revisions, report identity, chart, epoch, prior command sequence and target conflicts. Separate destination marks are required for grouped movement. |
| 14 | Browser and paired trace | One member can receive an applied receipt while another reports a veto. A receipt alone never establishes arrival. Exercise more loss and recovery permutations. |
| 15 | Paired trace | Missing, expired and incompatible reports inhibit movement. Field ingress requires authenticated devices. Independent physical sensor and interlock tests remain open. |
| 16 | Browser and paired trace | A historical snapshot restricts dispatch and cancels prior pending studies. Returning live requires a fresh review. Status history is limited by both observation and arrival time. |
| 17 | Browser | Isolated browser journals survived refresh and duplicate-tab checks. The default static run needed no external forecast or station request after loading. Check separate devices and storage eviction. |
| 18 | Browser and paired trace | The receipt strip showed SC-01 task 1 and SC-02 task 2 with issue times. Review IDs, actor, recipients, chart and object bindings are available in the private records. Public projections exclude them. Reconstruct a complete incident across restarts and operator changes. |
| 19 | Paired trace and service | A new valid fix and first qualified credit publish automatically. Withdrawal, retransmission and credit restoration cannot silently republish a withdrawn sample. Reconcile corrections with a field archive. |
| 20 | Browser and solver | Two distinct reviewed marks reached loiter, then the return phase after five seconds of dwell. Separate trials exercised veto, degraded guidance and reacquisition. Entering return does not prove arrival home. Endpoint checks cannot rule out crossing routes. |
| 21 | Paired trace | Both hosts compile the same authorization, library, review, projection and transfer-screen code. Storage, journal adapters, credentials and real device transport have host-specific responsibilities. |
| 22 | Partial | Separate IDs, boot epochs and configuration bindings support independent vessels. The exercised fleet uses the same 960 mm candidate. A mixed 720 mm kit and physical kit change remain unverified. |
| 23 | Partial | The [publisher](../../projects/shore/web/sim/vessel.js) separates solver chart identity from the installed revision and level. The simulated gauge is unqualified. A completed transfer cannot demonstrate a fresh planner mount or route readmission. |
| 24 | Paired trace and solver | Preview, application receipt and delivered guidance are distinct. An onboard task reference and reported phase establish progress. Check a real controller restart between acceptance and commitment. |
| 25 | Paired trace | Repeated confirmation survives checkpoint restore with identical task IDs. A changed request reusing the same identity is rejected. Repeat with power loss at each physical commit boundary. |
| 26 | Partial | [Fleet science](../../projects/shore/API.md#fleet-science-counts) groups raw reports and existing per-vessel credits by referenced site revision. Campaign-level schedule adjudication and replicate qualification remain separate. |
| 27 | Browser and arithmetic | The simulator’s delivered SC-01 report showed wind-axis velocity made good of −0.4 m/s and closing speed toward the mark of +0.4 m/s. Check both tacks with independently measured wind. |
| 28 | Arithmetic and inspection | Bow heading, course over ground and target bearing use distinct directions. The display wraps signed error across north and scales projection by speed and time. Check on-water compass alignment. |
| 29 | Browser and inspection | The hosted chart drew an archived forecast with its own time and legend while fleet wind was absent. The browser simulation separately displayed a received wind direction of 271° true. Live forecast accuracy and field sensor agreement remain untested. |
| 30 | Arithmetic and inspection | Instrument calculations suppress estimates when required observations are stale or missing. A leg is needed for cross-track error, positive closure for arrival estimates. Check data loss during turns. |
| 31 | Browser and inspection | Default offline operation requires no weather calls. Optional weather uses an explicit external request and provides no guidance input. Recheck opt-in errors and units on the deployed origin. |
| 32 | Browser and solver | Signed onboard heave and a report history appear when valid. Missing estimates produce gaps. Compare with an independent vertical-motion reference. |
| 33 | Browser and solver | The 3D display uses reported attitude and simulated wing and rudder feedback for the matching fit. It cannot validate encoder placement or a different rig. |
| 34 | Partial | The display separates unknown, on and off indications. Simulated faults can highlight affected equipment. The proposed vessel has no verified navigation-light feedback. |
| 35 | Browser and service | Acquisition identity, validity and delivery age are distinct. A frozen frame cannot acquire a fresh estimate from a heartbeat. Position release excludes pose, faults and lights. |

## Did the boat return?

In the [independent sailing replay](../../projects/shore/web/tests/voyage.mjs), the 960 mm boat started outside a 20 m radius around a mark 40 m east of launch. The installed trial used seed 4201 at the Hood River bridge. At simulated time 46.9 s the boat entered the circle, stayed for five seconds and began its protected return at 51.9 s.

The nearest sampled estimate was **5.14 m from home at 101.1 s**. The simulated physical position was 5.51 m away at that instant. The controller required 3 m. At 262.6 s stale navigation latched retrieval, and at 277.6 s the run ended awaiting a recovery team. The trial therefore demonstrated a loiter without a completed return.

The [retained trials and source digests](return-trials.json) cover three conditions for the same seed, rig and loading. All three completed the dwell. **None completed the home leg.**

| Conditions | Return began | Closest sampled estimate | Retrieval trigger | Awaiting recovery |
|---|---:|---:|---|---:|
| Installed, 6.7 m/s | 51.9 s | 5.14 m | Stale navigation at 262.6 s | 277.6 s |
| Flat water, 6.7 m/s | 23.1 s | 20.86 m | Navigation domain guard, reason 9 at 545.9 s | 560.9 s |
| Flat water, 3 m/s | 47.2 s | 12.21 m | Turn fault at 109.0 s | 124.0 s |

A second solver instance received the same waypoints through the direct objective API at the same times. All 9,385 samples, including 2,696 in installed conditions, matched for estimates, commands, simulated position and termination at 100 ms intervals. The comparison isolates the station’s loiter logic. Both instances share the same controller and sensor models. These three runs cannot estimate a fleet recovery rate.

## Interpreting the shared site test

The paired trace applies two independent tasks with offset destinations, both referring to the same saved mission and site revision. Six delivered observations include three linked records, three records without a valid task link and one record missing its collection window. Both stations count one distinct site and one product. Each returns the same three existing per-record credits, including one withdrawn from public view. A retransmission adds no observation. A mismatched vessel or boot cannot acquire a site link. Removing access removes the counts.

This test answers which assignments produced reports. It does not decide whether the boat reached the intended collection position, whether two records independently satisfy one scheduled observation or whether a sensor was commissioned. Keep those questions with the campaign evidence and SC-005.

## Reproduce the station comparison

Run from the repository root in Linux or WSL with the Rust WebAssembly target, Python and Node installed. Both test services use temporary stations on loopback. The 12-vessel trace compares the virtual stations without a browser or a running user service.

```sh
export CARGO_TARGET_DIR="$PWD/build/analysis/shore-target"
cargo test --locked --manifest-path projects/shore/gateway/Cargo.toml
cargo build --locked --manifest-path projects/shore/backend/Cargo.toml
cargo build --locked --release --target wasm32-unknown-unknown --manifest-path projects/shore/station/Cargo.toml
python3 projects/shore/backend/tests/fleet.py "$CARGO_TARGET_DIR/debug/blue-shore" "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/blue_station.wasm"
```

The [station guide](../../projects/shore/README.md) covers native packaging, static assembly and the cartridge. Use the [browser procedures](../../projects/shore/web/README.md) to test the rendered instruments against those artifacts. Run `node projects/shore/web/tests/gateway.mjs` against the default local static package to repeat the outage check.

To repeat one protected return, run `node projects/shore/web/tests/voyage.mjs build/analysis/shore/preview/fleet installed --compare`. Use `flat` or `light-flat` in place of `installed` for the other two conditions.
