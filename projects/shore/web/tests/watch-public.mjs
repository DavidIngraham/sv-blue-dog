// Browser assertions shared by the packaged field station and static replay.
// Even the hosting service with a signed-in owner must stay a public-only reader.
import { strict as assert } from "node:assert";

const client = new Set([
  "", "index.html", "base.css", "display.js", "science.js", "river.svg",
  "ops/entry.js", "ops/watch.js", "ops/watch.css", "ops/workspace.js",
  "ops/deck.js", "ops/chart.js", "ops/reach.js", "ops/terrain.js",
  "ops/deck.css", "ops/plotter.css", "ops/telemetry-panel.css",
  "brand/blue-dog-small-on-blue.svg", "brand/blue-dog.svg",
  "brand/ink/blue-dog-small-white.svg", "brand/ink/blue-dog-wide-white.svg",
  "geography/region.json", "geography/imagery.jpg", "geography/relief.bin",
  "geography/engine.js", "cesium/index.js", "cesium/Cesium.js",
]);

export function publicFile(relative, hosted) {
  return client.has(relative) ||
    /^cesium\/(Assets|Widgets|ThirdParty|Workers)\//.test(relative) ||
    (hosted ? /^api\/v1\/public\/(tracks|science|changes)$/.test(relative) :
      relative === "recording.json");
}

export async function readOnly(page, source) {
  await page.locator('#station[data-view="public"][data-source="' + source + '"][data-points]').waitFor({state:"attached"});
  assert(await page.locator("#map").isVisible() ||
    await page.locator("#terrain-layer[data-ready=true]").isVisible(), "Fleet chart is missing");
  assert.equal(await page.locator(
    'form, input[type=password], a[href*="ops/"], #session:not(:empty), #simulation, #truth-model, [data-act=dispatch], [data-act=controls], [data-act=loiter], #admin'
  ).count(), 0);
  const storage = await page.evaluate(async () => ({
    dbs: (await indexedDB.databases()).length,
    prefs: Object.values(localStorage).map(v => Object.keys(JSON.parse(v)).sort()),
    session: sessionStorage.length,
  }));
  assert.equal(storage.dbs, 0);
  assert.equal(storage.session, 0);
  for (const keys of storage.prefs)
    assert.deepEqual(keys, ["dims","dock","focus","panels"]);
}

export async function showPanel(page, panel, visible) {
  if (await page.locator(visible).isVisible()) return;
  await page.locator("#layout").click();
  await page.locator('#panels [data-hide="' + panel + '"]').click();
  await page.locator(visible).waitFor();
}

// A canvas and its labels can exist before Cesium has painted any terrain.
// Sample the actual rendered framebuffer, excluding DOM overlays. Require a
// varied image instead of accepting a uniform water colour or a blank frame.
export async function terrainVisible(page) {
  await page.locator("#terrain-layer[data-ready=true]").waitFor({timeout:40000});
  await page.waitForFunction(() => {
    const source = document.querySelector("#terrain-layer canvas");
    if (!source?.width || !source?.height) return false;
    const canvas = document.createElement("canvas");
    canvas.width = 64;
    canvas.height = 48;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
    const colors = new Uint32Array(ctx.getImageData(0, 0, canvas.width, canvas.height).data.buffer);
    const counts = new Map();
    for (const rgba of colors) counts.set(rgba,(counts.get(rgba) ?? 0) + 1);
    return counts.size > 100 && Math.max(...counts.values()) < colors.length * 0.85;
  }, undefined, {polling:250, timeout:15000});
}

export async function download(page, selector) {
  const ready = page.waitForEvent("download");
  await page.locator(selector).click();
  let data = "";
  for await (const block of await (await ready).createReadStream()) data += block.toString("utf8");
  assert(!/pose|service|config_id|epoch|virtual-bench|auth|command|device|private-|commission_id|calibration_id|token|faults|window_id/.test(data));
  return data;
}
