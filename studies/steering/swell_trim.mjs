// Compare active trim against the same packaged fleet, seed, start and command.
// node studies/steering/swell_trim.mjs <fleet> [wasm or -] [draws]
// Set SWELL_PLANNED=1 to start with the chart-screened objective at time zero.
// The default exercises the seven-second fleet Hold and local order screen.
// This is a local control replay downstream of station delivery. No command
// goes to a running station. Keep refused starts and interrupted legs.
import { readFileSync as read } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";

const [fleet, wasm = "-", draws = "1"] = process.argv.slice(2);
assert(fleet && Number.isSafeInteger(Number(draws)) && Number(draws) > 0);
const preset = "Swell",
  planned = process.env.SWELL_PLANNED === "1";
const path = (name) => resolve(fleet, name);
const hash = (b) => createHash("sha256").update(b).digest("hex");
const cart = read(path("sim/cartridge.json"));
const data = JSON.parse(cart);
const bytes = wasm === "-" ? Buffer.from(data.wasm, "base64") : read(wasm);
if (wasm === "-") assert.equal(hash(bytes), data.wasm_sha256);
const code = await WebAssembly.compile(bytes);
const { Vessel, trialConditions, trimTrial } = await import(
  pathToFileURL(path("sim/vessel.js"))
);
const atlas = data.renderer.atlas;
const now = 1800000000,
  deg = 180 / Math.PI,
  rows = [];
const round = (x) => Number(x.toFixed(3));
const offset = 80;
for (let draw = 0; draw < Number(draws); ++draw) {
  for (const [slot, site] of atlas.sites.entries()) {
    const job = data.jobs[site.name];
    const seed = job.seed + draw * 7919;
    const settings = trialConditions(data, { site: site.name }, { preset });
    // Exercise the same isolated trial or Hold path as the delivered dock.
    let v, metadata, preview;
    if (planned) {
      const trial = await trimTrial(
        code,
        data.batch,
        { ...job, seed: seed + 101 * slot },
        settings,
      );
      assert.deepEqual(trial.job.reach.region.target, [offset, 0]);
      v = {
        job: trial.job,
        ms: 0,
        ...trial.advance(0),
        advance(dt) {
          Object.assign(this, trial.advance(this.ms + dt));
          this.ms = Math.round(this.frame.ns / 1e6);
        },
      };
      preview = { ready: true, reason: "Preplanned" };
    } else {
      const input = {
        ...data,
        jobs: { ...data.jobs, [site.name]: { ...job, seed } },
      };
      v = await Vessel.create(
        input,
        code,
        "sc0" + (slot + 1),
        slot,
        settings,
        now,
      );
      const [lat_deg, lon_deg] = v.point([offset, 0]);
      metadata = {
        command: "objective",
        args: { lat_deg, lon_deg },
        authority_epoch: 1,
        seq: 1,
        task_id: 1,
      };
      preview = v.terminal
        ? { ready: false, reason: v.terminal }
        : v.preview({ id: 1, metadata });
    }
    const row = {
      site: site.name,
      seed: v.job.seed,
      tp: settings.swellPeriod,
      hs: settings.swell,
      start: v.ms,
      launch: v.job.sea.start,
      trim: v.job.scenario.launch_trim,
      ready: preview.ready,
      reason: preview.reason,
      startRoll: round(v.frame.roll * deg),
      startWing: round(v.frame.encoder * deg),
      windAge:
        v.frame.wind_solution?.ms == null
          ? null
          : v.ms - v.frame.wind_solution.ms,
    };
    rows.push(row);
    row.samples = [];
    if (!preview.ready) continue;
    if (!planned)
      v.apply(
        {
          boot_epoch: 1,
          last_command: metadata,
          command_expires_utc: now + 25,
        },
        now,
      );
    let n = 0,
      square = 0,
      heel = 0,
      max = 0,
      over = 0,
      travel = 0,
      sweep = 0,
      jumps = 0;
    const start = v.frame.p,
      energy = v.frame.energy_j;
    let last = v.frame.encoder,
      lastCmd;
    while (
      v.ms < row.start + 60000 &&
      !v.terminal &&
      v.phase !== "complete" &&
      v.phase !== "interrupted"
    ) {
      v.advance(100, now + Math.floor((v.ms + 100 - row.start) / 1000));
      const f = v.frame;
      if (
        f.supervisor.abort !== "None" ||
        f.supervisor.finished ||
        f.supervisor.lost
      )
        break;
      if (!f.supervisor.enabled) continue;
      // Score the achieved chord relative to air at the rig, modulo reversal.
      const [x, y] = f.apparent_flu_mps;
      const incidence = deg * Math.asin(Math.sin(Math.atan2(y, x) - f.sail));
      const roll = Math.abs(f.roll * deg);
      row.samples.push([
        v.ms,
        round(roll),
        round(f.p[0] - start[0]),
        round(f.command.sail * deg),
        round(f.encoder * deg),
      ]);
      square += incidence ** 2;
      heel += roll ** 2;
      over += +(roll > 30);
      max = Math.max(max, roll);
      travel += Math.abs(f.encoder - last);
      if (lastCmd != null) {
        const delta = Math.abs(f.command.sail - lastCmd);
        sweep += delta;
        jumps += +(delta > Math.PI / 2);
      }
      last = f.encoder;
      lastCmd = f.command.sail;
      if (
        process.env.SWELL_TRACE &&
        slot === Number(process.env.TRACE_SLOT ?? 0) &&
        draw === 0
      )
        console.error(
          [
            v.ms,
            f.command.mode,
            roll,
            incidence,
            f.estimate.apparent * deg,
            f.command.sail * deg,
            f.encoder * deg,
            f.wind_solution ? v.ms - f.wind_solution.ms : null,
          ]
            .map((x) => (typeof x === "number" ? round(x) : x))
            .join(" "),
        );
      n++;
    }
    const f = v.frame;
    Object.assign(row, {
      end: v.ms,
      endWindAge:
        f.wind_solution?.ms == null ? null : v.ms - f.wind_solution.ms,
      state: v.phase,
      terminal: v.terminal ?? null,
      fault: f.supervisor.abort,
      attempts: f.integrated.attempted,
      rejected: f.integrated.rejected_wind,
      wetReject: f.integrated.wet_reject,
      outsideFlow: f.integrated.outside_flow,
      lastHeadValid: f.integrated.wind_valid,
      lastSpreadUs: f.integrated.spread_us,
      veto: f.geography.reason,
      n,
      jumps,
      travel: round(travel),
      sweep: round(sweep),
      incidenceRms: n ? round(Math.sqrt(square / n)) : null,
      heelRms: n ? round(Math.sqrt(heel / n)) : null,
      peak: round(max),
      over,
      dx: round(f.p[0] - start[0]),
      dy: round(f.p[1] - start[1]),
      joules: round(energy - f.energy_j),
    });
  }
}
console.log(
  JSON.stringify(
    {
      cart: hash(cart),
      solver: hash(bytes),
      driver: hash(read(new URL(import.meta.url))),
      runtime: data.meta.runtime,
      configuration: data.jobs[data.initial].sea.installed.identity,
      node: process.version,
      vessel: hash(read(path("sim/vessel.js"))),
      engine: hash(read(path("sim/engine.js"))),
      planned,
      columns: ["ms", "absHeelDeg", "eastM", "commandDeg", "encoderDeg"],
      weather: hash(JSON.stringify(atlas.waveSource)),
      preset,
      offset,
      rows,
    },
    null,
    2,
  ),
);
