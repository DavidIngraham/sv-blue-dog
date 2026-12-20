// Bounded worker pool. Only the focused frame crosses the worker boundary.
// The status builder has a separate estimate-only input projection.
import { Vessel, stressTrial } from "./vessel.js";

let data, module, study, isolated;
const hulls = new Map();

async function create(settings, now) {
  const v = await Vessel.create(
    data,
    module,
    settings.id,
    settings.slot,
    settings,
    now,
  );
  hulls.set(v.id, v);
  return { ...v.describe(true), job: v.job, world: v.world };
}
async function dispatch(q) {
  // A study worker never receives an enrolled hull or link. Load its code
  // with the rest of the exercise so a later preview also works offline.
  if (q.op === "prepareStudy" && !module) {
    isolated = true;
    module = q.module;
    data = q.data;
    return;
  }
  if (isolated) {
    if (q.op === "stress") {
      study = await stressTrial(module, data.batch, q.job, data.stress[q.name]);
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
    for (const item of q.hulls) prepared.push(await create(item, q.now));
    return prepared;
  }
  if (q.op === "reset") return create(q.settings, q.now);
  if (q.op === "tick") {
    const frames = [];
    for (const [id, v] of hulls) {
      if (q.steps[id] > 0) v.advance(q.steps[id], q.now);
      frames.push(v.describe(q.focus === id));
    }
    return frames;
  }
  const v = hulls.get(q.id);
  if (!v) throw Error("Unknown solver");
  switch (q.op) {
    case "sample":
      return v.measurement(q.sample);
    case "report":
      return v.status(q.path, q.lights, q.at, q.now);
    case "preview":
      return v.preview(q.preview);
    case "accept":
      v.apply(q.status, q.now, q.initial);
      return v.describe(false);
    default:
      throw Error("Unexpected solver request");
  }
}
let queue = Promise.resolve();
onmessage = ({ data: { serial, q } }) => {
  queue = queue
    .then(() => dispatch(q))
    .then(
      (value) => postMessage({ serial, value }),
      (error) => postMessage({ serial, error: String(error.message || error) }),
    );
};
