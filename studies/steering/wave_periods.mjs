// node studies/steering/wave_periods.mjs build/site/fleet [build/analysis/wave-periods.json]
// Read only the packaged station and this driver. The fixed gauge continues
// on the exported coefficients, never by moving or reviving a stopped hull.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, realpathSync, writeFileSync, lstatSync } from "node:fs";
import { dirname, extname, isAbsolute, relative, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [fleet, output] = process.argv.slice(2);
if (!fleet || process.argv.length > 4)
  throw Error("Expected fleet directory and optional build/analysis/*.json");
const files = [
  "sim/cartridge.json",
  "sim/vessel.js",
  "sim/engine.js",
  "common.js",
];
const read = (name) => readFileSync(resolve(fleet, name));
const hash = (input) => createHash("sha256").update(input).digest("hex");
const raw = read(files[0]);
const data = JSON.parse(raw);
const bytes = Buffer.from(data.wasm, "base64");
assert.equal(hash(bytes), data.wasm_sha256);
const source = data.renderer.atlas.waveSource;
assert.equal(source.runtime, data.meta.runtime);
assert.equal(source.configuration.gravity, data.batch.config.gravity);
assert.equal(source.binding, "BlueDogGorgeWaves::regionalForcing");
assert.match(source.reference.url, /^https:\/\//);
assert.match(source.reference.sha256, /^[a-f0-9]{64}$/);
assert.match(
  source.sha256["models/configurations/gorge-waves.sysml"],
  /^[a-f0-9]{64}$/,
);
// Bind the exact controls used by stressTrial to the archived public source
// identity. Do not fetch, execute, or redistribute the external simulator.
const reference = {
  published: source.reference,
  controls: data.stress,
};
const binary = await WebAssembly.compile(bytes);
const { conditions, weatherCases, stressTrial, trialConditions, Vessel } = await import(
  pathToFileURL(resolve(fleet, "sim/vessel.js"))
);
const gravity = data.batch.config.gravity;
const tau = 2 * Math.PI;
assert.equal(Object.keys(data.jobs).length, 6);
assert.equal(Object.keys(data.stress).length, 3);
assert.ok(gravity > 0 && data.jobs[data.initial]);

// Independent dispersion inversion by bisection. Along-ray speeds are signed
// positive down the peak ENU direction. Tp always refers to the water frame.
function peak(train, current, depth, launchSpeed) {
  const { period, hs, direction } = train;
  assert.ok(period > 0 && hs >= 0);
  if (hs === 0) return { hs_m: 0, intrinsic_s: null };
  const sigma = tau / period;
  const deep = (sigma * sigma) / gravity;
  let k = deep;
  if (depth != null) {
    assert.ok(depth > 0);
    let a = deep,
      b = deep + 1 / depth;
    for (let i = 0; i < 60; i++) {
      const m = (a + b) / 2;
      if (m * Math.tanh(m * depth) < deep) a = m;
      else b = m;
    }
    k = (a + b) / 2;
  }
  const east = Math.cos(direction);
  const along = current[0] * east + current[1] * Math.sin(direction);
  const kh2 = 2 * k * depth;
  const cg = (sigma / (2 * k)) * (depth == null ? 1 : 1 + kh2 / Math.sinh(kh2));
  const omega = sigma + k * along;
  const encounter = omega - k * launchSpeed * east;
  assert.ok(cg + along > 0 && omega > 0);
  return {
    hs_m: hs,
    intrinsic_s: period,
    direction_rad_enu: direction,
    wavelength_m: tau / k,
    projected_current_mps: along,
    bank_s: tau / omega,
    intrinsic_group_mps: cg,
    bank_group_mps: cg + along,
    launch_encounter_hz: encounter / tau,
    launch_encounter_s:
      Math.abs(encounter) < 1e-12 ? null : tau / Math.abs(encounter),
  };
}

const sites = Object.entries(data.jobs).map(([site, job]) => {
  const weather = weatherCases(conditions(job, data));
  assert.equal(Object.keys(weather).length, 7);
  const cases = Object.entries(weather).map(([preset, settings]) => {
    const s = settings.source,
      depth = s.jonswap.depth;
    const swell = s.jonswap.swell;
    assert.ok(!settings.wake && !s.jonswap.stress_spread_deg && swell);
    assert.equal(settings.period, s.period);
    assert.equal(settings.swellPeriod, swell.period);
    const hs = Math.hypot(s.hs, swell.hs);
    assert.ok(hs <= 0.6);
    const at = (train) =>
      peak(train, s.current, depth, job.scenario.launch_speed);
    return {
      preset,
      wind_mps: s.wind.slice(0, 2),
      current_mps: s.current.slice(0, 2),
      depth_m: depth,
      combined_linear_hs_m: hs,
      chop: at(s),
      swell: at(swell),
    };
  });
  return { site, launch_east_mps: job.scenario.launch_speed, cases };
});

// A small direct DFT keeps the gauge independent of the simulator and does
// not infer the dominant period by looking for its biggest input component.
const hz = 8,
  mixedHz = 32,
  seconds = 256;
const segment = 64 * hz,
  stride = segment / 2;
const cache = new Map();
function windowKernels(size) {
  if (!cache.has(size)) {
    const kernels = Array.from({ length: size / 2 + 1 }, (_, i) => {
      const c = new Float64Array(size),
        s = new Float64Array(size);
      for (let j = 0; j < size; j++) {
        const angle = (tau * i * j) / size;
        const h = (1 - Math.cos((tau * j) / size)) / 2;
        c[j] = h * Math.cos(angle);
        s[j] = h * Math.sin(angle);
      }
      return { c, s };
    });
    cache.set(size, kernels);
  }
  return cache.get(size);
}
function dominant(p) {
  return segment / hz / p.indexOf(Math.max(...p));
}
function spectrum(x, sum) {
  const count = x.length;
  const segment = 2 * (sum.length - 1);
  const stride = segment / 2;
  const kernels = windowKernels(segment);
  const p = new Float64Array(kernels.length);
  for (let start = 0; start <= count - segment; start += stride) {
    let mean = 0;
    for (let j = 0; j < segment; j++) mean += x[start + j] / segment;
    for (let i = 1; i < kernels.length; i++) {
      const { c, s } = kernels[i];
      let re = 0,
        im = 0;
      for (let j = 0; j < segment; j++) {
        const a = x[start + j] - mean;
        re += a * c[j];
        im += a * s[j];
      }
      p[i] += re * re + im * im;
    }
  }
  for (let i = 1; i < p.length; i++) sum[i] += p[i];
  return dominant(p);
}
function stats(rate = hz) {
  return {
    rate,
    energy: 0,
    vertical: 0,
    acceleration: 0,
    m2: 0,
    m3: 0,
    peaks: [],
    bin: new Float64Array(((segment / hz) * rate) / 2 + 1),
  };
}
function addGauge(acc, eta, speed, accel) {
  const count = seconds * acc.rate;
  assert.equal(eta.length, count);
  const mean = eta.reduce((a, b) => a + b, 0) / count;
  for (let i = 0; i < count; i++) {
    const centered = eta[i] - mean;
    acc.energy += eta[i] ** 2;
    acc.m2 += centered ** 2;
    acc.m3 += centered ** 3;
    acc.vertical += speed[i] ** 2;
    acc.acceleration += accel[i] ** 2;
  }
  acc.peaks.push(spectrum(eta, acc.bin));
}
function summary(acc) {
  const n = seconds * acc.rate * acc.peaks.length;
  return {
    dominant_bank_s: dominant(acc.bin),
    per_draw_range_s: acc.peaks.length > 1 ?
      [Math.min(...acc.peaks), Math.max(...acc.peaks)] : undefined,
    rms_elevation_m: Math.sqrt(acc.energy / n),
    hs_temporal_m: 4 * Math.sqrt(acc.m2 / n),
    skewness: acc.m3 / n / (acc.m2 / n) ** 1.5,
    rms_vertical_mps: Math.sqrt(acc.vertical / n),
    rms_vertical_accel_mps2: Math.sqrt(acc.acceleration / n),
  };
}
// Each gauge combines all phases at x=y=0 in shore time. The linear prefix
// ends before any bound pairs or per-ray harmonics. Check the largest actual
// bank frequency, including every such term, before sampling. Even the cubic
// moment must not fold its high-frequency products back into the mean.
function capture(waves, primary, linear, full, shape) {
  assert.equal(linear.rate, full.rate);
  const rate = full.rate, count = seconds * rate;
  const maxHz = Math.max(...waves.map((w) => w.omega / tau));
  assert.ok(waves.every((w) => !w.packet && w.omega > 0));
  assert.ok(3 * maxHz < rate, "Sampling too slowly for this realization");
  const arrays = Array.from({ length: 6 }, () => new Float64Array(count));
  let residual = 0;
  for (let j = 0; j < count; j++) {
    const t = j / rate;
    let re = 0, im = 0, vertical = 0, acceleration = 0;
    for (let i = 0; i < waves.length; i++) {
      const { a, omega, phase, sigma } = waves[i];
      const angle = phase - omega * t;
      const r = a * Math.cos(angle), q = a * Math.sin(angle);
      re += r;
      vertical += sigma * q;
      acceleration -= sigma ** 2 * r;
      if (i < primary) im += q;
      if (i === primary - 1) {
        arrays[0][j] = re;
        arrays[1][j] = vertical;
        arrays[2][j] = acceleration;
      }
    }
    arrays[3][j] = re;
    arrays[4][j] = vertical;
    arrays[5][j] = acceleration;
    if (shape) {
      const { sharp, skew, kp } = shape;
      const z = arrays[0][j];
      const check = z + (kp / 2) * (sharp * (z * z - im * im) + 2 * skew * z * im);
      residual = Math.max(residual, Math.abs(check - re));
    }
  }
  addGauge(linear, ...arrays.slice(0, 3));
  addGauge(full, ...arrays.slice(3));
  return { maxHz, residual };
}
const seeds = Array.from(
  { length: 12 },
  (_, i) => data.jobs[data.initial].seed + i,
);
async function gauge(name, reference) {
  const { sharp, skew, depth } = reference.jonswap;
  const base = data.jobs[data.initial];
  const input = peak(
    reference,
    reference.current,
    depth,
    base.scenario.launch_speed,
  );
  const kp = tau / input.wavelength_m;
  const linear = stats(),
    full = stats();
  let maximumError = 0;
  const coefficientHash = createHash("sha256");
  for (const seed of seeds) {
    const { world } = await stressTrial(
      binary,
      data.batch,
      { ...base, seed },
      reference,
    );
    const { waves, systems } = world;
    coefficientHash.update(JSON.stringify(waves));
    assert.equal(systems.length, 1);
    const primary = systems[0].count;
    assert.equal(primary, 16);
    assert.equal(systems[0].start, 0);
    assert.equal(waves.length, primary + (primary * (primary + 1)) / 2);
    const m0 = waves.slice(0, primary).reduce((e, w) => e + w.a ** 2 / 2, 0);
    assert.ok(Math.abs(4 * Math.sqrt(m0) - reference.hs) < 1e-10);
    const { residual } = capture(waves, primary, linear, full, { sharp, skew, kp });
    maximumError = Math.max(maximumError, residual);
  }
  assert.ok(maximumError < 1e-9);
  return {
    name,
    input,
    coefficients_sha256: coefficientHash.digest("hex"),
    max_shape_residual_m: maximumError,
    linear: summary(linear),
    full: summary(full),
  };
}
const references = [];
for (const [name, s] of Object.entries(data.stress))
  references.push(await gauge(name, s));

// Match the station's first six fleet slots in cartridge insertion order.
// The shipped Vessel performs its own admission, seed offset and warm-up.
// After that frame only the realized surface is queried, without a hull run.
const mixed = [];
for (const [slot, row] of sites.entries()) {
  const { site, cases } = row;
  const meta = data.renderer.atlas.sites.find((s) => s.name === site);
  const settings = trialConditions(data, { site }, { preset: "Swell" });
  const id = "sc" + String(slot + 1).padStart(2, "0");
  const v = await Vessel.create(data, binary, id, slot, settings, 1800000000);
  const { waves, systems } = v.world;
  assert.equal(v.job.seed, data.jobs[site].seed + 101 * slot);
  assert.equal(systems.length, 2);
  assert.equal(systems[0].name, "wind_sea");
  assert.equal(systems[1].name, "swell");
  assert.deepEqual(v.job.scenario.jonswap, meta.weather.Swell.jonswap);
  const input = cases.find((c) => c.preset === "Swell");
  let primary = 0;
  for (const [system, train] of [[systems[0], input.chop], [systems[1], input.swell]]) {
    assert.equal(system.start, primary);
    assert.ok(system.count > 0);
    assert.equal(system.spectrum.period, train.intrinsic_s);
    const modes = waves.slice(primary, primary + system.count);
    const m0 = modes.reduce((e, w) => e + w.a ** 2 / 2, 0);
    assert.ok(Math.abs(4 * Math.sqrt(m0) - train.hs_m) < 1e-10);
    primary += modes.length;
  }
  const { p, ns, eta } = v.frame;
  const check = waves.reduce((sum, w) => sum + w.a * Math.cos(
    w.k[0] * p[0] + w.k[1] * p[1] - w.omega * ns * 1e-9 + w.phase), 0);
  assert.ok(Math.abs(check - eta) < 1e-9);
  const linear = stats(mixedHz), full = stats(mixedHz);
  const { maxHz } = capture(waves, primary, linear, full);
  const arrival = meta.development.trials.Swell;
  mixed.push({
    site, id, slot, seed: v.job.seed, initial_frame_s: ns * 1e-9,
    terminal_at_frame: v.terminal ?? null,
    reference: arrival.reference, source_period_s: arrival.sourcePeakS,
    source_component_s: arrival.sourceComponentS,
    source_hs_m: Math.sqrt(arrival.incidentHsSquaredM2),
    travel_s: arrival.transport.travelS, input,
    coefficients_sha256: hash(JSON.stringify(waves)),
    linear_modes: primary, all_modes: waves.length, max_bank_hz: maxHz,
    linear: summary(linear), full: summary(full),
  });
}
const provenance = {
  packaged_sha256: Object.fromEntries(
    files.map((f) => [f, hash(f === files[0] ? raw : read(f))]),
  ),
  driver_sha256: hash(readFileSync(new URL(import.meta.url))),
  node: process.version,
  solver_sha256: hash(bytes),
  stress_sha256: hash(JSON.stringify(data.stress)),
  reference,
  reference_controls_sha256: hash(JSON.stringify(reference)),
  wave_source_sha256: hash(JSON.stringify(source)),
  wave_binding: source.binding,
  wave_input_sha256: source.sha256,
  gravity_mps2: gravity,
  assembly: data.jobs[data.initial].sea.installed.identity,
  chart_sha256: data.meta.sha256,
  model_runtime: source.runtime,
};
const result = {
  methods: {
    sites:
      "Nominal linear peaks at mean ENU direction. Launch encounter assumes constant initial ground speed. No vessel motion or launch decision is inferred.",
    references:
      "Isolated, unreleased fixed bank gauge x=y=0. Mean-removed 4σ and skewness pooled over draws. Peak of summed Hann-window powers. Vertical kinematics follow the current at mean water level, not a pressure prediction or measured hull acceleration.",
    mixed:
      "One realized ordinary Swell field per fleet slot. The 256 s bank record begins at trial time zero, summing chop and swell together at the fixed local origin. Linear includes both primary trains. Full also includes bound pairs and harmonics. The vessel is only advanced through its startup frame. Continuing the coefficient history does not continue a valid hull trajectory.",
    mixed_sample_hz: mixedHz,
    mixed_nyquist_hz: mixedHz / 2,
    seeds,
    sample_hz: hz,
    duration_s: seconds,
    segment_s: segment / hz,
    stride_s: stride / hz,
    frequency_resolution_hz: hz / segment,
  },
  sites,
  references,
  mixed,
};
// Preserve the serialized control numbers exactly for independent rehashing.
const diagnostics = JSON.parse(
  JSON.stringify(result, (k, v) => {
    if (typeof v !== "number") return v;
    assert.ok(Number.isFinite(v), k);
    return Number(v.toPrecision(6));
  }),
);
const json = JSON.stringify({ provenance, ...diagnostics }, null, 2) + "\n";
if (!output) process.stdout.write(json);
else {
  const out = resolve(output),
    dir = realpathSync(dirname(out));
  const path = relative(realpathSync("build/analysis"), dir);
  if (
    isAbsolute(path) ||
    path.startsWith("..") ||
    extname(out) !== ".json" ||
    lstatSync(out, { throwIfNoEntry: false })?.isSymbolicLink()
  )
    throw Error("Provide a JSON output under build/analysis");
  writeFileSync(out, json);
}
