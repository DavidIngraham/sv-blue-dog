// Exercise safety-critical behavior directly on the exact station cartridge.
// The UI test separately requires a real account, signed command and receipt.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { engine } from "../../../sailing/replay/engine.mjs";

export async function verifyGuidance(cartridge) {
  const data = JSON.parse(readFileSync(cartridge));
  const sim = await engine(Buffer.from(data.wasm, "base64"));
  const load = "projects/hull/cad/SC01/Checks.json";
  const ledger = readFileSync(load, "utf8").replaceAll("\r\n", "\n");
  const expected = JSON.parse(ledger);
  const hash = createHash("sha256").update(ledger).digest("hex");
  const inertia = JSON.parse(readFileSync("projects/servo/cad/Inertia.json"))
    .output.Rig960;
  assert.equal(
    data.renderer.production.normal.bodies,
    expected.checks.SC01.checked,
  );
  const job = data.jobs[data.initial];
  const fit = job.sea.installed;
  assert.equal(fit.ledgerSha256, hash);
  assert.equal(fit.massKg, expected.cases.SC01.withProvision.massKg);
  assert.deepEqual(fit.cgM, expected.cases.SC01.inertia.cgM);
  assert.equal(job.worm.wingInertiaKgM2, inertia.wing);
  assert.equal(job.helm_drive.wingInertiaKgM2, inertia.helm);
  assert(job.worm.sealNm > 0 && job.helm_drive.sealNm > 0);
  const batch = { ...data.batch, jobs: [job] };
  job.scenario.seconds = job.reach.policy.duration;
  job.scenario.end = 150;
  job.reach.region.target = [150, 0];
  const { world } = sim.start(batch);
  assert.deepEqual(world.loadedCg.slice(0, 2), fit.cgM.slice(0, 2));
  assert(
    Math.abs(world.loadedCg[2] - fit.cgM[2] - batch.config.deck + 0.125) < 1e-8,
  );
  const at = sim.advance(12740).frame;
  const target = [80, -13];
  const p = sim.objective(target);
  assert(p.permitted && p.start[0] > 4 && p.decision.return_wh > 0);
  assert.deepEqual(p.start, [at.estimate.x, at.estimate.y]);
  assert.deepEqual(p.home.at(-1), [0, 0]);
  assert.deepEqual(p.home[0], target);
  assert.equal(p.elapsed_ms, 12740);
  const accepted = sim.objective(target, true);
  assert.deepEqual(accepted.route, p.route);
  assert.equal(sim.objective([89999, 0], true).permitted, false);
  const end = Object.values(data.jobs)
    .at(-1)
    .reach.region.origin.map((coord, i) => coord - job.reach.region.origin[i]);
  const far = sim.objective(end, true);
  assert.equal(far.permitted, false);
  assert.equal(
    far.reason,
    9,
    "admission includes time already spent plus protected return",
  );
  const continuing = sim.advance(17740).frame;
  assert.deepEqual(continuing.geography.route[1], target);
  assert.equal(continuing.ns, at.ns + 5e9);
  assert(continuing.p[0] > 0 && continuing.p[1] !== at.p[1]);
  // A jibe can initially make negative easting. Check actual progress
  // toward the still-active waypoint after completing the turn.
  const sailing = sim.advance(22740).frame;
  const remaining = (f) => Math.hypot(target[0] - f.p[0], target[1] - f.p[1]);
  assert.equal(sailing.ns, at.ns + 10e9);
  assert.deepEqual(sailing.geography.route[1], target);
  assert(sailing.p[0] > at.p[0] && remaining(sailing) < remaining(at));
  const home = sim.objective([0, 0], true);
  assert(home.permitted);
  assert.deepEqual(home.home, []);
  assert.deepEqual(home.route.at(-1), [0, 0]);
  assert.equal(home.decision.return_wh, 0);
  assert.equal(sim.advance(24740).frame.operator.mode, "Route");
  console.log(
    "Installed mass and shaft inertia, protected replan, rejected command continuity and direct return passed",
  );
}
