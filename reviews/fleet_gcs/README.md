# One chart for the Blue Dog fleet

[Implemented station and coverage](implementation.md) · [Explore the original concept](concept/index.html) · [Proposed needs and tests](requirements.md) · [Model, CAD, simulator and station audit](continuity.md)

**Original design proposal · 19 December 2026.** For the working system, use the [fleet station](../../projects/shore/README.md) and its [shared Rust interface](../../projects/shore/API.md#fleet-operations). The design baseline below describes the earlier interaction study. Open `concept/index.html` locally, pick one of six illustrative vessels, draw a site in **Planning**, then switch to **Simulation**. Those sample values demonstrate interaction only.

## Owner decisions

- One operator supervises **3–12 vessels**, with one in focus. Keep fleet status and chart context while inspecting that vessel.
- Make it fastest to draw, save and reuse **zones, hazards and collection sites** across missions.
- Show sailing performance, including velocity made good (VMG), on demand. Compare the objective with actual course, and inspect local wind and a separate external forecast on the chart.
- Give a boat or group a quick **Loiter here** goal. The boat sails to the destination and then stays in the permitted area.
- Let operators arrange panels. Keep explanations in contextual tips. Instruments carry identifiers, readings, units, actions and concise status labels.
- Dock simulation panels beside the still-visible ground control station (GCS). Support both hosted operation with real hardware and a public static demo with the same backend rules, browser storage and simulated devices.
- Share as much implementation as possible between native and browser backends. Keep one source for operational decisions.
- **Publish track telemetry and science automatically** to River Watch. No separate release action per sample or added publication delay.
- Show signed heave and the focused boat’s reported attitude and control surfaces in a 3D operational panel. Show known navigation-light state and highlight reported faults on the appropriate equipment.

## The workstation

Keep one Cesium chart open from the Lyle sandbar to the Hood River bridge. The header shows environment, fleet, focused vessel, current authority, alarms and UTC mode. Selecting a hull opens its instruments. A new alarm on another boat identifies that boat without switching control. **Focus is for inspection. Assignment names recipients. Authority determines who can act.**

| Panel | Working view |
|---|---|
| Fleet | One row per authorized vessel. Show mode, report age, last reported path, reserve, faults and command state. Locate an alarm without dismissing it. |
| Chart | Keep the other boats visible. Layer tracks, library geometry, approved coverage, reported plans and typed science by product, unit, depth, quality and time. Mark stale fixes and unknown coverage with symbols as well as color. |
| Inspector | Select a vessel for course, speed, energy, guidance and action review. Distinguish unfitted, unreported and failed equipment. Select geometry for vertices, source, revision and uses. |
| Timeline | One UTC cursor links reports, gaps, faults, receipts and plots. In replay, pan, inspect, measure, compare and export authorized history. Block commands, approvals and deployment. Returning live requires fresh context and review. |
| Simulation | Only in isolated trials, dock vessel truth, the 3D scene, environmental presets, link faults, clock controls and Monte Carlo batches with paired seeds. The GCS sees only delivered data. |

Start with Operations, Planning or Simulation layouts. Split, resize, dock and tab instruments. Save arrangements per user and environment. Keep authority and active alarms visible across layouts. Provide tips on hover, keyboard focus and touch. A warning or command target must be legible without a tooltip.

Open additional instruments beside the chart as needed. Pin **Plots** to compare vessels and channels with synchronized cursors, units, uncertainty, gaps and quality flags. **Faults** and **Comms** show latches, link age, queue progress and missing sequences. **Configuration** compares fitted component and firmware inventories with the proposed deployment. **Updates** separates signed staging, fresh activation, health and rollback. **Charts** shows proposed, approved, staged and in-use digests. **Access** manages roles, vessel assignments and device scopes. Keep each restricted operation behind its existing permission check.

## Try the sailing chart

1. Select **SC-01 → Layers → Sailing**. Compare the bow, five-minute course over ground (COG) and bearing to the active objective (BRG). Reopen **Layers** to switch **Focus / Fleet**, hide individual vectors, toggle **Sailing data** or change speed between **m/s** and **kn**. Select **SC-03** for the upwind layline example.
2. Check **Wind VMG** and **Closing** side by side. The first is ground velocity projected toward the true wind source, positive upwind. The second (VMC) projects it toward the objective, positive when the range shrinks. A boat can make progress toward a mark while losing ground to windward. Signed course error is BRG minus COG, positive clockwise. Estimated arrival assumes constant closure. It loses meaning when tacking.
3. Pick **Layers → Weather** for the full reach. **Fleet wind** uses scripted reports at vessel fixes. **W1G · local file** starts with six independent onboard estimates from [simulated SC-01 trials](continuity.md#reproducing-a-local-wind-observation). Both examples are simulated. To replace the W1G layer, open **Layers → + Local JSON** and choose the [two-site example](w1g-example.json) or a compatible snapshot up to 500 records and 512 KiB. It stays in the tab on its own clock.
4. **Forecast · 10 m** starts with an [archived response](concept/weather-archive.js). Reopen **Layers** and choose **Fetch forecast** for an optional external request. **Use archive** restores the offline example. Wind bearings name the source, while arrows point downwind. Mission replay hides the unrelated forecast and file snapshots.

**Why separate lines?** Current and leeway can carry the hull away from the direction its bow points. [Garmin](https://www8.garmin.com/manuals/webhelp/GUID-3E67C80C-0812-4EEC-BC60-699751B9CF6F/EN-US/GUID-4A0FF573-96C7-4F03-9452-67AA2C01140E.html) shows heading alongside time-based COG. [B&G](https://www.bandg.com/en-gb/blog/racepanel-series-with-mark-chisnell-part-5-sailsteer/) puts course, waypoint and wind angles in one reference frame. [Raymarine](https://docs.raymarine.com/81432/en-US/latest/Laylines-1699BA9C.html) distinguishes fixed-angle laylines from boat-specific performance tables and accounts for tide and leeway. The concept sketches possible upwind approaches at ±45° with no current, leeway or clearance checks. Qualify the boat’s performance and local flow before using laylines for route decisions.

### Forecast provenance and limits

[Open-Meteo](https://open-meteo.com/) supplies the [hourly 10 m forecast](https://open-meteo.com/en/docs) above model terrain. The request fixes NOAA HRRR CONUS (`gfs_hrrr`), whose [documented grid](https://open-meteo.com/en/docs/gfs-api) is about 3 km. Neither that spacing nor the height resolves wind at the W1G rig reference or shelter beside the bank. The [adapter](concept/weather.js) collapses duplicate grid cells and converts m/s and degrees true into flow arrows at returned centres. Data are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) under [Open-Meteo’s attribution terms](https://open-meteo.com/en/licence).

The archive is the **20 December 2026, 01:00 UTC** forecast, received at 01:32:42 UTC. Six fixed public sites returned five distinct centres. **Model flow** repeats the nearest vector within 1.5 km as optional streaks, without interpolation. The API supplies valid times, omitting the model issue time. The display holds an instantaneous value only until the next hourly timestamp. Fetched data use actual UTC, independent of simulated time. A stale response, clock mismatch or request failure clears the fetched arrows. Archive selection stays explicit. The provider lists future HRRR retirement. Validate any successor separately before switching.

No request runs automatically. The [free API](https://open-meteo.com/en/terms) is for non-commercial use within published limits. Fetch shares the browser’s network address and fixed locations, omitting vessel data, credentials and referrer. The adapter reuses valid data, waits at least one minute between attempts and cancels after ten seconds. The public static demo must still work entirely offline after asset load.

From the repository root run `node --test reviews/fleet_gcs/sailing.test.mjs reviews/fleet_gcs/weather.test.mjs` for offline checks. With Chrome and the repository’s replay dependencies, run `node reviews/fleet_gcs/weather-browser.mjs --file` to check the local chart. Omit `--file` to check a concept server on loopback port 8172. Add `--request` only for one real provider call.

## Inspect reported motion

Open the focused vessel’s 3D instrument. Drag to orbit, zoom and inspect the underside. Compare **SC-01** with lights indicated on, **SC-02** with lights off and **SC-04** with unknown feedback. **SC-03** has a diagnostic helm indication. **SC-05** starts stale and **SC-06** lacks a pose. A blank view or a break in the heave trace preserves missing information.

In **Simulation**, change SC-01’s link delay and inject a fault. Wait for its report on the operational side. Disconnect, change the simulated state again and replay the interval. The inspector must retain the last delivery and age it, without borrowing the live 3D scene. A light symbol indicates group state only. A leak highlight locates the detector, without locating the hull opening.

The [concept feed](concept/observation.js) repeats short [SC-01 simulator recordings](continuity.md#operational-pose) for the six-boat exercise. Estimated heave, roll, pitch and simulated angle feedback come from the onboard controller’s inputs. Heading follows each scripted fleet track. Lights, impairments and component indications are scripted. The separate station receives its own simulator’s reports. Actual light feedback and independent surface timestamps remain unavailable.

Run `node --test reviews/fleet_gcs/observation.test.mjs` for offline timing and sign checks. With the [prepared station cartridge](../../projects/shore/README.md), `node reviews/fleet_gcs/pose-reports.mjs` checks the recordings. Use `node reviews/fleet_gcs/concept-check.mjs` for the offline interaction exercise with the replay dependencies and Edge or a browser selected by `BLUE_BROWSER`.

## Draw once, use across missions

1. Pick a collection point, outline a zone or mark a hazard directly on the chart. Select a vertex to drag, undo or refine coordinates. Save a private draft or a shared object without opening a mission.
2. Keep a stable ID, geometry, coordinate reference, datum, source, owner, editor, write scope, validity and revision. Compare concurrent changes against their common parent before merging or saving a separate copy. Archive used objects without erasing history.
3. Add the same site to two missions. I recommend **pinning its revision** in both. When someone moves it, compare old and proposed locations on the chart. Upgrade each draft explicitly. Saving a hazard can start a chart review. It cannot change a dispatched plan, replace the onboard chart or send a command.
4. Review recipients by vessel, including configuration, actual chart digest, report age, protected return and authority. Show exclusions before confirmation. Bind the review to the session, role, fleet, target, grant, boot epoch and exact revisions. A changed binding invalidates the review. A shared plan produces independent decisions.
5. Track **draft → assigned → accepted → active** per boat. Acceptance by a delivery service cannot prove the onboard controller adopted the plan. Show active only after the vessel reports the matching revision. Distinguish rejection, expiry, unconfirmed delivery and arrival. Preserve task identity and reconcile lost receipts before retrying.

## Loiter here

Choose a chart point or saved site and invoke **Loiter here**. Preview the approach, allowed footprint and recovery path for each selected vessel. Suggest separate patches for a group only when sailing room and separation are feasible. Show exclusions and get explicit confirmation of the dispatch set. A tight lee shore can make a perfectly valid point unsuitable for loiter.

I propose a durable typed goal with an ID and revision, site revision or WGS84 point, permitted area, per-vessel assignment, start and end conditions, link-loss policy reference and completion action. Keep its lifetime separate from the short-lived instruction to accept it. A sailboat may need repeated passes or tacks. The objective is containment, without assuming it can park at the centre.

| Event in a three-boat exercise | Station evidence |
|---|---|
| A, B and C receive assignments. B loses a safe approach. C loses contact before a receipt. | A accepted, B rejected with reason, C unconfirmed. No group success indication. |
| A reports the active revision, sails in and acquires its assigned area. | Show **Transit → Acquiring → Loiter** with time, track and boundary. Passing through once cannot establish loiter. |
| Wind or reserve changes. C reconnects after the dispatch instruction expires. | Recheck approach, containment, traffic and return onboard through both phases. Show **Degraded**, **Interrupted** or recovery from reported evidence. Reconcile C by task ID. Never infer that expiry canceled a goal already applied. |
| The operator cancels or replaces A’s goal, or its end condition occurs. | Keep the last reported goal until the vessel confirms the change. Preserve the former revision and outcome. |

The current [point objective](../../projects/shore/API.md#commands-and-packages) ends a trip on arrival. The proposed goal keeps guidance running, records excursions and attempts reacquisition only while safe. Keep simulated drift under wind and current during a drive inhibit. Define area limits, dwell, duration, separation, missed-link behavior and end action with the owner and sailing trials.

## River Watch

Publish automatically when records qualify. I propose immediate publication of authenticated, validated vessel fixes and science observations on credit under preapproved product rules. Eligibility and credit timing are design assumptions. Keep anonymous visitors read-only. Omit private fields at the source and propagate corrections and withdrawals. The [decision and tests](requirements.md#river-watch-publication) describe the required changes to SC-030 and SC-032.

## One station in three settings

| Setting | Proposed execution boundary |
|---|---|
| Hosted | The native station owns identities, audit, persistence and signing. Enrolled devices exchange reports and tasks. Keep River Watch read-only at `/` and require login at `/ops/`. Omit simulation routes. |
| Local shore | Run the same service locally without a remote server. A LoRa gateway carries routine traffic and eligible small updates. Full packages wait for Cat-M or dock. |
| Public static demo | Serve all assets from the static origin. A worker runs the backend with isolated storage, simulated identities and disposable keys. Each session owns its fleet and synthetic River Watch. No remote API, production credentials, external tile servers or live device path. |

Keep the same UI, [events, tasks and receipts contract](../../projects/shore/API.md) and Rust application in all three builds. The [proposed package boundaries](requirements.md#sharing-the-backend) isolate platform differences and test whether the existing SQLite schema can run in a worker.

A deterministic scheduler runs one [sailing WebAssembly instance](../../projects/sailing/README.md) and independent journal per boat. Model bidirectional delivery, contention, retries and outages. During link loss the simulated boat moves while its last delivered fix ages. Only the simulation instruments may use undelivered state. Keep different visitors, devices and trials separate, with an explicit local reset.

## Delivery order

1. **Prove one complete workflow.** Run the [backend portability experiment](requirements.md#sharing-the-backend) first. Reuse [Cesium, the sailing model and the station](../../projects/shore/web/README.md). Draw a site, save it, dispatch a reviewed Loiter goal to one simulated vessel, verify active transit and containment, receive a sample and watch its eligible public result appear automatically.
2. Extend to three and twelve vessels. Add shared revisions, layout recovery, independent grants, partial outcomes and replay. Close the [known gaps](continuity.md) between accepted tasks, chart installation and the plan actually in use.
3. Run those same event scripts entirely in a static browser session. Compare decisions, records and withdrawals across all three settings. Test storage failure, suspension and simultaneous visitors.
4. Measure operator workload and qualify local gateway, cloud deployment, physical vessel integration and recovery separately before field use.
