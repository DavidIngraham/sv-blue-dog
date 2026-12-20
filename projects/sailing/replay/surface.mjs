// V1 replay. ENU metres and elapsed nanoseconds, no independent time origin.
// The debug view uses exactly the exported component amplitudes and phases.
export function elevation(waves, x, y, ns) {
  const t = ns * 1e-9;
  let z = 0;
  for (const { a, k, omega, phase, packet } of waves) {
    let amp = a;
    if (packet) {
      const { at, focus, velocity, radius } = packet;
      const dx = x - focus[0] - velocity[0] * (t - at);
      const dy = y - focus[1] - velocity[1] * (t - at);
      amp *= Math.max(0, 1 - (dx * dx + dy * dy) / (radius * radius)) ** 4;
    }
    z += amp * Math.cos(k[0] * x + k[1] * y - omega * t + phase);
  }
  return z;
}
export function verify(trace, tolerance) {
  if (trace.schema !== 1 || !trace.frames.length)
    throw Error("Unknown or empty trace");
  let max = 0,
    last = -1;
  for (const { ns, p, eta } of trace.frames) {
    if (!Number.isSafeInteger(ns) || ns <= last)
      throw Error("Non-monotone replay");
    last = ns;
    max = Math.max(
      max,
      Math.abs(elevation(trace.world.waves, p[0], p[1], ns) - eta),
    );
  }
  if (!(max <= tolerance)) throw Error("Surface realization mismatch");
  return max;
}

// A tensor grid anchored exactly at CG. The trigonometric sum is separable
// on ENU axes. Use two one-dimensional tables per mode instead of trig per
// vertex. Only the submitted positions and slopes are rounded to float32.
export function meshField(radius = 72) {
  const n = 2 * radius + 1,
    size = n * n;
  const positions = new Float32Array(size * 3),
    slopes = new Float32Array(size * 2);
  const offset = new Float64Array(n),
    cx = new Float64Array(n),
    sx = new Float64Array(n);
  const z = new Float64Array(size),
    east = z.slice(),
    north = z.slice();
  function update(waves, { p, ns, eta }, scale = 1, regional = false) {
    const t = ns * 1e-9;
    z.fill(0);
    east.fill(0);
    north.fill(0);
    for (let i = 0; i < n; i++) {
      const a = (i - radius) / radius;
      offset[i] =
        scale * (4 * a + 9 * a ** 3 + 50 * a ** 9) +
        1500 * a ** 31 +
        (regional ? 10000 * a ** 49 : 0);
    }
    for (const { a, k, omega, phase, packet } of waves) {
      const base = k[0] * p[0] + k[1] * p[1] - omega * t + phase;
      for (let i = 0; i < n; i++) {
        const x = base + k[0] * offset[i];
        cx[i] = a * Math.cos(x);
        sx[i] = a * Math.sin(x);
      }
      if (packet) {
        // The compact packet is not separable. Retain the carrier tables
        // and include the envelope gradient in the submitted surface normals.
        const { at, focus, velocity, radius } = packet;
        const dx = p[0] - focus[0] - velocity[0] * (t - at);
        const dy = p[1] - focus[1] - velocity[1] * (t - at);
        const r2 = radius * radius;
        for (let j = 0; j < n; j++) {
          const ry = dy + offset[j];
          if (Math.abs(ry) >= radius) continue;
          const y = k[1] * offset[j],
            c = Math.cos(y),
            s = Math.sin(y);
          for (let i = 0, h = j * n; i < n; i++, h++) {
            const rx = dx + offset[i];
            const b = 1 - (rx * rx + ry * ry) / r2;
            if (b <= 0) continue;
            const u = cx[i] * c - sx[i] * s;
            const v = sx[i] * c + cx[i] * s;
            const w = b ** 4,
              grad = (-8 * b ** 3 * u) / r2;
            z[h] += w * u;
            east[h] += grad * rx - k[0] * w * v;
            north[h] += grad * ry - k[1] * w * v;
          }
        }
        continue;
      }
      for (let j = 0; j < n; j++) {
        const y = k[1] * offset[j],
          c = Math.cos(y),
          s = Math.sin(y);
        for (let i = 0, h = j * n; i < n; i++, h++) {
          z[h] += cx[i] * c - sx[i] * s;
          const d = sx[i] * c + cx[i] * s;
          east[h] -= k[0] * d;
          north[h] -= k[1] * d;
        }
      }
    }
    for (let j = 0, h = 0; j < n; j++)
      for (let i = 0; i < n; i++, h++) {
        positions[3 * h] = offset[i];
        positions[3 * h + 1] = offset[j];
        positions[3 * h + 2] = z[h];
        slopes[2 * h] = east[h];
        slopes[2 * h + 1] = north[h];
      }
    return Math.abs(positions[3 * ((size - 1) / 2) + 2] - eta);
  }
  return { positions, slopes, n, update };
}
