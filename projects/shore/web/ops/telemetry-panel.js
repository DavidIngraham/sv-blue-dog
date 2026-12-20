// Private, delivered pose observations only. The chart and simulator cannot
// supply this renderer with a target angle or a ground-truth animation frame.
import { $, now, utc } from "../common.js";
import { platform } from "../station.js";
const finite = Number.isFinite;
const safe = (m) => Number.isSafeInteger(m) && m >= 0;
const sign = (n, p = 1) => {
  if (!finite(n)) return "—";
  const v = Number(n.toFixed(p));
  return (v > 0 ? "+" : "") + v.toFixed(p).replace("-", "−");
};
const angle = (n) =>
  finite(n)
    ? sign((n * 180) / Math.PI, Math.abs(n) > 1.745 ? 0 : 1) + "°"
    : "—";
const compass = (n) =>
  finite(n) ? String(Math.round(n) % 360).padStart(3, "0") + "°" : "—";
const mrad = (n, max) =>
  Number.isSafeInteger(n) && Math.abs(n) <= max ? n / 1000 : null;
const key = (e) =>
  JSON.stringify([e.vessel_id, e.config_id, e.source_id, e.clock_id, e.epoch]);
// Frozen poses may share a UTC second. When the same source delivers an
// older backlog later, its higher database row ID cannot supersede new data.
export function newest(records) {
  // Select the latest sample for each publisher before comparing publishers.
  // Interleaved sequence numbers are only meaningful inside one epoch.
  const heads = new Map();
  for (const row of records) {
    const stream = key(row),
      prior = heads.get(stream);
    if (
      !prior ||
      row.utc_s > prior.utc_s ||
      (row.utc_s === prior.utc_s &&
        (row.seq > prior.seq || (row.seq === prior.seq && row.id > prior.id)))
    )
      heads.set(stream, row);
  }
  return [...heads.values()].sort(
    (a, b) => b.utc_s - a.utc_s || b.id - a.id,
  )[0];
}
const mappings = new Map([
  ["Latched steering overload", "Helm"],
  ["Helm", "Helm"],
  ["Wind sensor", "Wind sensor"],
  ["Leak", "Leak"],
  ["Ingress", "Leak"],
  ["Detector", "Leak"],
  ["Cat-M", "Cat-M"],
]);

// Validate the optional extension independently of the rest of blue.status.v1.
// A null sensor never inherits another report. Speed or setpoints cannot stand
// in for actual position feedback. Only the matching physical fit is drawn.
function decode(e, model) {
  const p = e.payload,
    q = p?.pose;
  if (
    e.config_id !== model ||
    e.schema !== "blue.status.v1" ||
    !q ||
    q.v !== 1 ||
    ![q.ms, q.nav, q.hms].every(safe) ||
    q.nav > q.ms ||
    q.hms > q.ms
  )
    return null;
  const heading = p.heading_deg;
  const valid =
    p.position_valid === true &&
    q.ms - q.nav <= 300 &&
    finite(heading) &&
    heading >= 0 &&
    heading < 360 &&
    finite(p.heel_deg) &&
    Math.abs(p.heel_deg) <= 180 &&
    mrad(q.p, 1571) !== null;
  const heave =
    valid &&
    q.hms >= 6000 &&
    q.ms - q.hms <= 150 &&
    Number.isInteger(q.h) &&
    q.h >= -2147483648 &&
    q.h <= 2147483647
      ? q.h / 1000
      : null;
  const causes = Array.isArray(p.faults) ? p.faults.map(String) : null;
  if (causes && p.recovery === true && !causes.includes("Recovery"))
    causes.push("Recovery");
  if (causes && p.emergency === true && !causes.includes("Emergency"))
    causes.push("Emergency");
  return {
    vessel: e.vessel_id,
    model,
    valid,
    ms: q.ms,
    heading: valid ? heading : null,
    roll: valid ? (p.heel_deg * Math.PI) / 180 : null,
    pitch: valid ? mrad(q.p, 1571) : null,
    wing: valid ? mrad(q.w, 3150) : null,
    rudder: valid ? mrad(q.r, 1000) : null,
    heave,
    navLights: typeof q.l === "boolean" ? q.l : null,
    causes,
    faults: causes?.map((name) => mappings.get(name) || name) ?? null,
    heaveAt: q.hms,
    navAt: q.nav,
    source: e.source_id,
  };
}

function sample(rows, vessel, model) {
  const e = rows.at(-1);
  if (!e || e.vessel_id !== vessel) return { reason: "Awaiting report" };
  const d = decode(e, model);
  if (!d)
    return {
      reason: e.config_id === model ? "Pose unavailable" : "No matching model",
    };
  const stream = key(e),
    seen = new Map();
  for (const record of rows) {
    if (key(record) !== stream || record.utc_s > e.utc_s) continue;
    const point = decode(record, model);
    if (!point || point.ms > d.ms) continue;
    // Repeated heartbeats can add a fault but cannot re-date a sensor.
    const at = record.utc_s;
    const prior = seen.get(point.ms);
    if (!prior || prior.at > at)
      seen.set(point.ms, { at, value: point.heave, ms: point.ms });
  }
  const at = seen.get(d.ms).at;
  const held = at < e.utc_s || Number(e.payload.heartbeat_utc) > at;
  const points = [...seen.values()].filter(
    (p) => p.at >= at - 30 && p.at <= at,
  );
  return {
    d,
    at,
    held,
    points,
    heartbeat: e.payload.heartbeat_utc ?? e.utc_s,
    seq: e.seq,
  };
}

function history(events, display) {
  const values = events.filter((p) => p.at >= display - 30 && p.at <= display);
  const max = Math.max(
    0.2,
    ...values.filter((p) => finite(p.value)).map((p) => Math.abs(p.value)),
  );
  let path = "",
    dots = "",
    last,
    count = 0;
  for (const p of values.sort((a, b) => a.ms - b.ms)) {
    if (!finite(p.value)) {
      last = null;
      continue;
    }
    count++;
    const x = (3 + 154 * (1 - (display - p.at) / 30)).toFixed(1),
      y = (16 - (p.value / max) * 13).toFixed(1);
    // Do not join disconnected LoRa samples or bridge out-of-order records.
    const join =
      last && p.at >= last.at && p.at - last.at <= 1 && p.ms - last.ms <= 1550;
    path += (join ? "L" : "M") + x + " " + y;
    dots += `<circle cx="${x}" cy="${y}" r="1.5" fill="currentColor"/>`;
    last = p;
  }
  const svg = `<path d="M2 16H160 M3 4V28 M54 4V28 M105 4V28 M157 4V28" fill="none" stroke="#39556b"/><path d="${path}" fill="none" stroke="currentColor" stroke-width="1.6"/>${dots}`;
  return { svg, max, count };
}
const button = (name, title, path) =>
  `<button type="button" class="pose-${name}" aria-label="${title}" title="${title}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="${path}"/></svg></button>`;
const layout = `<div class="rx-stage">
 <canvas class="rx-vessel" tabindex="0" aria-label="Received 3D pose" title="Drag to orbit, scroll to zoom. Home resets view."></canvas>
 <strong class="rx-mode"></strong><span class="rx-lights"></span>
 <span class="rx-message">Awaiting report</span><span class="rx-alarms"></span>
 <div class="rx-controls">
 ${button("under", "Inspect underside", "M3 6l2 5 7 2 7-2 2-5-9 2ZM12 22v-6m-4 4 4-4 4 4")}
 ${button("expand", "Expand received vessel", "M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6")}
 </div></div>
 <div class="rx-heave"><div><small>Heave est</small><output>—</output></div><svg viewBox="0 0 160 32" preserveAspectRatio="none" aria-label="30 s estimated heave"></svg><small>30 s</small></div>
 <div class="rx-angles"></div>
 <div class="rx-origin"></div>`;
const hints = [
  ["HDG", "Received true heading clockwise from north."],
  ["Roll", "Estimated attitude, positive starboard down."],
  ["Pitch", "Estimated attitude, positive bow up."],
  [
    "Wing",
    "Reported wing feedback estimate. Positive counterclockwise from above.",
  ],
  [
    "Rudder",
    "Reported rudder feedback estimate. Positive counterclockwise from above.",
  ],
];

export function posePanel(root, vessel, demo) {
  root.innerHTML = layout;
  const get = (selector) => $(selector, root);
  const canvas = get("canvas"),
    message = get(".rx-message"),
    under = get(".pose-under"),
    expand = get(".pose-expand");
  let renderer,
    dead = false,
    view = null,
    live = true,
    underneath = false,
    records = null,
    clock = null,
    replay = false;
  function draw() {
    if (dead || !root.isConnected) return;
    const display = clock ?? now(),
      reason = live ? view?.reason || "" : "Replay only";
    const { d, at, held, points, seq } = view || {};
    const age = display - at;
    const stale = !safe(age) || age > 120;
    const present = live && !stale && !!d;
    const usable = present && d.valid;
    const blocked = !live
      ? "Pose hidden in replay"
      : !d
        ? reason || "Awaiting report"
        : age < 0
          ? "Clock ahead"
          : stale
            ? "Stale pose"
            : !usable
              ? "Invalid attitude"
              : !renderer
                ? "3D unavailable"
                : "";
    const payload = usable ? d : { vessel, valid: false };
    const outcome = renderer?.draw(payload);
    const hidden = !!blocked || !!outcome?.absent;
    canvas.hidden = hidden;
    message.hidden = !hidden;
    message.textContent = blocked || "3D unavailable";
    message.title = !live
      ? "Live report hidden. Historical station receipt times are unavailable."
      : message.textContent;
    under.disabled = hidden;
    const state = !live
      ? "Replay"
      : !d
        ? "No pose"
        : stale
          ? "Stale"
          : held
            ? "Held"
            : age > 10
              ? "Last fix"
              : "RX";
    const status = get(".rx-mode");
    status.textContent =
      (replay ? "Replay · " : demo ? "Sim · " : "") +
      state +
      (live && d && age >= 0 ? " · " + (age === 0 ? "<1" : age) + "s" : "");
    status.title =
      live && d
        ? `${d.source} · observation ${utc(at)} UTC · frame ${d.ms} ms since boot. Age uses whole station UTC seconds. Heading age at capture ${d.ms - d.navAt} ms.`
        : "No current pose";
    const light = get(".rx-lights");
    light.textContent =
      (demo ? "Sim nav " : "Nav ") +
      (present && d.navLights !== null ? (d.navLights ? "on" : "off") : "?");
    light.classList.toggle("lit", present && d.navLights === true);
    light.title =
      (demo
        ? "Synthetic demo indication only. No installed light feedback. "
        : "Received group indication. ") +
      "Port, starboard and stern symbols are references only. No reported bit means unknown.";
    const alarms = get(".rx-alarms"),
      faults = present ? d.faults : null;
    alarms.textContent = faults?.length
      ? d.causes
          .map((f) => (f === "Latched steering overload" ? "Helm latched" : f))
          .join(" · ")
      : faults
        ? "Clear"
        : "Faults ?";
    alarms.classList.toggle("active", !!faults?.length);
    alarms.title =
      (faults?.length ? d.causes.join(" · ") : "Reported faults") +
      ". Locations indicate associated components only. A detector indication does not confirm flooding." +
      (outcome?.unlocated?.length
        ? " Unlocated " + outcome.unlocated.join(", ")
        : "");
    const indicator = get(".rx-heave");
    get("output").textContent = sign(usable ? d.heave : null, 2) + " m";
    const trace = history(present ? points : [], display);
    get(".rx-heave svg").innerHTML = trace.svg;
    indicator.title = `Estimate at centre of gravity, positive up. Zero line, ±${trace.max.toFixed(2)} m, ${trace.count} observations in 30 s.${usable && finite(d.heave) ? " Sample " + (d.ms - d.heaveAt) + " ms old at capture, " + age + " s since report." : " Missing observations remain blank."}`;
    const values = usable
      ? [
          compass(d.heading),
          angle(d.roll),
          angle(d.pitch),
          angle(d.wing),
          angle(d.rudder),
        ]
      : [];
    get(".rx-angles").innerHTML = hints
      .map(
        ([k, tip], i) =>
          `<div title="${tip}"><small>${k}</small><b>${values[i] ?? "—"}</b></div>`,
      )
      .join("");
    const source = get(".rx-origin");
    source.textContent =
      live && d
        ? "T+" +
          (d.ms / 1000).toFixed(2) +
          " s · " +
          utc(at).slice(11) +
          " UTC · " +
          d.source
        : vessel;
    source.title = status.title;
    root.dataset.mode = state;
    root.dataset.vessel = vessel;
    root.dataset.frame = present ? String(d.ms) : "";
    root.dataset.samples = String(trace.count);
    root.dataset.sequence = present ? String(seq) : "";
    root.dataset.mapped = (faults || [])
      .filter(
        (f) => outcome && !outcome.absent && !outcome.unlocated.includes(f),
      )
      .join("|");
  }

  function configure() {
    if (dead || renderer || !globalThis.poseGeometry || !globalThis.poseView)
      return;
    renderer = globalThis.poseView(globalThis.poseGeometry, canvas);
    if (records) view = sample(records, vessel, globalThis.poseGeometry.model);
    draw();
  }
  // Load only after authenticated station access. The public map never imports
  // the model or the private observation module.
  Promise.all([platform ? import("../pose-platform.js") : import("../pose-geometry.js"), import("../pose.js")])
    .then(configure)
    .catch(() => {
      if (dead) return;
      message.hidden = false;
      message.textContent = "Model unavailable";
    });
  under.onclick = () => {
    underneath = !underneath;
    if (underneath) renderer?.underside();
    else renderer?.reset();
    under.setAttribute("aria-pressed", String(underneath));
    under.title = underneath ? "Reset viewing angle" : "Inspect underside";
  };
  expand.onclick = () => {
    const open = root.classList.toggle("rx-wide");
    document.body.classList.toggle("large-pose", open);
    expand.setAttribute("aria-pressed", String(open));
    expand.title = open ? "Compact instrument" : "Expand received vessel";
    expand.setAttribute("aria-label", expand.title);
  };
  draw();
  return {
    reports(data, timing = {}) {
      clock = timing.clock ?? null;
      replay = !!timing.historical;
      if (dead || !live) return;
      records = data;
      if (renderer)
        view = sample(records, vessel, globalThis.poseGeometry.model);
      draw();
    },
    refresh: draw,
    mode(current) {
      if (live === current) return;
      live = current;
      records = null;
      view = null;
      draw();
    },
    dispose() {
      document.body.classList.remove("large-pose");
      dead = true;
      renderer?.dispose();
      renderer = null;
      view = null;
      records = null;
      root.replaceChildren();
    },
  };
}
