// Sandbox only. The operator desk owns no solver access and consumes only
// the station's received projection. Independent radio delays cannot pause
// other hulls or couple the physical clock to a network retry.
import { sha256 } from "../common.js";
import { fleet, stationNow, platform } from "../station.js";
import { Gateway, LinkSelector, radioSession } from "./link.js";
import { FleetClock } from "./clock.js";
import { cameras, conditions, weatherCases, trialConditions, trimReadout, stabilityTrial } from "./vessel.js";
import { river, installedKit } from "./river.js";

const bytes = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
const wall = () => performance.now();
function worker(index) {
  const w = new Worker(new URL("./solver.js", import.meta.url), {
    type: "module",
    name: "Sailing " + index,
  });
  const calls = new Map();
  let counter = 0,
    halted;
  const stop = () => {
    halted = Error("Sailing worker stopped");
    for (const { reject } of calls.values()) reject(halted);
    calls.clear();
    w.terminate();
  };
  w.onerror = stop;
  w.onmessage = ({ data: d }) => {
    const p = calls.get(d.serial);
    if (!p) return;
    calls.delete(d.serial);
    if (d.error) p.reject(Error(d.error));
    else p.resolve(d.value);
  };
  return {
    stop,
    send: (q) =>
      new Promise((resolve, reject) => {
        if (halted) return reject(halted);
        const serial = ++counter;
        calls.set(serial, { resolve, reject });
        w.postMessage({ serial, q });
      }),
  };
}

async function cartridge() {
  const r = await fetch(new URL("./cartridge.json", import.meta.url), {
    mode: "same-origin",
    credentials: "omit",
    cache: "no-store",
  });
  if (!r.ok) throw Error("Missing sailing cartridge");
  const data = await r.json();
  const code = bytes(data.wasm);
  if (
    (await sha256(bytes(data.batch.regional))) !== data.meta.sha256 ||
    (data.wasm_sha256 && (await sha256(code)) !== data.wasm_sha256)
  )
    throw Error("Incorrect sailing cartridge");
  const module = await WebAssembly.compile(code);
  if (platform) {
    const { install } = await import("./platform.js");
    await install(data);
  }
  return { data, module };
}

function modem(id, w, settings, gateway) {
  const selector = new LinkSelector();
  const m = {
    id,
    w,
    settings,
    selector,
    radio: radioSession(fleet, w, stationNow),
    gateway,
    queue: Promise.resolve(),
    events: [],
    cycle: 0,
    dropped: 0,
  };
  m.probe = () =>
    selector.sample(settings.link, settings.catm, settings.lora, wall());
  m.probe();
  return m;
}
function enqueue(m, f) {
  const work = m.queue.then(f);
  m.queue = work.catch((error) => {
    m.fault = error.message;
  });
  return work;
}

async function transport(m, extra = {}, initial = false) {
  const channel = m.probe();
  const exchange = () => deliver(m, channel, extra, initial);
  if (channel.active === "LoRa") return m.gateway.use(exchange);
  return exchange();
}
async function deliver(m, channel, extra, initial) {
  if (m.disposed) return 0;
  const { settings: s } = m;
  const lost = (direction) =>
    (Math.imul(m.cycle + 1 + s.slot * 17 + direction * 31, 2654435761) >>> 0) % 10000 <
    s.loss * 100;
  const { delivery, result, dropped } = await m.radio.poll({
    id: m.id, settings: s, channel, extra, initial, events: m.events,
    route: (loss) => {
      m.probe();
      return m.selector.exchange(channel, loss || m.disposed);
    },
    lost,
  });
  if (dropped) m.dropped++;
  m.edge = result.status;
  m.cycle++;
  m.last = result;
  if (result.radio?.gateway) m.gateway.latest = result.radio.gateway;
  m.fault = null;
  return delivery.link === "LoRa" ? result.radio?.airtime_ms : 0;
}

function settingsFor(id, data) {
  const slot = Number(id.slice(2)) - 1;
  const sites = Object.keys(data.jobs);
  const start = data.jobs[sites[slot % sites.length]];
  // Initial demo conditions only. Preserve the exact installed trial as a
  // selectable configuration without changing any planner or sensor gates.
  return {
    id,
    slot,
    sites,
    config: start.sea.installed.identity,
    cameras,
    ...trialConditions(data, { site: start.scenario.name }),
    camera: "Chase",
    run: true,
    link: "Auto",
    catm: true,
    lora: true,
    delay: 0,
    loss: 0,
    nav: null,
  };
}

// No simulated mutual AIS. The SC-01 N1 is receive-only. Report horizontal
// centre spacing only in the simulation dock. Closest centre distance uses
// a linear sweep between matching ticks, with no collision or helm model.
function spacing(all) {
  for (const m of all) {
    const [x, y] = m.local.simXY;
    let nearest = Infinity;
    for (const other of all) {
      if (other === m) continue;
      const [u, v] = other.local.simXY;
      const current = Math.hypot(u - x, v - y);
      if (current < nearest) {
        nearest = current;
        m.nearest_id = other.id;
        m.nearest_m = current;
      }
      let distance = current;
      if (m.prev && other.prev) {
        const dx = other.prev[0] - m.prev[0],
          dy = other.prev[1] - m.prev[1];
        const vx = u - x - dx,
          vy = v - y - dy;
        const vv = vx * vx + vy * vy;
        const tau =
          vv > 0 ? Math.min(1, Math.max(0, -(dx * vx + dy * vy) / vv)) : 0;
        distance = Math.hypot(dx + tau * vx, dy + tau * vy);
      }
      if (distance < (m.closest_m ?? Infinity)) {
        m.closest_m = distance;
        m.closest_id = other.id;
      }
    }
  }
  for (const m of all) m.prev = m.local.simXY;
}

export async function mountSimulator(root, user, { focus, vessels }) {
  if (!user?.demo)
    throw Error("Sailing trials require an isolated demonstration");
  const ids = [...new Set(vessels)].filter((id) =>
    /^sc(0[1-9]|1[0-2])$/.test(id),
  );
  if (!ids.length) throw Error("No supported virtual vessels");
  let release;
  if (!user.static) {
    if (!navigator.locks)
      throw Error("Open this simulation on localhost or HTTPS");
    const hold = new Promise((resolve) => {
      release = resolve;
    });
    const free = await new Promise((resolve, reject) =>
      navigator.locks
        .request("blue.simulation", { ifAvailable: true }, (lock) => {
          resolve(!!lock);
          if (lock) return hold;
        })
        .catch(reject),
    );
    if (!free) throw Error("Another tab owns the live simulator");
  }
  const gateway = new Gateway();
  const group = new Map(),
    pool = [];
  let scene,
    study,
    observer,
    disposed = false,
    clock,
    heartbeat,
    selected = focus;
  function dispose() {
    if (disposed) return;
    disposed = true;
    clearTimeout(clock);
    clearInterval(heartbeat);
    observer?.stop();
    for (const m of group.values()) m.disposed = true;
    for (const w of pool) w.stop();
    scene?.dispose();
    release?.();
  }
  try {
    const { data, module } = await cartridge();
    observer = worker("preview");
    await observer.send({
      op: "prepareStudy", module, data: { batch: data.batch, stress: data.stress },
    });
    const hardware = navigator.hardwareConcurrency || 4;
    const count = Math.max(
      1,
      Math.min(4, hardware - 1, Math.ceil(ids.length / 3)),
    );
    for (let k = 0; k < count; k++) pool.push(worker(k));
    ids.forEach((id, i) =>
      group.set(id, modem(id, pool[i % count], settingsFor(id, data), gateway)),
    );
    const all = [...group.values()];
    // A loaded exercise is a new controller boot. Never seed another
    // startup passage for an existing journal, even with tied reports.
    const previous = await fleet({ op: "snapshot", limit: 1 });
    const restarting = previous.vessels
      .filter(v => v.history.length || v.sequence || v.tasks.length)
      .map(v => v.id);
    const first = await Promise.all(
      pool.map((w) =>
        w.send({
          op: "init",
          module,
          data: { jobs: data.jobs, batch: data.batch, meta: data.meta, service: data.service },
          hulls: all.filter((m) => m.w === w).map((m) => m.settings),
          restarting,
          now: stationNow(),
        }),
      ),
    );
    for (const a of first.flat()) group.get(a.id).local = a;
    spacing(all);
    const canvas = document.createElement("canvas");
    canvas.style.cssText =
      "width:100%;height:100%;display:block;touch-action:none";
    root.replaceChildren(canvas);
    const C = { ...data.batch.config, pivot: data.renderer.pivot };
    scene = river(
      canvas,
      C,
      data.renderer.array,
      data.renderer.windHead,
      data.renderer.atlas,
      { docked: true },
    );
    const installed = installedKit(data.renderer.production);
    function draw() {
      if (!canvas.clientWidth || !canvas.clientHeight) return;
      if (study) {
        if (!study.view || study.error) return;
        // A preview is never a reason to interrupt the active fleet.
        try {
          scene.draw(study.view.frame, study.observerNs);
        } catch (e) {
          study.error = e.message;
        }
        return;
      }
      const state = group.get(selected)?.local;
      if (state?.frame) scene.draw(state.frame);
    }
    function closeStudy() {
      if (!study) return;
      study = null;
      observer.send({ op: "close" }).catch(() => {});
    }
    function choose(id) {
      const m = group.get(id);
      if (!m) return;
      if (selected !== id) closeStudy();
      selected = id;
      const { world, job } = study?.view ?? m.local;
      const { mast, keelX, arm, pivot } = job.rig;
      Object.assign(C, {
        section: job.section,
        mast,
        keelX,
        arm,
        pivot,
        cg: world.loadedCg,
        mass: job.sea.installed.massKg,
      });
      scene.setup(world, job.traffic?.second, job.reach, installed);
      scene.reset(m.settings.camera);
      draw();
    }
    choose(group.has(focus) ? focus : ids[0]);
    await Promise.all(
      all.map(async (m) => {
        m.rebooted = restarting.includes(m.id);
        await transport(m, m.rebooted ? { condition_reset: true } : {}, true);
        await transport(m);
      }),
    );
    const stepMs = all[0].local.job.step_ms;
    if (!all.every((m) => m.local.job.step_ms === stepMs))
      throw Error("Mixed simulation periods");
    const physics = new FleetClock(stepMs);
    // A study borrows only the existing canvas. Its own worker/clock never
    // participates in the fleet barrier, station steps or account grants.
    async function stress(id, name, comparison = "Standard") {
      if (id !== selected || disposed) return;
      closeStudy();
      if (!name) return choose(id);
      const trim = name === "Swell trim";
      if (!trim && !Object.hasOwn(data.stress, name)) throw Error("Unknown reference");
      // Stop requesting study ticks at the selected recording limit. The
      // independent wave observer can continue after the last hull frame.
      const { timed, duration } = group.get(id).settings;
      const run = (study = {
        name, trim, comparison, speed: trim ? 0.25 : 1, clock: new FleetClock(stepMs),
        cutoff: Math.min(trim ? 60000 : Infinity, timed ? duration * 1000 : Infinity),
      });
      try {
        const { local, settings } = group.get(id);
        run.view = await observer.send(trim
          ? { op: "trim", job: local.job, settings: { ...trialConditions(data, settings, { preset: "Swell" }),
              stability: stabilityTrial(data.stability, comparison) } }
          : { op: "stress", name, job: local.job });
        if (study !== run || disposed) return;
        run.last = wall();
        choose(id);
      } catch (e) {
        if (study !== run || disposed) return;
        closeStudy();
        choose(id);
        throw e;
      }
    }
    function observe(run, t) {
      if (!run?.view || run.busy || run.error || t <= run.last) return;
      const dt = run.clock.advance((t - run.last) * run.speed, ["preview"]).preview;
      run.last = t;
      if (!dt) return;
      if (run.view.terminal) {
        if (run.trim) return;
        const stopped = run.view.frame.ns;
        run.observerNs = Math.min(stopped + 60e9, (run.observerNs ?? stopped) + dt * 1e6);
        return;
      }
      run.busy = true;
      const ms = Math.min(run.cutoff, Math.round(run.view.frame.ns / 1e6) + dt);
      observer.send({ op: "observe", ms }).then(
        (step) => {
          Object.assign(run.view, step);
          if (ms >= run.cutoff) run.view.terminal ??= "Recording complete";
          run.busy = false;
        },
        (error) => { run.error = error.message; },
      );
    }
    let previousTime = wall();
    async function tick() {
      if (disposed) return;
      const t = wall(),
        delta = Math.max(0, t - previousTime);
      previousTime = t;
      observe(study, t);
      // One barrier per frame and a bounded real-time catch-up. Every running
      // boat gets identical virtual milliseconds. No changed integration step.
      const steps = physics.advance(
        delta,
        all.filter((m) => m.settings.run && !m.paused).map((m) => m.id),
      );
      try {
        const responses = await Promise.all(
          pool.map((w) =>
            w.send({ op: "tick", steps, focus: selected, now: stationNow() }),
          ),
        );
        for (const a of responses.flat())
          Object.assign(group.get(a.id).local, a);
        spacing(all);
        if (disposed) return;
        draw();
      } catch (e) {
        for (const m of all) m.fault = e.message;
        return;
      }
      clock = setTimeout(tick, Math.max(0, 65 - (wall() - t)));
    }
    // Scenario controls can change virtual link health, never task identity,
    // device authority or the installation. Retain each prior selection.
    let beforeChallenge;
    function challenge() {
      if (disposed) throw Error("Simulation unavailable");
      const prior=beforeChallenge;
      beforeChallenge=prior ? null : all.map(m=>m.settings.link);
      all.forEach((m,i)=>{
        m.settings.link=prior ? prior[i] : "LoRa";
        m.probe();
      });
    }
    function snapshot(id) {
      const m = group.get(id);
      if (!m) return;
      const { frame, job, world, simXY, ...summary } = m.local;
      const path = m.probe();
      return {
        ...m.settings,
        study: id === selected && study?.view ? {
          name: study.name, comparison: study.comparison,
          wing: study.trim ? trimReadout(study.view.frame, study.view.lastTarget) : null,
          swell: study.view.job.scenario.jonswap.swell,
          seconds: study.view.frame.ns / 1e9,
          terminal: study.error || study.view.terminal,
          observer: study.observerNs == null ? null : study.observerNs / 1e9,
          mode: study.view.frame.command.mode,
          rate: study.speed * study.clock.rate,
        } : null,
        ...summary,
        rate: m.settings.run && !summary.terminal ? physics.rate : 0,
        lag_s: physics.lag_s,
        boot_epoch: m.edge?.boot_epoch,
        rebooted: m.rebooted,
        nearest_m: m.nearest_m,
        nearest_id: m.nearest_id,
        closest_m: m.closest_m,
        closest_id: m.closest_id,
        linkActive: path.active,
        reason: path.reason,
        cycle: m.cycle,
        dropped: m.dropped,
        queued: m.edge?.queued,
        fault:
          m.fault || summary.fault ||
          (m.edge?.aborted ? "Abort" : m.edge?.helm_fault ? "Helm" : null),
        radio: m.last?.radio,
        gateway:{
          report:gateway.latest, local:all.filter(x=>x.selector.current?.active==="LoRa").length,
          fleetLoad:all.filter(x=>x.selector.current?.active==="LoRa").reduce((n,x)=>n+(x.edge?.queued||0),0),
          challenge:!!beforeChallenge,
        },
        receipts: m.last?.receipts,
        edge: m.edge,
      };
    }
    async function configure(id, q) {
      const m = group.get(id);
      if (!m || disposed) throw Error("Unknown vessel");
      const s = m.settings;
      const {
        sample,
        boot,
        helm_fault,
        reset,
        advance,
        step,
        package: kind,
        ...settings
      } = q;
      if (
        settings.link &&
        !["Auto", "LTE", "Dock", "LoRa", "Offline"].includes(settings.link)
      )
        throw Error("Unknown link");
      const restart = reset || settings.site !== undefined;
      if (!restart) Object.assign(s, settings);
      m.probe();
      if (settings.camera && id === selected) scene.reset(s.camera);
      return enqueue(m, async () => {
        if (restart) {
          if (m.events.length)
            throw Error("Retry the pending exchange before restarting");
          const next = { ...s, ...settings, ...trialConditions(data, s, settings) };
          if (!(next.duration >= 15 && next.duration <= 900))
            throw Error("Outside the BD02 voyage duration");
          const start = structuredClone(
            data.jobs[next.site]?.reach.region.origin,
          );
          if (!start) throw Error("Unknown starting location");
          if (next.slot >= 6) start[1] += next.slot === 11 ? -50 : 50;
          if (
            all.some(
              (other) =>
                other !== m &&
                other.local.job.reach.region.origin.every(
                  (v, i) => v === start[i],
                ),
            )
          )
            throw Error("Starting point reserved by another vessel");
          m.paused = true;
          try {
            const state = await m.w.send({
              op: "reset",
              settings: next,
              now: stationNow(),
            });
            try {
              await transport(m, { condition_reset: true }, true);
            } catch (error) {
              await m.w.send({ op: "discard", id });
              throw error;
            }
            m.local = state;
            Object.assign(s, next);
            m.rebooted = true;
            for (const other of all) {
              other.prev = null;
              other.closest_m = null;
              other.closest_id = null;
            }
            spacing(all);
            if (id === selected) choose(id);
          } finally {
            m.paused = false;
          }
        }
        if (advance) {
          if (s.run || advance !== 5) throw Error("Pause before advancing");
          // Use the same synchronized tick, advancing only this paused solver.
          const a = await m.w.send({
            op: "tick",
            steps: { [id]: 5000 },
            focus: id,
            now: stationNow(),
          });
          Object.assign(
            m.local,
            a.find((v) => v.id === id),
          );
          draw();
        }
        if (sample) m.events.push(await m.w.send({ op: "sample", sample, id }));
        if (kind) {
          if (user.static || user.role !== "admin")
            throw Error("Hosted demo administrator required");
          const { draft } = await import("./draft.js");
          await draft(kind, id, m.edge, data);
        }
        const extra = {};
        if (boot && (user.static || user.role !== "admin"))
          throw Error("Hosted demo administrator required");
        if (boot === "restart") {
          extra.restart = true;
          m.rebooted = true;
        }
        if (boot === "healthy" || boot === "failed")
          extra.healthy = boot === "healthy";
        if (helm_fault) {
          Object.assign(m.local, await m.w.send({ op: "steering_overload", id }));
        }
        await transport(m, extra);
        return snapshot(id);
      });
    }
    heartbeat = setInterval(() => {
      for (const m of all) {
        if (m.busy || disposed) continue;
        m.busy = true;
        enqueue(m, () => transport(m)).then(
          () => {
            m.busy = false;
          },
          () => {
            m.busy = false;
          },
        );
      }
    }, 1500);
    clock = setTimeout(tick, 0);
    return {
      snapshot,
      stress,
      references: data.stress,
      previewConditions(id, change) {
        const preview = trialConditions(data, group.get(id).settings, change);
        const presets = weatherCases(conditions(data.jobs[preview.site], data));
        return { ...preview, presets };
      },
      // Static research receives a value copy, never a solver or control bus.
      experimentJob: (id) => user.static && !user.platform
        ? structuredClone(group.get(id)?.local?.job) : undefined,
      configure,
      challenge,
      dispose,
      focus: (id) => {
        if (id !== selected) choose(id);
      },
      resize: draw,
    };
  } catch (error) {
    dispose();
    throw error;
  }
}
