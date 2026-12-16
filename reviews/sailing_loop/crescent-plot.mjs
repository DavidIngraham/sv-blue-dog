// Plot the measured cohort and illustrate the steady 60 degree command in hull axes.
// Run after retaining the selection and study. No solver or browser required.
import { readFileSync, writeFileSync } from "node:fs";
const read = (name) => JSON.parse(readFileSync(new URL(name, import.meta.url)));
const d = read("crescent-study.json"),
  pick = read("crescent-selection.json");
if (pick.id !== d.leader || pick.panelHash !== d.panelHash)
  throw Error("Selection mismatch");
const { shape, installation: h } = pick.option.profiles[0];
const ink = "#143546",
  gray = "#476574",
  green = "#00746b",
  gold = "#bd6112",
  blue = "#345bb4";
let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="764" viewBox="0 0 1080 764" role="img" aria-labelledby="title desc">
<title id="title">Reversible crescent, trial ${pick.id}</title>
<desc id="desc">Mirrored bearings present opposite ends of the same cambered wing. A comparison below uses paired simulated runs.</desc>
<rect width="1080" height="764" fill="#f2f6f5"/><g font-family="system-ui,sans-serif">`;
function label(x, y, s, z = 16, c = ink, w = 440, a = "start") {
  svg += `<text x="${x}" y="${y}" text-anchor="${a}" font-size="${z}" fill="${c}" font-weight="${w}">${s}</text>`;
}
function box(x, y, w, l, c, r = 8) {
  svg += `<rect x="${x}" y="${y}" width="${w}" height="${l}" fill="${c}" rx="${r}"/>`;
}
function dot(x, y, r, c) {
  svg += `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="white" stroke-width="2"/>`;
}
label(34, 47, "Blue Dog   /   One wing, two leading edges", 30, ink, 700);
label(
  35,
  80,
  "Plan view   ·   Bow right   ·   50% shaft   ·   Steady trim at opposite 60° apparent wind bearings",
  18,
  gray,
);
for (const sign of [1, -1]) {
  const left = sign > 0 ? 34 : 550,
    cx = left + 154,
    cy = 223;
  box(left, 102, 496, 246, "white");
  const phi = sign * (Math.PI / 3 - 0.115) + (sign > 0 ? 0 : Math.PI);
  const p = ([u, y]) => [
    cx + 226 * ((u - h.pivot) * Math.cos(phi) - (y - h.shaftY) * Math.sin(phi)),
    cy - 226 * ((u - h.pivot) * Math.sin(phi) + (y - h.shaftY) * Math.cos(phi)),
  ];
  const points = [
    ...shape.map(([x, y]) => p([x, y])),
    ...[...shape].reverse().map(([x, , y]) => p([x, y])),
  ];
  svg += `<path d="M${left + 24} ${cy}h260" stroke="#a6b9c0" stroke-dasharray="4 5"/><polygon points="${points.map((p) => p.join(",")).join(" ")}" fill="#d2eee5" stroke="${green}" stroke-width="2"/>`;
  dot(...p([0, 0]), 7, blue);
  dot(...p([1, 0]), 7, gold);
  dot(cx, cy, 8, ink);
  const y = sign > 0 ? 143 : 304;
  svg += `<g transform="translate(${left + 89} ${y}) rotate(${sign * 120})"><path d="M0 0h72" stroke="${gray}" stroke-width="3"/><path d="M82 0L65 -7V7Z" fill="${gray}"/></g>`;
  label(
    left + 273,
    177,
    sign > 0 ? "Wind from port" : "Wind from starboard",
    18,
    gray,
    600,
  );
  label(
    left + 273,
    222,
    sign > 0 ? "Edge 1 leads" : "Edge 0 leads",
    26,
    sign > 0 ? gold : blue,
    750,
  );
  label(left + 273, 255, "Shaft " + (sign > 0 ? "−" : "+") + "36.6°", 18);
  label(left + 273, 287, "Incidence +6.6°", 18);
}
box(34, 364, 1012, 350, "white");
label(57, 402, "Paired simulation   /   Trial " + pick.id, 22, ink, 680);
label(58, 435, "Matched wing and drive, same river conditions", 16, gray);
label(800, 436, "Longitudinal", 17, gray, 650, "end");
label(1017, 436, "Edge exchange", 17, green, 680, "end");
const metrics = (stage) => {
  const m = d[stage][pick.id],
    n = m.navigation,
    e = n.edges;
  return [
    e.correct.toLocaleString("en-US") +
      " / " +
      e.eligible.toLocaleString("en-US"),
    e.exchanged + " / " + e.changes,
    n.finishes + " / " + n.n,
    n.allCells + " / " + n.n,
    n.requests + " / " + n.n,
    m.factoredShaft.over + " / " + (n.n + m.faults.n),
    ((100 * m.counts.supported) / m.counts.ticks).toFixed(1) + "%",
  ];
};
const a = metrics("longitudinal"),
  b = metrics("validation");
[
  "Correct edge on eligible navigation ticks",
  "Confirmed wind-side changes with both edges correct",
  "Routes finished",
  "All six cells sampled",
  "Navigation retrieval requests",
  "Factored torque above rating, including faults",
  "Logged samples within aerodynamic limits",
].forEach((s, i) => {
  const y = 475 + 34 * i;
  if (i % 2 === 0) box(47, y - 23, 982, 33, "#eef5f3", 3);
  label(58, y, s, 16);
  label(800, y, a[i], 17, gray, 550, "end");
  label(1017, y, b[i], 17, green, 680, "end");
});
label(
  35,
  745,
  "Commands are relative to a transverse neutral. The shaft is black. The static poses above illustrate the control law.",
  16,
  gray,
);
writeFileSync(
  new URL("crescent-comparison.svg", import.meta.url),
  svg + "</g></svg>\n",
);
