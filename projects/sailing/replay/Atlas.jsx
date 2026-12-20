import { StudyTip } from "./StudyTip.jsx";
import React, { useMemo, useRef, useState } from "react";
import { at, coords, decode } from "./landscape.mjs";

const inks = {
  unknown: "#627266",
  shoal: "#7cb3a5",
  channel: "#368a9b",
  deep: "#155679",
  dry: "#bd9b65",
  fairway: "#873d45",
  bridge: "#f9dca7",
};
function line(points, origin = [0, 0]) {
  return points
    .map(([x, y]) => [x + origin[0], y + origin[1]].join(","))
    .join(" ");
}
function overlay(atlas) {
  return Object.entries(inks).map(([name, fill]) => (
    <path
      key={name}
      fillRule="evenodd"
      fill={fill}
      fillOpacity={name === "fairway" ? 0.65 : 0.92}
      stroke={name === "fairway" ? "#fa9e87" : "none"}
      strokeWidth={3}
      d={(atlas.chart[name] || [])
        .flatMap((poly) => poly.map((ring) => "M" + line(ring) + "Z"))
        .join("")}
    />
  ));
}

// A read-only view of the 2 m chart that Rust admits. This layer is only
// drawn after successful mount. It cannot grant a route or change chart data.
function tile(image, meta, i, j) {
  const [nx, ny] = meta.tileShape;
  if (i < 0 || i >= nx || j < 0 || j >= ny) return null;
  const index = 64 + 12 * (i + nx * j);
  let at = image.getUint32(index, true),
    runs = image.getUint16(index + 4, true);
  const out = new Uint16Array(1024);
  for (let start = 0; runs > 0; runs--, at += 4) {
    const n = image.getUint16(at, true),
      c = image.getUint16(at + 2, true);
    out.fill(c, start, start + n);
    start += n;
  }
  return out;
}
function decodeMap(text, meta) {
  const cache = new Map();
  const image = new DataView(decode(text)),
    [x, y] = meta.lower;
  function read(i, j) {
    const k = i + "," + j;
    if (cache.size > 1000) cache.clear();
    if (!cache.has(k)) cache.set(k, tile(image, meta, i, j));
    return cache.get(k);
  }
  return {
    read,
    cell: ([e, n]) => {
      const u = Math.floor((e - x) / 2),
        v = Math.floor((n - y) / 2);
      return (
        read(Math.floor(u / 32), Math.floor(v / 32))?.[
          (u & 31) + (v & 31) * 32
        ] ?? 0
      );
    },
  };
}
function cellColor(z) {
  return z === 0
    ? "#404755"
    : z === 65535
      ? "#616335"
      : z === 65534
        ? "#469969"
        : z >= 65531
          ? "#9a4d51"
          : z < 100
            ? "#bc9d62"
            : z < 300
              ? "#70ad95"
              : z < 500
                ? "#368a9b"
                : "#155679";
}
function cellLabel(z) {
  return z === 0
    ? "Uncovered"
    : z === 65535
      ? "Land"
      : z === 65534
        ? "Vegetation"
        : z >= 65531
          ? "Closed water"
          : (z * 0.01).toFixed(2) + " m chart minimum";
}
function Detail({ chart, meta, center, width }) {
  const [x, y] = meta.lower;
  const from = Math.floor((center[0] - x - width * 0.5) / 64),
    to = Math.floor((center[0] - x + width * 0.5) / 64);
  const bottom = Math.floor((center[1] - y - width * 0.24) / 64),
    top = Math.floor((center[1] - y + width * 0.24) / 64);
  const fills = new Map(),
    grid = [];
  for (let j = bottom; j <= top; j++)
    for (let i = from; i <= to; i++) {
      const data = chart.read(i, j);
      if (!data) continue;
      const u = x + i * 64,
        v = y + j * 64;
      grid.push("M" + u + " " + v + "h64v64h-64Z");
      for (let n = 0; n < 32; n++)
        for (let m = 0; m < 32; ) {
          const z = data[m + 32 * n],
            c = cellColor(z);
          let end = m + 1;
          while (end < 32 && data[end + 32 * n] === z) end++;
          if (!fills.has(c)) fills.set(c, []);
          fills
            .get(c)
            .push(
              "M" +
                (u + m * 2) +
                " " +
                (v + n * 2) +
                "h" +
                (end - m) * 2 +
                "v2h-" +
                (end - m) * 2 +
                "Z",
            );
          m = end;
        }
    }
  return (
    <>
      {Array.from(fills, ([fill, d]) => (
        <path
          key={fill}
          fill={fill}
          stroke={fill}
          strokeWidth=".06"
          d={d.join("")}
        />
      ))}
      <path
        d={grid.join("")}
        fill="none"
        stroke="#c8ebef"
        strokeOpacity=".5"
        strokeWidth={width / 1800}
      />
    </>
  );
}
const centre = [430, -350],
  full = 18500;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
function Chart({
  atlas,
  chart,
  origin,
  target,
  preview,
  r,
  same,
  choose,
  boat,
}) {
  const [center, pan] = useState(centre),
    [width, zoom] = useState(full),
    [photo, imagery] = useState(false);
  const drag = useRef(null);
  const scale = 960 / width;
  const layers = useMemo(() => overlay(atlas), [atlas]);
  const indicator =
    width > 8000
      ? 2000
      : width > 3200
        ? 500
        : width > 750
          ? 200
          : width > 235
            ? 50
            : 20;
  const course = preview?.route ?? [];
  const xy = ([x, y]) => [
    480 + (x - center[0]) * scale,
    216 - (y - center[1]) * scale,
  ];
  const locate = (a, w) => {
    pan(a);
    zoom(w);
  };
  function depoint(e) {
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(
      e.currentTarget.getScreenCTM().inverse(),
    );
    return [(p.x - 480) / scale, (216 - p.y) / scale];
  }
  const end = [origin[0] + target[0], origin[1] + target[1]];
  const oncenter = (q) => [
    clamp(q[0], -atlas.width / 2, atlas.width / 2),
    clamp(q[1], -atlas.height / 2, atlas.height / 2),
  ];
  const zoomBy = (m) => zoom((x) => clamp(x * m, 75, 26000));
  return (
    <div className="geoMap">
      <svg
        aria-label="Columbia River reach map"
        viewBox="0 0 960 432"
        onWheel={(e) => zoomBy(e.deltaY < 0 ? 0.75 : 1.33)}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = { start: depoint(e), center };
        }}
        onPointerMove={(e) => {
          const d = drag.current;
          if (!d) return;
          const here = depoint(e);
          if (
            !d.moved &&
            Math.hypot(d.start[0] - here[0], d.start[1] - here[1]) * scale < 4
          )
            return;
          d.moved = true;
          pan(oncenter(d.center.map((x, i) => x + d.start[i] - here[i])));
        }}
        onPointerCancel={() => (drag.current = null)}
        onPointerUp={(e) => {
          const d = drag.current;
          drag.current = null;
          if (!d || d.moved) return;
          const point = depoint(e).map((x, i) => x + d.center[i]);
          const nearest = atlas.sites.find(
            (s) => Math.hypot(s.x - point[0], s.y - point[1]) * scale < 13,
          );
          choose(nearest ? [nearest.x, nearest.y] : point);
        }}
      >
        <g
          transform={`translate(480 216) scale(${scale} ${-scale}) translate(${-center[0]} ${-center[1]})`}
        >
          <image
            href={atlas.imagery}
            width={atlas.width}
            height={atlas.height}
            x={-atlas.width / 2}
            y={-atlas.height / 2}
            preserveAspectRatio="none"
            transform="scale(1 -1)"
          />
          {!photo &&
            (width <= 1000 ? (
              <Detail
                chart={chart}
                meta={atlas.regional}
                center={center}
                width={width}
              />
            ) : (
              layers
            ))}
          {width > 1000 &&
            atlas.bridge.map((span, i) => (
              <polyline
                key={i}
                points={line(span)}
                stroke="#e4e6db"
                strokeWidth={Math.max(8, 2.3 / scale)}
              />
            ))}
          {width < 5500 &&
            atlas.marks.map(([x, y, type, name], i) => (
              <circle
                key={i}
                cx={x}
                cy={y}
                r={3 / scale}
                fill={type === "OBSTRN" ? "#fd984e" : "#e5ece3"}
              >
                <title>{name}</title>
              </circle>
            ))}
          {course.length > 1 && (
            <polyline
              data-testid="regional-path"
              fill="none"
              stroke={preview.permitted ? "#ffda77" : "#ffab81"}
              strokeWidth={3 / scale}
              strokeDasharray={7 / scale + " " + 4 / scale}
              points={line(course, origin)}
            />
          )}
          {same && (
            <polyline
              fill="none"
              stroke="#71ffe5"
              strokeWidth={2 / scale}
              points={line(
                r.history.filter((f) => f.ns <= r.f.ns).map((f) => f.p),
                origin,
              )}
            />
          )}
        </g>
        {atlas.sites.map((s, i) => {
          const [x, y] = xy([s.x, s.y]),
            up = [0, 2, 4].includes(i);
          const dy = up ? -54 : 54;
          if (x < 0 || x > 960 || y < 0 || y > 432) return null;
          return (
            <g key={s.id} className="label" transform={`translate(${x} ${y})`}>
              <path d={"M0 0v" + dy} stroke="#fff" strokeWidth="1" />
              <circle r="6" stroke="white" strokeWidth="1.5" fill="#0e4960" />
              <text textAnchor="middle" y={dy + (up ? -6 : 19)}>
                {s.name}
              </text>
            </g>
          );
        })}
        <g transform={"translate(" + xy(end) + ")"}>
          <circle r="10" fill="none" stroke="#ffcf69" strokeWidth="3" />
          <circle r="2" fill="#ffcf69" />
        </g>
        <g transform={"translate(" + xy(origin) + ")"}>
          <circle r="8" fill="#fff" stroke="#163d45" strokeWidth="3" />
        </g>
        {same && (
          <path
            d="M12 0L-8 -7L-5 0L-8 7Z"
            fill="#41ffe3"
            stroke="#071b2d"
            strokeWidth="2"
            transform={
              "translate(" +
              xy(boat) +
              ") rotate(" +
              (-r.f.yaw * 180) / Math.PI +
              ")"
            }
          />
        )}
        <g className="label" transform="translate(23,405)">
          <text y="-8">
            {indicator >= 1000 ? indicator / 1000 + " km" : indicator + " m"}
          </text>
          <path
            stroke="white"
            strokeWidth="3"
            d={"M0 -3v6h" + indicator * scale + "v-6"}
          />
          <text x="884">N ↑</text>
        </g>
      </svg>
      <div className="chartButtons">
        <button onClick={() => locate(centre, full)}>Full reach</button>
        <button onClick={() => locate(same ? boat : origin, 230)}>
          Local chart
        </button>
        <button onClick={() => locate(end, 230)}>Destination</button>
        <button aria-label="Zoom in" onClick={() => zoomBy(0.5)}>
          +
        </button>
        <button aria-label="Zoom out" onClick={() => zoomBy(2)}>
          −
        </button>
        <button aria-pressed={photo} onClick={() => imagery(!photo)}>
          Aerial photo
        </button>
      </div>
      <div className="chartKey">
        {photo
          ? "NAIP imagery"
          : width <= 1000
            ? "BD02 · 2 m cells · 64 m tile edges"
            : "NOAA ENC overview · depth bands"}
        {!photo && (
          <>
            {[
              ["#155679", "5+ m"],
              ["#368a9b", "3–5 m"],
              ["#7cb3a5", "Shoal"],
              ["#9a4d51", width <= 1000 ? "Closed" : "Fairway"],
            ].map(([c, t]) => (
              <span key={t}>
                <i style={{ background: c }} />
                {t}
              </span>
            ))}
          </>
        )}
      </div>
    </div>
  );
}
export function Atlas({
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
  legacy,
}) {
  const chart = useMemo(
    () => decodeMap(batch.regional, atlas.regional),
    [atlas, batch],
  );
  const current = r.job.reach?.region;
  const [draft, set] = useState(() =>
    current ? structuredClone(r.job) : selectScene(atlas.sites[0].name, r.job),
  );
  const [error, warn] = useState("");
  const { origin, target } = draft.reach.region;
  const same = current && current.origin.every((x, i) => x === origin[i]);
  const boat = same ? r.f.p.slice(0, 2).map((x, i) => x + origin[i]) : origin;
  const end = target.map((x, i) => x + origin[i]);
  const g = same ? r.f.geography : null;
  const preview = useMemo(() => {
    try {
      return sim.preview({ ...batch, jobs: [draft] });
    } catch (e) {
      return { reason: e.message };
    }
  }, [draft, sim, batch]);
  const decision = preview.decision;
  const distance = preview.regional?.metres;
  const site = at(atlas, draft.reach);
  const to = atlas.sites.find(
    (s) => Math.hypot(s.x - end[0], s.y - end[1]) < 0.01,
  );
  function retarget(next) {
    const job = structuredClone(draft);
    job.reach.region.target = next;
    job.scenario.end = clamp(Math.hypot(...next), 5, 500);
    set(job);
  }
  function choose(abs) {
    retarget(abs.map((x, i) => Number((x - origin[i]).toFixed(3))));
  }
  function launch() {
    try {
      start(draft);
    } catch (e) {
      warn(e.message);
    }
  }
  const activity = g?.regional?.activity;
  return (
    <aside className="panel sheet atlas">
      <header>
        <strong>Hood River Bridge to Lyle Sandbar</strong>
        <button onClick={close}>Close</button>
      </header>
      <div className="atlasBody">
        <div>
          <Chart
            {...{
              atlas,
              chart,
              origin,
              target,
              preview,
              r,
              same,
              choose,
              boat,
            }}
          />
          <StudyTip label="Plan">
            Drag to pan. Pick a point for the destination. The dashed line
            follows the checked outward and reciprocal path. The solid track
            shows the current run.
          </StudyTip>
          <div className="geoStatus">
            <span>
              {same ? "Boat" : "Start"} · {coords(atlas, boat)}
            </span>
            <span>{cellLabel(chart.cell(boat))}</span>
            {activity && (
              <span>
                Tile {activity.tile ?? "…"} · {activity.crossings} crossings
              </span>
            )}
          </div>
          <small>{atlas.credit}</small>
          <StudyTip label="Chart limits">
            Simulation only. Depth bands use chart minima. The guard checks the
            2 m grid and excludes unknown water. The marked fairway is advisory.
            Traffic and operator watch require separate SC-002 review. Imagery,
            relief and bridge heights give no stage or clearance information.
          </StudyTip>
        </div>
        <div className="planning">
          <h3>Geographic preview</h3>
          <label>
            Start site
            <select
              aria-label="Start site"
              value={site.name}
              onChange={(e) => set(selectScene(e.target.value, draft))}
            >
              {atlas.sites.map((s) => (
                <option key={s.id}>{s.name}</option>
              ))}
            </select>
          </label>
          <label>
            Objective
            <select
              aria-label="Destination site"
              value={
                to?.name ??
                (target[0] === 50 && target[1] === 0 ? "local" : "custom")
              }
              onChange={(e) => {
                if (e.target.value === "local") return retarget([50, 0]);
                const stop = atlas.sites.find((s) => s.name === e.target.value);
                choose([stop.x, stop.y]);
              }}
            >
              <option value="local">50 m east</option>
              <option value="custom" disabled>
                Picked on chart
              </option>
              {atlas.sites.map((s) => (
                <option key={s.id} disabled={site.id === s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <div className="geoCourse">
            {["East", "North"].map((label, i) => (
              <label key={label}>
                {label} (m)
                <input
                  aria-label={label + " offset"}
                  type="number"
                  value={target[i]}
                  step="any"
                  onChange={(e) => {
                    const next = target.slice();
                    next[i] = Number(e.target.value);
                    retarget(next);
                  }}
                />
              </label>
            ))}
          </div>
          <small>
            {coords(atlas, end)} · {cellLabel(chart.cell(end))}
          </small>
          <div
            className={preview.permitted ? "admitted" : "withheld"}
            aria-live="polite"
          >
            <strong>
              {preview.permitted
                ? "Guarded simulation available"
                : "Run inhibited"}
            </strong>
            {!preview.permitted && (
              <p>
                {preview.reason ?? reasons[decision?.reason] ?? "Invalid trial"}{" "}
                {preview.regional?.rejection}
              </p>
            )}
            {distance > 0 && (
              <p>
                {distance.toFixed(0)} m one way · {preview.route.length - 1}{" "}
                {preview.route.length === 2 ? "segment" : "segments"}
                <br />
                Out {decision.outward_wh.toFixed(2)} Wh · Return{" "}
                {decision.return_wh.toFixed(2)} Wh
              </p>
            )}
            <small>
              {draft.reach.policy.duration} s horizon · fall allowance{" "}
              {draft.reach.policy.fall} m/h
            </small>
          </div>
          <button
            className="primary"
            disabled={!preview.permitted}
            onClick={launch}
          >
            Run guarded
          </button>
          <StudyTip label="Preview">
            Preview leaves the paused boat in place. A new trial starts at the
            selected site. No mission clearance.
          </StudyTip>
          {error && <p role="alert">{error}</p>}
          {g && (
            <>
              <h3>Onboard guard</h3>
              <p>
                {reasons[g.reason]} ·{" "}
                {g.online ? "Level report" : "Offline floor"} ·{" "}
                {g.stage_m?.toFixed(2)} m<br />
                Keel clearance {g.ukc_m?.toFixed(2)} m · {g.vetoes} vetoes
              </p>
              <button onClick={plot}>Plot navigation</button>
            </>
          )}
          <details open>
            <summary>Comparison fixtures</summary>
            <select
              aria-label="Chart fixture"
              value=""
              onChange={(e) => legacy(structuredClone(reaches[e.target.value]))}
            >
              <option value="" disabled>
                Local BD01 chart…
              </option>
              {Object.keys(reaches)
                .filter((k) => !reaches[k].region)
                .map((k) => (
                  <option key={k}>{k}</option>
                ))}
            </select>
          </details>
          <p>
            BD02 r{atlas.regional.revision} ·{" "}
            {atlas.regional.present.toLocaleString()} populated tiles ·{" "}
            {(atlas.regional.bytes / 1e6).toFixed(2)} MB offline
          </p>
        </div>
      </div>
    </aside>
  );
}
