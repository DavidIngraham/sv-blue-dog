// Opt-in, one fixed public forecast GET per launch. Fresh headless browser.
// Run with the loopback review server on port 8172, or select --file instead.
import assert from "node:assert/strict";
import { chromium } from "../../projects/simulation/replay/node_modules/playwright-core/index.mjs";

const file = process.argv.includes("--file");
const request = process.argv.includes("--request");
const base = file
  ? new URL("concept/index.html", import.meta.url).href
  : "http://127.0.0.1:8172/";
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "chrome",
  headless: true,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const ctx = await browser.newContext({
    viewport: { width: 1720, height: 1024 },
    serviceWorkers: "block",
  });
  const page = await ctx.newPage();
  page.setDefaultTimeout(15000);
  const external = [],
    failures = [];
  let allowed = "";
  page.on("pageerror", (e) => failures.push(e.message));
  await ctx.route("**/*", async (route) => {
    const q = route.request(),
      url = q.url();
    if (url.startsWith(new URL(".", base).href)) return route.continue();
    external.push(q);
    if (allowed && url === allowed && external.length === 1)
      return route.continue();
    return route.abort();
  });
  await page.goto(base);
  await page.locator("#layers").click();
  await page.locator('[data-sheet="Weather"]').click();
  await page
    .locator("#sources")
    .getByText(/Archive ·/)
    .first()
    .waitFor();
  const snap = () => page.evaluate(() => globalThis.FleetWeather.snapshot());
  const initial = await snap();
  assert.equal(initial.source, "archive");
  assert.equal(initial.samples.length, 5);
  assert.equal(external.length, 0);
  assert.ok(
    await page.locator('#sources a[href="https://open-meteo.com/"]').count(),
  );
  if (request) {
    await page.locator("#layers").click();
    allowed = await page.evaluate(() => globalThis.FleetWeatherArchive.url);
    assert.equal(new URL(allowed).origin, "https://api.open-meteo.com");
    await page.locator("#refresh").click();
    await page.waitForFunction(() => {
      const s = globalThis.FleetWeather.snapshot();
      return s.source === "api" && s.state !== "loading";
    });
    const field = await snap();
    assert.equal(external.length, 1);
    const q = external[0];
    assert.equal(q.method(), "GET");
    assert.equal(q.postData(), null);
    const headers = await q.allHeaders();
    for (const name of ["cookie", "authorization", "referer"])
      assert.equal(headers[name], undefined);
    const response = await q.response();
    console.log(
      file ? "file" : "loopback",
      response?.status() ?? q.failure()?.errorText,
      await response?.headerValue("access-control-allow-origin"),
      field.state,
      field.modelId,
      field.samples.length,
      "cells",
      field.validFrom && new Date(field.validFrom).toISOString(),
      field.retrieved && new Date(field.retrieved).toISOString(),
    );
    assert.equal(field.state, "ready");
    assert.ok(
      field.validFrom <= field.retrieved && field.retrieved < field.validTo,
    );
    assert.ok(field.samples.length + field.calm > 0);
    await page.locator("#sources").getByText(/API ·/).first().waitFor();
    await page.locator("#offline").click();
    assert.equal((await snap()).source, "archive");
    assert.equal(external.length, 1);
  }
  assert.deepEqual(failures, []);
  console.log("Weather preset OK,", external.length, "external request(s)");
} finally {
  await browser.close();
}
