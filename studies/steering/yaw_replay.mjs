// Replay only fresh yaw-pilot stale stops, checking the exact original job and outcome.
// Retain the final two seconds so sensor expiry can be distinguished from loss of headway.
import {groups,archive,hash,sim,reconstruct} from './yaw_fixture.mjs';
import {gzipSync} from 'node:zlib';
import {readFileSync as read,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const stops=[];
for(const row of Object.values(groups.fresh).flat()){
  if(row.mode!=='yaw'||row.terminal!=='Stale')continue;
  const input=reconstruct(row);
  assert(sim.preview(input).permitted);
  sim.start(input);
  const history=[];
  for(let ms=0;ms<=row.ms;ms+=100){
    const {frame:f,metrics}=sim.advance(ms);
    if(ms<row.ms-2000)continue;
    history.push({ms,windFresh:f.wind_fresh,wind:f.wind_solution,load:f.wind_load,
      reason:f.geography.reason,rollDeg:f.roll*180/Math.PI,surge:f.water_relative_flu[0],
      enabled:f.supervisor.enabled,mode:f.command.mode,forecast:f.stability.forecast?.yaw_plan});
    if(ms===row.ms){
      assert.equal(metrics?.terminal??f.supervisor.abort,row.terminal);
      assert.equal(f.ns/1e6,row.ms);
      assert.equal(f.p[0],row.east);
      stops.push({input:row.input,wind:row.wind,draw:row.draw,site:row.site,history});
      console.log(row.wind,row.site,row.draw,ms,f.wind_fresh,f.geography.reason,f.wind_load?.tilt_clear);
    }
  }
}
assert.equal(stops.length,Object.values(groups.fresh).flat().filter(r=>r.mode==='yaw'&&r.terminal==='Stale').length);
writeFileSync(new URL('yaw_stops.json.gz',import.meta.url),gzipSync(JSON.stringify({
  archive:hash(archive),fixture:hash(read(new URL('yaw_fixture.mjs',import.meta.url))),replay:hash(read(new URL(import.meta.url))),stops
})));
