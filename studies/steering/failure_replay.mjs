// Read-only replay of the archived compact trials. Preserve the original
// 60 s screen, then follow incomplete departures to the scenario's own end.
// node studies/steering/failure_replay.mjs FLEET WASM OUT SHARD COUNT [bands]
import { gunzipSync, gzipSync } from "node:zlib";
import { readFileSync as read, writeFileSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

const [fleet, wasm, out, index, count, study] = process.argv.slice(2);
const inputFile = new URL("compact.json.gz", import.meta.url);
const archive = JSON.parse(gunzipSync(read(inputFile)));
const grid = archive.grid;
const path = name => resolve(fleet, "sim", name);
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const cart = read(path("cartridge.json"));
const bytes = read(wasm);
assert.equal(hash(cart), grid.cartridge);
const d = JSON.parse(cart);
const {engine} = await import(pathToFileURL(path("engine.js")));
const sim = await engine(await WebAssembly.compile(bytes));
const runs = [];
for (const [file, doc] of Object.entries(archive)) {
  if (!file.startsWith("grid-")) continue;
  assert.equal(doc.solver,hash(bytes));
  assert.equal(doc.engine,hash(read(path("engine.js"))));
  for (const row of doc.rows) if (row.setup.constrained) runs.push(row);
}

function replay(row, band) {
  const {config:c, installed, cells, stiffness} = grid.candidates.find(x => x.name === row.setup.name);
  const j = structuredClone(d.jobs[row.site]);
  const s = j.scenario;
  const site = d.renderer.atlas.sites.find(x => x.name === row.site);
  Object.assign(s, structuredClone(site.weather.Swell), {end:80, wake_passage:false});
  j.reach.policy.flow = s.current.slice(0,2);
  j.reach.region.target = [80,0];
  j.seed = row.seed;
  j.sea.stability = {profile:{...d.stability,rollStiffnessNm:stiffness},source:"Diverse",staged:true,predictive:true,balance:true,power:grid.power};
  j.sea.installed = installed;
  j.sea.studyCells = cells;
  Object.assign(j.rig,{arm:c.arm,keelX:c.keelX,cgX:c.cg[0]});
  Object.assign(j.section.installation,{mass:c.mass,cg:c.cg});
  j.integrated.fingerprint = c.loft.fingerprint;
  j.reach.policy.draft = Math.max(j.reach.policy.draft,c.depth+d.batch.config.span);
  assert.equal(hash(JSON.stringify(j)),row.input);
  // Small nonzero amplitudes preserve component order and phases.
  if (band) {
    if (band !== "local") s.hs *= 1e-8;
    if (band !== "incoming") s.jonswap.swell.hs *= 1e-8;
  }
  const input = {...d.batch,config:{...d.batch.config,...c},jobs:[j]};
  assert(sim.preview(input).permitted);
  sim.start(input);
  const frames = [];
  let checked = false;
  for (let ms=0; ms<=s.seconds*1000; ms+=100) {
    const {frame:f, metrics} = sim.advance(ms);
    const stop = metrics?.terminal ?? (f.supervisor.abort !== "None" ? f.supervisor.abort :
      f.supervisor.lost ? "Lost" : f.supervisor.finished ? "Finished" : null);
    if (band && (stop || ms === 60000)) return {site:row.site,name:row.setup.name,draw:row.draw,band,terminal:stop??"Limit",ms,east:f.p[0],peakYawDeg:Math.max(...frames.map(x=>Math.abs(x.yaw)),Math.abs(f.yaw))*180/Math.PI};
    if (!checked && (stop || ms===60000)) {
      assert.equal(stop ?? "Limit",row.terminal);
      assert.equal(f.ns/1e6,row.ms);
      assert(Math.abs(f.p[0]-row.east)<1e-9);
      checked = true;
    }
    const b=f.estimate, q=f.command, forecast=f.stability?.forecast;
    frames.push({ms,mode:q.mode,started:f.tactics.started,jibes:f.tactics.jibes,tacks:f.tactics.tacks,
      x:f.p[0],y:f.p[1],yaw:f.yaw,roll:f.roll,pitch:f.pitch,forward:f.water_relative_flu[0],
      vx:f.ground[0],vy:f.ground[1],rudder:f.rudder,sail:f.encoder,
      estYaw:b.yaw,estRoll:b.roll,estPitch:b.pitch,estRudder:b.rudder,estSail:b.sail,
      target:q.heading,helm:q.rudder,wing:q.sail,wind:b.wind_from,windFresh:f.wind_fresh,
      age:f.wind_solution ? ms-f.wind_solution.ms : null,wet:f.forces_flu.rudder_wet,
      vent:f.exposure.vent[1],moment:f.forces_flu.rudder.moment[2],
      reason:f.geography.reason,clipped:forecast?.demand?.clipped ?? null,
      peak:forecast?.peak_rad,blade:forecast?.blade_fraction,drive:f.integrated.drive_w});
    if (stop || ms===s.seconds*1000) {
      assert(checked);
      return {name:row.setup.name,site:row.site,draw:row.draw,original:row.terminal,
        at:row.ms,extended:stop ?? "End",health:f.worm_health,frames};
    }
  }
}
mkdirSync(out,{recursive:true});
assert(Number.isInteger(+index) && +index>=0 && +index<+count);
if(study==="bands"){
  const selected=runs.filter(r=>["B505R200","B530R280"].includes(r.setup.name)).filter((_,i)=>i%+count===+index);
  const outcomes=selected.flatMap(row=>["flat","local","incoming"].map(band=>replay(row,band)));
  writeFileSync(resolve(out,"bands-"+index+".json"),JSON.stringify(outcomes));
  console.log("Band cases",outcomes.length);
} else {
const selected=runs.filter((_,i)=>i%+count===+index);
for (const row of selected) {
  const result = replay(row);
  const name = [row.setup.name,row.seed,row.draw].join("-");
  writeFileSync(resolve(out,name+".json.gz"),gzipSync(JSON.stringify(result)));
}
console.log("Verified and replayed",selected.length,"runs");
}
