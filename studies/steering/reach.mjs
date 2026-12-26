// Matched departures using the actual Fleet preview, supervisor and drive model.
import {readFileSync as read,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const [fleet,out,phase,index,count,...names]=process.argv.slice(2);
const hash=x=>createHash("sha256").update(x).digest("hex");
const path=n=>resolve(fleet,"sim",n);
const cart=read(path("cartridge.json"));
const bytes=read(resolve(out,"candidate.wasm"));
const file=read(resolve(out,"rigs.json"));
const grid=JSON.parse(file), d=JSON.parse(cart), q=grid.reach;
assert.equal(hash(cart),grid.cartridge);
const {engine}=await import(pathToFileURL(path("engine.js")));
const sim=await engine(await WebAssembly.compile(bytes));
const rows=[];

function run(a,i,wind,mode,draw){
  const {name:site,weather}=d.renderer.atlas.sites[i];
  const j=structuredClone(d.jobs[site]);
  const s=j.scenario, c=a.config;
  Object.assign(s,structuredClone(weather.Swell),{end:q.legM,wake_passage:false});
  assert.equal(s.seconds,q.deadlineS);
  if(wind!=="swell"){
    s.wind=[q[wind+"Mps"],0,0];
    const other=s.jonswap.swell;
    const ratio=q[wind+"HsM"]/Math.hypot(s.hs,other.hs);
    s.hs*=ratio;
    other.hs*=ratio;
  }
  j.seed+=i*101+draw*7919;
  j.reach.policy.flow=s.current.slice(0,2);
  j.reach.region.target=[s.end,0];
  j.sea.stability={profile:{...d.stability,rollStiffnessNm:a.stiffness},source:"Diverse",
    staged:true,predictive:true,balance:true,power:grid.power};
  if(mode!=="old") j.sea.stability.reach={leadS:q.leadS,offsetDeg:mode==="reach"?q.reachDeg:0};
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
  let sum=0,previous;
  for(let ms=0;ms<=s.seconds*1000;ms+=100){
    const {frame:f,metrics}=sim.advance(ms);
    const pred=f.stability?.forecast;
    if(pred?.applied){
      assert(f.supervisor.enabled && f.wind_fresh && pred.demand);
      if(mode!=="old")assert(Number.isFinite(pred.surge_mps));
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
    if(f.water_relative_flu[0]<0)r.reverse++;
    if(f.forces_flu.sail.force[0]<0)r.brake++;
    r.peakDriveW=Math.max(r.peakDriveW,f.integrated.drive_w);
    const stop=metrics?.terminal??(f.supervisor.abort!=="None"?f.supervisor.abort:
      f.supervisor.lost?"Lost":f.supervisor.finished?"Finished":null);
    if(stop||ms===60000)r.first??=stop??"Limit";
    if(stop||ms===s.seconds*1000){
      Object.assign(r,{ms:f.ns/1e6,terminal:stop??"Limit",east:f.p[0],driveWh:f.integrated.drive_wh,
        trip:f.integrated.trip,rms:Math.sqrt(sum/(ms/100+1)),samples:ms/100+1});
      return r;
    }
  }
}
let task=0;
const screen=phase==="screen"||phase==="direct";
for(const a of grid.candidates){
  if(names.length&&!names.includes(a.name))continue;
  for(const i of screen?[3,5]:[0,1,2,3,4,5])
    for(const wind of ["light","mid","swell"])
      for(const mode of screen?[phase==="direct"?"direct":"reach"]:phase==="old"?["old"]:["reach","direct"]){
        if(task++%Number(count)!==Number(index))continue;
        rows.push(run(a,i,wind,mode,screen?0:71));
        writeFileSync(resolve(out,phase+"-"+index+".json"),JSON.stringify({
          solver:hash(bytes),engine:hash(read(path("engine.js"))),grid:hash(file),script:hash(read(new URL(import.meta.url))),rows}));
      }
}
console.log(phase,index,rows.length);
