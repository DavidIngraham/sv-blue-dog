// Replay the six combined departures using the Fleet UI adapter. Compare the
// predicted maximum heel with the next six samples under closed-loop control.
// The pilot can revise the target between samples. This is an operational
// forecast check, not an open-loop system identification experiment.
import assert from "node:assert/strict";
import { readFileSync as read, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [fleet, root, priorFleet, wasmFile] = process.argv.slice(2);
const hash = (b) => createHash("sha256").update(b).digest("hex");
const path = (name) => resolve(fleet, "sim", name);
const { trimTrial, stabilityTrial } = await import(
  pathToFileURL(path("vessel.js"))
);
const raw = read(path("cartridge.json"));
const d = JSON.parse(raw);
const paired = read(resolve(root, "paired.json"));
const study = JSON.parse(paired);
const wasm = wasmFile ? read(wasmFile) : Buffer.from(d.wasm, "base64");
if (!wasmFile) assert.equal(hash(wasm), d.wasm_sha256);
assert.equal(hash(wasm), study.solver);
assert.deepEqual(d.stability, study.profile);
assert.equal(d.meta.runtime, study.runtime);
const binary = await WebAssembly.compile(wasm);
const stability = stabilityTrial(d.stability, "Combined");
const steps = d.stability.horizonMs / 100;
assert(Number.isInteger(steps));
const deg = (v) => (v * 180) / Math.PI;
const rows = [];
for (const r of study.rows.filter((r) => r.mode === "Diverse")) {
  const j = structuredClone(d.jobs[r.site]);
  const { weather } = d.renderer.atlas.sites.find((s) => s.name === r.site);
  j.seed = r.seed;
  const sim = await trimTrial(binary, d.batch, j, {
    source: weather.Swell,
    rain: j.sea.rain,
    stability,
  });
  const input = hash(JSON.stringify(sim.job));
  if (input !== r.input) {
    // A publication rebuild can change the provenance of the enclosing
    // model. Check the recorded digest on a copy only. Run the current job.
    assert(
      priorFleet,
      "Provide the original Fleet directory to compare fingerprints",
    );
    const prior = read(resolve(priorFleet, "sim", "cartridge.json"));
    assert.equal(hash(prior), study.cartridge);
    const check = structuredClone(sim.job);
    check.integrated.fingerprint =
      JSON.parse(prior).jobs[r.site].integrated.fingerprint;
    assert.equal(hash(JSON.stringify(check)), r.input);
  }
  const frames = [];
  for (let t = 0; t <= 60000; t += 100) {
    const { frame: f, terminal } = sim.advance(t);
    const forecast = f.stability.forecast;
    const b = f.estimate;
    // The retired flat-water proxy, evaluated on the same new IMU inputs.
    // Geometry is from the current fit. It is used only as a comparator.
    const c = d.batch.config,
      fit = j.sea.installed;
    const w = (2 * Math.PI) / 1.1;
    const oldPitch =
      (b.pitch * Math.cos(w * 0.3) + (b.body_rate[1] * Math.sin(w * 0.3)) / w) *
      Math.exp(-0.3);
    const flat = Math.max(
      0,
      Math.min(
        1,
        (c.depth +
          fit.waterlineM +
          c.rudderSpan * Math.cos(b.roll + 0.3 * b.body_rate[0]) -
          (c.arm + fit.cgM[0]) * Math.sin(oldPitch)) /
          c.rudderSpan,
      ),
    );
    frames.push({
      flat,
      wet: f.forces_flu.rudder_wet,
      blade: forecast?.blade_fraction,
      held:
        forecast?.held_peak_rad == null ? null : deg(forecast.held_peak_rad),
      t: f.ns / 1e6,
      roll: Math.abs(deg(f.roll)),
      peak: forecast?.applied ? deg(forecast.peak_rad) : null,
      mode: f.command.mode,
    });
    if (terminal || t === 60000) {
      assert.equal(terminal || "Limit", r.terminal);
      assert.equal(f.ns / 1e6, r.ms);
      assert(Math.abs(f.p[0] - r.east) < 1e-6, r.site);
      break;
    }
  }
  assert.equal(frames.filter((f) => f.peak != null).length, r.active);
  const pairs = [];
  for (let i = 0; i + steps < frames.length; i++) {
    const f = frames[i];
    if (f.peak == null) continue;
    const future = frames.slice(i + 1, i + 1 + steps);
    if (future.at(-1).t !== f.t + d.stability.horizonMs) continue;
    const actual = Math.max(...future.map((x) => x.roll));
    const wet = future[2].wet;
    assert(Number.isFinite(f.held) && Number.isFinite(f.flat));
    assert(wet >= -1e-6 && wet <= 1.000001 && f.blade >= 0 && f.blade <= 1);
    pairs.push({
      t: f.t,
      predicted: f.peak,
      held: f.held,
      actual,
      mode: f.mode,
      flat: f.flat,
      blade: f.blade,
      wet,
    });
  }
  const final = frames.at(-1 - steps);
  const observed = Math.max(...frames.slice(-steps).map((f) => f.roll));
  const mae =
    pairs.reduce((s, p) => s + Math.abs(p.predicted - p.actual), 0) /
    pairs.length;
  const last = {
    site: r.site,
    stop: r.terminal,
    mode: final.mode,
    predicted: final.peak,
    observed,
    mae,
    windows: pairs.length,
  };
  console.log(
    r.site,
    final.mode,
    final.peak?.toFixed(1),
    observed.toFixed(1),
    pairs.length,
    mae.toFixed(1),
  );
  rows.push({ ...last, input, pairs });
}
assert.equal(rows.length, 6);
writeFileSync(
  resolve(root, "forecast.json"),
  JSON.stringify({
    paired: hash(paired),
    solver: hash(wasm),
    cartridge: hash(raw),
    driver: hash(read(new URL(import.meta.url))),
    rows,
  }),
);
