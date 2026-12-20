import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const source = await readFile(new URL("../sim/clock.js", import.meta.url));
const radio = await readFile(new URL("../sim/link.js", import.meta.url));
const { Gateway } = await import(
  "data:text/javascript;base64," + radio.toString("base64")
);
test("a shared gateway serializes charged airtime and survives a lost exchange", async () => {
  let now = 0;
  const start = [];
  const g = new Gateway(
    () => now,
    async (ms) => {
      now += ms;
    },
  );
  const exchange = (cost) =>
    g.use(async () => {
      start.push(now);
      return cost;
    });
  await Promise.all([
    exchange(2130),
    exchange(980),
    exchange(0),
    exchange(350),
  ]);
  assert.deepEqual(start, [0, 2130, 3110, 3110]);
  await assert.rejects(
    g.use(async () => {
      throw Error("link lost");
    }),
  );
  await exchange(0);
  assert.equal(start.at(-1), 3460);
});
const { FleetClock } = await import(
  "data:text/javascript;base64," + source.toString("base64")
);
const ids = Array.from({ length: 12 }, (_, i) => "sc" + (i + 1));
test("65 ms rendering increments at 10 ms integration steps do not gain time", () => {
  const clock = new FleetClock(10);
  let ms = 0;
  for (let i = 0; i < 200; i++) {
    const steps = clock.advance(65, ids);
    assert.equal(Object.keys(steps).length, 12);
    assert.deepEqual(new Set(Object.values(steps)), new Set([i % 2 ? 70 : 60]));
    ms += steps.sc1;
  }
  assert.equal(ms, 13000);
  assert.equal(clock.rate, 1);
  assert.equal(clock.lag_s, 0);
});
test("fractions survive idle and paused solvers never build a catch-up queue", () => {
  const clock = new FleetClock(10);
  assert.equal(clock.advance(3.25, ["a"]).a, 0);
  assert.deepEqual(clock.advance(23.5, ["a"]), { a: 20 });
  assert.deepEqual(clock.advance(3.25, ["a", "b"]), { a: 10, b: 10 });
  assert.deepEqual(clock.advance(120000, ["a"]), { a: 250 });
  assert.equal(clock.lag_s, 119.75);
  assert.ok(clock.rate < 0.01);
  assert.deepEqual(clock.advance(10, ["a", "b"]), { a: 10, b: 10 });
  for (const t of [NaN, Infinity, -1])
    assert.throws(() => clock.advance(t, ids));
});
