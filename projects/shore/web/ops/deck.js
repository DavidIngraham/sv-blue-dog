// One display spine for anonymous observations, browser exercises and authorized
// stations. Commands, identity and simulation are supplied only by their mode.
import { workspace } from "./workspace.js";
import { reach } from "./reach.js";
import { mountChart } from "./chart.js";
import { esc, fmt } from "../display.js";
let key, raw, hooks;
const render = (...args) => hooks.render(...args);
const disarmLayout = () => hooks.disarmLayout?.();
const view = (mode) => hooks.view?.(mode);
const $ = (s) => document.querySelector("#station")?.querySelector(s),
  $$ = (s) => [...document.querySelector("#station").querySelectorAll(s)];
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

const pad = (n) => String(n).padStart(2, "0");
const hdg = (n) =>
  Number.isFinite(n) ? String(Math.round(n) % 360).padStart(3, "0") + "°" : "—";
const clock = (t) =>
  Number.isFinite(t) ? new Date(t * 1000).toISOString().slice(11, 19) : "—";
const name = (id) => (/^sc\d{2}$/.test(id) ? "SC-" + id.slice(2) : id);
const number = Number.isFinite;
const fleet = [],
  chart = {},
  plotter = {};
const state = {
  focus: null,
  objects: [],
  versions: [],
  draft: null,
  selected: null,
  review: null,
  view: "ops",
  sec: 0,
  back: 0,
  replaying: false,
  rate: 1,
  dims: {},
  paused: false,
  connected: false,
};
const current = () => fleet.find((v) => v.id === state.focus);
const local = ([lon, lat]) => [
  (lon - raw.ox) * raw.sx,
  (lat - raw.oy) * raw.sy,
];
const degrees = ([x, y]) => [raw.ox + x / raw.sx, raw.oy + y / raw.sy];
const validLocation = ([lon, lat]) =>
  number(lon) && number(lat) && Math.abs(lon) <= 180 && Math.abs(lat) <= 90;
const geoPosition = (o) =>
  o && validLocation([o.lon_deg, o.lat_deg])
    ? local([o.lon_deg, o.lat_deg])
    : null;
const reported = (v) => v?.path?.at(-1);
const historyOf = (v) => v.path;
const age = (v) =>
  !number(v?.age)
    ? "—"
    : v.age >= 60
      ? Math.floor(v.age / 60) + "m" + pad(v.age % 60)
      : v.age + "s";
function persist() {
  try {
    localStorage.setItem(
      key,
      JSON.stringify({
        dims: state.dims,
        dock: state.dock,
        panels: hiddenPanels(),
        focus: state.focus,
      }),
    );
  } catch {
    notify("Layout · session only");
  }
}
const hiddenPanels = () =>
  ["fleet", "inspect", "time"].filter((p) =>
    document.body.classList.contains("no-" + p),
  );
const published = () => (state.back ? state.replayAt : state.sec);
let noticeTimer;
function notify(text) {
  const n = $("#notice");
  n.textContent = text;
  n.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (n.hidden = true), 2300);
}
function vessel(v) {
  const turn = v.heading ?? v.course;
  return `<i class="vessel" style="transform:rotate(${turn ?? 0}deg);color:${v.stale ? "var(--amber)" : v.id === state.focus ? "var(--sea)" : "#bad4e5"}"><svg viewBox="0 0 24 24">${number(turn) ? '<path d="M12 2 20 21 12 17 4 21Z" fill="currentColor"/>' : '<circle cx="12" cy="12" r="6" fill="none" stroke="currentColor" stroke-width="2"/>'}</svg></i>`;
}
function ledger() {
  const change = (id, markup) => {
    const root = $(id);
    if (root.dataset.markup !== markup) {
      root.innerHTML = markup;
      root.dataset.markup = markup;
    }
  };
  $("#count").textContent = pad(fleet.length);
  const recent = fleet.filter(
    (v) => v.sample && number(v.age) && v.age >= 0 && v.age <= 30,
  ).length;
  const indicator = $("#fleet-fresh");
  const delayed = fleet.filter(
    (v) => v.link === "LoRa" && number(v.age) && v.age > 30,
  );
  indicator.dataset.tip = state.public
    ? "Public vessel positions observed within 30 seconds of the displayed time"
    : `Last sensor capture within 30 s · LoRa over 30 s: ${delayed.length} · over 120 s: ${delayed.filter((v) => v.age > 120).length} · held contacts do not count`;
  indicator.textContent = state.connected
    ? state.public && !fleet.length
      ? ""
      : `≤30s ${recent}/${fleet.length}`
    : "Offline";
  indicator.classList.toggle(
    "amber",
    !state.connected || recent < fleet.length,
  );
  $("#manifest").classList.toggle("dense", fleet.length >= 10);
  change(
    "#manifest",
    (state.public
      ? '<div class="fleet-head"><span>Vessel · HDG</span><span>m/s</span><span>Age</span></div>'
      : '<div class="fleet-head"><span>Vessel · COG</span><span>Wh</span><span>Age</span></div>') +
      fleet
        .map(
          (
            v,
          ) => `<button class="member ${v.id === state.focus ? "selected" : ""}" data-vessel="${esc(v.id)}" data-tip="${esc([v.caption, v.mode, v.sample?.payload?.link_reason, age(v) + " since fix", ...v.faults].filter(Boolean).join(" · "))}">
 ${vessel(v)}<span class="name">${esc(v.name)} <em>${hdg(state.public ? v.heading : v.course)}</em></span>
 <span class="charge">${state.public ? fmt(v.speed, 2) : fmt(v.charge, 0)}</span><span class="age ${v.stale ? "amber" : ""}">${age(v)}</span>
 <span class="status ${v.stale || v.faults.length ? "amber" : ""}">${v.faults.length ? '<i class="rx-alert">!</i>' : ""}${esc(!v.stale && v.rail || v.mode)}</span><span class="link ${v.age > 30 ? "amber" : ""}">${v.age > 30 ? "! " : ""}${esc(v.link)}</span></button>`,
        )
        .join("") || "<em>No vessels</em>",
  );
  if (state.public) return;
  $("#objects-count").textContent = pad(state.objects.length);
  change(
    "#objects",
    state.objects
      .map(
        (o) =>
          `<button class="object ${state.selected === o.id ? "selected" : ""}" data-object="${esc(o.id)}" data-tip="${esc(o.id)} · revision ${o.rev}"><i class="${o.kind === "Hazard" ? "red" : o.kind === "Zone" ? "cyan" : "muted"}">${icon(o.kind === "Mission" ? "layers" : o.kind)}</i><b>${esc(o.name)}</b><small>r${o.rev}</small></button>`,
      )
      .join("") ||
      '<div class="section twocol"><button class="outline" data-tool="Site">+ Site</button><button class="outline" data-tool="Zone">+ Zone</button></div>',
  );
}
function showInspector() {
  document.body.classList.remove("no-inspect");
  document.body.classList.add("mobile-info");
  if (innerWidth <= 850 && state.view === "sim") {
    state.view = "ops";
    document.body.classList.remove("sim");
    $("#simulation").hidden = true;
    hooks.syncModes?.();
  }
}
function focusBoat(id) {
  if (!fleet.some((v) => v.id === id)) return;
  hooks.clearDraft?.();
  state.showService = false;
  state.focus = id;
  persist();
  hooks.focus?.(id);
  if (reported(current())) chart.navigate("focus", reported(current()));
  document.body.classList.remove("mobile-fleet");
  if (!$("#simulation.research")) showInspector();
  render();
}
function timeline() {
  const span = state.span || 1800;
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
    if (
      !$("#cursor").disabled &&
      i % 15 === 0 &&
      (w > 480 || i % 45 === 0) &&
      (span >= 6 || i === 0 || i === 90)
    ) {
      c.fillStyle = "#9fb6c8";
      c.textAlign = i === 0 ? "left" : i === 90 ? "right" : "center";
      c.fillText(
        clock(state.sec - span + (span * i) / 90).slice(
          span <= 300 ? 3 : 0,
          span <= 300 ? 8 : 5,
        ),
        line,
        43,
      );
    }
  }
  for (const task of hooks.ticks?.() ?? current()?.tasks ?? []) {
    if (
      (task.utc_s ?? task.issued_utc) < state.sec - span ||
      (task.utc_s ?? task.issued_utc) > published()
    )
      continue;
    c.fillStyle = task.state === "rejected" ? "#ffbe5c" : "#8ad8ca";
    c.beginPath();
    c.arc(
      x(1 - (state.sec - (task.utc_s ?? task.issued_utc)) / span),
      19,
      3.4,
      0,
      Math.PI * 2,
    );
    c.fill();
  }
  const px = x(1 - state.back / span);
  c.fillStyle = state.back ? "#ffc05f" : "#5be3df";
  c.fillRect(px - 1, 6, 2, 26);
  c.beginPath();
  c.moveTo(px - 5, 6);
  c.lineTo(px + 5, 6);
  c.lineTo(px, 13);
  c.fill();
  $("#cursor").max = span;
  $("#cursor").value = span - state.back;
  $("#cursor").setAttribute("aria-valuetext", clock(published()) + " UTC");
  $("#now").textContent = clock(state.public ? published() : state.sec);
  $("#time").textContent = clock(state.sec - state.back);
  $("#play").innerHTML = icon(state.replaying ? "pause" : "play");
  $("#speed").textContent = state.rate + "×";
}
// Store only presentation settings. The restored arrangement is independent
// of operational mode, granted devices, selected targets and pending reviews.
const panels = {
  fleet: ["Left", "Right"],
  simulator: ["Left", "Right"],
  lead: ["Vessel", "Sailing", "Receipts"],
};
function arrange(saved) {
  state.dock = {
    fleet: saved?.fleet === "Right" ? "Right" : "Left",
    simulator: saved?.simulator === "Left" ? "Left" : "Right",
    lead: panels.lead.includes(saved?.lead) ? saved.lead : "Vessel",
  };
  const desk = $("#workspace");
  desk.dataset.fleet = state.dock.fleet;
  desk.dataset.truth = state.dock.simulator;
}
function chooseDock(key, choice) {
  if (hooks.working?.() || !panels[key]?.includes(choice)) return;
  disarmLayout();
  arrange({ ...state.dock, [key]: choice });
  $("#inspect-content").scrollTop = 0;
  persist();
  layout();
  render();
  $("#panels")
    .querySelector(`[data-dock="${key}"][data-choice="${choice}"]`)
    ?.focus({ preventScroll: true });
}
function layout() {
  const options = (key, label, tip) =>
    `<div class="dock-row ${key}" role="group" aria-label="${label}"><small>${label}</small><div>${panels[key].map((choice) => `<button data-dock="${key}" data-choice="${choice}" aria-pressed="${state.dock[key] === choice}" data-tip="${tip}">${choice}</button>`).join("")}</div></div>`;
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
    options(
      "fleet",
      "Fleet side",
      "The inspector docks on the opposite side of the chart.",
    ) +
    (state.demo
      ? options(
          "simulator",
          "Simulation side",
          "Position simulator truth outside the operational panels.",
        )
      : "") +
    (state.public
      ? ""
      : options(
          "lead",
          "Inspector first",
          "Keep all readouts and show this group first in the selected vessel.",
        )) +
    `<button data-act="reset-layout">${icon("layout")}Reset layout</button>`;
}
function togglePanel(k) {
  disarmLayout();
  if (k === "sim") {
    view("ops");
    return;
  }
  if (
    k === "fleet" &&
    (innerWidth <= 850 || (state.view === "sim" && innerWidth <= 1100))
  )
    document.body.classList.toggle("mobile-fleet");
  else if (k === "inspect" && state.view === "sim" && innerWidth <= 850)
    return showInspector();
  else if (k === "inspect" && innerWidth <= 650)
    document.body.classList.toggle("mobile-info");
  else document.body.classList.toggle("no-" + k);
  persist();
}
function resizeGrip(id, css, min, max) {
  // A grip always faces the chart, including after swapping the panels.
  const direction = () => {
    if (css === "--sim") return state.dock.simulator === "Left" ? 1 : -1;
    return (css === "--fleet") === (state.dock.fleet === "Left") ? 1 : -1;
  };
  const el = $(id);
  const change = (v) => {
    if (!Number.isFinite(v)) return;
    const px = Math.max(min, Math.min(max, v));
    document.documentElement.style.setProperty(
      "--desk" + css.slice(1),
      px + "px",
    );
    state.dims[css] = px;
  };
  change(state.dims[css]);
  let drag = null;
  el.onpointerdown = (e) => {
    disarmLayout();
    drag = [e.clientX, el.parentElement.offsetWidth];
    el.setPointerCapture(e.pointerId);
  };
  el.onpointermove = (e) => {
    if (drag) change(drag[1] + direction() * (e.clientX - drag[0]));
  };
  el.onpointerup = el.onpointercancel = () => {
    drag = null;
    persist();
  };
  el.onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
      disarmLayout();
      e.preventDefault();
      change(
        el.parentElement.offsetWidth +
          (e.key === "ArrowRight" ? 10 : -10) * direction(),
      );
      persist();
    }
  };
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
  document.querySelector("#station").addEventListener("pointerover", (e) => {
    stopTip();
    if (e.pointerType !== "touch") timer = setTimeout(() => showTip(e), 490);
  });
  document.querySelector("#station").addEventListener("pointerout", stopTip);
  document.querySelector("#station").addEventListener("focusin", (e) => {
    if (e.target.matches(":focus-visible")) showTip(e);
  });
  document.querySelector("#station").addEventListener("focusout", stopTip);
  document.querySelector("#station").addEventListener("pointerdown", (e) => {
    stopTip();
    if (e.pointerType === "touch") timer = setTimeout(() => showTip(e), 540);
  });
  document.querySelector("#station").addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      hooks.clearDraft?.();
      $("#layer-menu").hidden = true;
      $("#layers").setAttribute("aria-expanded", "false");
      $("#pick-boat").hidden = true;
      $("#panels").hidden = true;
      stopTip();
      render();
    }
  });
  document.querySelector("#station").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b?.id !== "access" && $("#account")) $("#account").hidden = true;
    if (b?.id !== "layout" && !b?.dataset.dock) $("#panels").hidden = true;
    if (!b) return;
    stopTip();
    const d = b.dataset;

    if (d.act === "reset-layout") {
      disarmLayout();
      arrange();
      for (const k of ["--right", "--fleet", "--sim"])
        document.documentElement.style.removeProperty("--desk" + k.slice(1));
      state.dims = {};
      state.dial = false;
      document.body.classList.remove(
        "no-time",
        "no-inspect",
        "no-fleet",
        "mobile-info",
        "mobile-fleet",
      );
      persist();
      if (state.public) return render();
      return view("ops");
    }
    if (d.dock) return chooseDock(d.dock, d.choice);
    if (d.hide) return togglePanel(d.hide);
    if (d.view) return view(d.view);
    if (d.map)
      return hooks.navigate ? hooks.navigate(d.map) : chart.navigate(d.map);
    if (d.vessel) return focusBoat(d.vessel);
    switch (b.id) {
      case "layout":
        layout();
        $("#panels").hidden = !$("#panels").hidden;
        break;
      case "mode":
      case "latest":
        return seek(0);
      case "play":
        return seek(
          state.back ||
            state.span ||
            Math.min(
              1800,
              Math.max(
                5,
                state.sec - (current()?.history[0]?.utc_s || state.sec),
              ),
            ),
          !state.replaying,
        );
      case "speed":
        state.rate = state.rate === 8 ? 1 : state.rate * 2;
        timeline();
        break;
      default:
        hooks.command?.(b, d);
    }
  });
  $("#cursor").oninput = (e) =>
    seek((state.span || 1800) - Number(e.target.value));
  resizeGrip("#fleet-grip", "--fleet", 198, 390);
  resizeGrip("#inspect-grip", "--right", 224, 440);
  if (state.demo) {
    $("#simulation").insertAdjacentHTML(
      "beforeend",
      `<div id="sim-grip" class="grip" role="separator" aria-label="Resize simulation" aria-orientation="vertical" tabindex="0" data-tip="Drag to resize. Arrow keys adjust panel width."></div>`,
    );
    resizeGrip("#sim-grip", "--sim", 246, 510);
  }
  new ResizeObserver(timeline).observe($("#ticks"));
}

function seek(back, play = false) {
  const desired = Math.max(0, Math.min(state.span || 1800, back));
  state.back = desired;
  state.replayAt = state.sec - desired;
  state.replaying = play && !!desired;
  return hooks.seek();
}

// Modes share playhead behavior. The active feed alone supplies its latest
// timestamp and reconstructs the requested cut from its own observations.
function startClock() {
  setInterval(() => {
    if (document.hidden || hooks.busy?.()) return;
    if (state.replaying) {
      const target = state.replayAt + state.rate;
      if (target >= state.sec) return seek(0);
      state.replayAt = target;
      state.back = state.sec - target;
    }
    hooks.tick();
  }, 1000);
}
async function initDeck(storageKey, adapter) {
  hooks = adapter;
  key = storageKey;
  const station = document.querySelector("#station");
  station.innerHTML = workspace(state.public, state.demo);
  let prefs = {};
  try {
    prefs = JSON.parse(localStorage.getItem(key)) || {};
  } catch {}
  arrange(prefs.dock);
  state.dims = prefs.dims || {};
  state.focus = prefs.focus || null;
  $$("i[data-i]").forEach((el) => (el.innerHTML = icon(el.dataset.i)));
  raw = await reach();
  return prefs;
}
function restorePanels(prefs) {
  for (const p of prefs.panels || [])
    if (["time", "inspect", "fleet"].includes(p))
      document.body.classList.add("no-" + p);
}
function activateChart(edit = {}) {
  $$("button[data-tip]").forEach((b) => {
    if (!b.innerText && !b.hasAttribute("aria-label"))
      b.ariaLabel = b.dataset.tip;
  });
  Object.assign(
    chart,
    mountChart({
      fleet,
      state,
      plotter,
      current,
      reported,
      historyOf,
      render,
      focusBoat,
      ...edit,
    }),
  );
  plotter.mount?.();
  chart.init(raw);
  events();
}
export {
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
};
