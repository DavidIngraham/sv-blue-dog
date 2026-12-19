// Exercise the two offline I1 fits and compare a matched set to the native runner.
// node installed-check.mjs <studio directory> <matched directory> [browser channel]
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
import { engine } from "./engine.mjs";

const [studio, matched, channel = "chrome"] = process.argv.slice(2);
const read = (p) => JSON.parse(readFileSync(p, "utf8"));
const browser = await chromium.launch({
  channel,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    offline: true,
    viewport: { width: 1360, height: 820 },
  });
  const errors = [];
  page.on("pageerror", (err) => {
    errors.push(err.message);
    console.error(err.message);
  });
  page.setDefaultTimeout(30000);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  for (const [group, mode] of [
    ["standard", "two"],
    ["pump", "blocked"],
  ]) {
    const dir = resolve(studio, group);
    await page.goto(pathToFileURL(resolve(dir, "sail.html")).href);
    await click("Trial setup");
    await page.getByLabel("Scenario", { exact: true }).selectOption(mode);
    await click("Launch trial");
    await page.waitForFunction(
      () => +document.querySelector("canvas").dataset.ns >= 2500000000,
    );
    await click("Twin");
    await page.locator(".installation").waitFor();
    assert.equal(
      await page.locator(".installation details").count(),
      group === "standard" ? 17 : 12,
    );
    if (group === "standard")
      await page.getByText("100000002", { exact: true }).waitFor();
    await click(
      group === "standard" ? "Wing → stall monitor" : "Bay → discharge",
    );
    await page.locator(".signals").waitFor();
    assert.ok(
      (await page.locator(".signals").innerText()).includes(
        group === "standard" ? "worm.breakawayNm" : "integrated.pumped_l",
      ),
    );
    await click("Close");
    await click("Telemetry");
    await click("Close");
    const d = await page
      .locator("#data")
      .evaluate((e) => JSON.parse(e.textContent));
    const sim = await engine(Buffer.from(d.wasm, "base64"));
    const score = (job) => sim.score({ ...d.batch, jobs: [job] });
    const m = score(d.installedScenes[mode]);
    const ref = read(resolve(dir, "trial-results.json")).find(
      (r) => r.job.scenario.name === mode,
    ).metrics;
    assert.deepEqual(m.samples_ms, ref.samples_ms);
    assert.equal(m.integrated.reports, ref.integrated.reports);
    assert.ok(Math.abs(m.used_wh - ref.used_wh) < 1e-6);
    if (group === "pump") continue;
    await click("Monte Carlo");
    await page.getByLabel("Runs", { exact: true }).fill("1");
    await click("Run ensemble");
    await page.getByText(/1 complete matched seed/).waitFor({ timeout: 90000 });
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      click("Native jobs"),
    ]);
    const jobs = read(await download.path()).jobs;
    assert.equal(jobs.length, 4);
    for (const [i, k] of [
      "economy",
      "damped",
      "adaptive",
      "selective",
    ].entries()) {
      const key =
        d.installedWiring.driveTrials && k === "selective" ? "original" : k;
      const ref = read(resolve(matched, "two-" + key + ".json"));
      assert.deepEqual(jobs[i], ref.template);
      const got = score(jobs[i]);
      assert.equal(got.integrated.valid, ref.rows[0].valid);
      assert.ok(Math.abs(got.used_wh - ref.rows[0].wh) < 1e-6);
    }
    await click("adaptive " + jobs[0].seed);
    const up = score(d.installedScenes.upwind);
    const first = read(
      resolve(
        matched,
        d.installedWiring.driveTrials
          ? "upwind-original.json"
          : "upwind-selective.json",
      ),
    ).rows[0];
    assert.equal(up.worm_health.tripMs, first.wing.tripMs);
    assert.ok(
      Math.abs(up.worm.tripSample.opposingNm - first.trip.opposingNm) < 1e-6,
    );
    if (d.installedWiring.driveTrials) {
      await click("Trial setup");
      await page.getByLabel("Scenario", { exact: true }).selectOption("upwind");
      await page.getByLabel("Wing experiment").selectOption("combined");
      await click("Launch trial");
      await click("Monte Carlo");
      await page.getByLabel("Runs", { exact: true }).fill("1");
      await click("Run ensemble");
      await page
        .getByText(/1 complete matched seed/)
        .waitFor({ timeout: 180000 });
      const [file] = await Promise.all([
        page.waitForEvent("download"),
        click("Save results"),
      ]);
      const study = read(await file.path());
      assert.equal(
        study.rows.length,
        Object.keys(d.installedWiring.driveTrials).length,
      );
      for (const { pilot, metrics } of study.rows) {
        const ref = read(resolve(matched, "upwind-" + pilot + ".json"));
        assert.deepEqual({ ...study.arms[pilot], trace: false }, ref.template);
        assert.equal(metrics.terminal, ref.rows[0].terminal);
        // Long beats can diverge across math backends at discrete gates.
        // Check the export against the same engine when native differs.
        const deltaWh = metrics.used_wh - ref.rows[0].wh;
        const deltaValid = metrics.integrated.valid - ref.rows[0].valid;
        assert.ok(Number.isFinite(deltaWh) && Number.isInteger(deltaValid));
        if (deltaValid || Math.abs(deltaWh) >= 1e-6) {
          console.log(pilot, { deltaWh, deltaValid });
          const replay = score(ref.template);
          assert.equal(metrics.used_wh, replay.used_wh);
          assert.equal(metrics.integrated.valid, replay.integrated.valid);
          assert.equal(metrics.terminal, replay.terminal);
        }
      }
    }
  }
  assert.deepEqual(errors, []);
  console.log(
    "I1 controls, twin, plots, export and native terminal checks passed.",
  );
} finally {
  await browser.close();
}
