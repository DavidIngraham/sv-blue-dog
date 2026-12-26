// Exercise only the delivered GCS under an arbitrary Pages prefix. Reject
// outside requests, server traffic and any app mounted alongside Fleet.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFile, stat, mkdir } from "node:fs/promises";
import { resolve, sep, extname } from "node:path";
import { chromium } from "../../../simulation/replay/node_modules/playwright-core/index.mjs";

const root = resolve(process.argv[2] || "build/site");
const out = resolve(process.argv[3] || "build/analysis/shore/experiment-check");
await mkdir(out, { recursive: true });
const prefix = "/visit/sv-blue-dog/";
const types = {
  ".js": "text/javascript",
  ".wasm": "application/wasm",
  ".css": "text/css",
  ".json": "application/json",
  ".html": "text/html; charset=utf-8",
  ".svg": "image/svg+xml",
};
const serve = createServer(async (req, res) => {
  try {
    const url = new URL(req.url, "http://localhost");
    assert.equal(req.method, "GET");
    assert(url.pathname.startsWith(prefix));
    const path = resolve(
      root,
      url.pathname.slice(prefix.length) +
        (url.pathname.endsWith("/") ? "index.html" : ""),
    );
    assert(path.startsWith(root + sep));
    assert((await stat(path)).isFile());
    const data = await readFile(path);
    res.writeHead(200, {
      "Content-Type": types[extname(path)] || "application/octet-stream",
    });
    res.end(data);
  } catch {
    res.writeHead(404);
    res.end();
  }
});
await new Promise((done) => serve.listen(0, "127.0.0.1", done));
const base = "http://127.0.0.1:" + serve.address().port + prefix;
let browser, page;
const errors = [];
try {
  browser = await chromium.launch({
    channel: process.env.BLUE_BROWSER || "chrome",
    executablePath: process.env.BLUE_CHROMIUM,
    args: ["--enable-unsafe-swiftshader"],
  });
  const ctx = await browser.newContext({
    viewport: { width: 1536, height: 980 },
    serviceWorkers: "block",
  });
  await ctx.route("**/*", (route) => {
    const req = route.request();
    if (
      req.url().startsWith(base) &&
      req.method() === "GET" &&
      !req.url().includes("/api/")
    )
      return route.continue();
    if (req.url().startsWith("blob:") || req.url().startsWith("data:"))
      return route.continue();
    errors.push(req.url());
    return route.abort();
  });
  page = await ctx.newPage();
  page.setDefaultTimeout(25000);
  page.on("pageerror", (e) => {
    console.error(e.message);
    errors.push(e.message);
  });
  page.on("response", (res) => {
    if (res.status() >= 400) errors.push(res.url());
  });
  const dock = page.locator("#experiment-dock");
  const btn = (name) => dock.getByRole("button", { name, exact: true }).first();
  const click = (name) => btn(name).click();
  const save = async (name) => {
    const done = page.waitForEvent("download");
    await click(name);
    return readFile(await (await done).path(), "utf8");
  };
  const noDispatch = async () => {
    const count = await page.evaluate(async () => {
      const { fleet } = await import("./station.js");
      const { vessels } = await fleet({ op: "snapshot", limit: 10 });
      return [vessels.length, vessels.reduce((n, v) => n + v.tasks.length, 0)];
    });
    assert.deepEqual(count, [3, 0]);
    assert.equal(await page.locator("iframe,#app,script#data").count(), 0);
    assert.equal(await page.locator("#station #manifest .member").count(), 3);
  };
  const ready = (tool, id = "sc01") =>
    dock
      .locator(
        '.trial[data-profile="' +
          tool +
          '"][data-vessel="' +
          id +
          '"] .trial-transport',
      )
      .waitFor();
  const shot = async (name) =>
    page.screenshot({ path: resolve(out, name + ".png") });
  await page.goto(base + "solar.html");
  await ready("solar");
  assert(page.url().includes("fleet/?experiment=solar"));
  await noDispatch();
  await shot("solar-start");
  await click("Twin");
  await dock.locator(".sheet.installation").waitFor();
  await click("Telemetry");
  const initial = JSON.parse(await save("Export native job")).jobs[0];
  assert.equal(initial.scenario.name, "Hood River Bridge");
  assert(initial.sea?.installed?.massKg > 0);
  await click("Trial setup");
  assert.match(await dock.innerText(), /Hatchery/);
  await click("Chart");
  await dock.locator(".sheet").waitFor();
  await click("Reach map");
  await dock.locator(".atlas").waitFor();
  await shot("experiment-chart");
  await click("Signals");
  assert((await dock.locator(".signal").count()) > 0);
  assert((await save("CSV")).split("\n").length >= 2);
  // Bound CI cost with a genuine short manual trial. Its score can be a
  // timeout or an inhibited attempt. Neither is a home or science claim.
  await click("Trial setup");
  await dock.getByLabel("Time limit", { exact: true }).fill("8");
  await click("Launch trial");
  await click("Monte Carlo");
  const pairing = dock.locator(".trial-tip").filter({ hasText: "Pairing" });
  assert(!(await dock.innerText()).includes("Vary wave phases"));
  await pairing.hover();
  await page.locator("#hint").filter({ hasText: "Vary wave phases" }).waitFor();
  await dock.getByLabel("Runs", { exact: true }).fill("1");
  await dock.getByLabel("Compare", { exact: true }).selectOption("pilots");
  await click("Run ensemble");
  await dock.getByText(/1 complete matched seed/).waitFor({ timeout: 150000 });
  assert(!(await dock.innerText()).includes("Interrupted runs can"));
  const results = JSON.parse(await save("Save results"));
  assert.deepEqual(
    results.rows.map((r) => r.pilot),
    ["economy", "damped", "adaptive", "selective"],
  );
  assert.equal(results.base.jobs[0].scenario.seconds, 8);
  assert(
    results.rows.every((r) => r.seed === initial.seed && r.metrics.terminal),
  );
  assert.equal(JSON.parse(await save("Native jobs")).jobs.length, 4);
  await shot("experiment-mc");
  await dock.locator(".ensemble tbody tr button").last().click();
  await click("Telemetry");
  assert.equal(
    JSON.parse(await save("Export native job")).jobs[0].seed,
    initial.seed,
  );
  await page.locator("#manifest .member[data-vessel=sc02]").click();
  await ready("solar", "sc02");
  await click("Telemetry");
  const next = JSON.parse(await save("Export native job")).jobs[0];
  assert.notEqual(next.seed, initial.seed);
  assert.notEqual(next.scenario.name, initial.scenario.name);
  await noDispatch();
  await page.locator("#close-experiments").click();
  await dock.waitFor({ state: "hidden" });
  await page.goto(base + "sail.html");
  await ready("h1", "sc02");
  assert(page.url().includes("fleet/?experiment=h1"));
  await click("Coverage");
  await click("Probes");
  await click("Run Leak");
  await dock.getByLabel("Trial rate").selectOption("10");
  await page.waitForFunction(
    () =>
      Number(document.querySelector("#experiment-dock canvas")?.dataset.ns) >=
      7000000000,
  );
  await click("Signals");
  await click("Plot Ingress");
  assert((await dock.locator(".catalog label").count()) > 4);
  await shot("experiment-leak");
  await click("Coverage");
  await click("Probes");
  await click("StuckDry");
  await click("Run StuckDry");
  await click("Telemetry");
  assert(JSON.parse(await save("Export native job")).jobs[0].ingress);
  await noDispatch();
  await page.setViewportSize({ width: 390, height: 844 });
  await click("Coverage");
  await click("Probes");
  assert(
    await dock.evaluate((e) => e.scrollWidth <= e.clientWidth + 1),
    "Dock overflow",
  );
  await shot("experiment-phone");
  assert.deepEqual(errors, []);
  console.log(
    "Integrated GCS experiments: H1 wet/dry, solar",
    initial.seed,
    "→",
    next.seed,
    "paired pilots",
    results.rows.length,
    "isolated, 0 tasks",
  );
} catch (err) {
  if (page) {
    console.error(
      page.url(),
      await page
        .locator("#experiment-dock")
        .innerText({ timeout: 1000 })
        .catch(() => ""),
      errors,
    );
    await page.screenshot({ path: resolve(out, "experiment-failure.png") });
  }
  throw err;
} finally {
  await browser?.close();
  serve.close();
}
