// Produce authorized, synthetic positions from the actual offline sailing engine.
// Pass the isolated cartridge and an output path outside the served web tree.
import { engine } from "../../../simulation/replay/engine.mjs";
import { readFileSync, writeFileSync } from "node:fs";
import { origin, north, east } from "../common.js";
const [, , source, output] = process.argv;
const data = JSON.parse(readFileSync(source));
const runner = await engine(Buffer.from(data.wasm, "base64"));
const tracks = [];
for (const [name, vessel_id] of [
  ["Hood River Bridge", "sc01"],
  ["Eighteenmile Island", "sc02"],
  ["Lyle Sandbar", "sc03"],
]) {
  const job = data.jobs[name];
  const batch = { ...data.batch, jobs: [job] };
  for (const distance of [180, 150, 120, 100, 80, 50]) {
    job.reach.region.target = [distance, 0];
    job.scenario.end = distance;
    if (runner.preview(batch).permitted) break;
  }
  if (!runner.preview(batch).permitted)
    throw Error(name + " lacks an admissible trial.");
  const [x, y] = job.reach.region.origin;
  runner.start(batch);
  const start = tracks.length;
  for (let seconds = 0; seconds <= job.scenario.seconds; seconds += 2) {
    const { frame: f, metrics } = runner.advance(seconds * 1000);
    if (f.ns === seconds * 1e9)
      tracks.push({
        vessel_id,
        utc_s: job.reach.policy.start + seconds,
        lon_deg: origin[0] + (x + f.p[0]) / east,
        lat_deg: origin[1] + (y + f.p[1]) / north,
        speed_mps: Math.hypot(...f.ground.slice(0, 2)),
        heading_deg: (450 - (f.yaw * 180) / Math.PI) % 360,
      });
    if (metrics) break;
  }
  if (tracks.length - start < 3) throw Error("Insufficient motion: " + name);
  console.log(name, tracks.length - start, "samples");
}
tracks.sort(
  (a, b) => a.utc_s - b.utc_s || a.vessel_id.localeCompare(b.vessel_id),
);
writeFileSync(output, JSON.stringify(tracks) + "\n");
