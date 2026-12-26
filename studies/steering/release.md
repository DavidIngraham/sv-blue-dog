# First trial software and public examples

**20 December 2026 · Local review.** The last published baseline at the start of the review was `ac666af`. The candidate starts from `66bf423`. Software demonstrations grant no equipment qualification, field authority or science credit. The [review plan](README.md) defines the trials and service targets. See the [web baseline](web-baseline.md) for the starting conditions. The [deployed manifest](https://davidingraham.github.io/sv-blue-dog/build.json) gives the revision actually served after publication.

## One application, two modes

| Entry | Inputs and boundaries |
|---|---|
| [River Watch](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch) | Read-only replay of three newly simulated tracks with scenario time and wind estimates. No login, session, operator views, device broker or network telemetry. The public file is an allowlisted projection from a disposable Rust station. |
| [Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3) | Three boats by default. Choose 3–12 with `boats`. Independent compiled sailing models run alongside a private-to-the-tab Rust station. The operator sees delivered messages. The adjacent simulation panel shows the underlying plant. No hosted account or route to a physical vessel. |

The [sealed-blank option](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3&profile=platform) starts a different journal from the same Fleet application. It uses the CAD-derived blank geometry and rebalanced 960 mm case. No optical probe, lab load, collection or science credit. A lab-equipped boat remains the default. The [H1 reference](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1) and [solar trial](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) use the Simulation dock’s own isolated solver instance. Switching focus resets the experiment. A trial has no access to command dispatch.

## Why the demo starts in dry conditions

A stricter stale-wind guard exposed a failure in the original Light example. Once the vessel requested retrieval, the Lyle run produced just one valid wind observation. The public build refused the incomplete recording. I kept the three starts, seeds, loaded SC-01 fit, current, 3 m/s wind, navigation constraints and onboard rejection rules fixed. I first removed the imposed rain and then reduced the waves and swell. Spray and wet-sensor rejection remained active.

| [Matched development control](watch-control.json) | Wave / swell | Status frames | W1G estimates | Retrieval requests | Hits / grounding |
|---|---:|---:|---:|---:|---:|
| Light | 0.08 / 0.05 m | 82 | 26 | 3 | 0 / 0 |
| Light dry | 0.08 / 0.05 m | 101 | 31 | 2 | 0 / 0 |
| Dry calm | 0.03 / 0.02 m | 183 | 63 | 0 | 0 / 0 |

These are sampled outcomes on solver `8043a65d`, before subsequent sailing changes. Each run began 7 solver seconds after startup. The sampling period was two seconds over a 120-second recording, with a wind estimate admitted at most every six seconds. A stopped solver contributes no new points. Seeing a track for two minutes establishes neither a completed voyage nor reliable return. All three presets remain accessible. The starts are Hood River Bridge, Mosier and Lyle Sandbar with seeds 4201, 4302 and 4403. The [recorder](../../tools/shore/watch.mjs) uses the site's own solver. Its diagnostic mode can save an audit and cannot write a public recording.

The running preset appears beside **W1G compensated**. The solver corrects the acoustic paths for motion and local airflow before testing their agreement. The [diagnostic reader](wet-bench.md) can reject the raw signals earlier. With that earlier check, all 120 Light development cases missed the home criterion across 60 paired draws for the two loadings. The [independent test](navigation.md) of the compensated controller and blank platform recorded five successful returns in 60 attempts. These populations have different configurations and seeds. Neither qualifies the instrument or the boat.

## Private service status

The operator's [service view](../../projects/shore/web/ops/service.js) uses the selected vessel's current private status. It requires a commissioning time, coherent observation and elapsed time, scheduled-window counts, a limiting cause and a current unqualified estimate before displaying remaining time. It suppresses forecasts in replay, on stale or missing delivery and for the sealed blank. “Through last report” means the endpoint had not been observed by that time. No default laboratory duty, intervention, cost, completion time or field forecast is inferred from simulation runtime. The W1G values in Watch are wind test data. They do not count toward algal surveillance windows.

The [cross-host exercise](../../projects/shore/backend/tests/fleet.py) checks the Rust station in a disposable hosted service and in WebAssembly. It sends a complete synthetic report, a withdrawal, loss of contact and a restart through the normal projection. The browser checks add a focus change. The complete fixture demonstrates display logic only. A production estimate still needs the measurements and authority identified in the [service plan](README.md).

## What a received position means

The simulator clocks and the station clock have different jobs. The physics solver starts seven seconds into the trial to initialize its estimators. A paused or terminal model retains the acquisition time of its last sample. A later contact can report a fault, a command outcome or a changed link. It cannot renew that fix. The [link test](../../projects/shore/web/tests/gateway.mjs) checks both a running model and a stopped model through a nine-second outage and a return on the local radio. The [solver test](../../projects/shore/web/tests/solvers.mjs) exercises a transit from outside the loiter radius, five seconds continuously inside and protected return. A reported end state is distinct from a physical assertion that the hull reached the three-metre recovery disk.

With the packaged Linux solver, the loaded Bridge trial in Dry calm accepted a target 40 m east at 8 s. Its estimate was then 35.87 m from the center. It entered the 20 m disk at 46.4 s, started returning at 51.4 s and reported completion at 101.3 s. In Light it entered retrieval at 8.5 s. The single-boat radio trial in Light saw sensor age reach 74 s while the longest contact gap was 14 s. The delayed science message arrived once after 12 s. The Dry calm counterpart took 9 s. These short development examples do not increase the independent return count.

The simulated LoRa path charges one shared gateway with 1,536 bytes per five seconds in addition to each hull's limit. This is a stress case. The [radio review](rust-baseline.md) tests a lossless compact representation with headers, replies and a current-status deadline. Twelve vessels at 7.5-second intervals require more capacity than this gateway can deliver. With four simultaneous hold commands and a lost acknowledgement every tenth reply, the longest current-delivery gap exceeded 30 seconds. Six boats cleared that particular test. No hull count or physical radio service is qualified. Operators can inspect report age and the simulation queue separately.

## Display cost and solver time

The truth view used to submit every enclosed component for each picture. In the small live viewport I kept the CAD exterior, moving axes and W1G head. I removed hidden faces from the draw list and limited the reflection image to the visible size. The renderer reuses the directional shadow map for the two views and waits for graphics capacity before queuing another picture. These changes leave the physical time step, current estimate, communications clock and reported lag alone.

I ran the [display check](../../projects/shore/web/tests/display.mjs) in a fresh headless Chromium 143 context on Ubuntu 24.04 under WSL. The browser reported 16 logical processors and ANGLE Vulkan SwiftShader, which renders on the CPU. The machine was free of other study runs during the paired samples. The first three-boat control had overlapped a numerical study, so I retained it separately and repeated that control alone. Each row shows the first 8.4 seconds with the 292 × 230 viewport in view, followed by a seven-second hidden control and another 8.4 seconds in view.

| Boats | Original solver / wall time | Revised solver / wall time | Revised after restoring view | Original → revised pictures/s |
|---|---:|---:|---:|---:|
| 3 | 0.448× | 0.874× | 0.849× | 1.86 → 3.61 |
| 6 | 0.562× | 0.678× | 0.795× | 2.29 → 2.73 |
| 12 | 0.547× | 0.649× | 0.745× | 2.20 → 2.77 |

The hidden controls ran at approximately wall speed. The display samples the solver clock every 300 ms, so these short intervals are approximate. After resizing the three-boat workspace to 1120 × 790, the solver advanced at 0.821×, up from 0.555×. Received instrument frames continued to change at roughly 0.6–0.7 Hz. A slow picture rate does not extend a command's validity. No physical graphics card or handset was benchmarked.

To repeat a candidate measurement, run `node projects/shore/web/tests/pages.mjs build/site build/analysis/browser/timing render` from the checkout with the supported browser selected through `BLUE_BROWSER`. The two Linux packages had byte-identical solver `41c2a1bd`, station `2ecb8c81`, chart `165c3c19`, assembly `5052a554` and Watch recording `4a1d3245` by SHA-256. The [release manifest](https://davidingraham.github.io/sv-blue-dog/build.json) identifies the revision and full hashes after deployment.

## Release controls

I ran the [hosted station exercise](../../projects/shore/web/tests/station.mjs) with a disposable private directory and headless Chromium on Linux. The browser portion took 381.62 seconds, including a 120-second stale-contact check. The trial used native debug server `8cb6bb09` and solver `41c2a1bd` by SHA-256. It exercised automatic fallback from cellular to LoRa, delayed science and command traffic, an interrupted chart transfer, a signed water level, a closure update, staged software, activation denial and a failed boot with rollback. The largest queue in the single-boat radio check was two records. Separately, a station launched without the demo option denied the simulator routes. This rehearsal sent no package to equipment.

The reviewed checkout includes the web artwork used by the applications. The private release index leaves the original tracked servo print and integration archives intact, excludes the separate brand kit, print, sticker and reference artwork, and omits the transient CAD lock. The Linux review uses only files in that index. Local accounts, journals, keys, model caches and screenshots stay outside the source tree.

The [publication build](../../tools/shore/pages.py) checks both experiment fixtures against the fleet solver and seals one application tree and its recording. The ZIP is a CI artifact outside Pages. Serve its extracted folder over loopback HTTP and open `/fleet/`. The [browser checks](../../projects/shore/web/tests/pages.mjs) use a non-root URL, block off-origin requests and check the anonymous recording separately from the private journal. The [dock test](../../projects/shore/web/tests/experiments.mjs) compares copied departures, exercises the H1 ingress probes, runs a four-pilot batch and replays a seed without adding fleet tasks. The [station exercises](../../projects/shore/web/tests/fleet.mjs) use a disposable account and journal. No deployment or existing station enters the build.

The release path requires a reviewed source tree, local publication, the model and regression gates in [GitHub Actions](../../.github/workflows/model-pages.yml), then byte checks against the served build and anonymous browser checks. A failure before deploy leaves the prior artifact in place. If the served artifact fails after deploy, retain its diagnostics and roll back to the last verified Pages deployment before reattempting. No force push or production data changes.
