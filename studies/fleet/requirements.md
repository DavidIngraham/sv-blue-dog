# Fleet GCS needs and acceptance examples

[Implementation and evidence](implementation.md) · [Design record](README.md) · [Continuity audit](continuity.md) · [Current station API](../../projects/shore/API.md)

These stable review IDs separate owner outcomes from implementation proposals. The model scope, proposed release changes and software split below record the original design review. For the implemented decisions, use [SC-030 and SC-032](../../models/science/requirements.sysml), the [station contract](../../projects/shore/API.md#fleet-operations) and the [evidence table](implementation.md). Automatic publication follows a valid accepted fix or an existing credit. The suggested automation of scientific credit itself remains outside this implementation.

## Owner outcomes

| ID | Proposed obligation | Observable check |
|---|---|---|
| PROPOSED-GCS-01 | The GCS shall support one operator supervising 3–12 vessels with one in focus. | At 3 and 12, focus A, alarm B and inspect C. Keep the fleet and alarm visible. No accidental command. |
| PROPOSED-GCS-02 | The GCS shall support chart-based creation of zones, hazards and collection sites. | Draw and edit all three without an external file. |
| PROPOSED-GCS-03 | The GCS shall retain shared objects across missions. | Reuse a saved site by ID in another mission. A second authorized operator sees that revision. |
| PROPOSED-GCS-04 | Operators shall be able to rearrange panels around the chart. | Switch to planning and back. Preserve view, draft and alarm context. |
| PROPOSED-GCS-05 | The GCS shall confine explanations to contextual tips. | Inspect normal, empty, fault and replay states. Keep identifiers, units, actions and warnings visible. Exercise pointer, focus and touch. |
| PROPOSED-GCS-06 | The demo shall dock simulation instruments alongside the visible GCS. | Lose the link. Only the simulation shows continuing movement. The last fix ages on the GCS. |
| PROPOSED-GCS-07 | Hosted operation shall support enrolled physical vessels. | Exercise a real path change and device revocation on a controlled bench. |
| PROPOSED-GCS-08 | A static site shall run the simulated fleet and backend in one browser session. | After loading assets, disconnect. Create a mission, interrupt delivery, reconcile receipts and replay history. |
| PROPOSED-GCS-09 | Browser and native stations shall make equivalent decisions under equivalent inputs and authority. | Compare the common scenarios below. Normalize only disposable identities and transport encodings. |
| PROPOSED-GCS-19 | River Watch shall publish eligible track telemetry and science automatically. | Deliver a fix and a qualified sample. Verify immediate publication without a separate release action. |
| PROPOSED-GCS-20 | Loiter here shall support one or more vessels from a chart point or site. | Run the [three-vessel trace](README.md#loiter-here). Observe transit, acquisition, loiter, interruption, replacement, cancellation and completion. |
| PROPOSED-GCS-21 | Native and browser stations shall share one operational decision implementation. | Verify both build graphs use the same Rust code. Inspect adapters for copied policy, including JavaScript. Run both through the [common contract](#sharing-the-backend). |
| PROPOSED-GCS-27 | Operators shall be able to reveal or hide sailing performance, including wind VMG. | Select two boats on opposite tacks. Compare windward progress and closure toward their marks. Switch units and hide the instruments without changing the missions. |
| PROPOSED-GCS-28 | Operators shall be able to compare bow heading, course over ground and objective bearing on the chart. | Set heading 350°, course 355° and objective 005°. Verify three distinct directions, signed course error +10° and a timed course vector scaled by ground speed. |
| PROPOSED-GCS-29 | Operators shall be able to switch local wind observations and external forecast flow on independently or together. | Use the [weather exercise](README.md#try-the-sailing-chart). Distinguish local fixes, grid cells, UTC, reference heights and missing coverage. Verify that a wind from the west flows east. |
| PROPOSED-GCS-32 | Operators shall see the focused vessel’s signed heave estimate and recent history. | Compare positive, negative, zero and invalid readings. Verify units, local reference, capture age, estimator warmup, dropout and restart. Show a gap during loss. |
| PROPOSED-GCS-33 | The operational 3D panel shall show reported attitude and wing and rudder positions for the focused hull and configuration. | Compare independent signed rotations. Send feedback differing from the command. Switch hulls and replay a delayed report without inheriting another boat’s pose. |
| PROPOSED-GCS-34 | The inspector shall distinguish known navigation lights on and off from unknown state, and highlight faults on affected equipment. | Remove light feedback without suppressing pose. Test a detector alert, a steering fault and an unmapped fault. Unknown reports cannot mean all clear. |

## Proposed implementation safeguards

| ID | Proposed obligation | Challenge |
|---|---|---|
| PROPOSED-GCS-10 | The station shall store dock, split, tab and size preferences per user and environment. | Restore a layout. Never restore credentials, grants or armed actions. |
| PROPOSED-GCS-11 | The library shall maintain scoped drafts and immutable revisions. | Two users edit revision 7. After one saves 8, require conflict resolution from the other. Deny unauthorized reads and edits. |
| PROPOSED-GCS-12 | Missions shall reference object identity and revision. | Edit or archive a site. Flag affected plans, retain dispatched snapshots and issue no automatic command or chart change. |
| PROPOSED-GCS-13 | Command review shall bind session, fleet, recipient, role, grant, boot epoch, configuration, chart and mission revision. | Change focus or any binding before confirmation. Reject stale review even by direct request. |
| PROPOSED-GCS-14 | The station shall reconcile outcomes per recipient. | A accepts, B rejects, C loses a receipt. Distinguish delivery, application, arrival and uncertainty. |
| PROPOSED-GCS-15 | Operational controls shall depend only on received information and current authority. | Inject missing, future, invalid or contradictory reports. No simulated truth substitution. Preserve onboard inhibits and stop semantics. |
| PROPOSED-GCS-16 | Replay shall inhibit dispatch. | Scrub, use shortcuts and retry an old approval. Confirm zero tasks and fresh review on returning live. |
| PROPOSED-GCS-17 | Demo sessions shall be isolated from each other and operations. | Start fresh profiles on two devices. Record all network requests. Allow static-origin assets only. Reset one fleet without affecting the other. |
| PROPOSED-GCS-18 | The station shall retain command provenance without exposing secrets. | Reconstruct actor, UTC, fleet, target, grant reference, reviewed revisions, task and receipts. Exclude tokens and keys. |
| PROPOSED-GCS-22 | Each vessel shall retain its own configuration and boot identity. | Run two distinct hulls on the same 960 configuration and one on the 720 kit. Swap kits. Reject stale studies. |
| PROPOSED-GCS-23 | The station shall distinguish staged charts from the navigator’s active chart and level basis. | Interrupt replacement. Require the planner’s active digest, level basis and route readmission before claiming use. |
| PROPOSED-GCS-24 | Active goals shall require matching onboard guidance reports. | Fail controller commitment after edge acceptance. Preserve the prior report and show rejection or unknown. |
| PROPOSED-GCS-25 | Retrying a reviewed request shall have at most one command effect per recipient. | Lose the receipt, restart and retry. Count one application. Reject altered content under the same identity. |
| PROPOSED-GCS-26 | Campaign credit shall distinguish scheduled observations from individual vessel reports. | Two boats submit one product window. Retain both observations. Retries and corrections cannot multiply credit. |
| PROPOSED-GCS-30 | Derived sailing instruments shall require fresh, compatible observations and a matching leg where applicable. | Drop the wind bearing, then the course. Require unavailable readings for affected calculations. Keep valid independent readings. Hide arrival estimates when opening range or loitering. |
| PROPOSED-GCS-31 | The optional forecast shall be isolated from vessel data, mission replay and guidance. | First prove zero external traffic in the default demo. In the separate opt-in review, check one fixed public query, no credentials, clock rollback, timeout and bad units. Never substitute another model, a fleet fix or simulation truth. |
| PROPOSED-GCS-35 | The inspector shall distinguish estimator validity at acquisition from delivery age and protect private pose data. | Freeze the simulator, continue heartbeats and lose a delivery. No observation becomes younger. Send a legacy status and verify gaps. Release a track and confirm neither pose nor faults appear publicly. |

### Reported motion contract

Use [private reports](../../projects/shore/API.md#private-vessel-pose) only. Retain vessel, clock, boot, source, configuration and acquisition identity. Extend the SC-010/029 transport exercises to check late and out-of-order updates under the LoRa byte limit. Test missing feedback per axis, stale geometry, switching to another fit and a light state unknown independently of position. The [source audit](continuity.md#operational-pose) distinguishes the navigation estimates, modeled feedback and example indications. Approval of a physical light installation or qualified motion feedback requires separate evidence.

### Sailing instrument contract

The [continuity audit](continuity.md#sailing-instruments-and-wind-layers--high) identifies missing directional telemetry. Extend SC-010 reporting tests for partial updates on both links. Preserve vessel and source identity, observation and fix UTC, true heading, valid Earth-relative velocity, wind reference height, quality, and active leg revision. A scalar wind speed alone cannot produce an arrow. A weather overlay cannot fill that gap.

Use clockwise true bearings. At 2 m/s north, wind from north and a mark due south, require wind VMG +2 m/s and objective closure −2 m/s. A reversal of the bow alone changes relative wind angle, leaving both speeds unchanged. Test calm, missing fixes, stale and future reports, direction wrap, leg change, simultaneous sources and replay. Treat assumed laylines and constant-closure estimates as advisory.

For deployment, put observation validation and derived quantities in shared Rust and use the same fixtures in the browser worker and native station. Separate provider access from calculations. The [JavaScript instruments](concept/sailing.js) and [weather adapter](concept/weather.js) demonstrate this interface only. Any production weather feed needs a provider agreement, an approved data boundary and source metadata independent of the simulated clock.

## Existing model scope

The prepared [SC-01 science set](../../models/science/sources.json) uses [OpenSysML v0.13.0](../../tools/boat_analysis/model/opensysml.json). The native `BlueDogScienceRequirements::Coverage` result names the following [requirements and planned objectives](../../models/science/requirements.sysml). The responsible parts are under [operations.shoreReview.station](../../models/science/mission.sysml). These links do not establish product verification.

| Existing requirement and objective | Current allocation and fleet test extension |
|---|---|
| SC-029 LocalTransport · V-SC-029 | `localGateway` · Exercise interrupted, reordered and duplicate traffic for several vessels with LTE-M and remote service down. Preserve live priority, per-stream gaps and contiguous progress. Attempts to fragment complete packages onto LoRa still fail. |
| SC-030 ShoreAccess · V-SC-030 | `accessService` · Check anonymous, operator, admin and device operations directly and through panels. Test revoked sessions, unauthorized fleet members and replay. Explicit fleet and shared-object scope and a public track projection require model changes. |
| SC-031 ChartProvision · V-SC-031 | `chartPreparation` · A hazard drawing is advisory. Independently review the source and compiled reach. Interrupt delivery, retain the prior chart and require onboard compatibility, time, integrity and route readmission. An older level digest cannot update a new chart. |
| SC-032 SciencePublication · V-SC-032 | `publication` · Import new schemas and conflicting retries. Check one credit per scheduled product window, withdrawal and the public field allowlist across vessels. |

## River Watch publication

The owner selected automatic publication. The current [track release](../../projects/shore/backend/src/tracks.rs) and [science release](../../projects/shore/backend/src/data.rs) are separate administrator actions. The following changes to eligibility and [exposePublished](../../models/science/updates.sysml) are proposed. No live permissions have changed.

| Record | Proposed public result and trigger |
|---|---|
| Track | On acceptance of an authenticated, explicitly valid fix, publish public vessel identity, acquisition UTC, WGS84 location and any valid heading and speed. Preserve gaps and label age. A late point belongs at its historical time. |
| Science | On credit, publish approved product, quantity, value, units, uncertainty, quality and permitted location, time and depth. Automatically credit when preapproved product, schedule, commissioning, calibration, reference and quality conditions all hold. Keep unresolved observations pending with reasons. |
| Invalid, missing or repeated | Retain source evidence privately. Never turn missing data into zero, treat a stale fix as current or issue a duplicate credit. Identical retries have no new effect. Reject conflicting content under the same identity. |
| Correction or withdrawal | Append a linked revision or withdrawal. Recompute eligibility and propagate the change by public revision cursor to current layers, replay and subsequent exports. Test offline resumption and a duplicate of the withdrawn record. No silent resurrection. |

Revise SC-030 and V-SC-030 to permit public fixes alongside eligible science. Extend SC-032 and V-SC-032 with automatic publication, correction and withdrawal. Test responses, downloads and caches for private faults, commands, authority, audit data, raw identifiers, credentials and simulation truth. The demo publishes synthetic reports delivered through its own links only. Keep chart and firmware approval separate.

The [current credit key](../../projects/shore/backend/migrations/001.sql) uses vessel, product and collection. For SC-003–005, propose a fleet-level campaign, product and scheduled-window key, with an explicit rule for planned replicates. Retain original per-vessel observations, missing reasons, references and quality.

## Sharing the backend

The [current handler](../../projects/shore/backend/src/main.rs) combines Axum requests, SQLite transactions, station time and application decisions. The [edge journal](../../projects/shore/gateway/src/journal.rs) also uses native storage. The browser currently runs sailing physics against a separate native service. I propose the following split.

| Package responsibility | Shared code and platform boundary |
|---|---|
| Shared Rust station library | Extract operations from [auth](../../projects/shore/backend/src/auth.rs), [data](../../projects/shore/backend/src/data.rs), [delivery](../../projects/shore/backend/src/delivery.rs) and [tracks](../../projects/shore/backend/src/tracks.rs). One application handles permissions, typed validation, identity, deduplication, goals, receipts, audit, credit and publication. Commit before acknowledging progress. |
| Native service | Axum verifies external tokens and sessions. The native host controls operational keys, files, time and device I/O. Client storage confers no authority. |
| Browser station worker | Mint only session-local synthetic actors. Supply a deterministic clock, local storage, ephemeral keys and simulated transport. JavaScript renders results and forwards actions. |
| Vessel and link simulation | Reuse edge sequencing, signatures, acknowledgment and transfer logic. Route each virtual vessel through its own journal and the link scheduler. A receipt cannot bypass the sailing model’s chart, authority or reserve checks. |

**One proposed Loiter exchange.** Keep [event identity](../../projects/shore/API.md#generic-measurements) `(vessel_id, source_id, epoch, seq)` and acquisition UTC. Extend the [task contract](../../projects/shore/API.md#commands-and-packages) only for vessels that declare goal support.

```text
UI → HTTP or worker   SubmitLoiter(requestId, fleetId, goalId, goalRev,
                                    pointOrSiteRevision, planRev, endRule, targets[])
target                vesselId, configId, bootEpoch, grantRef, chartDigest, footprint
host → shared Rust    execute(verifiedPrincipal, request, store, clock, signer)
Rust → UI             per vessel {taskId?, decision, reason, expiresUtc?}
vessel → station      taskId, bootEpoch, activeGoalRev, chartInUse, levelBasis, phase
```

The library resolves identity, roles, membership, capabilities and grants from the verified principal and station records. It checks each revision, persists the decision and returns the same task for identical retries. JavaScript cannot decide authorization, eligibility, credit or transitions. The onboard controller still admits or refuses guidance.

Keep vessel identity separate from [configuration identity](../../projects/vessel/assembly/candidates/reference/cad/Checks.json). Link each commissioning record to the fitted kit and firmware. In simulation bind the same identity to the CAD, loaded mass and solver inputs. Require the active chart digest from the planner itself. A downloaded chart can differ from the one the running solver reads.

**First experiment.** Try the same handlers, migrations and schema with worker SQLite. Compare against a small transactional store interface with native SQLite and session-scoped IndexedDB. Measure adapter code, build size, start time, storage growth and recovery after interruption. Prefer the least reimplementation that passes atomicity and parity checks. Browser SQL and Rust dependency portability are unproven.

## Common acceptance scenarios

Replay each fixture with three and twelve boats through hosted, local and browser adapters. Record event script, virtual clock, build and model digests, revisions and faults. Compare ordered decisions, denials, receipts, audit and public records by vessel and stream. Bypass the UI and repeat the same denied operation against both Rust targets.

1. **Shared change.** Move a site used in two missions. Interrupt a chart update, then complete it. Verify the active planner rejects a route across the new exclusion before readmission.
2. **Split outcome.** Apply A’s goal, close B’s return corridor and lose C’s receipt. Retry C after restart. Count one effect. Request retrieval where no reviewed maneuver remains.
3. **Outage.** Lose Cat-M, then LoRa. Reboot mid-batch. Restore LoRa, then Cat-M. Check priority, original timestamps, command expiry, package exclusions, activation and rollback.
4. **Observer separation.** Withdraw a sample, suspend the tab, interrupt storage and restart. Inspect public responses for stale or private data. Verify a reset cannot revive withdrawn records.

Use [stationTrial and AllowTransfer](../../models/science/updates.sysml) for the 30 s reporting cadence on a working link, separate 30 s command lifetime and transfer limits. Age uses acquisition UTC. Check just below, at and above 120 s and 600 s. The longer interval requires explicit low energy with neither emergency nor powered recovery. Age alone cannot grant control. Preserve SC-002 launch and retrieval responsibility, SC-006 protected reserve, SC-010/011 reporting and firmware recovery, and SC-021–027 chart, clearance and return checks.

## Decisions still needed

- **Eligibility.** Confirm the public fields and automatic credit criteria. Decide which uncertain science records need reference review before eligibility. Automatic release on eligibility remains the owner’s direction.
- **Loiter.** Agree on acceptable sailing room, group separation, dwell, duration, completion, interruption and loss-of-link behavior. Test a blocked approach, departure from the footprint and loss of return margin during loiter.
- **Concurrency.** Select how control transfers between operators, sites and devices after lost contact. A proposed safe starting point is one current motion authority per vessel, with no automatic takeover by a second station.
- **Limits.** Set the supported browser and device classes, fleet performance limits, retention period and operator workload targets using measured 3- and 12-boat trials. Storage durability and physical delivery require separate evidence.
