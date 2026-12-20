// Run from the repository root with the generated solar.html and native study directory.
// Check the actual packaged web solver against native results. Small numeric
// differences can move a feedback controller across a decision threshold.
import { engine } from "../../projects/sailing/replay/engine.mjs";
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import assert from "node:assert/strict";
const [page, study] = process.argv.slice(2);
const read = (name) => JSON.parse(readFileSync(name, "utf8"));
const sha = (data) => createHash("sha256").update(data).digest("hex");
const index = read(join(study, "provenance.json"));
const native = read(join(study, "upwind.json"));
const reference = read("reviews/sailing_loop/gorge.json");
assert.equal(
  reference.artifacts["upwind.json"],
  sha(readFileSync(join(study, "upwind.json"))),
);
const html = readFileSync(page, "utf8");
const pv = JSON.parse(
  html.match(/<script[^>]+id="data"[^>]*>(.*?)<\/script>/s)[1],
);
const wasm = Buffer.from(pv.wasm, "base64");
const sim = await engine(wasm);
const setup = read(join(study, "setup.json"));
const sea = pv.installedWiring.seaTrial;
assert.deepEqual(pv.batch.config, setup.batch.config);
assert.deepEqual(sea, setup.trial);
const binary = "build/analysis/sailing-loop/target/release/river";
assert.equal(sha(readFileSync(binary)), index.binary);
const result = {
  hardwareAccepted: false,
  runtime: index.runtime,
  native: index.binary,
  wasm: sha(wasm),
  nativeResults: reference.artifacts["upwind.json"],
  groups: {},
};
const job = pv.installedScenes.upwind;
assert.deepEqual({ ...job, seed: 1, trace: false }, setup.base.upwind);

function nativeTrace(batch) {
  const program =
    process.platform === "win32"
      ? ["wsl.exe", "-d", "Ubuntu-24.04", "--exec", "./" + binary]
      : ["./" + binary];
  const r = spawnSync(program[0], program.slice(1), {
    input: JSON.stringify(batch),
    maxBuffer: 256 * 1024 * 1024,
  });
  if (r.error) throw r.error;
  assert.equal(r.status, 0, r.stderr.toString().slice(-400));
  return JSON.parse(r.stdout)[0];
}

function compare(batch, row) {
  // Reissue the very same bytes on Linux, including JSON handling of -0.
  const trace = nativeTrace(batch);
  assert.equal(trace.metrics.integrated.valid, row.valid);
  assert.equal(trace.metrics.used_wh, row.wh);
  sim.start(batch);
  const events = {};
  let metrics;
  for (const n of trace.trace.frames) {
    const step = sim.advance(n.ns / 1e6),
      w = step.frame;
    const d = Math.hypot(...w.p.map((x, i) => x - n.p[i]));
    function event(key, values) {
      events[key] ??= { ms: n.ns / 1e6, values };
    }
    for (const t of [0, 1e-10, 1e-7, 1e-4, 1e-2, 1])
      if (d > t) event("positionErrorM>" + t, d);
    for (const k of ["rudder", "sail", "heading", "mode"])
      if (n.command[k] !== w.command[k]) event(k, [n.command[k], w.command[k]]);
    for (const k of ["ms", "speed"])
      if (n.wind_solution?.[k] !== w.wind_solution?.[k])
        event("wind." + k, [n.wind_solution?.[k], w.wind_solution?.[k]]);
    if (n.eta !== w.eta) event("surfaceM", [n.eta, w.eta]);
    if (n.integrated.valid !== w.integrated.valid)
      event("reading", [n.integrated.valid, w.integrated.valid]);
    if (step.metrics) {
      metrics = step.metrics;
      break;
    }
  }
  metrics ??= sim.advance(3600000).metrics;
  result.firstDivergence = {
    seed: row.seed,
    batch: sha(JSON.stringify(batch)),
    order: ["native", "web"],
    events,
  };
  return metrics;
}

for (const [arm, spanM, survey] of [
  ["selective-full", sea.installedSpanM, job.survey],
  ["optimized", sea.intermediateSpanM, pv.installedWiring.shortSurvey],
]) {
  const rows = [];
  for (const n of native[arm].rows) {
    const probe = arm === "optimized" && n.seed === 4203;
    const j = {
      ...job,
      trace: probe,
      seed: n.seed,
      sea: { ...sea, spanM },
      survey,
    };
    const b = { ...pv.batch, jobs: [j] };
    const m = probe ? compare(b, n) : sim.score(b);
    rows.push({
      seed: n.seed,
      native: {
        terminal: n.terminal,
        seconds: n.seconds,
        valid: n.valid,
        wh: n.wh,
      },
      web: {
        terminal: m.terminal,
        seconds: m.time_ms / 1000,
        valid: m.integrated.valid,
        wh: m.used_wh,
        knockdown: m.domain.knockdown_ms,
        stall: m.worm_health.reason === "stall",
        fault: m.fault,
        collision: m.collision,
        exclusion: m.entered_exclusion,
        reserve: m.reserve_margin_wh,
      },
    });
  }
  assert.deepEqual(
    rows.map((r) => r.seed),
    index.confirmation,
  );
  result.groups[arm] = rows;
  const clear = rows
    .map((r) => r.web)
    .filter(
      (m) =>
        m.terminal === "finish" &&
        m.fault === "None" &&
        m.knockdown == null &&
        !m.exclusion &&
        !m.collision &&
        m.reserve > 0,
    );
  console.log(
    arm,
    "web finishes",
    clear.length,
    "valid",
    clear.reduce((a, m) => a + m.valid, 0),
    "net Wh",
    rows.reduce((a, r) => a + r.web.wh, 0),
  );
}
writeFileSync(
  "reviews/sailing_loop/gorge-web.json",
  JSON.stringify(result, null, 2) + "\n",
);
