// One deterministic closed loop through the packaged station, queued link,
// virtual device journal, real W1G estimator and vessel WASM. No direct
// application of commands and no replacement for station review or signing.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = pathToFileURL(resolve(process.argv[2] || "build/site/fleet") + "/");
const load = file => readFile(new URL(file, root));
const { radioSession, LinkSelector } = await import(new URL("sim/link.js", root));
const { dispatch } = await import(new URL("sim/solver.js", root));
const { trialConditions } = await import(new URL("sim/vessel.js", root));
const { origin, east, north } = await import(new URL("common.js", root));
const data = JSON.parse(await load("sim/cartridge.json"));
const module = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { instance: { exports: station } } = await WebAssembly.instantiate(await load("blue_station.wasm"));
const id = "sc01";
let ms = 0;
const utc = () => 1800000000 + Math.floor(ms / 1000);
function call(request) {
  const bytes = Buffer.from(JSON.stringify({ request, now: utc() }));
  const ptr = station.alloc(bytes.length);
  new Uint8Array(station.memory.buffer, ptr, bytes.length).set(bytes);
  const n = station.call();
  const result = JSON.parse(Buffer.from(station.memory.buffer, station.result(), n));
  assert(result.ok, result.error);
  return result.value;
}
call({ op: "init", session: "radio-passage", vessels: [{ id, label: "SC-01" }] });
const settings = {
  ...trialConditions(data, { site: data.initial }, { windHead: "Firmware" }),
  id, slot: 0, delay: 25, nav: null, config: data.jobs[data.initial].sea.installed.identity,
};
const [start] = await dispatch({ op: "init", data, module, now: utc(), hulls: [settings] });
assert(start.frame.wind_solution && start.frame.integrated.uart.length === 60);
const [x, y] = start.job.reach.region.origin;
const target = offset => ({ lat_deg: origin[1] + y / north, lon_deg: origin[0] + (x + offset) / east });
const selector = new LinkSelector();
const radio = radioSession(call, { send: dispatch }, utc, {
  now: () => ms, sleep: async delay => { ms += delay; },
});
const snapshot = () => call({ op: "snapshot", limit: 2 }).vessels[0];
const events = [];
async function poll(link = "LTE", drop = -1) {
  ms += 1000;
  await dispatch({ op: "tick", steps: { [id]: 1000 }, focus: id, now: utc() });
  const channel = selector.sample(link, true, true, ms);
  return radio.poll({ id, settings, events, channel, lost: side => side === drop,
    route: lost => selector.exchange(channel, lost) });
}
function issue(command, args) {
  const review = call({ op: "review", id: command, command, args, targets: [id] });
  assert.equal(review.results[0].state, "ready", JSON.stringify(review.results));
  return call({ op: "confirm", id: command }).results[0].task_id;
}
function check(task, state) {
  const { status, tasks } = snapshot();
  assert.equal(tasks[0].id, task);
  assert.equal(tasks[0].state, "applied", JSON.stringify(tasks[0]));
  assert.equal(status.payload.task_id, task);
  assert.equal(status.payload.goal_state, state);
}
await poll();
const loiter = issue("loiter", { ...target(40), radius_m: 20, dwell_s: 5 });
await poll("LTE", 1);
assert.equal(snapshot().tasks[0].state, "queued");
await poll();
await poll();
check(loiter, "transit");
const hold = issue("hold", {});
await poll("Offline");
assert.equal(snapshot().status.payload.task_id, loiter);
const local = await poll("LoRa", 0);
assert.equal(local.result.status.last_command.task_id, hold);
assert.equal(snapshot().tasks[0].state, "queued");
await poll("LTE", 0);
assert.equal(snapshot().tasks[0].state, "queued");
await poll();
check(hold, "hold");
const next = issue("objective", target(55));
await poll();
await poll();
check(next, "active");
console.log("W1G firmware, signed Loiter, lost downlink, LoRa Hold, lost receipt, LTE retry and Go to passed");
