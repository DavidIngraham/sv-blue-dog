// Read-only adapter for the Fleet deck. Never receives a station session or
// simulation handle. All observations come from public projections.
import {
  $,
  $$,
  icon,
  hdg,
  clock,
  name,
  pad,
  number,
  fleet,
  chart,
  state,
  current,
  plotter,
  reported,
  geoPosition,
  age,
  published,
  notify,
  ledger,
  focusBoat,
  showInspector,
  timeline,
  seek,
  startClock,
  initDeck,
  activateChart,
  restorePanels,
} from "./deck.js";
import { esc, fmt, utc, download, sha256 } from "../display.js";
import { measurements, csv } from "../science.js";

const publicRead = {
  credentials: "omit",
  mode: "same-origin",
  cache: "no-store",
  redirect: "error",
};
const byTime = (a, b) => a.utc_s - b.utc_s || a.id - b.id;
const observed = (e) =>
  Number.isSafeInteger(e?.utc_s) &&
  e.utc_s > 0 &&
  e.utc_s < 8.64e12 &&
  typeof e.vessel_id === "string" &&
  e.vessel_id.length > 0 &&
  Number.isSafeInteger(e.id);

async function archive(digest) {
  const res = await fetch(
    new URL("../recording.json", import.meta.url),
    publicRead,
  );
  if (!res.ok) throw Error("Recording unavailable");
  const bytes = await res.arrayBuffer();
  if ((await sha256(bytes)) !== digest)
    throw Error("Recording digest mismatch");
  const data = JSON.parse(new TextDecoder().decode(bytes));
  if (data.demo !== true) throw Error("Invalid recording");
  return { ...data, terrain: true };
}

// Replace both sets together so a withdrawal (including an old ID) also
// removes an observation from playback, plots, lists and exports.
async function feed(signal) {
  const load = async (endpoint, key) => {
    let next = 0;
    const rows = [];
    for (;;) {
      const res = await fetch(
        "/api/v1/public/" + endpoint + "?limit=500&after=" + next,
        { ...publicRead, signal },
      );
      if (!res.ok) throw Error("Public feed unavailable");
      const data = await res.json();
      if (!Array.isArray(data[key])) throw Error("Invalid projection");
      rows.push(...data[key]);
      // Science pages can end early at the server's byte cap. Only an
      // empty response proves that no later eligible sample remains.
      if (!data[key].length || (key === "tracks" && data[key].length < 500))
        return {
          rows,
          now: data.station_utc,
          demo: data.demo,
          terrain: res.headers.get("X-Blue-Terrain") === "1",
        };
      if (!Number.isSafeInteger(data.next) || data.next <= next)
        throw Error("Invalid cursor");
      next = data.next;
    }
  };
  const [positions, events] = await Promise.all([
    load("tracks", "tracks"),
    load("science", "events"),
  ]);
  if (positions.demo !== events.demo || typeof positions.demo !== "boolean")
    throw Error("Feed changed");
  return {
    tracks: positions.rows,
    science: events.rows,
    now: positions.now,
    demo: positions.demo,
    terrain: positions.terrain,
  };
}

export async function mountWatch({ root, recording }) {
  state.public = true;
  let tracks = [],
    observations = [],
    synthetic = false,
    hasTerrain = false,
    terrain,
    opening,
    follow = false,
    trail = true,
    estimates = true,
    first = true,
    connectedAt,
    epoch,
    now = 0,
    request,
    series = "",
    filterFrom = "",
    filterTo = "",
    vesselId;
  const weather = document.querySelector('meta[name="weather"]')?.content;
  const prefs = await initDeck("blue.watch.layout." + location.pathname, {
    render,
    seek: () => project(),
    tick,
    command,
    navigate,
    ticks: () => (estimates ? current()?.science : []),
    focus: () => {
      series = "";
      filterFrom = "";
      filterTo = "";
    },
  });
  $("#map").ariaLabel = "Public vessel chart. Arrows pan. Plus and minus zoom.";
  $("#layers").dataset.tip = "Tracks, observations and chart view";
  $("#credit").dataset.tip =
    "Display only · NOAA electronic chart and USGS 3DEP";
  $("#drawbar").innerHTML = `
    <button data-hide="fleet" aria-label="Fleet" data-tip="Show or hide fleet">${icon("fleet")}</button>
    <button data-hide="inspect" aria-label="Inspector" data-tip="View selected vessel">${icon("dial")}</button><hr>
    <button id="watch-follow" aria-label="Follow" aria-pressed="false" data-tip="Follow this vessel at each reported position">${icon("focus")}</button>
    <button id="terrain" aria-label="Terrain" aria-pressed="false" data-tip="Local 3D terrain and aerial imagery" hidden>${icon("cube")}</button>
    <button id="tilt" aria-label="Tilt" aria-pressed="true" data-tip="Toggle oblique and top-down views" hidden>${icon("underside")}</button>`;
  $("#chart").insertAdjacentHTML(
    "afterbegin",
    '<div id="terrain-layer" aria-label="3D terrain" hidden></div>',
  );
  $("#layer-menu").innerHTML = `<div class="plot-section">
    <small>Public layers</small>
    <button id="watch-track">${icon("pulse")}Reported tracks</button>
    <button id="watch-estimates">${icon("Site")}Observation points</button>
    <button id="watch-relief" hidden>${icon("cube")}3D terrain</button>
  </div>`;
  $("#inspect-content").innerHTML =
    `<div class="bar"><i>${icon("dial")}</i><b id="watch-id"></b><div class="flex"></div>
      <button data-hide="inspect" aria-label="Collapse inspector" data-tip="Collapse inspector">${icon("right")}</button></div>
    <div id="watch-fix"></div>
    <section class="section" id="watch-observations">
      <div class="row"><b id="watch-product"></b><em id="watch-total"></em></div>
      <select id="watch-series" aria-label="Measurement and unit"></select>
      <div id="watch-plot"></div>
      <details id="watch-filter"><summary>UTC dates</summary>
        <label>From<input type="date" id="watch-from"/></label>
        <label>To<input type="date" id="watch-to"/></label>
      </details>
      <div class="row" id="watch-download"><small>Export</small>
        <button id="watch-csv" class="outline" data-tip="Visible measurements for this vessel, including time, position and uncertainty">CSV</button>
        <button id="watch-json" class="outline" data-tip="Source records containing these measurements">JSON</button></div>
      <div id="watch-values"></div>
    </section>`;
  $("#watch-series").onchange = (e) => {
    series = e.target.value;
    render();
  };
  $("#watch-from").onchange = (e) => {
    filterFrom = e.target.value;
    render();
  };
  $("#watch-to").onchange = (e) => {
    filterTo = e.target.value;
    render();
  };
  $("#latest").innerHTML = icon("latest") + (recording ? "End" : "Latest");
  $("#latest").dataset.tip = $("#mode").dataset.tip = recording
    ? "End of recording"
    : "Latest public reports";
  if (recording)
    $("#views").insertAdjacentHTML(
      "beforeend",
      `<button id="open-simulator" data-tip="Start the isolated browser exercise with three simulated boats">${icon("cube")}Simulator</button>`,
    );
  Object.assign(plotter, {
    on: (key) => key === "tracks" && trail,
    report: (v) => v || {},
    flow() {},
    start({ xy, circle }) {
      if (!estimates) return;
      for (const e of current()?.science || []) {
        const point = geoPosition(e.payload);
        if (point) circle(xy(point), 3.4, "#0b2435", 1, "#ffe5ab");
      }
    },
  });
  activateChart({ pan: () => setFollow(false) });
  restorePanels(prefs);
  render();
  await refresh();
  startClock();
  if (!recording) {
    setInterval(() => {
      if (!document.hidden && !request) refresh();
    }, 5000);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) refresh();
    });
    addEventListener("pageshow", (e) => {
      if (e.persisted) refresh();
    });
  }

  async function refresh() {
    request?.abort();
    const controller = (request = new AbortController());
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const data = recording
        ? await archive(recording)
        : await feed(controller.signal);
      if (request !== controller) return;
      if (
        !Number.isSafeInteger(data.now) ||
        data.now <= 0 ||
        data.now >= 8.64e12
      )
        throw Error("Unknown station time");
      synthetic = data.demo;
      hasTerrain = data.terrain;
      tracks = data.tracks
        .filter((t) => observed(t) && geoPosition(t) && t.utc_s <= data.now)
        .map((t) => ({
          id: t.id,
          vessel_id: t.vessel_id,
          utc_s: t.utc_s,
          lat_deg: t.lat_deg,
          lon_deg: t.lon_deg,
          heading_deg: number(t.heading_deg) ? t.heading_deg : null,
          speed_mps: number(t.speed_mps) ? t.speed_mps : null,
        }))
        .sort(byTime);
      observations = data.science
        .filter(
          (e) =>
            observed(e) &&
            e.utc_s <= data.now &&
            e.kind === "science" &&
            e.payload?.sample_valid === true &&
            e.payload.datum === "WGS84" &&
            geoPosition(e.payload),
        )
        .map(observation)
        .sort(byTime);
      state.connected = true;
      epoch = now = state.sec = data.now;
      connectedAt = performance.now();
      project();
    } catch (e) {
      if (request !== controller) return;
      tracks = [];
      observations = [];
      state.back = state.sec = 0;
      state.replaying = state.connected = false;
      first = true;
      project();
      notify(recording ? e.message : "Public feed unavailable");
    } finally {
      clearTimeout(timeout);
      if (request === controller) request = null;
    }
  }
  function observation(e) {
    const { id, vessel_id, utc_s, kind, schema } = e;
    const { lat_deg, lon_deg, datum, sample_valid, product_id, depth_m } =
      e.payload;
    return {
      id,
      vessel_id,
      utc_s,
      kind,
      schema,
      payload: {
        lat_deg,
        lon_deg,
        datum,
        sample_valid,
        product_id,
        depth_m,
        measurements: measurements(e).map(
          ({ name, value, unit, uncertainty }) => ({
            name,
            value,
            unit,
            uncertainty,
          }),
        ),
      },
    };
  }
  function tick() {
    if (!state.connected) return;
    if (!recording) {
      state.sec = epoch + Math.floor((performance.now() - connectedAt) / 1000);
      if (state.sec === now && !state.replaying) return;
      now = state.sec;
    } else if (!state.replaying) return;
    project();
  }
  function project() {
    const since = Math.min(
      tracks[0]?.utc_s ?? Infinity,
      observations[0]?.utc_s ?? Infinity,
      state.sec,
    );
    state.span = Math.max(1, state.sec - since);
    if (state.back) {
      state.replayAt = Math.max(since, Math.min(state.replayAt, state.sec));
      state.back = state.sec - state.replayAt;
      if (!state.back) state.replaying = false;
    }
    if (
      recording &&
      first &&
      state.span > 1 &&
      !matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      state.back = state.span;
      state.replayAt = since;
      state.replaying = true;
    }
    const cut = published(),
      byId = new Map();
    function vessel(id) {
      if (!byId.has(id))
        byId.set(id, {
          id,
          name: name(id),
          history: [],
          path: [],
          breaks: new Set(),
          science: [],
          label: [1, byId.size % 2 ? 1 : -1],
          faults: [],
          link: "—",
          mode: "No fix",
        });
      return byId.get(id);
    }
    let count = 0;
    for (const fix of tracks) {
      if (fix.utc_s > cut) break;
      const v = vessel(fix.vessel_id);
      if (v.sample && fix.utc_s - v.sample.utc_s > 120)
        v.breaks.add(v.path.length);
      v.history.push(fix);
      v.path.push(geoPosition(fix));
      v.sample = fix;
      count++;
    }
    for (const e of observations) {
      if (e.utc_s > cut) break;
      vessel(e.vessel_id).science.push(e);
    }
    for (const v of byId.values()) {
      if (!v.sample) continue;
      v.age = cut - v.sample.utc_s;
      v.stale = v.age > 120;
      v.heading = v.sample.heading_deg;
      v.speed = v.sample.speed_mps;
      v.link = v.science.length ? `${v.science.length} obs` : "—";
      v.mode = v.stale ? "Stale" : clock(v.sample.utc_s);
    }
    fleet.splice(
      0,
      fleet.length,
      ...[...byId.values()].sort((a, b) => a.id.localeCompare(b.id)),
    );
    if (!current()) state.focus = fleet[0]?.id ?? null;
    if (
      !fleet.length ||
      [...$("#pick-boat").querySelectorAll("[data-vessel]")].some(
        (b) => !byId.has(b.dataset.vessel),
      )
    ) {
      $("#pick-boat").hidden = true;
      $("#pick-boat").replaceChildren();
    }
    root.dataset.points = tracks.length;
    root.dataset.visible = count;
    root.dataset.samples = fleet.reduce((n, v) => n + v.science.length, 0);
    if (first && fleet.some(reported)) {
      first = false;
      chart.navigate("reset");
    }
    if (!current()?.sample) setFollow(false);
    render();
  }

  function command(button, d) {
    if (d.reading) {
      const item = current()?.science.find((e) => e.id === Number(d.reading));
      if (!item) return;
      const p = geoPosition(item.payload);
      setFollow(false);
      chart.navigate("follow", p);
      terrain?.locate(item.payload);
      document.body.classList.remove("mobile-info");
      return;
    }
    switch (button.id) {
      case "open-simulator":
        location.assign(new URL("../?boats=3", import.meta.url));
        return;
      case "layers": {
        const open = $("#layer-menu").hidden;
        $("#layer-menu").hidden = !open;
        button.setAttribute("aria-expanded", String(open));
        return;
      }
      case "terrain":
      case "watch-relief":
        return relief();
      case "tilt":
        terrain?.tilt();
        break;
      case "watch-follow":
        setFollow(!follow);
        break;
      case "watch-track":
        trail = !trail;
        break;
      case "watch-estimates":
        estimates = !estimates;
        break;
      case "watch-csv":
      case "watch-json":
        return save(button.id === "watch-json");
      default:
        return;
    }
    render();
  }
  function setFollow(value) {
    follow = value;
    toggle("#watch-follow", follow);
  }
  function navigate(action) {
    setFollow(false);
    if (terrain) terrain.navigate(action);
    else chart.navigate(action);
  }
  async function relief() {
    if (!hasTerrain || opening) return;
    $("#layer-menu").hidden = true;
    $("#layers").setAttribute("aria-expanded", "false");
    const layer = $("#terrain-layer");
    if (terrain) {
      terrain.destroy();
      terrain = null;
      layer.hidden = true;
      layer.dataset.ready = "false";
    } else {
      try {
        opening = true;
        $("#terrain").disabled = true;
        $("#terrain").setAttribute("aria-busy", "true");
        const { mountTerrain } = await import("./terrain.js");
        layer.hidden = false;
        terrain = await mountTerrain(layer, {
          focusBoat,
          pan: () => setFollow(false),
        });
        render();
        await terrain.ready;
        layer.dataset.ready = "true";
      } catch {
        terrain?.destroy();
        terrain = null;
        layer.replaceChildren();
        layer.hidden = true;
        notify("3D unavailable · chart retained");
      } finally {
        opening = false;
        $("#terrain").disabled = false;
        $("#terrain").removeAttribute("aria-busy");
      }
    }
    $("#chart").classList.toggle("perspective", !!terrain);
    $("#map").inert = !!terrain;
    $("#credit").textContent = terrain
      ? "USDA NAIP · USGS 3DEP"
      : "NOAA ENC · USGS 3DEP";
    $("#credit").dataset.tip = terrain
      ? "USDA National Agriculture Imagery Program · USGS terrain · display only"
      : "Display only · NOAA electronic chart and USGS 3DEP";
    render();
  }
  function rows() {
    return (current()?.science || []).flatMap((event) =>
      measurements(event).map((m) => ({ ...event, ...m })),
    );
  }
  function unit(r) {
    return JSON.stringify([r.name, r.unit]);
  }
  function filter(r) {
    const date = utc(r.utc_s).slice(0, 10);
    return (
      unit(r) === series &&
      (!filterFrom || date >= filterFrom) &&
      (!filterTo || date <= filterTo)
    );
  }
  function save(json) {
    const samples = rows().filter(filter);
    if (!samples.length) return;
    const ids = new Set(samples.map((r) => r.id));
    const file =
      "blue-dog-" + current().id.replace(/[^\w.-]/g, "-") + "-" + published();
    if (json)
      download(
        file + ".json",
        "application/json",
        JSON.stringify(
          current().science.filter((e) => ids.has(e.id)),
          null,
          2,
        ),
      );
    else download(file + ".csv", "text/csv", csv(samples));
  }
  function toggle(selector, active) {
    const b = $(selector);
    b.classList.toggle("on", active);
    b.setAttribute("aria-pressed", String(active));
  }
  function put(selector, markup) {
    const node = $(selector);
    if (node.dataset.last === markup) return;
    const target = node.contains(document.activeElement)
      ? document.activeElement?.dataset.reading
      : null;
    node.innerHTML = markup;
    node.dataset.last = markup;
    if (target)
      node
        .querySelector('[data-reading="' + target + '"]')
        ?.focus({ preventScroll: true });
  }
  function inspect(v) {
    const s = v?.sample;
    if (vesselId !== v?.id) {
      vesselId = v?.id;
      series = filterFrom = filterTo = "";
      $("#watch-from").value = $("#watch-to").value = "";
    }
    $("#watch-id").textContent = v?.name || "No vessel";
    put(
      "#watch-fix",
      s
        ? `<section class="section">
      <div class="row"><small>Last fix · UTC</small><em class="${v.stale ? "amber" : ""}">${v.stale ? "Stale · " : ""}${age(v)}</em></div>
      <time>${utc(s.utc_s)}</time>
      <div class="watch-pair"><div><small>Heading</small><b>${hdg(v.heading)}</b></div>
        <div><small>Speed · m/s</small><b>${fmt(v.speed, 2)}</b></div></div>
      <div class="row"><small>Latitude</small><span class="num">${s.lat_deg.toFixed(6)}°</span></div>
      <div class="row"><small>Longitude</small><span class="num">${s.lon_deg.toFixed(6)}°</span></div>
    </section>`
        : '<div class="section muted">No position</div>',
    );
    const data = rows(),
      types = new Map(data.map((r) => [unit(r), r]));
    if (!types.has(series)) series = types.keys().next().value || "";
    const selected = data.filter(filter);
    $("#watch-product").textContent = recording
      ? "W1G · test estimates"
      : "Observations";
    $("#watch-product").dataset.tip = recording
      ? "Synthetic onboard wind estimates. No environmental sample or mission credit."
      : "Published samples only. Position and time are the recorded observation.";
    $("#watch-product").tabIndex = 0;
    $("#watch-total").textContent = selected.length;
    put(
      "#watch-series",
      [...types]
        .map(
          ([k, r]) =>
            `<option value="${esc(k)}">${esc(r.name.replaceAll("_", " "))} · ${esc(r.unit)}</option>`,
        )
        .join(""),
    );
    $("#watch-series").value = series;
    $("#watch-series").hidden = !types.size;
    $("#watch-filter").hidden = !types.size;
    $("#watch-csv").disabled = $("#watch-json").disabled = !selected.length;
    put("#watch-plot", spark(selected));
    put(
      "#watch-values",
      selected
        .slice()
        .reverse()
        .map(
          (r) => `<button class="watch-point" data-reading="${r.id}"
        data-tip="${esc(r.payload.product_id)} · ${utc(r.utc_s)} UTC · ${r.payload.lat_deg.toFixed(6)}° / ${r.payload.lon_deg.toFixed(6)}°${number(r.payload.depth_m) ? " · " + fmt(r.payload.depth_m) + " m depth" : ""} · ${number(r.uncertainty) ? "±" + esc(r.uncertainty) : "Uncertainty unknown"} · locate">
        <time>${clock(r.utc_s)}</time><b>${fmt(r.value, 3)}</b><em>${esc(r.unit)}</em></button>`,
        )
        .join("") || '<div class="muted">No observations</div>',
    );
  }
  function spark(data) {
    if (data.length < 2) return "";
    const start = data[0].utc_s,
      dt = Math.max(1, data.at(-1).utc_s - start);
    let min = Infinity,
      max = -Infinity;
    for (const r of data) {
      min = Math.min(min, r.value);
      max = Math.max(max, r.value);
    }
    const dots = data
      .map(
        (r) =>
          `<circle cx="${5 + (208 * (r.utc_s - start)) / dt}" cy="${max === min ? 31 : 55 - (47 * (r.value - min)) / (max - min)}" r="2.8"/>`,
      )
      .join("");
    return `<svg viewBox="0 0 218 64" role="img" aria-label="Samples · ${fmt(min, 3)} to ${fmt(max, 3)} ${esc(data[0].unit)}">
      <path d="M3 8H215 M3 31H215 M3 55H215" stroke="#314957" stroke-dasharray="2 3"/>
      <g fill="#56e7e5">${dots}</g></svg><div class="row"><em>Min ${fmt(min, 3)}</em><em>Max ${fmt(max, 3)}</em></div>`;
  }
  function render() {
    const v = current(),
      positioned = reported(v);
    ledger();
    inspect(v);
    $("#environment").classList.toggle("operational", !recording && !synthetic);
    $("#environment span").textContent = recording
      ? "SIM REPLAY"
      : synthetic
        ? "LOCAL SIM"
        : "PUBLIC";
    $("#environment").dataset.tip = recording
      ? "Recorded sailing simulation · " +
        (weather || "test weather") +
        " · read-only"
      : synthetic
        ? "Simulated devices · public records only"
        : "Public records · read-only";
    $("#mode span").textContent = !state.connected
      ? "OFFLINE"
      : state.back
        ? recording
          ? state.replaying
            ? "PLAYING"
            : "PAUSED"
          : "REPLAY"
        : recording
          ? "END"
          : "LATEST";
    $("#play").disabled = $("#cursor").disabled =
      !state.connected ||
      (!tracks.length && !observations.length) ||
      state.sec <=
        Math.min(
          tracks[0]?.utc_s ?? Infinity,
          observations[0]?.utc_s ?? Infinity,
        );
    $("#play").ariaLabel = state.replaying ? "Pause" : "Play";
    $("#watch-follow").disabled = !positioned;
    $("#terrain").hidden = $("#watch-relief").hidden = !hasTerrain;
    $("#tilt").hidden = !terrain;
    toggle("#watch-track", trail);
    toggle("#watch-estimates", estimates);
    toggle("#terrain", !!terrain);
    toggle("#watch-relief", !!terrain);
    toggle("#tilt", !!terrain?.tilted);
    document.body.classList.toggle("replay", !!state.back);
    put(
      "#observations",
      `<div class="bar">${icon("pulse")}${recording ? "Test estimates" : "Observations"}<div class="flex"></div><em>${root.dataset.samples || 0}</em></div>` +
        fleet
          .map(
            (b) =>
              `<button class="object" data-vessel="${esc(b.id)}"><i>${icon("Site")}</i><b>${esc(b.name)}</b><small>${b.science.length}</small></button>`,
          )
          .join(""),
    );
    put(
      "#ticker",
      `<button data-hide="inspect">${icon("dial")}<b>${esc(v?.name) || "—"}</b><time>${v?.sample ? clock(v.sample.utc_s) : "No fix"}</time></button>
        <span>${v?.history.length || 0} fixes</span><span>${v?.science.length || 0} ${recording ? "estimates" : "samples"}</span>
        <span class="flex"></span><span>${recording ? esc(weather || "") : ""} ${state.connected ? utc(published()).slice(0, 10) : ""} UTC</span>`,
    );
    $("#map-actions").textContent = state.connected
      ? !fleet.length
        ? "No public reports"
        : ""
      : recording
        ? "Recording unavailable"
        : "Public feed offline";
    if (follow && positioned) chart.navigate("follow", positioned);
    else chart.paint();
    if (terrain) {
      terrain.sync(fleet, v, { trail, follow, estimates });
      $("#pos").textContent = positioned ? chart.geo(positioned) : "";
    }
    timeline();
    if (!state.connected) $("#now").textContent = $("#time").textContent = "—";
  }
}
