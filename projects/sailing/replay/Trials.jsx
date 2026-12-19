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
        <p>
          {draft.mode === "Route"
            ? "Follow the survey line to " +
              r.job.scenario.end +
              " m east. Set distance and time in Trial setup."
            : "Moving a slider takes control on the next tick. Avoidance and safety commands take priority."}
        </p>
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
async function work(engine, { data: { batch, wasm, count } }) {
  try {
    const sim = await engine(
      Uint8Array.from(atob(wasm), (s) => s.charCodeAt(0)),
    );
    const base = batch.jobs[0];
    for (let i = 0; i < count; i++) {
      const seed = base.seed + i;
      const metrics = sim.score({ ...batch, jobs: [{ ...base, seed }] });
      postMessage({ seed, metrics });
    }
  } catch (e) {
    postMessage({ error: e.message });
  }
}

export function Ensemble({ r, batch, wasm, start, close, save, provenance }) {
  const worker = useRef(null);
  const [count, number] = useState(10),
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
    r.ensemble = { base, rows, count };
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
      if (rows.length === count) stop();
    };
    w.postMessage({ batch: base, wasm, count });
  }
  const rows = result?.rows || [],
    n = rows.length,
    job = result?.base.jobs[0];
  const mean = (k) => rows.reduce((a, x) => a + x.metrics[k], 0) / n;
  const replay = (seed) => ({ ...job, seed });
  return (
    <aside className="panel sheet ensemble">
      <header>
        <strong>Monte Carlo</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <p>
          Vary wave phases, gusts and sensor draws with consecutive seeds. Keep
          the current scenario and helm schedule fixed. Closing stops
          computation and keeps completed rows.
        </p>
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
              max={Math.min(1000, Number.MAX_SAFE_INTEGER - r.job.seed + 1)}
              required
              disabled={busy}
              value={count}
              onChange={(e) => number(+e.target.value)}
            />
          </label>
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
            <p>
              {rows.filter((x) => x.metrics.terminal === "finish").length}{" "}
              finishes · {mean("used_wh").toFixed(4)} Wh mean per attempt ·{" "}
              {mean("eligible").toFixed(1)} eligible
            </p>
            <button
              onClick={() => save("ensemble.json", { provenance, ...result })}
            >
              Save results
            </button>{" "}
            <button
              onClick={() =>
                save("jobs.json", {
                  ...result.base,
                  jobs: rows.map((x) => ({ ...replay(x.seed), trace: false })),
                })
              }
            >
              Native jobs
            </button>
            <table>
              <thead>
                <tr>
                  {["Replay seed", "Outcome", "Wh", "Cells", "Eligible"].map(
                    (x) => (
                      <th key={x}>{x}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {rows.map(({ seed, metrics: m }) => (
                  <tr key={seed}>
                    <td>
                      <button
                        disabled={busy}
                        onClick={() => start(replay(seed))}
                      >
                        {seed}
                      </button>
                    </td>
                    <td>{m.terminal}</td>
                    <td>{m.used_wh.toFixed(4)}</td>
                    <td>
                      {m.cells}/{m.total_cells}
                    </td>
                    <td>{m.eligible}</td>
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
