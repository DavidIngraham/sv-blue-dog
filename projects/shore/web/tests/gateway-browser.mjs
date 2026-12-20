// Timed display probe for disposable software stations only. The simulation
// dock supplies aggregate diagnostics. All age, path and task assertions come
// through the same received view as the operator. No solver-state query.
import assert from "node:assert/strict";
import {writeFileSync} from "node:fs";
import {join} from "node:path";

export async function gateway(page, dest, n, seconds=34) {
  const actor=(selector)=>page.locator(selector).first();
  const press=async s=>actor(s).click({timeout:15000});
  const info=async()=>page.evaluate(async()=>{
    const {fleet}=await import(new URL("../station.js",document.querySelector('script[src$="ops/entry.js"]').src).href);
    const report=await fleet({op:"snapshot",limit:3});
    const radio=document.querySelector("#shared-radio").dataset;
    return {
      at:report.at, used:Number(radio.used), total:Number(radio.total),
      queue:Number(radio.queued), count:Number(radio.count), retry:Number(radio.retry),
      visible:document.querySelector("#fleet-fresh").innerText,
      boats:report.vessels.map(b=>({
        id:b.id,age:b.status?report.at-b.status.utc_s:null,
        path:b.status?.payload.path, seq:b.status?.seq,
        mode:b.status?.payload.mode,goal:b.status?.payload.goal_state,
        cmd:b.tasks.find(t=>t.metadata.command==="hold" ||
          (t.metadata.command==="mode" && t.metadata.args.mode==="hold"))?.state
      })),
    };
  });
  const trial=`gateway-${n}`;
  await actor("#preview[data-clock]").waitFor();
  await actor('#received-vessel[data-frame]:not([data-frame=""])').waitFor();
  await press('[data-toggle="bench"][aria-pressed=false]');
  await actor('[data-toggle="bench"][aria-pressed=true]').waitFor();
  await press('[data-run="challenge"]');
  await actor(`#shared-radio[data-count="${n}"]`).waitFor();
  await actor('#shared-radio:not([data-total=""])').waitFor();
  // Signed HOLD, reviewed using the same binding path as an ordinary order.
  const issued=performance.now();
  await press("#inspect [data-act=controls]");
  await press("[data-order=hold]");
  await press("#inspect [data-act=review]");
  await actor("#inspect [data-act=dispatch]").waitFor();
  const confirm=actor("#inspect [data-act=dispatch]");
  if (await confirm.isDisabled()) await press("button[data-target=sc01]");
  await confirm.click();
  const rows=[];
  let settled;
  do {
    const s=await info();
    rows.push(s);
    assert.equal(s.count,n);
    assert.equal(s.boats.length,n);
    assert(s.used>=0 && s.used<=1536,JSON.stringify(s));
    const t=s.boats.find(v=>v.id==="sc01");
    if (!settled && t.cmd==="applied") settled=Math.round(performance.now()-issued);
    await page.waitForTimeout(1000);
  } while(performance.now()-issued < seconds*1000);
  const last=rows.at(-1);
  const reached=last.boats.filter(b=>b.path==="LoRa").length;
  const age=rows.flatMap(r=>r.boats.map(v=>v.age));
  const summary={
    ships:n, reached, observed:rows.length, command_applied_after_ms:settled,
    peak_age_s:Math.max(...age), above_30s:age.filter(t=>t>30).length,
    above_120s:age.filter(t=>t>120).length, peak_queue:Math.max(...rows.map(r=>r.queue)),
    windows:[...new Set(rows.map(r=>r.retry))].length,
    used_bytes:last.total,
  };
  writeFileSync(join(dest,trial+".json"),JSON.stringify({summary,rows},null,2)+"\n");
  console.log(summary);
  await page.screenshot({path:join(dest,trial+".png")});
  assert(settled,"No applied signed HOLD within observed window");
  await actor("#inspect [data-receipt=sc01]").filter({hasText:"applied"}).waitFor();
  assert(last.total>0 && summary.windows>=2);
  assert(last.total<=1536*(summary.windows+1),JSON.stringify(summary));
  assert.equal(reached,n,"Check whether a vessel was starved or stopped collecting");
  assert(age.every(t=>Number.isFinite(t)&&t>=0));
  await press('[data-run="challenge"]');
  await actor('#preview[data-path="LTE"]').waitFor();
  await page.waitForFunction(async()=>{
    const {fleet}=await import(new URL("../station.js",document.querySelector('script[src$="ops/entry.js"]').src).href);
    const {vessels}=await fleet({op:"snapshot",limit:1});
    return vessels.every(v=>v.status?.payload.path==="LTE");
  },undefined,{timeout:20000});
}
