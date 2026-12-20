// Display arithmetic for the operational chart. No routing, commands or authority.
// The chart uses local [east,north] metres. Compass angles are true degrees,
// increasing clockwise. All speed inputs are earth-relative metres per second.
(function (root) {
  "use strict";
  const rad = Math.PI / 180;
  const finite = Number.isFinite;
  const wrap = (a) => ((a % 360) + 360) % 360;
  const delta = (a, b) => {
    const d = wrap(a - b);
    return d > 180 ? d - 360 : d;
  };
  const bearing = (x, y) => wrap(Math.atan2(x, y) / rad);
  const point = (v) =>
    Array.isArray(v) && v.length === 2 && finite(v[0]) && finite(v[1]);
  const vector = (a, s) => [s * Math.sin(a * rad), s * Math.cos(a * rad)];
  const along = (p, a, s) => {
    const [x, y] = vector(a, s);
    return [p[0] + x, p[1] + y];
  };
  const speed = (v) => finite(v) && v >= 0 && v <= 100;

  // Wind direction names the source. Arrows point where the air goes.
  function flow(from, mps) {
    if (!speed(mps)) return null;
    if (!mps) return [0, 0];
    return finite(from) ? vector(wrap(from + 180), mps) : null;
  }

  // Optional local replay record. Require measured TO components, observation
  // and fix epochs (Unix ms) and explicit validity. Never infer a direction
  // from a scalar speed, a forecast or the last accepted arrow.
  function observation(q, utcMs) {
    const label = (s) =>
      typeof s === "string" &&
      /^[\p{L}\p{N} ·_./-]{1,64}$/u.test(s) &&
      s.trim().length;
    const date = (t) => Number.isSafeInteger(t) && t > 0 && t <= 8.64e15;
    if (!q || !date(q.captureMs) || !date(q.fixMs) || !date(utcMs)) return null;
    const {
      site,
      lat,
      lon,
      east,
      north,
      captureMs,
      fixMs,
      source,
      confidence = null,
      frameMs = Math.max(captureMs, fixMs),
    } = q;
    const timely = (t) => date(t) && t <= utcMs;
    if (
      q.valid !== true ||
      !label(site) ||
      !label(source) ||
      !finite(lat) ||
      Math.abs(lat) > 90 ||
      !finite(lon) ||
      Math.abs(lon) > 180 ||
      !finite(east) ||
      !finite(north) ||
      !timely(captureMs) ||
      !timely(fixMs) ||
      !timely(frameMs) ||
      frameMs < Math.max(captureMs, fixMs) ||
      (confidence !== null &&
        (!finite(confidence) || confidence < 0 || confidence > 1))
    )
      return null;
    const mps = Math.hypot(east, north);
    if (mps < 0.2 || !speed(mps)) return null;
    const to = bearing(east, north);
    return {
      site,
      lat,
      lon,
      east,
      north,
      captureMs,
      fixMs,
      source,
      confidence,
      frameMs,
      valid: true,
      speed: mps,
      to,
      from: wrap(to + 180),
    };
  }

  const freshReport = (row, utcMs, seconds) =>
    finite(seconds) &&
    seconds >= 0 &&
    utcMs - Math.min(row.captureMs, row.fixMs) <= 1000 * seconds;

  function local(q, utcMs, maxAgeSeconds = 120) {
    const row = observation(q, utcMs);
    return row && freshReport(row, utcMs, maxAgeSeconds) ? row : null;
  }

  // All rows must have coherent provenance. Filter old records against the
  // selected file clock only, never the operator's clock or the active fleet.
  function reports(rows, utcMs, maxAgeSeconds = 120) {
    if (
      !Array.isArray(rows) ||
      !rows.length ||
      rows.length > 500 ||
      !finite(maxAgeSeconds) ||
      maxAgeSeconds < 0
    )
      return null;
    const valid = [];
    for (const q of rows) {
      const row = observation(q, utcMs);
      if (!row) return null;
      if (freshReport(row, utcMs, maxAgeSeconds)) valid.push(row);
    }
    return valid.length ? valid : null;
  }

  // Positive cross-track displacement is to starboard of the directed leg.
  // Avoid prolonging a segment into a fictitious approach after a turn.
  function crossTrack(pos, start, end) {
    if (!point(start)) return null;
    const dx = end[0] - start[0],
      dy = end[1] - start[1];
    const length = Math.hypot(dx, dy);
    if (!(length > 0.01 && length < 100000)) return null;
    const x = pos[0] - start[0],
      y = pos[1] - start[1];
    const u = (x * dx + y * dy) / (length * length);
    return u >= 0 && u <= 1 ? (x * dy - y * dx) / length : null;
  }

  // Ages in seconds are relative to a single display instant. In replay the
  // caller must supply a historical snapshot with ages at that replay clock.
  // Null suppresses an unavailable instrument. Thresholds are display choices.
  function compute(input = {}) {
    const out = {
      heading: null,
      cog: null,
      sog: null,
      twd: null,
      tws: null,
      twa: null,
      awa: null,
      aws: null,
      vmg: null,
      vmc: null,
      error: null,
      brg: null,
      range: null,
      eta: null,
      xte: null,
      projected: null,
      laylines: null,
    };
    if (!input || (input.replay && !input.historical)) return out;
    const {
      position,
      leg,
      target = leg?.[1],
      fixAge,
      windAge,
      headingAge = fixAge,
      speedAge = fixAge,
      maxAge = 120,
      windFrom,
      windSpeed,
      heading,
      sog,
      cog,
      tackAngle,
      leeway = 0,
      projectionSeconds = 60,
    } = input;
    const fresh = (s) => finite(s) && finite(maxAge) && s >= 0 && s <= maxAge;
    const fix = fresh(fixAge) && point(position);
    if (fresh(headingAge) && finite(heading)) out.heading = wrap(heading);
    if (fresh(speedAge) && speed(sog)) out.sog = sog;
    if (out.sog >= 0.2 && finite(cog)) {
      out.cog = wrap(cog);
      if (
        fix &&
        finite(projectionSeconds) &&
        projectionSeconds > 0 &&
        projectionSeconds <= 3600
      )
        out.projected = along(position, out.cog, projectionSeconds * sog);
    }
    if (fresh(windAge) && speed(windSpeed)) {
      out.tws = windSpeed;
      if (windSpeed >= 0.2 && finite(windFrom)) {
        out.twd = wrap(windFrom);
        if (out.heading !== null) out.twa = delta(out.twd, out.heading);
        if (out.cog !== null)
          out.vmg = sog * Math.cos(delta(out.twd, out.cog) * rad);
      }
      // Apparent FROM = vessel velocity minus air velocity. Two-dimensional
      // approximation at the vessel, without mast rotation or local flow bias.
      const air = flow(out.twd, windSpeed);
      if (air && (out.cog !== null || out.sog === 0)) {
        const [vx, vy] = vector(out.cog ?? 0, sog);
        const x = vx - air[0],
          y = vy - air[1];
        out.aws = Math.hypot(x, y);
        if (out.aws >= 0.2 && out.heading !== null)
          out.awa = delta(bearing(x, y), out.heading);
      }
    }
    if (!fix || !point(target)) return out;
    const dx = target[0] - position[0],
      dy = target[1] - position[1];
    const range = Math.hypot(dx, dy);
    if (!(range < 100000)) return out; // local chart only, never geodesics
    out.range = range;
    if (range <= 0.01 || input.arrived || input.loiter) return out;
    out.brg = bearing(dx, dy);
    if (point(leg?.[1]) && leg[1][0] === target[0] && leg[1][1] === target[1])
      out.xte = crossTrack(position, leg[0], target);
    if (out.cog !== null) {
      out.error = delta(out.brg, out.cog);
      out.vmc = sog * Math.cos(out.error * rad);
      if (out.vmc >= 0.2 && range / out.vmc <= 86400) out.eta = range / out.vmc; // seconds at constant radial closure
    }
    // Back-project the two assumed upwind tracks from the target. Port first.
    // Geometric only, with symmetric leeway, no current and no obstacle checks.
    const angle = tackAngle + leeway;
    if (
      out.twd !== null &&
      finite(tackAngle) &&
      tackAngle > 0 &&
      finite(leeway) &&
      leeway >= 0 &&
      angle < 90 &&
      Math.abs(delta(out.brg, out.twd)) <= angle
    ) {
      out.laylines = [1, -1].map((side) => [
        target.slice(),
        along(target, out.twd + side * angle, -range),
      ]);
    }
    return out;
  }
  root.sailing = Object.freeze({ compute, flow, local, reports });
})(globalThis);
