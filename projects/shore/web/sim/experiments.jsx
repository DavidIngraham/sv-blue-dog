// Instruments within the simulated GCS. This receives a clone of a departure
// job, never a fleet worker, live state, grant, journal or dispatch function.
// Each selection owns a separate WASM heap, virtual clock and trace.
import React from "react";
import { createRoot } from "react-dom/client";
import { instruments } from "../../../simulation/replay/study.jsx";
import { Docked } from "../../../simulation/replay/StudyTip.jsx";
import { engine } from "../../../simulation/replay/engine.mjs";

const asset = (name) => new URL(name, import.meta.url);
async function read(name, signal) {
  const res = await fetch(asset(name), { signal, credentials: "omit" });
  if (!res.ok) throw Error("Missing experiment data · " + name);
  return res.json();
}

// The publisher binds the deltas to these exact shared assembly and regional
// inputs. Keep the study and the ordinary fleet on one compiled river build.
function restore(fleet, profile) {
  const data = {
    ...profile,
    wasm: fleet.wasm,
    windHead: fleet.renderer.windHead,
  };
  if (profile.installedWiring) {
    data.installedWiring = { ...profile.installedWiring };
    for (const key of ["array", "atlas", "production"])
      data.installedWiring[key] = fleet.renderer[key];
    data.batch = { ...profile.batch, regional: fleet.batch.regional };
  }
  return data;
}

function Dock({ kit, sim, tool, vessel, initialJob, select }) {
  const { useTrial, speed, angle, deg, label, views, Plot } = kit;
  const {
    canvas,
    r,
    fatal,
    display,
    site,
    instrument,
    panel,
    setView,
    handlePanel,
    start,
    toggle,
    seek,
    publish,
  } = useTrial(sim, { initialJob, docked: true });
  const f = display?.f,
    m = r.metrics;
  const active =
    r.cursor !== null ? "Replay" : m ? "Ended" : r.playing ? "Run" : "Paused";
  React.useEffect(() => {
    const dock = canvas.current?.closest("#experiment-dock");
    if (!dock) return;
    dock.scrollTop = 0;
    if (panel) {
      const content = dock.querySelector(".sheet");
      const controls = dock.querySelector(".trial-transport");
      if (content && controls) {
        const bottom = content.getBoundingClientRect().bottom;
        const offset = Math.max(
          0,
          bottom - dock.getBoundingClientRect().bottom,
        );
        dock.scrollTop = Math.min(
          offset,
          Math.max(
            0,
            controls.getBoundingClientRect().top -
              dock.getBoundingClientRect().top,
          ),
        );
      }
    }
  }, [panel, canvas]);
  const tabs = [
    ["setup", "Trial setup"],
    ["helm", "Helm"],
    ...(kit.atlas ? [["map", "Reach map"]] : []),
    ...(kit.reaches ? [["reach", "Chart"]] : []),
    ...(kit.coverage ? [["coverage", "Coverage"]] : []),
    ...(kit.installedWiring ? [["installation", "Twin"]] : []),
    ["signals", "Signals"],
    ["inspect", "Telemetry"],
    ["ensemble", "Monte Carlo"],
  ];
  return (
    <div
      className="trial"
      data-profile={tool}
      data-vessel={vessel}
      onKeyDown={(e) => {
        e.stopPropagation();
        if (e.key === "Escape" && panel) handlePanel(panel);
      }}
    >
      <div className="trial-modes">
        <strong
          tabIndex={0}
          data-tip="Isolated solver · local elapsed time · no transmitted commands"
        >
          {tool === "solar"
            ? "COPY · " + vessel.replace(/^sc/, "SC-")
            : "H1 · OWN SEED"}
        </strong>
        <button
          aria-pressed={tool === "solar"}
          onClick={() => select("solar")}
          data-tip="Installed sailing study, initialized from the selected simulated vessel's departure"
        >
          I1 · Solar
        </button>
        <button
          aria-pressed={tool === "h1"}
          onClick={() => select("h1")}
          data-tip="H1 reference configuration and historic coverage probes. Uses its own hull, depth, controls and seed."
        >
          H1 · Reference
        </button>
      </div>
      <div className="trial-view" data-compact={!!panel}>
        <canvas ref={canvas} aria-label="Experiment scene" />
        {f && (
          <span className="trial-overlay">
            {label(r.job.scenario.name)} · #{r.job.seed} · {f.command.mode}
          </span>
        )}
        {f && !panel && (
          <div className="trial-route" title="Recorded trial path">
            <Plot
              f={f}
              history={r.history}
              s={r.world.scenario}
              reach={r.job.reach}
              route={r.world.regional?.route}
            />
          </div>
        )}
      </div>
      {fatal ? (
        <p role="alert">{fatal}</p>
      ) : (
        f && (
          <>
            <div className="trial-transport">
              <button
                aria-label={r.playing ? "Pause trial" : "Play trial"}
                onClick={toggle}
              >
                {r.playing ? "Ⅱ" : "▶"}
              </button>
              <button aria-label="Restart trial" onClick={() => start(r.job)}>
                ↺
              </button>
              <time>
                Trial · {active} · T+{(f.ns / 1e9).toFixed(1)}s
              </time>
              <input
                aria-label="Trial history"
                type="range"
                min="0"
                max={r.history.length - 1}
                value={r.cursor ?? r.history.length - 1}
                onChange={(e) => seek(+e.target.value)}
              />
              <select
                aria-label="Trial rate"
                value={r.rate}
                onChange={(e) => {
                  r.rate = +e.target.value;
                  publish();
                }}
              >
                {[0.25, 0.5, 1, 2, 5, 10].map((k) => (
                  <option key={k} value={k}>
                    {k}×
                  </option>
                ))}
              </select>
              <select
                aria-label="Trial camera"
                value={r.view}
                onChange={(e) => setView(e.target.value)}
              >
                {views
                  .filter((v) => v !== "Reach" || site)
                  .map((v) => (
                    <option key={v}>{v}</option>
                  ))}
              </select>
            </div>
            <div className="trial-strip">
              <span>
                SOG <b>{speed(f.ground).toFixed(2)} m/s</b>
              </span>
              <span>
                HDG <b>{Math.round((450 - deg(f.yaw)) % 360) % 360}°</b>
              </span>
              <span>
                Heel <b>{angle(f.roll)}</b>
              </span>
              <span>
                {f.integrated ? "AWS" : "TWS"}{" "}
                <b>
                  {f.integrated
                    ? f.integrated.wind_valid
                      ? speed(f.integrated.wind_mps).toFixed(1) + " m/s"
                      : "—"
                    : speed(f.wind).toFixed(1) + " m/s"}
                </b>
              </span>
              <span>
                Hs{" "}
                <b>
                  {Math.hypot(
                    r.world.scenario.hs,
                    r.world.scenario.jonswap.swell?.hs || 0,
                  ).toFixed(2)}{" "}
                  m
                </b>
              </span>
              {f.integrated && (
                <>
                  <span>
                    PV <b>{f.integrated.solar_w.toFixed(2)} W</b>
                  </span>
                  <span>
                    Bus <b>{f.integrated.pack_v.toFixed(2)} V</b>
                  </span>
                </>
              )}
            </div>
            {m && r.cursor === null && (
              <output className="trial-end">
                <b>{m.terminal.replaceAll("_", " ")}</b> ·{" "}
                {m.retrieval_requests} retrieval · {m.eligible} eligible ·{" "}
                {m.cells}/{m.total_cells} cells · {m.rms_cross_m.toFixed(2)} m
                RMS
                {m.integrated && (
                  <>
                    {" "}
                    · {m.integrated.valid} valid · {m.used_wh.toFixed(3)} Wh
                  </>
                )}
                {m.worm?.tripSample && (
                  <>
                    {" "}
                    · {m.worm_health.reason} @{" "}
                    {(m.worm_health.tripMs / 1000).toFixed(2)}s
                  </>
                )}
              </output>
            )}
            <div className="trial-tools">
              {["Configure", "Analyze"].map((name, n) => (
                <div key={name} role="group" aria-label={name + " trial"}>
                  <small>{name}</small>
                  {(n === 0 ? tabs.slice(0, -4) : tabs.slice(-4)).map(
                    ([key, text]) => (
                      <button
                        key={key}
                        data-tip={
                          key === "helm"
                            ? "Control this trial only. No fleet command is sent."
                            : undefined
                        }
                        aria-pressed={panel === key}
                        disabled={
                          key === "helm" &&
                          (!!m ||
                            r.cursor !== null ||
                            !!r.job.leg ||
                            !!r.job.bench_trace)
                        }
                        onClick={() => {
                          if (key === "coverage") r.subject = "";
                          handlePanel(key);
                        }}
                      >
                        {text}
                      </button>
                    ),
                  )}
                </div>
              ))}
            </div>
            <Docked.Provider value={true}>{instrument}</Docked.Provider>
          </>
        )
      )}
    </div>
  );
}

function stylesheet() {
  if (document.querySelector("link[data-experiment-style]")) return;
  const css = document.createElement("link");
  css.rel = "stylesheet";
  css.href = asset("experiments.css").href;
  css.dataset.experimentStyle = "true";
  document.head.append(css);
}

/** Mount only inside the Simulation dock. Switching focus stops a pending
 * load, previous worker, scene and time history. Resets never touch a boat.
 */
export async function mountExperiments(root, { focus, signal, tool, job }) {
  if (
    signal.aborted ||
    !root.closest("#experiment-dock") ||
    !document.querySelector('meta[name="blue-experiments"]')
  )
    throw Error("Experiments unavailable");
  stylesheet();
  const host = createRoot(root);
  const profiles = new Map();
  const shared = Promise.all([
    read("cartridge.json", signal),
    import("./river.js"),
  ]);
  let vessel = focus,
    generation = 0,
    disposed = false;
  function dispose() {
    if (disposed) return;
    disposed = true;
    generation++;
    host.unmount();
    profiles.clear();
    signal.removeEventListener("abort", dispose);
  }
  signal.addEventListener("abort", dispose, { once: true });
  async function select(mode) {
    if (disposed || !["solar", "h1"].includes(mode)) return;
    const key = ++generation;
    tool = mode;
    host.render(<output>Loading · {mode.toUpperCase()}</output>);
    try {
      if (!profiles.has(mode)) profiles.set(mode, read(mode + ".json", signal));
      const [[fleet, scene], profile] = await Promise.all([
        shared,
        profiles.get(mode),
      ]);
      if (disposed || key !== generation) return;
      const data = restore(fleet, profile);
      const sim = await engine(
        Uint8Array.from(atob(data.wasm), (s) => s.charCodeAt(0)),
      );
      if (disposed || key !== generation) return;
      const kit = instruments(data, scene);
      const initialJob = mode === "solar" ? job?.(vessel) : undefined;
      if (mode === "solar" && !initialJob)
        throw Error("Selected trial unavailable");
      host.render(
        <Dock {...{ kit, sim, tool, vessel, initialJob, select }} key={key} />,
      );
    } catch (error) {
      if (disposed || key !== generation) return;
      profiles.delete(mode);
      host.render(
        <div>
          <p role="alert">{error.message}</p>
          <button onClick={() => select(mode)}>Retry</button>
          <button onClick={() => select("h1")}>H1 · Reference</button>
        </div>,
      );
    }
  }
  await select(tool);
  return {
    focus(id) {
      if (id && id !== vessel) {
        vessel = id;
        select(tool);
      }
    },
    dispose,
  };
}
