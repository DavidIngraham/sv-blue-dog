// Regenerate the installed-wing diagnostic from the frozen study, without VSP.
import { readFileSync, writeFileSync } from "node:fs";
const d = JSON.parse(readFileSync(new URL("wing-study.json", import.meta.url)));
const k = d.leader,
  r = d.rows[k],
  h = r.hardware;
const shape = d.options[k].profiles[0].shape;
const panels = d.rows.filter((row) => row.centred);
const pitch = d.refinedRecovery[k].points;
const font = "system-ui, sans-serif",
  ink = "#123346",
  muted = "#445f6a",
  sea = "#007a75",
  rust = "#a33c1c";
let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="688" viewBox="0 0 1080 688" role="img" aria-labelledby="title desc">
<title id="title">Installed wing trial ${k}</title>
<desc id="desc">Wing section and shaft, sealed pitch checks by heel and trim, and the effect of drive speed on navigation and observation coverage.</desc>
<rect width="1080" height="688" fill="#f4f7f5"/><g font-family="${font}">`;
function text(x, y, s, size = 17, color = ink, weight = 400, anchor = "start") {
  svg += `<text x="${x}" y="${y}" font-size="${size}" fill="${color}" font-weight="${weight}" text-anchor="${anchor}">${s}</text>`;
}
function box(x, y, w, h, fill, rx = 7) {
  svg += `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" rx="${rx}"/>`;
}
text(38, 47, "Blue Dog   /   Installed wing trial " + k, 30, ink, 700);
text(
  39,
  80,
  "Forward mast   ·   Sealed wing   ·   Diagnostic simulation",
  18,
  muted,
);
const counts = [
  [panels.length, "installations"],
  [panels.filter((x) => !x.rejected.length).length, "clear initial sizing"],
  [d.shortlist.length, "checked for recovery"],
  [
    d.shortlist.filter((i) => d.recovery[i].passed).length,
    "pass sealed recovery",
  ],
];
counts.forEach(([n, label], i) => {
  const x = 38 + 254 * i;
  box(x, 101, 240, 83, i === 3 ? "#fbe5d9" : "#dfecea");
  text(x + 16, 139, n, 31, i === 3 ? rust : ink, 700);
  text(x + 16, 167, label, 17);
});
box(38, 203, 488, 218, "white");
text(56, 234, "Section at true proportions", 21, ink, 650);
const c = JSON.parse(
  readFileSync(new URL("wing-selection.json", import.meta.url)),
).config;
const chord = Math.sqrt(c.sail / c.aspect);
const X = (u) => 57 + 450 * u,
  Y = (y) => 277 - 450 * y;
const edge = (points, i) =>
  points.map((p) => [X(p[0]), Y(p[i])].join(",")).join(" ");
svg += `<polygon points="${edge(shape, 1)} ${edge([...shape].reverse(), 2)}" fill="#d1eae3" stroke="${sea}" stroke-width="2"/>
<path d="M57 277H507" stroke="${muted}" stroke-dasharray="5 4"/>
<circle cx="${X(h.pivot)}" cy="${Y(h.shaftY)}" r="${(450 * d.inputs.shaftRadiusM) / chord}" stroke="${ink}" fill="white" stroke-width="2"/>
<circle cx="${X(h.pivot)}" cy="${Y(h.shaftY)}" r="3" fill="${ink}"/>`;
text(57, 258, "Aft", 15, muted);
text(507, 258, "Bow", 15, muted, 400, "end");
text(
  57,
  377,
  `Shaft at ${100 * h.pivot}% chord   ·   ${(1000 * r.shaftGapM).toFixed(1)} mm clearance`,
  17,
);
text(
  57,
  403,
  `${h.glass * 1000} g/m² dry glass   ·   ${h.rating} N·m drive`,
  17,
  muted,
);
box(540, 203, 498, 218, "white");
text(560, 234, "Pitch stability by heel and locked trim", 21, ink, 650);
text(561, 263, "Trim", 15, muted);
const heels = [...new Set(pitch.map((p) => p.heel))];
heels.forEach((v, j) =>
  text(660 + 64 * j, 263, v + "°", 15, muted, 400, "middle"),
);
d.inputs.trimsDeg.forEach((angle, i) => {
  text(564, 289 + 27 * i, angle + "°", 15);
  heels.forEach((v, j) => {
    const p = pitch.find((p) => p.trim === angle && p.heel === v);
    let x = 660 + 64 * j,
      y = 284 + 27 * i;
    box(x - 30, y - 12, 60, 24, p.stable ? "#d1eae3" : "#fbe5d9", 3);
    text(
      x,
      y + 5,
      p.stable ? "Stable" : "Fails",
      14,
      p.stable ? sea : rust,
      650,
      "middle",
    );
  });
});
text(
  560,
  402,
  `Restoring roll torque in ${pitch.filter((p) => p.restoringNm > 0).length} of ${pitch.length} poses`,
  16,
  muted,
);
box(38, 437, 1000, 213, "white");
text(57, 471, "Held-out navigation runs", 21, ink, 650);
text(
  1016,
  471,
  `Same ${d.validation[k].navigation.n} cases at both drive speeds`,
  16,
  muted,
  400,
  "end",
);
for (const [i, stage] of ["validation", "slow"].entries()) {
  const m = d[stage][k].navigation;
  const y = 510 + 76 * i;
  text(
    57,
    y + 13,
    (i ? d.options[k].slowRate : h.rate) + " rad/s",
    19,
    ink,
    650,
  );
  for (const [j, metric] of ["finishes", "allCells"].entries()) {
    let top = y + 28 * j;
    text(203, top, j ? "All six cells" : "Finished", 16);
    box(321, top - 15, 615, 18, "#edf1f1", 3);
    box(321, top - 15, (615 * m[metric]) / m.n, 18, j ? "#3d8499" : sea, 3);
    text(1007, top, m[metric], 17, ink, 700, "end");
  }
}
text(
  39,
  675,
  "Cell coverage counts eligible observations. It does not establish water quality or physical recovery.",
  16,
  muted,
);
writeFileSync(
  new URL("wing-comparison.svg", import.meta.url),
  svg + "</g></svg>\n",
);

const station = JSON.parse(
  readFileSync(new URL("wing-stations.json", import.meta.url)),
);
if (station.id !== k) throw Error("Inconsistent pitch trial");
const { pitchDeg, poses } = station.pitchCheck;
svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="688" viewBox="0 0 1080 688" role="img" aria-labelledby="title desc">
<title id="title">Pitch torque near inversion</title>
<desc id="desc">The nearest pitch zero crossings are unstable. With the wing across the hull, stable crossings also exist near vertical.</desc>
<rect width="1080" height="688" fill="#f4f7f5"/><g font-family="${font}">`;
text(38, 47, "Blue Dog   /   Pitch torque near inversion", 30, ink, 700);
text(
  39,
  80,
  `Trial ${k}   ·   Sealed wing   ·   Fixed heel of ±150°   ·   Positive pitch points the bow down`,
  18,
  muted,
);
const colors = [sea, "#3751a0", "#86549c", rust];
text(39, 126, "Wing trim", 17, ink, 650);
d.inputs.trimsDeg.forEach((trim, i) => {
  box(150 + 111 * i, 117, 26, 4, colors[i], 1);
  text(182 + 111 * i, 126, trim + "°", 16, colors[i], 650);
});
text(
  1033,
  126,
  "Solid +150° heel     /     Dashed −150° heel",
  16,
  muted,
  400,
  "end",
);
function chart(index, label, xRange, yRange, xticks, yticks) {
  const left = 93 + index * 510;
  const X = (v) => left + (408 * (v - xRange[0])) / (xRange[1] - xRange[0]);
  const Y = (v) => 506 - (265 * (v - yRange[0])) / (yRange[1] - yRange[0]);
  box(left - 60, 156, 497, 435, "white");
  text(left - 39, 193, label, 21, ink, 650);
  text(left - 39, 222, "Torque (N·m)", 15, muted);
  svg += `<clipPath id="region${index}"><rect x="${left}" y="241" width="408" height="265"/></clipPath>`;
  for (const tick of xticks) {
    box(X(tick), 241, 1, 265, "#dfe7e7", 0);
    text(X(tick), 530, tick + "°", 15, muted, 400, "middle");
  }
  for (const tick of yticks) {
    box(
      left,
      Y(tick),
      408,
      tick === 0 ? 2 : 1,
      tick === 0 ? ink : "#dfe7e7",
      0,
    );
    text(left - 9, Y(tick) + 5, tick, 15, muted, 400, "end");
  }
  text(left + 204, 565, "Pitch angle", 17, ink, 500, "middle");
  svg += `<g clip-path="url(#region${index})">`;
  for (const pose of poses) {
    if (index === 1 && pose.trimDeg % 180 === 0) continue;
    const path = pose.torqueNm
      .map((value, i) => X(pitchDeg[i]).toFixed(2) + "," + Y(value).toFixed(2))
      .join(" ");
    svg += `<polyline points="${path}" stroke="${colors[pose.trimDeg / 90]}" stroke-width="2.6" stroke-dasharray="${pose.heelDeg < 0 ? "6 4" : "none"}" fill="none"/>`;
  }
  svg += "</g>";
}
chart(
  0,
  "All four wing angles",
  [-85, 85],
  [-50, 80],
  [-80, -40, 0, 40, 80],
  [-40, -20, 0, 20, 40, 60, 80],
);
chart(
  1,
  "Near vertical at 90° and 270° trim",
  [-85, -73],
  [-10, 5],
  [-85, -82, -79, -76, -73],
  [-10, -5, 0, 5],
);
text(
  39,
  632,
  "A falling curve at zero torque means a small change in pitch produces an opposing moment.",
  18,
  ink,
  600,
);
text(
  39,
  664,
  "The four falling crossings at −78° to −76° depend on holding roll fixed. Free release remains untested.",
  17,
  muted,
);
writeFileSync(new URL("wing-pitch.svg", import.meta.url), svg + "</g></svg>\n");
