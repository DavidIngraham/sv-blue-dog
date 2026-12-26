// Serve the static archive with any ordinary file server. No station sockets,
// production identities or test globals are injected into the application.
import { chromium } from "../../../simulation/replay/node_modules/playwright-core/index.mjs";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { join } from "node:path";

const base = process.env.BLUE_STATIC || "http://127.0.0.1:8173/fleet/";
const dir = process.env.BLUE_STATIC_LOG || "build/analysis/shore/static-check";
mkdirSync(dir, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "msedge",
  args: ["--enable-unsafe-swiftshader"],
});
const snap = (page) =>
  page.evaluate(async () => {
    const { fleet } = await import(new URL("../station.js",document.querySelector('script[src$="ops/entry.js"]').src).href);
    const r = await fleet({ op: "snapshot", limit: 4 });
    return r.vessels.map((v) => ({ id: v.id, e: v.status }));
  });
const send = (page, q) =>
  page.evaluate(async (q) => (await import(new URL("../station.js",document.querySelector('script[src$="ops/entry.js"]').src).href)).fleet(q), q);
const lives = (page) =>
  page.waitForFunction(
    () => Number(document.querySelector("#preview")?.dataset.clock) > 7,
    undefined,
    { timeout: 30000 },
  );
async function isolation(page) {
  // No physics worker can inadvertently flush the replay transition here.
  // Use a fresh worker and a disposable browser station within the context.
  const replayReset = await page.evaluate(async () => {
    const session = crypto.randomUUID();
    let worker;
    const ask = (request) =>
      new Promise((resolve, reject) => {
        worker.onmessage = ({ data }) =>
          data.error ? reject(Error(data.error)) : resolve(data.value);
        worker.onerror = reject;
        worker.postMessage({ id: 1, request });
      });
    const load = () => {
      worker = new Worker(new URL("../station-worker.js",document.querySelector('script[src$="ops/entry.js"]').src), { type: "module" });
      return ask({
        op: "init",
        session,
        vessels: [{ id: "sc01", label: "SC-01" }],
      });
    };
    const here = await load();
    await ask({
      op: "review",
      id: "pending",
      command: "hold",
      targets: ["sc01"],
      args: {},
    });
    const before = (await ask({ op: "snapshot" })).reviews.length;
    const replay = (await ask({ op: "snapshot", at: here.now })).replay;
    worker.terminate();
    const after = (await load()).reviews.length;
    worker.terminate();
    return [before, replay, after];
  });
  assert.deepEqual(replayReset, [1, true, 0]);
  const site = {
    id: "site-a",
    kind: "site",
    points: [[-121.4, 45.706]],
    name: "Science 1",
    base: 0,
  };
  await send(page, { op: "save", object: site });
  await send(page, {
    op: "save",
    object: { ...site, base: 1, name: "Science 2" },
  });
  assert.equal(await page.locator("[data-toggle=bench]").count(), 0);
  const r = await send(page, {
    op: "review",
    id: "halt-first",
    command: "hold",
    targets: ["sc01"],
    args: {},
  });
  assert.equal(r.results[0].state, "ready");
  const confirmed = await send(page, { op: "confirm", id: r.id });
  const issued = confirmed.results[0].task_id;
  assert.ok(issued, JSON.stringify(confirmed.results));
  let old;
  for (let attempt = 0; attempt < 40; attempt++) {
    old = (await snap(page))[0].e;
    if (old.payload.goal_state === "hold" && old.payload.task_id === issued)
      break;
    await page.waitForTimeout(300);
  }
  assert.equal(
    old.payload.task_id,
    issued,
    JSON.stringify((await send(page, { op: "snapshot", limit: 1 })).vessels[0]),
  );
  assert.equal(old.payload.goal_state, "hold");
  await page.reload();
  await lives(page);
  const restored = await send(page, { op: "snapshot" });
  assert.equal(restored.objects[0].rev, 2);
  const boat = restored.vessels[0];
  assert.ok(boat.tasks.some((t) => t.id === old.payload.task_id));
  assert.notEqual(boat.status.epoch, old.epoch);
  assert.equal(boat.status.payload.boot_epoch, old.payload.boot_epoch + 1);
  assert.ok(!boat.status.payload.task_id);
  assert.equal(boat.status.payload.mode, "Hold");
  assert.equal(boat.status.payload.leg_target, undefined);
  assert.equal(boat.blocked.loiter, null, "restart must allow a new reviewed leg");
  assert.match(await page.locator("#truth-boot").innerText(), /restarted/);
  // A same-origin popup inherits a copy of sessionStorage. It must still
  // have its own station even though the opener keeps the journal active.
  const popup = page.waitForEvent("popup");
  await page.evaluate(() => {
    window.open(location.href, "_blank");
  });
  const duplicate = await popup;
  await lives(duplicate);
  const isolated = await send(duplicate, { op: "snapshot" });
  assert.equal(isolated.objects.length, 0);
  assert.equal(isolated.vessels[0].tasks.length, 0);
  assert.equal(isolated.vessels[0].status.payload.boot_epoch, 1);
  await duplicate.close();
  await page.goto(base + "?boats=3&fresh=1");
  await lives(page);
  const fresh = await send(page, { op: "snapshot" });
  assert.equal(fresh.objects.length, 0);
  assert.equal(fresh.vessels[0].tasks.length, 0);
  assert.ok(!page.url().includes("fresh="));
  console.log(
    "Scoped restore, boot change, task isolation, copied tab and fresh session passed",
  );
}
async function check(n) {
  const context = await browser.newContext({
    viewport: { width: 1680, height: 1030 },
    serviceWorkers: "block",
  });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e.message);
    console.log(String(e.stack || e).slice(0, 300));
  });
  page.on("console", (m) => {
    if (m.type() === "error") {
      console.log(m.text().slice(0, 160));
      errors.push(m.text().slice(0, 160));
    }
  });
  await context.route("**/*", (route) => {
    const url = route.request().url();
    if (
      !url.startsWith(base) ||
      route.request().method() !== "GET" ||
      url.includes("/api/")
    ) {
      errors.push("Unexpected request " + url);
      return route.abort();
    }
    return route.continue();
  });
  try {
    const start = Date.now();
    await page.goto(base + "?boats=" + n);
    await lives(page);
    const one = await snap(page);
    const timings = () =>
      page.evaluate(() => [
        performance.now(),
        Number(document.querySelector("#preview canvas").dataset.ns) / 1e9,
      ]);
    const [t0, clock0] = await timings();
    assert.equal(one.length, n);
    console.log(
      n,
      "ready ms",
      Date.now() - start,
      "reports",
      one.map((v) => v.e?.payload?.trial_s),
    );
    await page.waitForTimeout(9500);
    const two = await snap(page);
    const [t1, clock1] = await timings();
    const dt = (t1 - t0) / 1000;
    const progressed = clock1 - clock0;
    console.log(
      n,
      "after",
      two.map((v) => v.e?.payload?.trial_s),
      "elapsed",
      dt,
      "advanced",
      progressed.toFixed(2),
      "rate",
      (progressed / dt).toFixed(2),
      await page.locator("#truth-data").textContent(),
    );
    assert.ok(two.every((v) => v.e?.payload?.pose?.ms > 7000));
    assert.equal(
      new Set(two.map((v) => v.e.payload.lat_deg + ":" + v.e.payload.lon_deg))
        .size,
      n,
    );
    assert.equal(new Set(two.map((v) => v.e.source_id)).size, n);
    assert.equal(
      new Set(
        two.map((v) =>
          [
            v.e.payload.heading_deg,
            v.e.payload.heel_deg,
            v.e.payload.pose.h,
          ].join(","),
        ),
      ).size,
      n,
    );
    console.log(
      "Received [id, heading, heel, heave mm]",
      two.map((v) => [
        v.id,
        v.e.payload.heading_deg,
        v.e.payload.heel_deg,
        v.e.payload.pose.h,
      ]),
    );
    assert.ok(two.every((v, i) => v.e.seq > one[i].e.seq));
    await page.screenshot({ path: join(dir, n + "-fleet.png") });
    if (n === 3 && !process.env.BLUE_QUICK) await isolation(page);
    assert.deepEqual(errors, []);
  } finally {
    await page.screenshot({ path: join(dir, n + "-final.png") });
    console.log(
      (
        await page
          .locator("#sim-status")
          .textContent({ timeout: 500 })
          .catch(() => page.locator("body").innerText())
      ).slice(0, 260),
    );
    await context.close();
  }
}
try {
  for (const n of (process.env.BLUE_BOATS || "3,6,12").split(",").map(Number))
    await check(n);
} finally {
  await browser.close();
}
