// Follow up the one newly passing height on draws 621 and 734.
// Reconstruct each original job by digest, scaling only the two wave heights.
import {groups,archive,hash,sim,out,reconstruct} from './yaw_fixture.mjs';
import {readFileSync as read,writeFileSync} from 'node:fs';
import {gzipSync,gunzipSync} from 'node:zlib';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';

const [index,count]=process.argv.slice(4).map(Number);
const identity={archive:hash(archive),fixture:hash(read(new URL('yaw_fixture.mjs',import.meta.url))),
  run:hash(read(new URL(import.meta.url)))};
const batch=groups.fresh.swell;
const {grid}=JSON.parse(gunzipSync(archive));
assert.equal(batch.length,36);
if(!count){
  const rows=[];
  for(let i=0;i<index;i++){
    const a=JSON.parse(read(resolve(out,'confirm-'+i+'.json')));
    assert.deepEqual(a.identity,identity);
    rows.push(...a.rows);
  }
  assert.equal(rows.length,batch.length);
  for(const r of groups.fresh.swell){
    const matches=rows.filter(t=>t.mode===r.mode&&t.site===r.site&&t.draw===r.draw&&t.seed===r.seed);
    assert.equal(matches.length,1);
    assert(!matches[0].trip);
  }
  writeFileSync(new URL('yaw_confirm.json.gz',import.meta.url),gzipSync(JSON.stringify({identity,rows})));
  for(const m of ['direct','continuous','yaw']){
    console.log(m,[621,734].map(d=>rows.filter(r=>r.mode===m&&r.draw===d&&r.terminal==='finish').length));
  }
}else{
  const rows=[];
  for(const [i,row] of batch.entries()){
    if(i%count!==index)continue;
    const input=reconstruct(row);
    const {site,mode,seed,draw}=row;
    const j=input.jobs[0], s=j.scenario;
    const scale=1-0.75*grid.feather.waveStepFraction;
    s.hs*=scale;
    s.jonswap.swell.hs*=scale;
    const hsM=Math.hypot(s.hs,s.jonswap.swell.hs);
    assert.equal(hsM,groups.screen.between.find(t=>t.site===site&&t.mode==='yaw').hsM);
    const digest=hash(JSON.stringify(input));
    assert(sim.preview(input).permitted);
    sim.start(input);
    for(let t=0;t<=j.scenario.seconds*1000;t+=100){
      const {frame:f,metrics}=sim.advance(t);
      const stop=metrics?.terminal??(f.supervisor.abort!=='None'?f.supervisor.abort:f.supervisor.lost?'Lost':null);
      if(stop||t===j.scenario.seconds*1000){
        rows.push({input:digest,site,mode,draw,hsM,seed,terminal:stop??'Limit',
          ms:f.ns/1e6,east:f.p[0],trip:f.integrated.trip});
        break;
      }
    }
  }
  writeFileSync(resolve(out,'confirm-'+index+'.json'),JSON.stringify({identity,rows}));
}
