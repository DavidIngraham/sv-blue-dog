// Exercise the experimental power boundary with the real supervisor and WASM.
// Run with the Fleet directory and compact study output directory as arguments.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const [fleet, study, requested] = process.argv.slice(2);
const progress = ["progress", "assist"].includes(requested);
const variant = progress ? "steerage" : requested;
const read = (file) => readFileSync(resolve(study, file));
const path = (file) => resolve(fleet, "sim", file);
const { engine } = await import(pathToFileURL(path("engine.js")));
const cartridge = readFileSync(path("cartridge.json"));
const d = JSON.parse(cartridge);
const grid = JSON.parse(read("grid.json"));
assert.equal(createHash("sha256").update(cartridge).digest("hex"), grid.cartridge);
const turnOnly = process.argv.includes("--turn-only");
const bin = await WebAssembly.compile(read(turnOnly?"gated.wasm":"candidate.wasm"));
const { name, weather } = d.renderer.atlas.sites[0];
const job = structuredClone(d.jobs[name]);
Object.assign(job.scenario, weather.Swell, { end: 80, wake_passage: false });
job.reach.policy.flow = job.scenario.current.slice(0, 2);
job.reach.region.target = [80, 0];
job.sea.stability = {
  profile: d.stability,
  source: "Diverse",
  staged: true,
  predictive: true,
  balance: true,
  power: grid.power,
};
if (["reach","continuous","yaw","steerage"].includes(variant)) {
  const {reach} = JSON.parse(read("rigs.json"));
  job.sea.stability.reach = {leadS:reach.leadS, offsetDeg:reach.reachDeg};
}
if (["continuous","yaw","steerage"].includes(variant)) {
  const {feather} = JSON.parse(read("fixed.json"));
  job.sea.stability.feather = {steerageMps:feather.steerageMps,pressureSpeedMps:feather.pressureSpeedMps};
}
if (["yaw","steerage"].includes(variant)) {
  job.sea.stability.yaw=JSON.parse(read("fixed.json")).yaw;
}
if(variant==="steerage"){
  job.sea.stability.antenna=true;
  job.sea.stability.reach.offsetDeg=0;
  job.sea.stability.minimum_mps=JSON.parse(read("fixed.json")).minimumMps;
}
if (progress) {
  const {normalS, limitS, windowS, gainRad} = JSON.parse(read("fixed.json")).progress;
  job.sea.stability.progress = {normalS, limitS, windowS, gainRad};
}
if (requested === "assist") {
  const {assist,bladeSlope}=JSON.parse(read("fixed.json"));
  if(bladeSlope!=null) assist.moments={bladeSlope,apply:true,audit:false};
  if(turnOnly)assist.moments.turnOnly=true;
  job.sea.stability.assist = assist;
}
const input = (j) => ({ ...d.batch, jobs: [j] });
for (const mutate of [
  ...(requested === "assist" ? [
    (s) => delete s.stability.progress,
    (s) => (s.stability.assist.steeringGain = 0),
    (s) => (s.stability.assist.headingRad = 0),
    (s) => (s.stability.assist.assistWeight = 0),
    (s) => (s.stability.assist.assistWeight = 99),
    (s) => (s.stability.assist.flowLeadS = 0),
    (s) => (s.stability.assist.flowLeadS = s.stability.reach.leadS + 0.1),
    (s) => (s.stability.balance = false),
  ] : []),
  ...(job.sea.stability.assist?.moments ? [
    (s) => delete s.stability.assist.flowLeadS,
    (s) => (s.stability.assist.moments.bladeSlope = 0),
    (s) => (s.stability.assist.moments.apply = false),
    ...(turnOnly?[(s)=>Object.assign(s.stability.assist.moments,{apply:false,audit:true})]:[]),
  ] : []),
  ...(progress ? [
    (s) => (s.stability.progress.limitS = 37),
    (s) => (s.stability.progress.normalS = 17),
    (s) => (s.stability.progress.windowS = 0),
    (s) => (s.stability.progress.gainRad = 0),
    (s) => (s.stability.antenna = false),
    (s) => delete s.stability.minimum_mps,
    (s) => (s.stability.staged = false),
  ] : []),
  (s) => (s.installed.identity = "COMPACT-STUDY"),
  (s) => (s.studyCells = grid.candidates[0].cells),
  (s) => (s.stability.power.meanW = 0),
  (s) => (s.stability.reach = {leadS:0.45, offsetDeg:45}),
  (s) => (s.stability.feather = {steerageMps:0,pressureSpeedMps:7}),
  (s) => (s.stability.feather = {steerageMps:0.6,pressureSpeedMps:0}),
  (s) => {delete s.stability.reach;s.stability.feather = {steerageMps:0.6,pressureSpeedMps:7};},
  (s) => (s.stability.yaw = {workLimitJ:0,turnRateRadS:0.5}),
  (s) => {delete s.stability.feather;s.stability.yaw={workLimitJ:0.035,turnRateRadS:0.5};},
  (s) => (s.stability.minimum_mps = 0),
  (s) => {delete s.stability.yaw;s.stability.antenna=true;},
  (s) => (s.stability.instant = true),
  (s) => (s.stability.fully_wet = true),
]) {
  const j = structuredClone(job);
  mutate(j.sea);
  const sim = await engine(bin);
  assert.throws(() => sim.start(input(j)), /Compact study|Invalid stability/);
}

// Use the same solver across restarts. A reservation swallowing the pack
// must preclude the first grant. Reset must clear that latch, then a
// common wind outage must withdraw both drives despite spare energy.
const sim = await engine(bin);
const blocked = structuredClone(job);
blocked.sea.stability.power.recoveryWh = d.batch.config.initial;
sim.start(input(blocked));
for (let t = 0; t <= 1500; t += 100) {
  const f = sim.advance(t).frame;
  assert(!f.supervisor.enabled);
  if (t >= 500) assert.equal(f.supervisor.abort, "Reserve");
}
job.integrated.events.push({ fault: "Wind", start: 1000, end: 4000 });
sim.start(input(job));
let active = 0, adjusted = 0;
for (let t = 0; t <= 3000; t += 100) {
  const f = sim.advance(t).frame;
  if (f.stability.forecast?.applied) {
    assert(f.supervisor.enabled && f.wind_fresh);
    assert(f.stability.forecast.demand);
    if(["yaw","steerage"].includes(variant)){
      const p=f.stability.forecast.yaw_plan;
      assert(p && p.limit_j>0 && Number.isFinite(p.positive_j));
      assert(p.first_rad.every(Number.isFinite));
      if(variant==="steerage"){
        assert(p.deficit_mps>=0 && Number.isFinite(f.fix_capture_ms));
        assert(f.fix_capture_ms<=t);
      }
      if(!active) assert(!p.wing_reverse && !p.helm_reverse);
    }
    if (["continuous","yaw","steerage"].includes(variant)) {
      assert(Number.isFinite(f.stability.forecast.side_n));
      if (f.stability.forecast.feather_rad != null) {
        const angle = f.stability.forecast.feather_rad;
        assert(angle >= 0 && angle <= Math.PI/2);
        adjusted++;
      }
    }
    if (["reach","continuous","yaw","steerage"].includes(variant)) {
      const forecast = f.stability.forecast;
      assert(Number.isFinite(forecast.surge_mps));
      assert(forecast.demand.peak_w <= grid.power.peakW + 1e-5);
      assert(forecast.demand.mean_w <= grid.power.meanW + 1e-5);
    }
    active++;
  }
  if (t >= 2200) {
    assert(!f.supervisor.enabled);
    assert(!f.stability.forecast?.applied);
    assert(!f.stability.forecast?.turn_assist);
  }
}
assert(active > 0);
if (["continuous","yaw","steerage"].includes(variant)) assert(adjusted > 0);
if (variant === "reach") {
  // Restart without the outage. Independently check that an early warning
  // can yield an actual command reducing projected side load before 12 deg.
  job.integrated.events.pop();
  sim.start(input(job));
  let warnings = 0, reduced = 0;
  for (let t = 0; t <= 30000; t += 100) {
    const {frame: f, metrics} = sim.advance(t);
    if (metrics?.terminal || f.supervisor.abort !== "None") break;
    const forecast = f.stability.forecast;
    if (!forecast?.unloading || Math.abs(f.roll) >= Math.PI / 15) continue;
    assert(forecast.applied && f.supervisor.enabled && f.wind_fresh);
    ++warnings;
    // Instantaneous normal-pressure projection at the measured encoder
    // versus the requested angle. Ignore profile drag, common to both.
    const [u,v] = f.apparent_flu_mps;
    const side = a => Math.abs((u*Math.cos(a)+v*Math.sin(a))*Math.sin(a));
    if (side(f.command.sail) + 0.01 < side(f.encoder)) ++reduced;
  }
  console.log({warnings, reduced});
  assert(reduced > 0);
}
console.log("Passed installation isolation, invalid budgets, reserve, reset and common wind loss.");
