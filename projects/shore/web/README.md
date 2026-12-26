# Fleet station

[Open Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/) to start in **River Watch**. The fleet rail, chart, inspector and timeline are shared with Operations and Simulation. No account is needed for a public session.

## Watch a recording or published observations

The public recording shows two minutes of simulated sailing in Dry calm conditions. Use **Play**, drag the timeline or move the focused playhead with the arrow keys. **End** shows all recorded samples. Select **SC-02** in the fleet rail and choose **Follow** to center each reported fix. **Terrain** loads local elevation and aerial imagery. **Tilt** switches to a top-down view. Pan or zoom to leave follow mode.

Select the measurement and UTC dates in the inspector. CSV and JSON contain the selected boat’s matching records up to the playhead. CSV flattens the selected measurement, and JSON retains the published sample including its other measured quantities. The W1G wind estimates are test data without science credit.

On a [hosted station](http://127.0.0.1:8170/), Watch opens at the latest published report. Only public positions and approved observations are requested. An administrator can withdraw a record. An empty or interrupted feed has no substitute data. [Operations](http://127.0.0.1:8170/ops/) requires station credentials. On an [isolated demo station](../README.md), [Simulation](http://127.0.0.1:8170/sim/?boats=6) opens the same desk with a simulated fleet. Normal stations have no simulation route.

## Open a browser exercise

Choose **Simulator** in the public recording or open the [three-boat fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3). A private-to-the-tab Rust station runs simulated boats with no route to physical devices. The [sealed blank](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3&profile=platform) has a separate journal, hull fit and power budget. A blank vessel cannot acquire lab samples. The choice is fixed at startup.

Choose **Watch** to close the exercise and reopen the public recording. Returning discards unconfirmed intents. Saved exercise records remain in the browser journal for the session. The public recording never reads that journal. The lab-equipped Pages exercise also offers **Experiments** in the Simulation dock. Its studies run independently and cannot command the selected boat.

## First run

1. Open the browser-only fleet or sign in to the isolated demo station and select **Simulation**. Leave **Dry calm** selected and keep that tab visible. Wait for **Awaiting** in the fleet list to change to a recent report. A hosted **Operations** tab can also watch the same reports without running another simulator.
2. Select **SC-01** and choose **Loiter** in Operations. A fresh eligible report lets you review a command immediately. Place the center near the reported position in clear water. The defaults are a 45 m radius and 120 s continuous dwell. For a short exercise choose 5 s. For a group, position each boat's own disk. Review the recipients and locations, then confirm.
3. Read the receipt, then the reported phase. Place the center beyond the selected radius to see **transit** before **loiter**. At the end of the requested dwell, the boat keeps loitering in **Free sailing**. Use **Hold**, **Go to**, or another order to change its activity. Chart coverage, sensor quality and protected return energy can still block a command.

The fleet opens in **Free sailing**. Choose **Timed recording** under **Simulation → Conditions → Session** to stop advancing the simulated vessel at a recording cutoff. That setting does not send the vessel a command. To request a mission deadline, enter it in the **Go to** or **Loiter** draft in Operations. A loiter order with a deadline budgets for transit, dwell and return.

The browser package keeps a local station journal. A reload starts fresh simulator boots and revokes earlier motion. The packaged clock is a scenario clock. The hosted feed, fixed recording and local exercise records are independent. Opening hosted Operations alone starts no devices. To start the local exercise, an administrator can open Simulation. An operator can run assigned simulated devices.

The station reviews received status and checks the selected boats again on confirmation. A changed review needs a fresh confirmation. The controller still checks each movement locally. The inspector, fleet review and receipt history show the relevant reason. **BD02 9** means there is too little time for the passage, any requested dwell and the return. **BD02 14** means inputs went stale without an approved drift leg. A held sensor timestamp continues to age through fresh radio contact. A reported finish and the simulator's physical score are separate.

On a phone, tap the panels icon at the upper right, choose **Fleet** and scroll to any vessel. Selecting it opens its received instruments under the chart. Tap **Simulation** to return to that vessel's trial controls. The [twelve-boat example](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=12) starts six pairs of trials at nearby positions, so a numbered chart marker can represent two vessels.

## Use the chart

The first start uses the exercise’s screened passage. Reloading its journal, restarting the controller or changing conditions starts a new boot in Hold. Sensors, drift and chart monitoring continue. Once the new report arrives, review a fresh order to sail. A controller restart cannot clear a latched fault or Abort.

1. In **Fleet**, select a boat to center its latest reported fix. A number beside a symbol groups nearby fixes. Activate the number to zoom and pick a vessel. Select **Fit fleet** to see all positions again. Drag the vertical separators, use **Configure docked panels** or select **Planning** for object editing.
2. Choose **Site**, **Zone**, **Hazard** or **Transect**. Mark points on the chart and drag vertices to adjust them. Save a named revision and add it to a mission. Saving sends nothing. A mission pins its component revisions. Sites and individual transect points can supply destinations. Zones and hazards are planning annotations and leave the approved onboard chart unchanged.
3. Select **Loiter** or right-click an empty chart location. Set radius and continuous dwell, then review the focused vessel. **Assign fleet** lets you include other boats. Drop one distinct destination per boat and review each eligible recipient. Overlapping disks and reused destinations can be rejected by the station. The vessel still has to admit its outbound and protected return route. Leaving the disk resets dwell. An explicit mission deadline in the loiter order calls for return after dwell.
4. To interrupt a passage, select the vessel and choose **Hold SC-01** in the top bar. Verify the vessel in the review and confirm **Hold SC-01**. The name follows the focus and the action discards unfinished drafts and group selections. **Dismiss review** leaves the current passage alone. **Review latched Abort** opens a separate confirmation that blocks subsequent motion.
5. **Queued** means delivery is unconfirmed. Hold supersedes earlier pending movement. During an outage the vessel can continue its current passage until a stop reaches it. Check the matching command receipt and the vessel's reported mode. Expiry without a receipt leaves the outcome unknown. After Hold the vessel can drift and needs a fresh order to sail again.
6. **Go to** selects an objective. The **···** menu offers true heading, manual helm, return, survey, hold and abort. In a simulation Survey requests a fresh route to the installed destination. Review is tied to focus, authority and time. A receipt does not establish arrival. Inspect the vessel receipt or activity tooltip for a rejection reason.
7. Drag the bottom playhead to reconstruct only reports delivered by that time. **Go live** returns to current data. Switching vessels or entering replay discards unconfirmed actions. Previously issued tasks retain their original destination and recipients. Replay never stops a running simulator.
6. **Layers** controls course, heading, target, wind, projection and assumed tack cues. **Sailing** toggles the readout. Wind VMG is positive upwind. Closing speed is positive toward the active mark. A missing course, wind observation or valid leg leaves a gap. Forecast and local vectors have independent clocks. Hosted forecast requests require explicit action. The packaged browser demo uses its local archive. The chart uses NOAA ENC and USGS 3DEP derivatives for display only.

## Arrange the workspace

On a desktop wider than 1,100 pixels, open **Configure docked panels** at the top right. **Fleet side** swaps the vessel list and inspector around the chart. **Simulation side** docks simulator truth independently at either outer edge in a demo. Drag any vertical separator or focus it and use the arrow keys to adjust that width. The chart retains an open center. **Inspector first** puts the vessel pose, sailing readings or receipts first. Scroll for the other groups.

The browser remembers side choices, widths, vessel focus and inspector priority for the current station profile and account. Use the same menu to toggle Fleet, Inspector and Timeline. Opening Simulation restores its split view. Compact screens use drawers and stacked panels and preserve desktop choices. **Reset layout** returns to default Operations. Rearranging panels clears pending command studies. It cannot redirect an accepted task.

## Read the vessel instrument

Drag the model to orbit, scroll to zoom, or inspect the underside. The model and signed 30-second heave trace use [private status reports](../API.md) for the selected vessel and configuration. T+ is elapsed time at capture. Heave is positive up at the center of gravity. Wing and rudder are estimated feedback angles. Unknown light state displays **?**. A stale or unsupported pose is hidden. A fault marker locates the associated assembly and cannot establish the root cause. **Nearest report** compares two fresh, possibly asynchronous position reports. It provides no collision assessment.

## Run the simulator

Choose three to twelve boats with `?boats=3` through `?boats=12`. Keep the window visible while running. The browser protects the simulator against another driver in the same profile. The purple dock displays simulator truth, including achieved time rate, clock lag and separation between simulated positions. Only delivered messages feed Operations. The real system is unbuilt and these results are software evidence.

Choose **Simulation → Conditions → W1G**, then **Restart with conditions** on the selected boat. **Compensated** keeps the original sailing study and checks acoustic paths after motion and airflow correction. **Behavioral** generates a modeled command 7 serial reply. **Firmware** feeds synthetic paired ADC shots to the Rust W1G estimator. Both serial modes check raw paths first and can reject readings the compensated study accepts. The active label changes only on restart. Other boats keep their own settings. In a separate sensitivity run with that earlier check, none of 120 Light trials across six sites met the 3 m return criterion. The 60 lab-equipped and 60 sealed trials used matched development conditions. Neither the visual track nor a return command confirms recovery. A retrieval alert means the boat needs assistance.

- **Dry calm** starts the simulation with light wind and no imposed rain. The two active periods are intrinsic peaks in seconds for local wind sea and incoming swell. The boat can meet crests at a different interval as it moves. Spray and quality checks remain active. Compare **Light** with **Light dry** to isolate rain, or **Installed** (Gorge breeze) with **Gorge blow**, **Gorge** and **Swell**. These are simulated conditions.
- Under **Conditions**, choose a **Start** and preview a weather case. Changing site refreshes the local spectrum and keeps deliberate slider edits. A named case clears weather edits and turns **Passing wake** off. The trial duration stays as selected. **Restart with conditions** applies the preview. The upper **Restart** reuses active inputs and discards the preview. A station clock and command expiries continue during **Pause**. A motion hold can still allow physical drift.
- **Run Swell trim trial** uses an isolated, chart-screened 80 m eastbound departure with the active start, seed and W1G backend. It uses the site's fetch-based Swell preset, independent of slider edits. Compare shaft angle, wind age, projected apparent wind and head elevation. During **Coasting** the estimate is diagnostic and both drives are off. Only a fresh W1G solution can restore wind eligibility. The trial stops at retrieval, finish or recording limit (up to 60 s). The fleet continues independently.
- For a separate virtual benchmark, select **Marginal**, **Classic** or **Extreme** under **Hatchery · Virtual stress only**. The single-train reference runs at the active chart location. Its isolated solver has no mission release and sends no telemetry to the station. If the hull simulation ends, **Waves only** shows the same wave field from a fixed viewpoint for another 60 seconds. **Return to fleet simulator** restores the continuing fleet exercise. The separate **Experiments** dock offers the Hatchery chart itself in **Trial setup** on the lab-equipped public simulator.
- **Auto** prefers Cat-M and falls back to LoRa when available. Change link health, force an outage, and watch report ages, queue and acknowledgments. Choose **Sim lights** for a synthetic group indication. **Latch helm fault** inhibits the simulated steering device across restarts.
- **Fleet on LoRa** puts all boats on a common simulated gateway. **Restore fleet links** returns each boat to its previous link policy. The window and queue in Simulation are diagnostic. In Operations use each report age and the count received within 30 seconds. A long queue or repeated retries can delay an update beyond that interval.
- Open **Service** in the vessel inspector to see a current private report. A forecast is explicitly estimated and requires a recent complete record. “Through last report” means the endpoint was still unknown then. An uncommissioned simulation has no service forecast.
- Under **Science**, record a labeled simulation sample with units. Use an outage to observe the queue on that vessel, then watch delivery resume after reconnecting.

## Inspect science and packages

The account menu opens **Science**, **Fleet science** and **Transfer preflight**. Fleet science separates report totals, per-record credit, distinct products and sites. A record needs an explicit accepted task and a single pinned site revision for attribution. Unassigned reports cannot establish coverage at a site. In a browser-only session use **Grant credit** to make a valid simulation sample visible in the **Exercise projection** for the current session. On a hosted station credit requires administrator review.

Preflight evaluates a proposed link, size and required chart or level metadata. It stages nothing and cannot approve an update. The active chart and active level reported by guidance can differ from newly installed journal entries. A missing digest or observation time stays blank. Hosted **Transfers** retains separate approvals, package verification and activation with device feedback. The demo's **Update trials** menu prepares isolated drafts only. A simulated firmware activation needs a separately approved release, Dock and a signed **Hold** applied on the current boot. The demo never issues credentials for physical devices.

## Reproducible assets and verification

The [simulation dock](ops/simulator.js) starts the [fleet simulator](sim/host.js) for both hosted and browser-only demonstrations. The [archived single-boat script](https://github.com/davidingraham/sv-blue-dog/blob/81f5a41a80f8b73f58da5a4b923222f5a49355c9/projects/shore/web/sim/sim.js) is absent from both packages.

After building the site, verify a refused and an accepted loiter, delayed fault delivery, replay and phone controls on each simulated configuration with `node projects/shore/web/tests/pages.mjs build/site build/analysis/gcs-commands/browser commands`.

After deployment, set `BLUE_REVISION` to the published commit SHA and run `node projects/shore/web/tests/pages.mjs https://davidingraham.github.io/sv-blue-dog/ build/analysis/gcs-commands/live passage`. This follows both simulator links from the blog in fresh sessions. It saves screenshots and checks three successive reports from SC-01 for Loiter, Hold with the previous guidance cleared, and an active Go to leg at a new destination.

After preparing the model, installing the pinned simulator dependencies and building the private solar research fixture, run from the repository root.

```sh
npm ci --prefix projects/shore/web
uv run --locked python projects/shore/web/geography.py build/analysis/shore/geography
uv run --locked python projects/shore/web/cartridge.py build/analysis/shore/research/solar.html build/analysis/shore/browser/cartridge.json --overlay build/analysis/shore/maps/<digest>.json
```

Public River Watch uses same-origin CesiumJS, local 3DEP elevations, NAIP imagery and the [approved artwork](../../../README.md#web-artwork). The Cesium build includes a legacy global-object probe. The packer replaces just that single pinned probe with `globalThis` and preserves upstream notices, avoiding dynamic evaluation. Keep the `river.js` renderer next to the cartridge. These assets contain no administrator password or device credential. A normal station excludes the entire simulator route.

Run the disposable service checks with an absolute Linux path to the built station binary. On Windows the helper uses Ubuntu 24.04 under WSL and accepts `BLUE_BROWSER=msedge`. The [map preparation instructions](../gateway/README.md) supply the digest of the independently pinned synthetic revision.

```sh
BLUE_BROWSER=chrome node projects/shore/web/tests/station.mjs build/analysis/shore/research/solar.html build/analysis/shore/check /absolute/path/to/blue-shore build/analysis/shore/maps/<digest>.json
```

The browser script provisions separate temporary stations and verifies map controls, fallback, rejection and recovery, synthetic mission changes, unfamiliar science units, moderation, task permissions and exclusion of demo routes on a normal station. It waits out the real 120-second stale interval. The optional final argument `--link-only` performs a short automatic handoff check. Use `--pose-only` for handoff, lighting and a check of the displayed heading against the matching private report. The standalone solver tests compare outgoing fields to the exact captured estimator frame. Use `--helm-only` for the integrated helm and real-time stale checks. Use `--radio-only` for LoRa queue recovery alongside science and command delivery. Use `--archive-only` to isolate data collection, access, transfers and rollback.

To check a browser-only package under a temporary HTTP origin, supply the packaged application URL. This test disables browser networking after the initial payloads arrive, then exercises real in-session communications, review, a group loiter and return, playback and measurement publication.

```sh
BLUE_BROWSER=chrome node projects/shore/web/tests/fleet.mjs 'http://127.0.0.1:8173/fleet-qa/?boats=3' build/analysis/shore/fleet/static - - static
```
