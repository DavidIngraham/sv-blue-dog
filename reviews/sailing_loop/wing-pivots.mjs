// Plot the matched low-camber installation, holding rating, cloth and airfoil fixed.
import { readFileSync, writeFileSync } from "node:fs";
const d = JSON.parse(readFileSync(new URL("wing-study.json", import.meta.url)));
const ref = d.rows[d.controls[0]];
const group = d.pivotGroups.find((ids) =>
  ids.every(
    (i) =>
      d.rows[i].panel === ref.panel &&
      ["glass", "rating"].every(
        (k) => d.rows[i].hardware[k] === ref.hardware[k],
      ),
  ),
);
if (!group) throw Error("Missing matched low-camber installations");
const entries = group.map((i) => ({ ...d.pivots[i], ...d.rows[i] }));
const mid = entries.find((r) => r.hardware.pivot === 0.5);
if (!mid) throw Error("Missing centered installation");
const n = mid.navigation.n;
const main = "#143345",
  muted = "#3f6170",
  dark = "#00736b",
  rust = "#a23f16",
  light = "#d6e8ea";
let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="688" viewBox="0 0 1080 688" role="img" aria-labelledby="title desc">
<title id="title">Shaft position with a reversible cambered wing</title>
<desc id="desc">The same section is tested on mirrored scenarios. Each row changes only the shaft station along its curved mean line.</desc>
<rect width="1080" height="688" fill="#f6f8f6"/><g font-family="system-ui,sans-serif">`;
function label(
  x,
  y,
  v,
  size = 16,
  color = main,
  weight = 450,
  anchor = "start",
) {
  svg += `<text x="${x}" y="${y}" fill="${color}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}">${v}</text>`;
}
function rect(x, y, w, h, fill, r = 4) {
  svg += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
}
function line(x1, y1, x2, y2, color, width = 1) {
  svg += `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="${color}" stroke-width="${width}" />`;
}
label(36, 46, "Where should a reversible wing turn?", 31, main, 700);
label(
  37,
  80,
  `4.8% camber   ·   14.9% thickness   ·   ${1000 * ref.hardware.glass} g/m² dry glass   ·   ${ref.hardware.rating} N·m drive`,
  19,
  muted,
);
rect(32, 103, 1016, 124, "white", 8);
const shape = d.options[ref.id].profiles[0].shape;
const section = (x, y, pivot, port) => {
  const a = [
    [...shape].reverse().map(([u, t]) => [u, t]),
    shape.map(([u, , b]) => [u, b]),
  ].flat();
  const X = (u) => x + 295 * u,
    Y = (v) => y - 295 * v;
  const outline = a.map(([u, v]) => X(u) + "," + Y(v)).join(" ");
  svg += `<polygon points="${outline}" fill="#d5eee7" stroke="${dark}" stroke-width="2"/>`;
  line(X(0.5), y - 17, X(0.5), y + 36, muted);
  svg += `<circle cx="${X(pivot)}" cy="${Y(port)}" r="6.5" stroke="white" stroke-width="1.5" fill="${pivot === 0.5 ? dark : rust}"/>`;
  label(
    x + 147,
    y + 64,
    (100 * pivot).toFixed(0) + "% from aft edge",
    16,
    main,
    600,
    "middle",
  );
};
[0.38, 0.5, 0.62].forEach((fraction, i) => {
  const h = entries.find((e) => e.hardware.pivot === fraction)?.hardware;
  if (h) section(53 + i * 340, 142, fraction, h.shaftY);
});
const cols = [44, 184, 345, 522, 705, 879];
[
  "Shaft",
  "Finishes",
  "All cells",
  "Two directions",
  "Peak demand",
  "Over rating",
].forEach((l, i) => label(cols[i], 268, l, 17, main, 700));
[
  "% chord",
  "of " + n,
  "of " + n,
  "of " + n / 2 + " each",
  "N·m, factored",
  "of " + (d.validation[d.leader].faults.n + n),
].forEach((l, i) => label(cols[i], 291, l, 15, muted));
const width = 100;
entries.forEach((e, i) => {
  const y = 327 + 41 * i;
  const tone = e === mid ? dark : main;
  rect(32, y - 24, 1016, 38, e === mid ? "#d5eee7" : "white", 3);
  label(
    cols[0],
    y,
    Number((e.hardware.pivot * 100).toFixed(2)) + "%",
    18,
    tone,
    700,
  );
  for (const [k, name] of ["finishes", "allCells"].entries()) {
    const x = cols[k + 1],
      v = e.navigation[name];
    rect(x, y - 11, width, 10, light);
    rect(x, y - 11, (v / n) * width, 10, k ? "#3d8499" : dark);
    label(x + 111, y, v, 16, tone, 650);
  }
  label(
    cols[3],
    y,
    e.directions.map((s) => s.finishes).join("  /  "),
    17,
    tone,
    550,
  );
  label(
    cols[4],
    y,
    e.factoredShaft.peakNm.toFixed(3),
    17,
    e.factoredShaft.peakNm > e.hardware.rating ? rust : tone,
    550,
  );
  label(
    cols[5],
    y,
    e.factoredShaft.over,
    17,
    e.factoredShaft.over ? rust : tone,
    650,
  );
});
label(
  38,
  623,
  "The two directions show finishes in original and reflected scenarios. Only the torque columns include faults.",
  16,
  muted,
);
label(
  38,
  655,
  "All cells counts runs with eligible observations in every cell. These simulations do not establish recovery.",
  16,
  muted,
);
writeFileSync(
  new URL("wing-pivots.svg", import.meta.url),
  svg + "</g></svg>\n",
);
