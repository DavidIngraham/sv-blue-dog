// Reconstruct a matched job and verify its input digest before a diagnostic replay.
import {gunzipSync, gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {readFileSync as read,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';

const [fleet,out]=process.argv.slice(2);
const hash=x=>createHash('sha256').update(x).digest('hex');
const file=name=>resolve(fleet,'sim',name);
const archive=read(new URL('yaw.json.gz',import.meta.url));
const {identity,grid,groups}=JSON.parse(gunzipSync(archive));
const bytes=read(resolve(out,'candidate.wasm'));
assert.equal(hash(bytes),identity.solver);
assert.equal(hash(read(file('engine.js'))),identity.engine);
assert.equal(hash(read(file('cartridge.json'))),grid.cartridge);
const d=JSON.parse(read(file('cartridge.json')));
const {engine}=await import(pathToFileURL(file('engine.js')));
const sim=await engine(await WebAssembly.compile(bytes));
const {fit:a,reach:q,feather,power,yaw}=grid,c=a.config;
export {groups,archive,hash,sim,out};
export function reconstruct(row){
  const j=structuredClone(d.jobs[row.site]);
  const s=j.scenario;
  const site=d.renderer.atlas.sites.find(v=>v.name===row.site);
  Object.assign(s,structuredClone(site.weather.Swell),{end:q.legM,wake_passage:false});
  s.wind[0]=row.windMps;
  const scale=1-feather.waveStepFraction*({between:0.75,near:0.5,smaller:1}[row.wind]??0);
  s.hs*=scale;
  s.jonswap.swell.hs*=scale;
  j.seed=row.seed;
  j.reach.policy.flow=s.current.slice(0,2);
  j.reach.region.target=[s.end,0];
  j.sea.stability={profile:{...d.stability,rollStiffnessNm:a.stiffness},source:'Diverse',
    staged:true,predictive:true,balance:true,power,reach:{leadS:q.leadS,offsetDeg:0},
    feather:{pressureSpeedMps:feather.pressureSpeedMps,steerageMps:feather.steerageMps},yaw};
  if(row.mode!=='yaw')delete j.sea.stability.yaw;
  if(row.mode==='direct')delete j.sea.stability.feather;
  Object.assign(j.sea,{installed:a.installed,spanM:a.installed.spanM,studyCells:a.cells});
  Object.assign(j.rig,{arm:c.arm,keelX:c.keelX,cgX:c.cg[0],mast:c.mast});
  Object.assign(j.section.installation,{mass:c.mass,cg:c.cg});
  j.worm.wingInertiaKgM2*=a.scale;
  j.integrated.fingerprint=c.loft.fingerprint;
  j.integrated.mastX=c.mast;
  const n=a.deck.innerM.length;
  j.integrated.panels=j.integrated.panels.map(([x,y,z,w],k)=>{
    const l=z-x, left=a.deck.centerM+((k%n)-n/2)*l, inner=a.deck.innerM[k%n];
    const width=w-y, low=y>0?inner:-inner-width;
    return [left,low,left+l,low+width];
  });
  j.reach.policy.draft=Math.max(j.reach.policy.draft,c.depth+d.batch.config.span);
  const input={...d.batch,config:{...d.batch.config,...c},jobs:[j]};
  assert.equal(hash(JSON.stringify(input)),row.input);
  return input;
}
