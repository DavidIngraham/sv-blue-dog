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
const gated=phase==="gated";
const bytes=read(resolve(out,gated?"gated.wasm":"candidate.wasm"));
const file=read(resolve(out,"fixed.json"));
const grid=JSON.parse(file), d=JSON.parse(cart), q=grid.reach;
assert.equal(hash(cart),grid.cartridge);
const {engine}=await import(pathToFileURL(path("engine.js")));
const sim=await engine(await WebAssembly.compile(bytes));
const rows=[];
const settings=grid.feather;
const flow = grid.assist.flowLeadS!=null;
const moments = grid.bladeSlope!=null;
const auditing = phase==="audit" || phase==="probe-audit";
const followup = moments ? read(new URL("assist_flow.json.gz",import.meta.url)) : null;
const priorFlow = moments ? JSON.parse(gunzipSync(followup)) : null;
const archive=read(new URL(flow?"assist.json.gz":"progress.json.gz",import.meta.url));
const reference=JSON.parse(gunzipSync(archive));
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

if(moments){
  for(const n of ["stability/moments.rs","river/world.rs","river/section.rs"])
    sourceIds[n]=hash(read("projects/simulation/src/"+n));
}

function run(a,i,wind,mode,draw,turnOnly=gated){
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
  const {normalS,limitS,windowS,gainRad}=grid.progress;
  pilot.progress={normalS,limitS,windowS,gainRad};
  const paired=hash(JSON.stringify(input));
  const check = moments && mode==="assist" && (auditing || draw>=1961);
  if(mode==="assist"){
    pilot.assist={...grid.assist};
    if(moments)pilot.assist.moments={bladeSlope:grid.bladeSlope,apply:!auditing,audit:check};
    if(turnOnly)pilot.assist.moments.turnOnly=true;
  }
  const gate=sim.preview(input);
  assert(gate.permitted,gate.reason);
  sim.start(input);
  const score=new Performance(grid);
  const r={site,wind,mode,draw,seed:j.seed,paired,input:hash(JSON.stringify(input)),
    windMps:s.wind[0],hsM:Math.hypot(s.hs,s.jonswap.swell.hs),
    turnChecks:[],extensions:[],peakDeg:0,peakCrossM:0,peakDriveW:0,at150:null};
  Object.assign(r,{requests:0,early:0,exposed:0,slow:0,backing:0,helpful:0,gapSum:0,
    observed:0,wetError:0,helmError:0,sailError:0,aligned:0,firstAssist:null,
    firstAnticipated:null,anticipated:0,immersionLimited:0,
    byMode:{Sail:0,Tack:0,Jibe:0}});
  const waiting=[], pending=[];
  if(check)r.checks={};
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
      assert(["assist","progress"].includes(mode));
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
    const turn=f.stability.forecast?.turn_assist;
    if(check){
      if(turn){
        const plan=f.stability.forecast.yaw_plan;
        assert.equal(f.held_moments.length,2);
        for(const [i,branch] of f.held_moments.entries()){
          assert.equal(branch.ms,i?pilot.profile.horizonMs:pilot.profile.stepMs);
          assert(branch.predictions.every(p=>p.ms===branch.ms));
          pending.push({branch,wing:f.command.sail,helm:f.command.rudder,due:now+branch.ms,reverse:[plan.wing_reverse,plan.helm_reverse]});
        }
      }
      for(let k=pending.length-1;k>=0;k--){
        const {branch:v,due,reverse}=pending[k];
        if(due>now)continue;
        assert.equal(due,now);
        const continued=[f.forces_flu.sail.moment[2],f.forces_flu.rudder.moment[2]];
        const actual=[f.encoder,f.rudder];
        for(const axis of [0,1]){
          const key=[v.ms,axis?"rudder":"sail",reverse[axis]?"reverse":"other"].join("/");
          const dest=r.checks[key]??={count:0};
          dest.count++;
          const sum=(field,x)=>{
            assert(Number.isFinite(x));
            dest[field]=(dest[field]??0)+Math.abs(x);
          };
          const held=v.held[axis];
          sum("lag",v.target[axis]-held);
          sum("replan",continued[axis]-held);
          sum("travel",v.shaft[axis]-actual[axis]);
          sum("targetTravel",v.shaft[axis]-(axis?pending[k].helm:pending[k].wing));
          for(const [j,p] of v.predictions.entries()){
            const at=v.at_prediction[j][axis];
            const tag=j?"new":"old";
            sum(tag+"Force",p.nm[axis]-at);
            sum(tag+"Shaft",at-held);
            sum(tag+"Angle",v.shaft[axis]-p.shaft[axis]);
            sum(tag+"Total",p.nm[axis]-held);
            sum(tag+"Live",p.nm[axis]-continued[axis]);
            sum(tag+"Sign",Number(p.nm[axis]*held>0));
          }
        }
        pending.splice(k,1);
      }
    }
    if(turn){
      assert.equal(mode,"assist");
      assert(sup.enabled && f.wind_fresh && f.estimate.nav_valid && demand);
      assert(["Sail","Tack","Jibe"].includes(f.command.mode));
      assert(turn.wet>=0 && turn.wet<=1 && Math.abs(turn.required_nm-turn.rudder_nm-turn.gap_nm)<1e-4);
      assert(turn.time_s>0 && turn.time_s<=pilot.profile.horizonMs/1000+1e-5);
      r.byMode[f.command.mode]++;
      r.requests++;
      if(turn.sail_nm*turn.gap_nm>0)r.helpful++;
      if(f.water_relative_flu[0]>=grid.minimumMps)r.early++;
      if(turn.surge_mps>=grid.minimumMps && turn.wet<1)r.exposed++;
      if(turn.surge_mps<grid.minimumMps)r.slow++;
      // Score the forecast against current through-water truth only after dispatch.
      if(f.water_relative_flu[0]>=grid.minimumMps &&
          (turn.surge_mps<grid.minimumMps ||
            turn.surge_mps*Math.sqrt(turn.wet)<grid.minimumMps)){
        r.anticipated++;
        r.firstAnticipated??={...turn,ms:now,mode:f.command.mode,forward:f.water_relative_flu[0]};
      }
      if(turn.surge_mps>=grid.minimumMps && turn.surge_mps*Math.sqrt(turn.wet)<grid.minimumMps)
        r.immersionLimited++;
      if(turn.surge_mps<0)r.backing++;
      r.gapSum+=Math.abs(turn.gap_nm);
      r.firstAssist??={...turn,ms:now,mode:f.command.mode,forward:f.water_relative_flu[0]};
      waiting.push({due:now+Math.round(turn.time_s*1000),...turn});
    }
    // Independent plant comparison under subsequent receding commands.
    for(let k=waiting.length-1;k>=0;k--){
      const v=waiting[k];
      if(v.due>now)continue;
      const {rudder,sail,rudder_wet}=f.forces_flu;
      assert(Number.isFinite(rudder_wet) && Number.isFinite(rudder.moment[2]) && v.due===now);
      r.observed++;
      r.wetError+=Math.abs(rudder_wet-v.wet);
      r.helmError+=Math.abs(rudder.moment[2]-v.rudder_nm);
      r.sailError+=Math.abs(sail.moment[2]-v.sail_nm);
      if(sail.moment[2]*v.gap_nm>0)r.aligned++;
      waiting.splice(k,1);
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
const original=moments?[
  ...(auditing||gated?[]:reference.records.filter(r=>r.mode==="progress"&&![1295,1406].includes(r.draw))),
  ...priorFlow.records.filter(r=>r.mode==="progress")
]:reference.records.filter(r=>r.mode==="progress"&&(!flow||[1295,1406].includes(r.draw)));
const newDraws=gated?[]:moments?(auditing?[1739,1850]:[1961,2072]):flow?[1517,1628]:[1295,1406];
const cases=[
  ...original.map(({wind,draw,site})=>({wind,draw,site})),
  ...boundary.flatMap(wind=>newDraws.flatMap(draw=>
    d.renderer.atlas.sites.map(({name:site})=>({wind,draw,site}))))
];
assert.equal(cases.length,gated?120:moments?(auditing?180:492):flow?120:372);
const identity={solver:hash(bytes),engine:hash(read(path("engine.js"))),grid:hash(file),
  script:hash(read(new URL(import.meta.url))),measure:hash(read(new URL("performance.mjs",import.meta.url))),
  baseline:hash(archive),sourceIds};
if(moments)identity.followup=hash(followup);
assert.equal(identity.engine,reference.identity.engine);
assert.equal(identity.measure,reference.identity.measure);
for(const key of ["power","minimumMps","yaw","feather","progress","reach"])
  assert.deepEqual(grid[key],reference.grid[key]);
// Fixed permutation distributes long and short routes across partitions.
let state=98241;
for(let k=cases.length-1;k>0;k--){
  state=(Math.imul(state,1664525)+1013904223)>>>0;
  const i=state%(k+1);
  [cases[k],cases[i]]=[cases[i],cases[k]];
}
assert(["paired","probe"].includes(phase) || (moments && (auditing || gated)));
for(const [k,{wind,draw,site}] of cases.entries()){
  if(k%Number(count)!==Number(index))continue;
  const i=d.renderer.atlas.sites.findIndex(s=>s.name===site);
  const trial=run(grid.fit,i,wind,"assist",draw);
  const prior=original.find(r=>r.site===site&&r.wind===wind&&r.draw===draw);
  // Replay every new baseline and one rotating site for each previous
  // condition and phase. All other controls retain their historical hashes.
  if(auditing && prior){
    const old=priorFlow.records.find(r=>r.mode==="assist"&&r.site===site&&r.wind===wind&&r.draw===draw);
    for(const key of ["ms","terminal","controlMs","recoveryMs","knockdownMs","east","driveWh","requests"])
      assert.deepEqual(trial[key],old[key],key);
  }
  if(gated && i===draw%6){
    rows.push({...run(grid.fit,i,wind,"assist",draw,false),mode:"repeat"});
  }
  if(!gated && !auditing && (!prior || i===draw%6 || phase==="probe")){
    const baseline=run(grid.fit,i,wind,"progress",draw);
    assert.equal(baseline.input,trial.paired);
    if(prior){
      for(const field of ["ms","terminal","east","driveWh","controlMs","knockdownMs","recoveryMs","turnChecks","extensions"])
        assert.deepEqual(baseline[field],prior[field],field);
    }
    rows.push(baseline);
  }
  rows.push(trial);
  writeFileSync(resolve(out,phase+"-"+index+".json"),JSON.stringify({identity,rows}));
  if(phase.startsWith("probe"))console.log(site,wind,draw,trial.terminal,trial.byMode,trial.early,trial.checks);
}
console.log(phase,index,rows.length);
