// node studies/steering/compare_trim.mjs before.json after.json
// Use swell_trim.mjs with SWELL_PLANNED=1 twice on the same fleet and weather.
// Pool only enabled observations paired by elapsed time, through first stop.
import { readFileSync as read } from "node:fs";
import assert from "node:assert/strict";

const runs = process.argv.slice(2).map((path) => JSON.parse(read(path)));
assert.equal(runs.length, 2);
const [a, b] = runs;
for (const key of [
  "cart",
  "driver",
  "node",
  "vessel",
  "engine",
  "runtime",
  "configuration",
  "planned",
  "columns",
  "weather",
  "preset",
  "offset",
])
  assert.deepEqual(a[key], b[key], key);
assert(a.planned && a.rows.length && a.rows.length === b.rows.length);
const sum = (values) => values.reduce((a, b) => a + b, 0);
const rms = (samples) =>
  Math.sqrt(sum(samples.map((s) => s[1] ** 2)) / samples.length);
const matched = a.rows.map((row, i) => {
  const other = b.rows[i];
  for (const k of [
    "site",
    "seed",
    "tp",
    "hs",
    "start",
    "launch",
    "trim",
    "startRoll",
    "startWing",
  ])
    assert.equal(row[k], other[k], k);
  const ticks = new Set(other.samples.map((s) => s[0]));
  const first = row.samples.filter((s) => ticks.has(s[0]));
  const times = new Set(first.map((s) => s[0]));
  return [first, other.samples.filter((s) => times.has(s[0]))];
});
for (const [k, run] of runs.entries()) {
  const samples = matched.flatMap((pair) => pair[k]);
  const jumps = matched.map(
    (pair) =>
      pair[k].filter(
        ([t, , , cmd], i, arr) =>
          i && t - arr[i - 1][0] === 100 && Math.abs(cmd - arr[i - 1][3]) > 90,
      ).length,
  );
  console.log({
    solver: run.solver,
    configuration: run.configuration,
    pairs: matched.filter((pair) => pair[k].length).length,
    ticks: samples.length,
    rmsHeelDeg: rms(samples),
    above30: samples.filter((s) => s[1] > 30).length,
    jumps: sum(jumps),
    eastM: sum(matched.map((pair) => pair[k].at(-1)?.[2] ?? 0)),
    lowerRms: matched.filter((pair) => rms(pair[k]) < rms(pair[1 - k])).length,
    stops: Object.fromEntries(
      Object.entries(
        Object.groupBy(run.rows, (r) => r.terminal ?? r.fault),
      ).map(([fault, rows]) => [fault, rows.length]),
    ),
    staleWind: run.rows.filter((r) => r.endWindAge > 1000).length,
  });
}
