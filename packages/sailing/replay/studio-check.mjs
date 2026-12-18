// Offline H1 smoke and replay checks. Run against a fresh studio export.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
import { readFile } from "node:fs/promises";
import { engine } from "./engine.mjs";

const dir = resolve(process.argv[2]);
const path = (name) => resolve(dir, name);
const browser = await chromium.launch({
  channel: process.argv[3] || "chrome",
  headless: true,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const p = await browser.newPage({
    offline: true,
    viewport: { width: 1320, height: 860 },
  });
  const errors = [];
  p.on("pageerror", (e) => {
    errors.push(e.message);
    console.error(e.message);
  });
  p.on("console", (m) => {
    if (m.type() === "error") console.error(m.text());
  });
  p.setDefaultTimeout(12000);
  const button = (name) => p.getByRole("button", { name, exact: true });
  const click = (name) => button(name).click();
  const field = (name) => p.getByLabel(name, { exact: true });
  const wait = (t) =>
    p.waitForFunction(
      (t) => +document.querySelector("canvas").dataset.ns >= t * 1e9,
      t,
      { timeout: 45000 },
    );
  const save = async (name, file) => {
    const download = p.waitForEvent("download");
    await click(name);
    await (await download).saveAs(path(file));
    return JSON.parse(await readFile(path(file), "utf8"));
  };
  await p.goto(pathToFileURL(path("sail.html")).href);
  await p.waitForSelector(".mast,.error");
  console.log((await p.locator("body").innerText()).slice(0, 350));
  await wait(1);
  await click("Pause");
  await p.screenshot({ path: path("main.png") });
  await click("Trial setup");
  await field("Scenario").selectOption("straight");
  await click("Cross sea");
  await field("Pilot").selectOption("adaptive");
  await field("Time limit").fill("10");
  await click("Launch trial");
  await wait(1);
  await click("Helm");
  await click("Manual");
  await field("Rudder").press("ArrowRight");
  await wait(2);
  await click("Heading");
  await click("Apply & sail");
  await wait(3);
  await click("Close");
  await click("Pause");
  await click("Signals");
  await button("Plot Packets").click();
  await field("Find signal").fill("IMU.data.0");
  await p.locator(".catalog input").first().check();
  await click("Power");
  assert((await p.locator(".signal").count()) >= 4);
  const csv = p.waitForEvent("download");
  await click("CSV");
  await (await csv).saveAs(path("power.csv"));
  assert(
    (await readFile(path("power.csv"), "utf8")).includes(
      "dynamic_power.watts.battery,",
    ),
  );
  await click("Plot Torque");
  assert.equal(await p.locator(".catalog input").count(), 2);
  await p.screenshot({ path: path("diagram.png") });
  await field("Signal cursor").press("Home");
  await click("Close");
  await click("Telemetry");
  const batch = await save("Export native job", "manual.json");
  const trace = await save("Export trace", "manual-trace.json");
  assert.deepEqual(
    batch.jobs[0].changes.map((c) => c.helm.mode),
    ["Manual", "Heading"],
  );
  await click("Close");
  await click("Monte Carlo");
  await field("Runs").fill("2");
  await click("Run ensemble");
  await p.getByText(/2 \/ 2 complete/i).waitFor({ timeout: 45000 });
  const result = await save("Save results", "results.json");
  assert.equal(result.rows.length, 2);
  await click(String(result.rows[1].seed));
  await wait(0.3);
  await p.setViewportSize({ width: 390, height: 844 });
  await p.screenshot({ path: path("mobile.png") });
  await click("Signals");
  await p.screenshot({ path: path("mobile-signals.png") });
  assert(
    !(await p
      .locator(".signals .scroll")
      .evaluate((el) => el.scrollWidth > el.clientWidth + 1)),
  );
  const wasm = await p
    .locator("#data")
    .evaluate((el) => JSON.parse(el.textContent).wasm);
  const sim = await engine(Buffer.from(wasm, "base64"));
  sim.start(batch);
  for (const f of trace.trace.frames) {
    const { frame } = sim.advance(f.ns / 1e6);
    assert.deepEqual(frame.command, f.command);
    assert.deepEqual(frame.operator, f.operator);
  }
  assert.deepEqual(sim.score(batch), result.rows[0].metrics);
  assert.throws(() => sim.steer({ mode: "Manual", rudder: 1, sail: 0 }));
  assert.throws(() =>
    sim.start({
      ...batch,
      jobs: [
        { ...batch.jobs[0], changes: [...batch.jobs[0].changes].reverse() },
      ],
    }),
  );
  const job = batch.jobs[0],
    manual = { mode: "Manual", sail: 0.43, rudder: 0.31 };
  const trial = (changes) => ({
    ...batch,
    jobs: [
      {
        ...job,
        scenario: { ...job.scenario, seconds: 24, fault: "Combined", onset: 2 },
        changes,
      },
    ],
  });
  assert.throws(() => sim.start(trial([{ at_ms: 1, helm: manual }])));
  sim.start(trial([]));
  sim.steer({ mode: "Heading", yaw: 0.4 });
  const grant = sim.steer(manual);
  assert.equal(grant.at_ms, 100);
  const active = sim.advance(1500).frame;
  assert.equal(active.command.mode, "Sail");
  assert.equal(active.command.rudder, Math.fround(0.31));
  const inhibited = sim.advance(10000).frame;
  assert.equal(inhibited.command.mode, "Retrieve");
  assert.equal(inhibited.command.rudder, 0);
  assert.equal(inhibited.command.sail, 0);
  sim.start(trial([]));
  assert.equal(sim.advance(0).frame.operator.mode, "Route");
  assert.deepEqual(errors, []);
  console.log(
    "H1 offline controls, packet plots, mobile, score and replay passed",
  );
} finally {
  await browser.close();
}
