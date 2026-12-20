// Test the exact transforms used by the operational WebGL renderer. All
// probes are local. No station sessions, fixtures from operators or radio I/O.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import "../../projects/shore/web/pose-geometry.js";
import "../../projects/shore/web/pose.js";
import "./concept/pose-reports.js";

const g = globalThis.poseGeometry,
  { transform, camera } = globalThis.poseView;
const neutral = {
  heading: 90,
  roll: 0,
  pitch: 0,
  wing: 0,
  rudder: 0,
  heave: 0,
};
const near = (a, b, tol = 1e-8) =>
  assert.ok(Math.abs(a - b) < tol, `${a} != ${b}`);
const vector = (a, b) => a.forEach((q, i) => near(q, b[i]));
const difference = (a, b) => a.map((x, i) => x - b[i]);
const half = Math.PI / 2;

test("Same checked CAD payload and WebGL code in station and offline chart", () => {
  const read = (path) =>
    readFileSync(new URL(path, import.meta.url), "utf8").replaceAll(
      "\r\n",
      "\n",
    );
  for (const file of ["pose.js", "pose-geometry.js"])
    assert.ok(
      read("concept/" + file) === read("../../projects/shore/web/" + file),
    );
  assert.equal(g.model, "SC-01-PV2-960");
  assert.equal(g.counts.cell, 144);
  assert.equal(g.counts.wind, 17);
  assert.equal(g.counts.rudder, 17);
  assert.equal(g.mast, 0.105);
  assert.equal(g.helm, -0.52);
});

test("Heading true in ENU, roll starboard down and pitch bow up", () => {
  const east = transform(g, neutral),
    north = transform(g, { ...neutral, heading: 0 });
  const world = (p, v) =>
    difference(p.point("hull", v), p.point("hull", [0, 0, 0]));
  vector(world(east, [1, 0, 0]), [1, 0, 0]);
  vector(world(north, [1, 0, 0]), [0, 1, 0]);
  vector(world(north, [0, 1, 0]), [-1, 0, 0]);
  const roll = transform(g, { ...neutral, roll: half });
  vector(world(roll, [0, -1, 0]), [0, 0, -1]);
  const pitch = transform(g, { ...neutral, pitch: half });
  vector(world(pitch, [1, 0, 0]), [0, 0, 1]);
  const v = camera(300, 200, 0, 0.56, 1);
  for (const p of [north, east]) {
    const projected = v.project(p.point("hull", [1, 0, 0]));
    const centre = v.project(p.point("hull", [0, 0, 0]));
    if (p === north)
      vector(difference(projected, centre), [0, -Math.sin(0.56) * v.px]);
    else vector(difference(projected, centre), [v.px, 0]);
  }
});
test("Body rolls about laden CG and heave moves geometry relative to fixed datum", () => {
  const v = camera(550, 420, -0.41, 0.56, 1);
  const up = transform(g, { ...neutral, heave: 0.05, roll: 0.2, pitch: -0.15 });
  const down = transform(g, {
    ...neutral,
    heave: -0.05,
    roll: 0.2,
    pitch: -0.15,
  });
  vector(up.point("hull", g.cg), [0, 0, g.cg[2] - g.waterline + 0.05]);
  for (const role of ["sail", "hull", "rudder", "wind", "modem", "leak"]) {
    const pt = (p) => p.point(role, [0.16, 0, 0.125]);
    vector(difference(pt(up), pt(down)), [0, 0, 0.1]);
    vector(difference(v.project(pt(up)), v.project(pt(down))), [
      0,
      -0.1 * Math.cos(0.56) * v.px,
    ]);
  }
});

test("Wing, W1G and rotating radio turn independently of steering and hull", () => {
  const face = transform(g, neutral);
  const wing = transform(g, { ...neutral, wing: half });
  const helm = transform(g, { ...neutral, rudder: half });
  for (const role of ["sail", "wind", "shaft", "modem"]) {
    const axis = [g.mast, 0, 0.25],
      tip = [g.mast + 0.09, 0, 0.25];
    vector(wing.point(role, axis), face.point(role, axis));
    vector(
      difference(wing.point(role, tip), wing.point(role, axis)),
      [0, 0.09, 0],
    );
    vector(helm.point(role, tip), face.point(role, tip));
  }
  const axis = [g.helm, 0, -0.25],
    trailing = [g.helm - 0.09, 0, -0.25];
  vector(helm.point("rudder", axis), face.point("rudder", axis));
  vector(
    difference(helm.point("rudder", trailing), helm.point("rudder", axis)),
    [0, -0.09, 0],
  );
  vector(wing.point("rudder", trailing), face.point("rudder", trailing));
  vector(wing.locate("Leak"), face.locate("Leak"));
  assert.notDeepEqual(wing.locate("Cat-M"), face.locate("Cat-M"));
  assert.notDeepEqual(helm.locate("Helm"), face.locate("Helm"));
});

test("No data is distinct from neutral, including absent group and unknown fault", () => {
  for (const change of [
    { valid: false },
    { model: "different hull" },
    { pitch: null },
    { roll: NaN },
    { heading: undefined },
  ]) {
    assert.equal(transform(g, { ...neutral, ...change }), null);
  }
  const pose = transform(g, { ...neutral, wing: null, rudder: null });
  assert.equal(pose.locate("unclassified"), null);
  assert.equal(pose.locate("Helm"), null);
  assert.equal(pose.locate("Cat-M"), null);
  assert.equal(pose.frame("sail"), null);
  assert.equal(pose.frame("wind"), null);
  assert.ok(pose.locate("Leak"));
});

test("All displayed CAD vertices fit the initial framing across retained receipts", () => {
  const groups = g.groups.map(([role, , encoded]) => [
    role,
    new Int16Array(
      Uint8Array.from(atob(encoded), (c) => c.charCodeAt()).buffer,
    ),
  ]);
  const view = camera(216, 154, -0.41, 0.56, 1);
  for (const clip of poseReports) {
    for (const s of clip.samples.slice(7, 37)) {
      const pose = transform(g, {
        heading: 90,
        roll: s.roll,
        pitch: -s.pitch,
        wing: s.sail,
        rudder: -s.rudder,
        heave: s.heave,
      });
      for (const [role, vertices] of groups) {
        const { matrix, offset } = pose.frame(role);
        // Read matrix by column as WebGL does. Use the worst yaw, since the
        // camera stays north referenced after selection or manual reset.
        const at = (i, j) =>
          offset[j] +
          (matrix[0][j] * vertices[i] +
            matrix[1][j] * vertices[i + 1] +
            matrix[2][j] * vertices[i + 2]) /
            g.scale;
        for (let i = 0; i < vertices.length; i += 3) {
          const a = at(i, 0),
            b = at(i, 1),
            c = at(i, 2);
          const radius = Math.hypot(a, b);
          const extent =
            radius * Math.sin(0.56) +
            Math.abs(c - view.focus[2]) * Math.cos(0.56);
          if (radius * view.px >= 108 || extent * view.px >= 77)
            assert.fail(clip.site + " " + s.ms + " " + role);
        }
      }
    }
  }
});
