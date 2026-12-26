import { StudyTip } from "./StudyTip.jsx";
import React from "react";

const fmt = (v, n = 2) => (Number.isFinite(v) ? v.toFixed(n) : "—");
const seaFlows = [
  [
    "Air → four paths",
    "integrated.path_mps.0 integrated.path_mps.1 integrated.path_mps.2 integrated.path_mps.3 integrated.spread_us integrated.peak_us integrated.stock_disagree",
  ],
  [
    "Echoes → delays",
    Array.from({ length: 8 }, (_, i) => "integrated.delay_us." + i).join(" "),
  ],
  [
    "Paths → estimate",
    "wind_solution.speed wind_solution.wind_from wind_solution.apparent wind_solution.apparent_speed wind_solution.gust wind_solution.confidence wind_solution.incidence wind_solution.disagreement",
  ],
  [
    "Water → drag and losses",
    "exposure.water_kg exposure.wing_kg exposure.vent.0 exposure.vent.1 exposure.wet exposure.weed exposure.film exposure.dirt",
  ],
  [
    "Acquisition → energy",
    "integrated.acquisition_j integrated.attempted integrated.rejected_wind integrated.wet_reject integrated.outside_flow",
  ],
];
const flows = [
  [
    "AIS → navigation",
    "integrated.age_ms.0 integrated.age_ms.1 integrated.cpa_m.0 integrated.cpa_m.1 integrated.reports integrated.missed integrated.stale integrated.healthy",
  ],
  [
    "Wind → wing",
    "integrated.wind_free_mps.0 integrated.wind_free_mps.1 integrated.wind_local_mps.0 integrated.wind_local_mps.1 integrated.wind_mps.0 integrated.wind_mps.1 integrated.wind_valid",
  ],
  [
    "Wing tip → acoustic paths",
    "integrated.wind_height_m integrated.wind_shear_ratio integrated.wind_layer_loss integrated.wind_tip_loss integrated.wind_wake_loss integrated.rejected_wind",
  ],
  [
    "Wing → stall monitor",
    "worm.opposingNm worm.breakawayNm worm.iqA worm.shorted worm.currentLimited worm.voltageLimited worm.noProgressMs worm.tripped",
  ],
  [
    "Pack → branches",
    "integrated.pack_v integrated.bus_a integrated.solar_w integrated.drive_w integrated.service_w integrated.lab_w integrated.radio_w integrated.battery_w",
  ],
  [
    "Supervisor → motion",
    "integrated.boot integrated.enabled integrated.motion_latched integrated.failed_starts integrated.brownout integrated.host",
  ],
  [
    "Bay → discharge",
    "ingress.water_kg ingress.inflow_m3_s ingress.contact integrated.pumping integrated.pumped_l integrated.pump_wh",
  ],
  [
    "Head → gateway",
    "integrated.depth_m integrated.carry.signal.0 integrated.carry.signal.1 integrated.carry.signal.2 integrated.valid integrated.rejected integrated.uploaded integrated.dropped integrated.link",
  ],
];

function Traffic({ f, limit }) {
  const e = f.integrated,
    truth = [f.actor, f.second_actor];
  const points = [...truth, ...e.tracks.map((t) => t?.position)].filter(
    Boolean,
  );
  const range = Math.max(
    10,
    Math.ceil(
      Math.max(
        0,
        ...points.map((p) => Math.hypot(p[0] - f.p[0], p[1] - f.p[1])),
      ) / 10,
    ) * 10,
  );
  const xy = (p) => [
    160 + (96 * (p[0] - f.p[0])) / range,
    110 - (96 * (p[1] - f.p[1])) / range,
  ];
  return (
    <div>
      <svg
        viewBox="0 0 320 220"
        aria-label="AIS relative positions"
        style={{ width: "100%", background: "#051a28", borderRadius: 10 }}
      >
        {[48, 96].map((r) => (
          <circle
            key={r}
            cx="160"
            cy="110"
            r={r}
            fill="none"
            stroke="#315263"
          />
        ))}
        <path d="M64 110H256M160 14V206" stroke="#315263" />
        <circle cx="160" cy="110" r="4" fill="#59e0ce" />
        <g fill="#adcbd9" fontSize="11">
          <text x="12" y="20">
            N ↑
          </text>
          <text x="12" y="207">
            {range} m
          </text>
        </g>
        {truth.map((p, i) => {
          if (!p) return null;
          const [x, y] = xy(p);
          return (
            <g key={i} fill="#ffbd74">
              <circle cx={x} cy={y} r="4" />
              <text x={x + 8} y={y - 7} fontSize="11">
                {i + 1}
              </text>
            </g>
          );
        })}
        {e.tracks.map((t, i) => {
          if (!t) return null;
          const [x, y] = xy(t.position);
          return (
            <circle
              key={i}
              cx={x}
              cy={y}
              r="7"
              stroke={e.age_ms[i] > limit ? "#ef6b68" : "white"}
              fill="none"
              strokeWidth="2"
            />
          );
        })}
      </svg>
      <small>
        Own boat in teal · actual vessels in amber · last reports outlined ·
        stale in red
      </small>
      <table>
        <thead>
          <tr>
            <th>Track</th>
            <th>Age s</th>
            <th>CPA m</th>
            <th>Time s</th>
          </tr>
        </thead>
        <tbody>
          {e.tracks.map((t, i) => (
            <tr key={i}>
              <td>{t?.id ?? "No report"}</td>
              <td>{t ? fmt(e.age_ms[i] / 1000, 1) : "—"}</td>
              <td>{fmt(e.cpa_m[i])}</td>
              <td>{fmt(e.tcpa_s[i], 1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        CPA is predicted closest approach. {e.reports} received · {e.missed}{" "}
        missed. Silence cannot establish a clear reach.
      </p>
    </div>
  );
}

export function Installation({ chart, r, wiring, scenes, plot, start, close }) {
  const f = r.f,
    e = f.integrated,
    p = r.job.integrated,
    w = f.worm;
  const trip = r.metrics?.worm?.tripSample;
  const meter = [
    "lab",
    "drive",
    "service",
    "radio",
    "pump",
    "dissipation",
    "rejected",
    "solar",
  ];
  const peak = Math.max(0.00001, ...meter.map((k) => e[k + "_wh"]));
  const trial = (name) =>
    start({ ...structuredClone(scenes[name]), seed: r.job.seed });
  return (
    <aside className="panel sheet installation">
      <header>
        <strong>
          {p.version} · {p.pump ? "Pump fitted" : "Standard"}
        </strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <p>
          {r.job.scenario.name} · seed {r.job.seed} · {fmt(f.ns / 1e9, 1)} s ·
          single leg · {e.inhibit || "no inhibit"}
        </p>
        {r.job.sea && (
          <p>
            CAD · {r.job.sea.spanM.toFixed(2)} m · {r.job.sea.sensor} ·{" "}
            {e.attempted} bursts · {e.rejected_wind} sensor rejects ·{" "}
            {fmt(e.acquisition_j, 3)} J.{" "}
            {f.wind_solution
              ? "Last estimate " +
                fmt(f.wind_solution.speed) +
                " m/s · age " +
                fmt(f.ns / 1e9 - f.wind_solution.ms / 1000, 1) +
                " s"
              : "No experimental solution"}
          </p>
        )}
        <div className="fitGrid">
          <section>
            <h3>Traffic &amp; watch</h3>
            <Traffic f={f} limit={p.staleMs} />
          </section>
          <section>
            <h3>Energy · Wh</h3>
            {meter.map((k) => (
              <div className="fitBar" key={k}>
                <span>{k}</span>
                <i
                  style={{
                    width: (100 * e[k + "_wh"]) / peak + "%",
                    background: k === "solar" ? "#efb866" : "#59e0ce",
                  }}
                />
                <span>{fmt(e[k + "_wh"], 4)}</span>
              </div>
            ))}
            <p>
              {fmt(e.pack_v)} V · {fmt(e.battery_w)} W net ·{" "}
              {fmt(e.return_margin_wh)} Wh margin
            </p>
            <h3>Wing drive</h3>
            <p>
              {w.tripped
                ? "Tripped"
                : w.currentLimited
                  ? "Current limited"
                  : w.sleeping
                    ? "Asleep"
                    : "Tracking"}{" "}
              · {fmt(w.iqA, 3)} A · {fmt(w.tempC, 1)} °C
            </p>
            <p>
              {fmt(w.opposingNm, 3)} N·m opposing · {fmt(w.breakawayNm, 3)} N·m
              static capacity · {fmt(w.noProgressMs, 0)} ms without progress
            </p>
            {trip && (
              <p style={{ color: "#ffbd74" }}>
                Recorded trip at {fmt(r.metrics.worm_health.tripMs / 1000, 3)} s
                · {fmt(trip.opposingNm, 3)} N·m opposing ·{" "}
                {fmt(trip.breakawayNm, 3)} N·m static capacity ·{" "}
                {fmt(trip.iqA, 3)} A · {fmt(trip.noProgressMs, 0)} ms without
                progress
              </p>
            )}
            <h3>Sampling &amp; ingress</h3>
            <p>
              {e.valid} valid · {e.rejected} rejected · {e.uploaded} uploaded ·{" "}
              {e.dropped} dropped
            </p>
            <p>
              {fmt(f.ingress.water_kg)} kg aboard · {fmt(e.pumped_l)} L
              discharged
            </p>
          </section>
        </div>
        <h3>Plot a data flow</h3>
        <div className="fitLinks">
          {(r.job.sea ? [...seaFlows, ...flows] : flows).map(([name, keys]) => (
            <button key={name} onClick={() => plot(keys.split(" "))}>
              {name}
            </button>
          ))}
        </div>
        <h3>Installation coverage · virtual only</h3>
        <small>
          Equipment links open plots. Scenario buttons restart this seed with
          preset conditions.
        </small>
        {Object.values(wiring.bindings).map((b) => (
          <details key={b.path}>
            <summary>{b.path}</summary>
            <p>
              {b.subject} → {b.source} · {b.symbol}
            </p>
            {Object.entries(b.signals).map(([k, u]) => (
              <button key={k} onClick={() => plot([k])}>
                {k} · {u}
              </button>
            ))}
          </details>
        ))}
        {wiring.geographic && (
          <section>
            <h3>Geographic navigation</h3>
            <StudyTip label="Planned checks">
              VC1 · geography.rs · offline chart and gauge relay. The checks
              below are planned. The trial is a virtual approximation.
            </StudyTip>
            <button onClick={chart}>Open reach planner</button>
            {f.geography && (
              <button
                onClick={() =>
                  plot([
                    "geography.stage_m",
                    "geography.ukc_m",
                    "geography.return_wh",
                    "geography.reason",
                  ])
                }
              >
                Chart → guidance
              </button>
            )}
            {wiring.geographic.map((q) => (
              <StudyTip key={q.code} label={q.code}>
                {q.text} {q.checks[0].code} · {q.checks[0].text}
              </StudyTip>
            ))}
          </section>
        )}
        {wiring.requirements.map((q) => (
          <details key={q.code}>
            <summary>
              {q.code} · {q.challenges.length} challenges
            </summary>
            <StudyTip label="Requirement">{q.text}</StudyTip>
            {q.challenges
              .filter((n) => scenes[n])
              .map((n) => (
                <button key={n} onClick={() => trial(n)}>
                  Run {n}
                </button>
              ))}
          </details>
        ))}
      </div>
    </aside>
  );
}
