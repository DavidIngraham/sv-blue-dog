// Pure presentation and public geometry. This module is also bundled in the
// offline River Watch archive, which has no account or station API.
export const $ = (q, root = document) => root.querySelector(q),
  $$ = (q, root = document) => [...root.querySelectorAll(q)],
  utc = (t) =>
    Number.isFinite(t) && Math.abs(t) < 8.64e12
      ? new Date(t * 1000).toISOString().replace("T", " ").slice(0, 19)
      : "Unknown",
  fmt = (x, n = 2) =>
    Number.isFinite(x)
      ? x.toLocaleString("en-US", { maximumFractionDigits: n })
      : "—",
  esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (m) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[m],
    ),
  json = (value) => esc(JSON.stringify(value, null, 2)),
  options = (items, selected) =>
    items
      .map(
        (x) =>
          `<option value="${esc(x)}"${x === selected ? " selected" : ""}>${esc(x)}</option>`,
      )
      .join(""),
  badge = (text, tone = "") =>
    `<span class="badge ${tone}">${esc(text)}</span>`,
  dl = (items) =>
    `<dl>${Object.entries(items)
      .map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v ?? "—")}</dd>`)
      .join("")}</dl>`,
  metric = (name, value, unit = "") =>
    `<div class="metric"><div class="eyebrow">${esc(name)}</div><strong>${esc(value)} <span>${esc(unit)}</span></strong></div>`,
  table = (heads, rows) =>
    `<div class="table-wrap" tabindex="0"><table><thead><tr>${heads.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
export async function sha256(bytes) {
  if (!crypto.subtle)
    throw Error("Package checks require a secure connection or loopback.");
  return [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))]
    .map((v) => v.toString(16).padStart(2, "0"))
    .join("");
}
export function download(name, type, body) {
  const link = document.createElement("a");
  link.download = name;
  link.href = URL.createObjectURL(new Blob([body], { type }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
}
// WGS84 equirectangular frame of the offline NOAA ENC derivative.
export const origin = [-121.4, 45.70625],
  north = (6371008.8 * Math.PI) / 180,
  east = north * Math.cos((origin[1] * Math.PI) / 180);
export function river(events = []) {
  let outside = 0;
  const points = events.flatMap((e) => {
    const p = e.payload,
      x = (p.lon_deg - origin[0]) * east,
      y = (origin[1] - p.lat_deg) * north;
    if (
      p.datum !== "WGS84" ||
      !Number.isFinite(p.lon_deg) ||
      !Number.isFinite(p.lat_deg) ||
      x < -8700 ||
      x > 9900 ||
      y < -3200 ||
      y > 3000
    ) {
      outside++;
      return [];
    }
    return [
      `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="95" fill="#ffcd6f" stroke="#0f3444" stroke-width="33"><title>${esc(e.vessel_id)} · ${utc(e.utc_s)}</title></circle>`,
    ];
  });
  return `<figure><svg class="chart" viewBox="-8700 -3200 18600 6200" role="img" aria-label="Columbia River reach at Hood River, Mosier and Lyle. ${points.length} positions."><image href="${esc(new URL('./river.svg',import.meta.url).href)}" x="-8700" y="-3200" width="18600" height="6200"/><g fill="#15364b" font-weight="650" font-size="420"><text x="-8250" y="-2030">Hood River</text><text x="-300" y="2450">Mosier</text><text x="7700" y="-370">Lyle</text></g><g font-size="320" fill="#285565"><text x="-3800" y="-2020">WASHINGTON</text><text x="-7000" y="2270">OREGON</text><text x="5400" y="2550">2 km</text><path d="M6600 2250v170h2000v-170" fill="none" stroke="#254a57" stroke-width="40"/></g>${points.join("")}</svg><figcaption>NOAA chart extract · WGS84 · ${points.length} ${points.length === 1 ? "location" : "locations"} in view${outside ? ` · ${outside} outside coverage or unlocated` : ""}</figcaption></figure>`;
}
