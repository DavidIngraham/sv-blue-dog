// Bounded worker pool. Only the focused frame crosses the worker boundary.
// The status builder has a separate estimate-only input projection.
import { Vessel, stressTrial, trimTrial } from "./vessel.js";

let data, module, study, isolated;
const hulls = new Map();
const pending = new Map();

// Recording limits belong to the worker. At cutoff, stop requesting device
// ticks and keep the last report available with its original acquisition time.
function describe(run, focus) {
  const { vessel, cutoff } = run;
  const result = vessel.describe(focus);
  if (vessel.ms >= cutoff) result.terminal ??= "Recording complete";
  return result;
}

async function create(settings, now, target) {
  const { timed, duration, ...deviceSettings } = settings;
  const v = await Vessel.create(
    data,
    module,
    settings.id,
    settings.slot,
    deviceSettings,
    now,
  );
  if (hulls.get(settings.id)?.vessel.helmLine) v.steeringOverload();
  const run = { vessel: v, cutoff: timed ? duration * 1000 : Infinity };
  target.set(v.id, run);
  return { ...describe(run, true), job: v.job, world: v.world };
}
export async function dispatch(q, observePackets) {
  // A study worker never receives an enrolled hull or link. Load its code
  // with the rest of the exercise so a later preview also works offline.
  if (q.op === "prepareStudy" && !module) {
    isolated = true;
    module = q.module;
    data = q.data;
    return;
  }
  if (isolated) {
    if (q.op === "stress" || q.op === "trim") {
      study = q.op === "trim"
        ? await trimTrial(module, data.batch, q.job, q.settings)
        : await stressTrial(module, data.batch, q.job, data.stress[q.name]);
      return { job: study.job, world: study.world, ...study.advance(0) };
    }
    if (q.op === "close") {
      study = null;
      return;
    }
    if (q.op === "observe" && study) return study.advance(q.ms);
    throw Error("Read-only study");
  }
  if (q.op === "init") {
    data = q.data;
    module = q.module;
    const prepared = [];
    for (const item of q.hulls)
      prepared.push(await create(item, q.now, hulls));
    return prepared;
  }
  // Construct first, but do not replace the reporting solver until the
  // station accepts the new trial and supplies its fresh boot epoch.
  if (q.op === "reset") return create(q.settings, q.now, pending);
  if (q.op === "discard") return pending.delete(q.id);
  if (q.op === "tick") {
    const frames = [];
    for (const [id, run] of hulls) {
      const { vessel, cutoff } = run;
      const step = Math.min(q.steps[id], cutoff - vessel.ms);
      if (step > 0) vessel.advance(step, q.now, observePackets);
      frames.push(describe(run, q.focus === id));
    }
    return frames;
  }
  const run = hulls.get(q.id);
  if (!run) throw Error("Unknown solver");
  const v = run.vessel;
  switch (q.op) {
    case "steering_overload":
      v.steeringOverload();
      return describe(run, false);
    case "sample":
      return v.measurement(q.sample);
    case "downlink": {
      const { signed, challenge } = q.frame;
      const { id, vessel_id, kind, metadata } = JSON.parse(signed);
      if (kind !== "command" || vessel_id !== v.id || metadata.config_id !== v.config)
        throw Error("Misrouted simulated task");
      const stop = metadata.command === "abort" ||
        (metadata.command === "mode" && metadata.args.mode === "hold");
      // Guidance can veto a maneuver. Only the Rust endpoint can admit it,
      // after checking the original signed bytes against the live journal.
      return { signed, preview: stop ? null : v.preview({ id, challenge, metadata }) };
    }
    case "report":
      return v.status(q.path, q.lights, q.at, q.now);
    case "preview":
      return v.preview(q.preview);
    case "accept":
      if (q.reset && pending.has(q.id)) {
        const next = pending.get(q.id);
        next.vessel.apply(q.status, q.now, true);
        pending.delete(q.id);
        hulls.set(q.id, next);
        return describe(next, false);
      }
      v.apply(q.status, q.now, q.initial);
      return describe(run, false);
    default:
      throw Error("Unexpected solver request");
  }
}
let queue = Promise.resolve();
if (typeof postMessage === "function") globalThis.onmessage = ({ data: { serial, q } }) => {
  queue = queue
    .then(() => dispatch(q))
    .then(
      (value) => postMessage({ serial, value }),
      (error) => postMessage({ serial, error: String(error.message || error) }),
    );
};
