import { StudyTip } from "./StudyTip.jsx";
import React, { useState, useEffect, useRef } from "react";
import { engine } from "./engine.mjs";

export function Helm({ r, sim, publish, close }) {
  const [draft, set] = useState(r.f.operator);
  const [error, warn] = useState("");
  const inputs =
    draft.mode === "Manual"
      ? [
          ["rudder", "Rudder", 29.79],
          ["sail", "Wing shaft", 89.95],
        ]
      : draft.mode === "Heading"
        ? [["yaw", "Compass heading", 360]]
        : [];
  function apply(helm) {
    try {
      if (r.cursor !== null)
        throw Error("Resume at the live edge before steering");
      const change = sim.steer(helm);
      r.job = {
        ...r.job,
        changes: [
          ...(r.job.changes || []).filter((x) => x.at_ms < change.at_ms),
          change,
        ],
      };
      r.playing = true;
      publish();
      warn("");
    } catch (e) {
      warn(e.message);
    }
  }
  return (
    <aside className="panel sheet helm">
      <header>
        <strong>Helm</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <p>
          {r.f.command.mode} · {r.f.operator.mode} · {(r.f.ns / 1e9).toFixed(1)}{" "}
          s
        </p>
        <div className="tabs">
          {["Route", "Heading", "Manual"].map((mode) => (
            <button
              key={mode}
              aria-pressed={mode === draft.mode}
              onClick={() =>
                set({
                  mode,
                  ...(mode === "Manual"
                    ? { rudder: r.f.command.rudder, sail: r.f.command.sail }
                    : mode === "Heading"
                      ? { yaw: r.f.yaw }
                      : {}),
                })
              }
            >
              {mode}
            </button>
          ))}
        </div>
        {inputs.map(([key, name, max]) => {
          const compass = key === "yaw",
            val = compass
              ? (450 - (draft[key] * 180) / Math.PI) % 360
              : (draft[key] * 180) / Math.PI;
          return (
            <label key={key}>
              {name}
              <b>{val.toFixed(1)}°</b>
              <input
                type="range"
                aria-label={name}
                min={compass ? 0 : -max}
                max={max}
                step="0.1"
                value={val}
                onChange={(e) => {
                  let v = +e.target.value;
                  if (compass) v = 90 - v + (v > 270 ? 360 : 0);
                  const next = { ...draft, [key]: (v * Math.PI) / 180 };
                  set(next);
                  apply(next);
                }}
              />
            </label>
          );
        })}
        <StudyTip label="Mode">
          {draft.mode === "Route"
            ? "Follow the survey line to " +
              r.job.scenario.end +
              " m east. Set distance and time in Trial setup."
            : "Moving a slider takes control on the next tick. Avoidance and safety commands take priority."}
        </StudyTip>
        <button className="primary" onClick={() => apply(draft)}>
          Apply & sail
        </button>
        <p>Ordered / measured</p>
        {["rudder", "sail"].map((k) => (
          <p key={k}>
            {k}　{((r.f.command[k] * 180) / Math.PI).toFixed(1)}° /{" "}
            {((r.f[k === "sail" ? "encoder" : k] * 180) / Math.PI).toFixed(1)}°
          </p>
        ))}
        {error && <p role="alert">{error}</p>}
      </div>
    </aside>
  );
}

// The worker is embedded in the offline HTML. It owns a separate WASM instance.
async function work(engine, { data: { batch, wasm, count, arms } }) {
  try {
    const sim = await engine(
      Uint8Array.from(atob(wasm), (s) => s.charCodeAt(0)),
    );
    const base = batch.jobs[0];
    for (let i = 0; i < count; i++) {
      const seed = base.seed + i;
      for (const [pilot, job] of Object.entries(arms)) {
        const metrics = sim.score({
          ...batch,
          jobs: [{ ...job, seed, trace: false }],
        });
        postMessage({ seed, pilot, metrics });
      }
    }
  } catch (e) {
    postMessage({ error: e.message });
  }
}

export function Ensemble({
  r,
  batch,
  wasm,
  start,
  close,
  save,
  provenance,
  experiments,
  selectiveSurvey,
}) {
  const worker = useRef(null);
  const [count, number] = useState(10),
    [paired, compare] = useState(!!r.job.integrated),
    [drives, setDrives] = useState(!!r.job.survey?.beat),
    [error, warn] = useState(""),
    [busy, set] = useState(false),
    [, refresh] = useState(0);
  const result = r.ensemble;
  function stop() {
    worker.current?.terminate();
    worker.current = null;
    set(false);
  }
  useEffect(() => () => worker.current?.terminate(), []);
  function run() {
    const job = structuredClone(r.job);
    const base = { ...batch, jobs: [job] };
    const src =
      "onmessage=(" +
      work.toString() +
      ").bind(null," +
      engine.toString() +
      ");";
    const url = URL.createObjectURL(
      new Blob([src], { type: "text/javascript" }),
    );
    const w = (worker.current = new Worker(url));
    URL.revokeObjectURL(url);
    const rows = [];
    const arms = {};
    if (paired && drives) Object.assign(arms, experiments);
    else if (paired) {
      for (const key of ["economy", "damped", "adaptive", "selective"]) {
        const arm = { ...job };
        delete arm.survey;
        delete arm.low_power_control;
        if (key !== "economy")
          arm.low_power_control = key === "selective" ? "adaptive" : key;
        if (key === "selective")
          arm.survey = job.survey ?? selectiveSurvey(job);
        arms[key] = arm;
      }
    } else arms.current = job;
    const total = count * Object.keys(arms).length;
    r.ensemble = { base, rows, count: total, arms, paired };
    warn("");
    set(true);
    w.onerror = (e) => {
      warn(e.message);
      stop();
    };
    w.onmessage = ({ data }) => {
      if (w !== worker.current) return;
      if (data.error) {
        warn(data.error);
        stop();
        return;
      }
      rows.push(data);
      refresh(rows.length);
      if (rows.length === total) stop();
    };
    w.postMessage({ batch: base, wasm, count, arms });
  }
  const rows = result?.rows || [],
    n = rows.length,
    job = result?.base.jobs[0];
  const mean = (k) => rows.reduce((a, x) => a + x.metrics[k], 0) / n;
  const replay = (seed, pilot) => ({ ...result.arms[pilot], seed });
  return (
    <aside className="panel sheet ensemble">
      <header>
        <strong>Monte Carlo</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <StudyTip label="Pairing">
          Vary wave phases, gusts and sensor draws with consecutive seeds. Keep
          the current scenario and helm schedule fixed. Closing stops
          computation and keeps completed rows.
        </StudyTip>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run();
          }}
        >
          <label>
            Runs from seed {r.job.seed}
            <input
              aria-label="Runs"
              type="number"
              min="1"
              max={Math.min(1000, 2 ** 32 - r.job.seed)}
              required
              disabled={busy}
              value={count}
              onChange={(e) => number(+e.target.value)}
            />
          </label>
          {r.job.integrated && (
            <label>
              <input
                type="checkbox"
                checked={paired}
                disabled={busy}
                onChange={(e) => compare(e.target.checked)}
              />{" "}
              Match {drives ? "wing experiments" : "four pilots"} on every seed
            </label>
          )}
          {experiments && paired && (
            <label>
              Compare
              <select
                aria-label="Compare"
                disabled={busy}
                value={drives ? "drives" : "pilots"}
                onChange={(e) => setDrives(e.target.value === "drives")}
              >
                <option value="pilots">Four pilots · same gear</option>
                <option value="drives">
                  Wing experiments · {Object.keys(experiments).length} per seed
                </option>
              </select>
            </label>
          )}
          {busy ? (
            <button type="button" key="cancel" onClick={stop}>
              Stop
            </button>
          ) : (
            <button className="primary" disabled={!!r.job.leg}>
              Run ensemble
            </button>
          )}
        </form>
        {error && <p role="alert">{error}</p>}
        {result && (
          <>
            <h3>
              {job.scenario.name} · {n} / {result.count} complete
            </h3>
            <progress value={n} max={result.count} />
          </>
        )}
        {n > 0 && (
          <>
            {result.paired ? (
              <PilotResults rows={rows} arms={result.arms} />
            ) : (
              <p>
                {rows.filter((x) => safeFinish(x.metrics)).length} finishes ·{" "}
                {mean("used_wh").toFixed(4)} Wh mean per attempt ·{" "}
                {mean("eligible").toFixed(1)} eligible
              </p>
            )}
            <button
              onClick={() => save("ensemble.json", { provenance, ...result })}
            >
              Save results
            </button>{" "}
            <button
              onClick={() =>
                save("jobs.json", {
                  ...result.base,
                  jobs: rows.map((x) => ({
                    ...replay(x.seed, x.pilot),
                    trace: false,
                  })),
                })
              }
            >
              Native jobs
            </button>
            <table>
              <thead>
                <tr>
                  {[
                    "Replay seed",
                    "Outcome",
                    "Wh",
                    "Cells",
                    "Eligible",
                    ...(job?.sea
                      ? [
                          "Tilt °",
                          "Knockdown s",
                          "Wind usable / attempts",
                          "Outside target",
                          "Weed %",
                        ]
                      : []),
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map(({ seed, pilot, metrics: m }) => (
                  <tr key={pilot + seed}>
                    <td>
                      <button
                        disabled={busy}
                        onClick={() => start(replay(seed, pilot))}
                      >
                        {result.paired ? pilot + " " : ""}
                        {seed}
                      </button>
                    </td>
                    <td>
                      {m.terminal}
                      {m.fault !== "None" ? " · " + m.fault : ""}
                    </td>
                    <td>{m.used_wh.toFixed(4)}</td>
                    <td>
                      {m.cells}/{m.total_cells}
                    </td>
                    <td>{m.eligible}</td>
                    {job?.sea && (
                      <>
                        <td>
                          {((180 * m.peak_tilt_rad) / Math.PI).toFixed(1)}
                        </td>
                        <td>
                          {m.domain.knockdown_ms == null
                            ? "—"
                            : (m.domain.knockdown_ms / 1000).toFixed(2)}
                        </td>
                        <td>
                          {job.sea.sensor === "Legacy"
                            ? "—"
                            : m.sea.wind.scores.accepted +
                              " / " +
                              m.sea.wind.attempts}
                        </td>
                        <td>
                          {job.sea.sensor === "Legacy"
                            ? "—"
                            : m.sea.wind.scores.beyond_target}
                        </td>
                        <td>{Math.round(m.sea.carry.weed * 100)}</td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </div>
    </aside>
  );
}

function safeFinish(m) {
  const truth = m.geography?.truth;
  return (
    m.terminal === "finish" &&
    m.fault === "None" &&
    m.domain?.knockdown_ms == null &&
    !m.entered_exclusion &&
    !m.collision &&
    m.reserve_margin_wh > 0 &&
    (!truth || (!truth.ground && !truth.restricted && !truth.vegetation))
  );
}
function PilotResults({ rows, arms }) {
  const keys = Object.keys(arms),
    n = Math.floor(rows.length / keys.length);
  if (!n) return <output>0 complete matched seeds</output>;
  return (
    <>
      <output>
        {n} complete matched {n === 1 ? "seed" : "seeds"}
      </output>{" "}
      <StudyTip label="Scoring">
        Single legs · mean net Wh and valid readings per attempt. Interrupted
        runs can consume less. Wing and brake figures are mean mWh per attempt.
        Release power is included in the wing total. Chart finishes exclude
        groundings, vegetation and prohibited entries. Slip is total travel
        while asleep or disabled.
      </StudyTip>
      <table>
        <thead>
          <tr>
            {[
              "Trial",
              "Finish",
              "Stalls",
              "Wh",
              "Valid",
              "Wh / useful",
              "Wing",
              "Release",
              "Slip rad",
              "Short s",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {keys.map((k) => {
            const a = rows
              .filter((x) => x.pilot === k)
              .slice(0, n)
              .map((x) => x.metrics);
            const usable = a.reduce(
              (s, x) => s + (safeFinish(x) ? x.integrated.valid : 0),
              0,
            );
            return (
              <tr key={k}>
                <td>{k}</td>
                <td>{a.filter(safeFinish).length}</td>
                <td>
                  {a.filter((x) => x.worm_health.reason === "stall").length}
                </td>
                <td>{(a.reduce((s, x) => s + x.used_wh, 0) / n).toFixed(4)}</td>
                <td>
                  {(a.reduce((s, x) => s + x.integrated.valid, 0) / n).toFixed(
                    1,
                  )}
                </td>
                <td>
                  {usable
                    ? (a.reduce((s, x) => s + x.used_wh, 0) / usable).toFixed(4)
                    : "—"}
                </td>
                {["busWh", "releaseWh", "holdSlipRad", "shortS"].map(
                  (field) => (
                    <td key={field}>
                      {(
                        (a.reduce((s, x) => s + x.worm[field], 0) / n) *
                        (field.endsWith("Wh") ? 1000 : 1)
                      ).toFixed(3)}
                    </td>
                  ),
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}
