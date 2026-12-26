// Matched 80 m course-relative experiments. All directions in the archive
// refer to the original leg. Positive angles turn the leg to port.
// node studies/steering/point_of_sail.mjs FLEET WASM OUT SHARD COUNT GROUP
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
  if (!["trim","ease"].includes(study)) assert.equal(doc.solver,hash(bytes));
  assert.equal(doc.engine,hash(read(path("engine.js"))));
  for (const row of doc.rows) if (row.setup.constrained) runs.push(row);
}

function replay(row, {angle=0, load=1, trim=0, windOnly=false}) {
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
  const radians = -angle * Math.PI/180;
  const turn = ([x,y,z])=>[x*Math.cos(radians)-y*Math.sin(radians),
    x*Math.sin(radians)+y*Math.cos(radians),z];
  // Keep navigation in the leg frame. Rotate environmental forcing together,
  // or wind alone for a separate controlled comparison. Do not rotate the map.
  if (angle) {
    s.wind=turn(s.wind);
    if (!windOnly) {
      s.current=turn(s.current);
      j.reach.policy.flow=s.current.slice(0,2);
      s.direction+=radians;
      s.jonswap.swell.direction+=radians;
    }
  }
  j.lift=load;
  if (trim) j.sea.stability.trim_test=trim;
  const input={...d.batch,config:{...d.batch.config,...c},jobs:[j]};
  const result={name:row.setup.name,site:row.site,draw:row.draw,seed:row.seed,
    angle,load,trim,windOnly,original:row.terminal,input:hash(JSON.stringify(input)),frames:[]};
  const gate=sim.preview(input);
  assert(gate.permitted,gate.reason);
  sim.start(input);
  let checked=false;
  for(let ms=0;ms<=s.seconds*1000;ms+=100) {
    const {frame:f,metrics}=sim.advance(ms);
    const stop=metrics?.terminal ?? (f.supervisor.abort!=="None"?f.supervisor.abort:
      f.supervisor.lost?"Lost":f.supervisor.finished?"Finished":null);
    const [u,v]=f.apparent_flu_mps;
    const a=Math.atan2(v,u);
    const deg=x=>Math.round(x*1800/Math.PI)/10;
    const round=x=>Math.round(x*100)/100;
    const sail=f.forces_flu.sail;
    const forecast=f.stability?.forecast;
    result.frames.push({ms,mode:f.command.mode,heading:deg(f.yaw),target:deg(f.command.heading),
      roll:deg(f.roll),wing:deg(f.encoder),cmd:deg(f.command.sail),rudder:deg(f.rudder),
      incidence:deg(Math.asin(Math.min(1,Math.abs(Math.sin(f.sail-a))))),
      apparent:deg(a),forceX:round(sail.force[0]),forceY:round(sail.force[1]),
      torque:round(sail.moment[0]),speed:round(f.water_relative_flu[0]),x:round(f.p[0]),y:round(f.p[1]),
      clip:forecast?.demand?.clipped??null});
    if(!checked && (stop||ms===60000)){
      result.outcome=stop??"Limit";
      result.ms=f.ns/1e6;
      result.east=f.p[0]*Math.cos(radians)+f.p[1]*Math.sin(radians);
      result.along=f.p[0];
      if(!angle&&load===1&&!trim){
        assert.equal(result.outcome,row.terminal);
        assert.equal(result.ms,row.ms);
        assert(Math.abs(result.east-row.east)<1e-9);
      }
      checked=true;
    }
    if(stop||ms===s.seconds*1000){
      result.final=stop??"End";
      result.endMs=f.ns/1e6;
      return result;
    }
  }
}
const suites={
  legs:[{}, {angle:25},{angle:-25},{load:0.70}],
  wind:[{angle:25,windOnly:true},{angle:-25,windOnly:true}],
  ease:[{trim:4}],
  trim:[{trim:1},{trim:2},{trim:3}]
};
const selected=runs.filter(r=>["B505R200","B530R280"].includes(r.setup.name)).filter((_,i)=>i%+count===+index);
mkdirSync(out,{recursive:true});
for(const [n,setup] of suites[study].entries()){
  const outcomes=selected.map(row=>replay(row,setup));
  const doc={solver:hash(bytes),driver:hash(read(new URL(import.meta.url))),archive:hash(read(inputFile)),outcomes};
  writeFileSync(resolve(out,study+"-"+index+"-"+n+".json.gz"),gzipSync(JSON.stringify(doc)));
}
