// node studies/steering/wind_integrity.mjs <fleet> [draws] [wasm|-] [config|-]
// Set WIND_CONTROL=1 for the prior strict cadence. Score truth only after
// each solver step. The only modified inputs are the trial policy and seed.
import assert from "node:assert/strict";
import { readFileSync as read } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [fleet, draws = "4", wasm = "-", config = "-"] = process.argv.slice(2);
assert(fleet && Number.isSafeInteger(+draws) && +draws > 0);
const path = (file) => resolve(fleet, "sim", file);
const hash = (data) => createHash("sha256").update(data).digest("hex");
const cartridge = read(path("cartridge.json"));
const data = JSON.parse(cartridge);
const binary = wasm === "-" ? Buffer.from(data.wasm, "base64") : read(wasm);
if (wasm === "-") assert.equal(hash(binary), data.wasm_sha256);
const code = await WebAssembly.compile(binary);
const { trialConditions, trimTrial } = await import(
  pathToFileURL(path("vessel.js"))
);
const policy =
  process.env.WIND_CONTROL === "1"
    ? null
    : config === "-"
      ? data.jobs[data.initial].sea.windIntegrity
      : JSON.parse(read(config));
assert(policy !== undefined);
const backend = process.env.WIND_BACKEND ?? "Compensated";
assert(["Compensated", "Behavioral", "Firmware"].includes(backend));
const angleError = (a, b) =>
  (Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b))) * 180) / Math.PI;
const rows = [];
for (let draw = 0; draw < +draws; draw++)
  for (const [slot, { name: site }] of data.renderer.atlas.sites.entries()) {
    const job = structuredClone(data.jobs[site]);
    job.seed += 101 * slot + 7919 * draw;
    if (policy) job.sea.windIntegrity = policy;
    else delete job.sea.windIntegrity;
    if (backend === "Compensated") delete job.sea.windHead;
    else job.sea.windHead = backend;
    const settings = trialConditions(
      data,
      { site },
      { preset: "Swell", windHead: backend },
    );
    const trial = await trimTrial(code, data.batch, job, settings);
    const row = {
      site,
      seed: job.seed,
      draw,
      high: 0,
      coast: 0,
      reacquired: 0,
      enabled: 0,
      peak: 0,
      samples: [],
    };
    let waiting = false;
    for (let ms = 0; ms <= 60000; ms += 100) {
      const { frame: f, terminal } = trial.advance(ms);
      const load = f.wind_load,
        w = f.wind_solution,
        age = w ? ms - w.ms : null;
      row.peak = Math.max(row.peak, (Math.abs(f.roll) * 180) / Math.PI);
      if (f.supervisor.enabled) {
        assert(f.wind_fresh && age <= 1000);
        row.enabled++;
        if (waiting) {
          row.reacquired++;
          waiting = false;
        }
      }
      if (load) {
        assert.equal(load.capture_ms, w.ms);
        if (load.high) row.high++;
        if (load.coasting) {
          assert(
            load.tilt_clear &&
              (load.high || waiting) &&
              !f.supervisor.enabled &&
              !f.wind_fresh &&
              age > 1000 &&
              age <= policy.windExpiryMs,
          );
          assert.equal(f.command.mode, "Drift");
          assert.equal(f.geography.reason, 0);
          row.coast++;
          waiting = true;
        }
        const [u, v] = f.apparent_flu_mps;
        const truth = Math.atan2(-v, -u),
          speed = Math.hypot(u, v);
        row.samples.push([
          ms,
          age,
          load.high,
          load.coasting,
          angleError(load.rig_from_rad, truth),
          angleError(w.apparent, truth),
          Math.abs(load.rig_speed_mps - speed),
          Math.abs(w.apparent_speed - speed),
          (load.head_elevation_rad * 180) / Math.PI,
          (f.roll * 180) / Math.PI,
          w.speed,
          load.normal_mps,
          load.roll_rate_rad_s,
          load.tilt_clear,
        ]);
      }
      if (terminal || ms === 60000) {
        Object.assign(row, {
          ms,
          terminal: terminal ?? "Limit",
          age,
          east: f.p[0],
          veto: f.geography.reason,
        });
        break;
      }
    }
    rows.push(row);
  }
console.log(
  JSON.stringify(
    {
      runtime: data.meta.runtime,
      configuration: data.jobs[data.initial].sea.installed.identity,
      node: process.version,
      driver: hash(read(new URL(import.meta.url))),
      cart: hash(cartridge),
      solver: hash(binary),
      adapter: hash(read(path("vessel.js"))),
      engine: hash(read(path("engine.js"))),
      policy,
      backend,
      columns: [
        "ms",
        "windAgeMs",
        "high",
        "coasting",
        "projectedErrorDeg",
        "heldErrorDeg",
        "projectedErrorMps",
        "heldErrorMps",
        "headElevationDeg",
        "rollDeg",
        "anchorMps",
        "normalMps",
        "rollRateRadS",
        "tiltClear",
      ],
      rows,
    },
    null,
    2,
  ),
);
