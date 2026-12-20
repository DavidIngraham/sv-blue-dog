// Public positions only. The host supplies either the public projection or
// its immutable synthetic recording. This module has no station capabilities.
import {
  $,
  esc,
  fmt,
  utc,
  badge,
  sha256,
  river,
} from "./display.js";

// Preserve arbitrary station IDs. Format only the kit IDs in the demo.
const display = (id) => id.replace(/^sc(\d{2})$/, "SC-$1");
const hues = ["#ffca4a", "#53efe1", "#ff8f72", "#c4a9ff", "#fcfeff"];
function ribbon(recorded) {
  return `<section class="fleet panel"><div class="row map-controls">
  <h2>Vessel traffic</h2><label class="row">Vessel <select aria-label="Tracked vessel" class="choose"></select></label>
  <span class="grow"></span><button type="button" class="ghost follow" aria-pressed="false">Follow vessel</button>
  <button type="button" class="ghost home">Whole reach</button>
  <button type="button" class="ghost tilt" aria-pressed="false">Terrain view</button></div>
  <div class="stage"><div class="earth" tabindex="0" role="region" aria-label="Interactive Cesium map of the Columbia Gorge"></div>
  <div class="instant"><span class="state">Loading chart…</span><time class="timestamp"></time></div>
  <div class="map-error" hidden></div></div>
  <div class="scrub row">
    <button class="play" disabled>Play</button>
    <label class="speed"><span class="sr-only">Playback speed</span><select aria-label="Playback speed">${[1, 2, 5, 10, 30].map((x) => `<option value="${x}">${x}×</option>`).join("")}</select></label>
    <label class="slider"><span class="sr-only">Track UTC</span><input class="time" type="range" aria-label="Track UTC" min="0" max="1" step="0.1" value="1" disabled></label>
    <button type="button" class="return ghost" disabled>${recorded ? "End" : "Live"}</button>
  </div>
  <div class="traffic-status" aria-live="polite"></div>
  <div class="map-reference">USGS 3DEP terrain · USDA NAIP imagery · WGS84 · For observation only. Water levels may differ from the image.</div>
  </section>`;
}
async function assets() {
  window.CESIUM_BASE_URL = new URL("./cesium/", import.meta.url).href;
  if (!document.getElementById("cesium-style")) {
    const style = document.createElement("link");
    style.id = "cesium-style";
    style.rel = "stylesheet";
    style.href = window.CESIUM_BASE_URL + "Widgets/widgets.css";
    document.head.append(style);
  }
  const load = async (path) => {
    const response = await fetch(new URL("./geography/" + path, import.meta.url), {
      cache: "force-cache",
    });
    if (!response.ok) throw Error(path + " unavailable");
    return response;
  };
  const [C, region, relief, picture] = await Promise.all([
    import("./geography/engine.js"),
    load("region.json"),
    load("relief.bin"),
    load("imagery.jpg"),
  ]);
  const meta = await region.json(),
    buffer = await relief.arrayBuffer(),
    image = await picture.arrayBuffer();
  if (
    meta.width * meta.height * 4 !== buffer.byteLength ||
    (await sha256(buffer)) !== meta.sha256 ||
    (await sha256(image)) !== meta.photo
  )
    throw Error("Changed geographic source");
  return {
    C,
    meta,
    dem: new Float32Array(buffer),
    image: new URL("./geography/imagery.jpg", import.meta.url).href,
  };
}
let local;
function terrain({ C, dem, meta }) {
  const tilingScheme = new C.GeographicTilingScheme(),
    side = 65;
  const { west, north, width, height } = meta;
  return new C.CustomHeightmapTerrainProvider({
    tilingScheme,
    width: side,
    height: side,
    credit: "USGS 3DEP · The National Map",
    callback(x, y, level) {
      const rect = tilingScheme.tileXYToRectangle(x, y, level);
      const field = new Float32Array(side * side);
      const dx = (C.Math.toDegrees(rect.width) * 3600) / (side - 1),
        dy = (C.Math.toDegrees(rect.height) * 3600) / (side - 1);
      const x0 = (C.Math.toDegrees(rect.west) - west) * 3600,
        y0 = (north - C.Math.toDegrees(rect.north)) * 3600;
      for (let v = 0; v < side; v++) {
        const b = y0 + v * dy,
          j = Math.floor(b),
          g = b - j;
        if (j < 0 || j >= height - 1) continue;
        for (let u = 0; u < side; u++) {
          const a = x0 + u * dx,
            i = Math.floor(a),
            f = a - i;
          if (i < 0 || i >= width - 1) continue;
          const k = j * width + i;
          field[v * side + u] =
            (1 - g) * ((1 - f) * dem[k] + f * dem[k + 1]) +
            g * ((1 - f) * dem[k + width] + f * dem[k + width + 1]);
        }
      }
      return field;
    },
  });
}
// Interpolation is visual only and never spans an acquisition gap over 120 s.
// The reported timestamp and stale indication remain tied to an observed fix.
function at(rows, t) {
  let lo = 0,
    hi = rows.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (rows[mid].utc_s <= t) lo = mid + 1;
    else hi = mid;
  }
  const p = rows[lo - 1],
    q = rows[lo];
  if (!p || !q || q.utc_s - p.utc_s > 120) return p;
  const f = (t - p.utc_s) / (q.utc_s - p.utc_s);
  return {
    ...p,
    lon_deg: p.lon_deg + (q.lon_deg - p.lon_deg) * f,
    lat_deg: p.lat_deg + (q.lat_deg - p.lat_deg) * f,
  };
}
const valid = (p) =>
  Number.isFinite(p.lat_deg) &&
  Number.isFinite(p.lon_deg) &&
  Math.abs(p.lat_deg) <= 90 &&
  Math.abs(p.lon_deg) <= 180 &&
  Number.isSafeInteger(p.utc_s);
function arrow(color) {
  return (
    "data:image/svg+xml," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 42" width="36" height="42"><path d="M18 3 33 38 18 32 3 38Z" fill="${color}" stroke="#08283e" stroke-width="3.5" stroke-linejoin="round"/></svg>`,
    )
  );
}
export function traffic(root, { load, clock, recorded = false }) {
  root.innerHTML = ribbon(recorded);
  const el = (selector) => $("." + selector, root),
    stage = el("stage"),
    scale = el("time"),
    choose = el("choose");
  let C,
    viewer,
    meta,
    disposed = false,
    selected = "",
    groups = new Map(),
    entities = new Map();
  let live = true,
    playing = false,
    following = false,
    tilted = false,
    first = 0,
    last = 0,
    time = 0,
    playTimer,
    active = false,
    network = "",
    lastFix = null;
  let sampledAt = 0;
  function position(p) {
    return C.Cartesian3.fromDegrees(p.lon_deg, p.lat_deg, meta.water + 8);
  }
  function camera(center, range) {
    if (!viewer) return;
    viewer.camera.lookAt(
      center,
      new C.HeadingPitchRange(0, C.Math.toRadians(tilted ? -54 : -90), range),
    );
    viewer.camera.lookAtTransform(C.Matrix4.IDENTITY);
    viewer.scene.requestRender();
  }
  function home() {
    if (!viewer) return;
    const aspect = stage.clientWidth / stage.clientHeight;
    camera(
      C.Cartesian3.fromDegrees(-121.395, 45.704, meta.water),
      Math.max(15900, 16800 / Math.max(0.6, aspect), 7300 * aspect),
    );
  }
  function focus() {
    if (lastFix && viewer)
      camera(position(lastFix), recorded ? (tilted ? 760 : 350) : tilted ? 1600 : 950);
  }
  function follow(flag) {
    following = !!flag;
    el("follow").setAttribute("aria-pressed", String(following));
    if (following) focus();
  }
  function draw(force = false) {
    if (disposed) return;
    if (live) time = last;
    scale.value = String(time);
    scale.setAttribute("aria-valuetext", utc(time) + " UTC");
    el("return").disabled = live;
    el("play").disabled = first === last;
    el("play").textContent = playing ? "Pause" : "Play";
    el("state").textContent = !groups.size
      ? "No tracks"
      : live
        ? recorded ? "Recorded" : "Latest fixes"
        : playing
          ? "Replay"
          : "Paused";
    el("state").classList.toggle("past", !live);
    el("timestamp").textContent = last ? utc(time) + " UTC" : "";
    lastFix = null;
    for (const [id, series] of groups) {
      const p = at(series, time),
        item = entities.get(id);
      if (id === selected) lastFix = p;
      if (!item || !viewer) continue;
      item.show = !!p;
      if (!p) continue;
      item.position = position(p);
      item.billboard.rotation = -C.Math.toRadians(p.heading_deg || 0);
      item.billboard.scale = id === selected ? 1 : 0.76;
      item.label.show = id === selected || stage.clientWidth >= 680;
      item.label.text = (id === selected ? "◆ " : "") + display(id);
    }
    if (viewer) {
      if (following) focus();
      viewer.scene.requestRender();
    }
    el("follow").disabled = !lastFix || !viewer;
    el("tilt").disabled = !viewer;
    el("home").disabled = !viewer;
    if (force || performance.now() - sampledAt > 240) {
      sampledAt = performance.now();
      const p = lastFix;
      const age = p ? (live ? clock() : time) - p.utc_s : 0;
      const stale = p && (age < 0 || age > 120);
      el("traffic-status").innerHTML = network
        ? `<span class="error">${esc(network)}</span>`
        : p
          ? `<b>${esc(display(p.vessel_id))}</b> ${badge(recorded ? "Simulation" : !live ? "Replay only" : age < 0 ? "Clock ahead" : stale ? "Stale" : "Latest fix", !live || recorded ? "quiet" : stale ? "caution" : "")} <span>${fmt(p.lat_deg, 6)}° · ${fmt(p.lon_deg, 6)}°</span> <span>${fmt(p.speed_mps, 2)} m/s</span><span>Heading ${fmt(p.heading_deg, 1)}°</span><span>Observed ${utc(p.utc_s)} UTC</span>`
          : groups.size
            ? "No position at this time."
            : "No positions available for this view yet.";
    }
  }
  function resetTracks() {
    if (!viewer) return;
    for (const obj of entities.values()) viewer.entities.remove(obj);
    entities.clear();
    viewer.entities.values
      .filter((o) => o.name === "track")
      .forEach((o) => viewer.entities.remove(o));
    let index = 0;
    for (const [id, rows] of groups) {
      const tint = hues[index++ % hues.length],
        color = C.Color.fromCssColorString(tint);
      let strip = [];
      const line = () => {
        if (strip.length < 2) return;
        viewer.entities.add({
          name: "track",
          polyline: {
            positions: strip.map(position),
            width: 4,
            arcType: C.ArcType.NONE,
            material: new C.PolylineOutlineMaterialProperty({
              color,
              outlineColor: C.Color.fromCssColorString("#08283e"),
              outlineWidth: 1,
            }),
          },
        });
      };
      for (const p of rows) {
        if (strip.length && p.utc_s - strip.at(-1).utc_s > 120) {
          line();
          strip = [];
        }
        strip.push(p);
      }
      line();
      const obj = viewer.entities.add({
        position: position(rows[0]),
        billboard: {
          image: arrow(tint),
          width: 29,
          height: 34,
          disableDepthTestDistance: Infinity,
        },
        label: {
          text: display(id),
          font: "bold 13px sans-serif",
          fillColor: C.Color.WHITE,
          showBackground: true,
          backgroundColor:
            C.Color.fromCssColorString("#092c43").withAlpha(0.88),
          pixelOffset: new C.Cartesian2(0, -32),
          disableDepthTestDistance: Infinity,
        },
      });
      entities.set(id, obj);
    }
  }
  async function refresh() {
    if (active || disposed || (!recorded && document.hidden)) return;
    active = true;
    try {
      const results = await load();
      if (disposed) return;
      const list = results
        .filter(valid)
        .sort((a, b) => a.utc_s - b.utc_s || a.id - b.id);
      const refreshed = new Map();
      for (const p of list) {
        if (!refreshed.has(p.vessel_id)) refreshed.set(p.vessel_id, []);
        refreshed.get(p.vessel_id).push(p);
      }
      groups = refreshed;
      network = "";
      if (!groups.has(selected))
        selected = groups.keys().next().value || "";
      choose.innerHTML = groups.size
        ? [...groups.keys()].map(id=>`<option value="${esc(id)}"${id===selected?" selected":""}>${esc(display(id))}</option>`).join("")
        : "<option>No tracks</option>";
      choose.disabled = !groups.size;
      first = list[0]?.utc_s || 0;
      last = list.at(-1)?.utc_s || 0;
      if (!live) time = Math.min(last, Math.max(first, time));
      scale.min = first;
      scale.max = last;
      scale.disabled = first === last;
      root.dataset.points = String(list.length);
      resetTracks();
      draw(true);
    } catch (e) {
      if (disposed) return;
      network = "Track feed unavailable. " + e.message;
      groups.clear();
      resetTracks();
      draw(true);
    } finally {
      active = false;
    }
  }
  function playback(value, play = false) {
    clearInterval(playTimer);
    playing = play;
    live = value === null;
    time = live ? last : value;
    if (playing) {
      let then = performance.now();
      playTimer = setInterval(() => {
        const t = performance.now();
        time += ((t - then) / 1000) * Number($("select", el("speed")).value);
        then = t;
        if (time >= last) playback(last);
        else draw();
      }, 90);
    }
    draw(true);
  }
  if (recorded) $("select", el("speed")).value = "5";
  scale.oninput = () => playback(scale.valueAsNumber);
  el("play").onclick = () =>
    playback(playing ? time : live || time >= last ? first : time, !playing);
  el("return").onclick = () => playback(null);
  el("follow").onclick = () => follow(!following);
  el("home").onclick = () => {
    follow(false);
    home();
  };
  el("tilt").onclick = () => {
    tilted = !tilted;
    el("tilt").setAttribute("aria-pressed", String(tilted));
    following ? focus() : home();
  };
  choose.onchange = () => {
    selected = choose.value;
    draw(true);
  };
  async function attach() {
    const info = await (local ??= assets());
    if (disposed) return;
    C = info.C;
    meta = info.meta;
    const clip = C.Rectangle.fromDegrees(...meta.bounds);
    const photo = await C.SingleTileImageryProvider.fromUrl(info.image, {
      rectangle: clip,
      credit: "USGS · USDA NAIP",
    });
    if (disposed) return;
    viewer = new C.CesiumWidget(el("earth"), {
      baseLayer: false,
      skyBox: false,
      skyAtmosphere: false,
      terrainProvider: terrain(info),
      scene3DOnly: true,
      requestRenderMode: true,
      maximumRenderTimeChange: Infinity,
      contextOptions: { webgl: { preserveDrawingBuffer: true } },
    });
    const scene = viewer.scene;
    scene.globe.baseColor = C.Color.fromCssColorString("#1b4258");
    scene.globe.cartographicLimitRectangle = clip;
    scene.backgroundColor = scene.globe.baseColor;
    scene.globe.showGroundAtmosphere = false;
    scene.fog.enabled = false;
    scene.globe.maximumScreenSpaceError = 3;
    scene.screenSpaceCameraController.minimumZoomDistance = 60;
    scene.screenSpaceCameraController.maximumZoomDistance = 50000;
    viewer.imageryLayers.addImageryProvider(photo);
    for (const site of [meta.sites[0], meta.sites[3], meta.sites.at(-1)]) {
      viewer.entities.add({
        name: "landmark",
        position: C.Cartesian3.fromDegrees(
          site.longitude,
          site.latitude - 0.008,
          meta.water + 220,
        ),
        label: {
          text: site.name,
          show: stage.clientWidth > 550,
          font: "600 13px sans-serif",
          fillColor: C.Color.WHITE,
          outlineColor: C.Color.BLACK,
          outlineWidth: 4,
          style: C.LabelStyle.FILL_AND_OUTLINE,
          disableDepthTestDistance: Infinity,
          distanceDisplayCondition: new C.DistanceDisplayCondition(2000, 50000),
        },
      });
    }
    viewer.screenSpaceEventHandler.setInputAction((event) => {
      const picked = scene.pick(event.position);
      for (const [id, obj] of entities) {
        if (obj !== picked?.id) continue;
        selected = id;
        choose.value = id;
        draw(true);
        break;
      }
    }, C.ScreenSpaceEventType.LEFT_CLICK);
    viewer.camera.percentageChanged = 0.25;
    home();
    resetTracks();
    draw(true);
    const resize = new ResizeObserver(() => {
      if (!disposed) {
        for (const item of viewer.entities.values)
          if (item.name === "landmark") item.show = stage.clientWidth > 550;
        if (!following) home();
      }
    });
    resize.observe(stage);
    viewer.resizeGuard = resize;
    root.dataset.cesium = C.VERSION;
  }
  attach().catch((e) => {
    if (disposed) return;
    const warning = el("map-error");
    warning.hidden = false;
    warning.innerHTML = `<p class="warn">3D map unavailable. ${esc(e.message)}</p>${river()}`;
    draw(true);
  });
  const poll = recorded ? null : setInterval(refresh, 10000);
  refresh();
  return {
    refresh,
    destroy() {
      disposed = true;
      clearInterval(playTimer);
      clearInterval(poll);
      viewer?.resizeGuard?.disconnect();
      viewer?.destroy();
    },
    get live() {
      return live;
    },
    get current() {
      return lastFix;
    },
  };
}
