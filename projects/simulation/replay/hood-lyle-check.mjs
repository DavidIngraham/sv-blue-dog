// Offline acceptance of the continuous chart, heading/ENU alignment and
// separately guarded preview. Uses the exact deployed single-file simulator.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { resolve, join } from "node:path";
import { pathToFileURL } from "node:url";
import { mkdirSync, readFileSync } from "node:fs";
const ledger = JSON.parse(
  readFileSync(
    new URL("../../vessel/assembly/candidates/reference/cad/Assembly-index.json", import.meta.url),
    "utf8",
  ),
);
const expected = (key) =>
  String(Object.values(ledger[key]).reduce((n, p) => n + p.bodies.length, 0));

const [source, dest] = process.argv.slice(2);
const folder = resolve(dest);
mkdirSync(folder, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "msedge",
  args: ["--enable-unsafe-swiftshader"],
});
const errors = [];
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    offline: true,
  });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("request", (r) => {
    if (/^https?:/.test(r.url())) errors.push(r.url());
  });
  page.setDefaultTimeout(20000);
  const btn = (name) => page.getByRole("button", { name, exact: true });
  const click = (name) => btn(name).click();
  const shot = (name) =>
    page.screenshot({ path: join(folder, "hood-lyle-" + name + ".png") });
  const loaded = () =>
    page.waitForFunction(
      () => +document.querySelector("canvas").dataset.ns >= 300000000,
    );
  try {
    await page.goto(pathToFileURL(resolve(source)).href);
    await loaded();
    const names = [
      "Hood River Bridge",
      "Koberg Beach",
      "Eighteenmile Island",
      "Mosier",
      "Memaloose Island",
      "Lyle Sandbar",
    ];
    for (const [i, name] of names.entries()) {
      if (i) {
        await click("Reach map");
        await page.getByLabel("Start site").selectOption(name);
        await click("Run guarded");
        await loaded();
      }
      await click("Pause");
      assert.match(await page.locator(".case").innerText(), new RegExp(name));
      assert.equal(await btn("Reach").getAttribute("aria-pressed"), "true");
      await shot(String(i));
      assert.equal(
        await page.locator("canvas").getAttribute("data-cad-bodies"),
        expected("parts"),
      );
      if (i === 0) {
        await click("W1G");
        await page.waitForFunction(
          () =>
            document.querySelector('[aria-pressed="true"]')?.textContent ===
              "W1G" ||
            [...document.querySelectorAll('[aria-pressed="true"]')].some(
              (el) => el.textContent === "W1G",
            ),
        );
        await shot("W1G");
        await click("Reach");
        const before = await page.locator("canvas").getAttribute("data-ns");
        await click("Chart");
        await page.getByLabel("Destination site").selectOption(names.at(-1));
        assert.equal(await btn("Run guarded").isDisabled(), true);
        assert.match(
          await page.locator(".withheld").innerText(),
          /Insufficient time/,
        );
        assert.ok(
          (
            await page.getByTestId("regional-path").getAttribute("points")
          ).split(" ").length > 100,
        );
        await shot("route");
        await click("Local chart");
        await page.getByText(/BD02 · 2 m cells/).waitFor();
        await page
          .getByLabel("Columbia River reach map")
          .click({ position: { x: 15, y: 15 } });
        await shot("tiles");
        await click("Close");
        assert.equal(
          await page.locator("canvas").getAttribute("data-ns"),
          before,
        );
      }
    }
    await click("Reach map");
    await page.getByLabel("Destination site").selectOption(names[0]);
    assert.equal(await btn("Run guarded").isDisabled(), true);
    assert.match(
      await page.locator(".withheld").innerText(),
      /Insufficient time/,
    );
    await click("Close");
    await click("Trial setup");
    await page.getByLabel("Simulation model").selectOption("storm");
    await page.getByLabel("Launch", { exact: true }).selectOption("Inverted");
    await click("Launch trial");
    await loaded();
    await click("Pause");
    assert.equal(
      await page.locator("canvas").getAttribute("data-cad-bodies"),
      expected("stormParts"),
    );
    await shot("storm");
    await page.setViewportSize({ width: 390, height: 844 });
    await click("Reach map");
    await shot("phone");
    await click("Close");
    assert.deepEqual(errors, []);
    console.log(
      "Offline six-site bridge-to-Lyle map, both route previews, detailed chart and storm fit passed",
    );
  } catch (e) {
    await shot("failure");
    console.error(
      errors,
      await page
        .locator("body")
        .innerText()
        .catch(() => ""),
    );
    throw e;
  }
} finally {
  await browser.close();
}
