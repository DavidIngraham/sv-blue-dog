// Follow one unmodified real WASM solve all the way through a loiter task.
// Report the estimator's route, not a declared mission success or science credit.
// Invoke with a packaged site followed by "installed", "flat", or "light-flat".
// --compare starts a second fresh solver and repeats only the chosen waypoints
// with the original direct objective API at the decision timestamps.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const sim = resolve(
  process.argv[2] || "build/analysis/shore/preview/fleet",
  "sim",
);
const mode = process.argv[3] || "installed";
assert(["installed", "flat", "light-flat"].includes(mode));
const input = await readFile(resolve(sim, "cartridge.json"));
const data = JSON.parse(input);
const binary = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { Vessel, conditions } = await import(
  pathToFileURL(resolve(sim, "vessel.js"))
);
const settings = conditions(data.jobs[data.initial]);
if (mode !== "installed") Object.assign(settings, { wave: 0, swell: 0 });
if (mode === "light-flat") settings.wind = 3;
const base = 1800000000;
const v = await Vessel.create(data, binary, "sc01", 0, settings, base);
v.advance(1000, base + 1);
const control = process.argv.includes("--compare")
  ? await Vessel.create(data, binary, "sc01", 0, settings, base)
  : null;
control?.advance(1000, base + 1);
const comparison = { targets: [], frames: 0 };
const digest = createHash("sha256");
function compare(to) {
  const q = control.solver.objective(to, true);
  assert.equal(q.permitted, true, JSON.stringify(q));
  comparison.targets.push({ ms: v.ms, target: to });
}
const center = [40, 0];
const [lat_deg, lon_deg] = v.point(center);
const goal = {
  command: "loiter",
  args: { lat_deg, lon_deg, radius_m: 20, dwell_s: 5, mission_deadline_utc: base + settings.duration },
  task_id: 1,
  authority_epoch: 1,
  seq: 1,
};
const route = [];
const round = (n) => Number(n.toFixed(2));
let changedAt,
  best = Infinity;
let nearest;
let ungrantedAt;
const lostGrants = [];
function report(force = false) {
  const b = v.frame.estimate;
  const dist = Math.hypot(b.x, b.y);
  if (v.phase === "return" && b.nav_valid && dist < best) {
    best = dist;
    nearest = {
      ms: v.ms,
      estimate: [b.x, b.y],
      truth: v.frame.p.slice(0, 2),
      navAgeMs: v.ms - b.nav_at_ms,
      mode: v.frame.command.mode,
      enabled: v.frame.supervisor.enabled,
    };
  }
  if (v.phase === "return" && v.frame.command.mode === "Drift") {
    ungrantedAt ??= v.ms;
  } else if (ungrantedAt) {
    lostGrants.push({ start: ungrantedAt, end: v.ms });
    ungrantedAt = null;
  }
  const last = route.at(-1);
  if (!force && last?.phase === v.phase && v.ms - last.ms < 30000) return;
  const state = {
    phase: v.phase,
    ms: v.ms,
    nav: b.nav_valid,
    pos: [round(b.x), round(b.y)],
    centerM: round(Math.hypot(b.x - center[0], b.y - center[1])),
    homeM: round(dist),
    dwellMs: v.dwell,
    courseTarget: v.leg?.[1]?.map(round),
    wattsHours: round(b.wh),
    mode: v.frame.command.mode,
    helmHeading: v.frame.command.heading,
    windConfidence: v.frame.wind_solution?.confidence,
    windAgeMs: v.ms - v.frame.wind_solution?.ms,
    fault: v.frame.command.fault,
    reason: v.frame.geography.reason,
  };
  if (v.phase === "return" && changedAt === undefined) changedAt = state.ms;
  route.push(state);
}
const review = v.preview({ id: 1, metadata: goal });
if (review.ready) {
  v.apply(
    { boot_epoch: 1, last_command: goal, command_expires_utc: base + 26 },
    base + 1,
  );
  if (control) compare(v.solver.advance(v.ms, false).goal.target);
  report();
  while (!v.terminal && v.ms < settings.duration * 1000) {
    const step = 100;
    const next = Math.min(v.ms + step, settings.duration * 1000);
    const before = v.ms;
    v.advance(next - before, base + Math.floor((next - 7000) / 1000));
    assert(v.ms > before || v.terminal, "solver failed to advance");
    if (control) {
      control.advance(next - before, base + Math.floor((next - 7000) / 1000));
      const capture = (boat) =>
        JSON.stringify([
          boat.ms,
          boat.terminal,
          boat.frame.estimate,
          boat.frame.command,
          boat.frame.p,
        ]);
      const frame = capture(v);
      assert.equal(
        frame,
        capture(control),
        "Direct objective diverged at " + v.ms + " ms",
      );
      digest.update(frame + "\n");
      comparison.frames++;
      if (
        !v.terminal &&
        !changedAt &&
        (v.phase === "loiter" || v.phase === "return")
      ) {
        const p = v.solver.advance(v.ms, false).goal.target;
        if (
          JSON.stringify(p) !== JSON.stringify(comparison.targets.at(-1).target)
        )
          compare(p);
      }
    }
    report(!!v.terminal);
  }
}
console.log(
  JSON.stringify(
    {
      mode,
      settings,
      seed: v.job.seed,
      goal,
      solver: data.wasm_sha256,
      cartridge: createHash("sha256").update(input).digest("hex"),
      review,
      route,
      terminal: v.terminal,
      finalPhase: v.phase,
      bestObservedOnReturnM: round(best),
      nearest,
      lostGrants,
      comparison: control
        ? {
            ...comparison,
            terminal: control.terminal,
            traceSha256: digest.digest("hex"),
          }
        : undefined,
    },
    null,
    2,
  ),
);
if (review.ready) {
  assert(route[0].centerM > goal.args.radius_m + 5);
  if (v.phase === "complete") {
    assert.equal(v.terminal, "finish");
    assert(route.some((r) => r.phase === "transit"));
    assert(route.some((r) => r.phase === "loiter"));
    assert(changedAt && v.ms > changedAt);
  }
}
