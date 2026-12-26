// node studies/steering/stability.mjs <fleet> [suite] [wasm profile.json] > runs.json
// One isolated preplanned departure per row. No station entry or mission credit.
import assert from "node:assert/strict";
import { readFileSync as read } from "node:fs";
import { createHash } from "node:crypto";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [fleet, suite = "paired", wasm, cfg, kitFile] = process.argv.slice(2);
const path = (name) => resolve(fleet, "sim", name);
const hash = (b) => createHash("sha256").update(b).digest("hex");
const cartridge = read(path("cartridge.json")),
  platform = read(path("platform.json"));
const d = JSON.parse(cartridge),
  blank = JSON.parse(platform);
const kit = !suite.startsWith('compact') && kitFile
  ? JSON.parse(read(kitFile))
  : suite === "rig"
    ? JSON.parse(read(path("solar.json"))).installedWiring.fits.storm
    : null;
const grid = suite.startsWith("compact") ? JSON.parse(read(cfg)) : null;
if (grid) assert.equal(grid.cartridge, hash(cartridge));
const profile = !grid && cfg ? JSON.parse(read(cfg)) : d.stability;
assert(profile);
const bytes = wasm ? read(wasm) : Buffer.from(d.wasm, "base64");
if (!wasm) assert.equal(hash(bytes), d.wasm_sha256);
const { engine } = await import(pathToFileURL(path("engine.js")));
const sim = await engine(await WebAssembly.compile(bytes));
const rows = [];
const modes = {
  Control: null,
  Reference: ["Reference"],
  Staged: ["Reference", true],
  Predict: ["Reference", true, true],
  Balance: ["Reference", true, true, true],
  Head: ["Head", true, true],
  Diverse: ["Diverse", true, true, true],
  Backup: ["Diverse"],
  Firmware: null,
  Hybrid: ["Diverse", true, true, true],
};
function binding(mode) {
  const tuple = modes[mode];
  if (!tuple) return;
  const [source, staged = false, predictive = false, balance = false] = tuple;
  return { profile, source, staged, predictive, balance };
}
async function run(i, mode, draw, setup = {}) {
  const { name: site, weather } = d.renderer.atlas.sites[i];
  const j = structuredClone((setup.blank ? blank : d).jobs[site]);
  if (setup.reef) {
    assert(!setup.blank && kit.sea.installed.identity === "SC-01-PV2-720");
    j.sea = structuredClone(kit.sea);
    j.integrated.probe = kit.probe;
    for (const k of ["worm", "helm_drive"]) {
      assert.equal(j[k].ratio, kit[k].ratio);
      j[k].wingInertiaKgM2 = kit[k].wingInertiaKgM2;
    }
  }
  const s = j.scenario;
  Object.assign(s, structuredClone(weather.Swell), {
    end: 80,
    wake_passage: false,
  });
  j.reach.policy.flow = s.current.slice(0, 2);
  j.reach.region.target = [80, 0];
  j.seed += 101 * i + 7919 * draw;
  if (setup.wind !== undefined) {
    const a = (setup.windDeg * Math.PI) / 180;
    s.wind = [setup.wind * Math.cos(a), setup.wind * Math.sin(a), 0];
    const h = Math.hypot(s.hs, s.jonswap.swell.hs) * (1 + 1e-12);
    s.hs *= setup.hs / h;
    s.jonswap.swell.hs *= setup.hs / h;
    s.jonswap.swell.period = setup.tp;
    s.jonswap.swell.direction = (setup.direction * Math.PI) / 180;
    s.gust = setup.gust;
  }
  if (setup.outage)
    j.integrated.events.push({
      fault: "Wind",
      start: setup.outage[0],
      end: setup.outage[1],
    });
  if (setup.imu)
    Object.assign(j.sensor, {
      imuGapStartMs: setup.imu,
      imuGapDurationMs: 600,
    });
  if (mode === "Firmware" || mode === "Hybrid") j.sea.windHead = "Firmware";
  const test = binding(mode);
  if (test) j.sea.stability = { ...test, ...setup.intervention };
  const design = grid?.candidates.find((x) => x.name === setup.name);
  const config = design?.config ?? {};
  if (design) {
    const c = design.config;
    j.sea.installed = design.installed;
    j.sea.studyCells = design.cells;
    assert(j.sea.studyCells.length > 0);
    Object.assign(j.rig, {arm:c.arm, keelX:c.keelX, cgX:c.cg[0]});
    Object.assign(j.section.installation, {mass:c.mass,cg:c.cg});
    j.integrated.fingerprint = c.loft.fingerprint;
    j.reach.policy.draft = Math.max(j.reach.policy.draft,c.depth+d.batch.config.span);
    j.sea.stability.profile = {...profile,rollStiffnessNm:design.stiffness};
  }
  if (setup.constrained) j.sea.stability.power = grid.power;
  const row = {
    mode,
    site,
    draw,
    seed: j.seed,
    fit: j.sea.installed.identity,
    setup,
    wind: s.wind,
    local: [s.hs, s.period, s.direction],
    swell: [
      s.jonswap.swell.hs,
      s.jonswap.swell.period,
      s.jonswap.swell.direction,
    ],
    enabled: 0,
    coast: 0,
    peak: 0,
    helmLimit: 0,
    active: 0,
    jibe: 0,
    predictiveJibe: 0,
    alternate: 0,
    shadow: 0,
    granted: null,
    terminal: "Limit",
    samples: 0,
    minWet: 1,
    peakDriveW: 0,
    driveWh: 0,
    clips: 0,
    over: 0,
    plannedW: 0,
  };
  row.input = hash(JSON.stringify(j));
  const input = { ...d.batch, config: {...d.batch.config,...config},jobs: [j] };
  const gate = sim.preview(input);
  if (setup.reef) {
    assert.equal(gate.permitted, false);
    assert.equal(gate.reason, "stress only");
    row.unreleased = true;
  } else if (!gate.permitted) {
    row.terminal = gate.reason || "Denied";
    rows.push(row);
    return;
  }
  sim.start(input);
  let start,
    sum = 0,
    previousAlt;
  for (let ms = 0; ms <= 60000; ms += 100) {
    const { frame: f, metrics } = sim.advance(ms);
    const v = f.stability,
      w = f.wind_solution,
      command = f.command,
      ok = f.supervisor.enabled;
    const age = w ? f.ns / 1e6 - w.ms : null;
    const roll = (f.roll * 180) / Math.PI;
    if (start === undefined) start = f.energy_j;
    row.peak = Math.max(row.peak, Math.abs(roll));
    sum += roll * roll;
    row.samples++;
    row.minWet = Math.min(row.minWet, f.forces_flu.rudder_wet ?? 1);
    if (f.integrated) {
      row.driveWh = f.integrated.drive_wh;
      row.peakDriveW = Math.max(row.peakDriveW, f.integrated.drive_w);
      row.serviceWh = f.integrated.service_wh;
      row.trip = f.integrated.trip;
    }
    if (v?.alternate_ms != null && v.alternate_ms !== previousAlt) {
      row.alternate++;
      previousAlt = v.alternate_ms;
    }
    if (ok) {
      assert(f.wind_fresh && age !== null && age <= 1000 && !v?.restrained);
      row.granted ??= ms;
      row.enabled++;
      if (Math.abs(f.rudder) >= 0.5) row.helmLimit++;
    }
    if (command.mode === "Jibe" && ok) row.jibe++;
    if (v?.forecast?.applied) {
      if (command.mode === "Jibe") row.predictiveJibe++;
      assert(
        ok &&
          ["Sail", "Jibe"].includes(command.mode) &&
          v.forecast.capture_ms === w.ms,
      );
      if (setup.constrained) {
        const p = v.forecast.demand;
        assert(p && p.peak_w <= grid.power.peakW + 1e-5 && p.mean_w <= grid.power.meanW + 1e-5);
        row.clips += +p.clipped;
        row.plannedW += p.mean_w;
        row.over += +(f.integrated.drive_w > grid.power.peakW);
      }
      row.active++;
    }
    if (v?.forecast && !v.forecast.applied) {
      assert(!ok && !f.wind_fresh);
      assert(
        Math.abs(v.forecast.load_nm) >
          profile.loadNoiseNm + Math.abs(profile.loadBiasNm),
      );
      row.shadow++;
    }
    if (f.wind_load?.coasting) {
      assert(!ok);
      row.coast++;
    }
    const stop =
      metrics?.terminal ??
      (f.supervisor.abort !== "None"
        ? f.supervisor.abort
        : f.supervisor.lost
          ? "Lost"
          : f.supervisor.finished
            ? "Finished"
            : null);
    if (stop || ms === 60000) {
      Object.assign(row, {
        ms: f.ns / 1e6,
        terminal: stop || "Limit",
        east: f.p[0],
        rms: Math.sqrt(sum / row.samples),
        netWh: (start - f.energy_j) / 3600,
        remainingWh: f.energy_j / 3600,
        age,
      });
      break;
    }
  }
  rows.push(row);
}
if (grid) {
  const [shard, count, draw] = (kitFile ?? "0,1,0").split(",").map(Number);
  const pool = grid.candidates.filter((x) => !process.argv[7] || process.argv[7].split(",").includes(x.name));
  for (const {name} of pool)
    for (const constrained of [false,true])
      for (let i = shard; i < 6; i+=count)
        await run(i, "Diverse", draw, {name,constrained});
} else if (suite === "limits") {
  for (const intervention of [{}, { fully_wet: true }, { instant: true }, { fully_wet: true, instant: true }])
    for (const mode of ["Diverse", "Balance"])
      for (let i = 0; i < 6; i++) await run(i, mode, 0, { intervention });
} else if (suite === "combined") {
  for (let i = 0; i < 6; i++) await run(i, "Diverse", 0);
} else if (suite === "paired" || suite === "pilot") {
  for (let i = 0; i < (suite === "pilot" ? 1 : 6); i++)
    for (const mode of Object.keys(modes)) await run(i, mode, 0);
} else if (suite === "screen") {
  // Sparse sensitivity screen. Vary one factor at a time in the first
  // block, then challenge crossing seas and payload changes at new seeds.
  const cases = [
    [3, 0, 2, 0, 0, 0],
    [6, 0.1, 2, 0, 0, 0.1],
    [10, 0.1, 2, 0, 0, 0.1],
    [13, 0.1, 2, 0, 0, 0.1],
    [16, 0.1, 2, 0, 0, 0.1],
    [10, 0.25, 2, 0, 0, 0.1],
    [10, 0.4, 2, 0, 0, 0.1],
    [10, 0.6, 2, 0, 0, 0.1],
    [10, 0.1, 1, 0, 0, 0.1],
    [10, 0.25, 4, 0, 0, 0.1],
    [10, 0.25, 2, 0, 45, 0.1],
    [10, 0.25, 2, 0, 90, 0.1],
    [10, 0.25, 2, 0, 180, 0.1],
    [10, 0.25, 2, 45, 90, 0.35],
    [10, 0.25, 2, 90, 45, 0.35],
    [10, 0.25, 2, 180, 180, 0.35],
  ];
  for (const [k, [wind, hs, tp, windDeg, direction, gust]] of cases.entries()) {
    const site = k < 13 ? 0 : k % 6;
    for (const mode of ["Control", "Diverse"])
      await run(site, mode, 19, { wind, hs, tp, windDeg, direction, gust });
  }
  for (let i = 0; i < 6; i++)
    for (const mode of ["Control", "Diverse"])
      await run(i, mode, 22, { blank: true });
} else if (suite === "boundary") {
  // Matched Hood River starts. The first two draws informed control
  // development. Draw 53 was reserved for a separate final check.
  for (const [wind, hs, tp] of [
    [10, 0.25, 2],
    [10, 0.35, 4],
    [13, 0.1, 2],
    [15, 0.1, 2],
    [16, 0.1, 2],
  ]) {
    for (const draw of [37, 41, 53])
      await run(0, "Diverse", draw, {
        wind,
        hs,
        tp,
        windDeg: 0,
        direction: 0,
        gust: 0.1,
      });
  }
} else if (suite === "rig") {
  for (let i = 0; i < 6; i++)
    for (const mode of ["Control", "Diverse"])
      await run(i, mode, 0, { reef: true });
} else if (suite === "faults") {
  for (const mode of ["Balance", "Diverse", "Hybrid"]) {
    await run(0, mode, 7, { outage: [0, 5000] });
    assert.equal(rows.at(-1).granted, null);
    assert.equal(rows.at(-1).terminal, "launch_inhibited");
    await run(0, mode, 7, { outage: [1000, 4000] });
    assert(rows.at(-1).granted != null);

    assert.equal(rows.at(-1).terminal, "Stale");
    await run(0, mode, 7, { outage: [3000, 7000] });
    // A different trim can unload the balance before the outage. Log
    // proposals only when load clears the floor, never require a gust.
    assert.equal(rows.at(-1).terminal, "Stale");
    await run(0, mode, 7, { outage: [1000, 4000], imu: 1100 });
    assert(!["finish", "Limit"].includes(rows.at(-1).terminal));
  }
  const losses = rows.filter((r) => r.terminal === "Stale" && !r.setup.imu);
  assert(
    losses.some((r) => r.shadow > 0) && losses.some((r) => r.shadow === 0),
  );
} else throw Error("Unknown suite");
console.log(
  JSON.stringify({
    suite,
    solver: hash(bytes),
    runtime: d.meta.runtime,
    cartridge: hash(cartridge),
    platform: hash(platform),
    engine: hash(read(path("engine.js"))),
    driver: hash(read(new URL(import.meta.url))),
    profile,
    modes,
    rows,
  }),
);
