// Offline checks for display provenance, observation age and recipient isolation.
import assert from "node:assert/strict";
import { test, beforeEach } from "node:test";
import "./concept/pose-reports.js";
import "./concept/observation.js";

const { read, epoch, tick, reset, decode } = globalThis.observations;
const { samples, profile } = globalThis.poseReports[0];
const at = (s = 0, vessel = "SC-01", extra = {}) =>
  read({ vessel, utcMs: epoch + s * 1000, ...extra });
const step = (s, extra = {}) => tick({ utcMs: epoch + s * 1000, ...extra });
beforeEach(reset);

test("startup and bad heave never produce a fictitious zero", () => {
  assert.equal(decode(samples[0], profile), null);
  for (const s of samples.slice(1, 7)) {
    assert.equal(decode(s, profile).heave, null);
    assert.ok(Number.isFinite(decode(s, profile).roll));
  }
  const q = samples[7];
  for (const bad of [
    { heaveValid: false },
    { heave: null },
    { heave: NaN },
    { heaveMs: q.ms + 1 },
    { heaveMs: q.ms - 151 },
    { heaveMs: 5999 },
  ])
    assert.equal(decode({ ...q, ...bad }, profile).heave, null);
  assert.equal(decode({ ...q, heaveMs: q.ms - 150 }, profile).heave, q.heave);
  assert.equal(decode({ ...q, heave: 0 }, profile).heave, 0);
  assert.equal(decode({ ...q, navMs: q.ms - 301 }, profile), null);
  assert.equal(decode({ ...q, valid: false }, profile), null);
});

test("display axes follow FLU rather than requested commands", () => {
  const b = {
    ...samples[10],
    yaw: 0,
    roll: 0.27,
    pitch: -0.14,
    sail: 0.8,
    rudder: -0.23,
    command: { sail: -1, rudder: 0 },
  };
  const v = decode(b, profile);
  assert.equal(v.fixtureHeading, 90);
  assert.equal(v.roll, 0.27);
  assert.equal(v.pitch, 0.14);
  assert.equal(v.wing, 0.8);
  assert.equal(v.rudder, 0.23);
  assert.equal(decode({ ...b, sail: NaN }, profile).wing, null);
  assert.equal(decode({ ...b, rudder: null }, profile).rudder, null);
});

test("light state, steering diagnostics, stale and absent reports stay vessel-specific", () => {
  const q = Array.from({ length: 6 }, (_, i) => at(0, "SC-0" + (i + 1)));
  assert.deepEqual(
    q.map((row) => row.navLights),
    [true, false, true, null, null, null],
  );
  assert.deepEqual(
    q.map((row) => row.age),
    [2, 9, 4, 3, 158, 13],
  );
  assert.equal(q[2].helmInhibit, false);
  assert.deepEqual(q[2].faults, ["Helm"]);
  assert.equal(q[4].stale, true);
  assert.equal(q[5].stale, false);
  for (const row of [q[4], q[5], at(0, "unknown")]) {
    assert.equal(row.valid, false);
    for (const field of [
      "heave",
      "pitch",
      "roll",
      "wing",
      "rudder",
      "heading",
      "faults",
      "navLights",
    ])
      assert.equal(row[field], null);
    assert.ok(row.history.every((v) => v === null));
  }
  q[2].faults.push("Leak");
  assert.deepEqual(at(0, "SC-03").faults, ["Helm"]);
  assert.deepEqual(at().faults, []);
});

test("radio age is separate from the age at which the IMU estimate was valid", () => {
  const q = at();
  assert.equal(q.utcMs - q.heaveAtMs, 50);
  assert.equal(q.receivedMs - q.utcMs, 2000);
  assert.ok(Number.isFinite(q.heave));
  assert.equal(q.history.at(-3), q.heave);
  assert.deepEqual(q.history.slice(-2), [null, null]);
  assert.ok(q.history.some((v) => v > 0) && q.history.some((v) => v < 0));
  assert.equal(q.heading, 42);
  assert.notEqual(q.heading, q.fixtureHeading);
});

test("one delay path delivers attitude, lights, scripted heading and fault together", () => {
  const event = {
    faults: ["Helm", "Leak"],
    navLights: false,
    headings: { "SC-01": 310 },
  };
  step(1, event);
  event.faults.length = 0;
  event.headings["SC-01"] = 90;
  assert.deepEqual(at(1).faults, []);
  step(2);
  assert.deepEqual(at(2).faults, []);
  step(3);
  const q = at(3);
  assert.equal(q.heading, 310);
  assert.equal(q.age, 2);
  assert.equal(q.navLights, false);
  assert.deepEqual(q.faults, ["Helm", "Leak"]);
  assert.equal(q.helmInhibit, true);
  assert.equal(q.receivedMs, epoch + 2160);
  step(4);
  assert.deepEqual(at(4).faults, []);
  assert.equal(at(4, "SC-02").navLights, false);
  assert.deepEqual(at(4, "SC-03").faults, ["Helm"]);
  assert.deepEqual(at(3, "SC-01", { replay: true, historical: true }), q);
  assert.equal(
    at(2, "SC-01", { replay: true, historical: true }).navLights,
    true,
  );
  assert.equal(at(3, "SC-01", { replay: true }).valid, false);
  assert.equal(at(5).valid, false);
  assert.equal(step(3), false);
});

test("loss and blackout leave gaps, never inferred motion or old faults on reconnect", () => {
  step(1, { lossPercent: 100, faults: ["Leak"] });
  for (let s = 2; s <= 119; s++)
    step(s, { link: "Offline", navLights: false, faults: ["Helm"] });
  assert.equal(at(118).age, 120);
  assert.equal(at(118).stale, false);
  const q = at(119);
  assert.ok(q.stale && !q.valid);
  assert.equal(q.navLights, null);
  assert.ok(q.history.every((v) => v === null));
  assert.ok(at(119, "SC-02").valid);
  step(120);
  step(121);
  assert.ok(at(121).stale);
  step(122);
  assert.deepEqual(at(122).faults, []);
  assert.equal(at(122).navLights, true);
  assert.equal(at(122).history.filter(Number.isFinite).length, 1);
  assert.equal(
    at(119, "SC-01", { replay: true, historical: true }).heave,
    null,
  );
});

test("delayed LoRa cannot overwrite a newer received Cat-M report", () => {
  step(1, { link: "LoRa", faults: ["Cat-M", "Leak"] });
  for (let s = 2; s <= 10; s++) step(s);
  assert.equal(at(10).utcMs, epoch + 8000);
  assert.deepEqual(at(10).faults, []);
  assert.deepEqual(
    at(9, "SC-01", { replay: true, historical: true }).faults,
    [],
  );
  assert.equal(
    at(10, "SC-02").history.filter(Number.isFinite).length < 8,
    true,
  );
});
