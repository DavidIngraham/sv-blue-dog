// Modelled radio windows with actual packaged solver status and station WASM.
// Each tick is one duplex poll. Pause, an urgent indication and a lost link
// must not create new observations with invented acquisition timestamps.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(process.argv[2] || "build/analysis/shore/preview/fleet");
const load = (path) => readFile(resolve(root, path));
const { Vessel, conditions, weatherCases } = await import(
  pathToFileURL(resolve(root, "sim/vessel.js"))
);
const trial = JSON.parse(await load("sim/cartridge.json"));
const app = await WebAssembly.compile(await load("blue_station.wasm"));
const binary = await WebAssembly.compile(Buffer.from(trial.wasm, "base64"));
const init = 1800000000;
const vessel_id = "sc01";
for (const weather of ["Light", "Dry calm"]) {
const station = (await WebAssembly.instantiate(app)).exports;
let now = init;
function call(request) {
  const data = Buffer.from(JSON.stringify({ request, now }));
  const p = station.alloc(data.length);
  new Uint8Array(station.memory.buffer, p, data.length).set(data);
  const size = station.call();
  const r = JSON.parse(
    Buffer.from(station.memory.buffer, station.result(), size).toString(),
  );
  assert(r.ok, r.error);
  return r.value;
}
call({
  op: "init",
  vessels: [{ id: vessel_id, label: "SC-01" }],
  session: "isolated-radio-rehearsal",
});
const v = await Vessel.create(
  trial,
  binary,
  vessel_id,
  0,
  weatherCases(conditions(trial.jobs[trial.initial], trial))[weather],
  now,
);
const history = (kind) => call({ op: "events", kind, vessel_id }).events;
const science = {
  name: "temperature",
  value: 12,
  unit: "Cel",
  uncertainty: 0.1,
};
let gap = 0,
  contactGap = 0,
  backlog = 0,
  first,
  retries = 0,
  event;
const tx = [];
for (let tick = 0; tick < 61; tick++) {
  const elapsed = tick * 1500;
  now = init + Math.floor(elapsed / 1000);
  if (tick) v.advance(1500, now);
  const link = tick < 6 ? "Offline" : "LoRa";
  const mode = { active: link, mode: "Auto", generation: tick < 6 ? 1 : 2 };
  const report = v.status(mode, null, elapsed, now);
  if (report) tx.push(report);
  assert.equal(v.status(mode, null, elapsed, now), null);
  const events = report ? [report] : [];
  if (tick === 2) {
    event = v.measurement(science);
    events.push(event);
  }
  if (tick === 3) events.push(event);
  const r = call({ op: "step", vessel_id, link, shared_gateway:link==="LoRa", events });
  assert(r.radio.sent_bytes <= r.radio.budget_bytes);
  retries += r.duplicates;
  backlog = Math.max(backlog, r.status.queued);
  const delivered = history("science");
  if (link === "Offline") {
    assert.equal(delivered.length, 0);
    assert.equal(history("status").length, 0);
  } else {
    if (delivered.length) first ??= now;
    const newest = Math.max(...history("status").map((e) => e.utc_s));
    gap = Math.max(gap, now - newest);
    const contact = Math.max(...history("status").map((e)=>e.payload.heartbeat_utc??e.utc_s));
    contactGap = Math.max(contactGap,now-contact);
  }
}
const rows = history("science");
assert.equal(rows.length, 1);
assert.equal(rows[0].seq, event.seq);
assert.equal(rows[0].utc_s, event.utc_s);
assert.equal(retries, 1);
assert(contactGap <= 30,"Link and alarm reporting stalled");
if (weather==="Light") {
  assert.equal(v.terminal,"await_team");
  assert(gap>30,"Stopped solver incorrectly refreshed a sensor timestamp");
  const held = history("status").filter(e=>e.payload.heartbeat_utc);
  assert(held.length>=2);
  const visible=new Set(call({op:"public"}).tracks.map(e=>e.id));
  assert(visible.size>0);
  for (const e of held) {
    assert(!visible.has(e.id),"Contact must not be published as another fix");
    assert.equal(e.utc_s,v.captured);
    assert.equal(e.payload.recovery,true);
    assert(e.payload.faults.includes("BD02 14"));
    assert(e.payload.trial_ended);
    assert.equal(e.payload.position_valid,tx.at(-1).payload.position_valid);
    assert(e.payload.heartbeat_utc>e.utc_s);
  }
} else {
  assert(!v.terminal);
  assert(gap <= 30, "Routine status stalled");
}
console.log(
  "Acquired",
  event.utc_s,
  "first delivered",
  first,
  "elapsed seconds",
  first - event.utc_s,
);
assert(first - event.utc_s <= 30, "Mixed-channel regression");
assert(history("status").length > 6);
const path = { active: "LoRa", mode: "Auto", generation: 2 };
// One final frame may be waiting for its next eligible acquisition window.
const frozen = v.status(path, null, 99001);
if (frozen) assert.equal(frozen.utc_s, v.captured);
assert.equal(v.status(path, null, 109001), null);
v.edge.helm_fault = true;
const urgent = v.status(path, null, 109002);
assert(urgent.payload.recovery && urgent.payload.faults.includes("Helm"));
assert.equal(urgent.utc_s, v.captured);
console.log({
  weather,
  windows: "9 s offline, then LoRa",
  maxAgeS: gap,
  maxContactGapS: contactGap,
  maxPending: backlog,
  scienceDelayS: first - event.utc_s,
  uniqueStatus: tx.length + (frozen ? 1 : 0),
});
}
