// Follow the same departures with a longer recording window. The optional
// maneuver variant is a separate host build. Never change the production pilot.
import {readFileSync as read,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
import assert from 'node:assert/strict';
const [fleet,out,variant,index,count]=process.argv.slice(2);
const hash=x=>createHash("sha256").update(x).digest("hex");
const file=name=>resolve(fleet,"sim",name);
const archive=read(new URL('steerage.json.gz',import.meta.url));
const {records,grid,identity,sources}=JSON.parse(gunzipSync(archive));
const q=grid.reach,settings=grid.feather;
const cart=read(file("cartridge.json"));
assert.equal(hash(cart),grid.cartridge);
assert.equal(hash(read(file("engine.js"))),identity.engine);
const d=JSON.parse(cart);
const {engine}=await import(pathToFileURL(file("engine.js")));
for(const [name,sha] of Object.entries(sources))assert.equal(hash(read('projects/simulation/src/'+name)),sha);
const longer=variant==='turn36';
assert(longer||variant==='standard');
const bytes=read(resolve(out,longer?'turn36.wasm':'../steerage/candidate.wasm'));
if(!longer)assert.equal(hash(bytes),identity.solver);
const sim=await engine(await WebAssembly.compile(bytes));
const runId={archive:hash(archive),runner:hash(read(new URL(import.meta.url))),
  build:hash(read(new URL('turn_window.sh',import.meta.url))),solver:hash(bytes),variant};
const rows=[];

// Recreate the study job and require byte-level input agreement before extending it.
function run(a,i,wind,mode,draw,row){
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
  assert.equal(hash(JSON.stringify(input)),row.input);
  // The batch engine reports a latched knockdown at the end of the
  // recording. Preserve that endpoint for all prior definitive stops.
  // Extend only still-open legs and turns being tested under the new policy.
  if(row.terminal==="timeout"||longer)s.seconds=q.deadlineS*2;
  assert(sim.preview(input).permitted);
  sim.start(input);
  let previous, atLimit, priorTurn, attempted=false, turnCleared=null;
  let peak=0,minRange=Infinity;
  let outsideSince=null,slow=0,enabled=0,maxCross=0;
  for(let ms=0;ms<=s.seconds*1000;ms+=100){
    const {frame:f,metrics}=sim.advance(ms);
    const stop=metrics?.terminal??(f.supervisor.abort!=="None"?f.supervisor.abort:f.supervisor.lost?"Lost":null);
    const range=Math.hypot(f.p[0]-s.end,f.p[1]);
    minRange=Math.min(minRange,range);
    if(f.water_relative_flu[0]<settings.steerageMps)slow++;
    if(f.supervisor.enabled)enabled++;
    maxCross=Math.max(maxCross,Math.abs(f.p[1]));
    if(outsideSince==null&&Math.acos(Math.cos(f.roll)*Math.cos(f.pitch))>1.1)outsideSince=ms;
    peak=Math.max(peak,Math.abs(f.roll)*180/Math.PI);
    if(ms===row.ms){
      assert.equal(f.ns/1e6,row.ms);
      assert.equal(f.p[0],row.east);
      assert.equal(f.integrated.drive_wh,row.driveWh);
      assert(Math.abs(row.peak-peak)<1e-8);
      attempted=true;
      if(row.terminal==='Turn'){
        const t=previous.tactics;
        priorTurn={start:t.started,jibe:t.jibe,mode:previous.command.mode,
          age:t.started==null?null:ms-t.started,forward:previous.water_relative_flu[0],
          headingError:Math.acos(Math.cos(t.target-previous.estimate.yaw))};
      }
      if(!longer&&row.terminal!=='timeout')assert.equal(stop,row.terminal);
    }
    if(ms===q.deadlineS*1000)atLimit={range,east:f.p[0],enabled:f.supervisor.enabled};
    if(longer&&priorTurn&&turnCleared===null&&!stop&&
        f.tactics.started==null&&f.supervisor.enabled&&
        (f.tactics.jibes>previous.tactics.jibes||f.tactics.tacks>previous.tactics.tacks))turnCleared=ms;
    if(stop||ms===s.seconds*1000){
      assert(attempted);
      return {input:row.input,extended:hash(JSON.stringify(input)),site,draw,wind,original:row.terminal,
        originalMs:row.ms,atLimit,priorTurn,turnCleared,terminal:stop??"timeout",ms:f.ns/1e6,
        east:f.p[0],range,minRange,peak,trip:f.integrated.trip,windFresh:f.wind_fresh,
        maxCross,slow,enabledTicks:enabled,observedTiltMs:outsideSince,knockdownMs:metrics?.domain?.knockdown_ms,
        health:f.worm_health?.reason,roll:f.estimate.roll,pitch:f.estimate.pitch,
        reason:f.geography.reason,enabled:f.supervisor.enabled,driveWh:f.integrated.drive_wh};
    }
    previous=f;
  }
}
const cases=records.filter(r=>r.mode==="both"&&r.terminal!=="finish"&&
   (!longer||["timeout","Turn"].includes(r.terminal)));
for(const [k,row] of cases.entries()){
  if(k%Number(count)!==Number(index))continue;
  const i=d.renderer.atlas.sites.findIndex(s=>s.name===row.site);
  rows.push(run(grid.fit,i,row.wind,row.mode,row.draw,row));
  writeFileSync(resolve(out,variant+"-"+index+".json"),JSON.stringify({runId,rows}));
}
console.log(variant,index,rows.length);
