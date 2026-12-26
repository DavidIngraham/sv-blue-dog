// Offline checks for the mesh and the direct coefficient replay. Run with
// node --test projects/simulation/replay/surface.test.mjs.
import assert from "node:assert/strict";
import test from "node:test";
import { elevation, meshField, verify } from "./surface.mjs";

const mode = { a: 0.03, k: [1.5, 2, 0], phase: 0.83, omega: 4.7 };
const packet = {
  focus: [10.2, 0, 0],
  velocity: [0.6, 0.8, 0],
  radius: 4,
  at: 12,
};
const wave = { ...mode, packet };

test("an explicit packet passes once and leaves the archived carriers alone", () => {
  const waves = [wave];
  for (const t of [0, 8, 16, 24, 300]) {
    assert.equal(elevation(waves, 10.2, 0, t * 1e9), 0);
  }
  assert.equal(elevation(waves, 10.2, 4.1, 12e9), 0);
  const center = elevation([mode], 10.2, 0, 12e9);
  assert.equal(elevation(waves, 10.2, 0, 12e9), center);
  assert.notEqual(elevation([mode], 10.2, 0, 24e9), 0);
  const eta = elevation([mode], 10.2, 0, 14e9) * (1 - 2 ** 2 / 4 ** 2) ** 4;
  const trace = {
    schema: 1,
    world: { waves },
    frames: [{ p: [10.2, 0, 0], ns: 14e9, eta }],
  };
  assert.ok(verify(trace, 1e-12) < 1e-12);
  trace.frames[0].ns += 50000000;
  assert.throws(() => verify(trace, 1e-12), /Surface realization mismatch/);
});

test("packet envelope gradients and phase slopes match off-axis mesh samples", () => {
  const mesh = meshField(24);
  const p = [10.7, -0.4, 0.02];
  const h = 1e-5;
  for (const waves of [[wave], [mode, wave]]) {
    for (const ns of [0, 9810000000, 12e9, 13400000000, 32e9]) {
      const at = (x, y) => elevation(waves, x, y, ns);
      const eta = at(p[0], p[1]);
      assert.ok(mesh.update(waves, { p, ns, eta }, 1.1, true) < 1e-7);
      for (const [i, j] of [
        [0, 0],
        [-7, 3],
        [12, 5],
        [15, 1],
        [-2, -11],
      ]) {
        const k = (24 + j) * mesh.n + 24 + i;
        const x = p[0] + mesh.positions[3 * k];
        const y = p[1] + mesh.positions[3 * k + 1];
        const dx = (at(x + h, y) - at(x - h, y)) / (2 * h);
        const dy = (at(x, y + h) - at(x, y - h)) / (2 * h);
        assert.ok(Math.abs(at(x, y) - mesh.positions[3 * k + 2]) < 1e-7);
        assert.ok(Math.abs(dx - mesh.slopes[2 * k]) < 1e-7);
        assert.ok(Math.abs(dy - mesh.slopes[2 * k + 1]) < 1e-7);
      }
    }
  }
});
