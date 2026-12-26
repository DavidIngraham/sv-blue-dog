// node studies/steering/roll_observer.mjs <fleet> [wasm] > samples.json
// Hold both drives off. Compare only after each step, on the capture clock.
import assert from "node:assert/strict";
import { readFileSync as read } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [fleet, wasm] = process.argv.slice(2);
const path = (name) => resolve(fleet, "sim", name);
const hash = (b) => createHash("sha256").update(b).digest("hex");
const cartridge = read(path("cartridge.json")),
  platform = read(path("platform.json"));
const d = JSON.parse(cartridge),
  blank = JSON.parse(platform);
const binary = wasm ? read(wasm) : Buffer.from(d.wasm, "base64");
if (!wasm) assert.equal(hash(binary), d.wasm_sha256);
const { engine } = await import(pathToFileURL(path("engine.js")));
const { trimReadout } = await import(pathToFileURL(path("vessel.js")));
const sim = await engine(await WebAssembly.compile(binary));
const runs = [];
const policy = d.jobs[d.initial].sea.rollObserver;
assert.equal(policy.windowMs, 300);
assert.equal(d.renderer.atlas.sites[3].name, "Mosier");
for (const [i, { name, weather }] of d.renderer.atlas.sites.entries()) {
  for (let draw = 0; draw < 24; draw++) {
    const j = structuredClone((draw % 2 ? blank : d).jobs[name]);
    const challenge = draw >= 16;
    const sea = !challenge && draw % 4 < 2 ? "Dry calm" : "Swell";
    const speed = challenge
      ? [0, 0, 12, 12][draw % 4]
      : [0, 6, 10, 13][(i + Math.floor(draw / 4) + (draw % 2)) % 4];
    const trim =
      (draw % 3 === 0 ? 0.6 : draw % 3 === 1 ? 1.1 : 1.45) *
      ((i + Math.floor(draw / 2)) % 2 ? 1 : -1);
    const azimuth = [0, 1.2, -1.2][(i + draw) % 3];
    Object.assign(j.scenario, structuredClone(weather[sea]), {
      end: 80,
      wake_passage: false,
      launch_trim: trim,
      wind: [speed * Math.cos(azimuth), speed * Math.sin(azimuth), 0],
    });
    j.reach.region.target = [80, 0];
    j.reach.policy.flow = j.scenario.current.slice(0, 2);
    j.seed += 101 * i + 7919 * (draw + 41 + (draw >= 20 ? 97 : 0));
    j.integrated.events.push({ fault: "Wind", start: 0, end: 200000 });
    sim.startInteractive({ ...d.batch, jobs: [j] });
    const run = {
      name,
      draw,
      split:
        draw >= 20
          ? "fresh"
          : challenge
            ? "challenge"
            : i < 3
              ? "fit"
              : i === 3
                ? "threshold"
                : "check",
      sea,
      trim,
      speed,
      azimuth,
      seed: j.seed,
      installed: j.sea.installed.identity,
      samples: [],
    };
    const truth = new Map();
    for (let ms = 0; ms <= 5000; ms += 50) {
      const { frame: f, metrics } = sim.advance(ms);
      assert(!f.supervisor.enabled && !f.wind_solution && !f.wind_fresh);
      assert(metrics?.terminal || f.ns / 1e6 === ms);
      truth.set(f.ns / 1e6, f.forces_flu.sail.moment[0]);
      const load = f.roll_observer;
      if (load && load.capture_ms !== run.samples.at(-1)?.capture_ms) {
        if (load.wave_limited) {
          assert(!load.resolved);
          assert.match(
            trimReadout(f),
            /No fresh wind.*Roll moment uncertain .wave motion./,
          );
        }
        let actual = 0;
        for (let k = 0; k <= 6; k++)
          actual +=
            (truth.get(load.capture_ms - 50 * k) *
              (k === 0 || k === 6 ? 0.5 : 1)) /
            6;
        assert(Number.isFinite(actual));
        run.samples.push({ ...load, actual });
      }
      if (metrics?.terminal) break;
    }
    assert(run.samples.length > 0, JSON.stringify([name, draw]));
    runs.push(run);
  }
}
console.log(
  JSON.stringify({
    wasm: hash(binary),
    cartridge: hash(cartridge),
    platform: hash(platform),
    runtime: d.meta.runtime,
    policy,
    runs,
  }),
);
