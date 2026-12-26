// Matched direct, continuous and yaw-limited departures using the actual Fleet preview, supervisor and drive model.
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
const reference=JSON.parse(gunzipSync(read(new URL("continuous.json.gz",import.meta.url))));
import {gunzipSync} from "node:zlib";
assert.equal(reference.grid.runtime,grid.runtime);
// A new model document fingerprint changes both provenance keys.
const historical=structuredClone(reference.grid.fit);
historical.installed.ledgerSha256=grid.fit.installed.ledgerSha256;
historical.config.loft.fingerprint=grid.fit.config.loft.fingerprint;
assert.deepEqual(historical,grid.fit);
const sourceIds=Object.fromEntries(["stability.rs","lib.rs","observation.rs","river/worm.rs","river/main.rs","river/sea.rs","river/plant.rs","guidance.rs"].map(n=>[n,hash(read("projects/simulation/src/"+n))]));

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
  if(mode!=="old") j.sea.stability.reach={leadS:q.leadS,offsetDeg:mode==="reach"?q.reachDeg:0};
  if(mode!=="direct")j.sea.stability.feather={pressureSpeedMps:settings.pressureSpeedMps,steerageMps:settings.steerageMps};
  if(mode==="yaw")j.sea.stability.yaw=grid.yaw;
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
  const gate=sim.preview(input);
  assert(gate.permitted,gate.reason);
  sim.start(input);
  const r={name:a.name,site,wind,mode,draw,seed:j.seed,input:hash(JSON.stringify(input)),
    peak:0,active:0,clips:0,unload:0,jibes:0,off:0,reverse:0,brake:0,peakDriveW:0,cross:0};
  Object.assign(r,{windMps:s.wind[0],hsM:Math.hypot(s.hs,s.jonswap.swell.hs),
    slow:0,rollWork:0,yawWork:0,side:0,drive:0,yawSq:0,wet:0,low:0,unconfirmed:0,sideChange:0});
  let sum=0,previous,side,prior;
  Object.assign(r,{limited:0,excess:0,positive:0,wingReversals:0,helmReversals:0,revErr:[0,0],revInstantErr:[0,0],checked:[0,0]});
  for(let ms=0;ms<=s.seconds*1000;ms+=100){
    const {frame:f,metrics}=sim.advance(ms);
    const pred=f.stability?.forecast;
    if(prior&&ms===prior.ms+100&&f.ns/1e6===ms){
      for(const k of [0,1])if(prior.reversing[k]){
        const actual=k?f.rudder:f.encoder;
        r.revErr[k]+=Math.abs(actual-prior.next[k]);
        r.revInstantErr[k]+=Math.abs(actual-prior.simple[k]);
        r.checked[k]++;
      }
    }
    prior=null;
    if(pred?.applied){
      assert.equal(!!pred.yaw_plan,mode==="yaw");
      if(pred.yaw_plan){
        const p=pred.yaw_plan;r.limited++;
        assert(Number.isFinite(p.positive_j)&&p.positive_j>=0&&p.limit_j>0);
        r.excess+=+(p.positive_j>p.limit_j);
        r.wingReversals+=+p.wing_reverse;
        r.helmReversals+=+p.helm_reverse;
        const simple=[f.estimate.sail,f.estimate.rudder].map((x,i)=>{
          const step=0.1*(i?j.helm_drive:j.worm).loadedRateRadS;
          return x+Math.max(-step,Math.min(step,(i?pred.helm_rad:pred.wing_rad)-x));
        });
        prior={ms,next:p.first_rad,simple,reversing:[p.wing_reverse,p.helm_reverse]};
      }
      assert(f.supervisor.enabled && f.wind_fresh && pred.demand);
      if(mode!=="old")assert(Number.isFinite(pred.surge_mps));
      assert(pred.demand.peak_w<=grid.power.peakW+1e-5&&pred.demand.mean_w<=grid.power.meanW+1e-5);
      assert.equal(Number.isFinite(pred.side_n),mode!=="direct");
      if(Number.isFinite(pred.side_n)){
        if(side!==undefined&&side*pred.side_n<0) r.sideChange++;
        side=pred.side_n;
      }
      const [fx,fy]=f.forces_flu.sail.force;
      const [mx,,mz]=f.forces_flu.sail.moment;
      r.drive+=fx;r.side+=Math.abs(fy);
      r.positive+=Math.max(0,mz*f.body_rate_flu[2])*0.1;
      r.rollWork+=mx*f.body_rate_flu[0]*0.1;
      r.yawWork+=mz*f.body_rate_flu[2]*0.1;
      r.active++;
      if(pred.demand.clipped)r.clips++;
      if(pred.unloading)r.unload++;
    }
    if(f.command.mode==="Jibe" && previous!=="Jibe")r.jibes++;
    previous=f.command.mode;
    const roll=f.roll*180/Math.PI;
    r.peak=Math.max(r.peak,Math.abs(roll));sum+=roll*roll;
    r.cross=Math.max(r.cross,Math.abs(f.p[1]));
    if(Math.abs(f.command.heading)>0.2)r.off++;
    r.yawSq+=f.yaw*f.yaw;
    r.wet+=f.forces_flu.rudder_wet??1;
    if(f.water_relative_flu[0]<settings.steerageMps)r.slow++;
    if(f.water_relative_flu[0]<0)r.reverse++;
    if(f.forces_flu.sail.force[0]<0)r.brake++;
    r.peakDriveW=Math.max(r.peakDriveW,f.integrated.drive_w);
    if(!metrics?.terminal&&f.supervisor.finished)r.unconfirmed++;
    const stop=metrics?.terminal??(f.supervisor.abort!=="None"?f.supervisor.abort:
      f.supervisor.lost?"Lost":null);
    if(stop||ms===60000)r.first??=stop??"Limit";
    if(stop||ms===s.seconds*1000){
      Object.assign(r,{ms:f.ns/1e6,terminal:stop??"Limit",east:f.p[0],driveWh:f.integrated.drive_wh,
        trip:f.integrated.trip,rms:Math.sqrt(sum/(ms/100+1)),samples:ms/100+1});
      if(draw===71&&wind==="swell"&&mode!=="yaw"){
        const old=reference.groups.development.find(t=>t.wind===wind&&t.name===r.name&&t.site===site&&t.draw===draw&&t.mode===mode);
        for(const key of ["terminal","ms","east","peak","driveWh"])assert.equal(r[key],old[key],key);
      }
      return r;
    }
  }
}

const suite={
  tune:[["swell"],[71,158,243,326],["yaw"]],
  parity:[["swell"],[71],["direct","continuous"]],
  screen:[["swell","smaller","near","strong","lower","between","gentler","larger","storm","mid","light"],[407,512],["yaw"]],
  fresh:[["swell","smaller","near","strong"],[621,734],["direct","continuous","yaw"]]
};
const [cases,draws,modes]=suite[phase];
let tasks=0;
for(const wind of cases)for(const draw of draws)for(const mode of modes)for(let i=0;i<6;i++){
  if(tasks++%Number(count)!==Number(index))continue;
  rows.push(run(grid.fit,i,wind,mode,draw));
  writeFileSync(resolve(out,phase+"-"+index+".json"),JSON.stringify({
    solver:hash(bytes),engine:hash(read(path("engine.js"))),grid:hash(file),
    script:hash(read(new URL(import.meta.url))),sourceIds,rows}));
}
console.log(phase,index,rows.length);
