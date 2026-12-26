// Optional forecast overlay for the local study. No request on startup, pan,
// vessel selection or timeline changes. All clock values exposed here are UTC ms.
// Data and model references are in ../README.md. This is never a guidance input.
(() => {
  "use strict";
  const lat = [45.715, 45.701, 45.6929, 45.69265, 45.7011, 45.692];
  const lon = [-121.494, -121.463, -121.423, -121.393, -121.342, -121.2945];
  const url =
    "https://api.open-meteo.com/v1/forecast?latitude=" +
    lat +
    "&longitude=" +
    lon +
    "&hourly=wind_speed_10m,wind_direction_10m" +
    "&models=gfs_hrrr&cell_selection=nearest&forecast_hours=2" +
    "&wind_speed_unit=ms&timeformat=unixtime&timezone=GMT";
  const info = Object.freeze({
    title: "HRRR · 10 m",
    attribution: "Open-Meteo · NOAA HRRR",
    creditUrl: "https://open-meteo.com/",
    licenseUrl: "https://creativecommons.org/licenses/by/4.0/",
    modelId: "gfs_hrrr",
    resolutionKm: 3,
    modelRun: null, // Not returned by this endpoint. generationtime_ms is compute time.
  });
  const hour = 3600000;
  const require = (ok) => {
    if (!ok) throw new Error("Unexpected HRRR response");
  };

  // WGS84 samples are at returned grid centres. Multiple requests can snap
  // to one cell. Missing/calm cells carry no direction and draw no arrow.
  function decode(text, source, retrieved) {
    const rows = JSON.parse(text);
    require(Array.isArray(rows) && rows.length === lat.length);
    const cells = new Map();
    const validFrom = rows[0].hourly.time[0] * 1000;
    require(
      Number.isSafeInteger(validFrom) &&
        validFrom > 0 &&
        validFrom <= 8640000000000000 - hour &&
        validFrom % hour === 0,
    );
    for (const [i, row] of rows.entries()) {
      require(
        (row.location_id ?? 0) === i &&
          row.utc_offset_seconds === 0 &&
          row.timezone === "GMT",
      );
      require(row.model === undefined || row.model === info.modelId);
      const units = row.hourly_units;
      require(
        units.time === "unixtime" &&
          units.wind_speed_10m === "m/s" &&
          units.wind_direction_10m === "°",
      );
      const { latitude: y, longitude: x, hourly: v } = row;
      require(Number.isFinite(x) && Number.isFinite(y));
      // A nearest 3 km cell must be within one nominal cell of the requested
      // site. This also catches coordinates silently reordered by a provider.
      require(
        Math.hypot(111.2 * (y - lat[i]), 77.7 * (x - lon[i])) <=
          info.resolutionKm,
      );
      const { time, wind_speed_10m: s, wind_direction_10m: d } = v;
      require([time, s, d].every((a) => Array.isArray(a) && a.length === 2));
      require(
        time[0] === validFrom / 1000 && time[1] === (validFrom + hour) / 1000,
      );
      const speed = s[0],
        from = d[0] === 360 ? 0 : d[0];
      require(speed === null || (Number.isFinite(speed) && speed >= 0));
      require(
        from === null || (Number.isFinite(from) && from >= 0 && from < 360),
      );
      const key = y + "," + x;
      const old = cells.get(key);
      require(!old || (old.speed === speed && old.from === from));
      cells.set(key, { lat: y, lon: x, speed, from });
    }
    let calm = 0,
      missing = 0;
    const samples = [];
    for (const value of cells.values()) {
      if (value.speed === 0) {
        calm++;
        continue;
      }
      if (value.speed === null || value.from === null) {
        missing++;
        continue;
      }
      const to = (value.from + 180) % 360;
      const a = (to * Math.PI) / 180;
      samples.push(
        Object.freeze({
          ...value,
          to,
          east: value.speed * Math.sin(a),
          north: value.speed * Math.cos(a),
        }),
      );
    }
    // This is an instantaneous forecast, held on the display only until
    // the next hourly sample. Never substitute a future sample or another model.
    return {
      source,
      retrieved,
      validFrom,
      validTo: validFrom + hour,
      calm,
      missing,
      cells: cells.size,
      samples: Object.freeze(samples),
      state: samples.length || calm ? "ready" : "unavailable",
      message:
        !samples.length && !calm
          ? "No wind reported in these cells."
          : source === "archive"
            ? "Historical forecast. Fixed UTC sample."
            : "Hourly forecast. UTC clock, separate from the simulation.",
    };
  }

  function empty(source, state, message) {
    return {
      source,
      state,
      message,
      validFrom: null,
      validTo: null,
      retrieved: null,
      missing: 0,
      calm: 0,
      cells: 0,
      samples: [],
    };
  }
  function archive() {
    try {
      const a = globalThis.FleetWeatherArchive;
      require(a.url === url);
      const field = decode(a.payload, "archive", a.retrieved);
      require(field.validFrom <= a.retrieved && a.retrieved < field.validTo);
      return field;
    } catch {
      return empty("archive", "unavailable", "No verified archive available.");
    }
  }

  let field = archive(),
    pending = null,
    controller = null,
    lastAttempt = -Infinity;
  function snapshot({ replay = false, now = Date.now() } = {}) {
    if (replay)
      return {
        ...info,
        ...empty(field.source, "replay", "Forecast hidden in mission replay."),
      };
    const result = { ...info, ...field };
    if (
      field.source === "api" &&
      field.validFrom !== null &&
      (!Number.isFinite(now) ||
        now < field.retrieved ||
        field.retrieved < field.validFrom ||
        now >= field.validTo)
    ) {
      return {
        ...result,
        state: "stale",
        samples: [],
        message: "Forecast outside its UTC display hour or clock mismatch.",
      };
    }
    return result;
  }
  function offline() {
    controller?.abort();
    pending = null;
    controller = null;
    field = archive();
    return snapshot();
  }

  // Bound the decoded body even if Content-Length is unavailable (CORS,
  // compressed or chunked transfer). Do not parse partial fields.
  async function readField(response) {
    const limit = 32768;
    require(
      response.ok &&
        response.headers.get("content-type")?.split(";")[0] ===
          "application/json",
    );
    require(Number(response.headers.get("content-length") || 0) <= limit);
    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8", { fatal: true });
    let text = "",
      size = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) return text + decoder.decode();
        size += value.byteLength;
        require(size <= limit);
        text += decoder.decode(value, { stream: true });
      }
    } finally {
      reader.releaseLock();
    }
  }
  function refresh({ replay = false } = {}) {
    if (replay) return Promise.resolve(snapshot({ replay }));
    if (pending) return pending;
    const active = snapshot();
    if (active.source === "api" && active.state === "ready")
      return Promise.resolve(active);
    const now = performance.now();
    if (now - lastAttempt < 60000)
      return Promise.resolve({
        ...active,
        message: "Allow one minute between requests.",
      });
    lastAttempt = now;
    field = empty(
      "api",
      "loading",
      "Fetching six fixed public reach locations.",
    );
    const task = new AbortController();
    controller = task;
    const timer = setTimeout(() => task.abort(), 10000);
    pending = Promise.resolve().then(async () => {
      try {
        if (controller !== task) return snapshot();
        const response = await fetch(url, {
          method: "GET",
          mode: "cors",
          credentials: "omit",
          cache: "no-store",
          redirect: "error",
          referrerPolicy: "no-referrer",
          signal: task.signal,
        });
        const body = await readField(response);
        require(!task.signal.aborted);
        if (controller === task) field = decode(body, "api", Date.now());
      } catch {
        task.abort();
        if (controller === task)
          field = empty(
            "api",
            "error",
            "Forecast unavailable. Retry later or choose Archive.",
          );
      } finally {
        clearTimeout(timer);
        if (controller === task) {
          controller = null;
          pending = null;
        }
      }
      return snapshot();
    });
    return pending;
  }
  globalThis.FleetWeather = Object.freeze({ snapshot, offline, refresh });
})();
