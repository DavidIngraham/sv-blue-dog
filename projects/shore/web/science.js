// Numeric products are discovered from observations, keyed by name AND unit.
// Preserve the full record on download, with UTC and original identities.
import {
  esc,
  fmt,
  utc,
  metric,
  options,
  river,
  table,
  download,
} from "./display.js";

export function measurements(event) {
  const p = event.payload;
  const rows = Array.isArray(p.measurements)
    ? p.measurements.filter(
        (m) =>
          m &&
          typeof m.name === "string" &&
          typeof m.unit === "string" &&
          Number.isFinite(m.value),
      )
    : [];
  if (
    Number.isFinite(p.wind_mps) &&
    !rows.some((m) => m.name === "wind_speed" && m.unit === "m/s")
  )
    rows.push({ name: "wind_speed", unit: "m/s", value: p.wind_mps });
  return rows;
}
const seriesKey = (m) => JSON.stringify([m.name, m.unit]);
const label = (key) => JSON.parse(key).join(" · ");
function plot(points, series) {
  if (!points.length)
    return `<div class="empty">No observations match this selection.</div>`;
  const first = points[0].utc_s,
    last = points.at(-1).utc_s;
  let ymin = Infinity,
    ymax = -Infinity;
  for (const p of points) {
    ymin = Math.min(ymin, p.value);
    ymax = Math.max(ymax, p.value);
  }
  if (ymin === ymax) {
    const d = Math.max(1, Math.abs(ymax) * 0.05);
    ymin -= d;
    ymax += d;
  }
  const dots = points.map((p) => {
    const x =
      first === last ? 281 : 80 + (417 * (p.utc_s - first)) / (last - first);
    const y = 148 - (127 * (p.value - ymin)) / (ymax - ymin);
    return `<circle cx="${x}" cy="${y}" r="4.6" fill="#00766a" stroke="#e0fbf3" stroke-width="1.4"><title>${esc(p.vessel_id)} · ${utc(p.utc_s)} · ${fmt(p.value, 6)} ${esc(p.unit)}</title></circle>`;
  });
  return `<figure class="plot"><svg viewBox="0 0 515 194" role="img" aria-label="${esc(series)}, ${points.length} observations"><g class="axis">${[0, 1, 2].map((i) => `<path d="M77 ${21 + i * 63.5}h424" stroke="#d6e1e6"/><text x="68" y="${26 + i * 63.5}" text-anchor="end">${fmt(ymax - ((ymax - ymin) * i) / 2, 4)}</text>`).join("")}<text x="77" y="180">${utc(first).slice(5)}</text>${first === last ? "" : `<text x="501" text-anchor="end" y="180">${utc(last).slice(5)}</text>`}</g>${dots.join("")}</svg><figcaption>Sample time in UTC · Each point is one recorded value.</figcaption></figure>`;
}
export function csv(data) {
  const fields = [
    "utc_s",
    "vessel_id",
    "schema",
    "product_id",
    "name",
    "value",
    "unit",
    "uncertainty",
    "datum",
    "lat_deg",
    "lon_deg",
    "depth_m",
    "sample_valid",
  ];
  function cell(x) {
    if (typeof x === "number") return String(x);
    let s = String(x ?? "");
    if (/^[\s]*[=+\-@]/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"', '""') + '"';
  }
  return (
    [
      fields.join(","),
      ...data.map((row) =>
        fields.map((k) => cell(row[k] ?? row.payload[k])).join(","),
      ),
    ].join("\r\n") + "\r\n"
  );
}
export function science(root, events, empty, { compact = false } = {}) {
  const $ = (selector) => root.querySelector(selector);
  const rows = events
    .filter((e) => e.kind === "science")
    .flatMap((e) =>
      measurements(e).map((m) => ({
        ...e,
        name: m.name,
        unit: m.unit,
        value: m.value,
        uncertainty: m.uncertainty,
      })),
    )
    .sort((a, b) => a.utc_s - b.utc_s || a.id - b.id);
  const vessels = [...new Set(rows.map((r) => r.vessel_id))].sort();
  const names = [...new Set(rows.map(seriesKey))].sort();
  if (!names.length) {
    if (compact) {
      root.textContent = empty;
      return;
    }
    root.innerHTML = `<section class="panel columns wide"><div><div class="eyebrow">Hood River to Lyle</div><h2>${esc(empty)}</h2><p class="muted">Measurements will appear here with collection time, units and location as they become available.</p></div>${river()}</section>`;
    return;
  }
  root.innerHTML = `<section class="panel"><div class="filters"><label class="wide">Measurement<select id="quantity">${names.map((k) => `<option value="${esc(k)}">${esc(label(k))}</option>`).join("")}</select></label><label>Vessel<select id="science-boat"><option value="">All vessels</option>${options(vessels)}</select></label><label>From UTC<input type="date" id="from"></label><label>Through UTC<input type="date" id="through"></label></div></section><div id="series"></div>`;
  function show() {
    const choice = $("#quantity").value;
    const vessel = $("#science-boat").value;
    const lo = $("#from").valueAsNumber / 1000,
      hi = $("#through").valueAsNumber / 1000 + 86400;
    const data = rows.filter(
      (r) =>
        seriesKey(r) === choice &&
        (!vessel || r.vessel_id === vessel) &&
        !(r.utc_s < lo || r.utc_s >= hi),
    );
    const latest = data.at(-1);
    const count = data.length;
    const values = data.map((r) => r.value);
    const mean = values.reduce((a, b) => a + b, 0) / count;
    $("#series").innerHTML =
      `<div class="columns"><section class="card"><h2 class="wrap">${esc(label(choice))}</h2><div class="metrics">${metric("Records", fmt(count, 0))}${metric("Latest", fmt(latest?.value, 4))}${metric("Mean", fmt(mean, 4))}</div>${plot(data, label(choice))}</section>
    ${compact ? "" : `<section class="card"><h2>Sample locations</h2>${river(data)}<hr><div class="eyebrow">Latest sample</div><time>${utc(latest?.utc_s)} UTC</time></section>`}</div>
    <section class="panel"><div class="box-title"><h2>Observation records</h2><div class="row"><button id="csv" ${count ? "" : "disabled"}>Download CSV</button><button id="records" class="ghost" ${count ? "" : "disabled"}>Download JSON</button></div></div>
    <div id="observation-table"></div><button class="ghost" id="more" hidden>Show more</button></section>`;
    let limit = 100;
    function render() {
      $("#observation-table").innerHTML = table(
        [
          "Sample UTC",
          "Vessel",
          "Value",
          "Unit",
          "Uncertainty",
          "Product",
          "Latitude",
          "Longitude",
          "Depth (m)",
          "Schema",
        ],
        data
          .slice(-limit)
          .reverse()
          .map(
            (r) =>
              `<tr><td>${utc(r.utc_s)}</td><td>${esc(r.vessel_id)}</td><td>${fmt(r.value, 6)}</td><td>${esc(r.unit)}</td><td>${fmt(r.uncertainty, 5)}</td><td>${esc(r.payload.product_id)}</td><td>${fmt(r.payload.lat_deg, 6)}</td><td>${fmt(r.payload.lon_deg, 6)}</td><td>${fmt(r.payload.depth_m, 3)}</td><td>${esc(r.schema)}</td></tr>`,
          ),
      );
      $("#more").hidden = limit >= count;
    }
    $("#more").onclick = () => {
      limit += 100;
      render();
    };
    render();
    $("#csv").onclick = () =>
      download(
        "blue-dog-observations.csv",
        "text/csv;charset=utf-8",
        csv(data),
      );
    $("#records").onclick = () =>
      download(
        "blue-dog-observations.json",
        "application/json",
        JSON.stringify(
          events.filter((e) => data.some((r) => r.id === e.id)),
          null,
          2,
        ),
      );
  }
  root.onchange = show;
  show();
}
