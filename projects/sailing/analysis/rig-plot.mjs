// Render the fixed-appendage subset of the archived development set.
// X is in cm, positive forward. Every point uses all six model brackets.
import { readFileSync, writeFileSync } from "node:fs";
const file = (name) => new URL(name, import.meta.url);
const { grid, scores } = JSON.parse(
  readFileSync(file("rig-study.json"), "utf8"),
);
const ref = grid.reference;
const keys = Object.keys(scores.challenge)
  .filter(
    (k) =>
      k !== "reference" &&
      ["arm", "keelX", "pivot"].every(
        (n) => Math.abs(grid[k][n] - ref[n]) < 1e-10,
      ),
  )
  .sort((a, b) => grid[a].mast - grid[b].mast);
if (
  keys.length !== 11 ||
  [...keys, "reference"].some((k) => scores.challenge[k].n !== 168)
)
  throw Error("Expected 11 stations and 168 trials per station");
const teal = "#006d70",
  navy = "#112f41",
  gold = "#b64918",
  gray = "#526775";
const svg = [
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1020 636" width="1020" height="636" font-family="Segoe UI, sans-serif">',
  "<title>Moving only the mast on NR-01</title>",
  "<desc>Runs completed peak forward of centre, while high rudder demand is lowest near midships. The sweep keeps the rudder, pivot and keel fixed.</desc>",
  '<rect width="1020" height="636" fill="#f8faf8"/>',
];
function label(
  x,
  y,
  msg,
  size = 16,
  col = navy,
  weight = 400,
  anchor = "start",
) {
  svg.push(
    `<text x="${x}" y="${y}" fill="${col}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}">${msg}</text>`,
  );
}
function line(x1, y1, x2, y2, color, width = 1, dash = "") {
  svg.push(
    `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}" stroke-dasharray="${dash}"/>`,
  );
}
function x(k) {
  return 98 + (Math.round(grid[k].mast * 10000) / 100) * 14 + 336;
}
label(
  42,
  39,
  "SV BLUE DOG    /    RIG STUDY    /    DEVELOPMENT CASES",
  14,
  teal,
  700,
);
label(
  42,
  82,
  "Moving the mast changes how hard the rudder works",
  30,
  navy,
  650,
);
label(
  42,
  115,
  "Fixed keel, pivot and rudder   ·   168 runs per position   ·   Original NR-01 station in orange",
  18,
  gray,
);
line(x(keys[4]), 166, x(keys[4]), 528, "#9dadaf", 1.5, "4 5");
label(434, 155, "Midships", 15, gray, 600, "middle");
for (const [bottom, title, field, scale, limit, step] of [
  [306, "Finishes", "finishes", 1, 168, 84],
  [528, "High rudder angle (%)", "highFraction", 100, 40, 20],
]) {
  label(43, bottom - 154, title, 17, navy, 650);
  const y = (v) => bottom - (v / limit) * 131;
  for (let v = 0; v <= limit; v += step) {
    line(88, y(v), 965, y(v), "#cddada");
    label(77, y(v) + 5, v, 15, gray, 500, "end");
  }
  const value = (k) => scores.challenge[k][field] * scale;
  for (let i = 1; i < keys.length; i++) {
    line(
      x(keys[i - 1]),
      y(value(keys[i - 1])),
      x(keys[i]),
      y(value(keys[i])),
      teal,
      3,
    );
  }
  for (const k of [...keys, "reference"]) {
    const a = x(k),
      b = y(value(k)),
      original = k === "reference",
      col = original ? gold : teal;
    svg.push(
      `<circle cx="${a}" cy="${b}" r="${original ? 6 : 5}" fill="${col}" stroke="#f8faf8" stroke-width="1.5"/>`,
    );
    label(
      a + (original ? 19 : 0),
      b + (original ? 21 : -12),
      value(k).toFixed(scale === 1 ? 0 : 1),
      15,
      col,
      650,
      "middle",
    );
    if (bottom === 528 && !original)
      label(a, 554, Math.round(grid[k].mast * 100), 16, gray, 550, "middle");
  }
}
label(
  520,
  585,
  "Mast position in cm from midships  ·  aft to forward",
  17,
  navy,
  600,
  "middle",
);
label(
  42,
  617,
  "High angle means at least 0.45 rad at an enabled control update. Counts combine mirrored starts and model brackets.",
  15,
  gray,
);
svg.push("</svg>");
writeFileSync(file("rig-sweep.svg"), svg.join("\n") + "\n");
