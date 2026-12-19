// Render actual browser section coordinates and check a hypothetical stop offset.
// Run with the output directory of sail airfoil. No controller changes are implied.
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import {
  profile,
  outline,
  dimensions,
} from "../../../projects/sailing/replay/section.mjs";

const dir = process.argv[2];
const read = (name) => readFileSync(join(dir, name));
const { rig, study, search, provenance, selection } = JSON.parse(
  read("sections.json"),
);
const batch = read("batch.json");
if (
  createHash("sha256").update(batch).digest("hex") !==
  provenance.artifacts["batch.json"]
)
  throw Error("Expected the batch that produced this section study");
const { jobs } = JSON.parse(batch);
const deg = (r) => (180 * r) / Math.PI;
const stop = deg(study.stopRad);
const angles = search.flatMap((row) =>
  row.points.map((p) => deg(p.free.trimRad)),
);
if (angles.some((a) => Math.abs(a - 90) > stop))
  throw Error(
    "A best static setting falls outside the hypothetical shifted stops",
  );
const low = Math.min(...angles),
  high = Math.max(...angles);
console.log(angles.length, "best static settings, degrees from bow", low, high);

const ink = "#102f41",
  grey = "#486071",
  sea = "#006e72",
  amber = "#ae4515";
const svg = [
  '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="688" viewBox="0 0 1080 688" font-family="Segoe UI, sans-serif">',
  "<title>Blue Dog wing shapes and trim limits</title>",
  "<desc>Sections shown without vertical exaggeration. More camber moves the fixed pivot outside the wing. All best static trims fit within the same travel centred at 90 degrees.</desc>",
  '<rect width="1080" height="688" fill="#f6f9f9"/>',
];
function label(x, y, s, px = 16, color = ink, w = 400, anchor = "start") {
  svg.push(
    `<text x="${x}" y="${y}" fill="${color}" font-size="${px}" font-weight="${w}" text-anchor="${anchor}">${s}</text>`,
  );
}
function line(a, b, y, color, width = 1, dash = "none") {
  svg.push(
    `<path d="M${a} ${y}H${b}" stroke="${color}" stroke-width="${width}" stroke-dasharray="${dash}"/>`,
  );
}
function dot(x, y, r, color) {
  svg.push(
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="white" stroke-width="1.5"/>`,
  );
}
label(
  34,
  44,
  "Blue Dog   /   How much curve should the wing have?",
  29,
  ink,
  700,
);
label(
  35,
  76,
  "Top view at zero trim   ·   bow right   ·   413 mm chord   ·   equal scales",
  17,
  grey,
);
dot(789, 70, 6, amber);
label(803, 76, "Rotation axis at 62% chord", 17, grey);
label(34, 118, "SECTION", 14, sea, 700);
label(240, 118, "CROSS-SECTION", 14, sea, 700);
label(690, 118, "CAMBER", 14, sea, 700);
label(828, 118, "POSITIVE DRIVE", 14, sea, 700);
label(828, 140, "Current stops, 24 conditions", 14, grey);
const width = 410;
for (const [i, scale] of [
  null,
  ...selection.choices.toSorted((a, b) => a - b),
].entries()) {
  const row = search.find((r) => r.scale === scale);
  const section =
    scale === null ? null : jobs.find((j) => j.section.scale === scale).section;
  const points = profile(section);
  const y = 168 + 82 * i;
  const d = dimensions(points);
  if (
    row &&
    Math.abs(d.camber - row.geometry.camberM / row.geometry.chordM) > 1e-9
  )
    throw Error("Displayed shape does not match study");
  const path = outline(points)
    .map(([u, v]) =>
      [240 + width * u, y - width * v].map((f) => f.toFixed(2)).join(","),
    )
    .join(" ");
  label(
    34,
    y + 4,
    scale === null ? "Symmetric proxy" : "CAD ×" + scale.toFixed(1),
    19,
    ink,
    600,
  );
  label(34, y + 27, (100 * d.thickness).toFixed(1) + "% thick", 15, grey);
  svg.push(
    `<polygon points="${path}" fill="${row ? "#b2e6df" : "#dce5e9"}" stroke="${row ? sea : grey}" stroke-width="2"/>`,
  );
  line(240, 650, y, grey, 1, "4 4");
  dot(240 + width * rig.pivot, y, 6, amber);
  label(690, y + 10, (d.camber * 100).toFixed(1) + "%", 20, ink, 600);
  if (row) {
    line(828, 980, y + 4, "#dce5e9", 12);
    line(
      828,
      828 + (152 * row.limited.positive) / row.limited.cases,
      y + 4,
      sea,
      12,
    );
    label(995, y + 10, row.limited.positive + "/24", 17, ink, 600);
  } else label(828, y + 10, "No CAD polar", 16, grey);
}
line(34, 1046, 512, "#b0c8c8");
label(34, 548, "Where the best trims fall", 22, ink, 700);
label(
  432,
  547,
  "Dots mark best settings without stops, " +
    low.toFixed(0) +
    "° to " +
    high.toFixed(0) +
    "° from the bow",
  16,
  grey,
);
const x = (a) => 345 + (a + 90) * 2.45;
for (const [centre, y, s] of [
  [0, 584, "Current range"],
  [90, 625, "Hypothesis  ·  same travel"],
]) {
  label(34, y + 6, s, 17, ink, 600);
  line(x(-90), x(180), y, "#dce5e9", 3);
  line(x(centre - stop), x(centre + stop), y, "#95cfc7", 13);
  for (const a of new Set(angles.map((a) => Math.round(a * 1000) / 1000)))
    dot(x(a), y, 7, Math.abs(a - centre) <= stop ? sea : amber);
}
for (const a of [-90, -45, 0, 45, 90, 135, 180])
  label(x(a), 665, a + "°", 15, grey, 500, "middle");
svg.push("</svg>");
writeFileSync(join(dir, "section-comparison.svg"), svg.join("\n") + "\n");
