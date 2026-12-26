// Matched antenna correction and steering floor departures using the actual Fleet preview, supervisor and drive model.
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
const reference=JSON.parse(gunzipSync(read(new URL("yaw.json.gz",import.meta.url))));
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
  const floor=mode==="floor"||mode==="both";
  const pilot=j.sea.stability;
  pilot.reach={leadS:q.leadS,offsetDeg:0};
  pilot.feather={pressureSpeedMps:settings.pressureSpeedMps,steerageMps:settings.steerageMps};
  pilot.yaw=grid.yaw;
  if(floor)pilot.minimum_mps=grid.minimumMps;
  if(mode==="antenna"||mode==="both")pilot.antenna=true;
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
  let sum=0,previous,side;
  Object.assign(r,{excess:0,positive:0,deficient:0,shortfall:0,nav:0,error2:0,velocity2:0,
    maxAge:0,aged:0,noFix:0,rejected:0,positionPeak:0});
  for(let ms=0;ms<=s.seconds*1000;ms+=100){
    const {frame:f,metrics}=sim.advance(ms);
    const b=f.estimate, pred=f.stability?.forecast;
    // Truth is used only after the step. Compare the receiver's current
    // extrapolated horizontal position and latest velocity to the plant.
    if(b.nav_valid){
      const error=Math.hypot(b.x-f.p[0],b.y-f.p[1]);
      r.error2+=error**2;
      r.positionPeak=Math.max(error,r.positionPeak);
      r.velocity2+=(b.vx-f.ground[0])**2+(b.vy-f.ground[1])**2;
      r.nav++;
    }
    r.rejected=b.gnss_rejected;
    if(f.fix_capture_ms!=null){
      const age=f.ns/1e6-f.fix_capture_ms;
      r.maxAge=Math.max(r.maxAge,age);
      if(age>1000)r.aged++;
    }else r.noFix++;
    if(pred?.applied){
      const plan=pred.yaw_plan;
      assert(plan&&Number.isFinite(plan.positive_j)&&plan.positive_j>=0);
      r.excess+=+(plan.positive_j>plan.limit_j);
      assert.equal(Number.isFinite(plan.deficit_mps),floor);
      if(floor){
        assert(plan.deficit_mps>=0&&plan.deficit_mps+pred.surge_mps>=grid.minimumMps-1e-5);
        r.deficient+=+(plan.deficit_mps>0);
        r.shortfall+=plan.deficit_mps;
      }
      assert(f.supervisor.enabled && f.wind_fresh && pred.demand);
      assert(Number.isFinite(pred.surge_mps));
      assert(pred.demand.peak_w<=grid.power.peakW+1e-5&&pred.demand.mean_w<=grid.power.meanW+1e-5);
      assert(Number.isFinite(pred.side_n));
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
      Object.assign(r,{reason:f.geography.reason,windFresh:f.wind_fresh,
        lastFix:f.fix_capture_ms,navValid:b.nav_valid});
      if(mode==="yaw"&&phase==="factor"){
        const old=reference.groups.fresh[wind].find(t=>t.draw===draw&&t.site===site&&t.mode===mode);
        r.matchesPrevious=["terminal","ms","east","peak","driveWh"].every(k=>r[k]===old[k]);
      }
      return r;
    }
  }
}

const suite={
  factor:[["swell"],[621,734],["yaw","antenna","floor","both"]],
  screen:[["swell","smaller","near","strong","lower","between","gentler","larger","storm","mid","light"],[407,512],["yaw","both"]],
  repeat:[["smaller","between","near","strong"],[621,734],["yaw","both"]],
  fresh:[["smaller","between","near","swell","strong"],[853,962],["yaw","both"]]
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
