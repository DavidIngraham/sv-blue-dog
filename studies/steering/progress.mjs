// Run a matched pair of 300 s recordings with identical forcing and hardware.
import {Performance} from "./performance.mjs";
import {readFileSync as read,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const [fleet,out,phase,index,count]=process.argv.slice(2);
const hash=x=>createHash("sha256").update(x).digest("hex");
const path=n=>resolve(fleet,"sim",n);
const cart=read(path("cartridge.json"));
const bytes=read(resolve(out,"candidate.wasm"));
const file=read(resolve(out,"fixed.json"));
const grid=JSON.parse(file), d=JSON.parse(cart), q=grid.reach;
assert.equal(hash(cart),grid.cartridge);
const {engine}=await import(pathToFileURL(path("engine.js")));
const sim=await engine(await WebAssembly.compile(bytes));
const rows=[];
const settings=grid.feather;
const reference=JSON.parse(gunzipSync(read(new URL("steerage.json.gz",import.meta.url))));
import {gunzipSync} from "node:zlib";
assert.equal(reference.grid.runtime,grid.runtime);
// A new model document fingerprint changes both provenance keys.
const historical=structuredClone(reference.grid.fit);
historical.installed.ledgerSha256=grid.fit.installed.ledgerSha256;
historical.config.loft.fingerprint=grid.fit.config.loft.fingerprint;
// Last-bit solver jitter is recorded. Always run the freshly computed fit.
for(const k of ['cg','inertiaRadii'])historical.config[k].forEach((v,i)=>{
  assert(Math.abs(v-grid.fit.config[k][i])<1e-12);
  historical.config[k][i]=grid.fit.config[k][i];
});
assert(Math.abs(historical.margins.trimTravelM-grid.fit.margins.trimTravelM)<1e-12);
historical.margins.trimTravelM=grid.fit.margins.trimTravelM;
assert.deepEqual(historical,grid.fit);
const sourceIds=Object.fromEntries(["navigation.rs","river/sensors.rs","river/integrated.rs","stability.rs","lib.rs","observation.rs","river/worm.rs","river/main.rs","river/sea.rs","river/plant.rs","guidance.rs"].map(n=>[n,hash(read("projects/simulation/src/"+n))]));

function run(a,i,wind,mode,draw){
  const {name:site,weather}=d.renderer.atlas.sites[i];
  const j=structuredClone(d.jobs[site]);
  const s=j.scenario, c=a.config;
  Object.assign(s,structuredClone(weather.Swell),{end:q.legM,wake_passage:false});
  assert.equal(s.seconds,q.deadlineS);
  if(wind==="light"||wind==="mid"){
    s.wind=[q[wind+"Mps"],0,0];
    const other=s.jonswap.swell;
    const ratio=q[wind+"HsM"]/Math.hypot(s.hs,other.hs);
    s.hs*=ratio;
    other.hs*=ratio;
  }
  if(wind==="strong"||wind==="storm")s.wind[0]+=settings.windStepMps;
  if(wind==="lower")s.wind[0]-=settings.windStepMps;
  const scale=1+settings.waveStepFraction*({gentler:-1.5,smaller:-1,between:-0.75,near:-0.5,larger:1,storm:1}[wind]??0);
  s.hs*=scale;
  s.jonswap.swell.hs*=scale;
  j.seed+=i*101+draw*7919;
  j.reach.policy.flow=s.current.slice(0,2);
  j.reach.region.target=[s.end,0];
  j.sea.stability={profile:{...d.stability,rollStiffnessNm:a.stiffness},source:"Diverse",
    staged:true,predictive:true,balance:true,power:grid.power};
  s.seconds=grid.progress.observeS;
  const pilot=j.sea.stability;
  pilot.reach={leadS:q.leadS,offsetDeg:0};
  pilot.feather={pressureSpeedMps:settings.pressureSpeedMps,steerageMps:settings.steerageMps};
  pilot.yaw=grid.yaw;
  pilot.minimum_mps=grid.minimumMps;
  pilot.antenna=true;
  j.sea.installed=a.installed;
  j.sea.spanM=a.installed.spanM;
  j.sea.studyCells=a.cells;
  Object.assign(j.rig,{arm:c.arm,keelX:c.keelX,cgX:c.cg[0],mast:c.mast});
  Object.assign(j.section.installation,{mass:c.mass,cg:c.cg});
  j.worm.wingInertiaKgM2*=a.scale;
  j.integrated.fingerprint=c.loft.fingerprint;
  j.integrated.mastX=c.mast;
  const n=a.deck.innerM.length;
  j.integrated.panels=j.integrated.panels.map(([x,y,z,w],k)=>{
    const l=z-x, width=w-y, left=a.deck.centerM+((k%n)-n/2)*l, inner=a.deck.innerM[k%n];
    const low=y>0?inner:-inner-width;
    return [left,low,left+l,low+width];
  });
  j.reach.policy.draft=Math.max(j.reach.policy.draft,c.depth+d.batch.config.span);
  const input={...d.batch,config:{...d.batch.config,...c},jobs:[j]};
  const paired=hash(JSON.stringify(input));
  if(mode==="progress"){
    const {normalS,limitS,windowS,gainRad}=grid.progress;
    pilot.progress={normalS,limitS,windowS,gainRad};
  }
  const gate=sim.preview(input);
  assert(gate.permitted,gate.reason);
  sim.start(input);
  const score=new Performance(grid);
  const r={site,wind,mode,draw,seed:j.seed,paired,input:hash(JSON.stringify(input)),
    windMps:s.wind[0],hsM:Math.hypot(s.hs,s.jonswap.swell.hs),
    turnChecks:[],extensions:[],peakDeg:0,peakCrossM:0,peakDriveW:0,at150:null};
  let prior,previousMs,initial,episode;
  for(let tick=0;tick<=s.seconds*1000;tick+=100){
    const {frame:f,metrics}=sim.advance(tick);
    const now=f.ns/1e6;
    assert(Object.hasOwn(f,"knockdown_ms"));
    if(prior)score.observe(prior,previousMs,now);
    else initial=f.p[0];
    const sup=f.supervisor;
    const fault=sup.abort!=="None"?sup.abort:sup.lost?"Lost":null;
    const stop=f.knockdown_ms!=null?"knockdown":metrics?.terminal??fault;
    const t=f.tactics,before=prior?.tactics;
    if(before?.started!=null && previousMs-before.started===grid.progress.normalS*1000) {
      r.turnChecks.push({start:before.started, jibe:before.jibe, at:now,
        errorRad:Math.acos(Math.cos(before.target-prior.estimate.yaw)),
        forwardMps:prior.water_relative_flu[0]});
    }
    if(before?.started!=null && now-before.started>grid.progress.normalS*1000 &&
       before.started!==episode?.start && (t.started===before.started ||
       t.tacks>before.tacks || t.jibes>before.jibes)){
      assert.equal(mode,"progress");
      episode={start:before.started,jibe:before.jibe,granted:now,completed:null};
      r.extensions.push(episode);
    }
    if(episode && episode.start===before?.started && (t.tacks>before.tacks || t.jibes>before.jibes))
      episode.completed=now;
    if(t.started!=null)assert(now-t.started<=grid.progress.limitS*1000);
    const demand=f.stability.forecast?.demand;
    if(f.stability.forecast?.applied){
      assert(sup.enabled && f.wind_fresh && demand);
      assert(demand.peak_w<=grid.power.peakW+1e-5 && demand.mean_w<=grid.power.meanW+1e-5);
    }
    r.peakDriveW=Math.max(r.peakDriveW,f.integrated.drive_w);
    r.peakDeg=Math.max(r.peakDeg,Math.abs(f.roll)*180/Math.PI);
    r.peakCrossM=Math.max(r.peakCrossM,Math.abs(f.p[1]));
    if(now===q.deadlineS*1000)r.at150={east:f.p[0],terminal:stop};
    if(stop||tick===s.seconds*1000){
      return Object.assign(r,score.data,{ms:now,terminal:stop??"timeout",fault,
        east:f.p[0]-initial,driveWh:f.integrated.drive_wh,knockdownMs:f.knockdown_ms,
        windFresh:f.wind_fresh,navValid:f.estimate.nav_valid,health:f.worm_health?.reason,
        reason:f.geography.reason,marginWh:sup.margin_wh,trip:f.integrated.trip,
        tacks:t.tacks,jibes:t.jibes});
    }
    prior=f;previousMs=now;
  }
}

const boundary=["smaller","between","near","swell","strong"];
const cases=[
  ...reference.records.filter(r=>r.mode==="both").map(({wind,draw,site})=>({wind,draw,site})),
  ...boundary.flatMap(wind=>[1073,1184].flatMap(draw=>
    d.renderer.atlas.sites.map(({name:site})=>({wind,draw,site}))))
];
assert.equal(cases.length,312);
const identity={solver:hash(bytes),engine:hash(read(path("engine.js"))),grid:hash(file),
  script:hash(read(new URL(import.meta.url))),measure:hash(read(new URL("performance.mjs",import.meta.url))),
  baseline:hash(read(new URL("steerage.json.gz",import.meta.url))),sourceIds};
assert(["fixed","progress","paired"].includes(phase));
for(const [k,{wind,draw,site}] of cases.entries()){
  if(k%Number(count)!==Number(index))continue;
  const i=d.renderer.atlas.sites.findIndex(s=>s.name===site);
  if(phase==="paired"){
    const trial=run(grid.fit,i,wind,"progress",draw);
    // Both configurations execute the same controller up to the first
    // 18 s decision. Replay every decision, all new draws, and one
    // rotating audit site per prior draw even when no turn reached 18 s.
    const replay=trial.turnChecks.length || trial.extensions.length || draw>=1073 || i===draw%6;
    const fixed=replay ? run(grid.fit,i,wind,"fixed",draw)
      : {...trial,input:trial.paired,mode:"fixed",sharedPrefix:true};
    assert.equal(fixed.input,trial.paired);
    if(!trial.turnChecks.length)assert.deepEqual({...fixed,sharedPrefix:false},
      {...trial,mode:"fixed",input:trial.paired,sharedPrefix:false});
    rows.push(fixed,trial);
  }else rows.push(run(grid.fit,i,wind,phase,draw));
  writeFileSync(resolve(out,phase+"-"+index+".json"),JSON.stringify({identity,rows}));
}
console.log(phase,index,rows.length);
