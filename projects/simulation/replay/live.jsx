// Private offline regression harness. The GCS imports the instruments directly.
import React, { useEffect } from "react";
import { createRoot } from "react-dom/client";
import { river, installedKit } from "./river.mjs";
import { coords } from "./landscape.mjs";
import { engine } from "./engine.mjs";
import { instruments } from "./study.jsx";

const {
  useTrial,
  coverage,
  installedWiring,
  reaches,
  views,
  trialName,
  drawing,
  atlas,
  Plot,
  time,
  angle,
  label,
  speed,
  deg,
  isTrial,
  blogHome,
  wasm,
} = instruments(JSON.parse(document.getElementById("data").textContent), {
  river,
  installedKit,
});

function App({ sim }) {
  const {
    canvas,
    display,
    panel,
    open,
    fatal,
    r,
    publish,
    start,
    seek,
    toggle,
    setView,
    handlePanel,
    instrument,
    site,
  } = useTrial(sim);
  useEffect(() => {
    function keys(e) {
      if (e.key === "Escape") {
        open(null);
        return;
      }
      if (panel || !r.f || /INPUT|SELECT/.test(e.target.tagName)) return;
      if (e.code === "Space") {
        e.preventDefault();
        toggle();
      }
      if (e.key === "r") start(r.job);
      if (views[+e.key - 1]) setView(views[+e.key - 1]);
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, [panel]);
  const f = display?.f,
    s = r.world?.scenario,
    m = r.metrics;
  return (
    <>
      <canvas ref={canvas} aria-label="Live sailing simulation" />
      {fatal ? (
        <p className="error" role="alert">
          {fatal} · This view requires WebGL 2 and WebAssembly.
        </p>
      ) : !f ? (
        <p className="error">Launching Blue Dog…</p>
      ) : (
        <>
          <header className="mast">
            <div className="brand">
              <img
                width="42"
                height="38"
                alt=""
                src={
                  document.querySelector('meta[name="blue-dog-mark"]').content
                }
              />
              <div>
                <b>
                  {blogHome ? (
                    <a href={blogHome} title="Return to the blog">
                      SV Blue Dog
                    </a>
                  ) : (
                    "SV Blue Dog"
                  )}
                </b>
                <small>
                  {r.job.integrated
                    ? installedWiring?.array
                      ? r.job.sea
                        ? "CAD / " + r.job.sea.spanM.toFixed(2) + " m"
                        : "I1 / PV2"
                      : "I1 / SINGLE LEG"
                    : r.job.h1_steering
                      ? "H1 / SIMULATION"
                      : "NR-01 / "}
                  {r.job.h1_steering
                    ? ""
                    : r.job.section?.installation
                      ? "WING TRIAL"
                      : isTrial(r.job.rig)
                        ? "TRIAL RIG"
                        : "REFERENCE"}
                </small>
              </div>
            </div>
            <span className="case">
              {label(s.name)}{" "}
              <em>
                {r.job.survey?.beat
                  ? (trialName(r.job) ?? "beat")
                  : r.job.survey
                    ? "selective"
                    : r.job.low_power_control || r.job.policy}{" "}
                · {r.job.sensor ? "EKF" : "V1"}
                {drawing(r.job)?.bodies &&
                  ` · ${(r.job.sea.spanM * 1000).toFixed(0)} mm CAD · trial loads`}
              </em>
            </span>
            <nav>
              <button
                disabled={
                  !!m || r.cursor !== null || !!r.job.leg || !!r.job.bench_trace
                }
                onClick={() => handlePanel("helm")}
              >
                Helm
              </button>
              {reaches && (
                <button onClick={() => handlePanel("reach")}>Chart</button>
              )}
              <button onClick={() => handlePanel("signals")}>Signals</button>
              {installedWiring && (
                <button onClick={() => handlePanel("installation")}>
                  Twin
                </button>
              )}
              {coverage && (
                <button
                  onClick={() => {
                    r.subject = "";
                    handlePanel("coverage");
                  }}
                >
                  Coverage
                </button>
              )}
              <button onClick={() => handlePanel("ensemble")}>
                Monte Carlo
              </button>
              <button onClick={() => handlePanel("inspect")}>Telemetry</button>
              <button className="primary" onClick={() => handlePanel("setup")}>
                Trial setup
              </button>
            </nav>
          </header>
          <div className="skyline">
            <div className="mode panel">
              <i className={display.playing ? "on" : ""} />
              {r.cursor !== null
                ? "REPLAY"
                : display.playing
                  ? "LIVE"
                  : "PAUSED"}
              <span>{f.command.mode}</span>
            </div>
            {atlas && (
              <button
                className="panel location"
                onClick={() => handlePanel("map")}
                aria-label="Reach map"
              >
                <span>Reach map</span>
                {site && (
                  <small>
                    {coords(atlas, [
                      site.x + site.eastScale * f.p[0],
                      site.y + f.p[1],
                    ])}
                  </small>
                )}
              </button>
            )}
            <div className="panel camera">
              {views
                .filter((n) => n !== "Reach" || site)
                .map((n) => (
                  <button
                    key={n}
                    aria-pressed={r.view === n}
                    onClick={() => setView(n)}
                  >
                    {n}
                  </button>
                ))}
            </div>
          </div>
          <section className="data">
            <div className="numbers">
              <small>SPEED OVER GROUND</small>
              <div className="speed">
                {speed(f.ground).toFixed(2)} <span>m/s</span>
              </div>
              <div className="instruments">
                <div>
                  <small>HEADING</small>
                  {Math.round((450 - deg(f.yaw)) % 360) % 360}°
                </div>
                <div>
                  <small>HEEL</small>
                  {angle(f.roll)}
                </div>
                <div>
                  <small>{f.integrated ? "APPARENT" : "TRUE WIND"}</small>
                  {f.integrated
                    ? f.integrated.wind_valid
                      ? speed(f.integrated.wind_mps).toFixed(1)
                      : "—"
                    : speed(f.wind).toFixed(1)}{" "}
                  <span>m/s</span>
                </div>
              </div>
            </div>
            <div className="map panel">
              <Plot
                f={f}
                history={r.history}
                s={s}
                reach={r.job.reach}
                route={r.world.regional?.route}
              />
              <footer>
                <b>{Math.hypot(s.end - f.p[0], f.p[1]).toFixed(1)} m</b> to goal
              </footer>
            </div>
          </section>
          <div className="sea">
            <b>JONSWAP</b>　Hs {s.jonswap.stress_spread_deg && "STRESS ONLY · "}
            {Math.hypot(s.hs, s.jonswap.swell?.hs || 0).toFixed(2)} m　·　
            {r.world.waves.length} modes　·　{f.eligible} eligible
            {f.integrated && (
              <>
                {" "}
                · {f.integrated.valid} valid · {f.integrated.reports} AIS ·{" "}
                {f.integrated.pack_v.toFixed(2)} V ·{" "}
                {f.integrated.solar_w.toFixed(2)} W solar
              </>
            )}
          </div>
          {m && r.cursor === null && (
            <article className="panel">
              <small>TRIAL COMPLETE</small>
              <strong>{m.terminal.replaceAll("_", " ")}</strong>
              <p>
                {m.eligible} eligible samples　·　{m.cells}/{m.total_cells}{" "}
                cells
                <br />
                {m.rms_cross_m.toFixed(2)} m cross-track RMS　·　
                {m.retrieval_requests} retrieval requests
                {m.integrated && (
                  <>
                    <br />
                    {m.integrated.valid} valid · {m.used_wh.toFixed(4)} Wh net
                  </>
                )}
                {m.worm?.tripSample && (
                  <>
                    <br />
                    Wing {m.worm_health.reason} at{" "}
                    {(m.worm_health.tripMs / 1000).toFixed(3)} s
                  </>
                )}
              </p>
              <button onClick={() => start(r.job)}>Run again</button>{" "}
              <button onClick={() => handlePanel("inspect")}>
                Inspect results
              </button>
            </article>
          )}
          <div className="transport panel">
            <button
              className="primary play"
              aria-label={display.playing ? "Pause" : "Play"}
              onClick={toggle}
            >
              {display.playing ? "Ⅱ" : "▶"}
            </button>
            <button
              className="reset"
              title="Restart trial"
              aria-label="Restart"
              onClick={() => start(r.job)}
            >
              ↺
            </button>
            <time>{time(f.ns / 1e6)}</time>
            <input
              type="range"
              aria-label="Recorded history"
              title="Review recorded history"
              min="0"
              max={r.history.length - 1}
              value={r.cursor ?? r.history.length - 1}
              onChange={(e) => seek(+e.target.value)}
            />
            <span className="hint">Drag to orbit　·　Scroll to zoom</span>
            <select
              aria-label="Time scale"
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
          </div>
          {instrument}
        </>
      )}
    </>
  );
}
engine(Uint8Array.from(atob(wasm), (s) => s.charCodeAt(0)))
  .then((sim) =>
    createRoot(document.querySelector("#app")).render(<App sim={sim} />),
  )
  .catch((err) => {
    document.querySelector("#app").textContent = String(err);
  });
