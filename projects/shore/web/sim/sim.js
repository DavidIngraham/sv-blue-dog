// This module is served only by a loopback demo instance. All edge behavior,
// persistence and task signatures are decided by the Rust service. The sailing
// engine runs offline in WASM, never against a production device.
import {
  $,
  post,
  api,
  collect,
  signIn,
  stop,
  notice,
  perform,
  esc,
  fmt,
  utc,
  now,
  metric,
  dl,
  badge,
  json,
  table,
  river,
  options,
  origin,
  east,
  north,
  sha256,
  confirmStep,
} from "/common.js";
import { river as renderer, installedKit } from "./river.js";
import { engine } from "./engine.js";
import { LinkSelector } from "./link.js";
import { draftPackage, taskLog } from "/ops/tasks.js";

const vessel_id = "sc01",
  config_id = "SC-01-PV2-960",
  source_id = "sc01-wasm";
const bytes = (text) => Uint8Array.from(atob(text), (s) => s.charCodeAt(0));
const encode = (text) => new TextEncoder().encode(text);
let user,
  data,
  sim,
  job,
  clock,
  frame,
  done,
  edge,
  epoch,
  sequence = 0,
  timer,
  busy = false;
let pending = [],
  applied = "",
  cycle = 0,
  baseline;
const selector = new LinkSelector();
const path = () => selector.current.active;
function probeLinks() {
  const current = selector.sample(
    $("#path").value,
    $("#catm-ready").checked,
    $("#lora-ready").checked,
    performance.now(),
  );
  const names = {
    LTE: "Cat-M",
    LoRa: "LoRa gateway",
    Dock: "Dock",
    Offline: "Disconnected",
  };
  $("#auto-health").hidden = !current.health;
  $("#path-state").dataset.active = current.active;
  $("#path-state").textContent = names[current.active] + " · " + current.reason;
}
const bearing = (angle) => (450 - (angle * 180) / Math.PI) % 360;
const round = (x) => Number(x.toFixed(2));
let scene,
  constants,
  goal,
  scheduled,
  preview,
  route,
  previous = 0,
  transport = 0,
  clockAnchor,
  wallAnchor;
let dropped = 0,
  running = false,
  ignoreCommand = true;
const lock = () =>
  edge?.aborted ||
  edge?.helm_fault ||
  edge?.trial ||
  edge?.last_command?.args?.mode === "hold" ||
  !!(scheduled && edge?.mode === "hold");
const source = () => job.reach.region.origin;

function position([u, v]) {
  const [x, y] = source();
  return {
    lon_deg: Number((origin[0] + (x + u) / east).toFixed(7)),
    lat_deg: Number((origin[1] + (y + v) / north).toFixed(7)),
  };
}
function loc() {
  return { datum: "WGS84", ...position([frame.estimate.x, frame.estimate.y]) };
}
function event(kind, payload) {
  return {
    vessel_id,
    config_id,
    source_id,
    clock_id: "demo-utc",
    epoch,
    seq: ++sequence,
    utc_s: now(),
    kind,
    schema: "blue." + kind + ".v1",
    payload: {
      ...loc(),
      ...payload,
      trial_s: clock / 1000,
      trial_epoch: job.reach.policy.start,
      link: path(),
    },
  };
}
// Only delivered controller estimates enter blue.status.v1. Boot milliseconds
// distinguish a previously held frame from a new pose at the station clock.
// The wire angles are signed milliradians, pitch bow-up and both surfaces
// counterclockwise from above. There is no light feedback in this simulator.
function receivedPose(b, ns) {
  const ms = Math.round(ns / 1e6),
    nav = b.nav_at_ms,
    hms = b.heave_at_ms ?? 0;
  const stamped = (t) => Number.isSafeInteger(t) && t >= 0 && t <= ms;
  if (!Number.isSafeInteger(ms) || !stamped(nav) || !stamped(hms)) return;
  const milli = (n, max, sign = 1) =>
    Number.isFinite(n) && Math.abs(Math.round(n * 1000)) <= max
      ? Math.round(sign * n * 1000)
      : null;
  if (b.nav_valid === true && ms - nav > 300) return;
  const valid = b.nav_valid === true;
  const lights = $("#nav-lights").value;
  return {
    v: 1,
    ms,
    nav,
    hms,
    h:
      valid && b.heave_valid === true && hms >= 6000 && ms - hms <= 150
        ? milli(b.heave, 2147483647)
        : null,
    p: valid ? milli(b.pitch, 1571, -1) : null,
    w: valid ? milli(b.sail, 3150) : null,
    r: valid ? milli(b.rudder, 1000, -1) : null,
    l: lights === "unknown" ? null : lights === "on",
  };
}
let capture = null;
function status() {
  const faults = [];
  if (frame.command.fault !== "None") faults.push(frame.command.fault);
  if (frame.geography.reason)
    faults.push("Chart guard · " + rejection(frame.geography.reason));
  if (edge?.helm_fault) faults.push("Latched steering overload");
  if (edge?.aborted) faults.push("Abort");
  if (frame.integrated.motion_latched) faults.push("Motion inhibited");
  const b = frame.estimate,
    usable_wh = b.wh,
    reserve_wh = data.batch.config.reserve;
  const pose = receivedPose(b, frame.ns);
  const base = {
    pose,
    link_mode: selector.current.mode,
    link_reason: selector.current.reason,
    path: path(),
    mode: frame.command.mode,
    usable_wh: round(usable_wh),
    reserve_wh: round(reserve_wh),
    position_valid: !!b.nav_valid,
    heading_deg: round(bearing(b.yaw)) % 360,
    speed_mps: round(Math.hypot(b.vx, b.vy)),
    wind_mps: round(frame.wind_solution.speed),
    solar_w: round(frame.integrated.solar_w),
    heel_deg: round((b.roll * 180) / Math.PI),
    return_wh: round(frame.geography.return_wh),
    terminal: done?.terminal,
    faults,
    emergency: !!edge?.aborted,
    recovery: !!edge?.helm_fault,
    low_energy: usable_wh <= reserve_wh,
    boot_epoch: edge?.boot_epoch,
    edge_mode: edge?.mode,
    control: frame.operator.mode,
    setpoint_deg: round(bearing(frame.command.heading)) % 360,
    trial_ended: !!done,
    chart_revision: frame.geography.regional.header.revision,
    ...(scheduled
      ? {
          guidance:
            scheduled.at_ms > clock
              ? "Awaiting guidance tick"
              : `Guidance #${scheduled.seq} · ${frame.operator.mode}`,
        }
      : {}),
    ...(goal ? { goal } : {}),
  };
  if (path() !== "LoRa" && path() !== "Offline") {
    Object.assign(base, {
      depth_m: round(frame.integrated.depth_m),
      reach_id: data.meta.reach,
      chart_datum: data.meta.reference,
      installed_revision: edge?.map?.revision,
      chart_sha256: edge?.map?.sha256,
      gauge_qualified: false,
      route: route.map(position),
    });
  }
  // Prioritize faults and commanded state over diagnostic fields in a
  // compact link report. Other science and queued payloads stay intact.
  const record = event("status", base);
  // A held trial can send new latch and link indications. Neither a retry nor
  // a paused heartbeat advances the source position or control freshness.
  if (!capture || capture.epoch !== epoch || capture.ms !== clock) {
    capture = { epoch, ms: clock, utc: record.utc_s };
  } else if (capture.utc !== record.utc_s) {
    record.payload.heartbeat_utc = record.utc_s;
    record.utc_s = capture.utc;
  }
  if (path() === "LoRa" || path() === "Offline") {
    for (const key of [
      "link",
      "trial_epoch",
      "trial_s",
      "wind_mps",
      "solar_w",
      "guidance",
      "goal",
      "link_reason",
      "pose",
    ]) {
      if (encode(JSON.stringify(record)).length <= 990) break;
      delete record.payload[key];
    }
  }
  return record;
}
function sample(entry) {
  const sensor = entry ? "lab-synthetic" : "W1G";
  const product = entry?.name || "wind_speed";
  const measurement = entry || {
    name: product,
    unit: "m/s",
    value: Math.hypot(...frame.integrated.wind_mps),
    uncertainty: 0.5,
  };
  return event("science", {
    product_id: product,
    window_id: `demo-${epoch}-${clock}-${sequence + 1}`,
    sensor_id: sensor,
    commission_id: "virtual-bench",
    calibration_id: "illustrative-only",
    depth_m: frame.integrated.depth_m,
    measurements: [measurement],
    sample_valid: entry ? $("#valid").checked : frame.integrated.wind_valid,
    quality: "Synthetic exercise. No field calibration or mission credit.",
    ...(!entry ? { wind_mps: measurement.value } : {}),
  });
}
function rejection(reason) {
  return (
    {
      1: "unknown chart coverage",
      2: "land",
      3: "vegetation",
      4: "restricted water",
      5: "insufficient clearance",
      6: "expired trial or chart",
      7: "no usable level observation",
      8: "no viable charted route",
      9: "insufficient time for passage and return",
      10: "protected reserve",
      11: "maneuver veto",
      12: "adverse current",
    }[reason] ?? reason
  );
}
function launch() {
  pause();
  if (pending.length || busy)
    throw Error(
      "Wait for the current device cycle or retry its pending batch before restarting.",
    );
  const next = structuredClone(data.jobs[$("#site").value]);
  const s = next.scenario,
    env = $("#weather").elements;
  if (!$("#weather").reportValidity())
    throw Error("Verify the environmental settings.");
  s.wind[0] = +env.wind.value;
  s.wind[1] = +env.cross.value;
  s.current[0] = +env.flow.value;
  s.current[1] = +env.drift.value;
  next.reach.policy.flow = s.current.slice(0, 2);
  s.hs = +env.wave.value;
  s.period = +env.period.value;
  s.jonswap.swell.hs = +env.swell.value;
  s.jonswap.swell.period = +env.swellPeriod.value;
  s.seconds = +env.duration.value;
  for (const distance of [180, 150, 120, 100, 80, 50]) {
    s.end = distance;
    next.reach.region.target = [distance, 0];
    if (sim.preview({ ...data.batch, jobs: [next] }).permitted) break;
  }
  const proposal = { ...data.batch, jobs: [next] };
  const admission = sim.preview(proposal);
  if (!admission.permitted)
    throw Error(
      "BD02 inhibits this trial. " +
        (admission.regional.rejection || rejection(admission.decision.reason)),
    );
  const { world } = sim.start(proposal);
  job = next;
  constants.section = job.section;
  if (job.rig) {
    const { mast, keelX, arm, pivot } = job.rig;
    Object.assign(constants, {
      mast,
      keelX,
      arm,
      pivot,
      cg: world.loadedCg,
      mass: job.sea.installed.massKg,
    });
  }
  scene.setup(
    world,
    job.traffic?.second,
    job.reach,
    installedKit(data.renderer.production),
  );
  scene.reset($("#camera").value);
  goal = null;
  scheduled = null;
  route = admission.route;
  preview = null;
  ignoreCommand = true;
  previous = 0;
  for (const key of ["operator", "measured", "applied"])
    delete $("#guide").dataset[key];
  const first = sim.advance(2000);
  frame = first.frame;
  clock = Math.round(frame.ns / 1e6);
  done = first.metrics;

  epoch = Math.max(Date.now(), (epoch || 0) + 1);
  capture = { epoch, ms: clock, utc: now() };
  sequence = 0;
  paint();
}
function advance(seconds) {
  if (done || lock()) return;
  const next = sim.advance(clock + Math.round(seconds * 1000));
  frame = next.frame;
  clock = Math.round(frame.ns / 1e6);
  if (clock !== capture.ms) capture = { epoch, ms: clock, utc: now() };
  done = next.metrics;
  paint();
}
// Validate an intent at the current boat position. Preview is the real
// read-only regional planner and does not replace the running simulation.
function screen(request, commit = false) {
  const { metadata: m } = request;
  if (
    done ||
    frame.command.fault !== "None" ||
    frame.geography.reason ||
    frame.integrated.motion_latched
  )
    throw Error("Trial stopped or protected");
  if (m.command === "objective" || m.args?.mode === "return") {
    const [x, y] = source(),
      a = m.args;
    const end =
      m.command === "objective"
        ? [
            (a.lon_deg - origin[0]) * east - x,
            (a.lat_deg - origin[1]) * north - y,
          ]
        : [0, 0];
    const check = sim.objective(end, commit);
    if (!check.permitted) throw Error("BD02 veto " + rejection(check.reason));
    return check;
  }
}
function decide(request) {
  try {
    screen(request);
    return {
      id: request.id,
      ready: true,
      reason: "Checked by onboard simulation",
    };
  } catch (e) {
    return { id: request.id, ready: false, reason: e.message.slice(0, 100) };
  }
}
function applyControl() {
  const command = edge?.last_command;
  if (
    !command ||
    !edge.boot_epoch ||
    command.authority_epoch !== edge.boot_epoch
  )
    return;
  const id = command.authority_epoch + ":" + command.seq;
  if (ignoreCommand) {
    applied = id;
    return;
  }
  if (id === applied) return;
  applied = id;
  scheduled = null;
  if (done || lock()) return;
  let next;
  if (command.command === "steer" || command.args.mode === "manual") {
    next = {
      mode: "Manual",
      rudder: command.args.rudder_rad ?? 0,
      sail: Math.max(-1.57, Math.min(1.57, frame.command.sail)),
    };
  }
  if (command.command === "objective" || command.args.mode === "return") {
    const confirmed = screen({ metadata: command }, true);
    route = confirmed.route;
    goal = position(confirmed.target);
    scheduled = { seq: command.seq, ...confirmed.change };
    $("#guide").textContent =
      `Signed #${command.seq} · active BD02 objective from next control tick`;
    return;
  }
  if (command.args.mode === "survey") next = { mode: "Route" };
  if (next) {
    const record = sim.steer(next);
    scheduled = { seq: command.seq, ...record };
    $("#guide").textContent =
      `Signed #${command.seq} · ${next.mode} at ${record.at_ms} ms`;
  }
}
function paint() {
  const f = frame,
    g = f.geography;
  scene.draw(f);
  $("#truth").dataset.ns = f.ns;
  $("#stamp").textContent =
    `${(clock / 1000).toFixed(1)} / ${job.scenario.seconds} s`;
  $("#trial-time").value = clock / 1000;
  $("#trial-time").max = job.scenario.seconds;
  if (previous === clock && !done) return;
  previous = clock;
  $("#truth").innerHTML = `<div class="row"><b>${esc(job.scenario.name)}</b>
    ${badge(done ? done.terminal : lock() ? "Hold" : running ? f.command.mode : "Paused", done || lock() ? "caution" : "")}
    <span class="grow"></span><span>BD02 ${g.reason ? "veto · " + esc(rejection(g.reason)) : "guard active"}</span></div>
    <div class="readouts">
      <div><small>Heading</small><b>${fmt(bearing(f.yaw), 1)}°</b></div>
      <div><small>Speed</small><b>${fmt(Math.hypot(...f.ground.slice(0, 2)), 2)} <span>m/s</span></b></div>
      <div><small>Heel</small><b>${fmt((f.roll * 180) / Math.PI, 1)}°</b></div>
      <div><small>Battery</small><b>${fmt(f.energy_j / 3600, 1)} <span>Wh</span></b></div>
    </div>`;
  if (scheduled && clock > scheduled.at_ms) {
    $("#guide").textContent =
      `WASM guidance #${scheduled.seq} · ${f.operator.mode} · target ${fmt(bearing(f.command.heading), 1)}° · helm ${fmt(f.command.rudder, 3)} rad`;
    $("#guide").dataset.applied = String(scheduled.seq);
    $("#guide").dataset.operator = JSON.stringify(f.operator);
    $("#guide").dataset.guard = JSON.stringify(g.route);
    $("#guide").dataset.return = String(g.return_wh);
    $("#guide").dataset.measured = String(f.command.heading);
  } else if (!scheduled)
    $("#guide").textContent =
      `${f.operator.mode} · guarded ${job.scenario.end} m trial · ${g.regional.activity.tile} on v${g.regional.header.revision}`;
  if ($("#frame").open)
    $("pre", $("#frame")).textContent = JSON.stringify(f, null, 2);
}
function inspect(result) {
  const p = edge,
    link = path();
  const bulk = link === "LTE" || link === "Dock";
  const state =
    link === "Offline"
      ? "Disconnected"
      : link === "LoRa"
        ? "Local LoRa gateway"
        : link === "LTE"
          ? "Cat-M"
          : "Dock";
  const transfers = (result.receipts || []).map(
    (t) =>
      `<tr><td>#${esc(t.id)}</td><td>${esc(t.state)}</td><td>${fmt(t.next_byte, 0)}</td><td class="snap">${esc(t.detail)}</td></tr>`,
  );
  $("#edge").innerHTML =
    `<div class="box-title"><h2>Device journal</h2>${badge(state, bulk ? "" : "caution")}</div>
    <p class="muted">Station time ${utc(now())} UTC · Cycle ${cycle}</p>
    <p class="${bulk ? "info" : "warn"}">${bulk ? "Bulk transfer available. Resume at the last confirmed byte." : link === "LoRa" ? "Routine records and small signed levels only. Firmware and full charts wait for dock or Cat-M." : "Simulated vessel link down. New samples remain in the local journal until reconnection."}</p>
    <div class="metrics">${metric("Retained", p.retained)}${metric("Unsent", p.queued)}${metric("Received", result.inserted ?? 0)}${metric("Retries", result.duplicates ?? 0)}</div>
    ${p.helm_fault || p.aborted ? `<p class="error">${p.helm_fault ? "Latched steering overload · hold" : "Abort latched · hold"}</p>` : ""}
    ${dl({ "Boot epoch": p.boot_epoch, Controller: p.mode, "Confirmed image": `v${p.running?.version} · slot ${p.running?.slot}`, "Staged image": p.staged ? `Task #${p.staged.id} · v${p.staged.metadata.version}` : "None", Trial: p.trial ? "Awaiting boot confirmation" : "No trial", "Installed chart": p.map ? `v${p.map.revision} · ${p.map.eligible ? "within time window" : "ineligible"}` : "None", "Signed level": p.level ? "Retained for review" : "None", "Last outcome": typeof p.last_outcome === "string" ? p.last_outcome : p.last_outcome?.state })}
    ${result.deferred && (!Array.isArray(result.deferred) || result.deferred.length) ? `<p class="warn wrap">Deferred · ${json(result.deferred)}</p>` : ""}
    ${transfers.length ? table(["Task", "Receipt", "Bytes", "Reason"], transfers) : ""}
    <details><summary>Device state and receipts</summary><pre>${json(result)}</pre></details>`;
  $("#edge").dataset.cycle = String(cycle);
  $("#edge").dataset.queued = String(p.queued);
}
// Keep foreground controls in arrival order even during a delayed automatic
// delivery. A failed batch stays queued for the next exchange.
let exchange = Promise.resolve();
function pump(items = [], extra = {}) {
  const channel = selector.current;
  const next = exchange.then(() => transfer(items, extra, channel));
  exchange = next.catch(() => {});
  return next;
}
async function transfer(items, extra, channel) {
  busy = true;
  const events = pending.concat(items);
  pending = events;
  const delayed = running && channel.active !== "Offline";
  try {
    const latency = delayed ? Number($("#delay").value) : 0;
    const loss = delayed ? Number($("#loss").value) : 0;
    // A seeded draw gives repeatable loss cases across reloads. Physics
    // keeps advancing while the link is delayed or a device batch is queued.
    const draw = ((Math.imul(cycle + 1, 2654435761) >>> 0) % 10000) / 100;
    const lost = draw < loss;
    if (latency) await new Promise((resolve) => setTimeout(resolve, latency));
    const delivery = selector.exchange(channel, lost);
    const { link } = delivery;
    if (lost) dropped++;
    const accepted = preview ? decide(preview) : null;
    const input = {
      vessel_id,
      config_id,
      ...delivery,
      events,
      epoch: edge?.boot_epoch ?? 1,
      bench: $("#bench").checked,
      publish_track: !!$("#share")?.checked,
      require_preview: true,
      radio: running,
      ...(accepted ? { preview: accepted } : {}),
      ...extra,
    };
    const result = await post("/sim/step", input);
    pending = [];
    edge = result.status;
    cycle++;
    inspect(result);
    if (link !== "Offline") {
      preview = result.preview ?? null;
      applyControl();
      ignoreCommand = false;
    }
    const r = result.radio;
    $("#traffic-log").textContent =
      `${link} · ${latency} ms · ${edge.queued} queued · ${dropped} lost cycles${r ? ` · ${r.sent_bytes}/${r.budget_bytes} B per ${r.window_s} s${r.airtime_ms ? ` · ${r.airtime_ms} ms airtime` : ""}` : ""}`;
    if ($("#records").open) {
      const tasks = await collect("/tasks", "tasks", { vessel_id });
      $("#deliveries").innerHTML = taskLog(tasks, user);
    }
    $("#edge").dataset.done = String(cycle);
  } finally {
    busy = false;
  }
}
async function heartbeat(extra = {}) {
  probeLinks();
  await pump([status()], extra);
}
function info() {
  return `<h2>Exercise transfers</h2><p class="muted">Create unsigned drafts here, then open <a href="/ops/#Transfers" target="_blank" rel="noopener">Transfers</a> to inspect and approve them. Process each delivery on this page.</p>
    <div class="row"><button id="base">Draft BD02 v${data.meta.revision}</button>${data.review ? `<button id="closure">Draft closure v${data.review.metadata.revision}</button>` : ""}<button id="level">Draft level</button><button id="ota">Draft test firmware</button></div>
    <p class="muted">The chart pin is reviewed independently on the station. The WASM trial retains its original BD02 image. A new device map is tested for receipt and activation separately.</p>
    ${data.review ? `<details><summary>Review synthetic exclusion</summary><p>${esc(data.review.description || "Additive closure only. No survey authority.")}</p><pre>${json(data.review.metadata)}</pre></details>` : ""}
    <div id="deliveries"></div>`;
}
function setWeather() {
  const s = data.jobs[$("#site").value].scenario;
  const input = (label, name, v, lo, hi) =>
    `<label>${label}<input name="${name}" required type="number" min="${lo}" max="${hi}" step="any" value="${Number(v.toFixed(6))}"></label>`;
  $("#weather").innerHTML = `<div class="env-grid">
    ${input("Wind E · m/s", "wind", s.wind[0], -20, 20)}
    ${input("Wind N · m/s", "cross", s.wind[1], -20, 20)}
    ${input("Flow E · m/s", "flow", s.current[0], -3, 3)}
    ${input("Flow N · m/s", "drift", s.current[1], -3, 3)}
    ${input("Sea Hs · m", "wave", s.hs, 0, 1.5)}
    ${input("Sea Tp · s", "period", s.period, 0.5, 7)}
    ${input("Swell Hs · m", "swell", s.jonswap.swell.hs, 0, 1.5)}
    ${input("Swell Tp · s", "swellPeriod", s.jonswap.swell.period, 0.5, 7)}
    ${input("Duration · s", "duration", data.jobs[$("#site").value].reach.policy.duration, 15, 900)}
    </div><button>Restart with conditions</button>`;
}
function dom() {
  document.body.classList.add("cockpit");
  $("#main").innerHTML = `<div class="trial-bar row">
    ${badge("Isolated simulation", "caution")} <span class="grow"></span>
    <label>Layout <select id="layout"><option value="split">Split</option><option value="stacked">Stacked</option><option value="boat">Vessel</option><option value="station">Ground station</option></select></label>
    <a target="_blank" rel="noopener" href="/ops/#Commands">Open GCS ↗</a>
    </div>
  <div id="workbench" data-layout="split">
    <section class="simulator" aria-label="Simulated vessel truth">
    <div class="sim-toolbar row">
      <label><span class="sr-only">Starting point</span><select aria-label="Starting point" id="site">${options(Object.keys(data.jobs), data.initial)}</select></label>
      <label><span class="sr-only">Camera</span><select aria-label="Camera" id="camera">${options(["Reach", "Chase", "Beam", "Aerial", "Bow", "W1G"], "Chase")}</select></label>
      <span class="grow"></span><button class="ghost" id="restart">Restart trial</button></div>
    <div class="visual"><canvas id="scene" aria-label="Real-time sailing model with production hull and Gorge terrain"></canvas><span>SIM · VESSEL TRUTH</span></div>
    <div class="sim-toolbar row"><button id="auto">Run in real time</button><button class="ghost" id="advance">Advance 5 s</button>
      <progress id="trial-time" aria-label="Trial timeline" max="150" value="0"></progress><time id="stamp"></time></div>
    <div id="truth"></div><p id="guide"></p>
    <div class="linkbox">
    <div class="row">
      <label>Vessel link<select aria-label="Vessel link" id="path"><option value="Auto">Automatic</option><option value="LTE">Cat-M</option><option value="LoRa">LoRa gateway</option><option value="Dock">Dock</option><option value="Offline">Disconnected</option></select></label>
      <label>Delay · ms<select id="delay">${options(["0", "160", "500", "1500", "4000"], "160")}</select></label>
      <label>Loss · %<select id="loss">${options(["0", "10", "35", "60", "100"])}</select></label>
      <button class="ghost" id="step">Process deliveries</button>
    </div>
    <div id="auto-health">
      <div class="row">
        <label><input type="checkbox" id="catm-ready" checked> Cat-M available</label>
        <label><input type="checkbox" id="lora-ready" checked> Local gateway available</label>
      </div>
      <small>Cat-M resumes after 3 s of healthy probes. Full transfers wait for Cat-M or dock.</small>
    </div>
      <label class="row" title="Private demo status only. No hardware or lighting command.">Nav lights · synthetic report
      <select aria-label="Synthetic navigation light report" id="nav-lights">
        <option value="unknown">Unknown</option><option value="on">On</option><option value="off">Off</option>
      </select></label>
      <div id="path-state" role="status"></div>
    <div id="traffic-log"></div>
    <label class="row"><input type="checkbox" id="bench">Simulate local bench readiness</label>
    ${user.role === "admin" ? '<label class="row"><input id="share" type="checkbox">Publish this demo’s delivered positions, including queued fixes</label>' : ""}
    </div>
    <details class="linkbox"><summary>Weather, swell and current</summary><p>Each change starts a fresh guarded trial. Wind and current vectors point toward east and north.</p><form id="weather"></form></details>
    <details id="records" class="linkbox"><summary>Device journal and fault controls</summary>
    <div id="edge"></div>
    <p>Activation needs a separate signed grant, a local bench permit and a successful trial. A failed boot retains the confirmed image.</p>
    <div class="row"><button id="healthy" class="ghost">Confirm boot</button><button id="failed" class="ghost">Fail boot</button><button id="reboot" class="ghost">Restart controller</button><button id="overload" class="danger">Latch helm fault</button></div></details>
    <details class="linkbox" id="lab"><summary>Science and test transfers</summary>
    <button id="wind">Record wind</button>
    <section class="card"><h2>Add a test measurement</h2><p class="muted">Try a new quantity. It will travel with the current simulated position, timestamp and quality flag. Product names use letters, numbers, underscores or hyphens.</p>
    <form id="observation"><div class="split"><label>Quantity<input name="name" required maxlength="64" pattern="[A-Za-z0-9_\\-]+" placeholder="specific_conductance"></label>
    <label>Unit<input name="unit" required maxlength="32" placeholder="µS/cm"></label>
    <label>Reading<input name="value" required type="number" step="any"></label><label>Uncertainty<input name="uncertainty" required type="number" min="0" step="any"></label></div>
    <label class="row"><input id="valid" type="checkbox" checked>Valid simulated sample</label>
    <button>Record measurement</button></form></section>
    <section class="card">${info()}</section></details>
    <details class="linkbox" id="frame"><summary>Inspect WASM frame</summary><pre></pre></details>
    <p class="scope">SC-01 CAD · ${data.jobs[data.initial].sea.installed.massKg.toFixed(3)} kg with provisions. Estimated loading and trim, experimental flow model. USGS 3DEP and USDA imagery. One simulation clock. Records reach the station only through the device journal. Disconnection queues samples. The chart and release guard stay active. No physical motion.</p>
    </section>
    <iframe id="station" title="Authenticated ground control station" src="/ops/?console=1#Commands"></iframe>
  </div>`;
  $("#layout").onchange = () =>
    ($("#workbench").dataset.layout = $("#layout").value);
  $("#camera").onchange = () => scene.reset($("#camera").value);
  $("#frame").ontoggle = () => {
    if ($("#frame").open)
      $("#frame pre").textContent = JSON.stringify(frame, null, 2);
  };
  probeLinks();
  setWeather();
}
function pause() {
  running = false;
  clearInterval(timer);
  timer = null;
  $("#auto").textContent = "Run in real time";
  $("#advance").disabled = false;
}
function start() {
  if (done) throw Error("Restart the terminal trial first.");
  clockAnchor = clock;
  wallAnchor = performance.now();
  transport = 0;
  running = true;
  $("#advance").disabled = true;
  $("#auto").textContent = "Pause trial";
  timer = setInterval(async () => {
    if (busy || !running || performance.now() < transport) return;
    probeLinks();
    transport = performance.now() + (path() === "LoRa" ? 5000 : 1000);
    try {
      await heartbeat();
    } catch (e) {
      notice(e.message, "error");
      pause();
    }
  }, 100);
}
function tick(t) {
  try {
    if (running) {
      if (lock() || document.hidden) {
        wallAnchor = t;
        clockAnchor = clock;
      } else {
        const elapsed = Math.min(
          1000,
          Math.round(t - wallAnchor + clockAnchor - clock),
        );
        if (elapsed >= 50) advance(elapsed / 1000);
      }
      if (done) {
        pause();
        if (!busy) heartbeat().catch((e) => notice(e.message, "error"));
      }
    }
    scene.draw(frame);
    requestAnimationFrame(tick);
  } catch (e) {
    pause();
    notice(e.message, "error");
  }
}
async function submit(kind, blob, manifest) {
  if (
    !(await confirmStep(
      "Create test draft",
      `${kind} · ${fmt(blob.length)} bytes\n${manifest.sha256}\nReview and approval are separate.`,
      "Create draft",
    ))
  )
    return;
  const t = await draftPackage(vessel_id, config_id, kind, blob, manifest);
  notice(`Draft #${t.id} saved. Review it in Operations → Transfers.`);
  await pump();
}
async function boot() {
  user = await signIn(true);
  if (!user) return;
  const v = (await api("/vessels")).vessels;
  if (!v.some((b) => b.vessel_id === vessel_id))
    throw Error("This account is not assigned to the demo vessel.");
  const response = await fetch("/sim/cartridge.json", { cache: "no-store" });
  if (!response.ok) throw Error("No local sailing cartridge is installed.");
  data = await response.json();
  if ((await sha256(bytes(data.batch.regional))) !== data.meta.sha256)
    throw Error("Invalid BD02 package.");
  sim = await engine(bytes(data.wasm));
  dom();
  constants = { ...data.batch.config, pivot: data.renderer.pivot };
  scene = renderer(
    $("#scene"),
    constants,
    data.renderer.array,
    data.renderer.windHead,
    data.renderer.atlas,
  );
  launch();
  const relaunch = async () => {
    const resume = running;
    pause();
    await exchange;
    launch();
    notice("");
    await heartbeat();
    if (resume) start();
  };
  $("#weather").onsubmit = perform(relaunch);
  $("#restart").onclick = perform(relaunch);
  $("#site").onchange = perform(async () => {
    setWeather();
    await relaunch();
  });
  $("#advance").onclick = perform(async () => {
    advance(5);
    await heartbeat();
  });
  $("#wind").onclick = perform(async () => {
    await pump([sample()]);
    notice("Wind recorded at the device.");
  });
  $("#step").onclick = perform(async () => {
    probeLinks();
    await pump();
  });
  for (const field of ["#path", "#catm-ready", "#lora-ready", "#nav-lights"])
    $(field).onchange = perform(async () => {
      await heartbeat();
    });
  $("#observation").onsubmit = perform(async (f) => {
    const { name, value, unit, uncertainty } = Object.fromEntries(
      new FormData(f),
    );
    if (!unit.trim()) throw Error("Provide measurement units.");
    await pump([
      sample({
        name,
        unit,
        value: Number(value),
        uncertainty: Number(uncertainty),
      }),
    ]);
    notice("Measurement recorded by the device. Review status in the journal.");
  });
  for (const [id, changes] of Object.entries({
    healthy: { healthy: true },
    failed: { healthy: false },
    overload: { helm_fault: true },
    reboot: { restart: true },
  })) {
    $("#" + id).onclick = perform(async () => {
      await pump([], changes);
      await heartbeat();
    });
  }
  $("#auto").onclick = perform(async () => {
    running ? pause() : start();
  });
  $("#base").onclick = perform(async () => {
    const {
      sha256,
      bytes: length,
      reference,
      reach,
      sourceSha256,
      revision,
      valid_from,
      valid_to,
      crc32,
    } = data.meta;
    await submit("map", bytes(data.batch.regional), {
      sha256,
      bytes: length,
      datum: reference,
      reach_id: reach,
      source_sha256: sourceSha256,
      revision,
      valid_from,
      valid_to,
      crc32,
    });
  });
  if ($("#closure"))
    $("#closure").onclick = perform(async () =>
      submit("map", bytes(data.review.blob), data.review.metadata),
    );
  $("#level").onclick = perform(async () => {
    if (!edge?.map?.eligible)
      throw Error("Install a matching time-valid reviewed reach first.");
    const { sha256: base_sha256, reach_id, datum } = edge.map;
    const metadata = {
      config_id,
      base_sha256,
      reach_id,
      datum,
      station: "demo-station",
      agency: "USGS",
      utc_s: now(),
      level_mm: 150,
      conversion_mm: 0,
      uncertainty_mm: 50,
    };
    if (
      !(await confirmStep(
        "Synthetic level",
        `Demonstration only. No live gauge transfer.\n${JSON.stringify(metadata)}`,
        "Create draft",
      ))
    )
      return;
    const t = await post("/tasks", {
      kind: "level",
      vessel_id,
      expires_utc: now() + 120,
      sha256: "",
      metadata,
    });
    notice(`Level draft #${t.id} is ready for review.`);
    await pump();
  });
  $("#ota").onclick = perform(async () => {
    baseline = await sha256(encode("SC-01 simulation factory image v1"));
    const running = edge.running,
      version = running.version + 1;
    const image = new Uint8Array(49152);
    image.set(
      encode(`Synthetic boot exercise v${version}. Inert test bytes only.`),
    );
    const manifest = {
      sha256: await sha256(image),
      bytes: image.length,
      serial: vessel_id,
      hardware: "VC1-U575",
      baseline_sha256: running.sha256,
      version,
      model: "VC1",
      release: String(version),
      campaign: "demo-" + version,
      dependency_sha256: baseline,
      recovery_sha256: baseline,
      slot: 1 - running.slot,
    };
    await submit("ota", image, manifest);
  });
  await pump();
  await heartbeat();
  requestAnimationFrame(tick);
  if (new URLSearchParams(location.search).get("paused") !== "1") start();
}
if (!navigator.locks)
  stop(Error("This simulator requires Web Locks on loopback."));
else
  navigator.locks
    .request("blue-dog-sc01", { ifAvailable: true }, async (lock) => {
      if (!lock)
        throw Error(
          "The vessel already runs in another tab. Use Operations or close the other simulator first.",
        );
      await boot();
      if (user)
        await new Promise((resolve) =>
          addEventListener("pagehide", resolve, { once: true }),
        );
    })
    .catch(stop);
