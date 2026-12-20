// Chart display only. No connection to mission review, steering or the 8170 service.
// Three different clocks: the scripted fleet UTC, independent captured trials and
// actual forecast valid time. Only the first participates in the replay timeline.
const plotter = (() => {
  "use strict";
  const storage = "blue.dog.plotter.v1",
    deg = Math.PI / 180;
  const choices = {
    Fleet: ["tracks"],
    Sailing: ["tracks", "course", "heading", "target", "lay", "data"],
    Weather: ["forecast", "streaks", "observations", "local", "data"],
    Planning: ["tracks", "target"],
  };
  let selected = new Set(choices.Sailing),
    fleetScope = false,
    units = "m/s",
    provider = null,
    imports = null;
  try {
    const settings = JSON.parse(localStorage.getItem(storage));
    if (Array.isArray(settings?.enabled)) {
      selected = new Set(settings.enabled);
      fleetScope = !!settings.fleet;
      if (settings.units === "kn") units = "kn";
    }
  } catch {}
  const on = (k) => selected.has(k);
  const valid = Number.isFinite;
  const speed = (mps, signed = false) =>
    valid(mps)
      ? (mps > 0 && signed ? "+" : "") +
        (mps * (units === "kn" ? 3600 / 1852 : 1)).toFixed(1).replace("-", "−")
      : "—";
  const signed = (n) =>
    valid(n)
      ? (Math.round(n) > 0 ? "+" : "") +
        Math.round(n).toString().replace("-", "−")
      : "—";
  const bearing = (n) => (valid(n) ? hdg(Math.round(n) % 360) : "—");
  const utc = (t) =>
    valid(t)
      ? new Date(t).toISOString().slice(0, 16).replace("T", " ") + "Z"
      : "—";
  const centerTime = () => state.sec - state.back;
  const pathCache = new Map(),
    samples = new Map();
  let initial = null;
  // Immutable scenario data in EN metres. A reported wind observation is not the
  // scenario slider or a measurement from any other boat/site.
  const fixtures = [
    {
      wind: [271, 7.2],
      drift: -16,
      leg: [
        [980, -830],
        [2690, -450],
      ],
      name: "Mosier survey",
    },
    {
      wind: [264, 6.4],
      drift: 10,
      leg: [
        [-1250, -1180],
        [-410, -1670],
      ],
      name: "Sampling line",
    },
    {
      wind: [282, 6.9],
      drift: -9,
      leg: [
        [420, -1610],
        [-1580, -1270],
      ],
      name: "Home station",
    },
    {
      wind: [258, 7.9],
      drift: 9,
      leg: [
        [2120, -230],
        [4010, -115],
      ],
      name: "East traverse",
    },
    { wind: [252, 8.2], drift: 8, leg: null, name: "No active leg" },
    { wind: null, drift: 1, leg: null, name: "Standby" },
  ];
  function receive() {
    const headings = Object.fromEntries(
      fleet.map((v, i) => [v.id, (v.course + fixtures[i].drift + 360) % 360]),
    );
    telemetry.tick(headings);
    const previous = reportSummary;
    for (const v of fleet) {
      const p = telemetry.packet(v, state.sec);
      if (Number.isFinite(p.age)) v.age = p.age;
      if (p.stale !== v.stale || (p.helmInhibit === true) !== !!v.helmInhibit)
        state.review = null;
      v.stale = p.stale;
      v.helmInhibit = p.helmInhibit;
      if (v === fleet[0]) {
        const sim = state.env;
        const link =
          sim.link === "Offline" || sim.loss === 100
            ? "Lost"
            : sim.link === "LoRa" || p.faults?.includes("Cat-M")
              ? "LoRa"
              : "Cat-M";
        if (link !== v.link) state.review = null;
        v.link = link;
      }
    }
    reportSummary = fleet
      .map((v) => {
        const p = telemetry.packet(v, state.sec);
        return [v.link, p.heading, p.stale, p.faults?.join("|")].join(":");
      })
      .join(";");
    return previous !== null && previous !== reportSummary;
  }
  let reportSummary = null;
  // Preserve snapshots for dispatched goals and outages. A historical fix cannot
  // inherit current position, course, link, mission or validity. A fixed pre-roll
  // track covers the earlier, scripted 30 minutes.
  function record() {
    if (!fleet.length) return;
    const snap = fleet.map((v, i) => {
      const f = fixtures[i],
        active = v.goal && v.run?.step >= 2;
      const leg = active ? [v.run.from, v.goal.points[0]] : f.leg;
      const wind = telemetry
        .packet(v, state.sec)
        .faults?.includes("Wind sensor")
        ? null
        : f.wind;
      // Immutable copy only on movement, not on every sensor update.
      if (pathCache.get(i)?.at(-1) !== v.path.at(-1))
        pathCache.set(i, v.path.slice());
      return {
        ...v,
        path: pathCache.get(i),
        wind,
        leg,
        heading: telemetry.packet(v, state.sec).heading,
        mission: active ? v.goal.name : f.name,
        arrived: !!active && v.run.step >= 4,
        active,
      };
    });
    initial ??= snap;
    samples.set(state.sec, snap);
    samples.delete(state.sec - 1801);
  }
  function report(v) {
    const t = centerTime(),
      i = fleet.indexOf(v);
    if (i < 0) return v;
    const captured = t < 0 ? initial?.[i] : samples.get(t)?.[i];
    const received = telemetry.packet(v, t);
    const fields = {
      heading: received.heading,
      age: received.age ?? captured?.age,
      stale: received.stale,
    };
    if (t >= 0 && captured) {
      const fix =
        samples.get(Math.max(0, t - (received.age || 0)))?.[i] || initial[i];
      return { ...captured, ...fields, path: fix.path, course: fix.course };
    }
    if (!captured)
      return {
        ...v,
        stale: true,
        age: Infinity,
        wind: null,
        leg: null,
        mission: "No report",
        goal: null,
        path: base[i][7].slice(0, 1),
      };
    const prior = captured.path,
      u = Math.max(0, 1 + t / 1850) * (prior.length - 1),
      j = Math.floor(u);
    const p = prior[j],
      q = prior[j + 1] || p;
    const course =
      (Math.round(Math.atan2(q[0] - p[0], q[1] - p[1]) / deg) + 360) % 360;
    return {
      ...captured,
      course,
      ...fields,
      path: [
        ...prior.slice(0, j + 1),
        p.map((x, k) => x + (q[k] - x) * (u - j)),
      ],
      goal: null,
      active: false,
      leg: null,
      arrived: false,
      mission: "Track history",
    };
  }
  function instrument(v) {
    const r = report(v),
      age = r.stale ? null : r.age;
    const d = sailing.compute({
      position: r.path.at(-1),
      leg: r.leg,
      heading: r.heading,
      cog: r.course,
      sog: r.speed,
      windFrom: r.wind?.[0],
      windSpeed: r.wind?.[1],
      fixAge: age,
      windAge: age,
      utc: centerTime(),
      arrived: r.arrived,
      replay: !!state.back,
      historical: true,
      tackAngle: 45,
      projectionSeconds: 300,
    });
    return { ...d, r };
  }
  const options = [
    [
      "tracks",
      "Track history",
      "Reported positions through the selected time",
      "track",
    ],
    [
      "course",
      "COG · 5 min",
      "Timed course over ground at current SOG, without drift prediction.",
      "course",
    ],
    [
      "heading",
      "Bow heading",
      "Heading reference from the reported bow, independent of course over ground.",
      "heading",
    ],
    [
      "target",
      "Objective · BRG",
      "Bearing from last reported fix to the active leg objective, not a cleared route.",
      "target",
    ],
    [
      "lay",
      "Upwind laylines",
      "Only for upwind objectives within ±45°. SC-03 has an example. Short ±45° tack cues only. Assumes no current or leeway. Stops at mapped shores or exclusions. No route clearance.",
      "lay",
    ],
    [
      "local",
      "Fleet wind",
      "Scripted vessel observations. Ground wind flow TO at each valid reported position.",
      "local",
    ],
    [
      "observations",
      "W1G · local file",
      "Six independent simulated onboard captures, or a selected local snapshot. Fixed points, never used for guidance.",
      "observations",
    ],
    [
      "forecast",
      "Forecast · 10 m",
      "Open-Meteo HRRR grid. Historical by default. Arrows at model grid positions point downwind.",
      "forecast",
    ],
    [
      "streaks",
      "Model flow",
      "Nearest valid 3 km forecast grid vector only, within 1.5 km of each cell. No shoal or terrain refinement.",
      "streaks",
    ],
  ];
  function switcher(key, text, hint, swatch) {
    return `<button data-layer="${key}" data-tip="${hint}" aria-pressed="false">${swatch ? `<i class="swatch ${swatch}"></i>` : ""}${text}<div class="flex"></div><i class="tick">${icon("check")}</i></button>`;
  }
  function mount() {
    record();
    $("#layer-menu").innerHTML =
      `<div class="bar">${icon("layers")}Layers<div class="flex"></div><button id="close-layers" aria-label="Close layers">${icon("close")}</button></div>
 <div class="presets">${Object.keys(choices)
   .map((k) => `<button data-sheet="${k}">${k}</button>`)
   .join("")}</div>
 <div class="plot-section"><div class="plot-row"><small>Vectors</small>
 <div class="segment">${["Focus", "Fleet"].map((k) => `<button data-scope="${k}" data-tip="${k === "Focus" ? "Vectors on one selected vessel" : "Show concise vectors on all eligible vessels. Laylines stay focused."}">${k}</button>`).join("")}</div></div>
 ${options
   .slice(0, 5)
   .map((row) => switcher(...row))
   .join("")}</div>
 <div class="plot-section"><small>Wind · flow to</small>${options
   .slice(5)
   .map((row) => switcher(...row))
   .join("")}
 <div class="plot-row"><button id="import" data-tip="Session only · import up to 500 timestamped JSON wind reports, 512 KiB max. Never uploaded or used for control.">+ Local JSON</button>
 <button id="refresh" data-tip="One Open-Meteo request at fixed Gorge sites. Your browser IP is shared. Non-commercial API, no vessel data.">Fetch forecast</button></div>
 <div id="providers"></div>
 </div>
 <div class="plot-row tools-row"><button data-layer="data" data-tip="Toggle sailing readout in the vessel inspector">${icon("pulse")}Sailing data</button><button data-units data-tip="Switch displayed speed units between metres per second and knots"></button></div>`;
    const menu = $("#layer-menu");
    const close = () => {
      menu.hidden = true;
      $("#layers").setAttribute("aria-expanded", "false");
    };
    $("#layers").onclick = () => {
      if (!menu.hidden) return close();
      menu.hidden = false;
      $("#layers").setAttribute("aria-expanded", "true");
    };
    $("#close-layers").onclick = () => {
      close();
      $("#layers").focus();
    };
    document.addEventListener("pointerdown", (e) => {
      if (!e.target.closest("#layers,#layer-menu")) close();
    });
    document.addEventListener(
      "keydown",
      (e) => {
        if (e.key === "Escape" && !menu.hidden) {
          e.stopImmediatePropagation();
          close();
          $("#layers").focus();
        }
      },
      true,
    );
    document.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      const d = b.dataset;
      if (d.sheet) {
        selected = new Set(choices[d.sheet]);
        fleetScope = false;
        if (d.sheet === "Weather") {
          if (innerWidth <= 650) document.body.classList.remove("mobile-info");
          chart.navigate("weather");
        } else chart.navigate("reset");
        close();
        $("#layers").focus();
      } else if (d.layer) {
        on(d.layer) ? selected.delete(d.layer) : selected.add(d.layer);
        if (d.layer === "streaks" && on("streaks")) selected.add("forecast");
        if (d.layer === "forecast" && !on("forecast"))
          selected.delete("streaks");
        if (d.layer === "data" && on("data") && !getObj())
          document.body.classList.remove("no-inspect");
      } else if (d.scope) fleetScope = d.scope === "Fleet";
      else if (d.units !== undefined) units = units === "kn" ? "m/s" : "kn";
      else if (b.id === "refresh") {
        if (state.back || !window.FleetWeather) return;
        selected.add("forecast");
        FleetWeather.refresh().then(syncWeather, syncWeather);
      } else if (b.id === "offline") {
        FleetWeather.offline();
      } else if (b.id === "import") {
        if (!state.back) $("#measurements").click();
        return;
      } else if (b.id === "clear-import") imports = null;
      else return;
      save();

      const focusSelector =
        d.units !== undefined
          ? "[data-units]"
          : d.layer === "data"
            ? '[data-layer="data"]'
            : null;
      render();
      if (
        focusSelector &&
        b.closest("#inspect-content") === null &&
        !b.isConnected
      )
        $("#inspect-content " + focusSelector)?.focus({ preventScroll: true });
    });
    $("#measurements").onchange = loadFile;
    sync();
  }
  function save() {
    try {
      localStorage.setItem(
        storage,
        JSON.stringify({ enabled: [...selected], fleet: fleetScope, units }),
      );
    } catch {
      notify("Session only");
    }
  }

  function snapshot(rows) {
    if (!Array.isArray(rows) || !rows.length || rows.length > 500) return null;
    const stamp = Math.max(
      ...rows.map((q) => q.frameMs ?? Math.max(q.captureMs, q.fixMs)),
    );
    const records = sailing.reports(rows, stamp);
    if (
      !records?.length ||
      records.some(
        (q) =>
          !q ||
          q.lat < 45.625 ||
          q.lat > 45.787 ||
          q.lon < -121.575 ||
          q.lon > -121.225,
      )
    )
      return null;
    return { records, stamp };
  }
  async function loadFile(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file || state.back) return;
    try {
      const data =
        file.size <= 524288 && snapshot(JSON.parse(await file.text()));
      if (!data) throw new Error();
      if (state.back) return;
      imports = data;
      selected.add("observations");
      save();
      $("#layer-menu").hidden = true;
      $("#layers").setAttribute("aria-expanded", "false");
      chart.navigate("all");
      syncWeather();
      notify(data.records.length + " · File replay");
    } catch {
      notify("Invalid wind snapshot");
    }
  }
  const archive = snapshot(window.w1gReports);
  function syncWeather() {
    sync();
    chart.paint();
  }
  const shortAge = (t) =>
    t < 60 ? t + " s" : Math.floor(t / 60) + "m" + pad(t % 60);
  function sync() {
    provider = window.FleetWeather?.snapshot({ replay: !!state.back }) || {
      state: "unavailable",
      samples: [],
      message: "Weather unavailable",
    };
    const set = (sel, b) => {
      sel.setAttribute("aria-pressed", String(b));
      sel.classList.toggle("on", b);
    };
    for (const b of $$("[data-layer]")) set(b, on(b.dataset.layer));
    for (const b of $$("[data-scope]"))
      set(b, (b.dataset.scope === "Fleet") === fleetScope);
    for (const b of $$("[data-sheet]"))
      set(
        b,
        choices[b.dataset.sheet].length === selected.size &&
          choices[b.dataset.sheet].every(on),
      );
    for (const b of $$("[data-units]")) b.textContent = units;
    $("#refresh").disabled =
      !!state.back || provider.state === "loading" || !window.FleetWeather;
    $("#import").disabled = !!state.back;
    const offline =
      provider.source === "api"
        ? '<button id="offline">Use archive</button>'
        : "";
    const restore = imports
      ? '<button id="clear-import">Restore W1G</button>'
      : "";
    const msg =
      provider.state !== "ready"
        ? `<span class="amber">${esc(provider.state)}</span>`
        : "";
    const buttons = `${restore}${offline}${msg}`;
    if ($("#providers").innerHTML !== buttons)
      $("#providers").innerHTML = buttons;
    const d = instrument(current());
    const chips = [];
    if (on("course") && d.projected)
      chips.push(["course", "COG · 5 min", options[1][2]]);
    if (on("heading") && valid(d.heading))
      chips.push(["heading", "HDG", options[2][2]]);
    if (on("target") && valid(d.brg) && !state.review && !state.draft)
      chips.push(["target", "BRG", options[3][2]]);
    if (on("lay") && d.laylines) chips.push(["lay", "±45°", options[4][2]]);
    if ((on("course") || on("heading") || on("target")) && d.r.stale)
      chips.push(["missing", "Stale", age(d.r)]);
    const legend = chips
      .map(
        ([k, label, tip]) =>
          `<span tabindex="0" data-tip="${esc(tip)}"><i class="swatch ${k}"></i>${label}</span>`,
      )
      .join("");
    if ($("#legend").innerHTML !== legend) $("#legend").innerHTML = legend;
    const lines = [];
    const row = (key, body, tip) =>
      lines.push(
        `<div tabindex="0" class="wind-key" data-tip="${esc(tip)}"><i class="swatch ${key}"></i>${body}</div>`,
      );
    if (on("forecast")) {
      const validTime = provider.state === "ready";
      const brand =
        '<a href="https://open-meteo.com/" rel="noreferrer noopener" target="_blank">Open-Meteo</a> · NOAA HRRR <a href="https://creativecommons.org/licenses/by/4.0/" rel="noreferrer noopener" target="_blank">CC BY 4.0</a>';
      row(
        "forecast",
        `<span>${brand}</span>${validTime ? `<span>10 m · 3 km${on("streaks") ? " · model flow" : ""}</span><time>${provider.source === "api" ? "API" : "Archive"} · ${utc(provider.validFrom)}</time>` : `<b class="amber">${state.back ? "Hidden · replay" : esc(provider.state)}</b>`}`,
        provider.message +
          " NOAA HRRR via Open-Meteo, converted to 10 m flow arrows. Model streaks repeat a grid vector within 1.5 km." +
          (validTime
            ? ` Display cutoff ${utc(provider.validTo)}. Received ${utc(provider.retrieved)}. Run time unavailable. Calm ${provider.calm}, missing ${provider.missing}.`
            : ""),
      );
    }
    if (on("observations")) {
      const a = imports || archive;
      row(
        "observations",
        (imports ? "File · replay" : "W1G · WASM") +
          (state.back
            ? ' <b class="amber">Hidden · replay</b>'
            : a
              ? ` <time>${imports ? "File UTC" : "Sim UTC"} · ${utc(a.stamp)}</time><b>${a.records.length} ${imports ? "fixes" : "trials"}</b>`
              : ' <b class="amber">Unavailable</b>'),
        imports
          ? "Local file snapshot, as of the latest report frame. Unverified, no upload."
          : "Independent simulated SC-01 wind captures. Static snapshots, no telemetry or extrapolation.",
      );
    }
    if (on("local")) {
      const r = report(current());
      row(
        "local",
        `Fleet · scripted <time>${state.back ? "Replay" : "Sim"} · ${clock(centerTime())}Z</time><span>${r.id} · ${r.stale ? "Stale" : r.wind ? shortAge(r.age) : "No wind"}</span>`,
        "Flow from scripted observations at each reported position. No sampling from the simulation truth panel.",
      );
    }
    const markup = lines.length
      ? `<div class="source-head">Wind · flow to <b>${units}</b></div>` +
        lines.join("")
      : "";
    if ($("#sources").innerHTML !== markup) $("#sources").innerHTML = markup;
  }
  function tick() {
    // Update timestamps without stealing focus from attribution links.
    const prev = provider;
    const next = window.FleetWeather?.snapshot({ replay: !!state.back });
    if (next && next.state !== prev?.state) syncWeather();
    const t = $("#sources .local")?.parentElement.querySelector("time");
    if (t)
      t.textContent =
        (state.back ? "Replay" : "Sim") + " · " + clock(centerTime()) + "Z";
  }
  function details(d) {
    const num = (key, val, tip, tone = "") =>
      `<div class="sail-num ${tone}" tabindex="0" data-tip="${tip}"><small>${key}</small><b>${val}</b></div>`;
    const angle = (q) => (!valid(q) ? "—" : signed(q) + "°");
    const gap = (q) => (!valid(q) ? "—" : Math.round(q) + " m");
    const strip = (...args) => `<div class="sail-row">${args.join("")}</div>`;
    const { r } = d;
    const marker = r.stale
      ? "Stale"
      : !r.wind
        ? "No wind"
        : r.link === "Lost"
          ? "Last fix"
          : "Sim · " + age(r);
    const heading = `<div class="leg-label"><small>${esc(r.mission)}</small><em class="${marker.startsWith("Sim") ? "" : "amber"}">${marker}</em></div>`;
    if (r.stale) return `<div class="sail-data">${heading}</div>`;
    const summary = strip(
      num(
        "COG",
        bearing(d.cog),
        "Course over ground, degrees true. The reported heading appears beside the measured attitude.",
        "cyan",
      ),
      num(
        "Wind VMG",
        speed(d.vmg, true),
        "Signed ground speed toward the reported true wind source. Positive upwind, negative downwind. Scripted local report.",
      ),
      num(
        "Closing",
        speed(d.vmc, true),
        "Velocity made good toward the current objective over ground. Negative means opening range.",
        "goal",
      ),
    );
    const nav = valid(d.brg)
      ? strip(
          num(
            "BRG",
            bearing(d.brg),
            "True bearing to the active objective.",
            "goal",
          ),
          num(
            "Δ Course",
            angle(d.error),
            "Signed BRG minus course over ground. Positive clockwise, toward starboard.",
          ),
          num(
            "XTE",
            valid(d.xte) ? signed(d.xte) + " m" : "—",
            "Cross-track displacement, positive right of the directed leg. Hidden outside the leg.",
          ),
        ) +
        strip(
          num(
            "Range",
            gap(d.range),
            "Direct range to the reported objective in metres.",
          ),
          num(
            "ETE",
            valid(d.eta) ? Math.ceil(d.eta / 60) + " min" : "—",
            "Time remaining at constant positive closure. Ignores tacks, current and obstacles.",
          ),
          num(
            "ETA UTC",
            valid(d.eta)
              ? clock(centerTime() + Math.round(d.eta)).slice(0, 5)
              : "—",
            "Scenario UTC at constant radial closure. No forecast or clearance.",
          ),
        )
      : "";
    const winds = valid(d.tws)
      ? strip(
          num(
            "TWD from",
            bearing(d.twd),
            "Reported true wind FROM in degrees true. Map arrows point downwind.",
            "vmg",
          ),
          num(
            "TWS",
            speed(d.tws),
            "True wind speed over ground, scripted vessel report.",
          ),
          num(
            "TWA",
            angle(d.twa),
            "Signed true wind FROM minus heading. Positive on starboard.",
          ),
        ) +
        strip(
          num("SOG", speed(d.sog), "Speed over ground.", "cyan"),
          num(
            "AWS",
            speed(d.aws),
            "Apparent wind speed from ground wind and vessel motion.",
          ),
          num(
            "AWA",
            angle(d.awa),
            "Signed apparent wind FROM minus heading. Positive on starboard.",
          ),
        )
      : strip(num("SOG", speed(d.sog), "Speed over ground.", "cyan"));
    return `<div class="sail-data">${heading}${summary}${nav}${winds}</div>`;
  }

  // All drawing coordinates are screen pixels except explicit chart ENU points.
  // Wind origins stay fixed at the geographic fix. Only text labels move to avoid overlaps.
  function flow({ line, xy, A, w, h, mp }) {
    if (
      !on("streaks") ||
      !on("forecast") ||
      state.back ||
      provider?.state !== "ready"
    )
      return;
    const cells = provider.samples.map((q) => ({
      pos: xy([(q.lon - A.ox) * A.sx, (q.lat - A.oy) * A.sy]),
      q,
    }));
    const radius = 1500 / mp,
      step = Math.min(52, Math.max(27, radius / 4));
    for (let y = 0, i = 0; y < h; y += step, i++)
      for (let x = ((i % 2) * step) / 2; x < w; x += step) {
        let nearest = null,
          distance = radius;
        for (const cell of cells) {
          const d = Math.hypot(cell.pos[0] - x, cell.pos[1] - y);
          if (d < distance) {
            nearest = cell.q;
            distance = d;
          }
        }
        if (!nearest || distance < 24 || nearest.speed < 0.2) continue;
        const s = nearest.speed,
          dx = nearest.east / s,
          dy = -nearest.north / s;
        const len = Math.min(step * 0.66, 9 + s * 3);
        const a = [x + dx * len * 0.5, y + dy * len * 0.5],
          b = [x - dx * len * 0.5, y - dy * len * 0.5];
        const v = (u, k) => [a[0] - u * dx - k * dy, a[1] - u * dy + k * dx];
        line([a, b], "#82cafe65", 1.2);
        line([v(4, 2), a, v(4, -2)], "#93d8ffb0", 1.3);
      }
  }
  function start({ line, circle, label, xy, A, w, h, mp, tackLimit }) {
    const locks = [];
    const avoid = (selector) => {
      const node = document.querySelector(selector);
      if (!node || !node.offsetWidth) return;
      const b = node.getBoundingClientRect(),
        rect = document.querySelector("#map").getBoundingClientRect();
      locks.push([
        b.left - rect.left,
        b.top - rect.top,
        b.right - rect.left,
        b.bottom - rect.top,
      ]);
    };
    for (const s of [
      "#drawbar",
      "#zoom",
      "#sources",
      "#legend",
      "#map-actions",
    ])
      avoid(s);
    const visual = (a, n, p) => [
      p[0] + n * Math.sin(a * deg),
      p[1] - n * Math.cos(a * deg),
    ];
    const shadow = (p, color, size = 1.7, dash = []) => {
      line(p, "#071621ce", size + 2, dash);
      line(p, color, size, dash);
    };
    const arrow = (p, a, color, size = 7) =>
      shadow(
        [visual(a + 150, size, p), p, visual(a - 150, size, p)],
        color,
        1.8,
      );
    function vessel(v) {
      const d = instrument(v),
        p = xy(d.r.path.at(-1)),
        focus = v === current();
      locks.push([p[0] - 22, p[1] - 22, p[0] + 22, p[1] + 22]);
      if (mp < 16 || focus) {
        const x = p[0] + v.label[0] - (v.label[0] < 0 ? 50 : 0),
          y = p[1] + v.label[1];
        locks.push([x - 2, y - 15, x + 57, y + 12]);
      }
      if (d.r.stale) return;
      const visible = focus || fleetScope,
        target = d.r.leg?.[1];
      if (focus && on("lay") && d.laylines) {
        for (const [i, seg] of d.laylines.entries()) {
          const color = i ? "#63ffc2" : "#ff9a94";
          const ray = tackLimit(seg),
            end = ray[1];
          const length = Math.hypot(end[0] - ray[0][0], end[1] - ray[0][1]);
          if (length < 5) continue;
          shadow(ray, color, 1.6, [5, 3]);
          circle(end, 2.7, color, 1.4, "#0c1e2c");
          if (length > 30)
            label(
              i ? "STBD 45°" : "PORT 45°",
              end[0] + (i ? 6 : 0),
              end[1] + (i ? -9 : 15),
              color,
            );
        }
      }
      if (
        visible &&
        on("target") &&
        target &&
        valid(d.brg) &&
        !state.review &&
        !state.draft
      ) {
        const end = xy(target),
          color = focus ? "#ffde91" : "#ddc58d";
        shadow([p, end], color, focus ? 1.8 : 1.25, [7, 5]);
        line(
          [0, 90, 180, 270].map((k) => visual(k, 6, end)),
          color,
          1.7,
          [],
          "#102839",
          true,
        );
        if (focus && Math.hypot(end[0] - p[0], end[1] - p[1]) > 138) {
          const side = end[0] < p[0] ? -1 : 1;
          label(
            "BRG " + bearing(d.brg),
            end[0] + side * 8,
            end[1] + 23,
            color,
            "600 12px Consolas",
            side < 0 ? "right" : "left",
          );
        }
      }
      if (visible && on("heading") && d.heading !== null) {
        const t = visual(d.heading, focus ? 68 : 40, p);
        shadow([p, t], "#f8fbff", 1.55, [3, 3]);
        arrow(t, d.heading, "#f8fbff", 6);
      }
      if (visible && on("course") && d.projected) {
        const t = xy(d.projected),
          color = focus ? "#5df9f1" : "#9ad4ee";
        shadow([p, t], color, focus ? 2.1 : 1.5);
        circle(t, 3.5, "#092233", 1, color);
        if (focus && Math.hypot(t[0] - p[0], t[1] - p[1]) > 94)
          label("+5 min", t[0] + 10, t[1], color, "600 11px Consolas", "left");
      }
    }
    fleet.forEach(vessel);
    const dom = [];
    function point(kind, q, position, title, tip) {
      const p = xy(position),
        [x, y] = p;
      if (x < 0 || x > w || y < 34 || y > h - 32) return;
      const wx = kind === "forecast",
        local = kind === "local";
      const color = wx ? "#8ed3ff" : local ? "#ffadc6" : "#81f7bd";
      const end = visual(
        q.to,
        Math.min(54, 25 + q.speed * 3) + (local ? 12 : 0),
        p,
      );
      const key = `${speed(q.speed)}`;
      shadow([p, end], color, 2.1, wx ? [5, 3] : []);
      arrow(end, q.to, color, 8);
      if (!local) {
        if (wx)
          line(
            [
              [x - 3, y - 3],
              [x - 3, y + 3],
              [x + 3, y + 3],
              [x + 3, y - 3],
            ],
            color,
            1.6,
            [],
            "#132d41",
            true,
          );
        else circle(p, 4, color, 1.7, "#071d28");
      }
      const length = 37,
        ox = x < w - 80 ? 1 : -1,
        oy = wx ? -1 : 1;
      const candidates = [
        [ox * 10, oy * 21],
        [ox * 10, oy * 45],
        [-ox * 14, oy * 28],
        [ox * 16, -oy * 30],
        [-ox * 10, -oy * 51],
        [ox * 5, oy * 71],
        [-ox * 5, oy * 81],
      ];
      for (const [dx, dy] of candidates) {
        const x1 = Math.round(x + dx - (dx < 0 ? length : 0)),
          y1 = Math.round(y + dy - 10);
        if (x1 < 3 || x1 + length > w - 3 || y1 < 38 || y1 > h - 65) continue;
        if (
          locks.some(
            ([a, b, c, d]) =>
              x1 + length + 3 >= a && x1 - 3 < c && y1 + 22 >= b && y1 - 2 < d,
          )
        )
          continue;
        locks.push([x1, y1, x1 + length, y1 + 20]);
        const hint = `${title} · ${key} ${units} · FROM ${bearing(q.from)} → TO ${bearing(q.to)} · ${tip}`;
        line([p, [x1 + (dx > 0 ? 1 : length - 1), y1 + 10]], color + "bb", 1);
        dom.push(
          `<span class="vector-tag ${kind}" tabindex="0" style="left:${x1}px;top:${y1}px" data-tip="${esc(hint)}" aria-label="${esc(hint)}">${key}</span>`,
        );
        break;
      }
    }
    const loc = (q) => [(q.lon - A.ox) * A.sx, (q.lat - A.oy) * A.sy];
    if (on("forecast") && !state.back && provider?.state === "ready") {
      for (const q of provider.samples)
        point(
          "forecast",
          q,
          loc(q),
          "NOAA HRRR · 10 m",
          utc(provider.validFrom) +
            " · " +
            q.lat.toFixed(5) +
            ", " +
            q.lon.toFixed(5),
        );
    }
    if (on("observations") && !state.back) {
      const snap = imports || archive;
      for (const q of snap?.records || [])
        point(
          "observations",
          q,
          loc(q),
          q.site + " · " + q.source,
          new Date(q.captureMs).toISOString() +
            " · age " +
            ((snap.stamp - q.captureMs) / 1000).toFixed(1) +
            " s at snapshot",
        );
    }
    if (on("local")) {
      for (const v of fleet)
        if (fleetScope || v === current()) {
          const d = instrument(v);
          if (valid(d.twd))
            point(
              "local",
              { to: (d.twd + 180) % 360, from: d.twd, speed: d.tws },
              d.r.path.at(-1),
              v.id + " · scripted",
              clock(centerTime() - d.r.age) + "Z · " + age(d.r),
            );
        }
    }
    const tags = $("#wind-points"),
      markup = dom.join("");
    if (tags.innerHTML !== markup) tags.innerHTML = markup;
  }
  return {
    mount,
    on,
    report,
    instrument,
    details,
    start,
    flow,
    record,
    receive,
    tick,
    sync,
    speed,
    bearing,
    get units() {
      return units;
    },
  };
})();
