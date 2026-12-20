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
const noLab = new Vessel();
noLab.config = "SC-01-PV2-960-BLANK";
assert.throws(() => noLab.measurement({}), /no laboratory/);
const now = 1800000000;
const path = { active: "LTE", mode: "Auto", reason: "Cat-M ready" };
const settings = conditions(data.jobs[data.initial], data);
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
const koberg = weatherCases(conditions(data.jobs["Koberg Beach"], data));
const blocked = await Vessel.create(data, binary, "sc02", 1, koberg.Installed, now);
const control = eastGoal(blocked, 90);
assertStaleRetrieval(blocked);
assert.deepEqual(blocked.preview({ id: 1, metadata: control }), {
  id: 1, ready: false, reason: "Trial stopped or protected",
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
  weatherCases(conditions(data.jobs["Eighteenmile Island"], data)).Installed,
  now,
);
const wetGoal = eastGoal(wetTarget, 90);
assert.equal(wetTarget.preview({ id: 1, metadata: wetGoal }).ready, true);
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
