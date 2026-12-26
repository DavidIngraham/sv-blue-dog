# Blue Dog fleet station

The [fleet desk](web/README.md) uses the same [Rust application](station/src/application.rs) for chart objects, command reviews, receipts, science summaries and publication. Choose a deployment by what the station can reach.

| Profile | Start here | Storage and authority |
| --- | --- | --- |
| Static exercise | [Open six boats](http://127.0.0.1:8173/fleet/?boats=6) or [start twelve fresh](http://127.0.0.1:8173/fleet/?boats=12&fresh=1) | A dedicated browser worker runs the Rust station compiled to WebAssembly. Its IndexedDB journal, synthetic identities and River Watch projection stay local. No account, control path to hardware or hosted API. |
| Local demonstration | [Simulation](http://127.0.0.1:8170/sim/?boats=6), [Operations](http://127.0.0.1:8170/ops/), [River Watch](http://127.0.0.1:8170/) | Authenticated native service with persistent SQLite, the [edge journal](gateway/README.md) and isolated test credentials. The browser drives simulated boats. Only this profile can exercise signed demonstration chart and firmware transfers. |
| Local field computer or cloud VM | Public `/`, authenticated `/ops/` and [v1 data API](API.md) | One native service with persistent SQLite, user roles, per-device authorization and privately held signing keys. No simulation route or test credentials. |

River Watch is the read-only view of the fleet application. On a hosted station, `/` and `/index.html` use the same GCS document as `/ops/`. The public view requests only the station’s published observations, even in a browser with an operator session. Use `/ops/` directly to sign in. Changing the query or fragment at the public root never grants access. The server checks each protected operation independently.

New valid track fixes and newly credited science enter River Watch automatically. A withdrawal removes the record from the next refreshed view and its downloads. Existing offline copies cannot be retracted. The public feed excludes device credentials, commands, unreleased samples, raw payloads, fault details and simulator truth. A hosted station with no records shows an empty chart. A feed failure cannot switch it to a demonstration. None of these deployments demonstrates a commissioned physical modem, gateway or helm.

## Public examples

[Watch](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch) opens the same application with only the synthetic public fields recorded from three freshly initialized solvers. This is also the default on the public static site. [Simulation](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3) starts an isolated journal with three simulations. The [platform trial](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3&profile=platform) replaces the probe with a solid blank at startup. Both interactive profiles use a local Rust station. No data from the exercise is uploaded. None of these examples contacts a hosted station. The standalone deployment below retains its own operator accounts, hardware permissions and source of public records.

## Run a fleet exercise

1. Use a current desktop browser with WebGL and WebAssembly. Choose Simulation on the public site or open the exercise link directly. On the local demonstration, sign into `/sim/` and keep one driving tab visible. Use `?boats=3` through `?boats=12` to choose the simulated roster. Six is the default for a standalone exercise. Native enrollment persists after a smaller run.
2. Once the first valid report arrives, select a vessel in Operations and set a nearby, chart-clear objective. Review, then confirm. For **Loiter**, set a radius and continuous dwell, then assign distinct positions to any other participating vessels. Read each recipient’s review, receipt and next delivered guidance state separately. See [chart controls](web/README.md#use-the-chart).
3. Switch Cat-M off while the automatic selector is active. Compare the last delivered position with the simulation dock. Switch the LoRa gateway off too, record a sample, then restore a link. A new connection cannot make an old measurement fresh. The display warns about age independently of the link choice.
4. Use the timeline for received history. Replay invalidates pending reviews and prevents dispatch. Return to **Now** and review again. **Preflight** checks transfer eligibility without sending a package. Firmware, chart and level approval retain separate authorization. Even after an installation receipt the simulated planner uses the pinned BD02 chart and level in its cartridge. Check the in-use digest separately.

### What stopped a command?

| Stage | What to check |
| --- | --- |
| Blocked before dispatch | Read the reason for that recipient. Check the report age, boot identity, chart, capabilities and any recovery or fault indication. A completed trial requires a fresh run. Leave replay and review again before sending a new command. |
| Queued without a receipt | Check contact and expiry. A lost reply leaves the outcome uncertain. Reconnecting cannot renew a command. |
| Rejected by the vessel | Check the returned reason. For a time limit, bring the destination closer or shorten the dwell while leaving time for the return. An abort or steering inhibit survives reboot. |
| Applied | Check the next delivered guidance and dwell time. The receipt does not establish that the vessel reached the destination. |

The [authority contract](../../models/science/command-boundary.sysml) places control decisions at the station and vessel. A new exercise starts with simulated local observations, Cat-M and LoRa available. The simulation controls change test conditions. They cannot grant a command, approve firmware or clear an existing emergency.

### Clocks and limits

Each SC-01 has a separate Rust sailing instance, estimator, seed, mission and communication queue. Six geographic starts are reused with a checked 50 m offset for boats 7–12. The solver uses its normal integration period with a shared time step barrier. Slow or hidden tabs can lose simulated time. **Rate** and **Lag** expose this. A paused boat cannot refresh a fix by polling. Command expiry and report age follow the station clock.

**Dry calm** starts the exercise with 3 m/s along the river, 0.03 m waves, 0.02 m swell and no imposed rain. **Light** uses 0.08 m waves and 0.05 m swell. **Light dry** removes only the imposed rain from Light. **Installed** restores the original conditions. The [preview checks](web/tests/conditions.mjs) compare an eastward goal every 5 s from trial seconds 10 to 60, with a 20 m radius and 5 s dwell. Admission at a particular instant cannot establish a complete voyage. The exercise horizon is at most 900 s. The planner includes transit, dwell, return and reserve when admitting goals. Leaving the circle or losing a necessary estimate interrupts continuous dwell. A hold does not eliminate drift.

A normal exchange is attempted every 1.5 s. Routine reports are spaced at least 7.5 s apart on LoRa or during a full outage. Urgent changes can report sooner. A single simulated gateway serializes LoRa airtime across boats. The demo applies an additional shared limit of 1,536 wire bytes per 5 seconds alongside the per-device budget. The station charges framing and return traffic, prioritizes commands and urgent changes, and schedules fresh status ahead of history when an update is due. Multiple senders, faults and queued traffic can increase delay beyond the 10 s display warning. No entitlement to 30 s reception is implied. The model excludes RF interference and hardware retries. Nearest simulated centre spacing is diagnostic only. Independent hulls do not exchange AIS transmissions, avoid each other through this diagnostic or simulate collision forces.

### Static session recovery

Use HTTPS or loopback HTTP, with JavaScript modules and workers enabled. Each tab keeps a station identity scoped to the site path and boat count. A same-tab reload restores saved planning revisions and journals, and boots fresh sailing instances. A new boot discards prior actuator authority. The previous physical pose does not resume. Check the restart indication and latest report before a new review. A duplicate tab gets a different station. Append `?fresh=1` or `&fresh=1` once to start over. A blocked, evicted or cleared browser store cannot guarantee recovery. Use a supported browser with [Web Locks](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API) for duplicate-tab exclusion. Only the static build has this local journal.

### Read the vessel model

The operational view reads private, delivered [status reports](API.md), including the latest available heave estimate and wing and rudder feedback. An older report can lack this information. Stale or absent observations must remain apparent. During an outage, compare the independent simulator view with what the station actually received. Public positions omit the pose, faults and light state.

Drag to orbit, scroll to zoom and double-click to reset. The camera stays fixed as the heading changes. The horizontal grid represents the loaded reference level, with one vertical graduation per 5 cm. Positive heave moves the vessel up. The underside view isolates steering. A fault diamond identifies an affected subsystem, including the detector for a water alarm. It cannot locate a hull breach. Navigation-light symbols indicate a reported group state. Unknown stays distinct from off. [SC-01](../vessel/assembly/candidates/reference/cad/README.md) has no verified navigation light installation.

The [renderer](web/pose.js) uses the 960 mm SC-01 kit. Its [geometry](web/pose-geometry.js) retains moving parts and fault anchors from the checked CAD display, including the W1G sensor, radio carrier, steering and 144 solar cuts. Run `uv run python -m studies.fleet.pose` to check the geometry and the offline [concept](../../studies/fleet/README.md) against the station. After an approved geometry or renderer change, use `--write` to regenerate the derivatives. Geometry tests run with `node --test studies/fleet/pose.test.mjs`. With Chrome and replay dependencies installed, `node studies/fleet/pose-browser.mjs` checks real WebGL rendering offline.

### Manage the local demonstration

Use `wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh password` at a trusted terminal to set or recover the local `owner` account. Recovery invalidates sessions. Keep the demo isolated from other networks and devices.

```powershell
wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh stop
wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh start
wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh restart
```

These commands manage a transient user service, with no automatic boot start. A WSL shutdown can end it. Start it again with the same command. Data and the application snapshot remain in `~/.local/share/blue-dog/shore-demo` inside Linux. The built station data is private to the local OS account. The demonstration clock starts at UTC second 1800000000 and advances continuously. Its test chart expires one day later. An expired chart is ineligible for navigation.

For a **new local demo**, start from the prepared assets below. Generate an optional closure with the [reviewed-map procedure](gateway/README.md), then add `--overlay build/analysis/shore/maps/<digest>.json` to the cartridge command. On Windows use Ubuntu 24.04 under WSL with a working user systemd instance.

```powershell
node projects/shore/web/tests/traffic.mjs build/analysis/shore/browser/cartridge.json build/analysis/shore/geography/traffic.json
wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh install
wsl.exe -d Ubuntu-24.04 -- bash tools/shore/demo.sh password
```

Install requires a fresh station directory. It initializes a separate demonstration database with its own keys, seeds synthetic observations via the authenticated API and discards the random initial login. Set the administrator password from the private terminal. For an existing installation, use `stage` to assemble and check a replacement while the station stays online. Use `activate` after testing the release. This stops the local station, copies the entire stopped private volume alongside the previous release pointer and starts the new snapshot. Startup failure restores the prior installation. Preserve the private backup and reconcile any later writes before manual recovery. Reload open pages when convenient to use the new assets.

## Build a portable static site

From the checkout root, install the repository's pinned tools as described in the [project README](../../README.md). The Rust toolchains and replay bundler below run on Linux. On Windows, run the first two commands in WSL where the replay builder runs. Run the Python steps in the configured project environment. The generated research input supplies the six real starts, model, bathymetry, loads and display geometry.

```sh
rustup target add wasm32-unknown-unknown
npm ci --prefix projects/simulation/replay
uv run --locked python -m tools.boat_analysis.cli prepare
uv run --locked python -m tools.publishing.build
uv run --locked python -m projects.shore.web.cartridge build/analysis/shore/research/solar.html build/analysis/shore/browser/cartridge.json
```

Keep the adjacent `river.js` viewer with its cartridge. Run the [static builder](../../tools/shore/fleet.sh) from Linux. It compiles the station and vessel WebAssembly targets from locked sources, checks CAD and chart fingerprints and writes an explicit list of client assets. No native database, map release pin, administrative identity or server secret is part of this package.

```sh
bash tools/shore/fleet.sh
python3 -m http.server 8173 --bind 127.0.0.1 --directory build/analysis/shore/preview
```

The folder is `build/analysis/shore/preview/fleet`. Open [the local build](http://127.0.0.1:8173/fleet/). To serve under another path, extract `build/analysis/shore/fleet.zip` so its root `index.html` sits at the desired directory URL, and check `sha256sum --check SHA256SUMS` there. Serve directory indexes, JavaScript as modules and WASM as `application/wasm`. Use a dedicated origin for a public exercise. Static page loads fetch only files under that site path. External forecast retrieval and the live station API are disabled. Opening `index.html` directly as a file does not support the worker boundary.

Use a second terminal for checks. The browser test expects Edge by default. Set `BLUE_BROWSER=chrome` for Chrome. Set `BLUE_STATIC` to the actual local subdirectory URL with a trailing slash if the path changes.

```sh
node --test projects/shore/web/tests/clock.mjs
node projects/shore/web/tests/solvers.mjs
node projects/shore/web/tests/gateway.mjs
node projects/shore/web/tests/static.mjs
```

For either native profile also prepare Cesium and the local map assets. These are unnecessary for the static operator package.

```sh
npm ci --prefix projects/shore/web
uv run --locked python -m projects.shore.web.geography build/analysis/shore/geography
```

## Run a real station on one local host or cloud VM

Use a Linux machine with the repository Rust toolchain, a C compiler, Python 3 and a persistent local filesystem. Build on the same OS and architecture as the host. From the repository root, create a fresh output directory and test the executable.

```sh
npm ci --prefix projects/shore/web
uv run --locked python -m projects.shore.web.geography build/analysis/shore/geography
bash tools/shore/release.sh
mkdir build/analysis/shore/field-package
tar -xzf "build/analysis/shore/blue-shore-linux-$(uname -m).tar.gz" -C build/analysis/shore/field-package
node projects/shore/backend/tests/hosted.mjs build/analysis/shore/field-package/blue-shore/blue-shore
cd build/analysis/shore/field-package/blue-shore
sha256sum --check SHA256SUMS
```

The [release rehearsal](../../tools/shore/rehearse.py) starts the packaged executable with a new disposable volume, tests guest and administrator access, restarts it with a proxy origin, and checks that the simulator is absent. The [browser check](backend/tests/hosted.mjs) uses Chrome and the replay package's Playwright installation. It provisions another disposable local station and checks empty and published views, user isolation, pagination, export and withdrawal.

The archive contains a native release binary with bundled SQLite, selected static files, third-party notices, instructions, checksums and a service example. The service's `web-files` command prints the exact application file list used for both packaging and serving. Transfer the archive by a trusted channel. A checksum detects accidental damage. Authenticate the release through the deployment system separately. Keep signing keys and the database outside the web directory, repository, image and release bundle.

For a local computer without a cloud link, choose the account that will run the station. Supply a new directory on its private Linux volume. Enter a unique password of 15 to 256 characters at the hidden prompt. Run `init` only once. This creates an empty store with no vessels, published rows, test accounts or device credentials. No demo routes or alternate login are available. Stop the demonstration first or use another loopback port.

```sh
umask 077
mkdir -p "$HOME/.local/share/blue-dog"
station="$HOME/.local/share/blue-dog/field"
./blue-shore init --data "$station" --admin captain
./blue-shore serve --data "$station" --web ./web --brand ./brand --geography ./geography --cesium ./cesium --http-local --listen 127.0.0.1:8171
```

Use `http://127.0.0.1:8171/ops/` on that computer. Stop with Ctrl+C and repeat just the serve command to restart. Local administrator recovery runs `./blue-shore password --data "$station" --admin captain` at the trusted terminal and revokes prior sessions. An automation may pass a secret through a protected pipe to `--password-stdin` instead of the interactive prompt. Keep credentials out of command lines, logs and source.

1. Enroll the vessel and assign operator access. Issue a telemetry credential per source and a separate control credential for the vessel. Provision these secrets out of band, together with the verified station public keys. Revoke lost credentials. The operator should never need a station private key.
2. Connect the local gateway adapter to `/api/v1/device/events` and `/api/v1/device/tasks`. Send status and observations over the available link, track each contiguous acknowledgement and replay gaps. Apply the [link and fragment bounds](gateway/README.md). LoRa carries routine messages and small signed deltas. Full packages use a wired dock or Cat-M. The station runs offline indefinitely within available disk capacity. A physical modem and gateway driver still require selection and commissioning.
3. When a remote station becomes available, export authorized records as NDJSON, strip station-local fields `id`, `credited`, `published`, and replay immutable acquisition records by source and epoch with that destination's telemetry credential. The destination rejects identity conflicts and reviews its own science credit and publication. Never combine control queues or grant two commanders authority over one boat.
4. Prepare reviewed chart updates offline. Provision a trusted candidate pin as `map-pins/<sha256>.json` inside the station volume independently of the HTTP upload. Check the draft digest, configuration, station datum, validity, software compatibility and recovery plan before release. A staged image still requires a fresh activation and independent local readiness. Retain the prior baseline through the health trial.

### Hosted deployment

A single Linux VM is the reference hosted deployment. Give a dedicated unprivileged `blue-shore` account ownership of `/var/lib/blue-shore` with mode 0700. Install the immutable bundle at `/opt/blue-shore`. Initialize `/var/lib/blue-shore/station` as that account. Copy [the example unit](deploy/blue-shore.service) to the system service directory. Set `ORIGIN=https://your-real-host` in `/etc/blue-shore.env` with the exact external origin and no trailing slash. Reload the service manager and start the unit. Do not enable demo or local HTTP mode there.

Terminate HTTPS on the same host, preserve the exact external Host header and proxy to `127.0.0.1:8170`. Restrict inbound network traffic to the intended TLS proxy and protected management access. Apply request rate, upload, timeout and storage limits. Suppress authentication headers and request bodies in logs. [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) with [automatic HTTPS](https://caddyserver.com/docs/automatic-https) can serve an approved hostname after DNS and firewall setup. A container deployment requires a proxy sharing the loopback network namespace, one private persistent local volume and a single writer. Do not expose the service port directly or use shared network storage for SQLite.

The service uses [Argon2id](https://docs.rs/argon2/latest/argon2/) with random salts, server-side eight-hour sessions, secure HttpOnly same-site cookies on HTTPS, same-origin writes and a separate CSRF token. Review [session protection](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) when changing the proxy. The account and station host control the signing keys. Physical deployments need independent enrollment, protected key custody, key rotation, recovery drills, audit retention and a field security assessment.

### Persistence and recovery

Stop the service and copy the **entire** private station directory using an encrypted backup destination. Include the SQLite database, any WAL and shared-memory companions, keys, trusted map pins and edge journals. Preserve owner and mode 0700. SQLite [write-ahead logging](https://www.sqlite.org/wal.html) requires same-host storage. Copying just the running database file can omit committed data. Set a retention and disk monitoring plan before field use.

Restore into a fresh private directory on an isolated host. Verify key fingerprints and clock, compare vessel inventory and last sequence acknowledgements, invalidate old sessions and reconcile pending grants before enabling a gateway. Start with the matching release and mode. Startup checks the schema version, applies supported transactional migrations and refuses mismatched demonstration state or unknown versions. Rehearse recovery with a test installation first.

The [HTTP test](backend/tests/smoke.py) kills and reopens both local station modes. It covers approval boundaries, receipt ordering, replay, simulated link loss, chart transfer, firmware staging and rollback. These are software tests. A cloud account, modem, operational OTA target, live water-level transfer and field radio link have not been exercised by this procedure.
