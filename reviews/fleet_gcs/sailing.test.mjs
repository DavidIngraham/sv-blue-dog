// Local presentation tests. No station, simulator or network dependency.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import "./concept/sailing.js";
import "./concept/w1g-reports.js";

const { compute, flow, local, reports } = globalThis.sailing;
const near = (actual, expected) =>
  assert.ok(
    Number.isFinite(actual) && Math.abs(actual - expected) < 1e-8,
    `${actual} should be close to ${expected}`,
  );
const example = {
  position: [0, 0],
  leg: [
    [0, 0],
    [200, 0],
  ],
  cog: 90,
  sog: 2,
  heading: 80,
  fixAge: 0,
  windFrom: 0,
  windSpeed: 6,
  windAge: 1,
};
const run = (changes = {}) => compute({ ...example, ...changes });

test("heading differs from COG and wind VMG differs from target closure", () => {
  const m = run();
  near(m.cog, 90);
  near(m.heading, 80);
  near(m.twa, -80);
  near(m.awa, (Math.atan2(2, 6) * 180) / Math.PI - 80);
  near(m.aws, Math.sqrt(40));
  near(m.brg, 90);
  near(m.vmg, 0);
  near(m.vmc, 2);
  near(m.eta, 100);
  near(m.projected[0], 120);
  near(m.projected[1], 0);
  near(run({ projectionSeconds: 300 }).projected[0], 600);
  assert.equal(run({ projectionSeconds: 3601 }).projected, null);
});

test("signed clockwise course errors through north, reciprocal and downwind", () => {
  const north = { target: [0, 100] };
  near(run({ ...north, cog: 359 }).error, 1);
  near(run({ ...north, cog: 1 }).error, -1);
  near(run({ heading: 359, windFrom: 1 }).twa, 2);
  const away = run({ ...north, cog: 180 });
  near(away.error, 180);
  near(away.vmc, -2);
  near(away.vmg, -2);
  assert.equal(away.eta, null);
  const downwind = run({ windFrom: 270 });
  near(downwind.vmg, -2);
  near(downwind.vmc, 2);
  near(downwind.aws, 4);
});

test("directed leg XTE, off-segment and unbounded geometry", () => {
  near(run({ position: [50, -12] }).xte, 12);
  near(run({ position: [50, 12] }).xte, -12);
  near(
    run({
      position: [5, 2],
      leg: [
        [0, 0],
        [0, 10],
      ],
    }).xte,
    5,
  );
  for (const c of [
    { position: [-1, 0] },
    { position: [201, 0] },
    { target: [199, 1] },
    {
      leg: [
        [1, 1],
        [1, 1],
      ],
    },
  ])
    assert.equal(run(c).xte, null);
  assert.equal(run({ target: [20015000, 0] }).brg, null);
  assert.equal(run({ target: [50000, 0], sog: 0.5 }).eta, null);
});

test("loiter or arrival ends approach instruments, preserves live motion", () => {
  for (const c of [{ arrived: true }, { loiter: true }, { target: [0, 0] }]) {
    const m = run(c);
    for (const key of ["brg", "error", "xte", "vmc", "eta", "laylines"])
      assert.equal(m[key], null);
    near(m.sog, 2);
  }
  near(run({ target: [0, 0] }).range, 0);
});

test("wind FROM becomes downwind velocity and zero apparent wind has no angle", () => {
  near(flow(270, 5)[0], 5);
  near(flow(0, 2)[1], -2);
  assert.equal(flow(null, 3), null);
  const cancelled = run({ windFrom: 270, windSpeed: 2 });
  near(cancelled.aws, 0);
  assert.equal(cancelled.awa, null);
  const calm = run({ windFrom: null, windSpeed: 0 });
  assert.equal(calm.twd, null);
  near(calm.aws, 2);
  near(calm.awa, 10);
  const docked = run({ sog: 0 });
  near(docked.aws, 6);
  assert.equal(docked.cog, null);
  assert.equal(docked.vmg, null);
  assert.equal(run({ sog: 0.19 }).vmc, null);
  near(run({ sog: 0.2 }).vmc, 0.2);
});

test("stale, future, missing, nonfinite and replay clocks stay distinct", () => {
  near(run({ fixAge: 120 }).vmc, 2);
  for (const age of [120.01, undefined, -1, NaN, Infinity]) {
    assert.equal(run({ fixAge: age }).vmc, null);
    assert.equal(run({ windAge: age }).vmg, null);
  }
  assert.equal(run({ headingAge: 121 }).twa, null);
  near(run({ headingAge: 121 }).vmc, 2);
  assert.equal(run({ windFrom: null }).twd, null);
  near(run({ windFrom: null }).tws, 6);
  for (const c of [
    { position: [NaN, 0] },
    { sog: Infinity },
    { cog: null },
    { target: [0] },
  ])
    assert.equal(run(c).vmc, null);
  assert.ok(Object.values(run({ replay: true })).every((v) => v === null));
  near(run({ replay: true, historical: true }).vmc, 2);
});

test("optional assumed port and starboard laylines have no downwind counterpart", () => {
  const up = { target: [0, 10], tackAngle: 42, leeway: 3 };
  const [port, starboard] = run(up).laylines;
  near(port[1][0], -Math.sqrt(50));
  near(starboard[1][0], Math.sqrt(50));
  near(port[1][1], 10 - Math.sqrt(50));
  for (const c of [
    { ...up, windAge: 121 },
    { ...up, leeway: 50 },
    { target: [0, 10] },
    { ...up, target: [0, -10] },
  ])
    assert.equal(run(c).laylines, null);
});

const subset = JSON.parse(
  readFileSync(new URL("./w1g-example.json", import.meta.url)),
);
const now = subset[0].frameMs;
test("archive validates on its own clock with original positions and source", () => {
  assert.equal(w1gReports.length, 6);
  assert.equal(reports(w1gReports, now).length, 6);
  const replay = reports(subset, now);
  assert.equal(replay.length, 2);
  for (const q of replay) {
    const original = w1gReports.find((s) => s.site === q.site);
    near(q.lat, original.lat);
    near(q.lon, original.lon);
    near(q.from, original.from);
    near(q.to, original.to);
    near(q.speed, original.speed);
    assert.match(q.source, /simulated import/);
    assert.equal(q.captureMs, original.captureMs);
    assert.equal(q.fixMs, original.fixMs);
  }
  const measured = local(
    { ...subset[0], source: "Mast 02", east: 0, north: -3 },
    now,
  );
  near(measured.from, 0);
  near(measured.to, 180);
  assert.equal(measured.source, "Mast 02");
});

test("local reports reject malformed records and suppress stale observations", () => {
  assert.equal(reports([], now), null);
  assert.equal(reports(Array(501).fill(subset[0]), now), null);
  assert.equal(reports(subset, now + 120000), null);
  const old = { ...subset[0], fixMs: now - 120001 };
  assert.equal(reports([old, subset[1]], now).length, 1);
  assert.equal(local(old, now), null);
  for (const c of [
    { valid: false },
    { source: "" },
    { site: "<input>" },
    { lat: 91 },
    { lon: -181 },
    { east: NaN },
    { east: undefined },
    { north: "2" },
    { east: 0, north: 0 },
    { confidence: 2 },
    { captureMs: null },
    { fixMs: undefined },
    { captureMs: now + 1 },
    { frameMs: now - 1000 },
  ])
    assert.equal(reports([subset[0], { ...subset[1], ...c }], now), null);
});
