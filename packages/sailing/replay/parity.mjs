// Exercise exactly the adapter and Float32 geometry used by the offline app.
import { engine } from "./engine.mjs";
import { meshField, elevation } from "./surface.mjs";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const { wasm, batch } = JSON.parse(readFileSync(0, "utf8"));
const sim = await engine(Buffer.from(wasm, "base64"));
const mesh = meshField();
function run(job) {
  const spec = { ...batch, jobs: [job] };
  const { world, heave_profile, filter_profile } = sim.start(spec);
  let error = 0,
    peak = 0;
  const frames = [],
    packets = [];
  for (let ms = 0; ; ms += 100) {
    const { frame: f, received, metrics } = sim.advance(ms);
    if (ms % 1000 === 0) {
      const paused = sim.advance(f.ns / 1e6);
      assert.deepEqual(paused.frame, f);
      assert.equal(paused.received.length, 0);
      error = Math.max(error, mesh.update(world.waves, f));
      // Check off-axis mesh vertices against the direct physical phase sum.
      for (const k of [46 * mesh.n + 32, 79 * mesh.n + 100]) {
        const [dx, dy, z] = mesh.positions.slice(3 * k, 3 * k + 3);
        const expected = elevation(world.waves, f.p[0] + dx, f.p[1] + dy, f.ns);
        error = Math.max(error, Math.abs(z - expected));
      }
    }
    peak = Math.max(peak, Math.abs(f.eta));
    frames.push([f.ns, ...f.p, f.command.mode, f.eta]);
    packets.push(
      ...received.map((p) => [p.channel, p.sequence, p.capture, p.received]),
    );
    if (metrics)
      return {
        frames,
        packets,
        error,
        peak,
        metrics,
        heave_profile,
        filter_profile,
      };
  }
}
const rows = batch.jobs.map(run);
assert.deepEqual(run(batch.jobs[0]), rows[0]);
assert.throws(() => sim.advance(0), /rewind/);
assert.throws(() => sim.start({ ...batch, jobs: [] }), /one v1/);
const bad = structuredClone(batch.jobs[0]);
bad.scenario.jonswap.gamma = 0;
assert.throws(() => run(bad), /Wave parameters/);
process.stdout.write(JSON.stringify(rows));
