# Blue Dog shore API v1

The same station runs on a dock, on a field computer with a LoRa gateway or behind a cloud HTTPS endpoint. SQLite and signing keys stay with the station. Public read-only pages use `/`. Operator and administrator controls use `/ops/`. A disposable installation may also enable `/sim/`.

All paths below start with `/api/v1`. JSON requests use `Content-Type: application/json` unless otherwise specified. Times are integer UTC seconds. Identifiers are case sensitive. Each list uses a monotonically increasing local cursor `after` (default 0), ascending order and a maximum `limit` of 500 (default 100). Responses use named arrays plus `next` for paginated endpoints. Continue from the last returned ID. Other endpoints return a JSON object. Errors use HTTP 400, 401, 403, 404, 409, 413 or 429 with an `error` message.

## Sessions and roles

- POST `/session` with `{username,password}` creates an HTTP-only, same-site session. GET `/session` returns the current `{username,role,vessels,csrf,expires_utc,demo,station_utc}` or 401. Supply the returned `X-CSRF-Token` on every other human mutation, including DELETE `/session`. Use same-origin credentials. Access to protected resources requires a current session on each request. Revocations and local password recovery invalidate those sessions.
- GET `/vessels` returns `{vessels:[{vessel_id,label}]}`. Operators see only assigned vessels. Admin POST `/vessels` creates `{vessel_id,label}`.
- Admin GET `/users` returns `{users:[{username,role,vessels,enabled}]}`. POST `/users` creates `{username,password,role,vessels}` with role `admin` or `operator`. Admin PUT `/users/{username}` updates `{role,vessels,enabled}`, invalidating existing sessions. Protect the final active administrator.
- Field admin POST `/devices` accepts `{vessel_id,source_id,scope}`, where `scope` is `telemetry` or `control`. Response `{id,token}` discloses a credential once. GET `/devices` returns `{devices:[{id,vessel_id,source_id,scope,enabled}]}`. DELETE `/devices/{id}` revokes it. Device paths below accept only `Authorization: Bearer <token>`. The isolated demo excludes provisioning and field device routes.
- Admin GET `/audit` returns `{entries:[{id,utc_s,actor,action,target}],next}`. No raw measurements, passwords, session identifiers or device credentials belong in audit fields.

## Fleet operations

The [station application](station/src/application.rs) runs natively behind `POST /fleet` and in the static site’s WebAssembly worker. Both accept one JSON operation per call. Native requests require a current human session and CSRF header. The server, clock and assignments come from authenticated station state. The browser exercise has only simulated devices, local storage and synthetic identities. Its checkpoints cannot populate the native service.

| Request | Result and scope |
|---|---|
| `{op:"snapshot",limit:90}` | Current `now,at,replay,vessels,objects,revisions,reviews`. Per assigned vessel return `id,label,status,history,sequence,tasks,blocked`. History contains up to 600 status events, oldest first. Tasks are the latest 128 command grants, newest first. The command sequence is independent of report sequence. A missing or ambiguous status is null. |
| `{op:"snapshot",at:1800000000}` | Replay requires both receipt and acquisition by that UTC second. Older data with no known arrival time are excluded. Entering replay invalidates pending reviews for the session. Return to a live snapshot and review anew before dispatch. |
| `{op:"save",object:{id,kind,name,base,points,refs,radius_m,scope,archived}}` | Return an immutable revision with `rev,actor,at`. Use base zero to create. Edits and archive require the latest revision. Optional scope defaults to the current vessel set and stays fixed. Visibility requires access to all vessels in scope. |
| `{op:"review",id,targets,command,args,refs,destinations}` | Review a fresh request ID and one to twelve distinct vessel IDs. Return the reviewed intent, expiry, per-vessel binding and `results` containing `vessel_id,state,detail,task_id`. A ready result remains subject to local admission. |
| `{op:"confirm",id}` | Recheck the reviewed request, session, assigned vessels, role, chart, configuration, clock, boot epoch, preceding command sequence, object revisions and destination conflicts. Each ready member gets an independent queued task. Retrying the same confirmation returns the original disposition. A changed request needs a new ID. |
| `{op:"events",vessel_id,kind:"science"}` | Read up to 500 assigned records with `id,credited,published` in ingestion order. |
| `{op:"summary"}` | Live, read-only [fleet science counts](#fleet-science-counts) for the current assignments. No additional parameters. |
| `{op:"credit",id,credited:true}` or `{op:"publication",id,published:false}` | Native administrator or local simulation owner only. The equivalent track review uses `op:"track"`. The browser can only review its own synthetic records. |
| `{op:"public"}` | Read `now,tracks,science,demo` through the common public projection. For native pagination, use the anonymous list endpoints below. |

All coordinates in object `points` are WGS84 pairs **[longitude, latitude]** in degrees. Supported kinds are `site` (one point), `zone` (three or more vertices), `hazard`, `transect` (two or more points) and `mission`. Missions reference saved `{id,rev}` pairs. Other objects cannot contain nested references. An edit never alters a retained mission. A changed or archived reference blocks a new dispatch until reviewed. Planning geometry has no authority to replace the onboard chart.

### Fleet science counts

The [shared summary](station/src/application/counts.rs) reads the delivered science journal through station UTC, including uncredited observations and observations withdrawn from public display. It has no replay, scheduling, release or credit authority. Each admitted `vessel_id,source_id,epoch,seq` counts once. A retry cannot add a row. A new sequence counts as a separate observation even if both reports have the same window. The counts cover the full assigned journal across all display pages.

* `total,attributed,unattributed,credited_records` separate raw observations, task-linked observations and existing per-record credits. `vessels` gives `vessel_id,total,attributed,credited_records` for every assigned vessel, including those reporting zero observations.
* `distinct_sites` counts unique linked site IDs across boats and revisions. `distinct_products` counts valid product IDs across all received observations. `without_window` counts absent or invalid window IDs. These records still count as observations. Missing window identity blocks credit.
* `sites` gives `id,rev,product_id,vessel_id,total,credited_records` by exact site revision. An unknown product appears as null. An observation needs an explicit payload `task_id,boot_epoch` matching an applied task, its vessel, configuration, source, clock and stream epoch, with acquisition at or after issue. Its reviewed references must resolve to one accessible site revision, directly or through a mission. A later edit or archive retains that link. Missing, conflicting or ambiguous references leave the observation unattributed. No nearest-site match is inferred.

Attribution identifies the task that produced the report. It establishes neither arrival nor independent scientific replication. Two boats reporting the same product window can earn separate per-vessel credits. Determining whether the campaign satisfied that scheduled window requires independent review against the approved schedule.

### Separate destinations and vessel decisions

The [command boundary](../../models/science/command-boundary.sysml) assigns separate decisions to the station and vessel. In a live snapshot each entry of `blocked` gives the first applicable station reason or null for that command class. Use `motion` for ordinary discretionary commands, `loiter` and `heading` for the capabilities of those names, `return` for a return request, `stop` for Hold and `abort` for Abort. Null only means the status check passed. Missing details cannot grant permission. Review also checks destinations, ownership and object revisions. Confirmation rechecks the current binding. The device can refuse after dispatch.

The [shared status checks](gateway/src/admission.rs) measure freshness from acquisition. The normal limit is 120 s. Only explicit low energy with both emergency and recovery false allows an age up to 600 s. Low energy inhibits discretionary legs. A return still needs local route and reserve checks. Stops retain identity, ownership, sequence and expiry checks even when navigation is unavailable.

In `blue.status.v1` the controller reports the end of its current sortie through `trial_ended`. Movement needs explicit false values for this flag, emergency and recovery, plus an explicit empty fault list. A simulated score, a solver pause or a successful receipt cannot establish physical arrival. Optional `solar_w` represents a reported power measurement. The simulation panel displays modeled power separately because the current estimator has no panel power measurement.

Compare status by acquisition UTC. Use sequence to break ties only within a single source, epoch and clock. Tied latest streams force `status:null` and block movement even when the display requests one row. History must never supply a substitute current report. A stop remains possible only if every tied report supplies a valid, identical vessel, configuration and controller boot. Read the station’s separate stop decision.

An assigned operator can interrupt a passage by reviewing and confirming `hold` or `abort` with empty arguments at any point in live operation. Neither waits for a route preview. A pending Abort takes priority over Hold. A confirmed stop withdraws earlier pending motion for that vessel and invalidates older movement studies. A `superseded` disposition records that station decision. It cannot retract an envelope already in transit. Other vessels keep their assignments.

Use the signed task ID to follow the stop. Until there is an application receipt, the vessel response is unknown. Expiry without a receipt requires a new request. Never renew a stop on reconnect. Check the controller's subsequent task ID, mode and fault report separately. Hold cancels current guidance. A fresh movement still needs a new review and all local checks. Abort retains its inhibit across restart. Neither command guarantees a stationary hull.

This example requests two loiter areas. Each recipient in a group needs an explicit destination. For one recipient, coordinates in `args` are also accepted.

```json
{
  "op": "review", "id": "leg-07", "targets": ["sc01", "sc02"],
  "command": "loiter", "args": {"radius_m": 45, "dwell_s": 30},
  "destinations": {
    "sc01": {"lat_deg": 45.703, "lon_deg": -121.499},
    "sc02": {"lat_deg": 45.703, "lon_deg": -121.496}
  },
  "refs": [{"id": "collection-plan", "rev": 2}]
}
```

Use `objective` for transit to a point. Use `loiter` for transit and continuous dwell, radius 20–250 m and integer dwell 5–3,600 s. The station rejects a missing destination, two coincident endpoints or intersecting requested disks. It also checks outstanding assignments before confirmation. A queued command remains unresolved until a rejection or a matching terminal or replacement report. Endpoint geometry omits the approach paths, turning envelope, drift and collision avoidance. The [onboard simulator](../simulation/src/river/loiter.rs) must still admit each leg. Departure, completion and ongoing safety remain vessel decisions.

Commands `hold`, `survey`, `return` and `abort` take empty `args`. Use `steer` with `rudder_rad` within ±0.52 or `heading` with true clockwise `heading_deg` in [0,360). Heading and loiter require explicit `heading_v1` and `loiter_v1` flags respectively. Stop commands continue to require ownership and matching identity. Other commands require current valid status, chart revision, healthy state and no fault indication. A review lasts 25 s and each queued instruction has an independent 25 s acceptance window. Neither time limit defines the lifetime of an accepted autonomous goal.

An objective or loiter may include `mission_deadline_utc` as a whole Unix UTC second. It must be in the future and the vessel must advertise `mission_deadline_v1`. The station carries it unchanged in the signed arguments. The device maps it to its monotonic clock for navigation. A loiter with a deadline budgets for transit, dwell and return. A simulator recording cutoff never populates this field.

An applied command receipt acknowledges the edge decision. Require a subsequent delivered `task_id` and `goal_state` before reporting guidance progress. During link loss the last received state continues to age. Use `course_deg,course_utc` for course over ground and `wind_from_deg,wind_utc` for estimated Earth-relative wind from the vessel, with conditional availability. Never substitute heading, truth state, a forecast or an old fix.

### Read-only transfer check

Use `{op:"preflight",vessel_id,config_id,kind,link,bytes}` with `kind` of `ota`, `map` or `level`. Supply a greater chart `revision` for a map. Supply the active chart `base_sha256` and `observed_utc` for a level. If supplied, `reach_id` and `datum` must agree with the report. Length means the entire binary or the entire signed level message. A tiny package is still a package. The screen uses the [edge limits](gateway/src/lib.rs) for both hosts. It returns `eligible`, `deferred` or `rejected` with a reason, `requires_approval:true`, `staged:false` and `motion_permitted:false`. It does not validate package contents, grant a release, attest a gauge, install anything or bypass the native approval paths below.

### Demo transport and persistence

The fleet simulator uses two demo-only operations. `radio` supplies the route, local events and any returned `ack`. The station budgets the traffic and may return a `frame` with a signed command string and a session challenge. Preserve the signed bytes exactly. The solver checks motion locally and supplies the signed string and correlated preview as `inbound` to `device`. Hold and Abort omit the preview. The Rust device journal verifies the assignment, signature, boot, time, local state and sequence. Its reply contains local status and a receipt frame for the next uplink. Only a matching delivered receipt updates the station. A retry retrieves the stored decision. With `uplink_lost` the device retains observations and the station can still send commands. An outage in both directions uses Offline. The field service rejects both operations.

The isolated native demo allows an administrator to provision `{op:"init",vessels:[{id,label}]}`. For compatibility with direct test fixtures, `{op:"step",vessel_id,link,events,...}` uses the transport fields below, with radio accounting and movement preview required. The field service rejects both operations, including from administrators. Enrolled devices use the credential-scoped native routes only. The static command actor is a visitor with operator scope over that browser exercise. Local credit and publication decisions affect only synthetic records in the same journal.

The [static host](web/station-worker.js) provides the station clock and commits an IndexedDB checkpoint before returning a mutation to the UI. The [WASM ABI](station/src/wasm.rs) accepts a UTF-8 JSON envelope `{now,request}` in the buffer from `alloc(n)`. Invoke `call()` for the result length and read from `result()` before the next call. A response contains `{ok:true,value}` or `{ok:false,error}`. Only that adapter supplies the isolated session ID, initial seed and private `export` action. Production login, physical device enrollment, chart pin files, image staging, activation and rollback remain native. A browser demonstration cannot issue a trusted field grant.

The [paired trace](backend/tests/fleet.py) checks these decisions through both hosts. It compares identical inputs and independent disposable stations. The native task ledger and browser queue use different storage and independent keys. A matching test result gives no timing or physical radio qualification.

## Generic measurements

POST `/device/events` with a telemetry credential submits `{events:[event,...]}`. Send one stream per batch, up to 100 events and 1 MiB. A compact example follows.

```json
{
  "vessel_id": "sc01", "source_id": "vc1", "config_id": "SC-01-PV2-960",
  "clock_id": "gnss", "epoch": 1, "seq": 1, "utc_s": 1782864000,
  "kind": "science", "schema": "blue.science.v1",
  "payload": {
    "product_id": "wind", "window_id": "2026-07-01-01",
    "sensor_id": "W1G", "calibration_id": "test-01", "commission_id": "dock-01",
    "datum": "WGS84", "lat_deg": 45.71, "lon_deg": -121.49,
    "sample_valid": true, "measurements": [
      {"name": "wind_speed","value": 6.4,"unit": "m/s","uncertainty": 0.5}
    ]
  }
}
```

Use a new namespaced versioned schema and an object payload for a new product. Preserve scientific values, units, uncertainty, collection depth, calibration and provenance there. Status uses kind `status`, schema `blue.status.v1` and may include `mode,lat_deg,lon_deg,datum,usable_wh,reserve_wh,faults,low_energy,emergency,recovery,path,speed_mps,chart_revision`. The immutable identity is `(vessel_id,source_id,epoch,seq)`. Sequence starts at 1. The commit response `{ack_seq,inserted,duplicates}` only acknowledges a contiguous prefix. Identical retry is safe, an identity conflict rejects the batch with 409. Sending a new epoch must never hide holes in an older epoch. A gateway can replay the same records to another authorized station using its credentials there.

- Operator GET `/events` accepts `vessel_id,source_id,kind,schema,after,limit`, returning `{events:[event plus id,published,credited],next}`. Add `format=ndjson` for export. A retained observation has no implicit credit.
- Admin PUT `/events/{id}/credit` accepts `{credited:true}` or `{credited:false}`. Review the reported commission, calibration and schedule before accepting credit. A valid science sample can earn one credit per vessel, product and approved window. A first credit automatically publishes the approved fields. Revoking credit withdraws publication. Restoring credit after a withdrawal leaves the record private until explicitly released. Shared campaign scheduling across vessels remains a separate check.
- Admin PUT `/events/{id}/publication` accepts `{published:true}` or `{published:false}`. Only credited valid science is eligible for publication.
- Anonymous GET `/public/science` accepts `vessel_id,schema,after,limit`, returning `{events:[{id,vessel_id,utc_s,kind,schema,payload}],next}`. The explicit public projection contains only published science and allowlisted numeric observations, units, product ID, datum, latitude, longitude, depth and validity. Other payload fields, equipment state and operational history remain private.

## Held observations and contact

A simulator that has paused or ended can still exchange link state, safety latches and command acknowledgements. While held, a fresh status can carry `payload.heartbeat_utc` in whole station seconds. The polling loop tries every 15 seconds and on priority changes, subject to link availability. The event keeps the earlier `utc_s` of the sensor capture. Never use the newer contact as position age, course, pose, science, operational readiness, forecast evidence or motion authority. A frozen estimate may therefore be stale while a contact indication is recent. A terminal `await_team` reports recovery. Repeated reports retain distinct immutable event sequence numbers so the device can advance its journal without claiming another position.

## Private service interval

An optional `payload.service` object in `blue.status.v1` carries an unqualified observation. The [same Rust validator](gateway/src/service.rs) applies on the edge and at station ingress. All time and count fields are unsigned safe integers. Absent and null mean unknown. The only required fields are `v:1`, `qualified:false` and `profile:"science"` or `profile:"platform"`.

| Optional fields | Interpretation |
|---|---|
| `commissioned_utc`, `observed_utc`, `elapsed_s` | UTC seconds at release and observation. An elapsed duration requires both times and must equal their difference. Observation cannot follow event acquisition. |
| `censored`, `due_utc`, `cause` | True means the endpoint was still unobserved. False records the actual limiting event. A forecast cannot precede the observation. Cause is energy, recovery, coverage, calibration, consumables, fouling, equipment, planned or unknown. |
| `scheduled`, `accepted`, `longest_miss` | Scheduled windows, accepted windows and maximum consecutive misses. A complete triple must describe a possible sequence. Raw sample counts cannot substitute for accepted windows. |
| `unscheduled`, `visit_s`, `remote_s`, `onsite_s` | Unplanned visit count, routine visit labour and cumulative remote and on-site effort in person-seconds. |
| `cost_minor`, `currency` | Cumulative cost in minor units and three uppercase currency letters. Display a unit cost only for recognized currencies with accepted observations. |

The blank configuration requires the platform profile, no forecast and no nonzero window counts. The private inspector limits estimates to connected, live, science reports with `censored:true` with both observation and acquisition at most 120 seconds old, a coherent elapsed time, known limiting cause and complete nonzero schedule. Replay and missing data cannot re-create a forecast. No service fields enter the public projection.

## Private vessel pose

An assigned operator can read `GET /events?vessel_id=sc01&kind=status`. The optional `payload.pose` object belongs to `blue.status.v1`. Legacy records without it remain valid. Treat absence as unavailable, including compact reports and gaps. Never copy a previous pose onto another observation, boot, vessel or configuration. No pose extension reaches either anonymous endpoint.

This example shows a signed downward heave estimate of 48 mm. The signs describe direction. Transport uses the existing device or isolated demo credentials.

```json
{
  "position_valid": true, "heading_deg": 18, "heel_deg": -3.2,
  "faults": [],
  "pose": {"v":1,"ms":10000,"nav":9950,"hms":9950,"h":-48,"p":42,"w":-230,"r":18,"l":null}
}
```

| Field | Reference and missing data |
|---|---|
| `v` | Integer 1. Only the defined pose fields are accepted in this version. |
| `ms`, `nav`, `hms` | Integer milliseconds in the originating controller trial or boot. Respectively frame, navigation solution and heave IMU capture. Neither capture may follow the frame. These are separate from station UTC. |
| `position_valid`, `heading_deg`, `heel_deg` | Parent status fields. With valid navigation, use true heading clockwise from north and roll positive starboard down. The frame may be at most 300 ms after navigation capture. Invalid navigation requires null pitch and heave. |
| `h` | Signed integer millimetres upward at the centre of gravity relative to its estimated local mean. Null means invalid or unavailable, including warmup. Only send when the estimator asserts validity. Initial acquisition takes at least 6 s and the sample must be within 150 ms **at the source frame**. Zero is a valid value. |
| `p`, `w`, `r` | Signed integer milliradians or individual nulls. Pitch positive bow up, wing and rudder positive counterclockwise from above. Payload limits are respectively ±1571, ±3150 and ±1000. These are representation checks, never steering authority. The simulator uses estimated pitch and modeled position feedback. Independent actuator capture times are unavailable. |
| `l` | Optional navigation-light feedback. True means observed on, false observed off. Null or absent means unknown. SC-01 has no installed light feedback. The isolated simulator defaults to unknown and can explicitly inject a labeled test state. Do not infer a light from mode, time or a command. |
| `faults` | Parent status indications. An explicitly empty array differs from an absent report. Preserve unlocated faults. A component indication does not diagnose the cause. |

Use `utc_s` for observation age. A held frame keeps its acquisition time even if link or fault status changes on a later heartbeat. Optional `payload.heartbeat_utc` records that contact time only. Group by vessel, source, configuration, clock, epoch and frame `ms` for display. Use sequence to order updates at one acquisition time within a stream. Preserve original event IDs for retries and reconciliation. Neither a redelivery nor a fresh heartbeat advances a frozen heave trace. Show missing and stale samples as gaps.

The [edge and station validator](gateway/src/pose.rs) checks the same payload both before durable queuing and on ingestion. A conflicting or malformed extension cannot gain acknowledgment. The size limit for LoRa is 1,024 serialized UTF-8 bytes per **entire event**. Compact optional diagnostics at acquisition and omit the pose as a unit if necessary. Preserve safety indications and the acquisition identity. Never truncate a stored observation to fit a different link. A full 1,024-byte event including fragment headers consumes 1,456 simulated bytes, leaving room for a 68-byte acknowledgment in the 1,536-byte window. Competing higher-priority messages can defer it.

## Control, reviewed packages and receipts

The device must observe `issued_utc <= now < expires_utc` for a manual grant to remain active. The expiry instant is exclusive. A delayed repeat of a recorded receipt is idempotent even after expiry. Neither a receipt nor a reconnect reauthorizes motion.

### Location and replay

The hosted GCS at `/` and `/index.html` reads only the anonymous public projections. It does not send session credentials. Public responses carry `Cache-Control: no-store`. The optional `X-Blue-Terrain: 1` header indicates that the service has mounted both local imagery and Cesium. A missing header or `0` leaves the planar chart available. This display setting grants no vessel access, chart approval or route authority. An empty or interrupted hosted feed never substitutes the static demonstration.

GET `/public/tracks` accepts `vessel_id,after,limit` and returns `{tracks,next,demo,station_utc}`. Each item includes only `id,vessel_id,utc_s,lat_deg,lon_deg,heading_deg,speed_mps`. Heading is clockwise from true north. Missing heading and speed remain null. Each new `blue.status.v1` position with explicit `position_valid:true` and valid WGS84 coordinates automatically publishes these fields. A contact heartbeat attached to a held fix cannot create a new track point. Equipment state, private pose, diagnostics and commands remain private. A late observation belongs at acquisition UTC. Ingestion cursors order the receiving journal. Existing private records stay private on migration.

Admin PUT `/events/{id}/track` with `{published:true}` or `{published:false}` publishes or withdraws a valid status position independently from science credit. Internal event views include `track_published`. Reviewers can explicitly release historical records. Repeated delivery leaves the last disposition intact.

Anonymous GET `/public/changes?after=0` returns `{next,changes,demo}`. Each change contains `revision,utc_s,id,kind,record`. Apply by revision and event ID. A null record removes the event from local layers and exports. A later withdrawal suppresses that position or measurement even in earlier change pages. Obtain a full baseline from the list routes after migration. Corrections use a new observation identity and a separate withdrawal of the original.

### Commands and packages

GET `/tasks` returns `{tasks:[{id,kind,vessel_id,issued_utc,expires_utc,state,detail,sha256,metadata,command}],next}`. Optional filters include `vessel_id` and `kind`. Commands are queued deliveries until an authorized receipt arrives.

1. Operator POST `/artifacts?kind=map` or `?kind=ota` with `application/octet-stream`, up to 16 MiB, returns `{sha256,bytes,kind,metadata}`. A map is a prepared BD02 binary. Confirm the returned metadata against the independently reviewed pin and add the target config_id to the draft. Upload validation never establishes chart authority or permits activation.
2. POST `/tasks` with `{kind,vessel_id,expires_utc,sha256,metadata}`. Use an empty digest for stops and level updates. Direct commands are restricted to a bound Hold or Abort. Submit movement requests through `/fleet` review and confirmation. Map and OTA drafts require a matching artifact. POST returns the draft or signed stop. An administrator reviews the digest and POSTs `/tasks/{id}/approve` with `{}` to sign and release a non-command draft.
3. GET `/device/tasks?after=0` with the control credential returns `{tasks:[{id,kind,vessel_id,issued_utc,expires_utc,sha256,metadata,signature}],next}` for that vessel only. The delivery queue excludes drafts, closed and expired tasks. Poll from zero for outstanding work. Serve live commands before bulk transfers. The device independently enforces freshness, signature, replay, hardware match, trip latches and local authority.
4. GET `/device/tasks/{id}/content?offset=0&limit=16384` fetches 16,384-byte aligned binary chunks for a reviewed map or image. Set `X-Transport` to `LTE` or `Dock` for downloads. Full packages are excluded from LoRa delivery.
5. POST `/device/tasks/{id}/receipt` with `{state,detail,next_byte}`. Use next_byte 0 for commands. States include `received`, `staged`, `applied`, `rejected` and `rollback`. OTA staging does not mean activation. A separate fresh signed activation is required.

Task metadata is covered by the signature. The service uses separate release, activation and command signing keys. All tasks require `config_id`. Additional fields by kind follow.

| Kind | Additional metadata and delivery |
|---|---|
| command | `authority_epoch,seq,command,args` plus `status_binding_sha256` for movement. Commands are `abort`, `mode`, `steer`, `objective`, `heading` or `loiter`. Grant lifetime up to 30 seconds. All movement requires fleet review and confirmation. |
| map | `revision,reach_id,datum,valid_from,valid_to,source_sha256,crc32,bytes`. Prepared BD02 chart, dock or LTE only. |
| level | `base_sha256,reach_id,datum,station,agency,utc_s,level_mm,conversion_mm,uncertainty_mm`. USGS or USACE. Signed delta on the active map, bounded to 1,024 bytes including signature. |
| ota | `serial,hardware,baseline_sha256,version,model,release,campaign,dependency_sha256,recovery_sha256,bytes,slot`. Full binary, dock or LTE only. |
| activate | `authority_epoch,seq,serial,campaign,target_id`. Digest must match the staged OTA. Only admins can create and approve. |

The [edge binding](gateway/src/lib.rs) covers `config_id,authority_epoch,clock_id,epoch,source_id,chart_revision,chart_sha256,level_digest,last_seq`. Here `epoch` identifies the report stream, `authority_epoch` is the device boot and `last_seq` precedes the new command sequence. Optional digests remain null when absent. The station signs the lowercase SHA-256 digest of this compact UTF-8 JSON object with recursively sorted keys. The recipient compares its local observation against that binding and checks acquisition age separately. A fresh fix in the same stream can replace an earlier one. A change of boot, chart or source requires a new review. Deploy compatible station and device software together. Re-review pending movement from older versions.

## Browser exercise

A separate local station started with `--demo` serves `/sim/`. Simulation exchanges require a current assigned session and CSRF token. Direct event and receipt injection through `/sim/events` and `/sim/receipt/{id}` is unavailable. The virtual device produces its own receipts. A demo database may only be used in demo mode. Simulation cannot use production records or device credentials.

POST `/sim/step` advances the independent [edge journal](gateway/README.md) for one assigned vessel. Include `vessel_id,config_id,link` with an effective link of Offline, LoRa, LTE or Dock. Supply observations as `events`. The Rust device owns the boot epoch and local readiness. A fresh virtual boat starts with nominal equipment and still needs current observations. Requests cannot set an authority grant. `helm_fault` latches a local inhibition. `healthy` reports the outcome of a firmware trial and `restart` simulates a reboot. The response carries `station_utc,status,link,receipts,deferred,ack_seq,inserted,duplicates,radio,preview`. Status here represents onboard simulation state. The operator station reads delivered events and receipts separately. Physical motion is always disabled.

The optional `epoch` must agree with the current local boot. An assigned demo operator may reset the simulated sailing conditions with `condition_reset:true`. A pending activation or firmware trial prevents that reset. Admin scope is required to report trial health or restart the firmware. Changing conditions cannot supply either operation. An abort or steering fault persists across a restart.

* The automatic demo passes `automatic:{cat_m,gateway,recovering,disrupted}` with independent boolean observations. The server checks the supplied path. Healthy Cat-M takes priority. A failure selects LoRa immediately if a gateway is available. Restoration requires healthy observations at least three seconds apart. Outages of both paths and messages interrupted by a handoff use Offline. Forced test paths omit `automatic`. The fleet demo applies delay and loss separately to uplink and downlink. Real modem and gateway discovery, RF propagation and packet errors need field tests.
* The real-time simulation sets `radio:true`. The server limits combined traffic per vessel and path to 1,536 wire bytes per five seconds on LoRa, 40,000 per second on Cat-M and 262,144 per second on Dock. Returned `radio` includes the remaining and sent bytes, total, modeled airtime, window length and retry UTC. A manual unmetered test omits this field. LoRa accepts routine observations, commands, receipts and small signed levels. It cannot complete a firmware or chart package.
* The simulator also sets `shared_gateway:true` on LoRa. In this challenge all demo vessels contend for one additional 1,536-byte window every five seconds. The station measures actual encoded event length with framing and reverse acknowledgments, gives command and urgent traffic priority, and admits one telemetry event per turn. The additional `radio.gateway` reports `budget_bytes,window_s,used_bytes,remaining_bytes,retry_utc,total_bytes`. It describes simulator traffic only. There is no extra field authority or guaranteed service interval.
* In the legacy step fixture each movement request first returns `preview:{id,metadata,expires_utc,challenge}` to the local simulation. A subsequent step supplies `preview:{id,challenge,ready,reason}` after onboard guidance checks. Echo the challenge from the same task, session and boot. A positive result cannot bypass the edge permit, signature, epoch, sequence or expiry. Abort and Hold skip the route preview. Pending means no terminal receipt has arrived. A simulated device acknowledgement cannot authorize a physical vessel.
* The hosted maintenance exercise requires Dock and an explicit applied Hold on this boot. A default idle indication, safety trip or expired manual command cannot supply the maintenance state. The staged image, separate activation signature, local power, compatibility and recovery checks still apply. A browser-only session cannot activate firmware.
* Each connected tick prioritizes command work, a limited edge batch and then remaining transfer capacity. The journal advances its durable acknowledgement only after the station transaction commits. A prepared test station can set an initial offset using `init --demo --demo-utc 1800000000`. Station time advances with elapsed UTC and governs chart eligibility and task expiry.

The public response includes a `demo` flag for labeling local synthetic data. Public events omit vessel control status, sequence, source, credentials, nested private fields and calibration details. The admin credit decision requires a geolocated WGS84 science record with the example's identity, commission, calibration and product/window fields plus named numeric observations with units and nonnegative uncertainty. Human review still has to confirm the submitted window and calibration against actual deployment records. Devices cannot approve observations. An unknown product can always be retained without claiming credit.

Event list pages stop at 8 MiB of stored rows. Continue from the returned `next` even when the page is shorter than requested. NDJSON includes the same cursor in `X-Next-Cursor`. A task view includes `next_byte`. Poll device work from zero each cycle for unacknowledged and priority work. For LoRa include `X-Transport: LoRa` so the service filters manifests. The independent edge also enforces this restriction. Check the `X-Chunk-Sha256` response on every range before final signature and digest verification. Treat recorded receipts as authenticated reports from enrolled devices, never as independent proof that a physical actuator moved.
