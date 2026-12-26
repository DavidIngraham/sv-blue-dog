// Exercise the compiled station and the downloaded static application through
// real browser inputs. Only disposable station and IndexedDB directories are used.
import { chromium } from "../../../simulation/replay/node_modules/playwright-core/index.mjs";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createInterface } from "node:readline";
import { mkdirSync } from "node:fs";
import { once } from "node:events";
import { join } from "node:path";
const [cartridge, folder, binary, manifest, mode = "fleet", geography] =
  process.argv.slice(2);
const win = process.platform === "win32";
const src = "projects/shore/web/";
mkdirSync(folder, { recursive: true });
const password = randomBytes(24).toString("hex"),
  guest = randomBytes(24).toString("hex");
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
const shot = async (page, name) =>
  page.screenshot({ path: join(folder, name + ".png"), fullPage: true });
const btn = (p, name) => p.getByRole("button", { name, exact: true });
const click = (p, name) => btn(p, name).click();
const by = (p, name) => p.getByLabel(name, { exact: true });
async function station(real = false) {
  const script = src + "tests/serve.py";
  const child = win
    ? spawn("wsl.exe", ["-d", "Ubuntu-24.04", "--", "python3", script], {
        stdio: ["pipe", "pipe", "inherit"],
      })
    : spawn("python3", [script], { stdio: ["pipe", "pipe", "inherit"] });
  const rl = createInterface({ input: child.stdout });
  child.stdin.write(
    JSON.stringify({
      password,
      binary,
      cartridge: cartridge.replaceAll("\\", "/"),
      manifest: manifest.replaceAll("\\", "/"),
      private: real,
      geography,
    }) + "\n",
  );
  const port = await Promise.race([
    once(rl, "line").then(([x]) => Number(x)),
    once(child, "exit").then(() => {
      throw Error("Station exited during startup");
    }),
  ]);
  assert.ok(port > 0);
  const host = "http://127.0.0.1:" + port;
  return {
    host,
    async stop() {
      const closed = once(child, "exit");
      child.stdin.end("\n");
      await closed;
      rl.close();
    },
  };
}
const errors = [];
async function open(context, url) {
  const p = await context.newPage();
  p.setDefaultTimeout(20000);
  p.on("pageerror", (e) => {
    console.log(e.stack);
    errors.push(e.message);
  });
  p.on("console", (m) => {
    if (m.type() === "error") console.log(m.text());
  });
  p.on("request", (r) => {
    if (
      /^https?:/.test(r.url()) &&
      new URL(r.url()).origin !== new URL(url).origin
    )
      errors.push("External request");
  });
  for (let attempt = 0; ; attempt++) {
    try {
      await p.goto(url);
      break;
    } catch (e) {
      if (attempt >= 20 || !e.message.includes("ERR_CONNECTION_REFUSED"))
        throw e;
      await new Promise((r) => setTimeout(r, 250));
    }
  }
  return p;
}
async function login(p, name, pw) {
  await by(p, "Username").fill(name);
  await by(p, "Password").fill(pw);
  await click(p, "Sign in");
  await p.locator("#top").waitFor({ timeout: 30000 });
}

// This test is restricted to the disposable, password-provisioned service.
// No service observations are synthesized by normal visitor or hosted runs.
async function service(page,host) {
  await login(page, "reviewer", password);
  await prepareRoster(page);
  const toggle=page.locator("#service-toggle"),readout=page.locator("#service-report");
  await toggle.waitFor();
  await toggle.click();
  const insert=async (seq,age,clear=false)=>page.evaluate(async({seq,age,clear})=>{
    const {fleet,stationNow:now}=await import("../station.js");
    const utc=now(), observed=utc-age;
    const service={
      v:1,profile:"science",qualified:false,commissioned_utc:observed-259200,
      observed_utc:observed,elapsed_s:259200,due_utc:observed+3600,
      cause:"consumables",censored:true,scheduled:40,accepted:38,longest_miss:1,
      remote_s:180,onsite_s:0,unscheduled:0,visit_s:1200,cost_minor:11400,currency:"USD",
    };
    return fleet({op:"step",vessel_id:"sc01",link:seq===1?"Offline":"LTE",events:[{
      vessel_id:"sc01",source_id:"private-bench",config_id:"SC-01-PV2-960",
      clock_id:"demo-utc",epoch:100,seq,utc_s:utc,kind:"status",schema:"blue.status.v1",
      payload:{position_valid:false,mode:"Test status",service:clear?null:service},
    }]});
  },{seq,age,clear});
  const queued = await insert(1,0);
  assert(queued.status.queued>=1);
  assert(!(await readout.innerText()).includes("Consumables"));
  await page.reload();
  await toggle.waitFor();
  await toggle.click();
  const returned = await page.evaluate(async()=>{
    const {fleet}=await import("../station.js");
    return fleet({op:"step",vessel_id:"sc01",link:"LTE",restart:true});
  });
  assert.equal(returned.status.queued,0);
  await readout.filter({hasText:"Consumables"}).waitFor();
  assert.match(await readout.innerText(),/38\/40/);
  assert.match(await readout.innerText(),/USD\s+3\.00/);
  const center=()=>readout.evaluate(el=>el.scrollIntoView({block:"center"}));
  await center();
  await shot(page,"service-known-fixture");
  const anonymous=await (await page.context().request.get(host+"/api/v1/public/tracks")).json();
  assert(!JSON.stringify(anonymous).includes("service"));
  await page.locator("#manifest [data-vessel=sc02]").first().click();
  await page.locator("[data-focus=sc02]").waitFor();
  assert(!await page.locator("#inspect").innerText().then(t=>t.includes("Consumables")));
  await page.locator("#manifest [data-vessel=sc01]").first().click();
  await toggle.click();
  await insert(2,121);
  await toggle.filter({hasText:"Stale"}).waitFor();
  assert(!/Consumables|USD/.test(await readout.innerText()));
  await insert(3,0,true);
  await toggle.filter({hasText:"Unknown"}).waitFor();
  await center();
  await shot(page,"service-unknown");
  assert(!/Consumables|USD/.test(await readout.innerText()));
  const conflict = await page.evaluate(async () => {
    const {fleet, stationNow} = await import("../station.js");
    const utc_s = stationNow();
    const events = ["test-a","test-b"].map(source_id => ({
      vessel_id:"sc01",source_id,config_id:"SC-01-PV2-960",clock_id:"demo-utc",
      epoch:101,seq:1,utc_s,kind:"status",schema:"blue.status.v1",
      payload:{position_valid:true,datum:"WGS84",lat_deg:45.7,lon_deg:-121.4,mode:"Ambiguous fixture"},
    }));
    // One authenticated upload and contiguous acknowledgement per source.
    // A second source in the same local queue takes another exchange.
    for (const event of events)
      await fleet({op:"step",vessel_id:"sc01",link:"LTE",events:[event]});
    return (await fleet({op:"snapshot",limit:3})).vessels.find(v=>v.id==="sc01");
  });
  assert.equal(conflict.status,null);
  assert.deepEqual(conflict.history.slice(-2).map(e=>e.source_id).sort(),["test-a","test-b"]);
  await page.locator("#command-reason").filter({hasText:/ambiguous control status/i}).waitFor();
  assert(!/Ambiguous fixture|Awaiting first report/.test(await page.locator("#inspect").innerText()));
  await page.locator("#inspect [data-act=controls]").click();
  await page.locator("[data-order=heading]").click();
  await page.locator("[data-reason=sc01]").filter({hasText:/ambiguous control status/i}).waitFor();
  assert(await page.locator("[data-target=sc01]").isDisabled());
  await page.locator("#hold-passage").click();
  await page.locator("[data-stop=hold] [data-reason=sc01]").filter({hasText:/ambiguous control status/i}).waitFor();
  assert(await page.locator("[data-stop=hold] [data-act=review]").isDisabled());
  // The next conflicting reports agree on the full identity for a stop.
  // They still cannot provide a navigation fix or movement authority.
  const tied = await page.evaluate(async ({prev,boot}) => {
    const {fleet, stationNow} = await import("../station.js");
    while (stationNow() <= prev) await new Promise(resolve => setTimeout(resolve,100));
    const utc_s = stationNow();
    const events = ["test-a","test-b"].map((source_id,i) => ({
      vessel_id:"sc01",source_id,config_id:"SC-01-PV2-960",clock_id:"demo-utc",
      epoch:101,seq:2,utc_s,kind:"status",schema:"blue.status.v1",
      payload:{boot_epoch:boot,position_valid:true,datum:"WGS84",lat_deg:45.7+i/100,
        lon_deg:-121.4,mode:"Ambiguous fixture"},
    }));
    for (const event of events)
      await fleet({op:"step",vessel_id:"sc01",link:"LTE",events:[event]});
    return (await fleet({op:"snapshot",limit:3})).vessels.find(v=>v.id==="sc01");
  },{prev:conflict.history.at(-1).utc_s,boot:returned.status.boot_epoch});
  assert.equal(tied.status,null);
  assert.equal(tied.blocked.stop,null);
  assert.equal(tied.blocked.abort,null);
  assert.match(tied.blocked.motion,/ambiguous control status/i);
  await page.locator("[data-stop=hold] [data-act=review]:enabled").click();
  await page.locator("[data-stop=hold] [data-act=dispatch]:enabled").waitFor();
  await page.locator("[data-act=offer-abort]").click();
  await page.locator("[data-stop=abort] [data-act=dispatch]:enabled").waitFor();
  assert(!/Ambiguous fixture/.test(await page.locator("#inspect").innerText()));
  await page.locator("#access").click();
  await page.locator("[data-manage=Overview]").click();
  await page.locator("#view").filter({hasText:/ambiguous control status/i}).waitFor();
  assert(!/Ambiguous fixture|Last reported location/.test(await page.locator("#view").innerText()));
  console.log("Private service status, scope change, expiry and withdrawal passed");
}
// Explicitly enrol empty recipients for the no-device test. Loading
// Operations alone must leave the disposable station's seed intact.
async function prepareRoster(page) {
  await page.locator("#manifest .member").first().waitFor();
  assert.equal(await page.locator("#manifest .member").count(), 1);
  await page.evaluate(async () => {
    const { fleet, members } = await import("../station.js");
    await fleet({ op: "init", vessels: members() });
  });
  await page.locator("#manifest .member").nth(5).waitFor();
}
async function test(page, url) {
  const loc = (q) => page.locator(q),
    click = (q) => loc(q).first().click();
  const map = loc("#map");
  const point = async (x, y) => {
    const size = await map.boundingBox();
    await map.click({ position: { x: size.width * x, y: size.height * y } });
  };
  await login(page, "reviewer", password);
  await prepareRoster(page);
  await loc("#manifest .member").first().waitFor();
  assert.equal(await loc("#manifest .member").count(), 6);
  await shot(page, "native-overview");
  await click('[data-vessel="sc03"]');
  await loc('[data-focus="sc03"]').waitFor();
  await loc("#command-reason").filter({hasText:"Awaiting first report"}).waitFor();
  await click('[data-view="plan"]');
  await click('[data-tool="Site"]');
  await point(0.54, 0.52);
  await loc("#object-name").fill("Soundings");
  await click('#inspect [data-act="save"]');
  await loc("#objects button").filter({ hasText: "Soundings" }).waitFor();
  await click('#inspect [data-act="edit"]');
  await loc("#object-name").fill("Soundings 02");
  await click('#inspect [data-act="save"]');
  await loc("#objects button").filter({ hasText: "Soundings 02" }).waitFor();
  await click('[data-tool="Zone"]');
  await point(0.48, 0.48);
  await point(0.52, 0.42);
  await point(0.57, 0.49);
  await click('#inspect [data-act="save"]');
  await loc("#objects button").filter({ hasText: "Zone" }).waitFor();
  await click('#inspect [data-act="mission"]');
  await loc("#inspect [data-ref]").filter({ hasText: "Soundings" }).click();
  await click('#inspect [data-act="save"]');
  await loc("#objects button").filter({ hasText: "Mission" }).waitFor();
  await page.reload();
  await loc("#top").waitFor();
  await loc("#objects button").filter({ hasText: "Soundings 02" }).waitFor();
  await click("#layers");
  await click('[data-sheet="Weather"]');
  await loc("#sources").filter({ hasText: "Archive" }).waitFor();
  await shot(page, "native-weather");
  await click("#access");
  await click('[data-manage="Transfers"]');
  await loc("#package").waitFor();
  await page.getByRole("button", { name: "Commands", exact: true }).click();
  await loc("#top").waitFor();
  await click('[data-tool="Loiter"]');
  await point(0.51, 0.51);
  await click('#inspect [data-act="assign"]');
  assert(await loc("#inspect [data-target]").first().isDisabled());
  assert.equal(await loc("#inspect [data-reason]").count(), 6);
  await shot(page, "native-missing");
  console.log(
    "Native login, six real empty recipients, chart, revision persistence, mission, forecast and stale lock verified.",
  );
}
// A saved layout is a client preference. The application must never restore
// a pending review when the arrangement changes or a new sign-in starts.
async function dock(page, origin) {
  const loc = (q) => page.locator(q),
    hit = (q) => loc(q).first().click();
  const shotDesk = (label) => shot(page, "dock-" + label);
  const dims = async (q) => loc(q).boundingBox();
  const span = async (q) => Math.round((await dims(q)).width);
  const order = async (ids) => {
    const bounds = await Promise.all(ids.map(dims));
    for (const [i, b] of bounds.entries()) {
      assert.ok(b && b.width > 160, ids[i]);
      if (i)
        assert.ok(
          bounds[i - 1].x + bounds[i - 1].width <= b.x + 1,
          ids.join(",") + JSON.stringify(bounds),
        );
    }
    assert.ok((await span("#map")) >= 330, "chart remains open");
  };
  const choice = (key, v) => hit(`[data-dock="${key}"][data-choice="${v}"]`);
  const drag = async (id, dx) => {
    const b = await dims(id);
    const mid = b.x + b.width / 2;
    await page.mouse.move(mid, 250);
    await page.mouse.down();
    await page.mouse.move(mid + dx, 250, { steps: 6 });
    await page.mouse.up();
  };
  const ready = async () => {
    await loc("#run-trial").waitFor({ timeout: 60000 });
    await loc(
      '[data-focus=sc01] #received-vessel[data-frame]:not([data-frame=""])',
    ).waitFor();
  };
  await login(page, "reviewer", password);
  await ready();
  await order(["#fleet", "#chart", "#inspect", "#simulation"]);
  await hit("#inspect [data-act=controls]");
  await hit("[data-order=hold]");
  await hit("[data-act=review]");
  await loc("[data-act=dispatch]").waitFor();
  await hit("#layout");
  await choice("fleet", "Right");
  await choice("simulator", "Left");
  await choice("lead", "Receipts");
  await shotDesk("menu");
  await hit("#layout");
  assert.equal(await loc("[data-act=dispatch]").count(), 0);
  assert((await loc(".focus-section .receipt-block").count()) === 1);
  assert.equal(
    (await (await page.context().request.get(origin + "/api/v1/tasks")).json())
      .tasks.length,
    0,
  );
  await order(["#simulation", "#inspect", "#chart", "#fleet"]);
  const base = await span("#simulation");
  await drag("#sim-grip", 48);
  assert.equal(await span("#simulation"), base + 48);
  await drag("#fleet-grip", -26);
  await loc("#inspect-grip").focus();
  await page.keyboard.press("ArrowRight");
  const widths = async () =>
    Promise.all(["#simulation", "#inspect", "#fleet"].map(span));
  const saved = await widths();
  assert.deepEqual(saved, [base + 48, 302, 272]);
  await shotDesk("swapped");
  await hit("#layout");
  await choice("lead", "Sailing");
  await hit("#layout");
  const vmg = loc(".sail-num").filter({ hasText: /wind vmg/i });
  await vmg.locator("b").filter({ hasText: /[0-9]/ }).waitFor();
  await vmg.hover();
  await loc("#hint")
    .filter({ hasText: "Positive upwind, negative downwind" })
    .waitFor();
  await shotDesk("vmg");
  await vmg.focus();
  await page.keyboard.press("Tab");
  await loc("#hint").filter({ hasText: "Velocity made good" }).waitFor();
  await shotDesk("keyboard-help");
  await hit("#inspect [data-units]");
  assert.equal(await loc("#inspect [data-units]").innerText(), "kn");
  await hit("#layers");
  await hit("[data-sheet=Weather]");
  await loc("#sources").filter({ hasText: "Archive" }).waitFor();
  await shotDesk("weather");
  await hit("#layers");
  await hit("#access");
  await hit("[data-manage=logout]");
  await btn(page, "Sign in").waitFor();
  await login(page, "reviewer", password);
  await ready();
  await order(["#simulation", "#inspect", "#chart", "#fleet"]);
  assert.deepEqual(await widths(), saved);
  assert(await loc(".focus-section .readout-block").isVisible());
  assert.equal(await loc("#inspect [data-units]").innerText(), "kn");
  await page.reload();
  await ready();
  assert.deepEqual(await widths(), saved);
  for (const width of [1120, 980, 390, 1600]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 816 });
    await page.waitForTimeout(200);
    assert((await span("#map")) >= 330);
    assert(await loc("#map").isVisible());
    if (width <= 1100) assert(await loc("#sim-grip").isHidden());
    else await order(["#simulation", "#inspect", "#chart", "#fleet"]);
    await shotDesk(width);
  }
  await hit("#layout");
  await hit("[data-act=reset-layout]");
  await hit("[data-view=sim]");
  await order(["#fleet", "#chart", "#inspect", "#simulation"]);
  assert.deepEqual(await widths(), [294, 292, 246]);
  assert.equal(await loc("[data-act=dispatch]").count(), 0);
  console.log(
    "Dock reorder, disarm, keyboard tips, weather, widths, reset and fresh-login persistence passed",
    saved,
  );
}
async function run(page, staticHost = false) {
  const loc = (q) => page.locator(q),
    press = (q) => loc(q).first().click(),
    view = staticHost ? "browser" : "native";
  const snap = (id) => shot(page, view + "-" + id);
  if (!staticHost) await login(page, "reviewer", password);
  await loc("#top").waitFor();
  await loc("#manifest .member").first().waitFor();
  if (staticHost) {
    assert.equal(await loc("#environment span").innerText(), "BROWSER SIM");
    assert.equal(await loc("input[type=password]").count(), 0);
    assert(await loc("#forecast-read").isHidden());
  }
  const n = Number(new URL(page.url()).searchParams.get("boats") || 6);
  await loc("#run-trial").waitFor({ timeout: 60000 });
  assert.equal(await loc("#manifest .member").count(), n);
  if (staticHost) {
    await page.context().setOffline(true);
    page.on("request", (req) => {
      if (/^https?:/.test(req.url())) errors.push(req.url());
    });
  }
  await loc(
    '[data-focus="sc01"] #received-vessel[data-frame]:not([data-frame=""])',
  ).waitFor();
  await page.waitForFunction(
    () =>
      document.querySelectorAll("#manifest .member .age:not(.amber)").length ===
      document.querySelectorAll("#manifest .member").length,
  );
  await page.waitForFunction(
    () =>
      Number(document.querySelector("#received-vessel")?.dataset.samples) >= 2,
  );
  await snap("simulation");
  if (n >= 10) {
    assert(
      (await loc("#manifest .member").last().boundingBox()).y <
        (await loc("#objects").boundingBox()).y,
    );
    assert((await loc("#clusters button").count()) > 0);
    await press("#clusters button");
    assert((await loc("#pick-boat [data-vessel]").count()) >= 2);
    await press("#pick-boat [data-vessel]");
    await press('[data-map="reset"]');
  }
  console.log(view, n, "received", await loc("#manifest").innerText());
  await press('[data-view="ops"]');
  await press('#manifest [data-vessel="sc02"]');
  await loc(
    '#received-vessel[data-vessel="sc02"]:not([data-frame=""])',
  ).waitFor();
  await press('#manifest [data-vessel="sc01"]');
  await loc(
    '#received-vessel[data-vessel="sc01"]:not([data-frame=""])',
  ).waitFor();
  await snap("focused");
  await press('[data-map="reset"]');
  await snap("fleet");
  if (mode === "first") return;
  await press('[data-view="sim"]');
  await press("#access");
  await press("[data-manage=preflight]");
  await press("[data-radio=LoRa]");
  await press("#check-transfer");
  await loc("#check-result").filter({ hasText: "Deferred" }).waitFor();
  await snap("preflight");
  await press("[data-radio=Dock]");
  await press("#check-transfer");
  await loc("#check-result").filter({ hasText: "Eligible" }).waitFor();
  await press("[data-payload=level]");
  await press("[data-radio=LoRa]");
  await press("#check-transfer");
  await loc("#check-result").filter({ hasText: "Eligible" }).waitFor();
  await press("dialog [data-close]");
  await loc('[data-weather="Dry calm"][aria-pressed=true]').waitFor();
  assert.equal(await loc("[data-toggle=bench]").count(), 0);
  await press('[data-view="ops"]');
  const drop = async (x, y) => {
    const map = loc("#map"),
      size = await map.boundingBox();
    await map.click({
      position: { x: size.width / 2 + x, y: size.height / 2 + y },
    });
  };
  await press('[data-act="center"]');
  await press("#zoom [data-map=in]");
  await press("#zoom [data-map=in]");
  await press("#zoom [data-map=in]");
  await press("#zoom [data-map=in]");
  await press("#inspect [data-act=loiter]");
  await drop(21, 0);
  await press('#inspect [data-dwell="5"]');
  await press("#inspect [data-act=assign]");
  await press('#inspect [data-target="sc02"]');
  await drop(24, 0);
  await press("#inspect [data-act=review]");
  await loc("[data-act=dispatch]").waitFor();
  console.log("Group review", await loc("#inspect-content").innerText());
  await snap("review");
  assert.equal(await loc("button[data-target]:enabled").count(), 2);
  assert(await loc("[data-act=dispatch]").isDisabled());
  await press("[data-target=sc01]");
  await press("[data-target=sc02]");
  await press("[data-act=dispatch]");
  await loc("#inspect-content")
    .getByText("Dispatch", { exact: false })
    .first()
    .waitFor();
  await snap("dispatched");
  await press("#inspect [data-act=cancel]");
  await page.waitForFunction(
    () =>
      document
        .querySelector(".receipt b")
        ?.textContent?.match(/applied|rejected/i),
    undefined,
    { timeout: 25000 },
  );
  console.log(
    "First receipt",
    await loc(".receipt").first().innerText(),
    await loc(".receipt").first().getAttribute("data-tip"),
  );
  await snap("applied");
  if (mode === "static" || mode === "dwell") {
    await page.waitForFunction(
      () =>
        [...document.querySelectorAll("#manifest .member .status")].some(
          (e) => e.textContent.trim() === "loiter",
        ),
      undefined,
      { timeout: 24000 },
    );
    const target = await loc("#manifest .member")
      .filter({ hasText: /loiter/i })
      .first()
      .getAttribute("data-vessel");
    await press('#manifest [data-vessel="' + target + '"]');
    await snap("dwell");
    await page.waitForFunction(
      (id) =>
        document
          .querySelector('#manifest [data-vessel="' + id + '"] .status')
          ?.textContent.trim() === "return",
      target,
      { timeout: 18000 },
    );
    await snap("return");
    console.log(target, "received loiter, reported dwell and protected return");
    if (mode === "dwell") return;
  }
  if (mode === "quick") return;
  await press('[data-view="sim"]');
  await press("[data-vessel=sc02]");
  await snap("member");
  await press("[data-vessel=sc03]");
  await snap("other");
  await press("[data-vessel=sc01]");
  if (staticHost) {
    const knob = async (q, value) => {
      await loc(q).selectOption(value);
      await page.waitForFunction(
        () => !document.querySelector("#sim-body").inert,
      );
    };
    await knob("#nav", "On");
    await loc(".rx-lights.lit").waitFor({ timeout: 18000 });
    await knob("#link", "Offline");
    await loc("#preview[data-path=Offline]").waitFor();
    await page.waitForTimeout(2000);
    const held = await loc("#received-vessel").getAttribute("data-frame");
    const previous = Number(await loc("#preview").getAttribute("data-clock"));
    await page.waitForFunction(
      (t) => Number(document.querySelector("#preview").dataset.clock) > t + 2,
      previous,
    );
    assert.equal(
      await loc("#received-vessel").getAttribute("data-frame"),
      held,
    );
    await snap("outage");
    await knob("#link", "LTE");
    await page.waitForFunction(
      (value) =>
        Number(document.querySelector("#received-vessel")?.dataset.frame) >
        value,
      Number(held),
    );
    await loc("#lab summary").click();
    await loc("#lab [name=quantity]").fill("optical_before_dark");
    await loc("#lab [name=unit]").fill("ppm");
    await loc("#lab [name=value]").fill("13.72");
    await press("[data-run=sample]");
    await page.waitForFunction(
      () => !document.querySelector("#sim-body").inert,
    );
    await press("#access");
    await press("[data-manage=samples]");
    await press("[data-op=credit]");
    await loc("dialog").filter({ hasText: "Visible in this simulation" }).waitFor();
    assert.equal(await loc("dialog").getByText("In River Watch").count(), 0);
    await loc("dialog #quantity").selectOption({
      label: "optical_before_dark · ppm",
    });
    const downloaded = page.waitForEvent("download");
    await press("dialog #csv");
    const file = await downloaded;
    const csv = await file.createReadStream();
    let text = "";
    for await (const chunk of csv) text += chunk.toString("utf8");
    assert(
      text.includes("13.72") &&
        text.includes("optical_before_dark") &&
        text.includes("ppm"),
    );
    await press("dialog [data-close]");
    await press("#access");
    await press("[data-manage=public]");
    await loc("dialog").filter({ hasText: "13.72" }).waitFor();
    assert.equal(await loc("dialog [data-op]").count(), 0);
    await press("dialog button");
    await press("#access");
    await press("[data-manage=summary]");
    await loc('dialog[aria-label="Fleet science"]')
      .filter({ hasText: "Unassigned" })
      .waitFor();
    await snap("science-summary");
    await press("dialog button");
  }
  const currentFrame = Number(
    await loc("#received-vessel").getAttribute("data-frame"),
  );
  await loc("#cursor").focus();
  for (let i = 0; i < 5; i++) await page.keyboard.press("ArrowLeft");
  await loc(".rx-mode").filter({ hasText: "Replay" }).waitFor();
  const oldFrame = Number(
    await loc("#received-vessel").getAttribute("data-frame"),
  );
  assert(oldFrame < currentFrame);
  assert(await loc("#inspect [data-act=loiter]").isDisabled());
  await snap("replay");
  await press("#latest");
  await loc(".rx-mode").filter({ hasText: "Sim" }).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await snap("phone");
  await press("[data-view=ops]");
  await press("#layout");
  await press("#panels [data-hide=inspect]");
  await loc("#inspect .rx-heave").waitFor();
  await snap("phone-operations");
  console.log(
    "Replay lock, latest recovery, mobile and operation continuity passed",
  );
}
let demo, ctx, p;
try {
  const staticHost = mode === "static" || mode === "gateway-static";
  if (!staticHost) demo = await station();
  ctx = await browser.newContext({ viewport: { width: 1600, height: 960 } });
  p = await open(
    ctx,
    staticHost
      ? cartridge
      : demo.host + (["shell","service"].includes(mode) ? "/ops/?boats=6" : "/sim/?boats=6"),
  );
  p.setDefaultTimeout(10500);
  if (mode==="gateway" || mode==="gateway-static") {
    if(!staticHost) await login(p,"reviewer",password);
    const {gateway}=await import("./gateway-browser.mjs");
    await gateway(p,folder,Number(new URL(p.url()).searchParams.get("boats")||6));
  } else if (mode === "service") await service(p, demo.host);
  else if (mode === "shell") await test(p, demo.host);
  else if (mode === "dock") await dock(p, demo.host);
  else await run(p, staticHost);
  assert.deepEqual(errors, []);
} catch (e) {
  console.log((await p?.locator("body").innerText())?.slice(-1700));
  if (p) await shot(p, "failed");
  throw e;
} finally {
  await ctx?.close();
  await browser.close();
  await demo?.stop();
}
