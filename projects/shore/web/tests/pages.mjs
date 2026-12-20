// Check the exact release tree from a non-root URL, or verify the deployed
// blog. The only requests are anonymous same-origin reads. Each trial uses
// a fresh browser context and releases its disposable journal on close.
import { createServer } from "node:http";
import { statSync, createReadStream, mkdirSync, writeFileSync } from "node:fs";
import { join, extname, resolve, sep } from "node:path";
import { chromium } from "../../../sailing/replay/node_modules/playwright-core/index.mjs";
import { createHash } from "node:crypto";
import { strict as assert } from "node:assert";

const source = process.argv[2] || "build/site";
const dest = process.argv[3] || "build/analysis/sea-trials/pages";
const mode = process.argv[4] || "quick";
const gatewayMode = mode.startsWith("gateway-");
const profiling = mode==="render" || mode==="render-3";
const watchOnly = mode === "watch";
const isolatedFleet = mode === "fleet" || gatewayMode;
const remote = /^https:\/\//.test(source);
const root = resolve(source);
const mount = "/sv-blue-dog/";
const hash = (data) => createHash("sha256").update(data).digest("hex");
const results = {};
mkdirSync(dest, { recursive: true });
const mime = { ".wasm":"application/wasm", ".mjs":"text/javascript",".js":"text/javascript",
  ".html":"text/html; charset=utf-8",".css":"text/css",".json":"application/json",
  ".svg":"image/svg+xml",".png":"image/png",".jpg":"image/jpeg",".gif":"image/gif",
};
let server;
async function serve() {
  if (remote) {
    const u = new URL(source);
    assert.equal(u.origin, "https://davidingraham.github.io");
    assert.equal(u.pathname, mount);
    return u;
  }
  server=createServer((req,res)=>{
    const path=new URL(req.url,"http://localhost").pathname;
    const missing=()=>{res.writeHead(404).end();};
    if (!path.startsWith(mount) || req.method !== "GET") return missing();
    const part=decodeURIComponent(path.slice(mount.length));
    const file=resolve(root,part+(path.endsWith("/")?"index.html":""));
    if (!file.startsWith(root+sep)) return missing();
    const st=statSync(file,{throwIfNoEntry:false});
    if (!st?.isFile()) return missing();
    res.writeHead(200,{"Content-Type":mime[extname(file)]||"application/octet-stream","Content-Length":st.size});
    createReadStream(file).pipe(res);
  });
  await new Promise(done=>server.listen(0,"127.0.0.1",done));
  return new URL("http://127.0.0.1:"+server.address().port+mount);
}
// A private, disposable worker with a distinct journal. It never operates on
// the demo shown to a visitor. Verify the transport sequence across a boot
// and a delayed batch, including an earlier reading arriving after a cutoff.
async function privateDelivery(page) {
  return page.evaluate(async () => {
    const session = crypto.randomUUID(), vessel_id = "sc01", config_id="SC-01-PV2-960";
    let worker;
    const ask=q=>new Promise((resolve,reject)=>{
      worker.onmessage=({data})=>data.error?reject(Error(data.error)):resolve(data.value);
      worker.onerror=reject;
      worker.postMessage({id:1,request:q});
    });
    const init=()=>{
      worker=new Worker("../station-worker.js",{type:"module"});
      return ask({op:"init",session,vessels:[{id:vessel_id,label:"SC-01"}]});
    };
    const check=(ok,msg)=>{if(!ok)throw Error(msg);};
    const q={op:"step",vessel_id,config_id,link:"LTE"};
    const read=async()=> (await ask({op:"snapshot",limit:10})).vessels[0];
    try {
      const {now}=await init();
      const service={v:1,profile:"science",qualified:false,observed_utc:now,
        commissioned_utc:now-259200,elapsed_s:259200,censored:true,due_utc:now+3600,
        scheduled:40,accepted:38,longest_miss:1,cause:"consumables",cost_minor:11400,currency:"USD"};
      const event=(epoch,seq,utc_s,value)=>({
        vessel_id,config_id,epoch,seq,utc_s,kind:"status",schema:"blue.status.v1",
        source_id:"private-fixture",clock_id:"fixture-utc",
        payload:{mode:"test",datum:"WGS84",position_valid:true,lat_deg:45.706,lon_deg:-121.4,heading_deg:90,speed_mps:2,service:value},
      });
      const queued=await ask({...q,link:"Offline",events:[event(1,2,now,service),event(1,1,now-1,null)]});
      check(queued.status.queued===2 && !(await read()).status, "Undelivered state leak");
      worker.terminate();
      await init();
      const resumed=await ask({...q,restart:true});
      const first=await read();
      check(resumed.status.queued===0 && first.status.seq===2 &&
        first.status.payload.service?.accepted===38 && first.history.length===2,
        "Private status did not survive checkpoint and replay");
      const publicData=await ask({op:"public"});
      check(publicData.tracks.length===2, "Missing public fixture positions");
      check(!/service|cost_minor|cause|commissioned_utc/.test(JSON.stringify(publicData)),
        "Public projection contains private service telemetry");
      const utc=(await ask({op:"snapshot"})).now;
      await ask({...q,events:[event(2,1,utc,null)]});
      const second=await read();
      check(second.status.epoch===2 && !second.status.payload.service,"Superseded forecast carried forward");
      const malformed=[{...service,elapsed_s:2},{...service,longest_miss:0},{...service,profile:"platform"}];
      for (const value of malformed) {
        let rejected=false;
        try { await ask({...q,events:[event(2,2,utc,value)]}); } catch { rejected=true; }
        check(rejected,"Accepted impossible private service status");
      }
      return {queued:queued.status.queued,restored:first.history.length,public_tracks:publicData.tracks.length,rejected:malformed.length};
    } finally { worker?.terminate(); }
  });
}
const browser=await chromium.launch({channel:process.env.BLUE_BROWSER || "chrome",args:["--enable-unsafe-swiftshader"]});
try {
  const site=await serve();
  let check;
  if (remote) assert(!watchOnly && !isolatedFleet && !profiling);
  if (!watchOnly && !isolatedFleet) {
    const context = await browser.newContext({ serviceWorkers: "block" });
    const response=await context.request.get(new URL("build.json",site).href);
    assert(response.ok());
    const {revision,demonstrations}=await response.json();
    check=demonstrations;
    if (!remote && !profiling) {
      const {exteriorCheck} = await import("./display.mjs");
      results.exterior = await exteriorCheck(join(root, "fleet", "sim"));
    }
    if (process.env.BLUE_REVISION) assert.equal(revision, process.env.BLUE_REVISION);
    results.revision=revision;
    for (const key of ["watch","fleet"]) {
      const manifest = await context.request.get(new URL(key+"/SHA256SUMS",site).href);
      assert(manifest.ok());
      assert.equal(hash(await manifest.body()),check[key]);
    }
    const home=await context.newPage();
    await home.goto(site.href);
    for (const url of ["watch/","fleet/?boats=3","fleet/?boats=3&profile=platform","sail.html","solar.html"]) {
      const link=home.locator('a[href="'+url+'"]').first();
      assert(await link.isVisible(), url);
      assert.equal(await link.evaluate(a=>a.href), new URL(url,site).href);
    }
    if (mode === "full") {
      const mobile = await browser.newContext({
        viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"block"
      });
      const index=await mobile.newPage();
      await index.goto(site.href);
      await index.evaluate(()=>document.fonts.ready);
      const over=await index.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
      assert(over<=1,"Mobile blog overflow "+over);
      const option=index.locator('a[href="fleet/?boats=3&profile=platform"]').first();
      await option.focus();
      await option.evaluate(el=>el.scrollIntoView({behavior:"instant",block:"center"}));
      await index.waitForTimeout(300);
      const below = await index.evaluate(() => {
        return Array.from(document.querySelectorAll("p,li,tr,h2,h3")).filter(el=>{
          const r=el.getBoundingClientRect();
          return r.height>0 && r.bottom>innerHeight*.77 && r.top<innerHeight;
        }).length;
      });
      assert(below>0,"No visible article content at the foot of the phone viewport");
      await index.screenshot({path:join(dest,"blog-phone.png")});
      await index.keyboard.press("Enter");
      await index.waitForURL(u=>u.pathname.startsWith(new URL("fleet/",site).pathname)&&u.searchParams.get("profile")==="platform",{waitUntil:"commit"});
      await mobile.close();
    }
    await context.close();
  }
  const samples = mode==="render-3" ? ["3"] : ["3","6","12"];
  for (const trial of profiling?samples:gatewayMode?[mode.split("-")[1]]:isolatedFleet?["3","3-platform"]:watchOnly?["watch","watch-phone","watch-narrow"]:mode==="quick"?["watch","3","3-platform"]:["watch","watch-phone","watch-narrow","3","3-phone","3-platform","3-platform-phone","6","12","12-phone"]) {
    const phone=trial.endsWith("-phone")||trial.endsWith("-narrow"),watch=trial.startsWith("watch"),count=parseInt(trial);
    const context=await browser.newContext({viewport:phone?{width:trial.endsWith("-narrow")?320:390,height:844}:{width:1560,height:960},
      isMobile:phone,hasTouch:phone,serviceWorkers:"block",acceptDownloads:true});
    const bad=[],seen=[];
    const platform=trial.startsWith("3-platform");
    const prefix=watch?(watchOnly?"":"watch/"):"fleet/";
    const path=new URL(prefix,site).pathname;
    await context.route("**/*",async route=>{
      const req=route.request(), address=new URL(req.url());
      if(!["http:","https:"].includes(address.protocol))return route.continue();
      if(address.origin!==site.origin||!address.pathname.startsWith(path)||req.method()!=="GET"||
         /\/(api|session|events|commands|private)\//.test(address.pathname) ||
          (watch&&/\/(ops|sim|station|fleet|blue_station|pose)([\/.\-]|$)/.test(address.pathname))) {
        bad.push("Unexpected request "+address.href);
        return route.abort();
      }
      seen.push(address.pathname);
      return route.continue();
    });
    const p=await context.newPage();
    p.on("pageerror",error=>bad.push(error.message));
    p.on("console",line=>{if(/Refused to .*policy|violates the following Content Security Policy/i.test(line.text()))bad.push(line.text())});
    p.on("response",response=>{
      if(response.status()>=400)bad.push([response.status(),response.url()]);
      if(response.url().endsWith(".wasm")&& !response.headers()["content-type"]?.startsWith("application/wasm"))
        bad.push("WebAssembly MIME");
    });
    const started=performance.now();
    const url=new URL(prefix,site);
    if (!watch && (count !== 3 || phone)) url.searchParams.set("boats",count);
    if (platform) url.searchParams.set("profile","platform");
    await p.goto(url.href, {waitUntil:"domcontentloaded"});
    async function shot(name) {
      await p.screenshot({path:join(dest,name+".png")});
    }
    try{
      if(watch){
        await p.locator("#traffic[data-cesium][data-points]").waitFor({timeout:40000});
        const ready=performance.now()-started;
        assert.equal(await p.locator('form, input[type=password], a[href*="ops/"]').count(),0);
        assert.equal(await p.locator(".choose option").count(),3);
        assert((await p.locator(".plot circle").count())>=3);
        assert(await p.locator(".lead .badge").isVisible());
        assert((await p.locator("#data + p").innerText()).includes("Dry calm"));
        assert(!await p.locator(".map-error").isVisible());
        await p.locator(".choose").selectOption("sc02");
        await p.locator(".play").focus();
        await p.keyboard.press("Space");
        await p.waitForFunction(()=>document.querySelector(".play").textContent==="Pause");
        await p.waitForTimeout(650);
        await shot(trial);
        await p.locator(".follow").click();
        await p.locator(".tilt").click();
        await p.waitForTimeout(600);
        await p.locator(".play").click();
        assert.match(await p.locator(".traffic-status").innerText(),/sc-?02/i);
        await shot(trial+"-follow");
        await p.locator(".return").click();
        const label=await p.locator(".instant .state").innerText();
        assert.equal(label,"Recorded");
        await p.locator("#science-boat").selectOption("sc02");
        const file=p.waitForEvent("download");
        await p.getByRole("button",{name:"Download CSV"}).click();
        let csv="";
        for await(const block of await (await file).createReadStream())csv+=block.toString("utf8");
        assert(csv.includes("wind_speed")&&csv.includes("sc02")&&!csv.includes("sc03"));
        assert(!/pose|service|config_id|epoch|virtual-bench|auth|command|device/.test(csv));
        const states = await p.evaluate(()=>({ls:localStorage.length,ss:sessionStorage.length}));
        assert.deepEqual(states,{ls:0,ss:0});
        results[trial]={ready_ms:Math.round(ready),requests:seen.length,rows:csv.trim().split("\n").length-1};
      } else {
        await p.waitForFunction(()=>Number(document.querySelector("#preview")?.dataset.clock)>7,undefined,{timeout:60000});
        const ready=performance.now()-started;
        const read=()=>p.evaluate(async()=>{
          const {fleet}=await import("../station.js");
          const state=await fleet({op:"snapshot",limit:2});
          return state.vessels.map(v=>({id:v.id,ms:v.status?.payload.pose?.ms,trial:v.status?.payload.trial_s,config:v.status?.config_id,profile:v.status?.payload?.service?.profile}));
        });
        await p.waitForFunction(async n=>{
          const station = await import("../station.js");
          const {vessels}=await station.fleet({op:"snapshot",limit:2});
          return vessels.length===n && vessels.every(v=>v.status?.payload?.pose?.ms>0);
        },count,{timeout:45000});
        const timer=()=>p.evaluate(()=>Number(document.querySelector("#preview canvas")?.dataset.ns)/1e9);
        let first=await read();
        assert.equal(first.length,count);
        assert.equal(new Set(first.map(v=>v.id)).size,count);
        assert.equal(await p.locator("input[type=password]").count(),0);
        assert(seen.some(url=>url.endsWith("/blue_station.wasm")));
        assert(seen.some(url=>url.endsWith("/sim/cartridge.json")));
        const expected=platform?"SC-01-PV2-960-BLANK":"SC-01-PV2-960";
        assert(first.every(v=>v.config===expected && v.profile===(platform?"platform":"science")), JSON.stringify(first));
        await p.waitForFunction(model=>globalThis.poseGeometry?.model===model,expected);
        assert.equal(await p.locator("#lab").count(),platform?0:1);
        if(platform) {
          assert(seen.some(u=>u.endsWith("/sim/platform.json")));
          assert(seen.some(u=>u.endsWith("/pose-platform.js")));
          const summary=await p.evaluate(async()=>(await import("../station.js")).fleet({op:"summary"}));
          assert.equal(summary.total,0);
          await p.locator("#service-toggle").filter({hasText:"No lab"}).waitFor({state:"attached"});
        } else {
          assert(!seen.some(u=>u.endsWith("/sim/platform.json")||u.endsWith("/pose-platform.js")));
          if(!remote && !gatewayMode && !profiling && trial==="3") results.private=await privateDelivery(p);
        }
        await context.setOffline(true);
        if (profiling) {
          const {pace}=await import("./display.mjs");
          results[trial]=await pace(p,count,shot);
          assert.deepEqual(bad,[]);
          assert.equal((await context.cookies()).length,0);
          continue;
        }
        if (!gatewayMode) {
          const active=p.locator("#truth-model");
          await active.filter({hasText:"Dry calm · W1G compensated"}).waitFor({state:"attached"});
          assert.match(await active.getAttribute("data-tip"),/raw disagreement/);
        }
        if (gatewayMode) {
          const {gateway}=await import("./gateway-browser.mjs");
          await gateway(p,dest,count);
          assert.deepEqual(bad,[]);
          assert.equal((await context.cookies()).length,0);
          continue;
        }
        first=await read();
        const t0=await timer();
        const begin=performance.now();
        await p.waitForTimeout(mode==="quick"||isolatedFleet?3500:9500);
        const end=await read(),t1=await timer();
        const seconds=(performance.now()-begin)/1000;
        assert.equal(end.length,count);
        assert(end.every(v=>v.config===expected),JSON.stringify(end));
        const ratios=end.map((v,i)=>Math.round(100*(v.trial-first[i].trial)/seconds)/100);
        assert(end.every(v=>Number.isFinite(v.ms)),JSON.stringify(end));
        assert(ratios.every(v=>v>0),JSON.stringify({first,end,ratios}));
        await shot(trial+"-fleet");
        const shown=await p.locator("#truth-data").textContent();
        if (mode==="full" && trial==="3-platform") {
          const model = p.locator("#truth-model");
          await p.locator('[data-weather="Light"]').click();
          assert.match(await model.innerText(), /^Dry calm/);
          await p.locator('[data-weather="Dry calm"]').click();
          await p.mouse.move(3, 3);
          await p.locator("#sim-status").focus();
          await p.keyboard.press("Tab");
          assert(await model.evaluate(el => el.matches(":focus-visible")));
          await p.locator("#hint").filter({hasText:"raw disagreement"}).waitFor();
          await shot("3-platform-model");
          await p.keyboard.press("Escape");
          const split = p.locator("#sim-grip");
          const span = () => p.locator("#simulation").evaluate(el=>el.offsetWidth);
          const original = await span();
          await split.focus();
          await p.keyboard.press("ArrowLeft");
          assert.equal(await span(),original+10);
          await p.keyboard.press("ArrowRight");
          assert.equal(await span(),original);
          await p.locator("#cursor").focus();
          for(let i=0;i<5;i++) await p.keyboard.press("ArrowLeft");
          await p.locator(".rx-mode").filter({hasText:"Replay"}).waitFor();
          assert(await p.locator("#inspect [data-act=loiter]").isDisabled());
          await p.locator("#latest").click();
          await p.locator(".rx-mode").filter({hasText:"Sim"}).waitFor();
          await p.setViewportSize({width:1120,height:790});
          await p.waitForTimeout(300);
          const center = await p.locator("#chart").boundingBox();
          assert(center?.width>185 && center.height>250,"Chart lost while resizing");
          await shot("3-platform-narrow");
        }
        if (mode === "full" && trial==="3-platform-phone") {
          const tap=async selector=>p.locator(selector).first().tap();
          await tap("[data-view=ops]");
          await tap("#layout");
          await tap("#panels [data-hide=inspect]");
          await p.locator("#inspect .rx-heave").waitFor();
          await p.locator("#service-toggle").filter({hasText:"No lab"}).waitFor();
          await p.locator("#service-toggle").tap();
          await shot("3-platform-phone-operations");
          await tap("[data-view=sim]");
          await p.locator("#simulation").waitFor();
          assert((await p.locator("#chart").boundingBox())?.height>160);
        }
        if (mode === "full" && phone && !platform) {
          const model = await p.locator("#truth-model").boundingBox();
          const visible = await p.locator("#sim-body").boundingBox();
          assert(model && visible && model.y < visible.y + visible.height - 9,
            "Active weather is missing on phone");
          await p.locator("#layout").tap();
          await p.locator('#panels [data-hide="fleet"]').tap();
          const rows=p.locator("#manifest .member");
          assert.equal(await rows.count(),count);
          const suffix=String(count).padStart(2,"0"), id="sc"+suffix;
          const last=p.locator('#manifest [data-vessel="'+id+'"]');
          await last.scrollIntoViewIfNeeded();
          await shot(trial+"-list");
          await last.tap();
          await p.locator('#received-vessel[data-vessel="'+id+'"]:not([data-frame=""])').waitFor();
          assert(await p.locator("#simulation").isHidden());
          await shot(trial+"-focus");
          await p.locator('[data-view="sim"]').tap();
          await p.locator("#sim-status b").filter({hasText:"SC-"+suffix}).waitFor();
          assert((await p.locator("#chart").boundingBox())?.height>160);
        }
        const rate=(t1-t0)/seconds;
        assert(rate>0.1 && rate<1.5, "Solver clock did not advance as expected");
        results[trial]={ready_ms:Math.round(ready),requests:seen.length,seconds,rate,ratios,shown,profile:first[0].profile,configuration:expected};
      }
      const width=await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
      assert(width<=1,"Overflow "+width);
      assert.deepEqual(bad,[]);
      assert.equal((await context.cookies()).length,0);
      console.log(trial,results[trial]);
    } catch (e) {
      await shot(trial+"-error");
      console.error(bad, (await p.locator("body").innerText()).slice(0,420));
      throw e;
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
  server?.close();
  writeFileSync(join(dest,"browser.json"),JSON.stringify(results,null,2)+"\n");
}
