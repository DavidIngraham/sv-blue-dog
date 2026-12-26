// Exercise a real, disposable production-profile Rust station, never an operator
// volume. Run from the checkout root with the executable path as argument.
// A packaged executable uses only its own web/Cesium/geography directories.
// On Windows, an absolute Linux executable path starts the source checkout
// via the same disposable WSL helper as fleet.mjs. The optional third
// argument selects a Linux or repo-relative geography directory.
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { once } from "node:events";
import { createInterface } from "node:readline";
import { randomBytes } from "node:crypto";
import { existsSync, mkdtempSync, rmSync, mkdirSync } from "node:fs";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { setTimeout as wait } from "node:timers/promises";
import { chromium } from "../../../simulation/replay/node_modules/playwright-core/index.mjs";
import { publicFile, readOnly, download, terrainVisible } from "../../web/tests/watch-public.mjs";

assert(process.argv[2], "node projects/shore/backend/tests/hosted.mjs /path/to/blue-shore [report directory]");
const wsl = process.platform === "win32" && process.argv[2].startsWith("/");
const exe = wsl ? process.argv[2] : resolve(process.argv[2]);
const bundle = dirname(exe);
const packaged = !wsl && existsSync(join(bundle, "SHA256SUMS"));
const web = packaged ? join(bundle, "web") : resolve("projects/shore/web");
const out = resolve(process.argv[3] ?? "build/analysis/shore/hosted");
mkdirSync(out, { recursive: true });
const local = "127.0.0.1";
const password = randomBytes(32).toString("hex");
let service, browser, origin, volume;

async function localStation() {
  const sock = createServer().listen(0, local);
  await once(sock, "listening");
  const addr = local + ":" + sock.address().port;
  sock.close();
  await once(sock, "close");
  origin = "http://" + addr;
  volume = mkdtempSync(join(tmpdir(), "blue-watch-"));
  const data = ["--data", join(volume, "station")];
  execFileSync(exe, ["init", ...data, "--admin", "owner", "--password-stdin"], { input: password + "\n" });
  const args = ["serve", ...data, "--listen", addr, "--http-local", "--web", web,
    "--brand", resolve(packaged ? bundle : ".", "brand")];
  if (packaged) args.push("--cesium", join(bundle, "cesium"), "--geography", join(bundle, "geography"));
  service = spawn(exe, args, { stdio: ["ignore","ignore","inherit"] });
}

async function wslStation() {
  service = spawn("wsl.exe", ["-d", "Ubuntu-24.04", "--", "python3",
    "projects/shore/web/tests/serve.py"], {stdio:["pipe","pipe","inherit"]});
  const lines = createInterface({input:service.stdout});
  const geography = (process.argv[4] || "build/analysis/shore/geography").replaceAll("\\","/");
  service.stdin.write(JSON.stringify({password, binary:exe, private:true, geography}) + "\n");
  const port = await Promise.race([
    once(lines,"line").then(([value]) => Number(value)),
    once(service,"exit").then(() => {throw Error("WSL station exited during startup");}),
  ]);
  lines.close();
  assert(Number.isInteger(port) && port>0 && port<=65535, "invalid WSL port");
  origin = "http://" + local + ":" + port;
}

async function start() {
  await (wsl ? wslStation() : localStation());
  for (let i = 0; i < 100; i++) {
    assert.equal(service.exitCode, null, "Rust station stopped during startup");
    try {
      const response = await fetch(origin + "/api/v1/public/tracks");
      assert(response.ok);
      assert.equal(response.headers.get("x-blue-terrain"), packaged || wsl ? "1" : "0");
      assert.deepEqual((await response.json()).tracks, []);
      return;
    } catch (e) {
      if (e.cause?.code !== "ECONNREFUSED") throw e;
      await wait(100);
    }
  }
  throw Error("station did not bind");
}

async function call(context, path, data, headers = {}, method = "POST", expected = 200) {
  const response = await context.request.fetch(origin + "/api/v1/" + path, { method, headers, data });
  assert.equal(response.status(), expected, method + " " + path);
  return expected === 200 ? response.json() : null;
}

async function watch(context, path) {
  const page = await context.newPage();
  const failures = [], paths = [];
  await page.route("**/*", async route => {
    const req = route.request();
    const url = new URL(req.url());
    if (!["http:","https:"].includes(url.protocol)) return route.continue();
    if (url.origin !== origin || req.method() !== "GET" || !publicFile(url.pathname.slice(1), true)) {
      failures.push("Unexpected request: " + url.pathname);
      return route.abort();
    }
    if (url.pathname.startsWith("/api/")) {
      const h = await req.allHeaders();
      if (h.authorization || h.cookie || h["x-csrf-token"]) failures.push("Credential on public request");
    }
    paths.push(url.pathname);
    await route.continue();
  });
  page.on("pageerror", e => failures.push(e.message));
  page.on("response", res => {
    if (res.status() >= 400) failures.push(res.status() + " " + new URL(res.url()).pathname);
  });
  const response = await page.goto(origin + path, { waitUntil:"domcontentloaded" });
  assert.equal(response.status(), 200);
  assert.equal(response.headers()["cache-control"], "no-store");
  assert.match(response.headers()["content-security-policy"], /connect-src 'self';/);
  await readOnly(page, "hosted");
  assert.equal(await page.locator("#open-simulator, #open-ops").count(), 0);
  const check = () => {
    assert.deepEqual(failures, []);
    for (const asset of ["/ops/entry.js","/ops/watch.js","/api/v1/public/science","/api/v1/public/tracks"])
      assert(paths.includes(asset), asset);
  };
  return { page, check };
}

async function run() {
  browser = await chromium.launch({channel:process.env.BLUE_BROWSER || "chrome", executablePath:process.env.BLUE_CHROMIUM, args:["--enable-unsafe-swiftshader"]});
  const guest = await browser.newContext({serviceWorkers:"block", viewport:{width:1560,height:960}});
  const owner = await browser.newContext({serviceWorkers:"block"});
  const tx = await browser.newContext({serviceWorkers:"block"});
  const {page,check} = await watch(guest, "/?mode=sim&boats=3&experiment=solar#Commands");
  const points = n => page.locator('#station[data-points="' + n + '"]').waitFor({state:"attached", timeout:18000});
  await points(0);
  assert.equal(await page.locator("#manifest .member").count(), 0);
  await page.screenshot({path:join(out,"hosted-empty.png")});
  for (const path of ["/sim/", "/sim/engine.js", "/sim/cartridge.json", "/sim/experiments.js",
    "/public.js", "/map.js", "/recording.json", "/station-worker.js", "/blue_station.wasm",
    "/ops/private.js", "/ops/simulator.js", "/web/ops/index.html", "/tests/pages.mjs", "/ops/entry.js.map",
    "/geography/traffic.json", "/api/v1/sim/step"])
    assert.equal((await guest.request.get(origin+path)).status(), 404, path);
  for (const path of ["events","session","tasks","vessels","devices","audit","device/tasks"])
    await call(guest,path,undefined,{},"GET",401);
  await call(guest,"fleet",{op:"review",command:"hold",targets:["sc01"]},{},"POST",401);
  const login = await guest.newPage();
  await login.goto(origin + "/ops/?view=watch");
  await login.locator('input[type="password"]').waitFor();
  assert.equal(await login.locator('#station[data-view="public"]').count(),0);
  await login.close();
  const user = await call(owner,"session",{username:wsl ? "reviewer" : "owner",password});
  assert.equal(user.demo,false);
  const csrf = {"X-CSRF-Token":user.csrf};
  const vessel_id="sc01", source_id="vc1";
  await call(owner,"vessels",{vessel_id,label:"private-roster-name"},csrf);
  const field = await owner.newPage();
  const leaks = [];
  field.on("request", req => {
    const path = new URL(req.url()).pathname;
    if (path === "/ops/simulator.js" || path.startsWith("/sim/") || path.startsWith("/api/v1/sim/"))
      leaks.push(path);
  });
  field.on("pageerror", e => leaks.push(e.message));
  await field.goto(origin + "/ops/?mode=sim&profile=platform&experiment=solar&boats=3#Simulation");
  await field.locator("#station #top").waitFor();
  await field.locator("#manifest .member").first().waitFor();
  assert.equal(await field.locator("#manifest .member").count(),1);
  assert.equal(await field.locator('#simulation,#sim-body,[data-view="sim"],#preview').count(),0);
  assert.deepEqual(leaks,[]);
  await field.close();
  const token = (await call(owner,"devices",{vessel_id,source_id,scope:"telemetry"},csrf)).token;
  const base={vessel_id,source_id,config_id:"SC-01-PV2-960",clock_id:"gnss",epoch:12};
  const acquired = user.station_utc - 505;
  const fixes = Array.from({length:501}, (_,i) => ({
    ...base, seq:i+1, utc_s:acquired+i, kind:"status",schema:"blue.status.v1",
    payload:{position_valid:true, datum:"WGS84",lat_deg:45.715,lon_deg:-121.494+i*.00001,
      speed_mps:.78,heading_deg:91,mode:"private-command",faults:["private-fault"]},
  }));
  const science = {...base,seq:502,utc_s:acquired+491,kind:"science",schema:"future.sample.v7",
    payload:{lat_deg:45.715,lon_deg:-121.48909,datum:"WGS84",sample_valid:true,
      product_id:"surface",window_id:"private-window",sensor_id:"W1G",calibration_id:"private-cal",
      commission_id:"private-sensor",measurements:[{name:"wind_speed",value:8.3,unit:"m/s",
        uncertainty:0.4,notes:"private-note"}]}};
  const invalid = {...fixes.at(-1),seq:503,payload:{...fixes.at(-1).payload,position_valid:false}};
  const uncredited = {...science,seq:504,payload:{...science.payload,window_id:"private-window-next"}};
  const submit = events => call(tx,"device/events",{events},{Authorization:"Bearer "+token});
  const all = [...fixes, science, invalid, uncredited];
  for(let i=0; i<all.length; i+=100) await submit(all.slice(i,i+100));
  const records = (await call(owner,"events?kind=science",undefined,{},"GET")).events;
  const observation = records.find(e=>e.seq===502).id;
  const track = (await call(guest,"public/tracks?after=500",undefined,{},"GET")).tracks[0].id;
  const review = (id,decision,body) => call(owner,"events/"+id+"/"+decision,body,csrf,"PUT");
  assert.equal((await call(guest,"public/science",undefined,{},"GET")).events.length,0);
  await review(observation,"credit",{credited:true});
  await points(501);
  await page.locator("#watch-observations .watch-point").first().waitFor();
  assert.equal(await page.locator("#watch-observations .watch-point").count(),1);
  const csv = await download(page,"#watch-csv");
  assert(csv.includes("wind_speed") && csv.includes("8.3"));
  assert.equal((await page.locator("body").innerText()).includes("private-"),false);
  if (packaged || wsl) {
    await page.locator("#terrain").click();
    await terrainVisible(page);
  }
  await page.screenshot({path:join(out,"hosted-published.png")});
  // A signed-in operator deliberately reaches the same public page. This
  // must remain read-only despite the cookie, query, and URI fragment.
  const signed = await watch(owner,"/index.html?view=ops&boats=12#Transfers");
  await signed.page.locator('#station[data-points="501"]').waitFor({state:"attached"});
  signed.check();
  await signed.page.close();
  await review(observation,"publication",{published:false});
  await review(track,"track",{published:false});
  assert.equal((await submit([fixes.at(-1),science])).duplicates,2);
  await points(500);
  await page.locator("#watch-observations .watch-point").waitFor({state:"detached"});
  const changes = await call(guest,"public/changes?after=502",undefined,{},"GET");
  assert.deepEqual(changes.changes.map(x=>x.record),[null,null]);
  assert((await call(guest,"public/science",undefined,{},"GET")).events.length===0);
  assert.equal((await guest.cookies()).length,0);
  // Deliberately break only the track feed. The previously populated view
  // must clear both sets and never try to fill them from a static example.
  await page.route("**/api/v1/public/tracks?*", route => route.abort("failed"));
  await page.bringToFront();
  await points(0);
  assert.equal(await page.locator("#mode span").innerText(), "OFFLINE");
  assert.equal(await page.locator("#manifest .member").count(),0);
  check();
  await page.close();
  console.log("PASS anonymous GCS, signed-in isolation, 501 fixes, one credited science, withdrawal + retry, production assets", { packaged });
}

try {
  await start();
  await run();
} finally {
  if (browser) await browser.close();
  if (service && service.exitCode === null) {
    const closed = once(service, "exit");
    if (wsl) service.stdin.end("\n");
    else service.kill();
    await closed;
  }
  if (volume) rmSync(volume, {recursive:true,force:true});
}
