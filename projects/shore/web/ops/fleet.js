// Delivered vessel state and reviewed intent share one station boundary on both hosts.
// The simulator adapter receives a focus identifier but no navigation writes or
// operational stores. All chart and inspector inputs arrive through snapshots.
import { fleet as call } from "../station.js";
import { posePanel } from "./telemetry-panel.js";
import { mountPlotter } from "./plotter.js";
import { science } from "../science.js";
import { clockPanel } from "./simulator.js";
import { serviceCard } from "./service.js";
import { esc, fmt } from "../common.js";

import {
  $,
  $$,
  icon,
  pad,
  hdg,
  clock,
  name,
  number,
  fleet,
  chart,
  plotter,
  state,
  current,
  local,
  degrees,
  validLocation,
  geoPosition,
  reported,
  historyOf,
  age,
  published,
  notify,
  vessel,
  ledger,
  showInspector,
  focusBoat,
  timeline,
  seek,
  startClock,
  initDeck,
  activateChart,
  restorePanels,
} from "./deck.js";
const uuid = () => crypto.randomUUID();
const title = (s) => s?.[0]?.toUpperCase() + s?.slice(1);
let session,
  key,
  options,
  simDock,
  telemetry,
  poseRoot,
  active = true,
  asked = 0,
  reading = false,
  repeat = false,
  working = false,
  initialFit = true;
const located = new Set();
const getObj = () =>
  state.draft || state.objects.find((o) => o.id === state.selected);
const waypoint = (a) =>
  Array.isArray(a) && validLocation([a[1], a[0]])
    ? local([a[1], a[0]])
    : geoPosition(a);

// Source records can be held or backfilled. The service orders and cuts them
// by both capture and delivery time. Never join across an epoch or lost fixes.
const stamp = (e) => [e.config_id, e.source_id, e.clock_id, e.epoch].join("|");
function object(row) {
  const kind = title(row.kind);
  return {
    id: row.id,
    name: row.name,
    kind,
    points: (row.points || []).map(local),
    rev: row.rev,
    radius: row.radius_m,
    refs: row.refs || [],
    archived: !!row.archived,
  };
}
function vesselReport(row, i) {
  const at = published();
  const sample = row.status;
  const p = sample?.payload || {};
  const history = (row.history || []).filter(
    (e) =>
      e.utc_s <= at &&
      e.vessel_id === row.id &&
      sample &&
      stamp(e) === stamp(sample),
  );
  if (
    sample &&
    sample.utc_s <= at &&
    !history.some((e) => e.seq === sample.seq)
  )
    history.push(sample);
  const path = [],
    breaks = new Set();
  let prior = null;
  for (const e of history) {
    const f = e.payload;
    const point =
      f.position_valid === true && f.datum === "WGS84" && geoPosition(f);
    if (!point) {
      prior = null;
      continue;
    }
    if (!prior || e.utc_s - prior.utc_s > 30) breaks.add(path.length);
    path.push(point);
    prior = e;
  }
  const elapsed = (t) => (Number.isSafeInteger(t) && at >= t ? at - t : null);
  const delta = elapsed(sample?.utc_s);
  const heartbeat =
    p.heartbeat_utc > sample?.utc_s ? elapsed(p.heartbeat_utc) : null;
  const low =
    p.low_energy === true && p.emergency === false && p.recovery === false;
  const stale = delta === null || delta > (low ? 600 : 120);
  const valid =
    !stale &&
    delta <= 120 &&
    p.position_valid === true &&
    p.datum === "WGS84" &&
    geoPosition(p);
  const windAge = elapsed(p.wind_utc);
  const courseAge = elapsed(p.course_utc);
  const wind =
    valid &&
    windAge !== null &&
    windAge <= 120 &&
    number(p.wind_mps) &&
    p.wind_mps >= 0 &&
    number(p.wind_from_deg)
      ? [p.wind_from_deg, p.wind_mps]
      : null;
  const heading = valid && number(p.heading_deg) ? p.heading_deg : null;
  const course =
    valid && courseAge !== null && courseAge <= 120 && number(p.course_deg)
      ? p.course_deg
      : null;
  const speed = valid && number(p.speed_mps) ? p.speed_mps : null;
  const tasks = (row.tasks || [])
    .filter((t) => t.kind === "command" && t.issued_utc <= at)
    .sort((a, b) => a.issued_utc - b.issued_utc || a.id - b.id);
  const route =
    valid && Array.isArray(p.route)
      ? p.route.map(waypoint).filter(Boolean)
      : [];
  const goalPoint = geoPosition(p.goal);
  const guidance =
    valid &&
    !p.trial_ended &&
    !["hold", "interrupted", "expired", "rejected", "complete"].includes(
      p.goal_state,
    );
  const target = guidance && (waypoint(p.leg_target) || goalPoint);
  const start = guidance && waypoint(p.leg_start);
  const task = p.task_id == null ? null : tasks.find((q) => q.id === p.task_id);
  const radius = p.goal?.radius_m ?? task?.metadata?.args?.radius_m;
  const loiter =
    guidance &&
    p.goal_state !== "return" &&
    number(radius) &&
    radius > 0 &&
    goalPoint;
  const faults = Array.isArray(p.faults)
    ? p.faults.filter((f) => typeof f === "string")
    : [];
  if (p.emergency === true) faults.push("Emergency");
  if (p.recovery === true) faults.push("Recovery");
  const label = row.label || name(row.id);
  const faultMeaning = (f) =>
    f === "BD02 14"
      ? "Stale input · no approved drift leg"
      : f === "BD02 13"
        ? "Position unavailable"
        : f;
  const phase = typeof p.goal_state === "string" ? p.goal_state : "";
  const caption =
    p.terminal === "await_team" || p.mode === "Retrieve"
      ? "Retrieval"
      : p.trial_ended
        ? phase || (p.mode === "Finish" ? "Home" : "Ended")
        : phase;
  return {
    id: row.id,
    name: name(row.id),
    caption: label,
    age: delta,
    heartbeat,
    heading,
    course,
    speed,
    windAge,
    courseAge,
    wind,
    mode: p.trial_ended
      ? caption
      : stale
        ? sample
          ? "Stale"
          : "Awaiting"
        : caption || p.mode || "Unknown",
    charge: p.usable_wh,
    reserve: p.reserve_wh,
    link: p.path === "LTE" ? "Cat-M" : p.path || "—",
    stale,
    history,
    path,
    breaks,
    target: target || null,
    leg: start && target ? [start, target] : null,
    route,
    goal: loiter
      ? { kind: "Loiter", name: "Loiter", radius, points: [goalPoint] }
      : null,
    arrived: [
      "arrived",
      "loiter",
      "loitering",
      "complete",
      "completed",
    ].includes(caption.toLowerCase()),
    mission: caption || p.control || p.mode || "No active leg",
    sample,
    tasks,
    task,
    valid: !!valid,
    faults: faults.map(faultMeaning),
    label: [i % 3 === 1 ? 24 : -22, i % 2 ? 36 : -34],
  };
}
function blocked(v) {
  return (
    !v?.valid ||
    !state.connected ||
    !!state.back ||
    v.faults.length > 0 ||
    v.sample.payload.trial_ended === true
  );
}
function dial(d) {
  let ticks = "",
    c = 117,
    r = 86;
  const a = (n, len) => [
    c + Math.sin((n * Math.PI) / 180) * len,
    98 - Math.cos((n * Math.PI) / 180) * len,
  ];
  for (let i = 0; i < 360; i += 5) {
    let p = a(i, i % 30 === 0 ? r - 10 : r - 4),
      q = a(i, r);
    ticks += `<path d="M${p}L${q}" stroke="${i % 30 === 0 ? "#a1bac7" : "#4a6676"}" stroke-width="${i % 30 === 0 ? 1.8 : 1}"/>`;
    if (i % 90 === 0) {
      let [x, y] = a(i, r - 21);
      ticks += `<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="12" fill="${i ? "#93a9bc" : "#fff"}">${["N", "E", "S", "W"][i / 90]}</text>`;
    }
  }
  const direction = (deg, path) =>
    Number.isFinite(deg)
      ? `<g transform="rotate(${deg} 117 98)">${path}</g>`
      : "";
  return `<div class="instrument" tabindex="0" data-tip="Degrees true. Cyan course over ground, white bow heading, gold objective. Pink arrow points in from the received true wind source."><svg viewBox="0 0 234 196">
 <circle cx="117" cy="98" r="89" fill="#0b1924" stroke="#2c4555"/>
 <circle cx="117" cy="98" r="52" fill="#102531" stroke="#345065"/>
 ${ticks}
 ${direction(d.cog, '<path d="M117 4 110 20 117 16 124 20Z" fill="#55e5e3"/><path d="M117 17V45" stroke="#55e5e3" stroke-width="2"/>')}
 ${direction(d.heading, '<path d="M112 12 117 5 122 12M117 7V17" stroke="#fbfcff" fill="none" stroke-width="1.7"/>')}
 ${direction(d.brg, '<path d="M117 4l5 6-5 6-5-6Z" stroke="#ffde91" fill="#5b481d" stroke-width="1.5"/>')}
 ${direction(d.twd, '<path d="M117 0V22m-5-6 5 7 5-7" stroke="#ffadc6" fill="none" stroke-width="1.8"/>')}
 </svg><div class="dial-label"><small>COG</small><span class="num">${plotter.bearing(d.cog)}</span><b data-tip="Speed over ground">${plotter.speed(d.sog)} <span class="units">${plotter.units}</span></b></div></div>`;
}
function bounds(o) {
  const n = o.points.length;
  let area = 0,
    len = 0;
  for (let i = 0; i < n; i++) {
    const p = o.points[i],
      q = o.points[(i + 1) % n];
    area += p[0] * q[1] - p[1] * q[0];
    if (i + 1 < n) len += Math.hypot(p[0] - q[0], p[1] - q[1]);
  }
  return { n, area: Math.abs(area) / 2, len };
}
function valid(o) {
  const { n, area, len } = bounds(o);
  return o.kind === "Zone" || o.kind === "Hazard"
    ? area > 20
    : o.kind === "Transect"
      ? len > 1
      : n > 0;
}
function clearDraft() {
  state.review = null;
  $("#pick-boat").hidden = true;
  state.outcome = null;
  state.action = null;
  state.pin = null;
  state.editingMission = null;
  state.showTools = false;
  state.selected = null;
  state.draft = null;
  state.choosing = false;
}
function openObject(id) {
  clearDraft();
  state.selected = id;
  const p = getObj()?.points?.[0];
  if (p) chart.navigate("focus", p);
  document.body.classList.remove("mobile-fleet");
  showInspector();
  render();
}
function draft(kind) {
  if (state.back || !state.connected || working) return;
  clearDraft();
  const prefix = kind[0];
  state.draft = {
    kind,
    id: prefix + "-" + uuid(),
    rev: 0,
    name:
      kind === "Loiter"
        ? "Loiter here"
        : kind + " " + pad(state.objects.length + 1),
    points: [],
    radius: 45,
    dwell: 120,
  };
  showInspector();
  render();
}
function putPoint(p) {
  const d = state.draft;
  if (!d || state.review || state.back) return;
  if (["Loiter", "Site", "Objective"].includes(d.kind)) d.points = [p];
  else d.points.push(p);
  render();
}

const locked = () => working || state.back > 0 || !state.connected;
const muted = (condition) => (condition ? "disabled" : "");
const cap = (label, value, tip = "") =>
  `<div data-tip="${esc(tip)}"><small>${esc(label)}</small><b class="num">${esc(value)}</b></div>`;
function receipt(t) {
  const meta = t.metadata || {};
  return `<div class="receipt" data-task="${esc(t.id)}" data-tip="${esc(t.detail || "No receipt")} · ${esc(t.vessel_id)} · #${esc(t.id)}"><time>${clock(t.issued_utc)}</time><span>#${esc(t.id)} ${esc(meta.command || t.kind)}</span><b class="${["applied", "arrived"].includes(t.state) ? "good" : "amber"}">${esc(t.state)}</b></div>`;
}
// Last received fixes only. No radio interception, extrapolation or CPA.
function nearest(v) {
  if (!v.valid || !state.connected || !reported(v)) return "";
  const [x, y] = reported(v);
  const point = fleet
    .filter((q) => q !== v && q.valid && reported(q))
    .map((q) => ({ q, m: Math.hypot(reported(q)[0] - x, reported(q)[1] - y) }))
    .sort((a, b) => a.m - b.m)[0];
  if (!point) return "";
  const { q, m } = point;
  return `<div class="row nearest" data-tip="Separation between the two latest valid reports, ages ${age(v)} and ${age(q)}. Ground positions may be asynchronous. No collision prediction."><small>Nearest report</small><b class="num">${esc(q.name)} · ${m > 1000 ? (m / 1000).toFixed(2) + " km" : Math.round(m) + " m"}</b><em>${age(q)}</em></div>`;
}
function readout(v) {
  const d = plotter.instrument(v),
    p = v.sample?.payload || {},
    alarms = v.faults;
  const available = number(v.charge) && number(v.reserve);
  const fraction =
    available && v.charge > 0 ? Math.min(1, v.reserve / v.charge) : 0;
  const tasks = v.tasks.slice(-8).reverse();
  return `<div class="section readout-block">
 ${state.dial ? dial(d) : ""}
 ${plotter.on("data") ? plotter.details(d) : `<div class="reading">${cap("Wind", plotter.speed(d.tws) + " " + plotter.units)}${cap("COG", plotter.bearing(d.cog))}${cap("Solar", fmt(p.solar_w, 1) + " W")}</div>`}
 ${nearest(v)}
 <div class="row power"><small>Energy · Wh</small><b class="num">${fmt(v.charge, 1)}</b></div>
 <div class="energy" data-tip="Amber indicates the reserve share of reported usable energy. This is not battery state of charge.">${available ? Array.from({ length: 30 }, (_, i) => `<i class="${i < 30 * fraction ? "reserved" : ""}"></i>`).join("") : ""}</div>
 <div class="row"><em>Reserve ${fmt(v.reserve, 1)} Wh</em><em>Solar ${fmt(p.solar_w, 1)} W</em></div>
 </div>
 <section class="section metadata">
 <div class="row"><small>${esc(v.link)} · ${esc(p.link_mode || "—")}</small><em>${esc(p.link_reason || "")}</em></div>
 <div class="row"><em>${esc(v.sample?.config_id || "—")}</em><em data-tip="${esc(p.chart_sha256 || "Chart digest unavailable")}">Active chart ${esc(p.chart_revision ?? "—")}</em></div>
 <div class="row" data-tip="${esc(p.installed_sha256 || "Journal package not reported")}"><em>Installed package</em><em>${p.installed_revision ? "r" + esc(p.installed_revision) : "—"}</em></div>
 <div class="row" data-tip="${esc(p.level_digest || "No verified level digest in this report")}"><em>Active level · ${p.gauge_qualified === true ? "qualified" : p.gauge_qualified === false ? "unconfirmed" : "—"}</em><em>${p.level_utc ? clock(p.level_utc) + " UTC" : "—"}</em></div>
 <div class="row" data-tip="Journal receipt only. This does not establish that guidance uses the new level."><em>Installed level</em><em>${p.installed_level_utc ? clock(p.installed_level_utc) + " UTC" : "—"}</em></div>
 <div class="row"><em>Return ${fmt(p.return_wh, 1)} Wh</em><em>Depth ${fmt(p.depth_m, 1)} m</em></div>
 ${alarms.map((f) => `<p class="amber">${esc(f)}</p>`).join("")}
 </section>
 <section class="section receipt-block"><div class="row"><small>${state.back ? "Replay · locked" : "Receipts"}</small><em>Issued · UTC</em></div>
 ${tasks.map(receipt).join("") || "<em>—</em>"}</section>`;
}
function focusView() {
  const v = current();
  if (!v) return '<div class="bar">No assigned vessels</div>';
  const tip = `${v.caption} · ${v.sample?.source_id || "Awaiting report"} · ${clock(v.sample?.utc_s)} UTC`;
  const p = v.sample?.payload || {};
  return `<div class="bar"><button class="readout" data-layer="data" data-tip="Toggle sailing data">${icon("pulse")}Sailing</button><button data-units data-tip="Set speed units"></button><button data-act="dial" aria-pressed="${!!state.dial}" data-tip="Toggle compass">${icon("dial")}</button><div class="flex"></div><button data-act="center" ${muted(!reported(v))} data-tip="Center vessel">${icon("focus")}</button><button data-hide="inspect" data-tip="Collapse inspector">${icon("right")}</button></div>
 <div class="section focus-section" data-focus="${esc(v.id)}">
 <div class="row"><div class="focus-title" data-tip="${esc(tip)}">${vessel(v)}<h1>${esc(v.name)}</h1></div><span class="chip ${v.stale || state.back ? "amber" : ""}">${esc(v.mode)}</span></div>
 <div class="row"><em>${reported(v) ? chart.geo(reported(v)) : "No position"}</em><em class="${v.stale ? "amber" : ""}">${age(v)}</em></div>
 ${p.trial_ended || v.heartbeat !== null ? `<div id="contact-age" class="row amber" data-tip="The last sensor capture is held. Device contact reports link and fault state only."><small>${p.trial_ended ? "Trial ended" : "Held fix"}</small><em>${number(v.heartbeat) ? "Contact · " + (v.heartbeat === 0 ? "&lt;1" : v.heartbeat) + "s" : "No fresh contact"}</em></div>` : ""}
 <div id="telemetry-anchor"></div>
 <div class="row action-label"><small data-tip="${esc(p.guidance || "No delivered guidance")}">${esc(p.control || "Guidance —")}</small><em>${v.task ? "#" + esc(v.task.id) + " · " : ""}${esc(p.goal_state || p.terminal || "")}${number(p.dwell_left_s) && p.goal_state === "loiter" ? " · " + Math.ceil(p.dwell_left_s) + " s → return" : ""}</em></div>
 <div class="quick-actions"><button class="primary" data-act="loiter" ${muted(locked())} data-tip="Choose a loiter destination. Review before sending.">${icon("Loiter")}Loiter</button><button class="outline" data-tool="Objective" ${muted(locked())} data-tip="Set objective on chart">${icon("Site")}Go to</button><button class="outline" data-act="controls" ${muted(locked())} data-tip="Heading, helm, return, hold and abort" aria-label="Commands">···</button></div>
 </div>
 ${serviceCard(v, published(), { connected: state.connected, replay: !!state.back }, !!state.showService)}
 ${readout(v)}`;
}

const pin = (q) => ({ id: q.id, rev: q.rev });
const sameRef = (a, b) => a && b && a.id === b.id && a.rev === b.rev;
function mission(refs = []) {
  clearDraft();
  state.editingMission = {
    id: "M-" + uuid(),
    kind: "Mission",
    points: [],
    name: "Mission " + pad(state.objects.length + 1),
    refs,
    rev: 0,
  };
  showInspector();
  render();
}
function missionView() {
  const m = state.editingMission;
  return `${bar("Mission")}<section class="section"><input aria-label="Mission name" id="object-name" maxlength="45" value="${esc(m.name)}">
 ${state.objects
   .filter((o) => o.kind !== "Mission")
   .map((o) => {
     const use = m.refs.find((p) => sameRef(p, o));
     return `<button class="list-item ${use ? "assigned" : ""}" data-ref="${esc(o.id)}">${icon(o.kind)}<b>${esc(o.name)}</b><em>r${o.rev}</em>${icon(use ? "check" : "plus")}</button>`;
   })
   .join("")}
 <button class="primary wide" data-act="save" ${muted(!m.refs.length || locked())}>Save mission</button></section>`;
}
async function saveObject() {
  const d = state.editingMission || state.draft;
  if (
    locked() ||
    !d ||
    !d.name.trim() ||
    (!state.editingMission && !valid(d)) ||
    ["Loiter", "Objective"].includes(d.kind)
  )
    return;
  const body = {
    id: d.id,
    kind: d.kind.toLowerCase(),
    name: d.name.trim(),
    base: d.rev,
    points: d.points.map(degrees),
    refs: d.refs || [],
    archived: false,
  };
  await transition(async () => {
    const saved = await call({ op: "save", object: body });
    await reload(true);
    if (d === state.draft || d === state.editingMission) openObject(saved.id);
    notify(saved.name + " · r" + saved.rev + " saved");
  });
}
function disarm() {
  state.review = null;
  state.action = null;
  state.pin = null;
}
async function transition(fn) {
  if (working) return;
  working = true;
  try {
    await fn();
  } catch (e) {
    disarm();
    notify(e.message);
  } finally {
    working = false;
    render();
  }
}
function reviewAction(command, args = {}, refs = [], quick = false) {
  if (locked() || !current()) return;
  const stop = ["hold", "abort"].includes(command);
  const v = current();
  const ids = !blocked(v) || stop ? [v.id] : [];
  state.review = {
    key: uuid(),
    focus: v.id,
    ids,
    ok: [],
    command,
    args,
    refs,
    marks: ["loiter", "objective"].includes(command)
      ? new Map(ids.map((id) => [id, geoPosition(args)]))
      : null,
    placing: null,
    stop,
  };
  if (quick && ids.length) prepare();
  else render();
}
function chooseGoal(o, quick = false, command = null) {
  if (state.back || !o) return;
  const target = o.points[0];
  if (!target) return;
  const [lon_deg, lat_deg] = degrees(target);
  const refs = state.pin ? [pin(state.pin), pin(o)] : o.rev ? [pin(o)] : [];
  const loiter = command === "loiter" || o.kind === "Loiter";
  reviewAction(
    loiter ? "loiter" : "objective",
    {
      lat_deg,
      lon_deg,
      ...(loiter ? { radius_m: o.radius, dwell_s: o.dwell } : {}),
    },
    refs,
    quick,
  );
}
function isCurrent(r) {
  return (
    !state.back &&
    state.connected &&
    state.review === r &&
    r.focus === state.focus &&
    r.refs.every((p) => state.objects.some((o) => sameRef(p, o))) &&
    r.ids.every((id) => fleet.some((v) => v.id === id))
  );
}
function armPoint(r, id) {
  if (r.preview || !r.marks || locked()) return;
  const pick = id || r.ids.find((key) => !r.marks.has(key));
  r.placing = pick || null;
  if (!pick) return;
  const point = r.marks.get(pick) || reported(fleet.find((v) => v.id === pick));
  if (point) chart.navigate("place", point);
  document.body.classList.remove("mobile-info");
  notify("Place · " + name(pick));
}
function placeMark(id, point) {
  const r = state.review;
  if (locked() || !r?.marks || r.preview || !r.ids.includes(id)) return;
  $("#notice").hidden = true;
  r.marks.set(id, point);
  armPoint(r);
  if (!r.placing) showInspector();
  render();
}
function targetPoint(r, id) {
  if (!r.marks?.has(id)) return null;
  const [lon_deg, lat_deg] = degrees(r.marks.get(id));
  return { lon_deg, lat_deg };
}
async function prepare() {
  const r = state.review;
  if (locked() || !r || !r.ids.length || !isCurrent(r)) return;
  const targets = [...r.ids];
  if (r.preview || (r.marks && targets.some((id) => !r.marks.has(id)))) return;
  const args = { ...r.args, ...targetPoint(r, targets[0]) };
  const destinations =
    r.marks && targets.length > 1
      ? Object.fromEntries(targets.map((id) => [id, targetPoint(r, id)]))
      : null;
  await transition(async () => {
    const review = await call({
      op: "review",
      id: r.key,
      targets,
      command: r.command,
      args,
      ...(destinations ? { destinations } : {}),
      refs: r.refs,
    });
    if (
      !isCurrent(r) ||
      review.id !== r.key ||
      targets.join("|") !== r.ids.join("|")
    )
      return;
    r.preview = review;
    if (r.marks && r.ids.length === 1)
      chart.navigate("place", r.marks.get(r.ids[0]));
    r.ok =
      targets.length === 1 && review.results[0]?.state === "ready"
        ? targets
        : [];
  });
}
async function dispatch() {
  const r = state.review,
    p = r?.preview;
  if (locked() || !p || !isCurrent(r) || p.expires_utc <= state.sec) return;
  const ready = p.results.filter((q) => q.state === "ready");
  if (!ready.length || !ready.every((q) => r.ok.includes(q.vessel_id))) return;
  await transition(async () => {
    const answer = await call({ op: "confirm", id: r.key });
    if (state.review === r) {
      clearDraft();
      state.outcome = answer;
    }
    await reload(true);
    notify(
      answer.results.map((q) => name(q.vessel_id) + " · " + q.state).join("  "),
    );
  });
}
function bar(label) {
  return `<div class="bar">${esc(label)}<div class="flex"></div><button data-act="cancel" data-tip="Back to vessel">${icon("close")}</button></div>`;
}
function summary(args) {
  return [
    number(args.lat_deg)
      ? `${args.lat_deg.toFixed(5)}° / ${args.lon_deg.toFixed(5)}°`
      : "",
    number(args.radius_m)
      ? `${args.radius_m} m · ${args.dwell_s} s → return`
      : "",
    number(args.heading_deg) ? hdg(args.heading_deg) : "",
    number(args.rudder_rad) ? args.rudder_rad.toFixed(2) + " rad" : "",
  ]
    .filter(Boolean)
    .join(" · ");
}
function reviewView() {
  const r = state.review,
    p = r.preview;
  const rows =
    p?.results ||
    fleet.map((v) => ({
      vessel_id: v.id,
      state: !r.stop && blocked(v) ? "blocked" : "select",
      detail: v.faults.join(", "),
    }));
  const selected = p ? r.ok : r.ids;
  const ready = rows.filter((q) => q.state === "ready");
  const single = p && r.ids.length === 1;
  const unplaced = !p && r.marks && r.ids.find((id) => !r.marks.has(id));
  const ok = !!(p
    ? isCurrent(r) &&
      p.expires_utc > state.sec &&
      ready.length &&
      ready.every((q) => selected.includes(q.vessel_id))
    : selected.length && !unplaced);
  const title = single
    ? "Send · " + name(r.ids[0])
    : p
      ? "Send · " + ready.length
      : unplaced
        ? "Place · " + name(unplaced)
        : "Review · " + r.ids.length;
  return (
    bar((p ? "Review" : "Assign") + " · " + r.command) +
    `<section class="section"><div class="row"><small>${esc(name(r.focus))}</small><em>${p ? clock(p.expires_utc) + " UTC" : "Recipients"}</em></div>
 <b class="num">${esc(summary(r.marks ? { ...r.args, lat_deg: null, lon_deg: null } : r.args))}</b>
 ${r.refs.map((q) => `<p class="muted">${esc(state.objects.find((o) => o.id === q.id)?.name)} · r${q.rev}</p>`).join("")}
 ${rows
   .map((q) => {
     const v = fleet.find((v) => v.id === q.vessel_id);
     if (!v) return "";
     const on = selected.includes(v.id);
     const dest = q.destination || targetPoint(r, v.id);
     const coords = dest
       ? summary({ lat_deg: dest.lat_deg, lon_deg: dest.lon_deg })
       : "Place on chart";
     const mark =
       r.marks && r.ids.includes(v.id)
         ? `<button class="waypoint ${r.placing === v.id ? "assigned" : ""}" data-place="${esc(v.id)}" ${muted(p || locked())} data-tip="${p ? "Reviewed WGS84 destination" : "Select to place this destination on the chart. Drag the mark to relocate it."}">${icon("Site")}${esc(coords)}</button>`
         : "";
     return `<button class="list-item ${on ? "assigned" : ""}" data-target="${esc(v.id)}" ${muted(working || single || !["ready", "select"].includes(q.state))} data-tip="${esc(q.detail || v.mode)}">${vessel(v)}<b>${esc(v.name)}</b><em>${esc(q.state === "select" ? age(v) : q.state === "ready" && on ? "Reviewed" : q.state)}</em>${icon(on ? "check" : "right")}</button>${mark}${q.state === "rejected" ? `<div class="reason amber">${esc(q.detail)}</div>` : ""}`;
   })
   .join("")}
 ${!p ? '<button class="wide outline" data-act="all">Select eligible</button>' : ""}
 <button class="wide ${r.command === "abort" ? "stop" : "primary"}" data-act="${p ? "dispatch" : "review"}" ${muted(!ok || locked())}>${esc(title)}</button><button class="wide outline" data-act="back">Back</button></section>`
  );
}

function objectView(o) {
  const edit = !!state.draft;
  const quick = ["Loiter", "Objective"].includes(o.kind);
  const title = bar(
    quick ? o.kind : (edit ? (o.rev ? "Edit " : "New ") : "") + o.kind,
  );
  const name = `<section class="section"><div class="row"><small>${quick ? esc(current()?.name || "—") : esc(o.id.slice(0, 10))}</small><em>${o.rev ? "Revision " + o.rev : "Draft"}</em></div>
 ${edit && !quick ? `<input aria-label="Object name" maxlength="48" id="object-name" value="${esc(o.name)}">` : `<h1>${esc(o.name)}</h1>`}
 <div class="row"><em>${o.points.length ? chart.geo(o.points[0]) : "—"}</em></div></section>`;
  if (o.kind === "Mission") {
    return (
      title +
      name +
      `<section class="section"><small>Pinned objects</small>${o.refs
        .map((ref) => {
          const item = state.versions.find((v) => sameRef(v, ref));
          const fresh = state.objects.some((v) => sameRef(v, ref));
          return `<button class="list-item" data-linked="${esc(ref.id)}" ${muted(!fresh)} data-tip="Open referenced revision">${icon(item?.kind || "layers")}<b>${esc(item?.name || "—")}</b><em>${fresh ? "r" + ref.rev : "Revised"}</em>${icon("right")}</button>`;
        })
        .join(
          "",
        )}<button class="outline wide" data-act="revise" ${muted(locked())}>Revise mission</button></section>`
    );
  }
  const enabled = valid(o) && !locked();
  const geometry = bounds(o);
  const point = o.kind === "Site";
  const commit = quick
    ? "Review · " + (current()?.name || "—")
    : "Save " + o.kind.toLowerCase();
  const action = edit
    ? `<button class="primary wide" data-act="${quick ? "quick" : "save"}" ${muted(!enabled || (quick && blocked(current())))}>${esc(commit)}</button><div class="twocol">
 ${quick ? `<button class="outline" data-act="assign" ${muted(!enabled)}>Assign fleet</button>` : '<button class="outline" data-act="undo">Undo point</button>'}
 <button class="outline" data-act="cancel">Cancel</button></div>`
    : `${point ? `<div class="twocol"><button class="primary" data-act="site-loiter" ${muted(!enabled)}>Loiter</button><button class="outline" data-act="assign" ${muted(!enabled)}>Go to</button></div>` : ""}
 <button class="wide outline" data-act="mission" data-tip="Pin this revision in a mission. Only sites and individual transect marks are navigable. Zones and hazards annotate planning and never change onboard chart safety." ${muted(locked())}>${icon("plus")}Add to mission</button>
 <div class="twocol"><button class="outline" data-act="edit" ${muted(locked())}>${icon("edit")}Edit</button><button class="outline" data-act="center">${icon("focus")}Locate</button></div>`;
  const choose = (what, current, values, unit) =>
    `<div class="segment">${values.map((q) => `<button data-${what}="${q}" class="${current === q ? "on" : ""}">${q} ${unit}</button>`).join("")}</div>`;
  const history = state.versions.filter((q) => q.id === o.id && q.rev < o.rev);
  return (
    title +
    name +
    `<section class="section">
 ${state.pin ? `<div class="row"><small>Mission</small><b>${esc(state.pin.name)} · r${state.pin.rev}</b></div>` : ""}
 ${o.kind === "Loiter" ? `<div class="label" data-tip="Requested containment radius. The chart and controller may refuse a goal.">Radius</div>${choose("radius", o.radius, [20, 45, 90, 180], "m")}<div class="label" data-tip="Stay inside the selected radius continuously, then begin a protected return. Leaving the ring resets the timer. The onboard time and energy checks can refuse the goal.">Dwell · continuous → return</div>${choose("dwell", o.dwell, [5, 30, 120, 300], "s")}` : ""}
 ${point || quick ? "" : `<div class="stats">${cap("Vertices", geometry.n)}${o.kind === "Transect" ? cap("Length", fmt(geometry.len, 0) + " m") : cap("Area", fmt(geometry.area / 1e4, 2) + " ha")}</div>`}
 ${action}</section>
 ${geometry.n ? `<section class="section"><small>Coordinates · WGS84</small>${o.points.map((pt, i) => `<div class="coord"><em>${pad(i + 1)}</em><time>${chart.geo(pt)}</time>${!edit && o.kind === "Transect" ? `<button class="mini" data-vertex="${i}" data-tip="Review navigation to this vertex">${icon("Site")}</button>` : ""}</div>`).join("")}</section>` : ""}
 ${
   history.length
     ? `<section class="section"><small>History</small>${history
         .reverse()
         .map((q) => `<div class="row"><em>r${q.rev}</em>${esc(q.name)}</div>`)
         .join("")}</section>`
     : ""
 }`
  );
}
function commandView() {
  const v = current();
  return (
    bar("Commands · " + v.name) +
    `<section class="section">
 <div class="twocol">${["hold", "return", "survey", "abort"].map((q) => `<button class="${q === "abort" ? "stop" : "outline"}" data-order="${q}" ${muted(locked())}>${title(q)}</button>`).join("")}</div>
 <div class="label">True heading<output id="hdg-value">${hdg(v.heading)}</output></div>
 <input type="range" min="0" max="359" value="${Math.round(v.heading || 0) % 360}" aria-label="Desired heading" id="set-heading">
 <button class="outline wide" data-order="heading" ${muted(locked())}>Review heading</button>
 <div class="label">Manual rudder<output id="rud-value">0°</output></div>
 <input type="range" min="-29" max="29" aria-label="Rudder angle" value="0" id="set-rudder">
 <button class="outline wide" data-order="steer" ${muted(locked())}>Review helm</button>
 </section>
 <section class="section"><small>Objective · WGS84</small>
 <div class="twocol"><input type="number" step="any" aria-label="Latitude" id="latitude" placeholder="Latitude"><input type="number" step="any" aria-label="Longitude" id="longitude" placeholder="Longitude"></div>
 <button class="outline wide" data-order="objective" ${muted(locked())}>Review destination</button>
 </section>`
  );
}
// Confirmation can return before the next radio opportunity. Replace
// the initial queue result only with this vessel's matching task receipt.
function disposition(row) {
  const v = fleet.find((b) => b.id === row.vessel_id);
  if (!v) return "";
  const task =
    row.task_id == null
      ? null
      : v.tasks.find((t) => t.id === row.task_id && t.vessel_id === v.id);
  const status = task ?? row;
  const id = row.task_id ? "#" + row.task_id + " · " : "";
  const payload = v.sample?.payload;
  const phase =
    !v.stale && payload?.task_id === row.task_id && task?.state === "applied"
      ? payload.goal_state || payload.mode
      : "";
  return `<div class="row" data-receipt="${esc(v.id)}"><button data-vessel="${esc(v.id)}">${esc(v.name)}</button><em>${esc(id + status.state)}</em></div>
      <div class="reason">${esc(status.detail)}${phase ? " · " + esc(phase) : ""}</div>`;
}
function inspect() {
  if (state.review) return reviewView();
  if (state.action) return commandView();
  if (state.editingMission) return missionView();
  if (state.outcome)
    return (
      bar("Dispatch") +
      `<section class="section">${state.outcome.results.map(disposition).join("")}<button class="outline wide" data-act="cancel">Back to vessel</button></section>`
    );
  return getObj() ? objectView(getObj()) : focusView();
}
// Update text while preserving a deliberate input, keyboard focus, and the
// persistent WebGL canvas. A report may arrive during a map drag or review.
function paintInspector(full) {
  const host = $("#inspect-content");
  const editing = state.draft || state.editingMission || state.action;
  if (!full && editing && !state.review) return;
  const active = document.activeElement;
  const token =
    host.contains(active) && active?.dataset
      ? Object.keys(active.dataset).filter((k) =>
          ["act", "target", "layer", "order"].includes(k),
        )[0]
      : null;
  const y = host.scrollTop;
  const v = current();
  const key = v?.id;
  if (telemetry && poseRoot?.dataset.vessel !== key) {
    telemetry.dispose();
    telemetry = null;
    poseRoot = null;
  }
  host.innerHTML = inspect();
  if (token)
    host
      .querySelector(
        "[data-" + token + '="' + CSS.escape(active.dataset[token]) + '"]',
      )
      ?.focus({ preventScroll: true });
  const anchor = $("#telemetry-anchor");
  if (anchor && v) {
    const priority = { Sailing: ".readout-block", Receipts: ".receipt-block" }[
      state.dock.lead
    ];
    if (priority) anchor.before(host.querySelector(priority));
    if (!poseRoot) {
      poseRoot = document.createElement("section");
      poseRoot.id = "received-vessel";
      poseRoot.ariaLabel = "Reported vessel state";
      anchor.append(poseRoot);
      telemetry = posePanel(poseRoot, v.id, state.demo);
    } else anchor.append(poseRoot);
    telemetry.reports(state.connected ? v.history : [], {
      clock: published(),
      historical: !!state.back,
    });
  }
  host.scrollTop = y;
}
function ticker() {
  const events = fleet
    .flatMap((v) => {
      const e = [];
      if (v.faults.length || (v.stale && v.sample))
        e.push({
          boat: v.id,
          title: v.name + " · " + (v.faults[0] || v.mode),
          at: v.sample?.utc_s,
          alarm: true,
        });
      const last = v.tasks.at(-1);
      if (last)
        e.push({
          boat: v.id,
          title: v.name + " · #" + last.id + " " + last.state,
          detail: last.detail,
          at: last.issued_utc,
          alarm: last.state === "rejected",
        });
      return e;
    })
    .sort((a, b) => Number(b.alarm) - Number(a.alarm) || b.at - a.at);
  $("#ticker").innerHTML =
    events
      .map(
        (e) =>
          `<button data-vessel="${esc(e.boat)}" class="${e.alarm ? "amber" : ""}" data-tip="${esc([e.title, e.detail].filter(Boolean).join(" · "))}">${e.alarm ? icon("alert") : ""}<time>${clock(e.at)}</time>${esc(e.title)}</button>`,
      )
      .join("") +
    `<div class="flex"></div>
 <button data-act="mission" data-tip="Pin this revision in a mission. Only sites and individual transect marks are navigable. Zones and hazards annotate planning and never change onboard chart safety." ${muted(locked())}>${icon("layers")}Mission</button>
 ${state.demo ? `<button data-act="sim" class="violet">${icon("cube")}Simulation</button>` : ""}`;
}
function render(full = true) {
  if (!active) return;
  ledger();
  paintInspector(full);
  const d = state.draft;
  $("#map-actions").innerHTML = state.back
    ? `<b class="amber">REPLAY</b><button data-act="live">Now ${icon("latest")}</button>`
    : !state.connected
      ? '<b class="amber">STATION OFFLINE</b>'
      : state.review
        ? state.review.placing
          ? `<b>Place · ${esc(name(state.review.placing))}</b><button data-act="cancel" aria-label="Cancel">${icon("close")}</button>`
          : ""
        : d
          ? `<b>${d.kind} · ${d.points.length}</b><button data-act="cancel" aria-label="Cancel">${icon("close")}</button>
 ${["Zone", "Hazard", "Transect"].includes(d.kind) ? `<button data-act="undo">${icon("back")}</button>` : ""}
 <button class="primary" data-act="${["Loiter", "Objective"].includes(d.kind) ? "assign" : "save"}" ${muted(!valid(d) || !d.name.trim() || locked())}>${["Loiter", "Objective"].includes(d.kind) ? "Assign" : "Save"}</button>`
          : "";
  $$("[data-tool]").forEach((b) => {
    b.classList.toggle("on", b.dataset.tool === (d?.kind || "pointer"));
    b.disabled = locked() && b.dataset.tool !== "pointer";
  });
  if (state.back && $("#sim-body")) $("#sim-body").inert = true;
  $("#mode span").textContent = state.back
    ? "REPLAY"
    : state.demo
      ? "SIM · NOW"
      : "NOW";
  document.body.classList.toggle("replay", !!state.back);
  ticker();
  plotter.sync();
  chart.paint();
  timeline();
}
function disarmLayout() {
  if (
    state.review ||
    state.showTools ||
    ["Loiter", "Objective"].includes(state.draft?.kind)
  ) {
    clearDraft();
    render();
  }
}

function command(b, d) {
  if (d.act) return actions(d.act);
  if (d.tool) return d.tool === "pointer" ? actions("cancel") : draft(d.tool);
  if (d.object) return openObject(d.object);

  if (d.place && state.review?.marks && !state.review.preview && !working) {
    armPoint(state.review, d.place);
    return render();
  }
  if (d.radius || d.dwell) {
    if (!state.draft || state.review) return;
    if (d.radius) state.draft.radius = +d.radius;
    else state.draft.dwell = +d.dwell;
    return render();
  }
  if (d.target) {
    const r = state.review;
    if (!r || working) return;
    const k = r.preview ? "ok" : "ids";
    r[k] = r[k].includes(d.target)
      ? r[k].filter((id) => id !== d.target)
      : [...r[k], d.target];
    if (r.preview && r.marks?.has(d.target))
      chart.navigate("place", r.marks.get(d.target));
    if (!r.preview && r.marks) {
      if (!r.ids.includes(d.target)) r.marks.delete(d.target);
      armPoint(r);
    }
    return render();
  }
  if (d.ref) {
    const m = state.editingMission,
      o = state.objects.find((q) => q.id === d.ref);
    if (!m || !o) return;
    m.refs = m.refs.some((q) => q.id === o.id)
      ? m.refs.filter((q) => q.id !== o.id)
      : [...m.refs, pin(o)];
    return render();
  }
  if (d.linked) {
    const parent = getObj();
    openObject(d.linked);
    state.pin = parent;
    return render();
  }
  if (d.vertex) {
    const target = getObj().points[+d.vertex];
    return chooseGoal({ ...getObj(), points: [target] });
  }
  if (d.order) {
    const kind = d.order;
    const args =
      kind === "steer"
        ? { rudder_rad: (+$("#set-rudder").value * Math.PI) / 180 }
        : kind === "heading"
          ? { heading_deg: +$("#set-heading").value }
          : kind === "objective"
            ? {
                lat_deg: $("#latitude").valueAsNumber,
                lon_deg: $("#longitude").valueAsNumber,
              }
            : {};
    if (kind === "objective" && !validLocation([args.lon_deg, args.lat_deg]))
      return notify("Invalid coordinates");
    return reviewAction(kind, args);
  }
  if (d.manage) {
    if (d.manage !== "logout" && (state.back || working))
      return notify("Return to current reports");
    clearDraft();
    if (d.manage === "public") return publicView();
    if (d.manage === "samples") return samples();
    if (d.manage === "summary") return scienceSummary();
    if (d.manage === "preflight") return preflight();
    if (d.manage === "logout") return document.querySelector("#logout").click();
    active = false;
    options.manage(d.manage, state.focus);
    return;
  }

  if (b.id === "access") return account();
  if (b.id === "add-object") return draft("Site");
  if (b.id === "open-watch") return returnToWatch();
}
function returnToWatch() {
  if (working) return notify("Awaiting station reply");
  if (
    (state.draft || state.editingMission || state.review) &&
    !confirm("Discard the current draft and open the read-only recording?")
  )
    return;
  clearDraft();
  active = false;
  location.assign(new URL("../?view=watch", import.meta.url));
}
function observeInspector() {
  $("#inspect").oninput = (e) => {
    const o = state.editingMission || state.draft;
    if (e.target.id === "object-name" && o) {
      o.name = e.target.value;
      chart.paint();
    }
    if (e.target.id === "set-heading")
      $("#hdg-value").textContent = hdg(+e.target.value);
    if (e.target.id === "set-rudder")
      $("#rud-value").textContent = e.target.value + "°";
  };
}
function actions(act) {
  const o = getObj();
  switch (act) {
    case "cancel":
      clearDraft();
      document.body.classList.remove("mobile-info");
      break;
    case "assign":
      return chooseGoal(o);
    case "quick":
      return chooseGoal(o, true);
    case "save":
      return saveObject();
    case "mission":
      return mission(o?.rev && o.kind !== "Mission" ? [pin(o)] : []);
    case "revise":
      clearDraft();
      state.editingMission = {
        ...o,
        refs: o.refs.filter((r) => state.objects.some((q) => sameRef(r, q))),
      };
      break;
    case "site-loiter": {
      const parent = state.pin;
      draft("Loiter");
      state.draft = {
        ...o,
        kind: "Loiter",
        radius: o.radius || 45,
        dwell: 120,
      };
      state.pin = parent;
      break;
    }
    case "edit":
      if (!locked() && o) state.draft = structuredClone(o);
      break;
    case "dispatch":
      return dispatch();
    case "review":
      return prepare();
    case "back":
      if (!state.review) return;
      if (state.review.preview) {
        state.review.preview = null;
        state.review.ok = [];
        state.review.key = uuid();
      } else state.review = null;
      break;
    case "all":
      state.review.ids = fleet
        .filter((v) => state.review.stop || !blocked(v))
        .map((v) => v.id);
      armPoint(state.review);
      break;
    case "center": {
      const position = o?.points[0] || reported(current());
      return position && chart.navigate("focus", position);
    }
    case "undo":
      state.draft?.points.pop();
      break;
    case "controls":
      state.action = "helm";
      break;
    case "loiter":
      return draft("Loiter");
    case "dial":
      state.dial = !state.dial;
      break;
    case "service":
      state.showService = !state.showService;
      break;
    case "sim":
      view(state.view === "sim" ? "ops" : "sim");
      return;
    case "live":
      return seek(0);
  }
  render();
}
function account() {
  const modal = $("#account");
  const entries = session.static
    ? [
        ...(session.platform ? [] : [["samples", "Science"]]),
        ["public", "Exercise projection"],
      ]
    : options.tools.map((q) => [q, q]);
  if (!session.platform) entries.push(["summary", "Fleet science"]);
  entries.push(["preflight", "Transfer preflight"]);
  if (!session.static) entries.push(["logout", "Sign out"]);
  modal.innerHTML =
    `<div class="heading">${esc(session.username)} · ${esc(session.role)}</div>` +
    entries
      .map(
        ([key, label]) =>
          `<button data-manage="${key}" ${muted(state.back && key !== "logout")}>${label}</button>`,
      )
      .join("") +
    (session.static
      ? ""
      : '<a href="../" target="_blank" rel="noopener">River Watch ↗</a>');
  modal.hidden = !modal.hidden;
}
// Advisory only: the caller supplies transfer facts. The Rust service
// rechecks the selected vessel and delivers no data to the device.
function preflight() {
  const id = state.focus,
    v = current(),
    e = v?.sample,
    p = e?.payload;
  if (!v || !p || locked()) return notify("Awaiting status");
  const dialog = document.createElement("dialog");
  dialog.className = "projected check-link";
  dialog.setAttribute("aria-label", "Transfer preflight");
  let kind = "map",
    link = ["Dock", "LTE", "LoRa", "Offline"].includes(p.path)
      ? p.path
      : "Offline";
  const fields = { map: 2254064, ota: 49152, level: 640 };
  const menu = (name, choices, choice) =>
    `<div class="segment">${Object.entries(choices)
      .map(
        ([k, label]) =>
          `<button type="button" data-${name}="${k}" class="${k === choice ? "on" : ""}" aria-pressed="${k === choice}">${label}</button>`,
      )
      .join("")}</div>`;
  function paint() {
    dialog.innerHTML = `<div class="bar">Transfer preflight · ${esc(v.name)}<span class="flex"></span><button data-close aria-label="Close">${icon("close")}</button></div>
      <section class="section"><div class="row"><small>${esc(e.config_id)}</small><em>Report ${clock(e.utc_s)} UTC</em></div>
      <div class="label">Assessment only</div>
      ${menu("payload", { map: "Map", ota: "Firmware", level: "Level" }, kind)}
      <div class="label">Proposed path</div>
      ${menu("radio", { LTE: "Cat-M", LoRa: "LoRa", Dock: "Dock", Offline: "Offline" }, link)}
      <label class="label" data-tip="Edit the assumed size or pick a local file. Only the byte count is used.">Package bytes<input id="bytes" type="number" value="${fields[kind]}" step="1" min="1"></label>
      <label class="outline choose-size">Use file size<input hidden type="file"></label>
      ${kind === "map" ? `<label class="label">Candidate revision<input id="revision" type="number" value="${p.chart_revision + 1 || ""}" step="1" min="1"></label>` : kind === "level" ? `<div class="row" data-tip="${esc(p.chart_sha256 || "No chart digest in report")}"><small>Base SHA256</small><time>${esc(p.chart_sha256?.slice(0, 14) || "—")}</time></div><label class="label" data-tip="Hypothetical reading time. Defaults to the status capture. No gauge reading is supplied.">Observation · Unix s<input id="level-time" type="number" value="${e.utc_s}" min="1"></label>` : ""}
      <button class="primary wide" id="check-transfer" data-tip="Evaluate size, proposed path and the latest status. No upload, signature, installation or activation.">Check eligibility</button>
      <output aria-live="polite" id="check-result"></output></section>`;
    dialog.querySelector("[data-close]").onclick = () => dialog.close();
    const bytes = dialog.querySelector("#bytes"),
      result = dialog.querySelector("#check-result");
    const keep = () => {
      result.textContent = "";
      if (Number.isSafeInteger(bytes.valueAsNumber))
        fields[kind] = bytes.valueAsNumber;
    };
    for (const b of dialog.querySelectorAll("[data-payload]"))
      b.onclick = () => {
        keep();
        kind = b.dataset.payload;
        paint();
      };
    for (const b of dialog.querySelectorAll("[data-radio]"))
      b.onclick = () => {
        link = b.dataset.radio;
        keep();
        for (const b of dialog.querySelectorAll("[data-radio]")) {
          b.classList.toggle("on", b.dataset.radio === link);
          b.setAttribute("aria-pressed", String(b.dataset.radio === link));
        }
      };
    dialog.oninput = keep;
    dialog.querySelector("input[type=file]").onchange = (e) => {
      const size = e.target.files[0]?.size;
      if (size !== undefined) {
        bytes.value = size;
        keep();
      }
    };
    dialog.querySelector("#check-transfer").onclick = async () => {
      if (locked() || id !== state.focus) return;
      if (
        [...dialog.querySelectorAll("input[type=number]")].some(
          (x) => !Number.isSafeInteger(x.valueAsNumber) || x.valueAsNumber < 1,
        )
      )
        return (result.textContent = "Check input");
      const request = {
        op: "preflight",
        vessel_id: id,
        kind,
        link,
        bytes: bytes.valueAsNumber,
        config_id: e.config_id,
      };
      if (kind === "map")
        request.revision = dialog.querySelector("#revision").valueAsNumber;
      if (kind === "level")
        Object.assign(request, {
          observed_utc: dialog.querySelector("#level-time").valueAsNumber,
          base_sha256: p.chart_sha256,
        });
      dialog.inert = true;
      try {
        const a = await call(request);
        result.innerHTML = `<div class="row"><b class="${a.state === "eligible" ? "cyan" : "amber"}">${esc(title(a.state))}</b><em>Approval required</em></div><div class="reason">${esc(a.detail)}</div>`;
      } catch (error) {
        result.textContent = error.message;
      } finally {
        dialog.inert = false;
      }
    };
  }
  document.querySelector("#station").append(dialog);
  dialog.onclose = () => dialog.remove();
  paint();
  dialog.showModal();
}
async function scienceSummary() {
  if (locked()) return;
  try {
    const totals = await call({ op: "summary" });
    if (locked()) return;
    const d = document.createElement("dialog");
    d.setAttribute("aria-label", "Fleet science");
    d.className = "projected";
    d.innerHTML = `<div class="bar">Fleet science · reports<span class="flex"></span><button aria-label="Close">${icon("close")}</button></div>
    <section class="section">
    <div class="stats">${cap("Reports", totals.total, "Received observations. Repeated samples count separately.")}${cap("Credited", totals.credited_records, "Per-record credit only. This is not campaign completion.")}</div>
    <div class="stats">${cap("Distinct sites", totals.distinct_sites, "Only sites pinned to accepted tasks with explicit observations.")}${cap("Products", totals.distinct_products)}</div>
    <div class="row" data-tip="Attribution requires an accepted task linked to a single collection site and revision. No position-based credit."><em>Attributed</em><b>${totals.attributed}</b><em>Unassigned</em><b>${totals.unattributed}</b></div>
    <div class="row"><em>No window</em><b>${totals.without_window}</b></div></section>
    <section class="section"><small>Vessel · reports / attributed / credited</small>${totals.vessels.map((q) => `<div class="row"><b>${esc(name(q.vessel_id))}</b><span class="num">${q.total} / ${q.attributed} / ${q.credited_records}</span></div>`).join("")}</section>
    <section class="section"><small>Site revision · product · reports / credited</small>${
      totals.sites
        .map((q) => {
          const site = state.versions.find((o) => sameRef(o, q));
          return `<div class="row" data-tip="${esc(q.id)} · ${esc(q.vessel_id)}"><b>${esc(site?.name || q.id)} · r${q.rev}</b><em>${esc(q.product_id)}</em><span class="num">${q.total} / ${q.credited_records}</span></div>`;
        })
        .join("") || '<div class="row">—</div>'
    }</section>`;
    d.querySelector("button").onclick = () => d.close();
    d.onclose = () => d.remove();
    document.querySelector("#station").append(d);
    d.showModal();
  } catch (error) {
    notify(error.message);
  }
}
async function samples() {
  const id = state.focus;
  if (!session.static || !id || locked()) return;
  const modal = document.createElement("dialog");
  modal.className = "projected";
  const redraw = async () => {
    const { events } = await call({
      op: "events",
      kind: "science",
      vessel_id: id,
    });
    modal.innerHTML = `<div class="bar">Science · ${esc(name(id))}<div class="flex"></div><button data-close aria-label="Close">${icon("close")}</button></div>
    ${
      events
        .slice()
        .reverse()
        .map(
          (e) => `<section class="section" data-science="${esc(e.id)}">
    <div class="row"><small>${esc(e.payload.sensor_id || "—")}</small><time>${clock(e.utc_s)} UTC</time></div>
    <div>${esc((e.payload.measurements || []).map((q) => q.name + " " + q.value + " " + q.unit).join(" · "))}</div>
    <div class="row"><em>${e.published ? "Visible in this simulation" : e.credited ? "Withdrawn" : e.payload.sample_valid ? "Pending" : "Invalid"}</em>
    <button class="outline" data-op="credit" ${muted(!e.credited && !e.payload.sample_valid)} data-tip="Credited measurements appear in this browser exercise only. The public recording stays unchanged.">${e.credited ? "Revoke" : "Grant credit"}</button>
    ${e.credited ? `<button class="outline" data-op="publication">${e.published ? "Withdraw" : "Restore"}</button>` : ""}</div></section>`,
        )
        .join("") || '<section class="section">No science reports</section>'
    }`;
    if (events.length) {
      const viewer = document.createElement("div");
      viewer.className = "quantity-log";
      modal.append(viewer);
      science(viewer, events, "No numeric products", { compact: true });
    }
    modal.querySelector("[data-close]").onclick = () => modal.close();
    for (const b of modal.querySelectorAll("[data-op]"))
      b.onclick = async () => {
        if (locked() || state.focus !== id || !modal.open) return;
        const e = events.find(
          (e) => String(e.id) === b.closest("[data-science]").dataset.science,
        );
        modal.inert = true;
        try {
          const op = b.dataset.op;
          await call({
            op,
            id: e.id,
            ...(op === "credit"
              ? { credited: !e.credited }
              : { published: !e.published }),
          });
          await redraw();
        } catch (error) {
          modal.close();
          notify(error.message);
        } finally {
          modal.inert = false;
        }
      };
  };
  try {
    await redraw();
    if (locked() || id !== state.focus) return;
    document.querySelector("#station").append(modal);
    modal.onclose = () => modal.remove();
    modal.showModal();
  } catch (error) {
    notify(error.message);
  }
}
async function publicView() {
  try {
    const data = await call({ op: "public" });
    const latest = new Map();
    for (const t of data.tracks || [])
      if (!latest.has(t.vessel_id) || latest.get(t.vessel_id).utc_s <= t.utc_s)
        latest.set(t.vessel_id, t);
    const d = document.createElement("dialog");
    d.className = "projected";
    d.innerHTML = `<div class="bar">Public projection · current exercise<div class="flex"></div><button aria-label="Close">${icon("close")}</button></div>
     <section class="section"><small>${data.tracks.length} public positions · UTC</small>
      ${[...latest.values()].map((t) => `<div class="row"><b>${esc(t.vessel_id)}</b><time>${clock(t.utc_s)}</time><span>${fmt(t.lat_deg, 6)} / ${fmt(t.lon_deg, 6)}</span></div>`).join("")}
     </section><section class="section"><small>${data.science.length} public samples · UTC</small>
     ${data.science
       .slice(-80)
       .map(
         (e) =>
           `<div class="row"><b>${esc(e.vessel_id)}</b><time>${clock(e.utc_s)}</time><span>${esc((e.payload.measurements || []).map((p) => p.name + " " + p.value + " " + p.unit).join(" · "))}</span></div>`,
       )
       .join("")}
     </section>`;
    if (data.science.length) {
      const viewer = document.createElement("div");
      viewer.className = "quantity-log";
      d.append(viewer);
      science(
        viewer,
        data.science.map((e) => ({ ...e, kind: "science" })),
        "No numeric products",
        { compact: true },
      );
    }
    d.querySelector("button").onclick = () => d.close();
    d.onclose = () => d.remove();
    document.querySelector("#station").append(d);
    d.showModal();
  } catch (e) {
    notify(e.message);
  }
}
function syncModes() {
  if (state.view !== "sim") simDock?.closeExperiments();
  document.body.classList.toggle("plan", state.view === "plan");
  document.body.classList.toggle("sim", state.view === "sim");
  $("#simulation").hidden = state.view !== "sim";
  $$("[data-view]").forEach(
    (b) =>
      (b.className =
        b.dataset.view === state.view
          ? state.view === "sim"
            ? "sim-on"
            : "on"
          : ""),
  );
}
function view(mode) {
  if (mode === "sim" && !state.demo) return;
  clearDraft();
  state.view = mode;
  document.body.classList.remove(
    "mobile-info",
    "mobile-fleet",
    "no-inspect",
    "no-fleet",
  );
  syncModes();
  if (mode === "sim") {
    simDock.open().catch((e) => notify(e.message));
    if (initialFit === false) chart.navigate("reset");
  }
  if (mode === "plan" && state.objects.length)
    state.selected = state.objects[0].id;
  render();
}
let pull = Promise.resolve();
function changeCursor() {
  state.connected = false;
  clearDraft();
  // Clear the instrument synchronously, including when a slow history request
  // loses a race to a different cursor or a change of vessel.
  telemetry?.dispose();
  telemetry = null;
  poseRoot = null;
  state.objects = [];
  state.versions = [];
  fleet.splice(0);
  render();
  return reload(true);
}
function reload(force = false) {
  if (reading && !force) return;
  const id = ++asked;
  reading = true;
  const at = state.back ? state.replayAt : null;
  pull = pull
    .catch(() => {})
    .then(async () => {
      if (id !== asked) return;
      try {
        const cut = await call({
          op: "snapshot",
          limit: 90,
          ...(at !== null ? { at } : {}),
        });
        if (id !== asked || !active) return;
        if (
          !Array.isArray(cut.vessels) ||
          !number(cut.at) ||
          !number(cut.now) ||
          !!cut.replay !== (at !== null)
        )
          throw Error("Unusable station snapshot");
        state.sec = cut.now;
        if (at !== null) {
          state.back = Math.max(1, cut.now - cut.at);
          state.replayAt = cut.at;
        }
        state.connected = true;
        state.objects = cut.objects
          .filter((o) => !o.archived)
          .map(object)
          .reverse();
        state.versions = cut.revisions.map(object);
        fleet.splice(0, fleet.length, ...cut.vessels.map(vesselReport));
        if (!current()) {
          clearDraft();
          state.showService = false;
          state.focus = fleet[0]?.id || null;
          simDock?.focus(state.focus);
        }
        if (state.review && !isCurrent(state.review)) {
          disarm();
          notify("Changed scope · review again");
        }
        const positioned = fleet.filter(reported);
        if (
          !state.back &&
          !state.review &&
          !state.draft &&
          positioned.some((v) => !located.has(v.id))
        ) {
          positioned.forEach((v) => located.add(v.id));
          chart.navigate(plotter.on("forecast") ? "weather" : "reset");
          initialFit = false;
        }
        render(false);
      } catch (e) {
        if (id !== asked) return;
        state.connected = false;
        disarm();
        notify(e.message);
        fleet.forEach((v) => {
          v.stale = true;
          v.mode = "Disconnected";
          v.valid = false;
          v.wind = null;
          v.heading = null;
          v.course = null;
        });
        telemetry?.dispose();
        telemetry = null;
        poseRoot = null;
        render();
      } finally {
        if (id === asked) reading = false;
      }
    });
  return pull;
}

export async function mountFleet(user, config) {
  session = user;
  options = config;
  state.demo = !!user.demo;
  state.offline = !!user.static;
  key =
    "blue.fleet.v2." +
    (session.static
      ? "browser." +
        new URL(".", import.meta.url).pathname +
        "." +
        (document.querySelector('meta[name="blue-edition"]')?.content ??
          "local")
      : state.demo
        ? "sandbox"
        : "station") +
    "." +
    (user.platform ? "platform." : "") +
    user.username;

  const prefs = await initDeck(key, {
    render,
    clearDraft,
    focus: (id) => simDock?.focus(id),
    syncModes,
    view,
    command,
    disarmLayout,
    working: () => working,
    busy: () => !active || working || reading,
    seek: changeCursor,
    tick: () => reload(),
  });
  if (state.offline && document.querySelector('meta[name="recording"]')) {
    $("#views").insertAdjacentHTML(
      "afterbegin",
      '<button id="open-watch" data-tip="Close this simulator and open the read-only recording. Saved exercise records stay in this browser.">' +
        icon("pulse") +
        "Watch</button>",
    );
  }
  $("#environment span").textContent = state.offline
    ? user.platform
      ? "SIM · BLANK"
      : "BROWSER SIM"
    : state.demo
      ? "LOCAL SIM"
      : "STATION";
  $("#environment").dataset.tip = state.offline
    ? user.platform
      ? "Sealed K1 · no laboratory, sampling or science credit · simulated devices only"
      : "Isolated Rust station · simulated devices only"
    : state.demo
      ? "Local simulator · no live devices"
      : "Authenticated station";
  $("#access span").textContent = state.offline ? "Demo" : user.username;
  $("#access").ariaLabel = "Station menu";
  if (!state.demo) {
    $('[data-view="sim"]').hidden = true;
    $("#environment").classList.add("operational");
  }
  $("#drawbar").innerHTML = Object.entries({
    pointer: "Select or pan · Esc",
    Site: "Save a collection site",
    Zone: "Chart a survey zone",
    Hazard: "Mark an advisory hazard",
    Transect: "Draw a transect",
    Loiter: "Loiter here · review before sending",
  })
    .map(
      ([key, tip]) =>
        `${["Site", "Loiter"].includes(key) ? "<hr>" : ""}<button data-tool="${key}" aria-label="${key}" data-tip="${tip}">${icon(key)}</button>`,
    )
    .join("");
  Object.defineProperties(
    plotter,
    Object.getOwnPropertyDescriptors(
      mountPlotter({
        $,
        $$,
        icon,
        fleet,
        state,
        current,
        render,
        getObj,
        chart,
        esc,
        pad,
        age,
        clock,
        notify,
        hdg,
        key,
      }),
    ),
  );

  activateChart({ blocked, draft, putPoint, placeMark, openObject });
  observeInspector();
  await reload(true);
  simDock = clockPanel({
    $,
    $$,
    state,
    current,
    fleet,
    user,
    notify,
    icon,
    clearDraft,
    render,
    refresh: () => reload(true),
  });
  view(config.openSim ? "sim" : "ops");
  if (!config.openSim) restorePanels(prefs);
  if (state.offline && !config.openSim)
    simDock.open().catch((e) => notify(e.message));
  startClock();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && active) reload(true);
  });
  return {
    resume(id) {
      active = true;
      clearDraft();
      if (id) state.focus = id;
      simDock.focus(id);
      reload(true);
    },
  };
}
