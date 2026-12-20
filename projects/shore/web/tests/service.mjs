// Synthetic payloads here are private regression inputs, never demo telemetry.
import { test } from "node:test";
import assert from "node:assert/strict";
import { serviceCard, serviceStatus } from "../ops/service.js";

const now = 1800000000;
const report = {
  v: 1, profile: "science", qualified: false, observed_utc: now,
  commissioned_utc: now-72*3600, elapsed_s: 72*3600, due_utc: now+3600,
  cause:"consumables", censored:true,
  scheduled:40, accepted:38, longest_miss:1, remote_s:180, onsite_s:0,
  unscheduled:0, visit_s:1200,cost_minor:11400,currency:"USD",
};
const make=(q={}, fields={})=>({
  id:"sc01",
  sample:{
    utc_s: now, schema:"blue.status.v1",kind:"status",vessel_id:"sc01",
    config_id:"SC-01-PV2-960", payload:{ service:{...report,...q} },...fields,
  },
});
const live={connected:true,replay:false};
const read = (v,t=now) => serviceStatus(v,t,live);

test("forecast, observed lower bound, coverage and cost use a single private receipt",()=>{
  const r=read(make());
  assert.equal(r.label,"Est. 1h · consumables");
  assert.equal(r.elapsed,"3d 0h 0m");
  assert.equal(r.coverage,"38/40 · 95%");
  assert.match(r.cost,/USD\s+3\.00/);
  assert.equal(r.end,"Through last report");
  assert.equal(r.cause,"Consumables");
  assert.equal(r.unscheduled,0);
  assert(read(make(),now+120).due);
  assert(!read(make(),now+121).due);
  assert(!read(make(),now-1).due);
  const html=serviceCard(make(),now,live,true);
  assert(html.includes("Unqualified") && html.includes("Cost / accepted"));
});

test("never inherit a service clock, cause, deadline or credit across a report gap or vessel change",()=>{
  for(const v of [
    make({}, {payload:{}}),
    make({}, {vessel_id:"sc02"}),
    make({}, {schema:"blue.science.v1"}),
    make({observed_utc:now-121}),
    make({observed_utc:now+1}),
    make({qualified:true}),
    {...make(),stale:true},
  ]) {
    const info=read(v);
    assert(!info.current && !info.due && !info.coverage && !info.cause);
    assert(!serviceCard(v,now,live,true).includes("Consumables"));
  }
  assert(!serviceStatus(make(),now,{connected:false}).due);
  assert(!serviceStatus(make(),now,{...live,replay:true}).due);
  for(const field of [{trial_ended:true},{recovery:true},{emergency:true},{heartbeat_utc:now+1}]){
    assert(!read(make({}, {payload:{service:report,...field}}),now+2).due);
  }
});

test("unknown timing, unmatched denominators and no-lab payloads confer no science",()=>{
  for(const change of [{commissioned_utc:null},{elapsed_s:null},{elapsed_s:7},{cause:"unknown"},{censored:false},{due_utc:null},{longest_miss:null},{scheduled:0},{scheduled:12},{longest_miss:0}])
    assert(!read(make(change)).due);
  assert.equal(read(make({accepted:0})).cost,"—");
  assert.equal(read(make({currency:"zzz"})).cost,"—");
  const profile={profile:"platform"};
  const v=make(profile,{config_id:"SC-01-PV2-960-BLANK"});
  const r=read(v);
  assert(!r.due && !r.coverage && !r.consecutive);
  assert.equal(r.label,"No lab");
  assert(!read(make({}, { config_id:v.sample.config_id })).current);
  assert(!serviceCard(v,now,live,true).includes("Windows"));
});
