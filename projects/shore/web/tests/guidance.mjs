// Exercise safety-critical behavior directly on the exact station cartridge.
// The UI test separately requires a real account, signed command and receipt.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { engine } from "../../../simulation/replay/engine.mjs";

export async function verifyGuidance(cartridge) {
  const data = JSON.parse(readFileSync(cartridge));
  const sim = await engine(Buffer.from(data.wasm, "base64"));
  const load = "projects/vessel/assembly/candidates/reference/cad/Checks.json";
  const ledger = readFileSync(load, "utf8").replaceAll("\r\n", "\n");
  const expected = JSON.parse(ledger);
  const hash = createHash("sha256").update(ledger).digest("hex");
  const inertia = JSON.parse(readFileSync("projects/vessel/actuation/servo/cad/Inertia.json"))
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
  const far = sim.objective(end, true, 900_000);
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
  const home = sim.objective([0, 0], true, null, true);
  assert(home.permitted);
  assert.deepEqual(home.home, []);
  assert.deepEqual(home.route.at(-1), [0, 0]);
  assert.equal(home.decision.return_wh, 0);
  assert.equal(sim.advance(24740).frame.operator.mode, "Route");

  // This seed loses a required observation around 24.9 s. Holding must
  // leave the independent retrieval latch in force when that happens.
  sim.advance(24740, true);
  const loss = sim.advance(25740).frame;
  assert.equal(loss.command.mode, "Retrieve");
  assert.equal(loss.command.fault, "Stale");
  assert.equal(loss.geography.reason, 14);
  assert.throws(() => sim.objective(target, true), /unavailable/);

  // Cancel after a signed replacement would have been scheduled but before
  // the next control grant. A repeated poll with inhibit=false is no order.
  sim.start(batch);
  sim.advance(12740);
  const heading = { mode: "Heading", yaw: 0 };
  const pending = sim.steer(heading);
  assert(pending.at_ms > 12740);
  const stopped = sim.advance(12740, true);
  const checkHeld = ({ frame, leg, goal }) => {
    assert.equal(frame.operator.mode, "Hold");
    assert.equal(frame.supervisor.enabled, false);
    assert.equal(frame.command.mode, "Drift");
    assert.equal(frame.geography.regional.next, 0);
    assert.equal(leg, null);
    assert.equal(goal, null);
  };
  checkHeld(stopped);
  assert.throws(() => sim.steer({ mode: "Route" }), /guarded objective/);
  assert.throws(() => sim.steer({ mode: "Hold" }));
  assert.equal(sim.objective([89999, 0], true).permitted, false);
  const drift = sim.advance(13740);
  checkHeld(drift);
  assert.notDeepEqual(drift.frame.p, stopped.frame.p);
  assert(drift.frame.geography.projection, "chart watch must continue in drift");
  assert.equal(drift.eligible, stopped.eligible, "no sample credit in hold");
  assert(sim.steer(heading, false).at_ms > 13740);
  checkHeld(sim.advance(13840));
  const takeover = sim.steer(heading, true);
  assert.equal(sim.advance(13840).frame.supervisor.enabled, false);
  const manual = sim.advance(takeover.at_ms);
  assert.equal(manual.frame.operator.mode, "Heading");
  assert.equal(manual.leg, null);
  checkHeld(sim.advance(takeover.at_ms, true));
  const next = sim.objective(target, true);
  assert.equal(next.permitted, true);
  const resumed = sim.advance(next.change.at_ms);
  assert.equal(resumed.frame.operator.mode, "Route");
  assert.deepEqual(resumed.leg[1], target);
  assert.equal(resumed.frame.supervisor.enabled, true);
  console.log(
    "Installed geometry, protected replan, direct return, priority hold, drift watch and reviewed takeover passed",
  );
}
