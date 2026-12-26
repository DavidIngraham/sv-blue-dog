// Reproduce the visual proposal in a fresh offline browser. No station, sockets
// or valid provider calls. The separate weather check covers optional real HTTP.
import { chromium } from "../../projects/simulation/replay/node_modules/playwright-core/index.mjs";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

const out = fileURLToPath(
  new URL("../../build/analysis/fleet-concept/", import.meta.url),
);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "msedge",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1600, height: 960 },
    offline: true,
    serviceWorkers: "block",
  });
  const errors = [],
    attempts = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => {
    if (/^https?:/.test(r.url())) attempts.push(r.url());
  });
  page.setDefaultTimeout(5500);
  const get = (s) => page.locator(s).first(),
    click = (s) => get(s).click(),
    text = (s) => get(s).innerText();
  const act = (s) => click("[data-act=" + s + "]"),
    focus = (id) => click('[data-vessel="SC-0' + id + '"]');
  const count = (s) => page.locator(s).count();
  const preset = async (name) => {
    await click("#layers");
    await click("[data-sheet=" + name + "]");
  };
  const shot = async (name) => {
    await page.mouse.move(7, 9);
    await page.waitForTimeout(180);
    await page.screenshot({ path: join(out, name + ".png") });
  };
  const seek = (value) =>
    get("#cursor").evaluate((el, n) => {
      el.value = n;
      el.dispatchEvent(new Event("input", { bubbles: true }));
    }, value);
  const drag = async (x, y, dx, dy) => {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + dx, y + dy, { steps: 8 });
    await page.mouse.up();
  };
  const readout = () => text("#inspect-content");
  const boot = async () => {
    await get(".member.selected").waitFor();
    await page.waitForTimeout(150);
  };
  await page.goto(new URL("concept/index.html", import.meta.url).href);
  await boot();
  assert.match(await readout(), /WIND VMG\s+−1\.6\s+CLOSING\s+\+1\.7/);
  await shot("sailing");
  const pose = () => text("#telemetry-panel");
  const panel = get("#telemetry-panel");
  assert.match(await pose(), /NAV ON/);
  assert.match(await pose(), /HEAVE EST/);
  assert(await get("#pose").isVisible());
  assert(+(await get("#heave-trace").getAttribute("data-samples")) > 5);
  assert.equal(await count('[data-vessel="SC-03"] .rx-alert'), 1);
  await shot("pose");
  await click("#instrument-switch");
  assert(await get(".instrument").isVisible());
  await click("#instrument-switch");
  await focus(2);
  assert.match(await pose(), /NAV OFF/);
  await focus(4);
  assert.match(await pose(), /NAV \?/);
  await focus(6);
  assert.match(await pose(), /NO POSE/);
  assert(await get("#pose").isHidden());
  assert.equal(await get("#heave-trace").getAttribute("data-samples"), "0");
  assert.match(await text("#heave-value"), /—/);
  await shot("missing-pose");
  await focus(3);
  assert.match(await text("#legend"), /±45/);
  await shot("layline");
  assert.match(await pose(), /HELM/);
  assert.match(await pose(), /NAV ON/);
  assert.match(await pose(), /255°/);
  await click("#pose-expand");
  await shot("pose-large");
  await click("#pose-under");
  await shot("under");
  await click("#pose-expand");
  await focus(5);
  assert.equal(await count(".sail-num"), 0);
  assert.match(await text("#legend"), /Stale/);
  assert(await get("#pose").isHidden());
  assert.match(await pose(), /STALE/);
  await shot("stale-pose");
  await focus(6);
  assert.match(await readout(), /No wind/);
  assert.match(await readout(), /SOG/);
  assert.doesNotMatch(await readout(), /ETA UTC/);
  await focus(1);
  await click("#layers");
  await shot("layers");
  await click('[data-layer="heading"]');
  assert.doesNotMatch(await text("#legend"), /HDG/);
  await click("[data-scope=Fleet]");
  await page.keyboard.press("Escape");
  await click("#inspect-content [data-units]");
  assert.match(await readout(), /kn/);
  await click(".readout");
  assert.equal(await count(".sail-data"), 0);
  await page.reload();
  await boot();
  assert.equal(await count(".sail-data"), 0);
  assert.match(await readout(), /kn/);
  await click("#layers");
  assert.equal(
    await get("[data-scope=Fleet]").getAttribute("aria-pressed"),
    "true",
  );
  await click("#close-layers");
  await click("#inspect-content [data-units]");
  console.log(
    "Sailing, conditional instruments, stale fix, upwind tack cues, declutter and saved choices",
  );
  await preset("Weather");
  await shot("weather");
  assert.equal(await count(".vector-tag.forecast"), 5);
  assert.equal(await count(".vector-tag.observations"), 6);
  assert.equal(await count(".vector-tag.local"), 1);
  await click("#layers");
  await click("[data-scope=Fleet]");
  assert.equal(await count(".vector-tag.local"), 4);
  await click("[data-layer=streaks]");
  assert.equal(await count(".vector-tag.forecast"), 5);
  const file = get("#measurements");
  await file.setInputFiles(
    fileURLToPath(new URL("w1g-example.json", import.meta.url)),
  );
  await get("#sources")
    .getByText(/File · replay/)
    .waitFor();
  assert.equal(await count(".vector-tag.observations"), 2);
  await shot("local-file");
  await file.setInputFiles({
    name: "bad.json",
    mimeType: "application/json",
    buffer: Buffer.from('[{"source":"<script>"}]'),
  });
  await get("#notice")
    .getByText(/Invalid/)
    .waitFor();
  assert.equal(await count(".vector-tag.observations"), 2);
  await seek(1150);
  await click("#layers");
  assert.equal(await count(".vector-tag.forecast,.vector-tag.observations"), 0);
  assert(await get("#refresh").isDisabled());
  assert(await get("#import").isDisabled());
  assert(await get("[data-tool=Loiter]").isDisabled());
  await click("#close-layers");
  await click("#latest");
  assert.equal(await count(".vector-tag.observations"), 2);
  await click("#layers");
  await click("#clear-import");
  assert.equal(await count(".vector-tag.observations"), 6);
  assert.deepEqual(attempts, []);
  await click("#refresh");
  await page.locator("#providers").getByText("error").waitFor();
  assert.equal(await count(".vector-tag.forecast"), 0);
  assert.equal(attempts.length, 1);
  assert.equal(new URL(attempts[0]).origin, "https://api.open-meteo.com");
  await click("#offline");
  assert.equal(await count(".vector-tag.forecast"), 5);
  await click("#close-layers");
  console.log(
    "Wind origins, historical trial import, invalid input, replay locks, offline refusal and archive recovery",
  );
  await preset("Sailing");
  const m = await get("#map").boundingBox();
  const pick = async (button = "left") =>
    page.mouse.click(m.x + 289, m.y + 485, { button });
  await drag(m.x + 630, m.y + 175, 62, 40);
  assert.equal(await count("[data-act=quick]"), 0);
  await click("[data-map=reset]");
  await pick("right");
  await act("quick");
  assert.match(await readout(), /Confirm loiter · SC-01/);
  await focus(5);
  assert.equal(await count("[data-act=dispatch]"), 0);
  await pick();
  assert(await get("[data-act=quick]").isDisabled());
  await act("assign");
  assert(await get('[data-target="SC-05"]').isDisabled());
  await act("all");
  await act("review");
  assert(await get('[data-target="SC-05"]').isDisabled());
  assert.equal(await count("[data-target]:not(:disabled)"), 5);
  await act("cancel");
  await focus(1);
  await pick();
  await act("quick");
  await seek(1120);
  assert.equal(await count("[data-act=dispatch]"), 0);
  await click("#latest");
  await pick();
  await act("quick");
  await act("dispatch");
  assert.match(await readout(), /Queued/);
  await page
    .locator("#inspect-content .chip")
    .getByText("Transit", { exact: true })
    .waitFor({ timeout: 8000 });
  assert.match(await readout(), /Applied/);
  await seek(1110);
  assert.doesNotMatch(await readout(), /Applied|Loiter here|Transit/);
  await page.waitForTimeout(9800);
  await click("#latest");
  assert.match(await readout(), /Loiter/);
  assert.match(await readout(), /Arrived/);
  assert.doesNotMatch(await readout(), /ETA UTC/);
  await click("[data-view=sim]");
  await click('[data-link="Offline"]');
  await get('[data-vessel="SC-01"] .link').getByText("Lost").waitFor();
  const baseline = await panel.getAttribute("data-capture");
  await click('[data-fault="Wind sensor"]');
  await click('[data-fault="Helm"]');
  await act("lights");
  await page.waitForTimeout(3500);
  assert.equal(await panel.getAttribute("data-capture"), baseline);
  assert.match(await pose(), /NAV ON/);
  assert.doesNotMatch(await pose(), /HELM|WIND SENSOR/);
  await shot("pose-disconnected");
  await click('[data-link="Auto"]');
  assert.match(await pose(), /NAV ON/);
  await page.waitForFunction(
    () => document.querySelector("#fault-state").innerText.includes("HELM"),
    null,
    { timeout: 7500 },
  );
  assert.match(await readout(), /No wind/);
  assert.match(await readout(), /SOG/);
  assert.match(await pose(), /NAV OFF/);
  await shot("pose-sim");
  await seek(1000);
  assert.doesNotMatch(await pose(), /HELM|WIND SENSOR/);
  assert.match(await pose(), /REPLAY/);
  const then = await panel.getAttribute("data-capture");
  await page.waitForTimeout(1200);
  assert.equal(await panel.getAttribute("data-capture"), then);
  await click("#latest");
  assert.match(await pose(), /HELM/);
  await click("#freeze");
  assert.match(await pose(), /PAUSED/);
  console.log(
    "Pan, context goal, stale group and focus disarm, transit through replay, arrival and sensor loss",
  );
  await page.reload();
  await boot();
  await click("[data-view=plan]");
  await act("edit");
  await get("#object-name").fill("North section");
  await act("save");
  await page.reload();
  await boot();
  await click("[data-object=Z01]");
  assert.match(await readout(), /Revision 4/);
  await click("[data-view=ops]");
  for (const [width, height, label] of [
    [1280, 800, "compact"],
    [900, 730, "tablet"],
    [390, 844, "mobile"],
  ]) {
    await page.setViewportSize({ width, height });
    await preset("Weather");
    await shot(label + "-weather");
    await preset("Sailing");
    if (width < 650)
      await click("#layout").then(() => click('#panels [data-hide="inspect"]'));
    await shot(label + "-sailing");
    assert(await get("#pose").isVisible());
    assert(
      await get("#pose-data").evaluate(
        (el) => el.scrollWidth <= el.clientWidth + 1,
      ),
    );
    await click("#pose-expand");
    await shot(label + "-pose");
    await click("#pose-expand");
    assert.equal(
      await page.evaluate(() => document.body.scrollWidth > innerWidth),
      false,
    );
    assert.match(await readout(), /WIND VMG/);
  }
  assert.equal(attempts.length, 1);
  assert.deepEqual(errors, []);
  console.log(
    "Revision persistence, layout changes, snapshots and offline network isolation passed",
  );
} finally {
  await browser.close();
}
