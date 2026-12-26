// Isolated orthographic WebGL probes. No local service, DNS or user profile.
import { chromium } from "../../projects/simulation/replay/node_modules/playwright-core/index.mjs";
import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { join } from "node:path";
import assert from "node:assert/strict";
const root = fileURLToPath(new URL("./concept", import.meta.url));
const out = fileURLToPath(
  new URL("../../build/analysis/fleet-concept/", import.meta.url),
);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1620, height: 816 },
    offline: true,
    serviceWorkers: "block",
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.setContent(
    "<style>body{background:#18242b;display:flex;flex-wrap:wrap;align-items:flex-start;gap:3px}canvas{outline:1px solid #23516a}</style>",
  );
  for (const s of ["pose-reports", "observation", "pose-geometry", "pose"]) {
    await page.addScriptTag({ path: join(root, s + ".js") });
  }
  const answers = await page.evaluate(() => {
    const rows = [];
    const instances = [];
    const controls = (i, width, height, changes = {}, under = false) => {
      const c = document.createElement("canvas");
      c.style.width = width + "px";
      c.style.height = height + "px";
      document.body.append(c);
      const app = poseView(poseGeometry, c);
      const f = observations.read({
        vessel: "SC-0" + i,
        utcMs: observations.epoch,
      });
      const result = app.draw({ ...f, ...changes });
      if (under) app.underside();
      rows.push(result);
      instances.push(app);
    };
    controls(1, 550, 420);
    controls(3, 530, 415);
    controls(4, 510, 415);
    controls(3, 480, 360, {}, true);
    controls(2, 450, 360, { faults: ["Wind sensor", "Leak", "Cat-M"] });
    controls(1, 216, 154);
    controls(3, 260, 190);
    controls(6, 135, 140);
    globalThis.instances = instances;
    return rows;
  });
  await page.screenshot({ path: join(out, "pose-atlas.png") });
  const probes = await page.evaluate(() => {
    const app = instances[0],
      c = document.querySelector("canvas");
    const ctx = c.getContext("2d");
    const reference = observations.read({
      vessel: "SC-01",
      utcMs: observations.epoch,
    });
    function pixels(extra) {
      app.draw({ ...reference, heave: 0, navLights: false, ...extra });
      return ctx.getImageData(0, 0, c.width, c.height).data;
    }
    // Chrome can move the backing canvas on repeated readback. Exercise
    // that transition before comparing the presence of projected lights.
    pixels({navLights:true});
    pixels({navLights:null});
    const original = pixels({});
    function changed(f) {
      const a = pixels(f);
      let n = 0;
      for (let i = 0; i < a.length; i += 4)
        if (
          Math.abs(a[i] - original[i]) +
            Math.abs(a[i + 1] - original[i + 1]) +
            Math.abs(a[i + 2] - original[i + 2]) >
          60
        )
          n++;
      return n;
    }
    const result = {
      yaw: changed({ heading: reference.heading + 90 }),
      heave: changed({ heave: 0.05 }),
      wing: changed({ wing: 1 }),
      rudder: changed({ rudder: -0.5 }),
      reported: changed({ navLights: true }),
      unknown: changed({ navLights: null }),
      off: changed({ navLights: false }),
      sensor: changed({ faults: ["Wind sensor"] }),
      covered: changed({ faults: ["Cat-M", "Leak"] }),
      unknownFaults: app.draw({ ...reference, faults: ["Unknown module"] })
        .unlocated,
    };
    for (const p of instances) p.dispose();
    return result;
  });
  for (const name of [
    "yaw",
    "heave",
    "wing",
    "rudder",
    "reported",
    "sensor",
    "covered",
  ])
    assert.ok(probes[name] > 45, name);
  assert.equal(probes.unknown, probes.off);
  assert.ok(probes.reported > probes.off+500);
  assert.deepEqual(probes.unknownFaults, ["Unknown module"]);
  console.log("Renderer probes, changed pixels:", probes);
  assert.deepEqual(errors, []);
  assert.ok(
    answers.slice(0, -1).every((q) => !q.absent && !q.unlocated.length),
  );
  assert.equal(answers.at(-1).absent, true);
} finally {
  await browser.close();
}
