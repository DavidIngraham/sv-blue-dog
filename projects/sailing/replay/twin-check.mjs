// Run offline against the packaged artifact. Compare every probe to the
// native evidence and verify access from component, case and plot views.
import { chromium } from "playwright-core";
import { resolve } from "node:path";
import { mkdir } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { engine } from "./engine.mjs";
const output = resolve(process.argv[4] || process.argv[2]);
await mkdir(output, { recursive: true });
const file = (name) => resolve(output, name);
const browser = await chromium.launch({
  channel: process.argv[3] || "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    offline: true,
    viewport: { width: 1320, height: 850 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.setDefaultTimeout(15000);
  const site = process.argv[2];
  if (process.argv[4]) {
    await page.goto(pathToFileURL(resolve(site, "index.html")).href);
    await page.locator('a[href="solar.html"]').first().click();
    await page.waitForURL(pathToFileURL(resolve(site, "solar.html")).href);
    const pv = await page
      .locator("#data")
      .evaluate((e) => JSON.parse(e.textContent));
    const installed = await engine(Buffer.from(pv.wasm, "base64"));
    const day = pv.installedScenes.clear;
    day.scenario.seconds = 20;
    const draw = (j) => installed.score({ ...pv.batch, jobs: [j] });
    const sun = draw(day);
    const night = draw({
      ...day,
      integrated: { ...day.integrated, irradiance: 0 },
    });
    assert.ok(sun.integrated.solar_wh > 0 && sun.used_wh < night.used_wh);
    assert.equal(night.integrated.solar_wh, 0);
    await page.getByRole("button", { name: "Trial setup" }).click();
    await page.getByLabel("Scenario", { exact: true }).selectOption("upwind");
    assert.equal(await page.getByLabel("Wing experiment").inputValue(), "pv2");
    await page.getByRole("button", { name: "Launch trial" }).click();
    await page.waitForFunction(
      () => +document.querySelector("canvas").dataset.ns >= 1000000000,
    );
    await page.getByRole("button", { name: "W1G", exact: true }).click();
    await page.getByText("APPARENT", { exact: true }).waitFor();
    await page
      .locator('button[aria-pressed="true"]')
      .filter({ hasText: "W1G" })
      .waitFor();
    await page.screenshot({ path: file("wind-tip.png") });
    await page.getByRole("button", { name: "Twin", exact: true }).click();
    await page
      .getByRole("button", { name: "Wing tip → acoustic paths" })
      .click();
    await page.locator(".signals").waitFor();
    assert.ok(
      (await page.locator(".signals").innerText()).includes(
        "integrated.wind_tip_loss",
      ),
    );
    await page
      .getByRole("button", { name: "Close", exact: true })
      .first()
      .click();
    await page.getByRole("button", { name: "Twin", exact: true }).click();
    await page.getByRole("button", { name: "Pack → branches" }).click();
    await page.locator(".signals").waitFor();
    assert.ok(
      (await page.locator(".signals").innerText()).includes(
        "integrated.solar_w",
      ),
    );
    await page.goto(pathToFileURL(resolve(site, "index.html")).href);
    await page.locator('a[href="sail.html"]').first().click();
    await page.waitForURL(pathToFileURL(resolve(site, "sail.html")).href);
  } else {
    await page.goto(pathToFileURL(resolve(site, "sail.html")).href);
  }
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const {
    coverage: c,
    batch,
    wasm,
  } = await page.locator("#data").evaluate((e) => JSON.parse(e.textContent));
  const sim = await engine(Buffer.from(wasm, "base64"));
  const job = (k) => ({
    ...batch,
    jobs: [{ ...batch.jobs[0], ingress: c.cases[k], scenario: c.profiles[k] }],
  });
  for (const [k, ref] of Object.entries(c.results)) {
    const m = sim.score(job(k));
    assert.equal(m.terminal, ref.terminal);
    assert.equal(m.fault, ref.fault);
    assert.deepEqual(m.samples_ms, ref.samples_ms);
    for (const field of [
      "requested_ms",
      "confirmed_ms",
      "gap_ms",
      "missed_slots",
      "delivered_ms",
      "restarted",
    ])
      assert.equal(m.ingress[field], ref.ingress[field]);
    assert(Math.abs(m.ingress.water_kg - ref.ingress.water_kg) < 1e-6);
  }
  sim.start(job("Restart"));
  assert.equal(
    sim.advance(c.cases.Restart.cycle_ms).frame.ingress.powered,
    false,
  );
  const f = sim.advance(c.cases.Restart.restart_ms).frame;
  assert.equal(f.command.mode, "Retrieve");
  assert.equal(f.ingress.restarted, true);
  assert.throws(() =>
    sim.start({
      ...batch,
      jobs: [
        {
          ...job("Leak").jobs[0],
          ingress: { ...c.cases.Leak, opening_mm2: -1 },
        },
      ],
    }),
  );
  assert.equal(c.requirements.length, 27);
  assert(c.parts.every((p) => !Object.values(p.dimensions).includes("?")));
  assert(c.results.Leak.observations["Gap retained"]);
  assert.equal(c.results.StuckDry.ingress.requested_ms, null);
  assert.equal(c.results.StuckWet.ingress.water_kg, 0);
  assert(!c.results.Barrier.observations["Positive fully flooded capacity"]);
  await click("Coverage");
  await page.getByLabel("Search coverage").fill("leakMonitor");
  await page.locator(".matrix summary").first().click();
  await page.screenshot({ path: file("architecture.png") });
  await click("Functions");
  await page
    .getByText(/ingressResponse.detectWater/)
    .first()
    .waitFor();
  await click("Interfaces");
  await page
    .getByText(/waterAlarm/)
    .first()
    .waitFor();
  await click("Requirements");
  await page.locator("summary").filter({ hasText: "SC-020" }).first().click();
  await click("Leak");
  await page.screenshot({ path: file("probe.png") });
  await click("Run Leak");
  await page.getByLabel("Time scale").selectOption("10");
  await page.waitForFunction(
    () => +document.querySelector("canvas").dataset.ns >= 7000000000,
    null,
    { timeout: 60000 },
  );
  await click("Signals");
  await click("Plot Ingress");
  assert((await page.locator(".catalog label").count()) > 4);
  await page.screenshot({ path: file("ingress.png") });
  await page
    .locator(".diagram .subject")
    .filter({ hasText: "Leak monitor" })
    .click();
  assert.equal(
    await page.getByLabel("Search coverage").inputValue(),
    "leakMonitor",
  );
  await page.locator(".matrix summary").first().click();
  await click("ingress.depth_m · m");
  assert.equal(
    await page.locator(".signal b").first().innerText(),
    "ingress.depth_m",
  );
  await click("Close");
  await page.setViewportSize({ width: 390, height: 844 });
  await click("Coverage");
  await click("Probes");
  assert(
    !(await page
      .locator(".audit .scroll")
      .evaluate((el) => el.scrollWidth > el.clientWidth + 2)),
  );
  await page.screenshot({ path: file("mobile-probe.png") });
  assert.deepEqual(errors, []);
  console.log(
    "All native/WASM probes, restart, invalid job and coverage navigation passed.",
  );
} finally {
  await browser.close();
}
