import { StudyTip } from "./StudyTip.jsx";
import React, { useMemo, useState } from "react";

// Each edge selects recorded data at its source boundary. Truth and audit
// outputs never enter the receiver. A new frame field is still discoverable.
const nodes = [
  ["Environment", 92, 33],
  ["Fluid loads", 326, 33],
  ["Hull motion", 560, 33],
  ["Scoring", 794, 33],
  ["Battery", 92, 157],
  ["Drives", 326, 157],
  ["Sensors", 560, 157],
  ["Objective", 92, 281],
  ["Controller", 326, 281],
  ["Navigation", 560, 281],
  ["Main bay", 92, 388],
  ["Leak monitor", 326, 388],
  ["Local journal", 560, 388],
  ["Recovery", 794, 388],
  ["Chart + level", 794, 281],
];
const links = [
  ["Clearance", "geography", "M718 281H638", 676, 268],
  ["Forcing", "wind current eta weather water_cg", "M169 33H247", 209, 21],
  [
    "Inflow",
    "apparent_flu_mps water_relative_flu exposure",
    "M526 55V70H390V55",
    456,
    70,
  ],
  ["Loads", "forces_flu storm", "M403 33H481", 443, 21],
  ["Gates", "sampling eligible ns", "M637 33H715", 677, 21],
  [
    "Truth",
    "p yaw pitch roll ground frd body_rate_flu az actor second_actor",
    "M560 54V134",
    599,
    94,
  ],
  ["Packets", "packet", "M560 178V258", 603, 218],
  ["Belief", "estimate contacts wind_solution", "M483 281H405", 443, 269],
  ["Target", "operator objective", "M169 281H247", 209, 269],
  ["Orders", "command supervisor", "M326 260V180", 367, 218],
  ["Angles", "sail encoder rudder", "M326 136V56", 366, 78],
  [
    "Torque",
    "dynamic_power.wing.point.load_nm dynamic_power.rudder.point.load_nm",
    "M262 55V134",
    232,
    78,
  ],
  ["Demand", "power dynamic_power activity", "M249 157H171", 209, 145],
  ["Charge", "energy_j", "M92 136V109H511V135", 201, 98],
  ["Feedback", "worm helm_drive worm_health", "M403 157H481", 442, 145],
  [
    "Audit",
    "navigation_match current_match forecast_matches guidance_comparison contact_audit heave_truth_m",
    "M610 260L745 195V56",
    745,
    174,
  ],
  ["Tactics", "tactics", "M306 302V327H346V304", 401, 328],
  ["Ingress", "ingress", "M169 388H247", 209, 373],
  [
    "Alarm",
    "ingress.contact ingress.confirmed_ms ingress.detector_loss_ms",
    "M267 366V303",
    235,
    338,
  ],
  [
    "Gap",
    "ingress.gap_ms ingress.missed_slots ingress.post_gap_samples",
    "M401 298L487 372",
    463,
    332,
  ],
  [
    "Request",
    "ingress.requested_ms ingress.delivered_ms",
    "M637 388H715",
    677,
    373,
  ],
];
const channels = [
  "GNSS",
  "IMU",
  "Wind",
  "Status",
  "Scan",
  "Mag",
  "Health",
  "Water",
];
const group = new Map(
  links.flatMap(([name, keys]) => keys.split(" ").map((k) => [k, name])),
);
function visit(x, p, fn) {
  if (x == null) return;
  if (typeof x !== "object") {
    fn(p);
    return;
  }
  for (const key of Object.keys(x)) visit(x[key], p ? p + "." + key : key, fn);
}
function catalog(r) {
  const keys = new Set(),
    add = (k) => keys.add(k),
    sources = new Map();
  const frames = r.history.slice();
  if (frames.at(-1) !== r.front) frames.push(r.front);
  const { end, seconds, permit, margin, ...weather } = r.job.scenario;
  const fixed = { weather, objective: { end, seconds, permit, margin } };
  visit(fixed, "", add);
  for (const frame of frames) visit(frame, "", add);
  for (const p of r.packets) {
    const k = "packet." + (channels[p.channel] ?? p.channel);
    if (!sources.has(k)) sources.set(k, []);
    sources.get(k).push(p);
    visit(p, k, add);
  }
  return { keys: [...keys].sort(), frames, fixed, sources };
}
function series(data, key) {
  const path = key.split("."),
    packet = path[0] === "packet";
  const rows = packet
    ? data.sources.get(path.splice(0, 2).join("."))
    : data.frames;
  const states = [],
    values = [];
  let min = Infinity,
    max = -Infinity;
  for (const row of rows) {
    let v = data.fixed[path[0]] ? data.fixed : row;
    for (const k of path) v = v?.[k];
    if (typeof v === "string") {
      if (!states.includes(v)) states.push(v);
      v = states.indexOf(v);
    }
    if (typeof v === "boolean") v = +v;
    if (Number.isFinite(v)) {
      min = Math.min(min, v);
      max = Math.max(max, v);
    }
    values.push([packet ? row.received / 1000 : row.ns / 1e9, v]);
  }
  return { min, max, states, values, packet };
}
function flowOf(k) {
  if (k.startsWith("geography.truth.")) return "Audit";
  if (k.startsWith("integrated.")) {
    const field = k.split(".")[1];
    if (
      /^wind|tracks|age_ms|cpa|uncertainty|^reports|healthy|^missed|^stale/.test(
        field,
      )
    )
      return "Packets";
    if (/pumped|pumping/.test(field)) return "Ingress";
    if (/wh$|pack_v|bus_a|solar_w/.test(field)) return "Charge";
    if (/_w$|peak_a/.test(field)) return "Demand";
    if (/valid|rejected|carry|depth|uploaded|dropped/.test(field))
      return "Gates";
    return "Feedback";
  }
  return group.get(k) ?? group.get(k.split(".")[0]);
}
function exportPlots(data, picked) {
  const lines = ["time_s,signal,value"];
  for (const k of picked) {
    const { states, values } = series(data, k);
    for (const [time, v] of values)
      lines.push([time, k, states[v] ?? v ?? ""].join(","));
  }
  const a = document.createElement("a");
  a.download = "signals.csv";
  a.href = URL.createObjectURL(
    new Blob([lines.join("\r\n")], { type: "text/csv" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const fmt = (v) => (Number.isFinite(v) ? String(+v.toPrecision(5)) : "—");
function Chart({ data, name, now, end, jump, color, remove }) {
  const { min, max, states, values, packet } = useMemo(
    () => series(data, name),
    [data, name],
  );
  const { path, dots } = useMemo(() => {
    let pen = false,
      path = "",
      dots = "";
    for (const [t, v] of values) {
      if (!Number.isFinite(v)) {
        pen = false;
        continue;
      }
      const x = ((800 * t) / end).toFixed(2),
        y = (max === min ? 48 : 88 - (80 * (v - min)) / (max - min)).toFixed(2);
      const point = x + " " + y;
      if (!pen || packet) dots += "M" + point + "v.3";
      if (!packet)
        path += !pen
          ? "M" + point
          : states.length
            ? "H" + x + "V" + y
            : "L" + point;
      pen = true;
    }
    return { path, dots };
  }, [values, end]);
  const sample = values.findLast(([t]) => t <= now + 1e-8);
  return (
    <section className="signal" style={{ "--ink": color }}>
      <header>
        <b>{name}</b>
        <strong>
          {states[sample?.[1]] ?? fmt(sample?.[1])}
          {packet && sample ? " @ " + fmt(sample[0]) + " s" : ""}
        </strong>
        <button aria-label={"Remove " + name} onClick={remove}>
          ×
        </button>
      </header>
      <div>
        <small>
          {fmt(max)}
          <br />
          {fmt(min)}
        </small>
        <svg
          viewBox="0 0 800 96"
          preserveAspectRatio="none"
          onClick={(e) => {
            const box = e.currentTarget.getBoundingClientRect();
            jump(((e.clientX - box.left) / box.width) * end);
          }}
        >
          <path
            stroke="#b6e4ff24"
            d="M0 8H800M0 48H800M0 88H800M200 0V96M400 0V96M600 0V96"
          />
          <path fill="none" stroke={color} strokeWidth="2" d={path} />
          <path stroke={color} strokeLinecap="round" strokeWidth="3" d={dots} />
          <path stroke="white" d={"M" + (800 * now) / end + " 0v96"} />
        </svg>
      </div>
      {states.length > 0 && (
        <small>{states.map((s, i) => i + " " + s).join(" · ")}</small>
      )}
    </section>
  );
}
const subjects = {
  "Fluid loads": "hull",
  "Hull motion": "hull",
  Battery: "battery",
  Drives: "Drive",
  Sensors: "navigation",
  Controller: "core.vc1",
  "Chart + level": "core.vc1",
  Navigation: "navigation",
  "Main bay": "compartments",
  "Leak monitor": "leakMonitor",
  "Local journal": "core.vc1",
  Environment: "rotatingMast.wind",
  Recovery: "arrangeRecovery",
  Objective: "pilot",
  Scoring: "recordWindow",
};
function Diagram({ select, flow, available, inspect }) {
  return (
    <svg
      className="diagram"
      viewBox="0 0 888 420"
      aria-label="Simulation data flows"
    >
      <defs>
        <marker
          id="tip"
          orient="auto"
          markerWidth="6"
          markerHeight="6"
          refX="5"
          refY="3"
        >
          <path fill="#69cfbf" d="M0 0L6 3L0 6Z" />
        </marker>
      </defs>
      {nodes.map(([n, x, y]) => (
        <g
          key={n}
          className={inspect ? "subject" : ""}
          onClick={() => inspect?.(subjects[n])}
          tabIndex={inspect ? 0 : undefined}
          onKeyDown={(e) => {
            if (e.key === "Enter") inspect?.(subjects[n]);
          }}
        >
          {inspect && <title>Inspect coverage · {subjects[n]}</title>}
          <rect x={x - 75} y={y - 20} width="150" height="40" rx="9" />
          <text x={x} y={y}>
            {n}
          </text>
        </g>
      ))}
      {links.map(([n, , d, x, y]) => {
        const has = available.has(n);
        return (
          <g
            key={n}
            className="link"
            aria-disabled={!has}
            aria-pressed={flow === n}
            onClick={() => has && select(n)}
            onKeyDown={(e) => {
              if (has && ["Enter", " "].includes(e.key)) select(n);
            }}
          >
            <title>{has ? "Explore " + n : "No recorded values yet"}</title>
            <path
              d={d}
              fill="none"
              stroke="#69cfbf"
              strokeWidth="2"
              markerEnd="url(#tip)"
            />
            <path d={d} fill="none" stroke="transparent" strokeWidth="18" />
            <text
              role="button"
              tabIndex={has ? 0 : -1}
              aria-disabled={!has}
              aria-pressed={flow === n}
              aria-label={"Plot " + n}
              x={x}
              y={y}
            >
              {n}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
export function Signals({ r, seek, close, inspect }) {
  const data = useMemo(() => catalog(r), [r.front]);
  const [flow, filter] = useState("All"),
    [search, query] = useState(""),
    [picked, setPicked] = useState(
      () =>
        r.plots?.filter((k) => data.keys.includes(k)) ?? [
          "command.rudder",
          "rudder",
          r.job.worm ? "worm.busW" : "energy_j",
        ],
    );
  function pick(keys) {
    r.plots = keys;
    setPicked(keys);
  }
  const available = new Set(data.keys.map(flowOf));
  const visible = data.keys.filter(
    (k) =>
      (flow === "All" || flowOf(k) === flow) &&
      k.toLowerCase().includes(search.toLowerCase()),
  );
  const now = r.f.ns / 1e9,
    end = r.front.ns / 1e9 || 0.1;
  function jump(t) {
    let i = r.history.findIndex((f) => f.ns >= t * 1e9);
    seek(i < 0 ? r.history.length - 1 : i);
  }
  function toggle(k) {
    pick(picked.includes(k) ? picked.filter((n) => n !== k) : [...picked, k]);
  }
  function select(n) {
    filter(n);
    query("");
  }
  return (
    <aside className="panel sheet signals">
      <header>
        <strong>Signal explorer</strong>
        <button
          disabled={!picked.length}
          onClick={() => exportPlots(data, picked)}
        >
          CSV
        </button>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <details open>
          <summary>
            System diagram · select a flow{inspect ? " or inspect a block" : ""}
          </summary>
          <div className="diagramWrap">
            <Diagram {...{ select, flow, available, inspect }} />
          </div>
        </details>
        <div className="workspace">
          <div>
            <div className="tabs">
              <button onClick={() => select("All")}>
                All {data.keys.length}
              </button>
              <button onClick={() => pick([])}>Clear plots</button>
            </div>
            <input
              aria-label="Find signal"
              placeholder="Find signal…"
              type="search"
              value={search}
              onChange={(e) => query(e.target.value)}
            />
            <small>
              {flow} · {visible.length}{" "}
              {visible.length === 1 ? "channel" : "channels"}
            </small>
            <div className="catalog">
              {!visible.length && (
                <StudyTip label="No signal">
                  No recorded signal. Try Coverage → Probes → Run Leak for
                  ingress telemetry.
                </StudyTip>
              )}
              {visible.map((k) => (
                <label key={k}>
                  <input
                    type="checkbox"
                    checked={picked.includes(k)}
                    onChange={() => toggle(k)}
                  />
                  {k}
                </label>
              ))}
            </div>
          </div>
          <div>
            <div className="tabs">
              {Object.entries({
                Steering: [
                  "command.rudder",
                  "rudder",
                  "command.sail",
                  "encoder",
                ],
                Power: [
                  "dynamic_power.watts.battery",
                  "dynamic_power.watts.wing",
                  "dynamic_power.watts.rudder",
                  "dynamic_power.watts.retained",
                  "power.watts.bus",
                  "energy_j",
                ],
                Swell: ["eta", "water_cg.orbital.2", "roll", "pitch", "az"],
                Sampling: [
                  "sampling.attempts",
                  "sampling.eligible",
                  "sampling.settled",
                  "sampling.cells",
                  "supervisor.margin_wh",
                ],
              }).map(([name, keys]) => (
                <button
                  key={name}
                  onClick={() =>
                    pick(keys.filter((k) => data.keys.includes(k)))
                  }
                >
                  {name}
                </button>
              ))}
            </div>
            <header>
              <small>0 s</small>
              <b>{now.toFixed(2)} s</b>
              <small>{end.toFixed(2)} s</small>
            </header>
            <input
              type="range"
              aria-label="Signal cursor"
              min="0"
              max={r.history.length - 1}
              value={r.cursor ?? r.history.length - 1}
              onChange={(e) => seek(+e.target.value)}
            />
            {picked.map((name, i) => (
              <Chart
                key={name}
                {...{ data, name, now, end, jump }}
                remove={() => toggle(name)}
                color={["#70ecd3", "#ffc36d", "#8bcaff", "#e1adff"][i % 4]}
              />
            ))}
            <StudyTip label="Timing">
              Click a plot to seek. Frames every 100 ms plus the latest state.
              Packet dots use receipt time. Blank spans indicate unavailable
              frame data. SI units, angles in radians unless labeled. World axes
              east, north, up. Body axes forward, left, up.
            </StudyTip>
          </div>
        </div>
      </div>
    </aside>
  );
}
