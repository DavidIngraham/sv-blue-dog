// Browser timing screen, invoked through pages.mjs on an isolated release tree.
// Keep all real workers and transport running. Vary only the paint area of the
// selected truth viewport. Record operator and solver timing independently.
import assert from "node:assert/strict";

// Validate the draw index against each unmodified CAD palette. This check is
// local only. Nothing about imported geometry is exposed through telemetry.
export async function exteriorCheck(sim) {
  const { readFile } = await import("node:fs/promises");
  const { join } = await import("node:path");
  const { exterior } = await import("../../../simulation/replay/vessel.mjs");
  const { replaceTail } = await import("../sim/platform.js");
  const data = JSON.parse(await readFile(join(sim, "cartridge.json")));
  const kit = JSON.parse(await readFile(join(sim, "platform.json")));
  const roots = data.renderer.production.roots;
  const counts = {};
  const assembly = (label, group, layer, present, hidden) => {
    const [vertices, raw, parts] = layer;
    const visible = exterior(group, ...layer);
    const selected = new Set(visible);
    const names = new Set();
    let i = 0;
    for (const [name, n] of parts) {
      for (let j = i; j < i + n; j++) {
        if (selected.has(j)) names.add(name);
      }
      i += n;
    }
    for (const name of present) assert(names.has(name), label + " lacks " + name);
    for (const name of hidden) assert(!names.has(name), label + " shows " + name);
    assert.equal(i * 3, vertices.length);
    assert(visible.length > 0 && visible.length < raw.length);
    assert.deepEqual(visible, raw.filter(v => selected.has(v)));
    counts[label] = [raw.length / 3, visible.length / 3];
  };
  const keel = ["Closed hull", "Ballast shoe", "Sealed blade"];
  assembly("loaded", "K1", roots.K1, [...keel, ...kit.removed], ["K1 blank"]);
  assembly("blank", "K1", replaceTail(roots.K1, kit), [...keel, "K1 blank"], kit.removed);
  for (const key of ["Rig960", "Rig720"]) {
    assembly(key, "Wing", roots[key], ["Wing wrap", "Root cap", "Crown cap", "Spar"],
      ["M1-L crossed sheets", "Printed shell"]);
  }
  for (const key of ["Rudder", "W1G", "Spar", "Radio"]) {
    assert.equal(exterior(key, ...roots[key]), roots[key][1]);
  }
  return counts;
}

export async function pace(page, count, shot) {
  const environment = await page.evaluate(() => {
    const canvas = document.querySelector("#preview canvas");
    const gl = canvas.getContext("webgl2");
    const source = gl?.getExtension("WEBGL_debug_renderer_info");
    return {
      browser: navigator.userAgent,
      threads: navigator.hardwareConcurrency,
      renderer: source ? gl.getParameter(source.UNMASKED_RENDERER_WEBGL) : null,
      depthBits: gl?.getParameter(gl.DEPTH_BITS),
      displayScale: devicePixelRatio,
    };
  });
  async function phase(name, milliseconds) {
    const hidden = name === "collapsed";
    await page.evaluate((collapse) => {
      const canvas = document.querySelector("#preview canvas");
      if (collapse) {
        canvas.dataset.restoreDisplay=canvas.style.display;
        canvas.style.setProperty("display", "none", "important");
      } else if (canvas.dataset.restoreDisplay!==undefined) {
        canvas.style.display=canvas.dataset.restoreDisplay;
        delete canvas.dataset.restoreDisplay;
      }
    }, hidden);
    await page.waitForTimeout(1700);
    const result = await page.evaluate(async (length) => {
      const {fleet} = await import(new URL("../station.js",document.querySelector('script[src$="ops/entry.js"]').src).href);
      const root = document.querySelector("#preview");
      const canvas = root.querySelector("canvas");
      const count = (el, key) => {
        const times = [];
        let prior = el.getAttribute(key);
        const watch = new MutationObserver(() => {
          const current = el.getAttribute(key);
          if (prior !== current) times.push(performance.now());
          prior = current;
        });
        watch.observe(el, {attributeFilter:[key]});
        return () => {
          watch.disconnect();
          return times;
        };
      };
      const read = async () => {
        const s = await fleet({op:"snapshot",limit:1});
        return {
          wall: performance.now(),
          solver: Number(root.dataset.clock),
          sight: s.vessels.map(v=>v.status?.payload?.trial_s),
          received: s.vessels.map(v=>v.status?.utc_s),
          display: document.querySelector("#truth-data").innerText.replaceAll("\n"," "),
        };
      };
      const start = await read();
      const paints = count(canvas,"data-ns");
      const after = count(document.querySelector("#received-vessel"),"data-frame");
      await new Promise(resolve=>setTimeout(resolve,length));
      const end = await read();
      const updates = paints(), reported = after();
      const wall = (end.wall - start.wall)/1000;
      const rates = end.sight.map((s,i)=>(s-start.sight[i])/wall);
      return {
        wall, solver: (end.solver-start.solver)/wall,
        rates, received_s:end.received.map((t,i)=>t-start.received[i]),
        visible:[canvas.clientWidth, canvas.clientHeight],
        raster:[canvas.width, canvas.height],
        paintHz:updates.length/wall,
        longestPaintMs:Math.max(0,...updates.slice(1).map((v,i)=>v-updates[i])),
        poseHz:reported.length/wall,
        initial:start.display,final:end.display,
      };
    }, milliseconds);
    console.log(count, name, JSON.stringify(result));
    assert.equal(result.rates.length,count);
    assert(result.solver>0.1 && result.solver<1.6);
    assert(result.rates.every(Number.isFinite));
    assert.equal(result.visible[0]===0,hidden);
    if (!hidden) {
      assert(result.paintHz>0);
      assert(result.poseHz>0);
      assert(result.rates.every(rate=>rate>0));
    }
    return result;
  }
  const before = await phase("visible", 8400);
  const collapsed = await phase("collapsed", 7000);
  const restored = await phase("restored", 8400);
  await shot(String(count)+"-restored");
  const result = {environment,before,collapsed,restored};
  if (count===3) {
    await page.setViewportSize({width:1120,height:790});
    result.resized = await phase("resized", 8800);
    await shot("3-resized");
  }
  return result;
}
