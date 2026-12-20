// Offline 3DEP relief, registered NAIP imagery and NOAA bridge axis. Metres
// east/north/up, with the local pool as a visual zero only. The pilot and
// physical scorer consume chart bytes in Rust, never this rendering.
import * as T from "three";

export function decode(text) {
  const bytes = atob(text),
    result = new Uint8Array(bytes.length);
  for (let i = 0; i < bytes.length; i++) result[i] = bytes.charCodeAt(i);
  return result.buffer;
}
export function at(atlas, chart) {
  if (!atlas || !chart) return null;
  if (chart.region) {
    const [x, y] = chart.region.origin;
    const site = atlas.sites.find((s) => Math.hypot(x - s.x, y - s.y) < 0.05);
    return { ...site, x, y, eastScale: 1 };
  }
  return chart.policy.reach === atlas.hatchery.id ? atlas.hatchery : null;
}
export function geo(atlas, point) {
  const lon =
    atlas.longitude +
    (360 * point[0]) /
      (2 * Math.PI * 6371008.8 * Math.cos((atlas.latitude * Math.PI) / 180));
  const lat = atlas.latitude + (360 * point[1]) / (2 * Math.PI * 6371008.8);
  return [lon, lat];
}
export function coords(atlas, point) {
  const [lon, lat] = geo(atlas, point);
  return lat.toFixed(5) + "° N  " + Math.abs(lon).toFixed(5) + "° W";
}

// Deck, lift towers, piers and approximate truss bays give a scale cue.
// Span boundaries and orientations follow the three surveyed footprints.
// Heights and truss details are illustrative and grant no bridge clearance.
function crossing(lines) {
  const axes = [],
    colors = [];
  const stroke = (a, b, c) => {
    axes.push(...a, ...b);
    colors.push(c);
  };
  for (const [i, [[x, y], [u, v]]] of lines.entries()) {
    const lift = i === 1,
      n = lift ? 1 : i === 0 ? 10 : 7;
    const len = Math.hypot(u - x, v - y),
      c = (u - x) / len,
      s = (v - y) / len;
    const p = (t, w, z) => [
      x + t * len * c - w * s,
      y + t * len * s + w * c,
      z,
    ];
    stroke(p(0, 0, 21), p(1, 0, 21), [8, 1.5, 0x54584e]);
    for (let j = 0; j <= n; j++) {
      if (j === n && i !== 2) continue;
      const t = j / n;
      stroke(p(t, 0, -1), p(t, 0, 21), [11, 3, 0xbcb6a1]);
    }
    for (const w of [-3.9, 3.9]) {
      stroke(p(0, w, 29), p(1, w, 29), [0.85, 0.85, 0x48635c]);
      for (let j = 0; j < n * 10; j++) {
        const a = j / (n * 10),
          b = (j + 1) / (n * 10);
        stroke(p(a, w, 21), p(a, w, 29), [0.6, 0.6, 0x394f4a]);
        stroke(
          p(a, w, j % 2 ? 21 : 29),
          p(b, w, j % 2 ? 29 : 21),
          [0.55, 0.55, 0x394f4a],
        );
      }
      if (lift)
        for (const t of [0, 1]) {
          for (const d of [-0.026, 0.026])
            stroke(p(t + d, w, 21), p(t + d, w, 57), [1, 1, 0x485951]);
          stroke(p(t, w, 57), p(t, -w, 57), [2.6, 1.9, 0x485951]);
        }
    }
  }
  // Batched boxes, local Z along the chord and X across the deck.
  const g = new T.BoxGeometry(1, 1, 1);
  const mesh = new T.InstancedMesh(
    g,
    new T.MeshStandardMaterial({ roughness: 0.88 }),
    colors.length,
  );
  for (const [i, [w, h, color]] of colors.entries()) {
    const a = new T.Vector3().fromArray(axes, 6 * i);
    const b = new T.Vector3().fromArray(axes, 6 * i + 3);
    const z = b.clone().sub(a).normalize();
    const x = new T.Vector3(-z.y, z.x, 0);
    if (!x.lengthSq()) x.set(0.8, -0.6, 0);
    x.normalize();
    const m = new T.Matrix4().makeBasis(x, z.clone().cross(x), z);
    m.scale(new T.Vector3(w, h, a.distanceTo(b))).setPosition(a.lerp(b, 0.5));
    mesh.setMatrixAt(i, m);
    mesh.setColorAt(i, new T.Color(color));
  }
  return mesh;
}

export function landscape(atlas, site, onload) {
  const packed = new Uint16Array(decode(atlas.mesh.vertices));
  const xy = new Float32Array(packed.length),
    uv = new Float32Array((packed.length * 2) / 3);
  for (let i = 0, k = 0; i < packed.length; i += 3, k += 2) {
    const x = packed[i] / 65535,
      y = packed[i + 1] / 65535;
    xy[i] = (x - 0.5) * atlas.width;
    xy[i + 1] = (y - 0.5) * atlas.height;
    xy[i + 2] = packed[i + 2] * 0.1;
    uv[k] = x;
    uv[k + 1] = y;
  }
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.BufferAttribute(xy, 3));
  g.setAttribute("uv", new T.BufferAttribute(uv, 2));
  const indices = decode(atlas.mesh.indices);
  g.setIndex(
    new T.BufferAttribute(
      atlas.mesh.wide ? new Uint32Array(indices) : new Uint16Array(indices),
      1,
    ),
  );
  g.computeVertexNormals();
  const texture = new T.TextureLoader().load(atlas.imagery, onload);
  texture.colorSpace = T.SRGBColorSpace;
  texture.anisotropy = 4;
  const land = new T.Mesh(
    g,
    new T.MeshLambertMaterial({
      map: texture,
      side: T.DoubleSide,
      color: 0xd5d5cb,
    }),
  );
  const group = new T.Group();
  group.add(land, crossing(atlas.bridge));
  group.scale.x = 1 / site.eastScale;
  group.position.set(-site.x / site.eastScale, -site.y, 0);
  return group;
}
