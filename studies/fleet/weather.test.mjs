// Offline, deterministic tests. Each context has a fresh tab, fake UTC and a fake provider.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import { createContext, runInContext } from "node:vm";

const read = (name) =>
  readFileSync(new URL("concept/" + name, import.meta.url), "utf8");
const archive = read("weather-archive.js");
const source = read("weather.js");
const instant = Date.parse("2026-12-20T01:00:00Z");
const hour = 3600000;
const response = (body) =>
  new Response(body, {
    headers: { "content-type": "application/json;charset=UTF-8" },
  });

function tab({ answer = response, include = true, timer = setTimeout } = {}) {
  let now = instant + 20 * 60000,
    elapsed = 0;
  const calls = [];
  const env = createContext({
    Date: class extends Date {
      static now() {
        return now;
      }
    },
    performance: { now: () => elapsed },
    AbortController,
    TextDecoder,
    setTimeout: timer,
    clearTimeout,
    fetch: async (url, config) => {
      calls.push({ url, config });
      return answer(env.FleetWeatherArchive.payload, config);
    },
  });
  if (include) runInContext(archive, env);
  runInContext(source, env);
  return {
    api: env.FleetWeather,
    fixture: env.FleetWeatherArchive,
    calls,
    tick: (ms) => {
      elapsed += ms;
      now += ms;
    },
  };
}
const edited = (change) =>
  tab({
    answer: (raw) => {
      const rows = JSON.parse(raw);
      change(rows);
      return response(JSON.stringify(rows));
    },
  });

test("Original archive bytes, explicit UTC and grid centres, no automatic traffic", async () => {
  const { api, fixture, calls } = tab();
  const data = api.snapshot({ now: instant + 20 * hour });
  assert.equal(data.state, "ready");
  assert.equal(data.source, "archive");
  assert.equal(data.validFrom, instant);
  assert.equal(data.validTo, instant + hour);
  assert.equal(data.modelRun, null);
  assert.equal(data.resolutionKm, 3);
  assert.equal(data.cells, 5);
  assert.equal(data.samples.length, 5);
  assert.equal(data.samples[0].speed, 0.78);
  assert.equal(data.samples[0].from, 125);
  assert.equal(data.samples[0].to, 305);
  assert.equal(data.samples[2].lon, -121.41119);
  assert.equal(
    createHash("sha256").update(fixture.payload).digest("hex"),
    fixture.sha256,
  );
  assert.equal((await api.refresh({ replay: true })).state, "replay");
  assert.equal(api.snapshot({ replay: true }).samples.length, 0);
  assert.equal(tab({ include: false }).api.snapshot().state, "unavailable");
  assert.equal(calls.length, 0);
});

test("Opt-in fixed public query, coalescing, validity end and UTC rewind", async () => {
  const { api, calls, fixture, tick } = tab();
  const p = api.refresh();
  assert.equal(p, api.refresh());
  assert.equal(api.snapshot().state, "loading");
  const field = await p;
  assert.equal(field.source, "api");
  assert.equal(field.state, "ready");
  assert.equal(calls[0].url, fixture.url);
  const { config: c } = calls[0];
  assert.deepEqual(
    [c.method, c.credentials, c.redirect, c.referrerPolicy, c.mode, c.cache],
    ["GET", "omit", "error", "no-referrer", "cors", "no-store"],
  );
  assert.equal(c.headers, undefined);
  assert.equal(c.body, undefined);
  await api.refresh();
  assert.equal(calls.length, 1);
  assert.equal(api.snapshot({ now: field.retrieved - 1 }).state, "stale");
  assert.equal(api.snapshot({ now: field.validTo - 1 }).samples.length, 5);
  assert.equal(api.snapshot({ now: field.validTo }).samples.length, 0);
  tick(hour);
  assert.equal((await api.refresh()).state, "stale");
  assert.equal(calls.length, 2);
  assert.equal(api.snapshot().samples.length, 0);
  assert.equal(api.offline().source, "archive");
});

test("Cardinal bearings are FROM, arrows point TO, calm and missing are distinct", async () => {
  const { api } = edited((rows) => {
    rows.forEach((r, i) => {
      r.hourly.wind_speed_10m[0] = [2, 2, 2, 2, 0, null][i];
      r.hourly.wind_direction_10m[0] = [360, 270, 90, 90, 114, null][i];
    });
  });
  const field = await api.refresh();
  assert.equal(field.missing, 1);
  assert.equal(field.calm, 1);
  assert.equal(field.samples.length, 3);
  const [s, e, w] = field.samples;
  assert.equal(s.from, 0);
  assert.equal(s.to, 180);
  assert.ok(Math.abs(s.east) < 1e-12);
  assert.equal(s.north, -2);
  assert.equal(e.east, 2);
  assert.equal(w.east, -2);
  const empty = edited((rows) =>
    rows.forEach((r) => {
      r.hourly.wind_speed_10m[0] = null;
    }),
  );
  assert.equal((await empty.api.refresh()).state, "unavailable");
  assert.equal(empty.api.snapshot().samples.length, 0);
});

test("No silent reuse when units, model, coordinates, hours or cell agreement change", async () => {
  for (const change of [
    (r) => r.pop(),
    (r) => (r[1].location_id = 4),
    (r) => (r[0].model = "best_match"),
    (r) => (r[0].latitude += 1),
    (r) => (r[0].utc_offset_seconds = 3600),
    (r) => (r[0].timezone = "EST"),
    (r) => (r[0].hourly_units.wind_speed_10m = "kt"),
    (r) => (r[2].hourly_units.time = "iso8601"),
    (r) => (r[0].hourly_units.wind_direction_10m = "rad"),
    (r) => r[1].hourly.time[0]++,
    (r) => r[0].hourly.time[1]++,
    (r) => (r[0].hourly.wind_speed_10m[0] = -2),
    (r) => (r[0].hourly.wind_speed_10m[0] = "1"),
    (r) => (r[0].hourly.wind_direction_10m[0] = 361),
    (r) => r[3].hourly.wind_speed_10m[0]++,
    (r) => delete r[0].hourly.wind_speed_10m,
  ]) {
    const data = await edited(change).api.refresh();
    assert.equal(data.state, "error", String(change));
    assert.equal(data.samples.length, 0);
  }
  const future = edited((r) =>
    r.forEach(
      (row) => (row.hourly.time = row.hourly.time.map((t) => t + 3600)),
    ),
  );
  assert.equal((await future.api.refresh()).state, "stale");
});

test("Network errors stay visible, no automatic fallback or repeated request", async () => {
  for (const answer of [
    () => new Response(null, { status: 429 }),
    () => response("{}"),
    () => new Response("<html>"),
    () => response(" ".repeat(32769)),
    () => response("broken"),
    () => {
      throw Error("offline");
    },
  ]) {
    const { api, calls, tick } = tab({ answer });
    assert.equal((await api.refresh()).state, "error");
    assert.equal(api.snapshot().source, "api");
    assert.equal(api.snapshot().samples.length, 0);
    tick(59999);
    await api.refresh();
    assert.equal(calls.length, 1);
    tick(1);
    await api.refresh();
    assert.equal(calls.length, 2);
    assert.equal(api.offline().source, "archive");
  }
});

test("A ten-second timeout leaves the panel available for local recovery", async () => {
  let expire;
  const { api, calls } = tab({
    timer: (f, ms) => {
      assert.equal(ms, 10000);
      expire = f;
    },
    answer: (_, { signal }) =>
      new Promise((resolve, reject) => {
        signal.addEventListener("abort", () => reject(signal.reason), {
          once: true,
        });
      }),
  });
  const result = api.refresh();
  await Promise.resolve();
  expire();
  assert.equal((await result).state, "error");
  assert.equal(calls.length, 1);
  assert.equal(api.offline().state, "ready");
});

test("Explicit archive selection cancels an in-flight request permanently", async () => {
  let finish;
  const { api, calls } = tab({
    answer: (raw) =>
      new Promise((resolve) => {
        finish = () => resolve(response(raw));
      }),
  });
  const result = api.refresh();
  await Promise.resolve();
  assert.equal(calls.length, 1);
  api.offline();
  assert.equal(calls[0].config.signal.aborted, true);
  finish();
  assert.equal((await result).source, "archive");
  assert.equal(api.snapshot().state, "ready");
});
