"use strict";
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)];
const paths = {
  dial: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M15 8l-2 6-5 2 2-6Z",
  lamp: "M9 15v-2a5 5 0 1 1 6 0v2ZM9 18h6m-5 3h4M2 8h2m16 0h2M4 3l1.5 1.5M20 3l-1.5 1.5",
  underside: "M3 6l2 5 7 2 7-2 2-5-9 2ZM12 22v-6m-4 4 4-4 4 4",
  contract: "M3 9h6V3M15 3v6h6M3 15h6v6m6 0v-6h6",
  cube: "M12 3 3 8v9l9 5 9-5V8ZM3 8l9 5 9-5M12 13v9M8 5l9 5",
  fleet: "M12 3 8 13l4-2 4 2ZM5 12 2 21l4-2 3 2Zm14 0-4 9 3-2 4 2Z",
  edit: "m5 14 11-11 5 5-11 11-7 2Zm8-8 5 5M13 21h8",
  pause: "M8 5v14M16 5v14",
  play: "M6 4v16l13-8Z",
  latest: "m4 5 10 7-10 7ZM19 5v14",
  layout: "M3 4h18v16H3ZM8 4v16M16 4v16",
  left: "m14 5-7 7 7 7",
  right: "m9 5 7 7-7 7",
  close: "M5 5l14 14M5 19 19 5",
  layers: "m12 3 10 5-10 5L2 8ZM2 12l10 5 10-5M2 16l10 5 10-5",
  plus: "M12 4v16M4 12h16",
  minus: "M4 12h16",
  expand: "M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6",
  focus:
    "M12 2v4m0 12v4M2 12h4m12 0h4M5 12a7 7 0 1 1 14 0 7 7 0 1 1-14 0M12 11v2",
  pointer: "M5 3 20 13l-7 1-3 7Z",
  Site: "M12 22S4 14 4 10a8 8 0 1 1 16 0c0 4-8 12-8 12ZM9 10a3 3 0 1 1 6 0 3 3 0 1 1-6 0",
  Zone: "M4 7h4v4H4ZM16 3h4v4h-4ZM15 17h4v4h-4ZM4 16h4v4H4ZM8 8l8-3M18 7l-1 10M15 19l-7-1M6 16v-5",
  Hazard: "M12 3 2 21h20ZM12 10v4m0 3v.5",
  Transect: "M3 16h5v5H3ZM16 3h5v5h-5ZM8 16l8-8",
  Loiter: "M19 8A8 8 0 1 0 20 15M19 3v5h-5M10 12a2 2 0 0 1 4 0 2 2 0 1 1-4 0",
  pulse: "M2 12h5l3-8 4 16 3-8h5",
  down: "m5 9 7 7 7-7",
  check: "m4 12 5 5L20 6",
  clock: "M3 12a9 9 0 1 1 18 0 9 9 0 1 1-18 0M12 6v6l4 3",
  alert: "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4Zm6 3h4",
  back: "M7 4 2 9l5 5M2 9h12a6 6 0 0 1 0 12H9",
};
const icon = (k) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`;
const esc = (s) =>
    String(s)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll('"', "&quot;"),
  pad = (n) => String(n).padStart(2, "0"),
  hdg = (v) => String(v).padStart(3, "0") + "°";
const base = [
  [
    "Survey",
    58,
    1.9,
    83,
    "Cat-M",
    2,
    [-27, -40],
    [
      [39, -1700],
      [345, -1390],
      [420, -1510],
      [630, -1210],
      [750, -1170],
      [930, -940],
      [1100, -980],
      [1390, -586],
    ],
  ],
  [
    "Sampling",
    116,
    1.2,
    72,
    "LoRa",
    9,
    [-35, -38],
    [
      [-2200, -1220],
      [-1920, -1070],
      [-1550, -1160],
      [-1330, -1010],
      [-970, -1310],
    ],
  ],
  [
    "Returning",
    264,
    1.4,
    48,
    "Cat-M",
    4,
    [-20, 36],
    [
      [1240, -750],
      [870, -1100],
      [330, -1350],
      [185, -1610],
      [-210, -1650],
    ],
  ],
  [
    "Survey",
    85,
    1.5,
    65,
    "Cat-M",
    3,
    [-21, 38],
    [
      [1390, -904],
      [1770, -660],
      [2030, -410],
      [2220, -218],
      [2690, -198],
    ],
  ],
  [
    "Stale",
    42,
    0.7,
    56,
    "Lost",
    158,
    [10, -37],
    [
      [2930, -341],
      [3320, -430],
      [3650, -215],
      [3840, -166],
      [4180, 125],
    ],
  ],
  [
    "Standby",
    265,
    0.2,
    92,
    "LoRa",
    13,
    [14, -38],
    [
      [5490, -634],
      [5350, -521],
      [5150, -658],
      [4890, -559],
    ],
  ],
];
const fleet = base.map(
  ([mode, course, speed, charge, link, age, label, path], i) => ({
    id: "SC-" + pad(i + 1),
    mode,
    course,
    speed,
    charge,
    link,
    age,
    label,
    path,
    stale: age > 120,
    receipts: [
      [-438 - i * 12, "Route", "Arrived"],
      [-200 - i * 24, "Survey", "Received"],
      [-195 - i * 24, "Survey", age > 120 ? "Queued" : "Applied"],
    ],
  }),
);
const seed = [
  {
    id: "Z01",
    kind: "Zone",
    name: "North shelf",
    rev: 3,
    points: [
      [1700, -342],
      [1930, -112],
      [2390, -39],
      [2290, -323],
      [1980, -451],
    ],
    offset: 54,
  },
  {
    id: "H01",
    kind: "Hazard",
    name: "Driftwood",
    rev: 2,
    points: [
      [3130, -417],
      [3240, -218],
      [3540, -262],
      [3660, -486],
      [3280, -611],
    ],
    side: 1,
    offset: 98,
  },
  {
    id: "S01",
    kind: "Site",
    name: "Mosier 01",
    rev: 4,
    points: [[320, -1120]],
    offset: 40,
  },
  {
    id: "S02",
    kind: "Site",
    name: "East buoy",
    rev: 1,
    points: [[4200, -644]],
    side: 1,
    offset: 36,
  },
];
const key = "blue.dog.fleet.mock.v3";
const saved = (() => {
  try {
    return JSON.parse(localStorage.getItem(key)) || {};
  } catch {
    return {};
  }
})();
const state = {
  focus: "SC-01",
  objects: saved.objects || seed,
  versions: saved.versions || [],
  view: "ops",
  selected: null,
  draft: null,
  review: null,
  sec: 0,
  back: 0,
  replaying: false,
  paused: false,
  rate: 1,
  env: {
    navLights: true,
    wind: 7.2,
    wave: 0.35,
    delay: 160,
    loss: 0,
    link: "Auto",
    faults: [],
  },
  dims: saved.dims || {},
  seq: 87,
};
const current = () => fleet.find((v) => v.id === state.focus),
  getObj = () =>
    state.draft || state.objects.find((o) => o.id === state.selected),
  clock = (t) =>
    new Date((14 * 3600 + 32 * 60 + 10 + t) * 1000).toISOString().slice(11, 19);
function persist() {
  try {
    localStorage.setItem(
      key,
      JSON.stringify({
        objects: state.objects,
        versions: state.versions,
        dims: state.dims,
      }),
    );
    return true;
  } catch {
    notify("Browser storage unavailable");
    return false;
  }
}
let noticeTimer;
function notify(text) {
  const n = $("#notice");
  n.textContent = text;
  n.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (n.hidden = true), 2300);
}
function historyOf(v) {
  return plotter.report(v).path;
}
const reported = (v) => historyOf(v).at(-1);
const vessel = (v) =>
  `<i class="vessel" style="transform:rotate(${v.course}deg);color:${v.stale ? "var(--amber)" : v.id === state.focus ? "var(--sea)" : "#bad4e5"}"><svg viewBox="0 0 24 24"><path d="M12 2 20 21 12 17 4 21Z" fill="currentColor"/></svg></i>`;
function age(v) {
  return v.age >= 60
    ? Math.floor(v.age / 60) + "m" + pad(v.age % 60)
    : v.age + "s";
}
function ledger() {
  $("#manifest").innerHTML =
    `<div class="fleet-head"><span>Vessel · COG</span><span>Power</span><span>Age</span></div>` +
    fleet
      .map((boat, i) => {
        const v = plotter.report(boat),
          faults = telemetry.packet(boat).faults || [];
        return `${i === 0 || i === 4 ? '<div class="heading">' + (i === 0 ? "Survey · 04" : "Watch · 02") + "</div>" : ""}
 <button class="member ${v.id === state.focus ? "selected" : ""}" data-vessel="${v.id}" data-tip="Focus ${v.id} · ${v.mode} · ${age(v)} since last report${faults.length ? " · " + esc(faults.join(", ")) : ""}">
 ${vessel(v)}<span class="name">${v.id} <em>${v.stale ? "—" : hdg(v.course)}</em></span><span class="charge">${v.charge}%</span>
 <span class="age ${v.stale ? "amber" : ""}">${age(v)}</span><span class="status ${v.stale ? "amber" : ""}">${faults.length ? `<i class="rx-alert" aria-label="${esc(faults.join(", "))}">!</i>` : ""}${v.mode}</span><span class="link">${v.link}</span></button>`;
      })
      .join("");
  $("#objects-count").textContent = pad(state.objects.length);
  $("#objects").innerHTML = state.objects
    .map(
      (o) =>
        `<button class="object ${state.selected === o.id ? "selected" : ""}" data-object="${o.id}" data-tip="${o.kind} · ${o.id} · revision ${o.rev}"><i class="${o.kind === "Hazard" ? "red" : o.kind === "Zone" ? "cyan" : "muted"}">${icon(o.kind)}</i><b>${esc(o.name)}</b><small>r${o.rev}</small></button>`,
    )
    .join("");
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
  return `<div class="instrument" tabindex="0" data-tip="Degrees true. Cyan course over ground, white bow heading, gold objective. Pink arrow points in from the scripted true wind source."><svg viewBox="0 0 234 196">
 <circle cx="117" cy="98" r="89" fill="#0b1924" stroke="#2c4555"/>
 <circle cx="117" cy="98" r="52" fill="#102531" stroke="#345065"/>
 ${ticks}
 ${direction(d.cog, '<path d="M117 4 110 20 117 16 124 20Z" fill="#55e5e3"/><path d="M117 17V45" stroke="#55e5e3" stroke-width="2"/>')}
 ${direction(d.heading, '<path d="M112 12 117 5 122 12M117 7V17" stroke="#fbfcff" fill="none" stroke-width="1.7"/>')}
 ${direction(d.brg, '<path d="M117 4l5 6-5 6-5-6Z" stroke="#ffde91" fill="#5b481d" stroke-width="1.5"/>')}
 ${direction(d.twd, '<path d="M117 0V22m-5-6 5 7 5-7" stroke="#ffadc6" fill="none" stroke-width="1.8"/>')}
 </svg><div class="dial-label"><small>COG</small><span class="num">${plotter.bearing(d.cog)}</span><b data-tip="Speed over ground">${plotter.speed(d.sog)} <span class="units">${plotter.units}</span></b></div></div>`;
}
function focusView() {
  const d = plotter.instrument(current()),
    v = d.r,
    list = v.receipts
      .filter((q) => q[0] <= state.sec - state.back)
      .slice(-4)
      .reverse();
  const r = state.back > 0;
  return `<div class="bar"><button class="readout" data-layer="data" data-tip="Show or hide sailing data for this vessel">${icon("pulse")}Sailing</button><button data-units data-tip="Switch speed units"></button><button id="instrument-switch"></button><div class="flex"></div><button data-act="center" data-tip="Center chart on vessel">${icon("focus")}</button><button data-hide="inspect" data-tip="Collapse inspector">${icon("right")}</button></div>
 <div class="section"><div class="row"><div class="focus-title">${vessel(v)}<h1>${v.id}</h1></div><span class="chip ${v.stale || r ? "amber" : ""}">${r ? "Replay" : v.mode}</span></div>
 <div class="row"><em>${chart.geo(v.path.at(-1))}</em><em id="inspector-age" class="${v.stale ? "amber" : ""}">${age(v)}</em></div>
 <div id="telemetry-anchor"></div>
 ${dial(d)}
 ${plotter.on("data") ? plotter.details(d) : `<div class="reading"><div><small>Wind</small><span class="num">${plotter.speed(d.tws)} <span class="units">${plotter.units}</span></span></div><div><small>COG</small><span class="num">${plotter.bearing(d.cog)}</span></div><div><small>Power</small><span class="num">${v.stale ? "—" : (v.speed * 3.9 + 2.3).toFixed(1)} <span class="units">W</span></span></div></div>`}</div>
 <section class="section"><div class="row"><small>Battery</small><b class="num">${v.charge}%</b></div><div class="gauge">${Array.from({ length: 27 }, (_, i) => `<span class="${i >= v.charge * 0.27 ? "empty" : ""}"></span>`).join("")}</div>
 <div class="row" style="margin-top:7px"><em>${(v.charge * 3.5).toFixed(1)} Wh</em><em>Reserve 70 Wh</em></div></section>
 <section class="section"><div class="row"><small>Mission</small><em>${r ? "Replay locked" : v.goal ? "#" + v.task : "M-24"}</em></div>
 <div class="row"><b>${esc(!r && v.goal ? v.goal.name : v.mission)}</b><em>${!r && v.goal ? (v.goal.rev ? "r" + v.goal.rev : v.goal.radius + " m") : "03 / 08"}</em></div>
 <div class="twocol"><button class="outline" data-act="loiter" ${r ? "disabled" : ""} data-tip="Pick a loiter point on the chart">${icon("Loiter")}Loiter</button><button class="outline" data-act="assign" ${r ? "disabled" : ""} data-tip="Choose a saved object for assignment">${icon("layers")}Assign</button></div></section>
 <section class="section"><div class="row"><small>Command receipts</small><em>UTC</em></div>
 ${list.map(([t, n, out]) => `<div class="receipt"><time>${clock(t)}</time><span>${esc(n)}</span><b class="${out === "Queued" || out === "Blocked" ? "amber" : out === "Applied" || out === "Loiter" ? "good" : "muted"}">${out}</b></div>`).join("") || "<em>—</em>"}</section>`;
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
  state.selected = null;
  state.draft = null;
  state.choosing = false;
}
function showInspector() {
  document.body.classList.remove("no-inspect");
  document.body.classList.add("mobile-info");
  if (innerWidth <= 850 && state.view === "sim") view("ops", false);
}
function focusBoat(id) {
  clearDraft();
  state.focus = id;
  document.body.classList.remove("mobile-fleet");
  showInspector();
  render();
}
function openObject(id) {
  clearDraft();
  state.selected = id;
  document.body.classList.remove("mobile-fleet");
  showInspector();
  render();
}
function draft(kind) {
  if (state.back) return;
  clearDraft();
  const prefix = kind[0];
  state.draft = {
    kind,
    id: prefix + pad(1 + state.objects.filter((o) => o.kind === kind).length),
    rev: 0,
    name:
      kind === "Loiter"
        ? "Loiter here"
        : kind + " " + pad(state.objects.length + 1),
    points: [],
    radius: 120,
  };
  showInspector();
  render();
}
function putPoint(p) {
  const d = state.draft;
  if (!d || state.review || state.back) return;
  if (d.kind === "Loiter" || d.kind === "Site") d.points = [p];
  else d.points.push(p);
  render();
}
function saveObject() {
  const d = state.draft;
  if (!d || !valid(d) || !d.name.trim() || state.back || d.kind === "Loiter")
    return;
  const old = state.objects.find((o) => o.id === d.id);
  if (old) state.versions.push(old);
  d.rev++;
  state.objects = old
    ? state.objects.map((o) => (o.id === d.id ? d : o))
    : [d, ...state.objects];
  const ok = persist();
  openObject(d.id);
  notify(d.id + "  ·  r" + d.rev + (ok ? " saved" : " · session only"));
}
function assign(fast = false) {
  if (state.back) return;
  const d = getObj();
  if (!d) {
    state.choosing = true;
    render();
    return;
  }
  if (!valid(d) || (fast && blocked(current()))) return;
  state.review = {
    ids: blocked(current()) ? [] : [state.focus],
    ok: fast ? [state.focus] : [],
    stage: fast ? 1 : 0,
    fast,
    focus: state.focus,
    id: d.id,
    rev: d.rev,
  };
  render();
}
function blocked(v) {
  return v.stale || v.link === "Lost" || v.helmInhibit === true;
}
function dispatch() {
  const o = getObj(),
    r = state.review;
  if (
    !o ||
    !r ||
    !r.stage ||
    state.back ||
    !r.ids.length ||
    r.focus !== state.focus ||
    r.rev !== o.rev ||
    r.id !== o.id ||
    !r.ok.length
  )
    return;
  const targets = r.ids.map((id) => fleet.find((v) => v.id === id));
  if (targets.some((v) => !v || blocked(v) || !r.ok.includes(v.id))) return;
  const seq = ++state.seq;
  for (const v of targets) {
    const label = "#" + seq + " " + o.kind;
    if (blocked(v)) continue;
    if (o.kind === "Hazard") {
      v.exclusion = structuredClone(o);
      v.receipts.push([state.sec, "#" + seq + " Avoid r" + o.rev, "Applied"]);
      continue;
    }
    v.goal = structuredClone(o);
    v.task = seq;
    v.mode = "Queued";
    v.run = { start: state.sec, from: reported(v), step: 0, label };
    v.receipts.push([state.sec, label, "Queued"]);
  }
  state.focus = r.ok[0];
  clearDraft();
  render();
  notify("#" + seq + " · Local simulation");
}
function objectView(o) {
  const edit = !!state.draft,
    r = state.review,
    quick = o.kind === "Loiter",
    disabled = state.back || !valid(o) || !o.name.trim() ? "disabled" : "";
  const { n, area, len } = bounds(o);
  const heading = `<div class="bar">${icon(o.kind)}${r ? (r.stage ? "Review" : "Assign") : quick ? "Quick goal" : edit ? (o.rev ? "Edit " : "New ") + o.kind : o.kind}
 <div class="flex"></div><button data-act="cancel" data-tip="Discard draft and return to vessel">${icon("close")}</button></div>`;
  const name = `<div class="section"><div class="row"><small>${quick ? "Loiter · " + state.focus : o.id}</small><em>${o.rev ? "Revision " + o.rev : "Draft"}</em></div>
 ${edit && !quick && !r ? `<input id="object-name" maxlength="32" aria-label="Object name" value="${esc(o.name)}">` : `<div class="object-title"><h1>${esc(o.name)}</h1></div>`}
 <div class="row"><em>${n ? chart.geo(o.points[0]) : "—"}</em></div>
 ${quick ? `<div class="label" tabindex="0" data-tip="Sample radius only. No approved dwell or separation rule.">Radius <output>${o.radius} m</output></div>${r ? "" : `<div class="segment">${[60, 120, 250].map((x) => `<button data-radius="${x}" class="${x === o.radius ? "on" : ""}">${x} m</button>`).join("")}</div>`}` : o.kind === "Site" ? "" : `<div class="stats"><div><small>Vertices</small><div class="num">${n}</div></div><div><small>${o.kind === "Transect" ? "Length" : "Area"}</small><div class="num">${o.kind === "Transect" ? Math.round(len) + " m" : (area / 1e4).toFixed(1) + " ha"}</div></div></div>`}</div>`;
  if (r) {
    const pool = fleet.filter((v) => r.ids.includes(v.id)),
      active = pool.filter((v) => !blocked(v));
    const ready = active.length > 0 && active.every((v) => r.ok.includes(v.id));
    return (
      heading +
      name +
      `<section class="section"><div class="row"><small>${r.stage ? "Per-vessel review" : o.kind === "Hazard" ? "Assign exclusion" : "Fleet"} · ${r.ids.length}</small>${r.stage ? "" : '<button class="mini outline" data-act="all">All vessels</button>'}</div>
   ${(r.stage
     ? fleet.filter((v) => pool.includes(v) || (!r.fast && blocked(v)))
     : fleet
   )
     .map((v) => {
       const denied = blocked(v),
         checked = (r.stage ? r.ok : r.ids).includes(v.id);
       return `<button class="list-item ${checked ? "assigned" : ""}" data-target="${v.id}" ${r.fast || denied ? "disabled" : ""} data-tip="${r.stage ? "Confirm individual assignment" : "Toggle vessel"} · ${v.id} · ${v.mode}">${vessel(v)} <b>${v.id}</b><em class="${denied ? "amber" : ""}">${denied ? "Blocked" : r.stage ? (checked ? "Reviewed" : "Review") : age(v)}</em>${checked ? icon("check") : icon("right")}</button>`;
     })
     .join("")}
   <button class="primary wide" data-tip="Illustrative approach lines and accelerated scripted motion. No route clearance or hardware commands." data-act="${r.stage ? "dispatch" : "review"}" ${r.stage ? (!ready ? "disabled" : "") : !active.length ? "disabled" : ""}>${r.fast ? "Confirm loiter · " + state.focus : r.stage ? "Confirm · " + active.length + " simulated" : "Review · " + active.length}</button><button class="wide outline" data-act="back">Back</button></section>`
    );
  }
  const revisions = state.versions.filter((q) => q.id === o.id);
  return (
    heading +
    name +
    `<section class="section">
 ${
   edit
     ? `<button class="primary wide" data-act="${quick ? "quick" : "save"}" ${disabled} ${quick && blocked(current()) ? "disabled" : ""}>${quick ? (blocked(current()) ? state.focus + " blocked" : "Review " + state.focus) : "Save " + o.kind.toLowerCase()}</button>
 <div class="twocol">${!quick ? '<button data-act="undo" class="outline">Undo point</button>' : '<button data-act="assign" class="outline" ' + disabled + ">Assign fleet</button>"}<button data-act="cancel" class="outline">Cancel</button></div>`
     : `<button class="primary wide" data-act="assign" ${disabled}>${o.kind === "Hazard" ? "Assign exclusion" : "Assign to mission"}</button><div class="twocol"><button data-act="edit" class="outline" ${disabled}>${icon("edit")}Edit</button><button data-act="center" class="outline">${icon("focus")}Locate</button></div>`
 }</section>
 ${n ? `<section class="section"><small>Coordinates · WGS84</small>${o.points.map((p, i) => `<div class="receipt" style="grid-template-columns:24px 1fr"><em>${pad(i + 1)}</em><time>${chart.geo(p)}</time></div>`).join("")}</section>` : ""}
 ${
   revisions.length && !edit
     ? `<section class="section"><small>History</small>${revisions
         .slice()
         .reverse()
         .map((q) => `<div class="row"><em>r${q.rev}</em>${esc(q.name)}</div>`)
         .join("")}</section>`
     : ""
 }`
  );
}
function reportAges() {
  for (const v of fleet) {
    const r = plotter.report(v);
    const member = $('.member[data-vessel="' + v.id + '"]');
    if (member) {
      member.querySelector(".age").textContent = age(r);
      const faults = telemetry.packet(v).faults || [];
      member.dataset.tip =
        "Focus " +
        r.id +
        " · " +
        r.mode +
        " · " +
        age(r) +
        " since last report" +
        (faults.length ? " · " + faults.join(", ") : "");
    }
    if (v !== current()) continue;
    const label = $("#inspector-age"),
      marker = $(".leg-label em");
    if (label) label.textContent = age(r);
    if (marker?.textContent.startsWith("Sim"))
      marker.textContent = "Sim · " + age(r);
    const weather = $("#sources .local")?.parentElement.querySelector("span");
    if (weather && r.wind && !r.stale)
      weather.textContent = r.id + " · " + age(r);
  }
}
function render() {
  if (!state.back) plotter.record();
  ledger();
  const o = getObj();
  $("#inspect-content").innerHTML = state.choosing
    ? `<div class="bar">Assign · ${state.focus}<div class="flex"></div><button data-act="cancel" data-tip="Cancel">${icon("close")}</button></div>${state.objects.map((q) => `<button class="object" data-choose="${q.id}">${icon(q.kind)}<b>${esc(q.name)}</b><small>r${q.rev}</small></button>`).join("")}`
    : o
      ? objectView(o)
      : focusView();
  telemetry.update();
  const d = state.draft;
  $("#map-actions").innerHTML = state.back
    ? `<b class="amber">REPLAY</b><button data-act="live">Now ${icon("latest")}</button>`
    : state.review
      ? ""
      : d
        ? `<b>${d.kind === "Loiter" ? "Loiter here" : d.kind + " · " + d.points.length}</b><button data-act="cancel" data-tip="Cancel draft">${icon("close")}</button>${d.kind === "Zone" || d.kind === "Hazard" || d.kind === "Transect" ? `<button data-act="undo" data-tip="Undo vertex">${icon("back")}</button>` : ""}<button class="primary" data-act="${d.kind === "Loiter" ? "assign" : "save"}" ${valid(d) && d.name.trim() ? "" : "disabled"}>${d.kind === "Loiter" ? "Assign fleet" : "Save"}</button>`
        : "";
  $$("[data-tool]").forEach((b) => {
    b.classList.toggle("on", b.dataset.tool === (d?.kind || "pointer"));
    b.disabled = !!state.back && b.dataset.tool !== "pointer";
  });
  $("#mode span").textContent = state.back ? "REPLAY" : "SIM · NOW";
  document.body.classList.toggle("replay", !!state.back);
  $("#alerts").innerHTML =
    `<button data-vessel="SC-05" class="amber">${icon("alert")} SC-05 · Link lost</button><button data-object="H01"><time>14:29:32</time>Driftwood · r2</button><button data-vessel="SC-02"><time>14:28:06</time>SC-02 · Sample 12</button><div class="flex"></div><button data-act="sim" class="violet">${icon("cube")}Simulation</button>`;
  plotter.sync();
  chart.paint();
  timeline();
}
function timeline() {
  const cv = $("#ticks"),
    c = cv.getContext("2d"),
    w = cv.clientWidth,
    h = cv.clientHeight;
  if (!w || !h) return;
  cv.width = w * 2;
  cv.height = h * 2;
  c.scale(2, 2);
  const x = (t) => 16 + (w - 32) * t;
  c.strokeStyle = "#375161";
  c.beginPath();
  c.moveTo(15, 19);
  c.lineTo(w - 15, 19);
  c.stroke();
  c.font = "11px Consolas";
  c.fillStyle = "#a3b8c8";
  for (let i = 0; i <= 90; i++) {
    const line = x(i / 90);
    c.fillStyle = i % 15 ? "#395365" : "#758e9e";
    c.fillRect(line, 19, 1, i % 15 === 0 ? 10 : 4);
    if (i % 15 === 0 && (w > 480 || i % 45 === 0)) {
      c.fillStyle = "#9fb6c8";
      c.textAlign = i === 0 ? "left" : i === 90 ? "right" : "center";
      c.fillText(clock(state.sec - 1800 + 20 * i).slice(0, 5), line, 43);
    }
  }
  for (const [n, color] of [
    [0.15, "#67c6d9"],
    [0.37, "#8ad8ca"],
    [0.61, "#8ad8ca"],
    [0.84, "#84cadb"],
    [0.913, "#ffbe5c"],
  ]) {
    c.fillStyle = color;
    c.beginPath();
    c.arc(x(n), 19, 3.4, 0, Math.PI * 2);
    c.fill();
  }
  const px = x(1 - state.back / 1800);
  c.fillStyle = state.back ? "#ffc05f" : "#5be3df";
  c.fillRect(px - 1, 6, 2, 26);
  c.beginPath();
  c.moveTo(px - 5, 6);
  c.lineTo(px + 5, 6);
  c.lineTo(px, 13);
  c.fill();
  $("#cursor").value = 1800 - state.back;
  $("#now").textContent = clock(state.sec);
  $("#time").textContent = clock(state.sec - state.back);
  $("#play").innerHTML = icon(state.replaying ? "pause" : "play");
  $("#speed").textContent = state.rate + "×";
}
function seek(back, play = false) {
  state.back = Math.max(0, back);
  state.replaying = play && state.back > 0;
  clearDraft();
  render();
}
function simControls() {
  const e = state.env;
  const switches = (items, attr, active) =>
    `<div class="segment">${items.map((x) => `<button class="${active === x ? "on" : ""}" data-${attr}="${x}">${x}</button>`).join("")}</div>`;
  const knob = (name, label, max, step, suffix) =>
    `<label class="label" for="${name}">${label}<output id="${name}-out">${e[name]} ${suffix}</output></label><input id="${name}" data-unit="${suffix}" type="range" min="0" max="${max}" value="${e[name]}" step="${step}">`;
  $("#sim-body").innerHTML =
    `<div class="section"><div class="row"><small>Scenario</small><em>SC-01 · 960 mm</em></div>
 ${switches(["Light", "Gorge", "Swell"], "preset", e.preset || "Gorge")}
 ${knob("wind", "Wind", 18, 0.2, "m/s")}
 ${knob("wave", "Swell", 1.4, 0.05, "m")}</div>
 <div class="section"><div class="row"><small>Radio</small><em>SC-01</em></div>
 ${switches(["Auto", "LoRa", "Offline"], "link", e.link)}
 ${knob("delay", "Latency", 3000, 20, "ms")}
 ${knob("loss", "Loss", 100, 1, "%")}</div>
 <div class="section"><div class="row"><small>Nav lights</small><button class="mini outline ${e.navLights ? "on" : ""}" aria-pressed="${e.navLights}" data-act="lights" data-tip="SC-01 scripted group indication. Observe the received status after the simulated transmission.">${icon("lamp")}${e.navLights ? "On" : "Off"}</button></div></div>
 <div class="section"><div class="row"><small>Faults</small><button class="mini" data-act="reset-faults">Clear</button></div>
 <div class="twocol">${["Wind sensor", "Helm", "Leak", "Cat-M"].map((k) => `<button data-fault="${k}" class="outline ${e.faults.includes(k) ? "on" : ""}">${k}</button>`).join("")}</div></div>`;
  $("#freeze").innerHTML = icon(state.paused ? "play" : "pause");
}
function view(mode, disarm = true) {
  if (disarm) clearDraft();
  state.view = mode;
  document.body.classList.toggle("sim", mode === "sim");
  document.body.classList.remove(
    "no-fleet",
    "no-inspect",
    "mobile-info",
    "mobile-fleet",
  );
  $("#simulation").hidden = mode !== "sim";
  $$("[data-view]").forEach((b) => {
    b.className =
      b.dataset.view === mode ? (mode === "sim" ? "sim-on" : "on") : "";
  });
  if (mode === "sim") simControls();
  if (mode === "plan") {
    state.selected = state.objects[0].id;
    document.body.classList.add("plan");
  } else document.body.classList.remove("plan");
  render();
}
function layout() {
  $("#panels").innerHTML =
    [
      ["fleet", "Fleet"],
      ["inspect", "Inspector"],
      ["time", "Timeline"],
    ]
      .map(
        ([k, name]) =>
          `<button data-hide="${k}">${icon(document.body.classList.contains("no-" + k) ? "plus" : "check")}${name}</button>`,
      )
      .join("") +
    `<button data-act="reset-layout">${icon("layout")}Reset layout</button>`;
}
function togglePanel(k) {
  if (k === "sim") {
    view("ops");
    return;
  }
  if (k === "fleet" && innerWidth <= 850)
    document.body.classList.toggle("mobile-fleet");
  else if (k === "inspect" && innerWidth <= 650)
    document.body.classList.toggle("mobile-info");
  else document.body.classList.toggle("no-" + k);
}
function resizeGrip(id, css, sign, min, max) {
  const el = $(id);
  const change = (v) => {
    if (!Number.isFinite(v)) return;
    const px = Math.max(min, Math.min(max, v));
    document.documentElement.style.setProperty(css, px + "px");
    state.dims[css] = px;
  };
  change(state.dims[css]);
  let drag = null;
  el.onpointerdown = (e) => {
    drag = [e.clientX, el.parentElement.clientWidth];
    el.setPointerCapture(e.pointerId);
  };
  el.onpointermove = (e) => {
    if (drag) change(drag[1] + sign * (e.clientX - drag[0]));
  };
  el.onpointerup = el.onpointercancel = () => {
    drag = null;
    persist();
  };
  el.onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
      change(
        el.parentElement.clientWidth +
          (e.key === "ArrowRight" ? 10 : -10) * sign,
      );
      persist();
    }
  };
}
function actions(act) {
  switch (act) {
    case "cancel":
      clearDraft();
      document.body.classList.remove("mobile-info");
      break;
    case "assign":
      return assign();
    case "quick":
      return assign(true);
    case "dispatch":
      return dispatch();
    case "save":
      return saveObject();
    case "edit":
      if (!state.back) state.draft = structuredClone(getObj());
      break;
    case "all":
      state.review.ids = fleet.filter((v) => !blocked(v)).map((v) => v.id);
      break;
    case "review":
      state.review.stage = 1;
      break;
    case "back":
      if (state.review.fast) state.review = null;
      else if (state.review.stage) {
        state.review.stage = 0;
        state.review.ok = [];
      } else state.review = null;
      break;
    case "center":
      chart.navigate("focus", getObj()?.points[0] || reported(current()));
      return;
    case "undo":
      state.draft.points.pop();
      break;
    case "loiter":
      return draft("Loiter");
    case "sim":
      return view(state.view === "sim" ? "ops" : "sim");
    case "live":
      return seek(0);
    case "lights":
      state.env.navLights = !state.env.navLights;
      simControls();
      break;
    case "reset-faults":
      state.env.faults = [];
      state.review = null;
      simControls();
      break;
    case "reset-layout":
      for (const k of ["--right", "--fleet"])
        document.documentElement.style.removeProperty(k);
      state.dims = {};
      persist();
      document.body.classList.remove("no-time");
      return view("ops");
  }
  render();
}
function showTip(e) {
  const b = e.target.closest("[data-tip]");
  if (!b) return;
  const tip = $("#hint");
  tip.textContent = b.dataset.tip;
  tip.hidden = false;
  const r = b.getBoundingClientRect();
  tip.style.left =
    Math.max(5, Math.min(r.left, innerWidth - tip.offsetWidth - 6)) + "px";
  tip.style.top =
    (r.bottom + tip.offsetHeight + 10 < innerHeight
      ? r.bottom + 7
      : r.top - tip.offsetHeight - 7) + "px";
}
function events() {
  let timer;
  const stopTip = () => {
    clearTimeout(timer);
    $("#hint").hidden = true;
  };
  document.addEventListener("pointerover", (e) => {
    stopTip();
    if (e.pointerType !== "touch") timer = setTimeout(() => showTip(e), 490);
  });
  document.addEventListener("pointerout", stopTip);
  document.addEventListener("focusin", (e) => {
    if (e.target.matches(":focus-visible")) showTip(e);
  });
  document.addEventListener("focusout", stopTip);
  document.addEventListener("pointerdown", (e) => {
    stopTip();
    if (e.pointerType === "touch") timer = setTimeout(() => showTip(e), 540);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      clearDraft();
      $("#panels").hidden = true;
      stopTip();
      render();
    }
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b?.id !== "layout") $("#panels").hidden = true;
    if (!b) return;
    stopTip();
    const d = b.dataset;
    if (d.act) return actions(d.act);
    if (d.hide) return togglePanel(d.hide);
    if (d.view) return view(d.view);
    if (d.map) return chart.navigate(d.map);
    if (d.tool) return d.tool === "pointer" ? actions("cancel") : draft(d.tool);
    if (d.vessel) return focusBoat(d.vessel);
    if (d.object) return openObject(d.object);
    if (d.radius) {
      state.draft.radius = +d.radius;
      render();
      return;
    }
    if (d.choose) {
      openObject(d.choose);
      return assign();
    }
    if (d.target) {
      if (blocked(fleet.find((v) => v.id === d.target))) return;
      const r = state.review,
        field = r.stage ? "ok" : "ids";
      r[field] = r[field].includes(d.target)
        ? r[field].filter((id) => id !== d.target)
        : [...r[field], d.target];
      return render();
    }
    const env = state.env;
    if (d.fault || d.link || d.preset) {
      if (d.fault)
        env.faults = env.faults.includes(d.fault)
          ? env.faults.filter((k) => k !== d.fault)
          : [...env.faults, d.fault];
      if (d.link) env.link = d.link;
      if (d.preset) {
        env.preset = d.preset;
        [env.wind, env.wave] = {
          Light: [3, 0.1],
          Gorge: [7.2, 0.35],
          Swell: [14, 1.1],
        }[d.preset];
      }
      state.review = null;
      simControls();
      return render();
    }
    switch (b.id) {
      case "instrument-switch":
        return telemetry.switchView();
      case "layout":
        layout();
        $("#panels").hidden = !$("#panels").hidden;
        break;
      case "add-object":
        return draft("Site");
      case "mode":
      case "latest":
        return seek(0);
      case "play":
        return seek(state.back || 1800, !state.replaying);
      case "speed":
        state.rate = state.rate === 8 ? 1 : state.rate * 2;
        timeline();
        break;
      case "freeze":
        state.paused = !state.paused;
        simControls();
        telemetry.update();
        break;
    }
  });
  $("#cursor").oninput = (e) => seek(1800 - Number(e.target.value));
  $("#sim-body").oninput = (e) => {
    state.env[e.target.id] = Number(e.target.value);
    $("#" + e.target.id + "-out").textContent =
      e.target.value + " " + e.target.dataset.unit;
  };
  $("#inspect-content").oninput = (e) => {
    if (e.target.id === "object-name" && state.draft) {
      state.draft.name = e.target.value;
      $$('[data-act="save"]').forEach(
        (b) => (b.disabled = !valid(state.draft) || !e.target.value.trim()),
      );
      chart.paint();
    }
  };
  resizeGrip("#fleet-grip", "--fleet", 1, 198, 390);
  resizeGrip("#inspect-grip", "--right", -1, 224, 440);
  new ResizeObserver(timeline).observe($("#ticks"));
}
let renderBoat;
function run() {
  if (!state.paused) state.sec++;
  if (state.back && !state.paused) state.back = Math.min(1800, state.back + 1);
  const e = state.env;
  let redraw = false;
  for (const v of fleet) {
    if (v === fleet[0] && (e.link === "Offline" || e.loss === 100)) {
      if (v.link !== "Lost") {
        state.review = null;
        redraw = true;
      }
      v.link = "Lost";
    }
    if (!v.run || state.paused || blocked(v)) continue;
    const r = v.run,
      dt = state.sec - r.start - e.delay / 1000;
    const t = v.goal.points[0],
      p = r.from;
    const phase =
      dt < 1 ? 0 : dt < 2 ? 1 : dt < 3 ? 2 : dt < 10 ? 3 : dt < 12 ? 4 : 5;
    if (r.step !== phase) {
      r.step = phase;
      v.mode = [
        "Queued",
        "Received",
        "Applied",
        "Transit",
        "Arrived",
        v.goal.kind === "Loiter" ? "Loiter" : "On site",
      ][phase];
      v.receipts.push([state.sec, r.label, v.mode]);
      redraw = true;
    }
    if (phase >= 3) {
      const u = Math.min(1, (dt - 3) / 7);
      const a = (dt - 12) * 0.25;
      const q =
        phase === 5 && v.goal.kind === "Loiter"
          ? [
              t[0] + v.goal.radius * Math.cos(a),
              t[1] + v.goal.radius * Math.sin(a),
            ]
          : t.map((x, i) => x * u + p[i] * (1 - u));
      const last = v.path.at(-1);
      if (Math.hypot(last[0] - q[0], last[1] - q[1]) > 0.5) {
        v.course =
          (Math.round(
            (Math.atan2(q[0] - last[0], q[1] - last[1]) * 180) / Math.PI,
          ) +
            360) %
          360;
        v.path.push(q);
        if (v.path.length > 60) v.path.shift();
        redraw = true;
      }
    }
  }
  if (!state.paused) {
    const changed = plotter.receive();
    if (changed) redraw = true;
  }
  plotter.record();
  if (state.replaying) seek(state.back - state.rate, true);
  else if (redraw && !state.back && !state.draft && !state.review) render();
  else {
    timeline();
    plotter.tick();
    reportAges();
    telemetry.update();
  }
}
async function boot() {
  const raw = await reach();
  $$(".icon,i[data-i]").forEach((el) => (el.innerHTML = icon(el.dataset.i)));
  $("#drawbar").innerHTML = Object.entries({
    pointer: "Select or drag the chart · Esc",
    Site: "Collection site · drop a point",
    Zone: "Zone · outline a polygon",
    Hazard: "Hazard · mark an exclusion",
    Transect: "Transect · draw a line",
    Loiter: "Loiter here · pick a location. Sample radii only.",
  })
    .map(
      ([key, tip]) =>
        `${key === "Site" || key === "Loiter" ? "<hr>" : ""}<button data-tool="${key}" aria-label="${key}" data-tip="${tip}">${icon(key)}</button>`,
    )
    .join("");
  $$("button[data-tip]").forEach((b) => {
    if (!b.innerText && !b.hasAttribute("aria-label"))
      b.setAttribute("aria-label", b.dataset.tip);
  });
  plotter.mount();
  chart.init(raw);
  if (plotter.on("forecast")) chart.navigate("weather");
  events();
  view("ops");
  let start = performance.now(),
    last = 0,
    t = 0;
  function frame(n) {
    if (state.view === "sim" && n - last > 40) {
      renderBoat ??= viewport(raw.body);
      if (!state.paused) t += Math.min((n - last) * 0.001, 0.15);
      renderBoat(t, state.env.wind, state.env.wave);
      last = n;
      $("#truth").textContent = "SC-01 · " + clock(state.sec);
    }
    if (n - start > 1000) {
      start = n;
      run();
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
boot().catch((e) => {
  console.error(e);
  notify("Local dataset unavailable");
});
