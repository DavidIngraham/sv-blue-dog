// Reproduce with the verified static package and Node.
// For each of installed, flat and light-flat run from the checkout root
// node projects/shore/web/tests/voyage.mjs <site> <mode> --compare > build/analysis/shore/matched-voyage-<mode>.json
// Then node reviews/fleet_gcs/return-trials.mjs <site> [--write]
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const root = "build/analysis/shore";
const site = process.argv[2] || join(root, "preview/fleet");
const source = join(site, "sim/cartridge.json");
const read = (path) => JSON.parse(readFileSync(path));
const sha = (path) =>
  createHash("sha256").update(readFileSync(path)).digest("hex");
const data = read(source);
const baseline = data.jobs[data.initial];
const dest = new URL("./return-trials.json", import.meta.url);
const results = {
  study:
    "SC-01 protected home leg after transit and five continuous seconds in the selected disk",
  scope:
    "Deterministic software comparison. A second instance uses only guarded direct objectives at the same timestamps. Both instances share the controller and sensor models. This does not establish physical arrival or award science credit.",
  date: "2026-12-19",
  node: process.version,
  model: baseline.sea.installed.identity,
  installedKg: baseline.sea.installed.massKg,
  chartRevision: data.meta.revision,
  localAxes:
    "East and north metres relative to launch. Times in vessel milliseconds. Wind and current in m/s. Height in m. Heading in radians counter-clockwise from east.",
  homeEN: [0, 0],
  regionOriginEN: baseline.reach.region.origin,
  sampleMs: 100,
  equality:
    "Ordered time, terminal state, controller estimate, actuator command and physical position. JSON rows with a trailing line feed per comparison.",
  sha256: {
    solver: data.wasm_sha256,
    cartridge: sha(source),
    chart: data.meta.sha256,
    cad: data.index,
    load: baseline.sea.installed.ledgerSha256,
    comparator: sha("projects/shore/web/tests/voyage.mjs"),
    host: sha(join(site, "sim/vessel.js")),
    engine: sha(join(site, "sim/engine.js")),
  },
  trials: [],
};
for (const mode of ["installed", "flat", "light-flat"]) {
  const run = read(join(root, `matched-voyage-${mode}.json`));
  assert.equal(run.mode, mode);
  assert.equal(run.cartridge, results.sha256.cartridge);
  assert.equal(run.solver, results.sha256.solver);
  assert.equal(run.review.ready, true);
  assert.equal(run.comparison.terminal, run.terminal);
  assert.deepEqual(run.comparison.targets.at(-1).target, results.homeEN);
  const phases = run.route.filter(
    (r, i, a) => !i || r.phase !== a[i - 1].phase,
  );
  const drift = run.route.find(
    (r) => r.mode === "Drift" && r.phase === "return",
  );
  results.trials.push({
    mode,
    settings: run.settings,
    seed: run.seed,
    goal: run.goal.args,
    transitions: phases.map(
      ({ phase, ms, pos, courseTarget, mode, fault, nav, reason }) => ({
        phase,
        ms,
        pos,
        courseTarget,
        mode,
        fault,
        nav,
        reason,
      }),
    ),
    firstDriftInThirtySecondSamples: drift,
    nearestObservedEstimateM: run.bestObservedOnReturnM,
    nearest: run.nearest,
    lostGrantWindowsMs: run.lostGrants,
    terminal: run.terminal,
    terminalMs: run.route.at(-1).ms,
    ...run.comparison,
  });
}
if (process.argv.includes("--write"))
  writeFileSync(dest, JSON.stringify(results, null, 2) + "\n");
else assert.deepEqual(read(dest), JSON.parse(JSON.stringify(results)));
console.log(
  results.trials.map((r) => [r.mode, r.terminal, r.terminalMs, r.frames]),
);
