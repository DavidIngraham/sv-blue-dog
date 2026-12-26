import { StudyTip } from "./StudyTip.jsx";
import React, { useState } from "react";
import { Atlas } from "./Atlas.jsx";

const reasons = [
  "Within limits",
  "Unknown coverage",
  "Land",
  "Vegetation",
  "Restricted water",
  "Depth",
  "Expired reach",
  "Level unavailable",
  "No route",
  "Insufficient time",
  "Return reserve",
  "Maneuver veto",
  "No headway",
];
function cell(i, j) {
  return (
    20 +
    2 *
      ((Math.floor(j / 8) * 8 + Math.floor(i / 8)) * 64 + (j % 8) * 8 + (i % 8))
  );
}
function checksum(data) {
  let h = 2166136261;
  for (let i = 0; i < data.length - 4; i++)
    h = Math.imul(h ^ data[i], 16777619) >>> 0;
  for (let i = 0; i < 4; i++) data[data.length - 4 + i] = (h >>> (8 * i)) & 255;
  return h;
}
const point = ([x, y]) => x + "," + -y;
export function Reach({
  r,
  reaches,
  start,
  close,
  plot,
  atlas,
  sim,
  batch,
  selectScene,
  map,
}) {
  const [draft, set] = useState(() =>
    structuredClone(
      map && atlas
        ? reaches[atlas.sites[0].name]
        : (r.job.reach ?? reaches["Gorge ENC"] ?? reaches.bar),
    ),
  );
  const [risk, shade] = useState(true);
  const [error, warn] = useState("");
  async function load(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      if (file.size > 1000000)
        throw Error("Choose a reach JSON smaller than 1 MB.");
      const next = JSON.parse(await file.text());
      if (
        !Array.isArray(next.package) ||
        next.package.length !== 6168 ||
        next.package.some((v) => !Number.isInteger(v) || v < 0 || v > 255) ||
        checksum(next.package.slice()) !== next.checksum ||
        !Array.isArray(next.truth) ||
        !next.truth.every(
          (row) =>
            Array.isArray(row) &&
            row.length === 6 &&
            row.every(Number.isFinite),
        ) ||
        !Array.isArray(next.levels) ||
        !next.levels.every(
          (pair) =>
            Array.isArray(pair) &&
            Number.isFinite(pair[0]) &&
            Number.isFinite(pair[1]?.stage),
        ) ||
        ![
          next.policy?.uncertainty,
          next.policy?.radius,
          next.policy?.start,
          next.actual_stage,
        ].every(Number.isFinite)
      ) {
        throw Error(
          "Invalid reach JSON. Check the package, truth and level records.",
        );
      }
      update(next);
      pick(null);
      warn("");
    } catch (e) {
      warn(e.message);
    }
  }
  const [edit, tool] = useState("inspect"),
    [selected, pick] = useState(null),
    [show, toggle] = useState(false),
    [dirty, change] = useState(!r.job.reach);
  const f = r.f,
    g = dirty ? null : f?.geography,
    p = draft.policy,
    bytes = draft.package;
  function update(next) {
    set(next);
    change(true);
  }
  function launch(enabled) {
    const job = structuredClone(r.job);
    if (enabled === null) delete job.reach;
    else
      job.reach = {
        ...draft,
        policy: { ...p, flow: job.scenario.current.slice(0, 2) },
        enabled,
      };
    try {
      start(job);
    } catch (e) {
      warn(e.message);
    }
  }
  if (draft.region && atlas)
    return (
      <Atlas
        {...{
          r,
          atlas,
          sim,
          batch,
          selectScene,
          reaches,
          start,
          close,
          plot,
          reasons,
          legacy: update,
        }}
      />
    );
  const cells = [];
  for (let j = 0; j < 48; j++)
    for (let i = 0; i < 64; i++) {
      const k = cell(i, j),
        z = bytes[k] + 256 * bytes[k + 1];
      const unsafe =
        z < 65531 &&
        z > 0 &&
        z / 100 + (g?.stage_m ?? p.offline ?? -Infinity) <
          p.draft + p.motion + p.clearance + p.uncertainty;
      if (z !== 400 || unsafe)
        cells.push(
          <rect
            key={k}
            x={i * 2 - 32}
            y={46 - j * 2}
            width="2.04"
            height="2.04"
            fill={
              z === 65535
                ? "#b9a780"
                : z === 65534
                  ? "#94c963"
                  : z === 65533
                    ? "#de6960"
                    : !z
                      ? "#6d7185"
                      : risk && unsafe
                        ? "#ef974f"
                        : z <= 200
                          ? "#65bfc3"
                          : "#227e9c"
            }
          />,
        );
    }
  function select(e) {
    const svg = e.currentTarget;
    const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      svg.getScreenCTM().inverse(),
    );
    const i = Math.floor((q.x + 32) / 2),
      j = Math.floor((48 - q.y) / 2);
    if (i < 0 || i >= 64 || j < 0 || j >= 48) return;
    const k = cell(i, j),
      depth = bytes[k] + bytes[k + 1] * 256;
    pick([2 * i - 32, 2 * j - 48, depth]);
    if (edit === "inspect") return;
    const next = structuredClone(draft);
    for (let a = Math.max(0, i - 1); a <= Math.min(63, i + 1); a++)
      for (let b = Math.max(0, j - 1); b <= Math.min(47, j + 1); b++) {
        const h = cell(a, b);
        if (next.package[h + 1] === 255) continue;
        next.package[h] = Number(edit) & 255;
        next.package[h + 1] = 255;
      }
    next.checksum = checksum(next.package);
    update(next);
  }
  return (
    <aside className="panel sheet reach">
      <header>
        <strong>Reach planner</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <p>Simulation only · 2 m cells · north up · local ENU</p>
        {p.reach === 3 && (
          <StudyTip label="Hatchery">
            Spring Creek Hatchery · 45.722717° N, 121.558083° W · NOAA ENC
            minima. Offset applies the same 3 m west, 2 m north shift, 25 cm
            depth loss and 15 cm stage bias as the Gorge case.
          </StudyTip>
        )}
        {p.reach === 2 && (
          <StudyTip label="Columbia">
            Columbia River · 45.694785° N, 121.682784° W · NOAA ENC lower depth
            bounds. Offset shifts the scoring shore 3 m west and 2 m north,
            reduces depths 25 cm and lowers stage 15 cm. Weeds adds an
            unreported patch. Errors are trial assumptions.
          </StudyTip>
        )}
        <label>
          Chart fixture
          <select
            aria-label="Chart fixture"
            value=""
            onChange={(e) => {
              update(structuredClone(reaches[e.target.value]));
              pick(null);
            }}
          >
            <option value="" disabled>
              Choose a fixture
            </option>
            {Object.keys(reaches).map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
        <details>
          <summary>Import a local simulation reach</summary>
          <StudyTip label="Import">
            Load one reach JSON from the installation helper. Preserve its ENU
            origin and datum. Loading a fixture makes no changes to field
            assets.
          </StudyTip>
          <input
            aria-label="Reach JSON"
            type="file"
            accept=".json,application/json"
            onChange={load}
          />
        </details>
        {error && <p role="alert">{error}</p>}
        <svg
          viewBox="-32 -48 128 96"
          aria-label="Water depth and route"
          style={{
            width: "100%",
            background: "#0c4864",
            cursor: "crosshair",
            marginTop: 10,
          }}
          onClick={select}
        >
          {cells}
          {show &&
            draft.truth
              .filter((row) => row[5] !== 0 || p.reach === 1)
              .slice(p.reach === 1 ? 1 : 0)
              .map(([x, y, u, v], i) => (
                <rect
                  key={i}
                  x={x}
                  y={-v}
                  width={u - x}
                  height={v - y}
                  stroke="white"
                  strokeDasharray="1 1"
                  strokeWidth=".4"
                  fill="none"
                />
              ))}
          <path d="M-28 42h10" stroke="white" strokeWidth=".6" />
          <text x="-28" y="40" fill="white" fontSize="3">
            10 m
          </text>
          <circle cx="0" cy="0" r="1.4" fill="white" />
          <circle cx={r.job.scenario.end} cy="0" r="1.7" fill="#ffcc6e" />
          {g && (
            <>
              <polyline
                points={r.history
                  .filter((v) => v.ns <= f.ns)
                  .map((v) => point(v.p))
                  .join(" ")}
                stroke="white"
                strokeWidth=".6"
                fill="none"
              />
              {g.rejected_path && (
                <polyline
                  points={g.rejected_path.map(point).join(" ")}
                  stroke="#ff8291"
                  fill="none"
                  strokeWidth=".65"
                  strokeDasharray="1 1"
                />
              )}
              {g.projection && (
                <polyline
                  points={g.projection.map(point).join(" ")}
                  stroke="#da9cff"
                  fill="none"
                  strokeWidth="1.2"
                />
              )}
              {g.plans > 0 &&
                g.reason !== 8 &&
                [g.route, g.return_route].map((path, i) => (
                  <polyline
                    key={i}
                    points={path.map(point).join(" ")}
                    stroke={i ? "#ffcc6e" : "#81ffdc"}
                    strokeDasharray={i ? "2 2" : undefined}
                    strokeWidth=".65"
                    fill="none"
                  />
                ))}
              <circle
                cx={f.p[0]}
                cy={-f.p[1]}
                r={p.radius}
                stroke="#fbf8cd"
                fill="#fbf8cd55"
                strokeWidth=".4"
              />
            </>
          )}
        </svg>
        <StudyTip label="Legend">
          Deep blue 4 m · cyan shelf · tan land · green weeds · red exclusion ·
          gray unknown · orange below clearance. White track · mint plan · gold
          return · pink rejected path · violet maneuver projection.
        </StudyTip>
        <label>
          Map tool
          <select value={edit} onChange={(e) => tool(e.target.value)}>
            <option value="inspect">Inspect</option>
            <option value="65533">Exclude 6 × 6 m</option>
            <option value="65534">Mark weeds</option>
          </select>
        </label>
        {selected && (
          <p>
            Cell {selected[0]}, {selected[1]} m ·{" "}
            {selected[2] === 0
              ? "Unknown"
              : selected[2] >= 65533
                ? reasons[65537 - selected[2]]
                : selected[2] / 100 + " m chart depth"}
          </p>
        )}
        <label>
          Shade insufficient clearance
          <input type="checkbox" checked={risk} onChange={() => shade(!risk)} />
        </label>
        <StudyTip label="Bounds">
          Trial map · reach {p.reach} · reference {p.reference} ·{" "}
          {p.uncertainty.toFixed(2)} m survey allowance · {p.radius} m footprint
          radius. Preview uses the offline bound.
        </StudyTip>
        <label>
          Show truth outlines
          <input
            type="checkbox"
            checked={show}
            onChange={() => toggle(!show)}
          />
        </label>
        {draft.levels.length > 0 && (
          <label>
            Reported stage (m)
            <input
              type="number"
              step=".05"
              value={draft.levels[0][1].stage}
              onChange={(e) => {
                let next = structuredClone(draft);
                next.levels[0][1].stage = Number(e.target.value);
                update(next);
              }}
            />
          </label>
        )}
        <label>
          Level fallback
          <input
            disabled={
              p.reference !== reaches.clear.policy.reference ||
              p.reach !== reaches.clear.policy.reach
            }
            type="checkbox"
            checked={p.offline !== null}
            onChange={(e) =>
              update({
                ...draft,
                policy: {
                  ...p,
                  offline: e.target.checked
                    ? reaches.clear.policy.offline
                    : null,
                },
              })
            }
          />
        </label>
        {draft.levels.length > 0 && (
          <label>
            Initial report age (s)
            <input
              type="number"
              min="0"
              step="1"
              value={p.start - draft.levels[0][1].observed}
              onChange={(e) => {
                const next = structuredClone(draft),
                  l = next.levels[0][1];
                const ttl = l.expires - l.observed;
                l.observed =
                  p.start - Math.max(0, Math.floor(Number(e.target.value)));
                l.expires = l.observed + ttl;
                update(next);
              }}
            />
          </label>
        )}
        <label>
          Actual stage (m)
          <input
            type="number"
            step=".05"
            value={draft.actual_stage}
            onChange={(e) =>
              update({ ...draft, actual_stage: Number(e.target.value) })
            }
          />
        </label>
        <StudyTip label="Trial limits">
          Fixture changes geography only. Keep the current trial’s weather,
          traffic, crew commands and objective. Chart edits change the
          controller’s knowledge only.
        </StudyTip>
        <button className="primary" onClick={() => launch(true)}>
          Run guarded
        </button>{" "}
        <button onClick={() => launch(false)}>Compare unguarded</button>{" "}
        <button onClick={() => launch(null)}>Remove chart</button>
        {g && (
          <>
            <h3>{g.enabled ? reasons[g.reason] : "Scoring only"}</h3>
            <p>
              {g.enabled
                ? g.online
                  ? "Gauge · " + g.level_age_s + " s old"
                  : "Offline"
                : "No guard"}{" "}
              · stage bound {g.stage_m.toFixed(2)} m · clearance{" "}
              {g.ukc_m <= -999 ? "unknown" : g.ukc_m.toFixed(2) + " m"} · return{" "}
              {g.return_wh.toFixed(3)} Wh
            </p>
            <p>
              {g.rejected} rejected paths · {g.vetoes} vetoes · package{" "}
              {g.checksum}
            </p>
            {g.rejected_path && (
              <p>
                First path rejected at last search ·{" "}
                {reasons[g.rejected_reason]}
              </p>
            )}
            <button onClick={plot}>Plot navigation</button>
          </>
        )}
      </div>
    </aside>
  );
}
