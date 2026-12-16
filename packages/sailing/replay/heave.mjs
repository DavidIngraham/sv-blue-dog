// Freeze the time relationship in the data, independent of the display rate.
// Mint follows the exact paired hull ordinate when available. During startup
// or faults the simulator can still show the current hull without an estimate.
export function heaveSeries(frames, cgZ) {
  let last = -1;
  return frames.map(({ ns, p, eta, estimate, heave_truth_m }) => {
    const now = ns / 1e6;
    const at = estimate?.heave_at_ms;
    const legacy = typeof estimate?.heave_valid !== "boolean";
    const paired =
      estimate?.heave_valid === true &&
      Number.isFinite(estimate.heave) &&
      Number.isFinite(heave_truth_m) &&
      Number.isSafeInteger(at) &&
      last < at &&
      at <= now;
    if (paired) last = at;
    return {
      now,
      time: paired ? at : now,
      hull: paired ? heave_truth_m : p[2] - cgZ,
      estimate: paired ? estimate.heave : null,
      surface: eta,
      legacy,
    };
  });
}

// Restart the stroke after a missing point, including a missed whole grant.
// The wave surface remains at its own recorded frame time.
export function heavePath(points, key, x, scale) {
  let command = "M";
  let path = "";
  let last = null;
  for (const point of points) {
    const y = point[key];
    if (!Number.isFinite(y)) {
      command = "M";
      continue;
    }
    if (last !== null && point.now - last > 100) command = "M";
    const time = key === "surface" ? point.now : point.time;
    path += command + x(time) + "," + (43 - (39 * y) / scale);
    command = "L";
    last = point.now;
  }
  return path;
}
