// Smoke-test a freshly packaged "sail rough --swell --browser" without a server.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
import { readFile } from "node:fs/promises";

const dir = resolve(process.argv[2]);
const browser = await chromium.launch({
  channel: "chrome",
  headless: true,
  args: [
    "--enable-unsafe-swiftshader",
    "--disable-background-networking",
    "--disable-sync",
  ],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1376, height: 864 },
    offline: true,
  });
  const errors = [];
  page.on("console", (m) => {
    if (m.type() === "error") {
      console.log(m.text());
      errors.push(m.text());
    }
  });
  page.on("pageerror", (err) => {
    console.log(err);
    errors.push(err.message);
  });
  page.on("request", (r) => {
    if (/^https?:/.test(r.url())) errors.push(r.url());
  });
  await page.goto(pathToFileURL(resolve(dir, "sail.html")).href);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const frame = async () =>
    Number(await page.locator("canvas").getAttribute("data-ns"));
  const waitTime = (ms) =>
    page.waitForFunction(
      (t) => +document.querySelector("canvas").dataset.ns >= t,
      ms * 1e6,
      { timeout: 60000 },
    );
  await waitTime(1250);
  await button("Pause").click();
  await page.screenshot({ path: resolve(dir, "river.png") });
  const paused = await frame();
  assert(paused > 0);
  await button("Beam").click();
  await page.screenshot({ path: resolve(dir, "beam.png") });
  assert.equal(await frame(), paused);
  await button("Aerial").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await button("Chase").click();
  await page.screenshot({ path: resolve(dir, "mobile.png") });
  await page.setViewportSize({ width: 1376, height: 864 });
  assert.equal(await frame(), paused);
  const error = Number(await page.locator("canvas").getAttribute("data-error"));
  assert(error <= 1e-4);
  await button("Telemetry").click();
  const job = JSON.parse(await readFile(resolve(dir, "batch.json"))).jobs[0];
  if (paused < 6000e6) {
    await page.getByText("Estimate unavailable").waitFor();
    assert.equal(
      await page.locator('[data-heave="estimate"]').getAttribute("d"),
      "",
    );
  }
  if (job.sensor) await page.getByText("Navigation · MEMS EKF").waitFor();
  const initial = job.rig;
  if (job.power) await page.getByText("Power · load bus").waitFor();
  if (job.dynamic_power)
    await page.getByText("State and drives · V2").waitFor();
  if (job.worm) {
    const drive = page.getByText(/Brushless wing · .*worm drive/);
    await drive.scrollIntoViewIfNeeded();
    await page.getByText(/q \/ d current/).waitFor();
    if (job.worm.v2) await page.getByText(/Drive health · healthy/).waitFor();
    await page.screenshot({ path: resolve(dir, "worm.png") });
  }
  const x = initial.mast;
  const station =
    x === 0
      ? "0 cm"
      : Math.abs(x * 100).toFixed(1) + " cm " + (x < 0 ? "aft" : "forward");
  await page.getByText(station + " of midships ·").waitFor();
  await page.screenshot({ path: resolve(dir, "rig.png") });
  const wing = job.section;
  if (wing)
    await page
      .getByText("Wing section · CAD ×" + wing.scale.toFixed(1))
      .waitFor();
  await button("Close").click();
  await page.getByLabel("Recorded history").press("Home");
  await page.waitForFunction(
    () => document.querySelector("canvas").dataset.ns === "0",
  );
  await button("Play").click();
  await page.getByLabel("Time scale").selectOption("10");
  await waitTime(Math.max(8000, paused / 1e6 + 100));
  await button("Telemetry").click();
  const heave = page.locator('[data-heave="estimate"]');
  assert.match(await heave.getAttribute("d"), /^M.*L/);
  if (job.estimation_trial || job.estimators) {
    await page.getByText("Estimation trial", { exact: true }).waitFor();
    if (job.estimators)
      await page.getByText("Tracking · " + job.estimators.tracking).waitFor();
    if (["predictive", "economy"].includes(job.policy)) {
      await page
        .getByText("Local contact estimates", { exact: true })
        .waitFor();
    }
  }
  if (job.sensor) {
    const age = (await page.getByText(/State age/).textContent()).match(
      /State age (\d+) ms/,
    );
    await page.getByText(new RegExp("· " + age[1] + " ms old")).waitFor();
  }
  await heave.scrollIntoViewIfNeeded();
  await page.screenshot({ path: resolve(dir, "heave.png") });
  await button("Close").click();
  await page.getByLabel("Time scale").selectOption("1");
  await button("Trial setup").click();
  if (job.dynamic_power) {
    assert.equal(await page.getByLabel("Electrical model").inputValue(), "v2");
    assert.equal(
      await page.getByLabel("Control profile").inputValue(),
      job.low_power_control || "economy",
    );
  }
  const layout = page.getByLabel("Rig layout");
  if (await layout.locator('option[value="trial"]').count()) {
    await layout.selectOption("reference");
    await button("Launch trial").click();
    await waitTime(200);
    await button("Telemetry").click();
    await page.getByText(/17.8 cm aft of midships/).waitFor();
    await button("Close").click();
    await button("Trial setup").click();
    await layout.selectOption({ label: "Midships" });
    await button("Launch trial").click();
    await waitTime(200);
    await button("Telemetry").click();
    await page.getByText("0 cm of midships ·").waitFor();
    await button("Close").click();
    await button("Trial setup").click();
    await layout.selectOption("trial");
  }
  await page.getByLabel("Scenario", { exact: true }).selectOption("dropout");
  if (wing?.installation) {
    await page.getByText(/WING TRIAL/).waitFor();
    assert.equal(await layout.count(), 0);
    assert.equal(
      await page.getByLabel("Wing section", { exact: true }).count(),
      0,
    );
  } else if (wing) {
    const section = page.getByLabel("Wing section", { exact: true });
    await section.selectOption("proxy");
    await button("Launch trial").click();
    await waitTime(200);
    await button("Telemetry").click();
    await page.getByText("Wing section · Symmetric proxy").waitFor();
    await button("Close").click();
    await button("Trial setup").click();
    await section.selectOption(String(wing.scale));
  }
  if (job.power) {
    await page.getByLabel("Solar generation").selectOption("on");
    await page.getByLabel("Sun elevation", { exact: true }).fill("45");
    await page.getByLabel("Sun azimuth", { exact: true }).fill("180");
    if (wing?.version === 2 && !job.worm) {
      await page.getByLabel("Loaded wing rate", { exact: true }).fill("0.6");
      wing.installation.rate = 0.6;
      if (wing.installation.neutralRad > 0)
        await page.getByLabel("Guidance").selectOption("upwind");
    }
  }
  if (job.worm) {
    assert(await page.getByLabel("Guidance").isDisabled());
    assert(await page.getByLabel("Electrical model").isDisabled());
  } else await page.getByLabel("Guidance").selectOption("ensemble");
  await page.getByLabel("Random seed").fill("812");
  await page.getByLabel("Significant height", { exact: true }).fill("0.10");
  await page.screenshot({ path: resolve(dir, "setup.png") });
  await button("Launch trial").click();
  await page.getByLabel("Time scale").selectOption("10");
  await page.locator("article").waitFor({ timeout: 90000 });
  await page.getByText("await team").waitFor();
  await button("Inspect results").click();
  // Dropout has outlasted the whole visible window for the primary filter.
  if (job.sensor) {
    await page.getByText("Estimate unavailable").waitFor();
    assert.equal(await heave.getAttribute("d"), "");
  }
  async function download(name, file) {
    const promise = page.waitForEvent("download");
    await button(name).click();
    const path = resolve(dir, file);
    await (await promise).saveAs(path);
    return JSON.parse(await readFile(path));
  }
  const batch = await download("Export native job", "exported.json");
  const trace = await download("Export trace", "trace.json");
  assert.equal(batch.jobs[0].seed, 812);
  assert.equal(batch.jobs[0].scenario.hs, 0.1);
  assert.deepEqual(trace.job, batch.jobs[0]);
  assert.equal(trace.trace.heave_profile.packetVersion, job.sensor ? 2 : 1);
  assert.equal(batch.jobs[0].navigation, job.navigation);
  assert.deepEqual(batch.jobs[0].sensor, job.sensor);
  if (job.worm) {
    assert.deepEqual(trace.trace.worm_profile, job.worm);
    assert.deepEqual(trace.job.worm, job.worm);
    assert.equal(trace.job.policy, "economy");
    assert(trace.trace.frames.every((f) => Number.isFinite(f.worm.iqA)));
    const w = trace.metrics.worm;
    assert(w.meanW > w.standbyW && w.peakW > w.meanW);
    assert(Math.abs(w.busWh - trace.metrics.dynamic_power.wh.wing) < 1e-8);
    assert.deepEqual(trace.job.dynamic_power, job.dynamic_power);
    if (job.worm.v2) {
      const h = trace.trace.worm_health_profile;
      assert.equal(h.version, 1);
      assert(trace.trace.received.some((x) => x.channel === h.channel));
      assert(trace.trace.frames.every((f) => f.worm_health));
      assert(w.gateWh > 0);
      assert(w.ripplePpA > 0);
    }
  } else if (job.dynamic_power) {
    assert(!trace.job.dynamic_power && !trace.job.low_power_control);
    assert(!trace.metrics.dynamic_power);
  }
  if (job.estimators) {
    assert.deepEqual(batch.jobs[0].estimators, {
      ...job.estimators,
      tracking: "baseline",
    });
    assert(trace.metrics.effects && trace.metrics.duties);
  }
  assert(trace.metrics.heave.comparisons > 0);
  if (job.sensor) {
    assert(trace.metrics.navigation.comparisons > 0);
    assert(trace.trace.received.every((p) => p.version === 2));
    assert(trace.trace.received.some((p) => p.channel === 5));
  }
  if (job.estimation_trial) {
    assert.equal(batch.jobs[0].estimation_trial, true);
    assert(
      trace.trace.wave_profile &&
        trace.trace.contact_profile &&
        trace.trace.current_profile,
    );
    assert(trace.metrics.forecast && trace.metrics.current);
  }
  assert.deepEqual(batch.jobs[0].rig, initial);
  // A JSON export writes negative zero (closed skin ordinate) as zero.
  assert.deepEqual(
    batch.jobs[0].section,
    wing && JSON.parse(JSON.stringify(wing)),
  );
  assert.equal(trace.pivot, initial.pivot);
  assert.equal(trace.config.mast, initial.mast);
  assert.equal(trace.config.cg[0], initial.cgX);
  if (wing?.installation) {
    assert.deepEqual(trace.config.cg, wing.installation.cg);
    assert.equal(trace.config.mass, wing.installation.mass);
    if (wing.version === 2) {
      assert.equal(initial.pivot, 0.5);
      assert(
        wing.shape.every(
          (p, i) =>
            p[1] === wing.shape.at(-1 - i)[1] &&
            p[2] === wing.shape.at(-1 - i)[2],
        ),
      );
      for (const f of trace.trace.frames) {
        assert(
          Math.abs(f.sail - f.encoder - wing.installation.neutralRad) < 1e-10,
        );
        assert(Math.abs(f.encoder) <= 1.570001);
      }
    }
  }
  assert.equal(trace.metrics.fault, "Stale");
  if (job.power) {
    assert.equal(trace.job.power.solar, true);
    const meter = trace.metrics.power;
    assert.deepEqual(trace.trace.frames.at(-1).power, meter);
    assert(Math.abs(meter.wh.battery - trace.metrics.used_wh) < 1e-7);
    assert(meter.wh.solar >= 0 && meter.wh.solar <= meter.wh.unshaded);
    assert(meter.wh.wing > 0 && meter.wh.compute > 0);
  }
  assert.equal(trace.metrics.retrieval_requests, 1);
  assert.equal(trace.trace.frames.at(-1).ns, trace.metrics.time_ms * 1e6);
  assert(trace.trace.received.length > 50);
  assert.deepEqual(errors, []);
  console.log({
    paused,
    error,
    terminal: trace.metrics.terminal,
    frames: trace.trace.frames.length,
    packets: trace.trace.received.length,
  });
} finally {
  await browser.close();
}
