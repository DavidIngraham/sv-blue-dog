// Run against an assembled GCS. No replacement solver, sky clock or test
// waveform: the paired renderer bundle supplies the actual mesh sampler.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(process.argv[2] || "build/site/fleet", "sim");
const load = (file) => readFile(resolve(root, file));
const use = (file) => import(pathToFileURL(resolve(root, file)));
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
const data = JSON.parse(await load("cartridge.json"));
const wasm = Buffer.from(data.wasm, "base64");
assert.equal(sha(wasm), data.wasm_sha256);
assert.equal(sha(await load("river.js")), data.renderer.sha256);
const code = await WebAssembly.compile(wasm);
const { meshField, elevation } = await use("river.js");
const { conditions, weatherCases, trialConditions, stressTrial, Vessel } =
  await use("vessel.js");
const mesh = meshField(),
  tolerance = data.batch.config.parity;
let checks = 0,
  worst = 0;
function check(world, frame) {
  const { p, ns, eta } = frame;
  assert(Math.abs(elevation(world.waves, p[0], p[1], ns) - eta) < 1e-9);
  const error = mesh.update(world.waves, frame, 1, true);
  assert(error <= tolerance, `Mesh at ${ns} ns: ${error}`);
  // Sample off-centre geometry as well as the exact central vertex.
  for (const i of [-16, 13]) {
    const index = 3 * ((mesh.n ** 2 - 1) / 2 + i * (mesh.n - 1));
    const [x, y, z] = mesh.positions.subarray(index, index + 3);
    assert(
      Math.abs(elevation(world.waves, x + p[0], y + p[1], ns) - z) <= tolerance,
    );
  }
  checks++;
  worst = Math.max(worst, error);
}
function sample(world, p, ns) {
  check(world, { p, ns, eta: elevation(world.waves, p[0], p[1], ns) });
}
// The submitted job is checked exactly. Decoding a decimal in Rust and
// reserializing it in the trace may introduce binary64 rounding.
function sameNumber(actual, expected) {
  assert(
    Math.abs(actual - expected) <=
      4 * Number.EPSILON * Math.max(1, Math.abs(expected)),
    `Changed physical input: ${actual} versus ${expected}`,
  );
}
const now = 1800000000,
  first = data.jobs[data.initial];
const sites = data.renderer.atlas.sites;
assert.equal(sites.length, 6);
const absent = { renderer: { atlas: { sites: [{ name: data.initial }] } } };
assert.throws(() => conditions(first, absent), /Missing weather/);
assert.throws(
  () => weatherCases(conditions(first)),
  /Missing regional weather/,
);
assert.throws(
  () => weatherCases({ ...conditions(first), weather: {} }),
  /Missing/,
);
const names = {
  "Dry calm": "Dry calm",
  Light: "Light",
  "Light dry": "Light",
  Installed: "Gorge breeze",
  "Gorge blow": "Gorge blow",
  Gorge: "Gorge",
  Swell: "Swell",
};
let launches = 0;
for (const [slot, site] of sites.entries()) {
  const job = data.jobs[site.name];
  const cases = weatherCases(conditions(job, data));
  assert.deepEqual(Object.keys(cases).sort(), Object.keys(names).sort());
  assert.deepEqual(cases["Light dry"], { ...cases.Light, rain: 0 });
  assert.equal(cases["Dry calm"].rain, 0);
  for (const [preset, key] of Object.entries(names)) {
    const s = cases[preset],
      source = site.weather[key];
    assert.equal(s.source, source);
    assert.equal(s.wake, false);
    assert(Math.hypot(s.wave, s.swell) <= 0.6);
    const id = "sc0" + (slot + 1);
    const v = await Vessel.create(data, code, id, slot, s, now);
    for (const [field, expected] of Object.entries(source))
      assert.deepEqual(
        v.job.scenario[field],
        expected,
        site.name + " " + preset + " " + field,
      );
    assert.equal(v.job.sea.rain, s.rain);
    assert.deepEqual(v.job.reach.policy.flow, source.current.slice(0, 2));
    assert(!("weather" in v.job) && !("source" in v.job));
    const { world } = v;
    assert(!world.waves.some((w) => w.packet));
    assert.equal(world.systems.length, 2);
    const [local, incoming] = world.systems;
    sameNumber(local.spectrum.period, source.period);
    const swell = source.jonswap.swell;
    for (const field of [
      "period",
      "lower",
      "upper",
      "gamma",
      "sharp",
      "skew",
      "spread_deg",
    ]) {
      assert(Number.isFinite(swell[field]));
      sameNumber(incoming.spectrum[field], swell[field]);
    }
    assert.equal(incoming.count, 16);
    assert.equal(local.count, 16 * source.jonswap.directions);
    assert.equal(world.scenario.jonswap.stress_spread_deg, undefined);
    check(world, v.frame);
    v.advance(120, now + 1);
    check(world, v.frame);
    launches++;
  }
  console.log(site.name, "ordinary starts", Object.keys(cases).length);
}

// Unchanged inputs are never rounded via slider values. Preserve deliberate
// overrides when moving, clear weather edits when choosing a named case.
const a = trialConditions(data, { site: data.initial });
// Explicitly absent incoming energy is different from a missing launch row.
const localOnly = structuredClone(a);
localOnly.source.jonswap.swell = null;
localOnly.swell = 0;
localOnly.swellPeriod = null;
const calm = await Vessel.create(data, code, "sc01", 0, localOnly, now);
assert.equal(calm.world.systems.length, 1);
assert.equal(calm.job.scenario.jonswap.swell, null);
await assert.rejects(
  Vessel.create(data, code, "sc01", 0, { ...localOnly, swell: 0.1 }, now),
  /No incoming train/,
);
const b = trialConditions(data, a, { site: sites[3].name });
assert.deepEqual(b.source, sites[3].weather[a.preset]);
const edit = trialConditions(data, a, {
  period: 2.0417893,
  duration: 60,
  wake: true,
});
const moved = trialConditions(data, edit, { site: sites[3].name });
assert.equal(moved.period, edit.period);
assert.equal(moved.swellPeriod, b.swellPeriod);
assert.deepEqual(moved.source.jonswap, b.source.jonswap);
const restored = trialConditions(data, moved, { preset: "Installed" });
assert.equal(restored.period, sites[3].weather["Gorge breeze"].period);
assert.equal(restored.duration, 60);
assert.equal(restored.wake, false);
const crossing = await Vessel.create(data, code, "sc01", 0, moved, now);
const packets = crossing.world.waves.filter((w) => w.packet);
assert.equal(packets.length, 5);
const { focus, at } = packets[0].packet;
assert.equal(elevation(packets, ...focus.slice(0, 2), 0), 0);
assert(
  Math.abs(
    elevation(packets, ...focus.slice(0, 2), at * 1e9) - crossing.job.sea.wakeM,
  ) < 1e-9,
);
assert.equal(elevation(packets, ...focus.slice(0, 2), 60e9), 0);
sample(crossing.world, focus, at * 1e9);
crossing.advance(5000, now + 5);
check(crossing.world, crossing.frame);

const expected = {
  "Hatchery marginal": [0.95, 2.9, 2.5, 20, 0.8, 1.5, 1],
  "Hatchery classic": [1.3, 3.2, 3, 17, 0.78, 1.45, 1.3],
  "Hatchery extreme": [1.65, 3.6, 3.3, 15, 0.8, 1.35, 1.5],
};
const before = structuredClone(crossing.job);
for (const [name, row] of Object.entries(expected)) {
  const reference = data.stress[name];
  const { job, world, advance } = await stressTrial(
    code,
    data.batch,
    crossing.job,
    reference,
  );
  const s = job.scenario,
    j = s.jonswap;
  assert.deepEqual(
    [s.hs, s.period, j.gamma, j.stress_spread_deg, j.lower, j.upper, j.skew],
    row,
  );
  assert.equal(j.sharp, 1.25);
  assert.equal(j.swell, null);
  assert.equal(job.bins, 16);
  assert.equal(world.systems.length, 1);
  assert.equal(world.systems[0].count, 16);
  assert.equal(world.waves.length, 16 + (16 * 17) / 2);
  assert(!world.waves.some((w) => w.packet));
  await assert.rejects(
    Vessel.create(data, code, "sc01", 0, { ...a, source: reference }, now),
    /Stress trials cannot join/,
  );
  const firstFrame = advance(0),
    step = advance(500);
  check(world, firstFrame.frame);
  check(world, step.frame);
  for (const seconds of [1, 12, 30, 60])
    sample(world, [0, 0, 0], seconds * 1e9);
  assert.deepEqual(crossing.job, before);
  console.log(name, "unreleased", s.period, "s");
}
console.log(
  JSON.stringify({
    solver: data.wasm_sha256,
    launches,
    checks,
    worst,
    tolerance,
  }),
);
