// Deterministic application tests against an actual packaged river.wasm.
// Exercise command application below the authenticated station separately
// from the isolated browser/HTTP tests for reviews, grants and delivery.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const sim = resolve(
  process.argv[2] || "build/analysis/shore/preview/fleet",
  "sim",
);
const data = JSON.parse(await readFile(resolve(sim, "cartridge.json")));
const binary = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { Vessel, conditions, weatherCases } = await import(
  pathToFileURL(resolve(sim, "vessel.js"))
);
const { commandDetail } = await import(pathToFileURL(resolve(sim, "../common.js")));
assert.match(commandDetail("BD02 veto 9", "loiter"), /passage, dwell and return/);
assert.match(commandDetail("BD02 14"), /Stale inputs/);
assert.equal(commandDetail("BD02 veto 82"), "BD02 veto 82");
const noLab = new Vessel();
noLab.config = "SC-01-PV2-960-BLANK";
assert.throws(() => noLab.measurement({}), /no laboratory/);
const now = 1800000000;
const path = { active: "LTE", mode: "Auto", reason: "Cat-M ready" };
const settings = conditions(data.jobs[data.initial], data);
settings.timed = true;
const v = await Vessel.create(data, binary, "sc01", 0, settings, now);
const companion = await Vessel.create(data, binary, "sc07", 6, settings, now);
const prior = companion.status(path, null);
assert.notEqual(prior.payload.lat_deg, v.status(path, null).payload.lat_deg);
assert.equal(prior.payload.pose.l, null);
assert.equal(v.status(path, false).payload.pose.l, false);
assert.equal(v.status(path, true).payload.pose.l, true);
// Bind the controller capture to the exact private wire frame, including
// sign conventions used by the 3D pose instrument. No truth fields enter it.
const sample = v.status(path, true).payload;
assert.equal(v.describe().solar_model_w, v.frame.integrated.solar_w);
assert(!Object.hasOwn(sample, "solar_w"), "Panel shading output leaked to Operations");
const b = v.frame.estimate;
assert(b.nav_valid && b.heave_valid);
const round = (n) => Number(n.toFixed(2));
assert.equal(
  sample.heading_deg,
  round((450 - (b.yaw * 180) / Math.PI) % 360) % 360,
);
assert.equal(sample.heel_deg, round((b.roll * 180) / Math.PI));
assert.deepEqual(sample.pose, {
  v: 1,
  ms: Math.round(v.frame.ns / 1e6),
  nav: b.nav_at_ms,
  hms: b.heave_at_ms,
  h: Math.round(b.heave * 1000),
  p: Math.round(-b.pitch * 1000),
  w: Math.round(b.sail * 1000),
  r: Math.round(-b.rudder * 1000),
  l: true,
});
const compact = v.status({ ...path, active: "LoRa" }, null);
assert.ok(Buffer.byteLength(JSON.stringify(compact)) <= 990);
assert.ok(compact.payload.pose?.ms > 0);
assert.equal(compact.payload.trial_ended, false);
assert.equal(compact.payload.chart_sha256, sample.chart_sha256);
assert.equal(compact.payload.datum, "WGS84");
v.advance(1000, now + 1);
const [lat_deg, lon_deg] = v.point([25, 0]);
const args = { lat_deg, lon_deg, radius_m: 20, dwell_s: 5 };
const command = {
  command: "loiter",
  args,
  authority_epoch: 1,
  seq: 1,
  task_id: 1,
};
const tryLoiter = (patch) =>
  v.preview({ id: 1, metadata: { ...command, args: { ...args, ...patch } } });
assert.equal(tryLoiter({ dwell_s: 3600 }).ready, false);
assert.equal(tryLoiter({ radius_m: 19 }).ready, false);
assert.equal(tryLoiter({ lon_deg: -121.2 }).ready, false);
assert.equal(tryLoiter({}).ready, true);
const admission = {
  trialMs: v.ms,
  navAgeMs: v.ms - v.frame.estimate.nav_at_ms,
  heaveAgeMs: v.ms - v.frame.estimate.heave_at_ms,
  estimatedRangeM: Math.hypot(v.frame.estimate.x - 25, v.frame.estimate.y),
};
assert.equal(v.phase, undefined);
const edge = {
  boot_epoch: 1,
  last_command: command,
  command_expires_utc: now + 25,
};
v.apply(edge, now + 1);
assert.equal(v.phase, "accepted");
v.advance(1000, now + 2);
assert.equal(v.phase, "loiter");
assert.equal(v.measurement().payload.task_id, 1);
const seenLoiter = v.ms;
const remaining = v.dwell;
v.apply(edge, now + 2);
v.advance(1000, now + 3);
assert.ok(v.dwell < remaining, "repeated status must not restart the goal");
for (let i = 0; i < 13 && v.phase !== "return"; i++)
  v.advance(1000, now + 4 + i);
assert.equal(v.phase, "return");
assert.equal(v.dwell, 0);
assert.equal(v.measurement().payload.task_id, undefined);
console.log("Guarded 25 m east goal, 20 m radius and 5 s dwell", {
  admission,
  seenLoiterMs: seenLoiter,
  seenReturnMs: v.ms,
});
assert.equal(companion.ms, 7000);
assert.equal(companion.phase, undefined);
assert.equal(companion.status(path, null).utc_s, prior.utc_s);
const before = companion.frame.p;
const stop = { ...command, command: "mode", args: { mode: "hold" } };
companion.apply({ ...edge, last_command: stop }, now);
companion.advance(1000, now + 1);
assert.equal(companion.phase, "hold");
assert.notDeepEqual(companion.frame.p, before, "a hold cannot freeze drift");
assert.equal(companion.status(path, null).payload.task_id, 1);
companion.apply({ ...edge, boot_epoch: 2 }, now + 2);
assert(companion.hold, "Old control cannot resume across controller boot");
assert.equal(companion.status(path, null).payload.task_id, undefined);
// Stop in the middle of an accepted dwell, without advancing time or
// defining a fresh sensor observation. Retries cannot resume the old task.
const interrupted = await Vessel.create(
  data, binary, "sc01", 0, weatherCases(settings)["Dry calm"], now,
);
interrupted.advance(1000, now+1);
interrupted.apply(edge, now+1);
// The 25 m mark can still be in transit at 9 s in Dry calm. Wait for
// actual credited dwell under the controller's uncertainty allowance.
function waitForDwell(at) {
  const start = interrupted.ms;
  for (let i = 1; i <= 300 && !interrupted.terminal; i++) {
    const utc = at + Math.floor(i / 5);
    interrupted.advance(200, utc);
    if (interrupted.phase === "loiter" && interrupted.dwell > 0 &&
        interrupted.dwell < args.dwell_s * 1000) {
      const b = interrupted.frame.estimate;
      assert(Math.hypot(b.x - 25, b.y) <= args.radius_m);
      console.log("Confirmed in-disk dwell", interrupted.task, interrupted.ms, interrupted.dwell);
      return utc;
    }
    if (["interrupted", "rejected", "return"].includes(interrupted.phase)) break;
  }
  assert.fail(`No active dwell after ${interrupted.ms - start} ms · ${interrupted.phase}`);
}
const captured = waitForDwell(now+1);
const stopping = {...edge,command_expires_utc:captured+26,last_command:{...stop,task_id:2,seq:2}};
interrupted.apply(stopping, captured+1);
const checkedStop = () => {
  const p = interrupted.status(path,null).payload;
  assert.equal(p.task_id, 2);
  assert.equal(p.goal_state, "hold");
  assert.equal(p.control, "Hold");
  assert.equal(p.return_wh, undefined);
  for (const k of ["goal", "leg_start", "leg_target", "dwell_left_s"])
    assert(p[k] == null, "Cancelled guidance · " + k);
  assert.equal(interrupted.measurement().payload.task_id, undefined);
};
assert.equal(interrupted.status(path,null).utc_s, captured);
checkedStop();
interrupted.apply(edge, captured+1);
interrupted.advance(1000, captured+2);
checkedStop();
const next = {...command,task_id:3,seq:3};
assert.equal(interrupted.preview({id:3,metadata:next}).ready,true);
checkedStop();
interrupted.apply({...edge,last_command:next,command_expires_utc:captured+27},captured+2);
const reacquired = waitForDwell(captured+2);
assert.equal(interrupted.measurement().payload.task_id, 3);
interrupted.apply({...edge,aborted:true,command_expires_utc:reacquired+26,last_command:{
  ...command,task_id:4,seq:4,command:"abort",args:{},
}},reacquired+1);
interrupted.apply({...edge,last_command:next},reacquired+1);
assert(interrupted.hold && interrupted.edge.aborted);
assert.equal(interrupted.status(path,null).payload.goal_state,"interrupted");

// The seven-second sensing interval must not apply a startup leg on
// reload. The new controller can accept a newly reviewed passage.
const restored = await Vessel.create(
  data, binary, "sc01", 0, weatherCases(settings)["Dry calm"], now, true,
);
assert.equal(restored.frame.supervisor.enabled, false);
assert.equal(restored.frame.operator.mode, "Hold");
restored.apply({ boot_epoch: 2, last_command:null }, now, true);
restored.advance(1000, now+1);
assert.equal(restored.status(path, null).payload.mode, "Hold");
assert.equal(restored.leg, undefined);
const resumed = {...command, authority_epoch:2, task_id:5, seq:1};
assert.equal(restored.preview({id:5,metadata:resumed}).ready, true);
restored.apply({...edge, boot_epoch:2, last_command:resumed}, now+1);
restored.advance(1000, now+2);
assert.equal(restored.hold, false);
assert.equal(restored.frame.supervisor.enabled, true);
assert.equal(restored.status(path, null).payload.task_id, 5);
assert.equal(interrupted.status(path,null).payload.emergency,true);
function eastGoal(boat, metres) {
  const [lat_deg, lon_deg] = boat.point([metres, 0]);
  return { ...command, args: { ...args, lat_deg, lon_deg } };
}
function assertStaleRetrieval(boat) {
  assert.equal(boat.frame.command.mode, "Retrieve");
  assert.equal(boat.frame.command.fault, "Stale");
  assert.equal(boat.frame.geography.reason, 14);
  assert.equal(boat.status(path, null).payload.recovery, true);
  assert.equal(boat.measurement().payload.task_id, undefined);
}
// SC-026, no admitted drift leg. At Koberg the installed sea already
// requires retrieval before the first command can be offered.
const koberg = weatherCases({ ...conditions(data.jobs["Koberg Beach"], data), timed: true });
const blocked = await Vessel.create(data, binary, "sc02", 1, koberg.Installed, now);
const control = eastGoal(blocked, 90);
assertStaleRetrieval(blocked);
assert.deepEqual(blocked.preview({ id: 1, challenge: "a", metadata: control }), {
  id: 1, challenge: "a", ready: false, reason: "BD02 veto 14",
});
assert.equal(blocked.phase, undefined);
assert.equal(blocked.status(path, null).payload.task_id, undefined);
// Same command relative to Eighteenmile Island. A fresh admission becomes
// interrupted on the first update and cannot accrue any loiter dwell.
const wetTarget = await Vessel.create(
  data,
  binary,
  "sc03",
  2,
  weatherCases({ ...conditions(data.jobs["Eighteenmile Island"], data), timed: true }).Installed,
  now,
);
const wetGoal = eastGoal(wetTarget, 90);
const wetPreview = wetTarget.preview({ id: 1, challenge: "b", metadata: wetGoal });
assert.equal(wetPreview.ready, true);
assert.equal(wetPreview.challenge, "b");
wetTarget.apply({ ...edge, last_command: wetGoal }, now);
assert.equal(wetTarget.phase, "accepted");
wetTarget.advance(100, now + 1);
assert.equal(wetTarget.phase, "interrupted");
assertStaleRetrieval(wetTarget);
wetTarget.advance(1700, now + 2);
assert.equal(wetTarget.phase, "interrupted");
assert.equal(wetTarget.dwell, 5000);
const target = await Vessel.create(data, binary, "sc02", 1, koberg["Dry calm"], now);
assert.equal(target.preview({ id: 1, metadata: control }).ready, true);
target.apply({ ...edge, last_command: control }, now);
target.advance(100, now + 1);
assert.equal(target.phase, "transit");
assert.equal(target.measurement().payload.task_id, 1);
target.advance(400, now + 1);
assert.equal(target.phase, "transit");
assert.equal(target.measurement().payload.task_id, 1);
assert.equal(target.dwell, 5000);
target.advance(1300, now + 2);
assert.equal(target.phase, "transit");
const stale = {
  ...edge,
  last_command: {
    ...command,
    command: "heading",
    args: { heading_deg: 90 },
    task_id: 2,
  },
};
target.apply(stale, now + 25);
assert.equal(target.phase, "expired");
assert.equal(target.hold, true);
// Start well outside a second disk. Inspect the estimate, not the truth,
// and follow the vessel through the committed protected return or fault.
const routeBoat = await Vessel.create(data, binary, "sc01", 0, weatherCases(settings)["Dry calm"], now);
routeBoat.advance(1000, now + 1);
const center = 40;
const goal = eastGoal(routeBoat, center);
const shortExercise = { ...weatherCases(settings)["Dry calm"], duration: 30 };
const free = await Vessel.create(data, binary, "sc01", 0, { ...shortExercise, timed: false }, now);
const timed = await Vessel.create(data, binary, "sc01", 0, shortExercise, now);
const freeGoal = eastGoal(free, center);
const timedGoal = eastGoal(timed, center);
assert.equal(free.preview({ id: 1, metadata: freeGoal }).ready, true);
assert.throws(() => timed.screen(timedGoal), /BD02 veto 9/);
free.apply({ ...edge, last_command: freeGoal }, now);
for (let i = 1; i <= 28; i++) {
  free.advance(1000, now + i);
  assert(!free.terminal);
}
assert(free.ms > shortExercise.duration * 1000);
assert(["transit", "loiter", "reacquire"].includes(free.phase));
const range = () =>
  Math.hypot(routeBoat.frame.estimate.x - center, routeBoat.frame.estimate.y);
const history = [];
function record() {
  if (history.at(-1)?.phase === routeBoat.phase) return;
  const state = {
    phase: routeBoat.phase,
    atMs: routeBoat.ms,
    estimatedRangeM: Number(range().toFixed(2)),
    remainingMs: routeBoat.dwell,
  };
  history.push(state);
  if (history.length < 20)
    console.log("Loiter transition", JSON.stringify(state));
}
assert(range() > args.radius_m + 5);
routeBoat.apply({ ...edge, last_command: goal }, now + 1);
record();
while (routeBoat.ms < 130000 && !routeBoat.terminal) {
  const step =
    routeBoat.phase === "return" || routeBoat.phase === "interrupted"
      ? 2000
      : 200;
  routeBoat.advance(
    step,
    now + Math.floor((routeBoat.ms + step - 7000) / 1000),
  );
  record();
}
console.log(
  "End of route check",
  routeBoat.ms,
  routeBoat.phase,
  routeBoat.terminal,
);
const transit = history.find((e) => e.phase === "transit");
const dwell = history.find((e) => e.phase === "loiter");
const home = history.find((e) => e.phase === "return");
assert.ok(transit && dwell && home);
assert(transit.estimatedRangeM > dwell.estimatedRangeM + 5);
assert(dwell.estimatedRangeM <= args.radius_m);
assert(home.atMs >= dwell.atMs + 5000);
assert.equal(routeBoat.phase,"complete");
assert.equal(routeBoat.frame.command.mode,"Finish");
assert.equal(routeBoat.terminal,"finish");
const arrival = routeBoat.status(path, null).payload;
assert.equal(arrival.trial_ended, true);
assert.equal(arrival.mode, "Finish");
assert.equal(arrival.goal_state, "complete");
assert(!Object.hasOwn(arrival, "terminal"), "Simulator score leaked to Operations");
assert.equal(routeBoat.dwell,0);
// Same goal, same seeded solver. Rain, waves and swell follow Light.
const rain=await Vessel.create(data,binary,"sc01",0,weatherCases(settings).Light,now);
rain.advance(1000,now+1);
assert.equal(rain.preview({id:1,metadata:goal}).ready,true);
rain.apply({...edge,last_command:goal},now+1);
rain.advance(100,now+1);
assert.equal(rain.phase,"transit");
rain.advance(2900, now + 4);
assert.equal(rain.phase, "transit");
rain.advance(100, now + 4);
assert.equal(rain.phase, "interrupted");
assertStaleRetrieval(rain);
console.log(
  "Actual solver checks passed for LoRa, lights, independent clocks, guarded loiter, transit, return, receipt retries, expiry and drifting hold.",
);
