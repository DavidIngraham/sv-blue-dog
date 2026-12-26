// One compiled river module may be shared. Every hull gets its own Rust
// instance, estimator clocks, BD02 navigator, controller and physical state.
import { origin, north, east } from "../common.js";
import { engine } from "./engine.js";

const angle = (r) => round((450 - (r * 180) / Math.PI) % 360) % 360;
const round = (v) => Number(v.toFixed(2));
const encoder = new TextEncoder();
const legEN = ([lat, lon], [x, y]) => [
  (lon - origin[0]) * east - x,
  (lat - origin[1]) * north - y,
];
const milli = (x, max, sign = 1) =>
  Number.isFinite(x) && Math.abs(Math.round(x * 1000)) <= max
    ? Math.round(sign * x * 1000)
    : null;
export const cameras = ["Reach", "Chase", "Beam", "Aerial", "Bow", "W1G"];
function seaValues(s) {
  return {
    wind: s.wind[0],
    cross: s.wind[1],
    flow: s.current[0],
    drift: s.current[1],
    wave: s.hs,
    period: s.period,
    swell: s.jonswap.swell?.hs ?? 0,
    swellPeriod: s.jonswap.swell?.period ?? null,
  };
}
// The single-argument form describes a particular solve (e.g. Watch audit).
// Only a packaged site catalogue can supply alternative weather. Keep that
// separate from the Rust job and never fall back to another launch's sea.
export function conditions(job, data) {
  const s = job.scenario;
  const result = {
    site: s.name,
    ...seaValues(s),
    rain: job.sea.rain,
    wake: !!s.wake_passage,
    duration: job.reach.policy.duration,
  };
  if (data) {
    const site = data.renderer.atlas.sites.find((row) => row.name === s.name);
    if (!site?.weather) throw Error("Missing weather for " + s.name);
    result.weather = site.weather;
  }
  return result;
}
export const defaultWeather = "Dry calm";
export function weatherCases({ site, weather, rain, duration, timed }) {
  function row(name, dry = false) {
    const source = weather?.[name];
    if (!source?.jonswap || !Object.hasOwn(source.jonswap, "swell") ||
        source.jonswap.stress_spread_deg != null)
      throw Error("Missing regional weather · " + site + " · " + name);
    return {
      site,
      source,
      ...seaValues(source),
      rain: dry ? 0 : rain,
      duration,
      timed,
      wake: false,
    };
  }
  return {
    [defaultWeather]: row(defaultWeather, true),
    Light: row("Light"),
    "Light dry": row("Light", true),
    Installed: row("Gorge breeze"),
    "Gorge blow": row("Gorge blow"),
    Gorge: row("Gorge"),
    Swell: row("Swell"),
  };
}
// A site change replaces every derived value, except fields the operator
// actually edited. Choosing a named sea again clears those weather edits.
// Neither a DOM range thumb nor a rounded output supplies untouched inputs.
export function trialConditions(data, active, change = {}) {
  const site = change.site ?? active.site;
  if (!Object.hasOwn(data.jobs, site)) throw Error("Unknown starting location");
  const installed = conditions(data.jobs[site], data);
  const presets = weatherCases(installed);
  const preset = change.preset ?? active.preset ?? defaultWeather;
  if (!Object.hasOwn(presets, preset)) throw Error("Unknown weather preset");
  const edits = change.preset ? {} : { ...active.edits };
  for (const k of Object.keys(presets[preset])) {
    if (k === "site" || k === "source" || k === "duration" || k === "timed") continue;
    if (change[k] !== undefined) edits[k] = change[k];
  }
  return {
    ...presets[preset],
    preset,
    edits,
    ...edits,
    duration: change.duration ?? active.duration ?? installed.duration,
    windHead: change.windHead ?? active.windHead ?? "Compensated",
    timed: change.timed ?? active.timed ?? false,
  };
}

// An isolated numerical study, like the experimental dock. This instance
// has no station, identity, message serializer, command input or release.
export async function stressTrial(binary, batch, activeJob, reference) {
  const j = reference?.jonswap;
  if (!j?.stress_spread_deg || j.directions !== 1 || j.swell != null)
    throw Error("Missing single-train Hatchery reference");
  const job = structuredClone(activeJob);
  job.bins = 16;
  Object.assign(job.scenario, structuredClone(reference), { wake_passage: false });
  job.reach.policy.flow = job.scenario.current.slice(0, 2);
  const engineInput = { ...batch, jobs: [job] };
  const sim = await engine(binary);
  const gate = sim.preview(engineInput);
  if (gate.permitted !== false || gate.reason !== "stress only")
    throw Error("Expected an unreleased stress case");
  const { world } = sim.start(engineInput);
  return {
    job,
    world,
    advance(ms) {
      const { frame, metrics } = sim.advance(ms);
      return { frame, terminal: metrics?.terminal };
    },
  };
}

// Study choices never change the enrolled job or its observation channels.
export function stabilityTrial(profile, mode) {
  if (!mode || mode === "Standard") return undefined;
  const options = {
    "Reference": ["Reference", false, false, false],
    "Reference + launch": ["Reference", true, false, false],
    "Reference + control": ["Reference", true, true, false],
    "Reference + balance": ["Reference", true, true, true],
    "W1G + control": ["Head", true, true, false],
    "W1G + backup": ["Diverse", false, false, false],
    "Combined": ["Diverse", true, true, true],
  };
  if (!profile || !Object.hasOwn(options, mode)) throw Error("Missing stability profile");
  const [source, staged, predictive, balance] = options[mode];
  return { profile, source, staged, predictive, balance };
}

// Compare an eastbound departure with Hold at the same site. The isolated
// solver starts with a preplanned route and stops at the first withdrawal.
export async function trimTrial(binary, batch, activeJob, settings) {
  const job = structuredClone(activeJob);
  Object.assign(job.scenario, structuredClone(settings.source), {
    wake_passage: false, end: 80,
  });
  job.sea.rain = settings.rain;
  if (settings.stability) job.sea.stability = settings.stability;
  job.reach.policy.flow = job.scenario.current.slice(0, 2);
  job.reach.region.target = [80, 0];
  const input = { ...batch, jobs: [job] };
  const sim = await engine(binary);
  const gate = sim.preview(input);
  if (!gate.permitted) throw Error("BD02 inhibits trim trial · " + gate.reason);
  const { world } = sim.start(input);
  let elapsed = 0, last, lastTarget;
  return {
    job, world,
    advance(ms) {
      // A slow display must not skip the first 100 ms control stop.
      while (!last || (!last.terminal && elapsed < ms)) {
        if (last) elapsed = Math.min(ms, (Math.floor(elapsed / 100) + 1) * 100);
        const { frame, metrics } = sim.advance(elapsed);
        const s = frame.supervisor;
        const terminal = metrics?.terminal || (s.abort !== "None" ? s.abort :
          s.lost ? "Lost" : s.finished ? "Finished" : null);
        if (s.enabled) lastTarget = frame.command.sail;
        last = { frame, terminal, lastTarget };
      }
      return last;
    },
  };
}

// Local simulation display only. Never feed truth back to a task or packet.
export function trimReadout(f, lastTarget) {
  const deg = x => Math.round(x * 180 / Math.PI) + "°";
  const age = f.wind_solution ? ((f.ns / 1e6 - f.wind_solution.ms) / 1000).toFixed(1) + " s" : "missing";
  const target = f.supervisor.enabled ? "target " + deg(f.command.sail)
    : Number.isFinite(lastTarget) ? "drive off · last target " + deg(lastTarget) : "drive off";
  const load = f.wind_load;
  const roll = f.roll_observer;
  const moment = roll?.wave_limited ? " · Roll moment uncertain (wave motion)" : roll ? " · Roll moment " + (roll.moment_nm > 0 ? "+" : "") +
    roll.moment_nm.toFixed(1) + " N·m" + (roll.resolved ? "" : " (uncertain)") : " · Roll estimate unavailable";
  const study = f.stability, forecast = study?.forecast;
  const origin = study?.alternate_ms != null && study.alternate_ms === f.wind_solution?.ms
    ? (study.source === "Reference" ? "Ideal reference" : "Backup") : "W1G";
  const source = load?.coasting ? "Coasting · awaiting " + (study ? "wind" : "W1G") :
    !f.wind_fresh ? "No fresh wind" : load?.high ? origin + " · High load · heel supported" : origin;
  const trial = study?.restrained ? " · Launch restrained" : !forecast ? "" :
    forecast.applied ? " · Predicted peak " + deg(forecast.peak_rad) +
      " · Rudder submerged in 0.3 s " + Math.round(100 * forecast.blade_fraction) + "%" +
      " · Wind spread " + forecast.uncertainty_mps.toFixed(1) + " m/s" +
      (forecast.load_nm == null ? "" : " · Mast " + forecast.load_nm.toFixed(1) + " N·m")
    : " · Stabilization proposal only · drive off";
  const projected = load && (f.wind_fresh || load.coasting)
    ? " · Rig estimate " + load.rig_speed_mps.toFixed(1) + " m/s at " + deg(load.rig_from_rad)
      + " · Head elevation " + deg(load.head_elevation_rad) : "";
  return "Wing " + deg(f.encoder) + " · " + target + " · " + f.command.mode +
    " · Heel " + deg(f.roll) + " · Wind age " + age + " · " + source + projected + moment + trial;
}

function admitted(data, sim, settings, slot) {
  const job = structuredClone(data.jobs[settings.site]);
  if (!job) throw Error("Unknown starting location");
  if (!["Compensated", "Behavioral", "Firmware", "Disconnected"].includes(settings.windHead ?? "Compensated"))
    throw Error("Unknown W1G backend");
  // Keep the installed mast and its acquisition cost. Withhold every reply
  // through the same fault used by the integrated equipment trials.
  if (settings.windHead === "Disconnected") {
    delete job.sea.windHead;
    job.integrated.events.push({ fault: "Wind", start: 0, end: 4294967200 });
  } else if (settings.windHead && settings.windHead !== "Compensated")
    job.sea.windHead = settings.windHead;
  else delete job.sea.windHead;
  const s = job.scenario;
  if (settings.source) Object.assign(s, structuredClone(settings.source));
  if (s.jonswap.stress_spread_deg != null)
    throw Error("Stress trials cannot join the fleet");
  s.wake_passage = !!settings.wake;
  if (slot >= 6) job.reach.region.origin[1] += slot === 11 ? -50 : 50;
  job.seed += 101 * slot;
  if (settings.rain!==undefined) {
    if(!Number.isFinite(settings.rain)||settings.rain<0||settings.rain>1)
      throw Error("Invalid rain forcing");
    job.sea.rain=settings.rain;
  }
  s.wind[0] = settings.wind;
  s.wind[1] = settings.cross;
  s.current[0] = settings.flow;
  s.current[1] = settings.drift;
  job.reach.policy.flow = s.current.slice(0, 2);
  s.hs = settings.wave;
  s.period = settings.period;
  if (s.jonswap.swell) {
    s.jonswap.swell.hs = settings.swell;
    s.jonswap.swell.period = settings.swellPeriod;
  } else if (settings.swell > 0) {
    throw Error("No incoming train · Choose a sea with swell");
  }
  const batch = { ...data.batch, jobs: [job] };
  let cause;
  for (const distance of [120, 80, 50]) {
    s.end = distance;
    job.reach.region.target = [distance, 0];
    const verdict = sim.previewInteractive(batch);
    if (verdict.permitted) {
      const { world } = sim.startInteractive(batch);
      return { job, world };
    }
    cause = verdict.regional?.rejection || verdict.decision?.reason || verdict.reason;
  }
  throw Error("BD02 inhibits departure · " + cause);
}
function pose(b, ms, lights, valid) {
  const nav = b.nav_at_ms,
    hms = b.heave_at_ms ?? 0;
  if (![nav, hms].every((v) => Number.isSafeInteger(v) && v >= 0 && v <= ms))
    return;
  return {
    v: 1,
    ms,
    nav,
    hms,
    h:
      valid && b.heave_valid && hms >= 6000 && ms - hms <= 150
        ? milli(b.heave, 2147483647)
        : null,
    p: valid ? milli(b.pitch, 1571, -1) : null,
    w: valid ? milli(b.sail, 3150) : null,
    r: valid ? milli(b.rudder, 1000, -1) : null,
    l: typeof lights === "boolean" ? lights : null,
  };
}

export class Vessel {
  static async create(data, binary, id, slot, settings, now) {
    const solver = await engine(binary);
    if (!solver.supportsLoiter)
      throw Error("Fleet requires a current river.wasm");
    const v = new Vessel();
    v.data = data;
    v.solver = solver;
    v.id = id;
    v.slot = slot;
    v.seq = 0;
    v.epoch = Date.now();
    v.edge = { boot_epoch: 1 };
    // Keep startup sensing and drift active. A new controller in an
    // existing exercise must wait for an order before any movement grant.
    v.hold = true;
    const { job, world } = admitted(data, solver, settings, slot);
    v.job = job;
    v.world = world;
    v.config = job.sea.installed.identity;
    v.service = data.service?.[settings.site];
    v.ms = 0;
    v.advance(7000, now);
    return v;
  }
  steeringOverload() {
    this.helmLine = true;
    this.solver.interlock(true);
  }
  interrupt(phase) {
    // Cancel at the current solver boundary, even between control grants or
    // when the trial clock is paused. This is not a new sensor acquisition.
    this.hold = true;
    this.phase = phase;
    this.goal = this.leg = this.dwell = this.manualUntil = this.grant = undefined;
    this.solver.hold();
    this.frame = this.solver.advance(this.ms).frame;
  }
  advance(ms, now, observePackets) {
    if (this.terminal) return;
    if (this.manualUntil && now >= this.manualUntil) this.interrupt("expired");
    if (ms <= 0 && this.frame) return;
    const response = this.solver.advance(this.ms + ms);
    observePackets?.(response.received);
    this.frame = response.frame;
    this.ms = Math.round(this.frame.ns / 1e6);
    this.captured = now;
    this.leg = this.hold ? undefined : response.leg;
    this.terminal = response.metrics?.terminal;
    this.dwell = this.hold ? undefined : response.goal?.remaining_ms;
    if (this.task && !this.hold) {
      if (this.ms < this.grant) this.phase = "accepted";
      else if (response.arrived && !response.goal) this.phase = "complete";
      else if (this.frame.supervisor.finished) {
        // A protected home leg may finish after an interrupted dwell. The
        // solver owns the loiter outcome, even when it reaches the dock.
        this.phase = response.goal
          ? response.goal.state
          : "complete";
      } else if (
        this.frame.command.fault !== "None" ||
        this.frame.geography.reason
      )
        this.phase = "interrupted";
      else this.phase = response.goal?.state ?? "active";
    }
  }
  describe(focus = false) {
    const b = this.frame.estimate;
    return {
      id: this.id,
      trial_s: this.ms / 1000,
      wing: trimReadout(this.frame),
      heading_deg: angle(b.yaw),
      speed_mps: round(Math.hypot(b.vx, b.vy)),
      heel_deg: round((b.roll * 180) / Math.PI),
      usable_wh: round(b.wh),
      terminal: this.terminal,
      solar_model_w: this.frame.integrated.solar_w,
      task_id: this.task,
      goal_state: this.phase,
      fault: this.helmLine ? "Helm" : undefined,
      // Physical coordinates are private to the simulation host. No truth
      // position is copied into a status, science record or task decision.
      simXY: this.frame.p
        .slice(0, 2)
        .map((x, i) => x + this.job.reach.region.origin[i]),
      memory_mb: round(this.solver.memoryBytes() / 1048576),
      ...(focus ? { frame: this.frame } : {}),
    };
  }
  point([u, v]) {
    const [x, y] = this.job.reach.region.origin;
    return [
      Number((origin[1] + (y + v) / north).toFixed(7)),
      Number((origin[0] + (x + u) / east).toFixed(7)),
    ];
  }
  make(kind, fields) {
    const b = this.frame.estimate;
    const [lat_deg, lon_deg] = this.point([b.x, b.y]);
    return {
      vessel_id: this.id,
      source_id: this.id + "-wasm",
      config_id: this.config,
      clock_id: "demo-utc",
      epoch: this.epoch,
      seq: ++this.seq,
      utc_s: this.captured,
      kind,
      schema: "blue." + kind + ".v1",
      payload: { lat_deg, lon_deg, datum: "WGS84", ...fields },
    };
  }
  status(path, lights, at, now) {
    const f = this.frame,
      b = f.estimate,
      e = this.edge;
    const valid = b.nav_valid === true && this.ms - b.nav_at_ms <= 300;
    const helmFault = this.helmLine && f.command.fault === "Safety";
    const recovery = !!(
      helmFault ||
      f.command.mode === "Retrieve" ||
      f.supervisor.lost
    );
    const emergency = !!e.aborted;
    const faults = [
      ...(helmFault ? ["Helm"] : []),
      ...(f.command.fault === "None" ? [] : [f.command.fault]),
      ...(f.geography.reason ? ["BD02 " + f.geography.reason] : []),
      ...(e.trial ? ["Firmware trial"] : []),
      ...(this.goalError ? ["Command failed"] : []),
      ...(emergency ? ["Abort"] : []),
    ];
    // Keep the 1.5 s duplex poll, but leave whole thin-link windows for
    // science. Losses still advance real age. A paused boat cannot create
    // a fresh fix by replying to a poll. Urgent changes override cadence.
    const health = Number.isSafeInteger(now) && now > this.captured;
    let heartbeat;
    if (Number.isFinite(at)) {
      const priority = JSON.stringify([
        this.task,
        this.phase,
        lights,
        path.generation,
        faults,
        valid,
        recovery,
        e.boot_epoch,
        e.map?.sha256,
        e.level?.id,
        b.wh <= f.supervisor.reserve_wh,
      ]);
      const slow = path.active === "LoRa" || path.active === "Offline";
      const last = this.prior;
      const held = last?.ms === this.ms;
      // An ended or paused plant only has fresh link/latch information.
      // Use acquisition UTC for every sensor, pose, guard and public fix.
      // Heartbeat UTC indicates contact by the simulated device alone.
      if (health && held) heartbeat = now;
      if (
        last &&
        last.priority === priority &&
        (last.ms === this.ms
          ? !heartbeat || at - last.at < 15000
          : slow && at - last.at < 7500)
      )
        return null;
      this.prior = { ms: this.ms, at, priority };
    }
    const stamp = (t) => this.captured - Math.floor((this.ms - t) / 1000);
    const s = f.wind_solution,
      speed = round(Math.hypot(b.vx, b.vy));
    const wind =
      f.wind_fresh && s && Number.isFinite(s.speed) && s.ms <= this.ms && s.confidence > 0;
    const event = this.make("status", {
      boot_epoch: e.boot_epoch,
      heartbeat_utc: heartbeat,
      position_valid: valid,
      recovery,
      emergency,
      ...(helmFault ? { helm_fault: true } : {}),
      low_energy: b.wh <= f.supervisor.reserve_wh,
      trial_ended: !!f.supervisor.finished,
      mode: this.hold ? "Hold" : f.command.mode,
      faults,
      service: this.service,
      path: path.active,
      link_mode: path.mode,
      link_reason: path.reason,
      heading_deg: angle(b.yaw),
      speed_mps: speed,
      heel_deg: round((b.roll * 180) / Math.PI),
      pose: pose(b, this.ms, lights, valid),
      usable_wh: round(b.wh),
      reserve_wh: round(f.supervisor.reserve_wh),
      return_wh: this.hold || !Number.isFinite(f.geography.return_wh)
        ? undefined : round(f.geography.return_wh),
      chart_revision: f.geography.regional.header.revision,
      chart_sha256: this.data.meta.sha256,
      reach_id: this.data.meta.reach,
      chart_datum: this.data.meta.reference,
      installed_revision: e.map?.revision,
      installed_sha256: e.map?.sha256,
      installed_level_utc: e.level?.metadata?.utc_s,
      gauge_qualified: false,
      task_id: this.task,
      goal_state: this.phase,
      goal_error: this.goalError,
      dwell_left_s:
        this.dwell == null ? undefined : Math.ceil(this.dwell / 1000),
      goal: this.goal,
      control: this.hold ? "Hold" : f.operator.mode,
      trial_s: this.ms / 1000,
      loiter_v1: true,
      mission_deadline_v1: true,
      heading_v1: true,
      ...(this.leg
        ? {
            leg_start: this.point(this.leg[0]),
            leg_target: this.point(this.leg[1]),
          }
        : {}),
      ...(wind
        ? {
            wind_mps: round(s.speed),
            wind_from_deg: angle(s.wind_from),
            wind_utc: stamp(s.ms),
          }
        : {}),
      ...(valid && speed > 0
        ? {
            course_deg: angle(Math.atan2(b.vy, b.vx)),
            course_utc: stamp(b.nav_at_ms),
          }
        : {}),
    });
    // Preserve the fault+boot+authority subset and the whole pose on thin
    // links. Omitted channels are absent and must not be backfilled as fresh.
    if (["LoRa", "Offline"].includes(path.active)) {
      for (const group of [
        ["service"],
        [
          "reach_id",
          "chart_datum",
          "installed_revision",
          "installed_sha256",
          "installed_level_utc",
          "gauge_qualified",
          "trial_s",
          "control",
          "goal",
        ],
        ["leg_start", "leg_target"],
        ["return_wh", "link_reason"],
        ["wind_utc", "wind_from_deg", "wind_mps"],
        ["course_deg", "course_utc"],
        ["goal_error"],
        ["pose"],
      ]) {
        if (encoder.encode(JSON.stringify(event)).length <= 980) break;
        for (const field of group) delete event.payload[field];
      }
    }
    return event;
  }
  measurement(q) {
    if (this.service?.profile === "platform" || this.config === "SC-01-PV2-960-BLANK")
      throw Error("Sealed blank · no laboratory");
    const wind = this.frame.wind_solution,
      synthetic = typeof q === "object";
    if (!synthetic && !wind) throw Error("No W1G report");
    const m = synthetic
      ? q
      : {
          name: "wind_speed",
          value: wind.speed,
          unit: "m/s",
          uncertainty: 0.5,
        };
    if (
      !/^[\w-]{1,64}$/.test(m.name) ||
      !Number.isFinite(m.value) ||
      !Number.isFinite(m.uncertainty) ||
      m.uncertainty < 0 ||
      !m.unit
    )
      throw Error("Incomplete measurement");
    return this.make("science", {
      boot_epoch: this.edge.boot_epoch,
      ...(["active", "transit", "loiter"].includes(this.phase) && !this.hold
        ? { task_id: this.task }
        : {}),
      product_id: m.name,
      window_id: "trial-" + this.epoch + "-" + this.ms,
      sensor_id: synthetic ? "lab-synthetic" : "W1G",
      commission_id: "virtual-bench",
      calibration_id: "illustrative-only",
      measurements: [m],
      sample_valid: !!this.frame.estimate.nav_valid && (synthetic || !!this.frame.wind_fresh) && (m.valid ?? true),
    });
  }
  screen(m, commit = false) {
    if (this.terminal) throw Error("Trial ended · " + this.terminal);
    const f = this.frame;
    if (this.edge.aborted) throw Error("Abort latched");
    if (this.helmLine) throw Error("Steering overload latched");
    if (this.edge.trial) throw Error("Firmware trial in progress");
    if (f.geography.reason) throw Error("BD02 veto " + f.geography.reason);
    if (f.command.fault !== "None") throw Error("Controller fault · " + f.command.fault);
    if (f.supervisor.finished) throw Error("Finish reported");
    if (!f.estimate.nav_valid) throw Error("Position unavailable");
    const args = m.args;
    const deadlineMs = args.mission_deadline_utc === undefined
      ? null : this.ms + 1000 * (args.mission_deadline_utc - this.captured);
    if (deadlineMs !== null && (!Number.isSafeInteger(deadlineMs) || deadlineMs <= this.ms))
      throw Error("Mission deadline passed");
    const survey = args.mode === "survey";
    if (
      m.command === "loiter" ||
      m.command === "objective" ||
      survey ||
      args.mode === "return"
    ) {
      const region = this.job.reach?.region;
      if (!region?.origin) throw Error("Regional chart unavailable");
      if (survey && (!Array.isArray(region.target) || region.target.length !== 2 ||
          !region.target.every(Number.isFinite)))
        throw Error("Installed survey target unavailable");
      // Survey is a new request for the installed ENU destination. Never
      // restore a previously interrupted route or its loiter allowance.
      const end =
        args.mode === "return"
          ? [0, 0]
          : survey ? region.target : legEN([args.lat_deg, args.lon_deg], region.origin);
      const result =
        m.command === "loiter"
          ? this.solver.loiter(end, args.radius_m, args.dwell_s, commit, deadlineMs)
          : this.solver.objective(end, commit, deadlineMs, args.mode === "return");
      if (!result.permitted) throw Error("BD02 veto " + result.reason);
      return result.change;
    }
    let helm;
    if (m.command === "heading")
      helm = {
        mode: "Heading",
        yaw: (((450 - args.heading_deg) % 360) * Math.PI) / 180,
      };
    else if (m.command === "steer")
      helm = {
        mode: "Manual",
        rudder: args.rudder_rad,
        sail: Math.max(-1.57, Math.min(1.57, f.command.sail)),
      };
    else throw Error("Unsupported simulated control");
    if (helm.yaw > Math.PI) helm.yaw -= 2 * Math.PI;
    return this.solver.steer(helm, commit);
  }
  preview(request) {
    try {
      this.screen(request.metadata);
      return {
        id: request.id,
        challenge: request.challenge,
        ready: true,
        reason: "Onboard simulation admitted",
      };
    } catch (error) {
      return {
        id: request.id,
        challenge: request.challenge,
        ready: false,
        reason: error.message.slice(0, 90),
      };
    }
  }
  apply(edge, now, initial = false) {
    if (edge.boot_epoch < this.edge.boot_epoch) return;
    const reboot = this.edge.boot_epoch !== edge.boot_epoch;
    if (!reboot && this.edge.aborted && !edge.aborted) return;
    this.edge = edge;
    if ((initial || reboot) && edge.helm_fault) this.steeringOverload();
    this.solver.interlock(!!(this.helmLine || edge.trial));
    const m = edge.last_command;
    if (reboot) {
      this.task = this.stopSeq = this.goalError = undefined;
      // This includes reopening a journal and swapping in a new solver.
      this.interrupt();
    }
    if (edge.aborted) {
      this.goalError = undefined;
      if (m?.authority_epoch === edge.boot_epoch) {
        this.task = m.task_id;
        if (m.command === "abort") this.stopSeq = m.seq;
      }
      if (!this.hold || this.phase !== "interrupted") this.interrupt("interrupted");
      return;
    }
    if ((edge.helm_fault || edge.trial) && m?.args?.mode !== "hold") return;
    if (this.manualUntil && now >= this.manualUntil) this.interrupt("expired");
    if (!m || m.authority_epoch !== edge.boot_epoch || m.task_id === this.task)
      return;
    // A repeated reply to an earlier preview can never lift a later stop.
    if (this.stopSeq != null && !(m.seq > this.stopSeq)) return;
    this.task = m.task_id;
    this.goalError = undefined;
    this.manualUntil = null;
    this.goal = this.leg = this.dwell = undefined;
    if (m.command === "abort" || m.args.mode === "hold") {
      this.stopSeq = m.seq;
      this.interrupt("hold");
      return;
    }
    if (initial || edge.command_expires_utc <= now) {
      this.interrupt("expired");
      return;
    }
    try {
      const cmd = this.screen(m, true);
      this.grant = cmd.at_ms;
      this.phase = "accepted";
      this.hold = false;
      if (["heading", "steer"].includes(m.command))
        this.manualUntil = edge.command_expires_utc;
      if (m.args.lat_deg !== undefined) this.goal = m.args;
    } catch (error) {
      this.goalError = error.message.slice(0, 90);
      this.interrupt("rejected");
      throw error;
    }
  }
}
