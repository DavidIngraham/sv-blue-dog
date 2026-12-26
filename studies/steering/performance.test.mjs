import test from "node:test";
import assert from "node:assert/strict";
import {Performance} from "./performance.mjs";

function recorder() {
  const score = new Performance({minimumMps:0.65, progress:{holdS:1, headingRad:0.23, heelRad:0.35}});
  let ms = 0;
  function sample(ticks, change={}) {
    for(let i=0; i<ticks; i++) {
      score.observe({
        command:{heading:-3.1}, yaw:3.1, water_relative_flu:[0.65], roll:-0.35,
        supervisor:{enabled:true}, stability:{restrained:false}, wind_fresh:true,
        estimate:{nav_valid:true}, ...change
      },ms,ms+100);
      ms += 100;
    }
  }
  return {sample, data:score.data};
}

test("heading wraps, enabled control needs speed, heel, heading and release together", () => {
  const {sample,data} = recorder();
  sample(10);
  sample(1,{yaw:0});
  sample(1,{roll:0.351});
  sample(1,{water_relative_flu:[0.649]});
  sample(1,{supervisor:{enabled:false}});
  sample(1,{stability:{restrained:true}});
  assert.equal(data.controlMs,1000);
  assert.equal(data.headingMs,1200);
  assert.equal(data.speedMs,1400);
  assert.equal(data.heelMs,1400);
  assert.equal(data.enabledMs,1300);
});

test("startup and subsecond losses do not invent recoveries", () => {
  const {sample,data} = recorder();
  const slow={water_relative_flu:[0.1]};
  sample(20,slow);
  sample(9);
  sample(10,slow);
  assert.equal(data.openRecoveryMs,null);
  assert.equal(data.acquiredMs,null);
  sample(10);
  assert.equal(data.acquiredMs,4900);
  sample(9,slow);
  sample(10);
  assert.deepEqual(data.recoveryMs,[]);
  sample(10,slow);
  sample(9);
  assert.equal(data.openRecoveryMs,1900);
  sample(2,slow);
  sample(10);
  assert.deepEqual(data.recoveryMs,[3100]);
  assert.equal(data.openRecoveryMs,null);
  sample(12,slow);
  assert.equal(data.openRecoveryMs,1200);
});

test("missing observations count independently after first valid sample", () => {
  const {sample,data} = recorder();
  const missing={wind_fresh:false,estimate:{nav_valid:false}};
  sample(8,missing);
  sample(1);
  sample(5,missing);
  sample(2,{wind_fresh:false});
  assert.equal(data.windGapMs,700);
  assert.equal(data.navGapMs,500);
});
