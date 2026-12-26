// Replay the actual packaged fleet worker with only its recording cutoff
// changed. The command and device stimulus enter through the worker ports.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(process.argv[2] ?? "build/site/fleet");
const url = (file) => pathToFileURL(resolve(root, file));
const data = JSON.parse(await readFile(url("sim/cartridge.json")));
data.jobs[data.initial].trace = true;
const module = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { trialConditions } = await import(url("sim/vessel.js").href);
const { origin, east, north } = await import(url("common.js").href);
const now = 1800000000;
const id = "sc01";
const path = { active: "LTE", mode: "Auto", reason: "Cat-M ready" };

async function replay(duration, name) {
  const { dispatch } = await import(url("sim/solver.js").href + "?" + name);
  const oldClock = Date.now;
  let started;
  try {
    Date.now = () => now * 1000;
    [started] = await dispatch({
      op: "init", data, module, now, restarting: [],
      hulls: [{ ...trialConditions(data, { site: data.initial }), id, slot: 0, duration, timed: true }],
    });
  } finally {
    Date.now = oldClock;
  }
  const [x, y] = started.job.reach.region.origin;
  const intent = {
    task_id: 1, seq: 1, authority_epoch: 1, command: "loiter",
    args: { lat_deg: origin[1] + y / north, lon_deg: origin[0] + (x + 40) / east,
      radius_m: 20, dwell_s: 5 },
  };
  const preview = (metadata) => dispatch({op:"preview", id, preview:{id:1, challenge:"same", metadata}});
  const refused = await preview({ ...intent, args: { ...intent.args, mission_deadline_utc: now + 12 } });
  assert.equal(refused.ready, false);
  assert.match(refused.reason, /BD02 veto 9/);
  const eligible = await preview(intent);
  assert.equal(eligible.ready, true, eligible.reason);
  const status = { boot_epoch: 1, last_command: intent, command_expires_utc: now + 25 };
  await dispatch({op:"accept", id, status, now});
  const tick = async (s) => {
    const packets = [];
    const [result] = await dispatch(
      {op:"tick", steps:{[id]:1000}, focus:id, now:now+s},
      (received) => packets.push(...received),
    );
    const event = await dispatch({op:"report", id, path, lights:false});
    return { terminal: result.terminal, command: result.frame.command,
      observations: result.frame.estimate, packets, report: event };
  };
  const frames = [];
  for (let s = 1; s <= 13; s++) frames.push(await tick(s));
  const afterCut = await tick(14);
  if (duration === 20) {
    assert.equal(afterCut.terminal, "Recording complete");
    assert.equal(afterCut.packets.length, 0);
    assert.deepEqual(afterCut.report.payload, frames.at(-1).report.payload);
    assert.equal(afterCut.report.payload.trial_ended, false);
  } else {
    assert.equal(afterCut.terminal, undefined);
    assert(afterCut.report.utc_s > frames.at(-1).report.utc_s);
    await dispatch({op:"steering_overload", id});
    const interlocked = await tick(15);
    assert.equal(interlocked.command.mode, "Retrieve");
    assert.equal(interlocked.command.fault, "Safety");
    assert.equal(interlocked.report.payload.recovery, true);
  }
  assert(frames.some(({packets}) => packets.length > 0), "The replay captured no device packets");
  return { refused, eligible, frames: frames.map(({terminal, ...frame}) => frame) };
}

assert.deepEqual(await replay(20, "short"), await replay(90, "long"));
console.log("Matching sensor packets, decisions, estimates, actuator outputs and vessel reports through the shared interval");
