import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { river, installedKit } from "./river.mjs";
import { at, coords } from "./landscape.mjs";
import { engine } from "./engine.mjs";
import { Helm, Ensemble } from "./Trials.jsx";
import { Reach } from "./Reach.jsx";
import { Signals } from "./Signals.jsx";
import { Installation } from "./Installation.jsx";
import { Coverage } from "./Coverage.jsx";
import { HeavePlot } from "./HeavePlot.jsx";
import { WormDrive } from "./WormDrive.jsx";
import { profile, mounted, outline, dimensions } from "./section.mjs";

const {
  batch,
  blogHome,
  coverage,
  presets,
  installedScenes,
  reaches,
  gorge,
  installedWiring,
  windHead,
  wasm,
  provenance,
  swell,
  pivot,
  baselineRig,
  stations,
  sections,
  wingStudy,
} = JSON.parse(document.getElementById("data").textContent);
const c = { ...batch.config, pivot };
const driveTrials = installedWiring?.driveTrials;
const gorgeTrial = installedWiring?.seaTrial;
const atlas = installedWiring?.atlas;
const samplingWindows = gorgeTrial
  ? [batch.jobs[0].survey.beat, installedWiring.shortSurvey.beat]
  : [];
function bindKit(job, choice) {
  const fit =
    installedWiring?.fits?.[choice] || installedWiring?.fits?.reference;
  if (!fit || !job.integrated) return job;
  const next = {
    ...job,
    integrated: { ...job.integrated, probe: [...fit.probe] },
  };
  if (fit.sea) next.sea = structuredClone(fit.sea);
  for (const axis of ["worm", "helm_drive"])
    if (next[axis].ratio === fit[axis].ratio)
      next[axis] = {
        ...next[axis],
        wingInertiaKgM2: fit[axis].wingInertiaKgM2,
      };
  return next;
}
function seaProfile(d, choice) {
  const next = { ...d };
  const storm = choice === "storm";
  const short = choice === "short" || storm;
  if (choice === "off") delete next.sea;
  else
    next.sea = {
      ...structuredClone(gorgeTrial),
      spanM: storm
        ? installedWiring.storm.spanM
        : short
          ? gorgeTrial.intermediateSpanM
          : gorgeTrial.installedSpanM,
      ...(storm ? { storm: structuredClone(installedWiring.storm.trial) } : {}),
    };
  if (next.survey?.beat)
    next.survey = structuredClone(
      short ? installedWiring.shortSurvey : batch.jobs[0].survey,
    );
  if (d.sea?.storm && next.ingress)
    next.ingress = { ...next.ingress, unpowered: false };
  return bindKit(next, choice);
}
const production = installedWiring?.production;
function kit(job) {
  if (!job.sea) return "off";
  if (job.sea.storm) return "storm";
  return job.sea.spanM === gorgeTrial.intermediateSpanM ? "short" : "standard";
}
// The saved cases are reference jobs. Rebind a complete installation when
// moving between a chart, a local scenario and another departure point.
function selectScene(name, prior) {
  let next = seaProfile(structuredClone(installedScenes[name]), kit(prior));
  next.seed = prior.seed;
  if (prior.sea) next.sea = structuredClone(prior.sea);
  if (next.sea?.storm && next.sea.start === "Inverted" && next.ingress) {
    next.ingress.unpowered = true;
    next.scenario.launch_speed = 0;
  }
  const arm = trialName(prior);
  if (arm && arm !== "pv2") next = trialJob(next, arm);
  if (prior.survey?.beat && next.survey?.beat)
    next.survey = structuredClone(prior.survey);
  return next;
}

function drawing(job) {
  const storm = !!job.sea?.storm;
  if (!storm && (!job.sea || job.sea.spanM !== gorgeTrial?.intermediateSpanM))
    return null;
  if (!production)
    return storm ? installedWiring.storm.rig : installedWiring.span960;
  return installedKit(production, storm);
}

function selectiveSurvey(job) {
  return structuredClone(
    job.sea && (job.sea.storm || job.sea.spanM === gorgeTrial.intermediateSpanM)
      ? installedWiring.shortSurvey
      : batch.jobs[0].survey,
  );
}
const views = [
  "Chase",
  "Beam",
  "Aerial",
  "Bow",
  ...(windHead ? ["W1G"] : []),
  ...(atlas ? ["Reach"] : []),
];
function trialBeat(job, key) {
  return key === "pv2" && job.sea?.installed
    ? installedWiring.shortSurvey.beat
    : driveTrials[key].beat;
}
function trialName(job) {
  return Object.keys(driveTrials ?? {}).find((k) => {
    const v = driveTrials[k];
    return (
      v.worm.ratio === job.worm.ratio &&
      (!v.helm || v.helm.ratio === job.helm_drive.ratio) &&
      v.worm.leadRad === job.worm.leadRad &&
      v.worm.pregearEfficiency === job.worm.pregearEfficiency &&
      v.worm.planetary?.brakeNm === job.worm.planetary?.brakeNm &&
      v.worm.planetary?.shortFraction === job.worm.planetary?.shortFraction &&
      v.worm.wakeBandRad === job.worm.wakeBandRad &&
      v.worm.planetary?.correctionTauS === job.worm.planetary?.correctionTauS &&
      v.motor === job.integrated.motor &&
      JSON.stringify(trialBeat(job, k) ?? null) ===
        JSON.stringify(job.survey?.beat ?? null)
    );
  });
}
function trialJob(job, k) {
  const v = driveTrials[k];
  const survey = { ...batch.jobs[0].survey };
  if (v.beat) survey.beat = structuredClone(trialBeat(job, k));
  else delete survey.beat;
  const result = {
    ...job,
    survey,
    low_power_control: "adaptive",
    worm: structuredClone(v.worm),
    helm_drive: structuredClone(v.helm ?? job.helm_drive),
    integrated: {
      ...job.integrated,
      motor: v.motor,
      wingRatio: v.worm.ratio,
      helmRatio: (v.helm ?? job.helm_drive).ratio,
    },
  };
  for (const axis of ["worm", "helm_drive"])
    if (job.sea?.installed && k === "pv2") {
      const fit = installedWiring.fits[job.sea.storm ? "storm" : "short"];
      result[axis].wingInertiaKgM2 = fit[axis].wingInertiaKgM2;
    }
  return result;
}
const trialRig = batch.jobs[0].rig;
const isTrial = (rig) =>
  rig &&
  baselineRig &&
  Object.keys(baselineRig).some((key) => rig[key] !== baselineRig[key]);
const layouts = {
  reference: baselineRig,
  ...(isTrial(trialRig) ? { trial: trialRig } : {}),
  ...stations,
};
const rigKey = (rig) =>
  Object.keys(layouts).find((k) =>
    Object.keys(rig).every((n) => layouts[k][n] === rig[n]),
  );
const mastLabel = (rig) =>
  rig.mast === 0
    ? "Midships"
    : Math.abs(100 * rig.mast).toFixed(1) +
      " cm " +
      (rig.mast < 0 ? "aft" : "forward");
const names = {
  straight: "Straight reach",
  rough: "Rough water",
  step: "Course correction",
  beat: "Upwind tacks",
  opposed: "Opposing current",
  jibe: "Downwind jibe",
  crossing: "Crossing vessel",
  blind: "Blind crossing",
  stuck: "Jammed wing",
  dropout: "GNSS loss",
  combined: "Combined faults",
  rest: "Start from rest",
  reserve: "Low reserve",
  traffic_loss: "Scan loss",
};
const label = (n) => (Object.hasOwn(names, n) ? names[n] : n);
const deg = (x) => (x * 180) / Math.PI;
const angle = (x) => Math.round(deg(x)) + "°";
const speed = (v) => Math.hypot(v[0], v[1]);
const time = (ms) =>
  Math.floor(ms / 60000)
    .toString()
    .padStart(2, "0") +
  ":" +
  ((ms % 60000) / 1000).toFixed(1).padStart(4, "0");
function save(name, data) {
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data)], { type: "application/json" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
function Plot({ f, history, s, reach, route }) {
  const [tx, ty] = reach?.region?.target ?? [s.end, 0];
  const sc = Math.min(
    150 / (Math.abs(tx) + 8),
    48 / Math.max(18, Math.abs(f.p[1] - ty / 2) + 4, Math.abs(ty / 2) + 4),
  );
  const pt = ([x, y]) => [89 + sc * (x - tx / 2), 54 - (y - ty / 2) * sc];
  const [x, y] = pt(f.p),
    [ax, ay] = pt([0, 0]),
    [bx, by] = pt([tx, ty]);
  const path = history
    .filter((v, i) => v.ns <= f.ns && i % 4 === 0)
    .map((v) => pt(v.p).join(","))
    .join(" ");
  return (
    <svg
      viewBox="0 0 178 106"
      aria-label="Overhead route, east right, north up"
    >
      <defs>
        <pattern
          id="grid"
          width={sc * 10}
          height={sc * 10}
          patternUnits="userSpaceOnUse"
          x={ax}
          y={ay}
        >
          <path
            d={"M0 0H" + sc * 10 + "M0 0V" + sc * 10}
            stroke="#c0e9e8"
            strokeOpacity=".3"
            fill="none"
          />
        </pattern>
      </defs>
      <rect width="178" height="106" fill="url(#grid)" />
      {reach
        ? reach.truth.map(([x, y, u, v, , k], i) =>
            k === 2 || k === 3 ? (
              <rect
                key={i}
                x={pt([x, y])[0]}
                y={pt([x, v])[1]}
                width={(u - x) * sc}
                height={(v - y) * sc}
                fill={k === 2 ? "#b9a780" : "#94c963"}
              />
            ) : null,
          )
        : [-1, 1].map((k) => (
            <path
              key={k}
              d={"M0 " + pt([0, k * s.bank])[1] + "h178"}
              stroke="#cbb887"
              strokeWidth="5"
            />
          ))}
      <path
        d={
          route?.length
            ? "M" + route.map((p) => pt(p).join(",")).join("L")
            : "M" + ax + " " + ay + "L" + bx + " " + by
        }
        stroke="#def4fb"
        strokeDasharray="3 4"
        opacity=".7"
      />
      <circle cx={ax} cy={ay} r="2" fill="white" />
      <circle
        cx={bx}
        cy={by}
        r="5"
        fill="none"
        stroke="#ffcc64"
        strokeWidth="2"
      />
      <polyline points={path} stroke="#59ead4" strokeWidth="2" fill="none" />
      {f.actor && (
        <circle cx={pt(f.actor)[0]} cy={pt(f.actor)[1]} r="4" fill="#ff8356" />
      )}
      {f.second_actor && (
        <circle
          cx={pt(f.second_actor)[0]}
          cy={pt(f.second_actor)[1]}
          r="4"
          fill="#ff8356"
        />
      )}
      {f.contacts?.tracks.filter(Boolean).map((t) => (
        <circle
          key={t.id}
          cx={pt([t.x, t.y])[0]}
          cy={pt([t.x, t.y])[1]}
          r={Math.max(3, 2 * (t.sigma_m ?? 0) * sc)}
          fill="none"
          stroke="#fceaa4"
          strokeDasharray={t.hits === 1 ? "2 2" : undefined}
        />
      ))}
      <path
        d="M8 0L-6 -5L-4 0L-6 5Z"
        fill="white"
        stroke="#112731"
        transform={"translate(" + x + " " + y + ") rotate(" + -deg(f.yaw) + ")"}
      />
      <text x="7" y="15" fill="#c7dedc" fontSize="10">
        N ↑
      </text>
    </svg>
  );
}
function Setup({ job, close, start }) {
  const [d, set] = useState(() => structuredClone(job)),
    [error, warn] = useState("");
  const s = d.scenario,
    j = s.jonswap;
  function update(obj, key, value) {
    obj[key] = value;
    if (obj === s && key === "end" && d.reach?.region)
      d.reach.region.target = [value, 0];
    set({ ...d });
  }
  function num(name, obj, key, min, max, step, unit = "", factor = 1) {
    const v = obj[key] * factor;
    return (
      <label>
        {name}
        <span>
          <input
            type="number"
            aria-label={name}
            value={Number(v.toFixed(5))}
            min={min}
            max={max}
            step={
              [
                "seconds",
                "directions",
                "latency",
                "bins",
                "reportMs",
                "staleMs",
                "radioDelayMs",
              ].includes(key)
                ? step
                : "any"
            }
            onChange={(e) => update(obj, key, Number(e.target.value) / factor)}
          />
          {unit}
        </span>
        <input
          type="range"
          aria-label={name + " slider"}
          value={v}
          min={min}
          max={max}
          step={step}
          onChange={(e) => update(obj, key, Number(e.target.value) / factor)}
        />
      </label>
    );
  }
  return (
    <aside className="panel sheet">
      <header>
        <strong>Trial setup</strong>
        <button onClick={close}>Close</button>
      </header>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          try {
            const { changes, ...next } = d;
            if (next.reach) next.reach.policy.flow = s.current.slice(0, 2);
            if (next.ingress && (next.sea?.storm || job.sea?.storm)) {
              next.ingress.unpowered = !!(
                next.sea?.storm && next.sea.start === "Inverted"
              );
              if (next.ingress.unpowered) next.scenario.launch_speed = 0;
            }
            start(next);
          } catch (e) {
            warn(e.message);
          }
        }}
      >
        <div className="scroll">
          <h3>
            {d.reach?.region
              ? "Objective · regional chart"
              : "Objective · eastbound line"}
          </h3>
          {d.reach?.region && (
            <p>
              Target {d.reach.region.target.map((n) => n.toFixed(1)).join(", ")}{" "}
              m east, north. Editing Goal east sets a new eastbound leg. Pick
              other headings in Reach map.
            </p>
          )}
          {num("Goal east", s, "end", 5, 500, 1, "m")}
          {num("Time limit", s, "seconds", 1, 3600, 1, "s")}
          {coverage && (
            <>
              <label>
                Water ingress
                <select
                  aria-label="Water ingress"
                  value={d.ingress ? "enabled" : "off"}
                  onChange={(e) =>
                    set({
                      ...d,
                      ingress:
                        e.target.value === "off"
                          ? undefined
                          : structuredClone(coverage.cases.Leak),
                    })
                  }
                >
                  <option value="off">Off</option>
                  <option value="enabled">Enabled</option>
                </select>
              </label>
              {d.ingress && (
                <details open>
                  <summary>Flooding and detector</summary>
                  {num("Opening", d.ingress, "opening_mm2", 0, 5000, 1, "mm²")}
                  {num(
                    "Steering breach",
                    d.ingress,
                    "transfer_mm2",
                    0,
                    5000,
                    1,
                    "mm²",
                  )}
                  {num(
                    "Leak start",
                    d.ingress,
                    "onset_ms",
                    0,
                    s.seconds * 1000 - 1,
                    100,
                    "ms",
                  )}
                  {num(
                    "Threshold",
                    d.ingress,
                    "threshold_m",
                    0.1,
                    100,
                    0.1,
                    "mm",
                    1000,
                  )}
                  {num(
                    "Release",
                    d.ingress,
                    "release_m",
                    0,
                    100,
                    0.1,
                    "mm",
                    1000,
                  )}
                  {num(
                    "Confirmation",
                    d.ingress,
                    "confirmation_ms",
                    0,
                    10000,
                    100,
                    "ms",
                  )}
                  <label>
                    Detector
                    <select
                      value={d.ingress.detector}
                      onChange={(e) =>
                        update(d.ingress, "detector", e.target.value)
                      }
                    >
                      {["Normal", "Disconnected", "StuckDry", "StuckWet"].map(
                        (k) => (
                          <option key={k}>{k}</option>
                        ),
                      )}
                    </select>
                  </label>
                  <label>
                    Reporting link lost
                    <input
                      type="checkbox"
                      checked={d.ingress.link_lost}
                      onChange={(e) =>
                        update(d.ingress, "link_lost", e.target.checked)
                      }
                    />
                  </label>
                  <label>
                    Remove power
                    <input
                      type="checkbox"
                      checked={d.ingress.unpowered}
                      onChange={(e) =>
                        set({
                          ...d,
                          ingress: {
                            ...d.ingress,
                            unpowered: e.target.checked,
                            cycle_ms: null,
                            restart_ms: null,
                          },
                        })
                      }
                    />
                  </label>
                  <p>
                    Initial water {(1000 * d.ingress.initial_m3).toFixed(2)} L ·{" "}
                    {d.ingress.cycle_ms
                      ? "power off at " +
                        d.ingress.cycle_ms +
                        " ms, restart at " +
                        d.ingress.restart_ms +
                        " ms"
                      : "no restart"}
                    . Switch off and enable again to reset.
                  </p>
                </details>
              )}
            </>
          )}
          {d.changes?.length > 0 && (
            <p>Launching a new trial clears recorded helm inputs.</p>
          )}
          {gorgeTrial && d.integrated && (
            <>
              <h3>Gorge validity study</h3>
              <label>
                Simulation model
                <select
                  aria-label="Simulation model"
                  value={kit(d)}
                  onChange={(e) => set(seaProfile(d, e.target.value))}
                >
                  <option value="off">Reference · original loads</option>
                  <option value="standard">Reference · 1.20 m wing</option>
                  <option value="short">CAD · 0.96 m wing</option>
                  {installedWiring.storm && (
                    <option value="storm">
                      Experimental storm fit · 0.72 m
                    </option>
                  )}
                </select>
              </label>
              {d.sea && (
                <details open>
                  <summary>Unreleased physics and sensor settings</summary>
                  {drawing(d)?.bodies && (
                    <p>
                      SC-01 · {drawing(d).bodies} native bodies ·{" "}
                      {drawing(d).massKg.toFixed(3)} kg raw solids.{" "}
                      {d.sea.installed && (
                        <strong>
                          {" "}
                          {d.sea.installed.massKg.toFixed(3)} kg with
                          provisions.
                        </strong>
                      )}{" "}
                      Dynamics include the CAD-based weight, center of gravity
                      and trim. The water-force and wind models remain
                      experimental.
                    </p>
                  )}
                  {d.sea.storm && (
                    <p>
                      Experimental storm fit · 0.72 m wing and removable
                      shoulder floats. Inverted launches have power off.
                      Engineering trial only, no mission release.
                    </p>
                  )}
                  <small>
                    Experimental wind correction needs individual path speeds.
                    Exposure persists within a run. A new trial starts clean. A
                    tilt trip disables steering.
                  </small>
                  {d.survey?.beat && (
                    <label>
                      Sampling window
                      <select
                        aria-label="Sampling window"
                        value={samplingWindows.findIndex(
                          (b) =>
                            b.holdMs === d.survey.beat.holdMs &&
                            b.cycleMs === d.survey.beat.cycleMs,
                        )}
                        onChange={(e) => {
                          const { holdMs, cycleMs } =
                            samplingWindows[e.target.value];
                          update(d.survey, "beat", {
                            ...d.survey.beat,
                            holdMs,
                            cycleMs,
                          });
                        }}
                      >
                        {samplingWindows.map((b, i) => (
                          <option key={b.holdMs} value={i}>
                            {b.holdMs / 1000} s hold / {b.cycleMs / 1000} s
                            cycle
                          </option>
                        ))}
                        <option disabled value="-1">
                          Custom
                        </option>
                      </select>
                    </label>
                  )}
                  {[
                    [
                      "start",
                      "Launch",
                      ["Established", "Feather", "Drift", "Inverted"],
                    ],
                    [
                      "sensor",
                      "Wind processing",
                      ["Legacy", "Raw", "Motion", "Corrected"],
                    ],
                  ].map(([k, title, options]) => (
                    <label key={k}>
                      {title}
                      <select
                        aria-label={title}
                        value={d.sea[k]}
                        onChange={(e) => update(d.sea, k, e.target.value)}
                      >
                        {options.map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                  ))}
                  {[
                    ["forcing", "Gusts, shear, steep crests and wakes"],
                    ["foul", "Spray, weeds and surface film"],
                    ["adaptive", "Adaptive wind cadence"],
                    ["depower", "Gust relief"],
                    ["fine", "Refined CAD integration"],
                  ].map(([k, title]) => (
                    <label key={k}>
                      <input
                        type="checkbox"
                        checked={d.sea[k]}
                        disabled={
                          ["adaptive", "depower"].includes(k) &&
                          d.sea.sensor === "Legacy"
                        }
                        onChange={(e) => update(d.sea, k, e.target.checked)}
                      />
                      {title}
                    </label>
                  ))}
                  {num(
                    "Wing sealed fraction",
                    d.sea,
                    "sealedFraction",
                    0,
                    1,
                    0.05,
                  )}
                  {num("Rain intensity", d.sea, "rain", 0, 1, 0.05)}
                  {num("Spray rate", d.sea, "sprayPerS", 0, 3, 0.05, "/s")}
                  {num("Wind turbulence", d.sea, "turbulence", 0, 0.35, 0.01)}
                  {num("Gust threshold", d.sea, "gustMps", 2, 25, 0.5, "m/s")}
                  {num("Wake amplitude", d.sea, "wakeM", 0, 0.15, 0.005, "m")}
                  {num("Shear", d.sea, "shearPerS", 0, 0.8, 0.01, "1/s")}
                  {num("Gust ramp", d.sea, "rampS", 0, 30, 1, "s")}
                  {num("Drain time", d.sea, "dryS", 0.1, 60, 0.1, "s")}
                  {num(
                    "Flow gain uncertainty",
                    d.sea,
                    "pathGainUncertainty",
                    0,
                    0.25,
                    0.01,
                  )}
                </details>
              )}
            </>
          )}
          {driveTrials && (
            <>
              <label>
                Wing experiment
                <select
                  aria-label="Wing experiment"
                  value={trialName(d) ?? ""}
                  onChange={(e) => set(trialJob(d, e.target.value))}
                >
                  <option value="" disabled>
                    Custom
                  </option>
                  {Object.entries(driveTrials).map(([key, v]) => (
                    <option value={key} key={key}>
                      {v.label}
                    </option>
                  ))}
                </select>
              </label>
              <small>
                {d.integrated.motor} · wing {+d.worm.ratio.toFixed(2)}∶1 · helm{" "}
                {+d.helm_drive.ratio.toFixed(2)}∶1 · {d.worm.stallMs} ms trip.
                Selecting a wing experiment restores its pilot. Alternative
                motors use fixed mass and provisional losses.
              </small>
            </>
          )}
          {d.h1_steering && (
            <label>
              Pilot
              <select
                aria-label="Pilot"
                value={
                  d.survey?.beat
                    ? "beat"
                    : d.survey
                      ? "selective"
                      : d.low_power_control || "economy"
                }
                onChange={(e) => {
                  const next = { ...d };
                  delete next.survey;
                  delete next.low_power_control;
                  const v = e.target.value;
                  if (v === "selective") {
                    next.survey = selectiveSurvey(next);
                    next.low_power_control = "adaptive";
                  } else if (v !== "economy") next.low_power_control = v;
                  set(next);
                }}
              >
                {d.survey?.beat && (
                  <option value="beat" disabled>
                    Upwind experiment
                  </option>
                )}
                {["economy", "damped", "adaptive", "selective"].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          )}
          {batch.jobs[0].sensor && (
            <label>
              Navigation
              <select
                aria-label="Navigation"
                disabled={Boolean(
                  d.h1_steering ||
                  d.estimation_trial ||
                  d.traffic ||
                  d.estimators ||
                  d.dynamic_power ||
                  d.low_power_control,
                )}
                value={d.navigation}
                onChange={(e) => {
                  const navigation = e.target.value;
                  const next = { ...d, navigation };
                  if (navigation === "mems")
                    next.sensor = structuredClone(batch.jobs[0].sensor);
                  else delete next.sensor;
                  set(next);
                }}
              >
                <option value="mems">V2 · MEMS EKF</option>
                <option value="legacy">V1 · legacy observations</option>
              </select>
            </label>
          )}
          <label>
            Scenario
            <select
              aria-label="Scenario"
              value={s.name}
              onChange={(e) => {
                if (installedScenes) {
                  set(selectScene(e.target.value, d));
                  return;
                }
                const next = {
                  ...d,
                  scenario: structuredClone(presets[e.target.value]),
                };
                // Additional traffic belongs to the recorded scene.
                delete next.traffic;
                set(next);
              }}
            >
              {Object.keys(presets).map((k) => (
                <option key={k} value={k}>
                  {label(k)}
                </option>
              ))}
            </select>
          </label>
          {baselineRig && (
            <label>
              Rig layout
              <select
                aria-label="Rig layout"
                disabled={Boolean(d.worm)}
                value={rigKey(d.rig)}
                onChange={(e) =>
                  update(d, "rig", structuredClone(layouts[e.target.value]))
                }
              >
                {isTrial(trialRig) && (
                  <option value="trial">Trial · {mastLabel(trialRig)}</option>
                )}
                <option value="reference">NR-01 reference</option>
                <optgroup label="Mast only · NR-01 appendages">
                  {Object.entries(stations).map(([k, r]) => (
                    <option key={k} value={k}>
                      {mastLabel(r)}
                    </option>
                  ))}
                </optgroup>
              </select>
            </label>
          )}
          {sections.length > 0 && (
            <label>
              Wing section
              <select
                aria-label="Wing section"
                disabled={Boolean(d.worm)}
                value={d.section?.scale ?? "proxy"}
                onChange={(e) => {
                  const section = sections.find(
                    (s) => String(s.scale) === e.target.value,
                  );
                  if (section) update(d, "section", structuredClone(section));
                  else {
                    delete d.section;
                    set({ ...d });
                  }
                }}
              >
                <option value="proxy">Symmetric proxy</option>
                {sections.map((s) => (
                  <option key={s.scale} value={s.scale}>
                    CAD ×{s.scale.toFixed(1)} ·{" "}
                    {(100 * dimensions(s.shape).camber).toFixed(1)}% camber
                  </option>
                ))}
              </select>
            </label>
          )}
          <label>
            Guidance
            <select
              aria-label="Guidance"
              disabled={Boolean(d.worm)}
              value={d.policy}
              onChange={(e) => {
                const policy = e.target.value;
                const next = { ...d, policy };
                if (d.estimators && !["economy", "predictive"].includes(policy))
                  next.estimators = { ...d.estimators, tracking: "baseline" };
                if (policy !== "economy") {
                  delete next.dynamic_power;
                  delete next.low_power_control;
                }
                set(next);
              }}
            >
              <option value="line">Line</option>
              <option value="ensemble">Ensemble</option>
              {d.section?.version === 2 &&
                d.section.installation.neutralRad > 0 && (
                  <>
                    <option value="upwind">Upwind · timed trim</option>
                    <option value="predictive">
                      Predictive passing + route return
                    </option>
                    <option value="economy">
                      Predictive + energy-aware trim
                    </option>
                  </>
                )}
            </select>
          </label>
          {d.sensor &&
            d.policy === "economy" &&
            batch.jobs[0].dynamic_power && (
              <>
                <label>
                  Electrical model
                  <select
                    aria-label="Electrical model"
                    disabled={Boolean(d.worm)}
                    value={d.dynamic_power ? "v2" : "v1"}
                    onChange={(e) => {
                      const next = { ...d };
                      if (e.target.value === "v2")
                        next.dynamic_power = structuredClone(
                          batch.jobs[0].dynamic_power,
                        );
                      else delete next.dynamic_power;
                      set(next);
                    }}
                  >
                    <option value="v2">V2 · state and drives</option>
                    <option value="v1">V1 · original allowances</option>
                  </select>
                </label>
                <label>
                  Control profile
                  <select
                    aria-label="Control profile"
                    value={d.low_power_control || "economy"}
                    onChange={(e) => {
                      const next = { ...d };
                      if (e.target.value === "economy")
                        delete next.low_power_control;
                      else next.low_power_control = e.target.value;
                      set(next);
                    }}
                  >
                    <option value="economy">Economy</option>
                    <option value="damped">Damped</option>
                    <option value="adaptive">Adaptive</option>
                  </select>
                </label>
              </>
            )}
          {d.estimators &&
            Object.entries({
              wave: ["baseline", "trial", "monitor"],
              tracking: ["baseline", "trial", "guarded"],
              current: ["baseline", "trial"],
            }).map(([k, options]) => (
              <label key={k}>
                {k[0].toUpperCase() + k.slice(1)} estimator
                <select
                  aria-label={k[0].toUpperCase() + k.slice(1) + " estimator"}
                  value={d.estimators[k]}
                  disabled={
                    k === "tracking" &&
                    !["predictive", "economy"].includes(d.policy)
                  }
                  onChange={(e) =>
                    update(d, "estimators", {
                      ...d.estimators,
                      [k]: e.target.value,
                    })
                  }
                >
                  {options.map((v) => (
                    <option key={v} value={v}>
                      {label(v)}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          {d.worm && (
            <p>
              W105 · brushless wing · {+d.worm.ratio.toFixed(2)}∶1 reduction
              {d.worm.v2 && (
                <>
                  <br />
                  V2 · monitored drive ·{" "}
                  {(d.worm.v2.switchHz / 1000).toFixed(0)} kHz PWM
                </>
              )}
              {d.worm_health?.dropFromMs != null && (
                <>
                  <br />
                  Health report gap {d.worm_health.dropFromMs}–
                  {d.worm_health.dropToMs} ms
                </>
              )}
              <br />
              Loaded rate {d.worm.loadedRateRadS} rad/s · {d.worm.ratingNm} N m
              <br />
              {d.h1_steering
                ? "H1 · paired drives · single-leg experiment without mission release."
                : "Rig, guidance and power model fixed for this drive trial."}
            </p>
          )}
          {d.section?.version === 2 &&
            !d.worm &&
            num(
              "Loaded wing rate",
              d.section.installation,
              "rate",
              0.1,
              c.sailRate,
              0.05,
              "rad/s",
            )}
          {d.power && (
            <>
              <h3>Power · experimental deck array</h3>
              <label>
                Solar generation
                <select
                  value={d.power.solar ? "on" : "off"}
                  aria-label="Solar generation"
                  onChange={(e) =>
                    update(d.power, "solar", e.target.value === "on")
                  }
                >
                  <option value="off">None · NR-01</option>
                  <option value="on">
                    Two strips · {d.power.panelArea} m²
                  </option>
                </select>
              </label>
              {d.power.solar && (
                <>
                  {num("Sun azimuth", d.power, "sunAzimuth", 0, 360, 1, "°")}
                  {num(
                    "Sun elevation",
                    d.power,
                    "sunElevation",
                    -90,
                    90,
                    1,
                    "°",
                  )}
                  {num(
                    "Direct beam",
                    d.power,
                    "irradiance",
                    0,
                    1500,
                    25,
                    "W/m²",
                  )}
                </>
              )}
            </>
          )}
          <label>
            Random seed
            <input
              aria-label="Random seed"
              type="number"
              min="0"
              max="9007199254740991"
              step="1"
              value={d.seed}
              onChange={(e) => update(d, "seed", Number(e.target.value))}
            />
          </label>
          <h3>Weather presets</h3>
          {gorge && (
            <>
              <div className="tabs">
                {Object.entries(gorge.weather).map(
                  ([name, { utc, previous, ...fields }]) => (
                    <button
                      type="button"
                      key={name}
                      title={utc + " UTC · KDLS"}
                      onClick={() =>
                        set({
                          ...d,
                          scenario: {
                            ...s,
                            ...structuredClone(
                              at(atlas, d.reach)?.weather?.[name] ?? fields,
                            ),
                            end:
                              d.reach?.region && !name.startsWith("Hatchery")
                                ? s.end
                                : 50,
                          },
                          reach: structuredClone(
                            d.reach?.region && !name.startsWith("Hatchery")
                              ? d.reach
                              : reaches[
                                  name.startsWith("Hatchery")
                                    ? "Hatchery ENC"
                                    : "Gorge ENC"
                                ],
                          ),
                        })
                      }
                    >
                      {name}
                    </button>
                  ),
                )}
              </div>
              <p>
                Gorge presets use the selected site. Hatchery selects the
                separate 50 m chart trial. KDLS hourly winds drive estimated
                chop and longer waves over{" "}
                {((at(atlas, d.reach)?.fetch ?? gorge.fetch)[1] / 1000).toFixed(
                  2,
                )}{" "}
                km of open water. Hatchery sets uses{" "}
                {(gorge.hatcheryFetch[1] / 1000).toFixed(2)} km and opposing
                flow. Uniform depth {j.depth ?? "∞"} m. No local wave
                measurements.
              </p>
              <h3>Hatchery · stress tests only</h3>
              <div className="tabs">
                {Object.entries(gorge.stress).map(([name, fields]) => (
                  <button
                    type="button"
                    key={name}
                    onClick={() =>
                      set({
                        ...d,
                        bins: 16,
                        scenario: { ...s, ...structuredClone(fields), end: 50 },
                        reach: structuredClone(reaches["Hatchery ENC"]),
                      })
                    }
                  >
                    {name}
                  </button>
                ))}
              </div>
              <p>
                Foil simulator reference · 16 components · 0.95 to 1.65 m.
                Outside the normal trial range. No mission release. The boat
                model may stop early.
              </p>
            </>
          )}
          {!j.stress_spread_deg && (
            <div className="tabs">
              {["Calm", "Chop", "Swell", "Cross sea"].map((name, i) => (
                <button
                  key={name}
                  type="button"
                  onClick={() => {
                    const { period, direction, wind, current, gust } =
                      presets[s.name];
                    set({
                      ...d,
                      scenario: {
                        ...s,
                        period,
                        direction,
                        wind: [...wind],
                        current: [...current],
                        gust,
                        hs: [0, 0.16, 0, 0.14][i],
                        jonswap: {
                          ...j,
                          swell:
                            i >= 2
                              ? {
                                  ...swell,
                                  direction:
                                    i === 3
                                      ? direction - Math.PI / 2
                                      : swell.direction,
                                }
                              : null,
                        },
                      },
                    });
                  }}
                >
                  {name}
                </button>
              ))}
            </div>
          )}
          <p>Presets restore scenario wind and current. Calm removes waves.</p>
          <h3>JONSWAP · wind sea</h3>
          {num(
            "Significant height",
            s,
            "hs",
            0,
            j.stress_spread_deg ? 1.65 : 0.6,
            0.01,
            "m",
          )}
          {num("Peak period", s, "period", 1, 15, 0.1, "s")}
          {num("Peak factor γ", j, "gamma", 1, 7, 0.1)}
          {num(
            "Direction to",
            s,
            "direction",
            -360,
            360,
            1,
            "°",
            180 / Math.PI,
          )}
          {j.depth && num("Water depth", j, "depth", 0.5, 1000, 0.1, "m")}
          {j.stress_spread_deg
            ? num(
                "Peak directional spread",
                j,
                "stress_spread_deg",
                1,
                40,
                1,
                "°",
              )
            : num("Spreading exponent", j, "exponent", 0, 32, 1)}
          {num("Frequency bins", d, "bins", 8, 128, 1)}
          {!j.stress_spread_deg && num("Directions", j, "directions", 1, 16, 1)}
          {num("Low frequency ratio", j, "lower", 0.3, 0.9, 0.01)}
          {num("High frequency ratio", j, "upper", 1.2, 4, 0.01)}
          {!j.stress_spread_deg && (
            <label>
              Independent swell
              <input
                type="checkbox"
                checked={!!j.swell}
                onChange={(e) =>
                  update(j, "swell", e.target.checked ? { ...swell } : null)
                }
              />
            </label>
          )}
          {j.swell && (
            <>
              {num("Swell height", j.swell, "hs", 0, 0.6, 0.01, "m")}
              {num("Swell period", j.swell, "period", 1, 15, 0.1, "s")}
              {num(
                "Swell direction",
                j.swell,
                "direction",
                -360,
                360,
                1,
                "°",
                180 / Math.PI,
              )}
              {num("Swell γ", j.swell, "gamma", 1, 7, 0.1)}
              {num("Swell spreading", j.swell, "exponent", 0, 32, 1)}
            </>
          )}
          <h3>Flow · east / north</h3>
          {num(
            "Wind east",
            s.wind,
            0,
            j.stress_spread_deg ? -17 : -16,
            j.stress_spread_deg ? 17 : 16,
            0.1,
            "m/s",
          )}
          {num("Wind north", s.wind, 1, -16, 16, 0.1, "m/s")}
          {num("Gust fraction", s, "gust", 0, 1, 0.01)}
          {num("Current east", s.current, 0, -2, 2, 0.01, "m/s")}
          {num("Current north", s.current, 1, -2, 2, 0.01, "m/s")}
          <p>
            Vector limits · wind {j.stress_spread_deg ? 17 : 16} m/s · current 2
            m/s
          </p>
          <details>
            <summary>Launch, banks and sensing</summary>
            {num("Launch yaw", s, "heading", -180, 180, 1, "°", 180 / Math.PI)}
            {num("Launch speed", s, "launch_speed", 0, 2, 0.01, "m/s")}
            {num("Launch trim", s, "launch_trim", -1.57, 1.57, 0.01, "rad")}
            {num("Bank distance", s, "bank", 5, 1000, 1, "m")}
            {num("Permit width per side", s, "permit", 0.1, 999, 0.1, "m")}
            {num("Boundary margin", s, "margin", 0.01, 998, 0.1, "m")}
            {d.integrated ? (
              <>
                <h3>W1G · fixed wing tip</h3>
                <p>
                  29 mm gap · trial airflow effects. Set all four to zero for
                  uniform flow at the same height.
                </p>
                {num(
                  "Wind shear exponent",
                  d.integrated,
                  "windShear",
                  0,
                  1,
                  0.01,
                )}
                {num(
                  "Wall layer",
                  d.integrated,
                  "windLayerM",
                  0,
                  14,
                  0.1,
                  "mm",
                  1000,
                )}
                {num(
                  "Wing tip loss factor",
                  d.integrated,
                  "windTipGain",
                  0,
                  1,
                  0.01,
                )}
                {num(
                  "Post wake factor",
                  d.integrated,
                  "windWakeGain",
                  0,
                  1,
                  0.01,
                )}
                <h3>N1 reports and deck solar</h3>
                {num("Report loss", d.integrated, "loss", 0, 1, 0.01)}
                {num(
                  "Report interval",
                  d.integrated,
                  "reportMs",
                  500,
                  d.integrated.staleMs - 500,
                  500,
                  "ms",
                )}
                {num(
                  "Track expiry",
                  d.integrated,
                  "staleMs",
                  d.integrated.reportMs + 500,
                  60000,
                  500,
                  "ms",
                )}
                {num(
                  "Position error",
                  d.integrated,
                  "fixErrorM",
                  0,
                  10,
                  0.1,
                  "m",
                )}
                {num(
                  "Sun elevation",
                  d.integrated,
                  "sunElevationRad",
                  -90,
                  90,
                  1,
                  "°",
                  180 / Math.PI,
                )}
                {num("Radio range", d.integrated, "rangeM", 1, 5000, 1, "m")}
                {num(
                  "Transport delay",
                  d.integrated,
                  "radioDelayMs",
                  0,
                  d.integrated.reportMs - 1,
                  10,
                  "ms",
                )}
                {installedWiring?.array && (
                  <p>
                    PV2 · {installedWiring.array.cellsInSeries}S
                    {installedWiring.array.parallelStrings}P ·{" "}
                    {installedWiring.array.peakW.toFixed(1)} W peak · one
                    tracker. Set irradiance to zero for the same loaded boat in
                    darkness.
                  </p>
                )}
                {num(
                  "Irradiance",
                  d.integrated,
                  "irradiance",
                  0,
                  1400,
                  10,
                  "W/m²",
                )}
                {num(
                  "Sun elevation",
                  d.integrated,
                  "sunElevationRad",
                  0,
                  1.57,
                  0.01,
                  "rad",
                )}
                {num(
                  "Sun bearing",
                  d.integrated,
                  "sunBearingRad",
                  0,
                  6.28,
                  0.01,
                  "rad",
                )}
                {num("Shadow strength", d.integrated, "shadow", 0, 1, 0.01)}
                <p>
                  Unreleased encounter trial. A quiet receiver cannot establish
                  a clear reach. Scenario changes reset the installation and
                  faults.
                </p>
              </>
            ) : (
              <>
                {num("Visibility", s, "visibility", 0, 1, 0.01)}
                {num("Detection range", s, "range", 0.1, 1000, 1, "m")}
                {num("False alarm", s, "false_alarm", 0, 1, 0.001)}
                {num("Latency", s, "latency", 0, 5000, 10, "ms")}
              </>
            )}
            {num("Noise", s, "noise", 0, 5, 0.01)}
            <label>
              Fault
              <select
                value={s.fault}
                onChange={(e) => update(s, "fault", e.target.value)}
              >
                {[
                  "None",
                  "Stuck",
                  "Dropout",
                  "Combined",
                  "Reserve",
                  "ScanLoss",
                ].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
            {num("Fault onset", s, "onset", 0, 3600, 0.1, "s")}
            <label>
              Traffic
              <input
                type="checkbox"
                checked={!!s.actor}
                disabled={!!d.traffic?.second}
                onChange={(e) =>
                  update(
                    s,
                    "actor",
                    e.target.checked
                      ? {
                          start: [25, -15, 0],
                          velocity: [0, 1, 0],
                          radius: 1,
                          class: "Boat",
                        }
                      : null,
                  )
                }
              />
            </label>
            {s.actor && (
              <>
                <label>
                  Class
                  <select
                    value={s.actor.class}
                    onChange={(e) => update(s.actor, "class", e.target.value)}
                  >
                    {["Boat", "Kayak", "Debris"].map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
                {num("Radius", s.actor, "radius", 0.01, 29.99, 0.1, "m")}
                {["East", "North"].map((n, i) => (
                  <React.Fragment key={n}>
                    {num(n + " start", s.actor.start, i, -1000, 1000, 1, "m")}
                    {num(
                      n + " velocity",
                      s.actor.velocity,
                      i,
                      -19.99,
                      19.99,
                      0.1,
                      "m/s",
                    )}
                  </React.Fragment>
                ))}
              </>
            )}
          </details>
          <p>
            Directions run from east toward north. Uniform depth or deep water,
            uniform current and trial chart or synthetic banks. Changing the
            scenario restores its weather.
          </p>
        </div>
        {error && <p role="alert">{error}</p>}
        <button className="primary">Launch trial</button>
      </form>
    </aside>
  );
}
// Bin the actual discrete realization. No second JONSWAP implementation in JS.
function Spectrum({ world }) {
  if (!world.waves.length) return <p>Calm water · zero wave energy</p>;
  const hi = Math.max(...world.systems.map((s) => s.max_hz));
  const bars = world.systems.map((s) => {
    const density = Array(40).fill(0);
    for (const { a, sigma } of world.waves.slice(s.start, s.start + s.count)) {
      const i = Math.floor((40 * sigma) / (2 * Math.PI * hi));
      density[i] += (0.5 * a * a * 40) / hi;
    }
    return density;
  });
  const peak = Math.max(...bars.flat());
  return (
    <>
      <h3>JONSWAP · spectral density</h3>
      <svg viewBox="0 0 300 108" aria-label="Wave variance per hertz">
        {bars.map((row, k) => (
          <g key={k} fill={k ? "#ffbd5f" : "#80d5ff"} opacity=".86">
            {row.map((v, i) => (
              <rect
                key={i}
                x={i * 7.5}
                y={84 - (79 * v) / peak}
                width="6.8"
                height={(79 * v) / peak}
              >
                <title>
                  {((hi * (i + 0.5)) / 40).toFixed(3)} Hz · {v.toPrecision(3)}{" "}
                  m²/Hz
                </title>
              </rect>
            ))}
          </g>
        ))}
        <path d="M0 85H300" stroke="#69848f" />
        <g fill="#c0d5dc" fontSize="12">
          <text y="103">0 Hz</text>
          <text x="299" y="103" textAnchor="end">
            {hi.toFixed(2)} Hz
          </text>
        </g>
      </svg>
      <p>
        <span style={{ color: "#80d5ff" }}>Wind sea</span> /{" "}
        <span style={{ color: "#ffbd5f" }}>Swell</span> · peak bin{" "}
        {peak.toPrecision(3)} m²/Hz
      </p>
    </>
  );
}
function WingSection({ section, flow }) {
  const points = profile(section),
    { camber, thickness } = dimensions(points);
  const chord = Math.sqrt(c.sail / c.aspect);
  const poly = outline(points)
    .map(([u, y]) => [12 + 276 * u, 29 - 276 * y].join(","))
    .join(" ");
  return (
    <>
      <h3>
        Wing section ·{" "}
        {section ? "CAD ×" + section.scale.toFixed(1) : "Symmetric proxy"}
      </h3>
      <svg viewBox="0 0 300 102" aria-label="Wing section at true proportions">
        <polygon
          points={poly}
          stroke="#79dfed"
          fill="#2c6579"
          strokeWidth="1.7"
        />
        <path d="M12 29H288" stroke="#d5e9ed" strokeDasharray="3 4" />
        <polyline
          points={points
            .map(([u, a, b]) => [12 + 276 * u, 29 - 138 * (a + b)].join(","))
            .join(" ")}
          fill="none"
          stroke="#91f1be"
          strokeDasharray="5 3"
        />
        <circle
          cx={12 + c.pivot * 276}
          cy={29 - 276 * (section?.installation?.shaftY ?? 0)}
          r="4"
          fill="#ffb94e"
        />
      </svg>
      {section?.installation && (
        <p>
          {wingStudy === false
            ? "Sealed recovery screen failed"
            : wingStudy === true
              ? "Static sealed screen only"
              : "Experimental wing"}
          <br />
          {section.version === 2 ? (
            <>
              Crescent · R{" "}
              {(1000 * chord * section.installation.edgeRadius).toFixed(1)} mm ·{" "}
              {section.installation.neutralRad
                ? "Edge exchange"
                : "Legacy trim"}
            </>
          ) : (
            <>
              VSPAERO · thick panel · shift{" "}
              {section.installation.shift.toFixed(1)}
            </>
          )}
          <br />
          {Math.round(1000 * section.installation.glass)} g/m² glass ·{" "}
          {section.installation.rating} N m ·{" "}
          {section.installation.mass.toFixed(2)} kg boat
        </p>
      )}
      <p>
        {(chord * 1000).toFixed(0)} mm chord · {(100 * thickness).toFixed(1)}%
        thick · {(100 * camber).toFixed(1)}% camber
        <br />
        {flow ? (
          <>
            {flow.reverse ? "Edge 1" : "Edge 0"} first ·{" "}
            {flow.incidence_deg.toFixed(1)}° · Re{" "}
            {Math.round(flow.reynolds).toLocaleString()}
            <br />
            {section.stress ? "Adverse" : "Sizing"} ·{" "}
            {flow.supported
              ? "Inside polar limits"
              : flow.weight > 0
                ? "Outside limits · blended"
                : "Outside limits · proxy"}
          </>
        ) : (
          "Approximate forces · no section polar"
        )}
      </p>
    </>
  );
}
function RigPlan({ f }) {
  const k = 266 / c.length,
    x = 150 + c.mast * k,
    chord = k * Math.sqrt(c.sail / c.aspect);
  const station = (v) =>
    v === 0
      ? "0 cm"
      : Math.abs(v * 100).toFixed(1) + " cm " + (v < 0 ? "aft" : "forward");
  return (
    <>
      <h3>Rig geometry · bow right</h3>
      <svg
        viewBox="0 0 300 126"
        aria-label="Plan view with midships, wing pivot and centre of gravity"
      >
        <path
          d="M17 35Q172 0 283 63Q172 126 17 91Z"
          fill="#173c50"
          stroke="#95aebe"
        />
        <path d="M17 63H283M150 9V117" stroke="#dbeaf1" strokeDasharray="4 4" />
        {[c.keelX, -c.arm].map((v) => (
          <path
            key={v}
            d={"M" + (150 + v * k) + " 45v36"}
            stroke="#66e5bf"
            strokeWidth="3"
          />
        ))}
        <g transform={"translate(" + x + " 63) rotate(" + -deg(f.sail) + ")"}>
          <polygon
            points={outline(mounted(c.section))
              .map(([u, y]) => [(u - c.pivot) * chord, -y * chord].join(","))
              .join(" ")}
            fill="#77deef"
          />
          <circle r="5" fill="#ffb94e" stroke="#06192a" />
        </g>
        <circle
          cx={150 + c.cg[0] * k}
          cy={63 - c.cg[1] * k}
          r="4"
          fill="white"
        />
        <text x="156" y="12" fill="white" fontSize="11">
          Midships
        </text>
      </svg>
      <p>
        <span style={{ color: "#ffbd5f" }}>Mast</span> {station(c.mast)} of
        midships · {(100 * c.pivot).toFixed(1)}% chord
        <br />
        <span style={{ color: "white" }}>Mass centre</span> {station(c.cg[0])}{" "}
        of midships
        <br />
        <span style={{ color: "#66e5bf" }}>Keel</span> {station(c.keelX)} ·{" "}
        <span style={{ color: "#66e5bf" }}>Rudder</span> {station(-c.arm)}
      </p>
    </>
  );
}
function EnergyBudget({ meter, job }) {
  const { watts, wh, peak, elapsed_s: t, activity, wing, rudder } = meter;
  const average = (k) => (t ? (3600 * wh[k]) / t : 0);
  const axes = [
    ["Wing", wing],
    ["Rudder", rudder],
  ];
  return (
    <>
      <h3>State and drives · V2</h3>
      <p>
        {job.low_power_control || "economy"} ·{" "}
        {job.dynamic_power.electronics.clockMHz} MHz
        <br />
        {t
          ? "Elapsed mean " +
            average("scoped").toFixed(3) +
            " W · peak " +
            peak.scoped.toFixed(2) +
            " W"
          : "Awaiting first interval"}
        <br />
        Collision sensing stays in the full bus below.
      </p>
      <table>
        <thead>
          <tr>
            <th>Equipment</th>
            <th>Now W</th>
            <th>Mean W</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries({
            wing: "Wing",
            rudder: "Rudder",
            mcu: "Controller",
            imu: "IMU",
            mag: "Magnetic field",
            gnss: "GNSS + board",
            wind: "Wind + interface",
            idle: "Converter idle",
            scoped: "Subtotal",
          }).map(([k, name]) => (
            <tr key={k}>
              <th>{name}</th>
              <td>{watts[k].toFixed(4)}</td>
              <td>{average(k).toFixed(4)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        {axes.map(([name, axis]) => {
          const x = axis.point;
          const state = !x.enabled
            ? "disabled"
            : x.stalled
              ? "stalled"
              : x.limited
                ? "limited"
                : Math.abs(x.speed_rad_s) < job.power.movingRadS
                  ? "holding"
                  : "moving";
          return (
            <React.Fragment key={name}>
              {name} · {state} · {x.current_a.toFixed(3)} A winding
              <br />
            </React.Fragment>
          );
        })}
        MCU active {t ? ((100 * activity.busy_s) / t).toFixed(1) : "0"}% ·{" "}
        {activity.replay_imu} IMU repeats
        <br />
        {activity.planning} planning calls · {activity.overruns} estimated
        overruns
        <br />
        {(rudder.limited_s + wing.limited_s).toFixed(2)} axis-seconds
        electrically limited.
      </p>
    </>
  );
}

function Inspect({ f, history, run, close }) {
  const { world: w, job, metrics, packets } = run;
  const points = history.filter((v) => v.ns <= f.ns).slice(-150);
  return (
    <aside className="panel sheet inspect">
      <header>
        <strong>Telemetry</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <RigPlan f={f} />
        <WingSection section={job.section} flow={f.forces_flu.section} />
        <WormDrive frame={f} job={job} metrics={metrics} />
        {job.h1_steering ? (
          <>
            <h3>{job.integrated?.version ?? "H1"} · paired drives</h3>
            <p>
              Wing {f.worm.busW.toFixed(3)} W · helm{" "}
              {f.helm_drive.busW.toFixed(3)} W
            </p>
          </>
        ) : (
          f.dynamic_power && <EnergyBudget meter={f.dynamic_power} job={job} />
        )}
        {f.power && (
          <>
            <h3>Power · load bus</h3>
            <p>
              {job.section?.installation && (
                <>
                  Shaft limit {job.section.installation.rate.toFixed(2)} rad/s
                  ·{" "}
                </>
              )}
              {f.power.watts.battery.toFixed(1)} W battery draw
              <br />
              {job.power.solar
                ? `Deck array · ${(100 * f.power.shade_fraction).toFixed(0)}% shaded · ${(f.power.wh.unshaded - f.power.wh.solar).toFixed(4)} Wh lost`
                : "No solar array"}
            </p>
            <table>
              <thead>
                <tr>
                  <th>Component</th>
                  <th>W</th>
                  <th>Wh</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries({
                  wing: "Wing",
                  rudder: "Rudder",
                  compute: f.dynamic_power ? "Companion" : "Compute",
                  perception: "Perception I/O",
                  services: "Services + MCU",
                  payload: "Payload",
                  support: "PV electronics",
                  safety_floor: "Hold margin",
                  bus: "Total load",
                  solar: "Solar harvest",
                  battery: "Net withdrawal",
                }).map(([key, title]) => (
                  <tr key={key}>
                    <th>{title}</th>
                    <td>{f.power.watts[key].toFixed(2)}</td>
                    <td>{f.power.wh[key].toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
        <h3>Navigation · {job.sensor ? "MEMS EKF" : "Legacy V1"}</h3>
        {job.sensor && (
          <p>
            {f.estimate.nav_valid
              ? "State age " + (f.ns / 1e6 - f.estimate.nav_at_ms) + " ms"
              : "Navigation unavailable"}
            <br />
            Gyroscope and accelerometer · {1000 / job.sensor.imuPeriodMs} Hz
            <br />
            Magnetic field · {1000 / job.sensor.magPeriodMs} Hz · GNSS ·{" "}
            {1000 / job.sensor.gnssPeriodMs} Hz
          </p>
        )}
        <HeavePlot frames={points} cgZ={c.cg[2]} live nowMs={f.ns / 1e6} />
        {(job.estimation_trial || job.estimators) && (
          <>
            <h3>Estimation trial</h3>
            {job.estimators && (
              <p>
                Wave · {job.estimators.wave}
                <br />
                Tracking · {job.estimators.tracking}
                <br />
                Current · {job.estimators.current}
              </p>
            )}
            <p>
              Heave at capture + 0.5 s ·{" "}
              {f.estimate.encounter
                ? f.estimate.encounter.displacement_m.toFixed(3) +
                  " m (σ " +
                  f.estimate.encounter.sigma_m.toFixed(3) +
                  " m)"
                : "unavailable"}
              <br />
              Current E / N ·{" "}
              {f.estimate.current
                ? f.estimate.current.east_mps.toFixed(2) +
                  " / " +
                  f.estimate.current.north_mps.toFixed(2) +
                  " m/s"
                : "unavailable"}
              <br />
              Leeway ·{" "}
              {f.estimate.current?.leeway_rad != null
                ? deg(f.estimate.current.leeway_rad).toFixed(1) + "°"
                : "unavailable"}
            </p>
            {["economy", "predictive"].includes(job.policy) && (
              <>
                <h3>Local contact estimates</h3>
                <p>
                  {f.contacts.scan_ms == null
                    ? "No usable scan"
                    : "Scan age " +
                      (f.ns / 1e6 - f.contacts.scan_ms) +
                      " ms"}{" "}
                  · {f.contacts.tracks.filter(Boolean).length} tracked
                  <br />
                  Orange dots show scenario truth. Rings show estimates. A
                  dashed ring marks a single hit.
                </p>
                {f.contacts.tracks.filter(Boolean).map((t) => (
                  <p key={t.id}>
                    Track {t.id} · {t.hits} hits · {f.ns / 1e6 - t.capture_ms}{" "}
                    ms old
                    <br />
                    {t.x.toFixed(1)} m E / {t.y.toFixed(1)} m N
                    {t.sigma_m != null && " · σ " + t.sigma_m.toFixed(2) + " m"}
                    {t.existence != null &&
                      " · confidence " +
                        (100 * t.existence).toFixed() +
                        "% (assumed model)"}
                  </p>
                ))}
              </>
            )}
          </>
        )}
        {metrics?.navigation && (
          <p>
            Matched states · {metrics.navigation.comparisons} /{" "}
            {metrics.navigation.grants}
            {metrics.navigation.comparisons > 0 && (
              <>
                <br />
                RMS error · {metrics.navigation.position_rmse_m.toFixed(2)} m ·{" "}
                {metrics.navigation.velocity_rmse_mps.toFixed(2)} m/s ·{" "}
                {deg(metrics.navigation.attitude_rmse_rad).toFixed(2)}° attitude
              </>
            )}
            <br />
            Heave · {metrics.heave.comparisons} matched
            {metrics.heave.rmse_m !== null &&
              " · " + metrics.heave.rmse_m.toFixed(3) + " m RMS"}
          </p>
        )}
        <Spectrum world={w} />
        <h3>Body forces · newtons</h3>
        <table>
          <thead>
            <tr>
              <th></th>
              <th>Bow</th>
              <th>Port</th>
              <th>Up</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(f.forces_flu)
              .filter(([, v]) => v.force)
              .map(([k, v]) => (
                <tr key={k}>
                  <th>{k}</th>
                  {v.force.map((x, i) => (
                    <td key={i}>{x.toFixed(2)}</td>
                  ))}
                </tr>
              ))}
          </tbody>
        </table>
        <h3>Actuators · ordered / achieved</h3>
        <p>
          Shaft {angle(f.command.sail)} / {angle(f.encoder ?? f.sail)}　 Rudder{" "}
          {angle(f.command.rudder)} / {angle(f.rudder)}
        </p>
        <p>Reserve margin {(f.energy_j / 3600 - c.reserve).toFixed(2)} Wh</p>
        <h3>Run record</h3>
        <p>
          Seed {job.seed} · {job.step_ms} ms · {job.policy} · {w.waves.length}{" "}
          modes
        </p>
        <p>
          {job.h1_steering ? "SC-01 H1" : "NR-01"} ·{" "}
          {job.reach?.region ? "Columbia River" : "simulation reach"} · Rust /
          WebAssembly
          <br />
          Measurements are virtual. No field qualification.
        </p>
        {metrics && (
          <p>
            {metrics.terminal} · {metrics.cells} / {metrics.total_cells} cells ·{" "}
            {(metrics.longest_gap_ms / 1000).toFixed(1)} s longest gap
          </p>
        )}
        <button onClick={() => save("batch.json", { ...batch, jobs: [job] })}>
          Export native job
        </button>{" "}
        <button
          onClick={() =>
            save("trace.json", {
              provenance,
              job,
              metrics,
              config: c,
              pivot: c.pivot,
              trace: {
                schema: 1,
                heave_profile: run.heave_profile,
                filter_profile: run.filter_profile,
                wave_profile: run.wave_profile,
                current_profile: run.current_profile,
                contact_profile: run.contact_profile,
                confidence_profile: run.confidence_profile,
                dynamic_power_profile: run.dynamic_power_profile,
                low_power_profile: run.low_power_profile,
                worm_profile: run.worm_profile,
                worm_health_profile: run.worm_health_profile,
                world: w,
                frames: history,
                received: packets,
              },
            })
          }
        >
          Export trace
        </button>
      </div>
    </aside>
  );
}
function App({ sim }) {
  const canvas = useRef(),
    session = useRef({ playing: true, rate: 1, view: "Chase" });
  const [display, show] = useState(null),
    [panel, open] = useState(null),
    [fatal, fail] = useState("");
  const r = session.current;
  function publish() {
    show({ f: r.f, playing: r.playing, rate: r.rate, view: r.view });
  }
  function start(job, probe) {
    const {
      world,
      heave_profile,
      filter_profile,
      wave_profile,
      current_profile,
      contact_profile,
      confidence_profile,
      dynamic_power_profile,
      low_power_profile,
      worm_profile,
      worm_health_profile,
    } = sim.start({
      ...batch,
      jobs: [job],
    });
    c.section = job.section;
    if (job.rig) {
      const { mast, keelX, arm, cgX, pivot } = job.rig;
      Object.assign(c, {
        mast,
        keelX,
        arm,
        pivot,
        cg: job.section?.installation?.cg ?? [cgX, ...batch.config.cg.slice(1)],
        mass:
          job.sea?.installed?.massKg ??
          job.section?.installation?.mass ??
          batch.config.mass,
      });
    }
    if (world.loadedCg) c.cg = world.loadedCg;
    const alternate = drawing(job);
    r.scene.setup(world, job.traffic?.second, job.reach, alternate);
    if (job.reach?.region && !r.job?.reach?.region) setView("Reach");
    else if (!job.reach?.region && r.view === "Reach") setView("Chase");
    r.probe = probe;
    if (job.integrated)
      r.plots = [
        "integrated.age_ms.0",
        "integrated.cpa_m.0",
        "integrated.healthy",
        "integrated.pack_v",
        "integrated.drive_w",
        "integrated.valid",
      ];
    else if (job.ingress)
      r.plots = [
        "ingress.water_kg",
        "ingress.depth_m",
        "ingress.contact",
        "command.mode",
        "sampling.eligible",
        "ingress.missed_slots",
      ];
    else if (r.job?.ingress) delete r.plots;
    Object.assign(r, {
      world,
      heave_profile,
      filter_profile,
      wave_profile,
      current_profile,
      contact_profile,
      confidence_profile,
      dynamic_power_profile,
      low_power_profile,
      worm_profile,
      worm_health_profile,
      job,
      ensemble: null,
      history: [],
      packets: [],
      metrics: null,
      cursor: null,
      playing: true,
      clock: 0,
    });
    step(0);
    open(null);
    publish();
  }
  function step(ms) {
    const { frame, received, eligible, metrics } = sim.advance(ms);
    frame.eligible = eligible;
    for (const packet of received) r.packets.push(packet);
    r.f = frame;
    r.metrics = metrics;
    r.front = frame;
    if (frame.ns % 100000000 === 0 || metrics) r.history.push(frame);
    if (metrics) r.playing = false;
  }
  function seek(i) {
    r.playing = false;
    r.cursor = i;
    r.f = r.history[i];
    r.clock = r.f.ns / 1e6;
    publish();
  }
  function toggle() {
    if (!r.playing && r.metrics && r.f === r.front) seek(0);
    r.playing = !r.playing;
    publish();
  }
  function setView(name) {
    r.view = name;
    r.scene.reset(name);
    publish();
  }
  function handlePanel(key) {
    if (key !== "helm") r.playing = false;
    open(panel === key ? null : key);
    publish();
  }
  useEffect(() => {
    let id, prev;
    function tick(now) {
      try {
        const delta = prev == null ? 0 : Math.min(200, now - prev);
        prev = now;
        if (r.playing && !document.hidden) {
          r.clock += delta * r.rate;
          if (r.cursor !== null) {
            while (
              r.cursor + 1 < r.history.length &&
              r.history[r.cursor + 1].ns <= r.clock * 1e6
            )
              r.cursor++;
            r.f = r.history[r.cursor];
            if (r.cursor === r.history.length - 1) {
              r.cursor = null;
              r.f = r.front;
              if (r.metrics) r.playing = false;
            }
          }
          if (r.cursor === null && !r.metrics) {
            // Keep exact 100 ms trace grants even when the display skips frames.
            const end = Math.min(Math.floor(r.clock), 3600000);
            while (!r.metrics && end > r.front.ns / 1e6) {
              step(Math.min(end, (Math.floor(r.front.ns / 1e8) + 1) * 100));
            }
          }
          publish();
        }
        r.scene.draw(r.f);
        id = requestAnimationFrame(tick);
      } catch (e) {
        fail(e.message);
      }
    }
    try {
      r.scene = river(
        canvas.current,
        c,
        installedWiring?.array,
        windHead,
        atlas,
      );
      start(
        production && batch.jobs[0].reach?.region
          ? seaProfile(batch.jobs[0], "short")
          : batch.jobs[0],
      );
      id = requestAnimationFrame(tick);
    } catch (e) {
      fail(e.message);
    }
    return () => {
      cancelAnimationFrame(id);
      r.scene?.dispose();
    };
  }, []);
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
    site = at(atlas, r.job?.reach),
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
          {panel === "helm" && (
            <Helm r={r} sim={sim} publish={publish} close={() => open(null)} />
          )}
          {panel === "installation" && (
            <Installation
              r={r}
              chart={() => open("reach")}
              wiring={installedWiring}
              scenes={installedScenes}
              start={start}
              close={() => open(null)}
              plot={(keys) => {
                r.plots = keys;
                open("signals");
              }}
            />
          )}
          {panel === "coverage" && (
            <Coverage
              chart={() => open("reach")}
              {...{ coverage, save, provenance, batch, start }}
              initial={r.probe}
              subject={r.subject}
              activeIngress={!!r.job.ingress}
              close={() => open(null)}
              plot={(name) => {
                r.plots = [name];
                open("signals");
              }}
            />
          )}
          {panel === "signals" && (
            <Signals
              r={r}
              seek={seek}
              inspect={
                coverage
                  ? (key) => {
                      r.subject = key;
                      open("coverage");
                    }
                  : null
              }
              close={() => open(null)}
            />
          )}
          {panel === "ensemble" && (
            <Ensemble
              {...{ r, batch, wasm, start, save, provenance, selectiveSurvey }}
              experiments={
                driveTrials &&
                Object.fromEntries(
                  Object.keys(driveTrials).map((k) => [k, trialJob(r.job, k)]),
                )
              }
              close={() => open(null)}
            />
          )}
          {(panel === "reach" || panel === "map") && (
            <Reach
              map={panel === "map"}
              {...{ r, reaches, start, atlas, sim, batch, selectScene }}
              close={() => open(null)}
              plot={() => {
                r.plots = [
                  "geography.stage_m",
                  "geography.ukc_m",
                  "geography.return_wh",
                  "geography.vetoes",
                  "geography.truth.min_ukc_m",
                  "geography.reason",
                ];
                open("signals");
              }}
            />
          )}
          {panel === "setup" && (
            <Setup job={r.job} close={() => open(null)} start={start} />
          )}
          {panel === "inspect" && (
            <Inspect
              f={f}
              history={r.history}
              run={r}
              close={() => open(null)}
            />
          )}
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
