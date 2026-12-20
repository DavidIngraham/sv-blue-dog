// Generate a recording from fresh, synthetic SC-01 trials in the exact
// packaged fleet software. This process has no service, device or DB input.
// Only the public Rust projection is written. Fail if that contract widens.
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(process.argv[2]);
const load = (name) => readFile(resolve(root, name));
const { Vessel, conditions, weatherCases, defaultWeather } = await import(
  pathToFileURL(resolve(root, "sim/vessel.js"))
);
const data = JSON.parse(await load("sim/cartridge.json"));
const binary = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { instance } = await WebAssembly.instantiate(await load("blue_station.wasm"));
const station = instance.exports;
const start = data.meta.valid_from;
assert(Number.isSafeInteger(start));
let now = start;
function call(request) {
  const bytes = Buffer.from(JSON.stringify({ request, now }));
  const addr = station.alloc(bytes.length);
  new Uint8Array(station.memory.buffer, addr, bytes.length).set(bytes);
  const n = station.call();
  const response = JSON.parse(
    Buffer.from(station.memory.buffer, station.result(), n).toString(),
  );
  assert(response.ok, response.error);
  return response.value;
}

const samples = [
  ["sc01", "Hood River Bridge"],
  ["sc02", "Mosier"],
  ["sc03", "Lyle Sandbar"],
];
const profile=process.argv[5] || defaultWeather;
call({
  op: "init",
  vessels: samples.map(([id]) => ({ id, label: id.toUpperCase() })),
  session: "river-watch",
});
assert.deepEqual(call({op:"public"}), {demo:true,now,tracks:[],science:[]});
const boats = [];
for (const [id, site] of samples) {
  assert(data.jobs[site], "Missing start " + site);
  const cases=weatherCases(conditions(data.jobs[site], data));
  assert(Object.hasOwn(cases,profile),"Unknown weather case");
  const setting=cases[profile];
  const boat = await Vessel.create(data, binary, id, boats.length, setting, now);
  // Deterministic source epochs are private, distinct and limited to this run.
  boat.epoch = 1 + boats.length;
  boats.push(boat);
}
const duration = 120;
const audit = boats.map(v=>({
  id:v.id,site:v.job.scenario.name,seed:v.job.seed,conditions:conditions(v.job),
  rain:v.job.sea.rain,guard:v.job.reach.policy,frames:[],estimates:0,
}));
for (let seconds = 0; seconds <= duration; seconds += 2) {
  now = start + seconds;
  for (const v of boats) {
    if (v.terminal) continue;
    if (seconds) v.advance(2000, now);
    const state = v.status({ active: "LTE", mode: "Auto", generation: 1 }, null);
    const report = audit[v.slot];
    const events = [state];
    const age = now - state.payload.wind_utc;
    if (state.payload.position_valid && age >= 0 && age <= 1 && seconds % 6 === 0) {
      events.push(v.measurement());
      report.estimates++;
    }
    const f = v.frame;
    report.frames.push({
      elapsed_s:seconds, solver_ms:v.ms, wind_age_s:Number.isFinite(age)?age:null,
      terminal:v.terminal??null, reason:f.geography.reason, fault:f.command.fault,
      navigation:state.payload.position_valid, heel_deg:state.payload.heel_deg,
      wind_from_deg:state.payload.wind_from_deg, mode:state.payload.mode,
      hit:f.sampling.hit,grounded:f.sampling.grounded,
      x:f.estimate.x, y:f.estimate.y,
    });
    call({ op:"step", vessel_id:v.id, link:"LTE", events });
  }
}
// Optional local evidence only. The public export below includes no private
// frame, reason, service or operator data, even when the check fails.
if (process.argv[4]) {
  await writeFile(process.argv[4],JSON.stringify({
    assembly:data.index,solver:data.wasm_sha256,chart:data.meta.sha256,
    start,duration,source:"sim/vessel.js",edition:"Watch",profile,boats:audit,
  },null,2)+"\n");
}
for (const v of audit) console.log(v.id, v.site, {
  frames:v.frames.length, estimates:v.estimates, end:v.frames.at(-1).solver_ms,
  retrieval:v.frames.find(f=>f.mode==="Retrieve")?.solver_ms??null,
  grounded:v.frames.some(f=>f.grounded),hit:v.frames.some(f=>f.hit),
});
if(process.argv[6]==="diagnostic") {
  // Never create a public payload after bypassing the publication checks.
  assert.equal(process.argv[3],"-");
  process.exit(0);
}

const vesselIDs = boats.map(v => v.id);
for (const vessel_id of vesselIDs) {
  const {events} = call({op:"events",kind:"science",vessel_id});
  assert(events.length > 1,"Insufficient qualified simulated wind readings on "+vessel_id);
  for (const event of events) {
    assert(event.payload.sample_valid && event.payload.sensor_id === "W1G");
    // Exercise the demo-only approval path. There is no field calibration.
    const response = call({op:"credit",id:event.id,credited:true});
    assert(response.credited && response.published);
  }
}
const recording = call({op:"public"});
for (const group of [recording.tracks, recording.science])
  group.sort((a,b)=>a.utc_s-b.utc_s || a.id-b.id);
function fields(value, names) {
  assert.deepEqual(Object.keys(value).sort(), names.split(" ").sort());
}
fields(recording, "now demo tracks science");
assert(recording.demo && recording.now === now);
for (const id of vesselIDs) {
  const points = recording.tracks.filter(row=>row.vessel_id === id);
  assert(points.length > 8 && points.at(-1).utc_s > points[0].utc_s);
  assert(points.some(point => point.lon_deg !== points[0].lon_deg));
}
for (const row of [...recording.tracks, ...recording.science]) {
  assert(vesselIDs.includes(row.vessel_id));
  assert(Number.isInteger(row.id) && row.utc_s >= start && row.utc_s <= now);
  const fix = row.payload ?? row;
  assert(Number.isFinite(fix.lat_deg) && Number.isFinite(fix.lon_deg));
}
for (const track of recording.tracks)
  fields(track, "id vessel_id utc_s lat_deg lon_deg heading_deg speed_mps");
for (const event of recording.science) {
  fields(event, "id vessel_id utc_s kind schema payload");
  assert(event.kind === "science" && event.schema === "blue.science.v1");
  const p = event.payload;
  fields(p, "datum lat_deg lon_deg sample_valid product_id measurements");
  assert(p.sample_valid && p.datum === "WGS84" && p.product_id === "wind_speed");
  assert.equal(p.measurements.length,1);
  const m=p.measurements[0];
  fields(m, "name value unit uncertainty");
  assert(m.name === "wind_speed" && m.unit === "m/s" && Number.isFinite(m.value));
}
// Exercise withdrawal in the disposable instance before keeping the
// immutable synthetic recording. No authorization change leaves this process.
const id = recording.science[0].id;
call({op:"credit",id,credited:false});
assert(!call({op:"public"}).science.some(e=>e.id===id));
const first = recording.tracks[0].id;
call({op:"track",id:first,published:false});
assert(!call({op:"public"}).tracks.some(e=>e.id===first));
await writeFile(process.argv[3], JSON.stringify(recording) + "\n");
console.log("River Watch", {
  boats:boats.length, fixes:recording.tracks.length,
  estimates:recording.science.length, duration,
});
