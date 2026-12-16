// Rebuild the static review figure from the retained study, without a browser.
import { readFileSync, writeFileSync } from "node:fs";
const local = (file) => new URL(file, import.meta.url);
const d = JSON.parse(readFileSync(local("upwind-study.json")));
const dark = "#143546",
  gray = "#4c6570",
  teal = "#00756c",
  gold = "#a64f10";
const svg = [
  '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="768" viewBox="0 0 1080 768" role="img" aria-labelledby="title desc">',
  '<title id="title">Loaded wing speed, completion and battery demand</title>',
  '<desc id="desc">Upwind finish rates for a reversible crescent, including the comparison control. A second chart separates equipment demand from solar harvest and panel shading.</desc>',
  '<rect width="1080" height="768" fill="#f8f7f3"/>',
  '<g font-family="Segoe UI, sans-serif">',
];
const text = (
  x,
  y,
  s,
  size = 16,
  fill = dark,
  weight = 400,
  anchor = "start",
) =>
  svg.push(
    `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${weight}" text-anchor="${anchor}">${s}</text>`,
  );
function line(x, y, u, v, stroke, width = 1, dash = "none") {
  svg.push(
    `<path d="M${x} ${y}L${u} ${v}" stroke="${stroke}" stroke-width="${width}" stroke-dasharray="${dash}"/>`,
  );
}
function dot(x, y, stroke, r = 5, fill = stroke) {
  svg.push(
    `<circle cx="${x}" cy="${y}" r="${r}" stroke="${stroke}" stroke-width="2" fill="${fill}"/>`,
  );
}
const X = (v) => 102 + (875 * (v - 0.25)) / 1.35,
  Y = (v) => 384 - 260 * v;
const pct = (m) => m.finishes / m.n;
const selected = JSON.parse(readFileSync(local("upwind-followup.json"))).rate;
const m = d.validation["upwind-" + selected].beat;
text(44, 48, "How fast must the wing turn?", 32, dark, 700);
text(46, 80, "Upwind finishes  ·  55 m reach", 18, gray);
dot(398, 74, gray, 4, "white");
text(412, 80, "Screen (48)", 16, gray);
dot(554, 74, teal);
text(568, 80, "Validation (" + m.n + ")", 16, teal, 600);
dot(760, 74, gold);
text(774, 80, "Earlier controller (" + m.n + ")", 16, gold, 600);
for (const v of [0, 0.25, 0.5, 0.75, 0.9, 1]) {
  line(
    97,
    Y(v),
    997,
    Y(v),
    v === 0.9 ? gold : "#c9d5d7",
    1,
    v === 0.9 ? "6 5" : "none",
  );
  text(82, Y(v) + 5, 100 * v + "%", 15, v === 0.9 ? gold : gray, 500, "end");
}
for (const v of [0.25, 0.4, 0.5, 0.6, 0.7, 0.85, 1, 1.15, 1.3, 1.45, 1.6]) {
  line(X(v), 384, X(v), 390, gray);
  text(X(v), 411, v.toFixed(2), 15, gray, 400, "middle");
}
text(540, 442, "Loaded shaft speed (rad/s)", 17, dark, 600, "middle");
const screen = Object.entries(d.screen).sort((a, b) => a[0] - b[0]);
for (let i = 1; i < screen.length; i++) {
  const [r, a] = screen[i - 1],
    [s, b] = screen[i];
  line(X(r), Y(pct(a)), X(s), Y(pct(b)), "#a3b3b9", 2);
}
for (const [r, v] of screen) dot(X(r), Y(pct(v)), gray, 4, "white");
for (const [key, v] of Object.entries(d.validation)) {
  const [policy, r] = key.split("-");
  dot(
    X(r),
    Y(pct(v.beat)),
    policy === "line" ? gold : teal,
    policy === "line" ? 7 : 4.5,
  );
}
dot(X(selected), Y(pct(m)), teal, 10, "none");
line(X(selected) + 11, Y(pct(m)) + 10, X(selected) + 47, 222, teal, 1.8);
text(X(selected) + 52, 234, selected.toFixed(2) + " rad/s", 21, teal, 700);
text(X(selected) + 52, 272, m.finishes + " / " + m.n + " finishes", 16, teal);
const quick = d.validation["upwind-1.45"].beat;
dot(X(1.45), Y(pct(quick)), teal, 10, "none");
line(X(1.45) - 11, Y(pct(quick)) + 10, X(1.45) - 75, 222, teal, 1.8);
text(X(1.45) - 80, 234, "1.45 rad/s", 21, teal, 700, "end");
text(
  X(1.45) - 80,
  272,
  quick.finishes + " / " + quick.n + " finishes",
  16,
  teal,
  400,
  "end",
);
line(46, 464, 1034, 464, "#b7c9cd");
text(46, 506, "Upwind loads", 24, dark, 700);
text(
  46,
  535,
  selected.toFixed(2) + " rad/s  ·  no panels  ·  time-weighted W",
  16,
  gray,
);
const w = m.watts;
for (const [i, [k, v]] of [
  ["Payload", w.payload],
  ["Perception I/O", w.perception],
  ["Compute", w.compute],
  ["Services + hold floor", w.services + w.safety_floor],
  ["Wing + rudder", w.wing + w.rudder],
].entries()) {
  const y = 566 + 29 * i;
  text(46, y, k);
  line(221, y - 6, 221 + v * 20, y - 6, i === 4 ? gold : teal, 13);
  text(470, y, v.toFixed(2), 16, dark, 600, "end");
}
text(
  46,
  732,
  w.bus.toFixed(2) + " W bus  ·  " + w.battery.toFixed(2) + " W battery draw",
  18,
  dark,
  600,
);
text(550, 506, "What the deck panels supply", 24, dark, 700);
text(
  550,
  535,
  d.paired + " mixed routes at 0.55 rad/s  ·  0.05 m²  ·  600 W/m²",
  16,
  gray,
);
const sun = d.light.south.watts;
for (const [i, [label, v]] of [
  ["45° sun", sun],
  ["12° sun", d.light.low.watts],
  ["Night", d.light.night.watts],
].entries()) {
  const y = 576 + i * 40;
  text(550, y, label);
  line(650, y - 6, 650 + v.unshaded * 69, y - 6, "#eaa46d", 18);
  line(650, y - 6, 650 + v.solar * 69, y - 6, teal, 18);
  text(1020, y, v.solar.toFixed(2) + " W", 17, dark, 600, "end");
}
text(550, 695, "Delivered", 16, teal, 600);
text(639, 695, "Shadow loss", 16, gold, 600);
text(
  550,
  732,
  "At 45° the wing and mast block " +
    (100 * (1 - sun.solar / sun.unshaded)).toFixed(1) +
    "% of potential yield.",
  17,
  dark,
  600,
);
svg.push("</g></svg>");
writeFileSync(local("upwind-comparison.svg"), svg.join("\n") + "\n");

// Optional paired trace panel. Inputs are the three native voyage folders.
if (process.argv.length === 5) {
  const runs = process.argv
    .slice(2)
    .map((folder) => JSON.parse(readFileSync(folder + "/results.json"))[0]);
  const [slow, fast, high] = runs;
  if (
    slow.job.seed !== fast.job.seed ||
    slow.job.section.installation.rate !== 0.25 ||
    fast.job.section.installation.rate !== selected ||
    !slow.trace ||
    !fast.trace ||
    !high.trace ||
    high.job.seed !== slow.job.seed ||
    high.job.section.installation.rate !== 1.45
  )
    throw Error("Expected three paired native runs at 0.25, 0.60 and 1.45");
  svg.length = 0;
  svg.push(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="768" viewBox="0 0 1080 768" role="img"><title>First tack at three loaded speeds</title><rect width="1080" height="768" fill="#f8f7f3"/><g font-family="Segoe UI, sans-serif">',
  );
  text(45, 48, "The first tack", 32, dark, 700);
  text(45, 82, "Same wind, current, waves and sensor errors", 18, gray);
  const colors = [gold, teal, "#4659ac"];
  for (const [j, row] of runs.entries()) {
    const start = 497 + 185 * j;
    line(start, 74, start + 35, 74, colors[j], 4);
    text(
      start + 47,
      80,
      row.job.section.installation.rate.toFixed(2) + " rad/s",
      18,
      colors[j],
      600,
    );
  }
  const x = (t) => 119 + (t - 14) * 55;
  const panels = [
    ["Wing encoder (rad)", (f) => f.encoder, [-1, 0, 1], 1.4],
    [
      "Hull heading (deg from east)",
      (f) => (180 * f.yaw) / Math.PI,
      [-150, -75, 0, 75],
      175,
    ],
    [
      "Forward speed through water (m/s)",
      (f) => f.water_relative_flu[0],
      [-0.5, 0, 0.5, 1],
      1.05,
    ],
  ];
  for (const [i, [title, value, ticks, limit]] of panels.entries()) {
    const center = 193 + 188 * i;
    const y = (v) => center - (69 * v) / limit;
    text(45, center - 76, title, 17, dark, 600);
    for (const v of ticks) {
      line(x(14), y(v), x(30), y(v), v === 0 ? "#90a8b1" : "#d1dce0", 1);
      text(93, y(v) + 5, v.toString(), 15, gray, 500, "end");
    }
    for (let t = 14; t <= 30; t += 2) {
      line(x(t), y(limit), x(t), y(-limit), "#dfe4e6");
      if (i === 2) text(x(t), 666, t, 16, gray, 400, "middle");
    }
    for (const [j, row] of runs.entries()) {
      const points = row.trace.frames
        .filter((f) => f.ns >= 14e9 && f.ns <= 30e9)
        .map((f) => x(f.ns / 1e9).toFixed(1) + "," + y(value(f)).toFixed(2))
        .join(" ");
      svg.push(
        `<polyline fill="none" stroke="${colors[j]}" stroke-width="3.5" points="${points}"/>`,
      );
    }
  }
  text(553, 695, "Seconds from launch", 17, dark, 600, "middle");
  text(
    46,
    738,
    "At 1.45 rad/s the boat keeps moving forward. At 0.60 it recovers after sliding backwards. At 0.25 it fails to settle.",
    17,
    dark,
  );
  svg.push("</g></svg>");
  writeFileSync(local("upwind-turn.svg"), svg.join("\n") + "\n");
}
