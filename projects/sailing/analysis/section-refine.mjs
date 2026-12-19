// Compare paired terminal states and scoring at two time resolutions. Endpoint
// distances use each run's own stop time, which can change during a maneuver.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { readFileSync, writeFileSync } from "node:fs";

function load(dir) {
  const study = JSON.parse(readFileSync(join(dir, "sections.json")));
  const bytes = readFileSync(join(dir, "results.json"));
  const sha = createHash("sha256").update(bytes).digest("hex");
  assert.equal(sha, study.provenance.artifacts["results.json"]);
  return { study, rows: JSON.parse(bytes) };
}
const coarse = load(process.argv[2]);
const fine = load(process.argv[3]);
for (const k of ["search", "selection", "study", "config", "rig"])
  assert.deepEqual(coarse.study[k], fine.study[k]);
for (const k of ["sources", "runtime", "executable"])
  assert.deepEqual(coarse.study.provenance[k], fine.study.provenance[k]);
assert.equal(coarse.rows.length, fine.rows.length);
const changed = {
  terminal: 0,
  near: 0,
  collision: 0,
  fault: 0,
  cells: 0,
  eligible: 0,
};
const endpoints = coarse.rows
  .map(({ job, metrics: a }, i) => {
    const { job: other, metrics: b } = fine.rows[i];
    assert.equal(job.step_ms, 10);
    assert.deepEqual({ ...job, step_ms: 5 }, other);
    for (const k in changed) changed[k] += Number(a[k] !== b[k]);
    return {
      row: i,
      name: job.scenario.name,
      scale: job.section.scale,
      seed: job.seed,
      stopMs: [a.time_ms, b.time_ms],
      distanceM: Math.hypot(...a.position.map((p, j) => p - b.position[j])),
    };
  })
  .sort((a, b) => a.distanceM - b.distanceM);
const n = endpoints.length;
const report = {
  jobs: n,
  changed,
  medianM:
    (endpoints[Math.floor((n - 1) / 2)].distanceM +
      endpoints[Math.floor(n / 2)].distanceM) /
    2,
  largest: endpoints.at(-1),
  fineAllCells: Object.fromEntries(
    Object.entries(fine.study.comparison).map(([k, v]) => [
      k,
      v.navigation.allCells,
    ]),
  ),
  runtime: fine.study.provenance.runtime,
  executable: fine.study.provenance.executable,
  coarse: coarse.study.provenance.artifacts,
  fine: fine.study.provenance.artifacts,
};
writeFileSync(
  join(process.argv[3], "section-refinement.json"),
  JSON.stringify(report, null, 2) + "\n",
);
