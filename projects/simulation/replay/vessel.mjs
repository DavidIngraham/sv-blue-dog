// Review geometry in metres. +X forward, +Y port, +Z up. No visual collider.
import * as T from "three";
import { mounted, outline } from "./section.mjs";
const steel = 0x768999,
  dark = 0x132132,
  gold = 0xffad16,
  white = 0xf5f7ed,
  blue = 0x05609f;
function add(parent, geometry, color, x = 0, y = 0, z = 0) {
  const m = new T.Mesh(
    geometry,
    new T.MeshStandardMaterial({
      color,
      roughness: 0.48,
      metalness: color === steel ? 0.65 : 0.07,
      side: T.DoubleSide,
    }),
  );
  m.position.set(x, y, z);
  parent.add(m);
  return m;
}
const box = (p, x, y, z, l, b, h, col) =>
  add(p, new T.BoxGeometry(l, b, h), col, x, y, z);
function post(p, x, y, z, r, h, col) {
  const ob = add(p, new T.CylinderGeometry(r, r, h, 16), col, x, y, z + h / 2);
  ob.rotation.x = Math.PI / 2;
}
function wire(p, a, b, r, col) {
  const start = new T.Vector3(...a),
    end = new T.Vector3(...b);
  const ob = add(
    p,
    new T.CylinderGeometry(r, r, start.distanceTo(end), 6),
    col,
  );
  ob.position.lerpVectors(start, end, 0.5);
  ob.quaternion.setFromUnitVectors(
    new T.Vector3(0, 1, 0),
    end.sub(start).normalize(),
  );
}
function shell(parent, l, b, deck, depth, trim) {
  // Loft stations from the flat stern to a pointed bow, with a raised sheer.
  const stations = [
    [-0.5, 0.55],
    [-0.38, 0.82],
    [-0.21, 0.96],
    [-0.05, 1],
    [0.1, 0.965],
    [0.23, 0.83],
    [0.34, 0.62],
    [0.44, 0.3],
    [0.5, 0.005],
  ];
  const strips = [
    [0.04, -depth, dark],
    [0.76, -depth * 0.57, blue],
    [0.95, 0.0, trim],
    [0.975, 0.012, white],
    [1, deck - 0.01, dark],
    [1, deck, white],
    [0, deck + 0.002, white],
  ];
  for (const side of [-1, 1])
    for (let i = 0; i < strips.length - 1; i++) {
      let pos = [],
        idx = [];
      for (const [j, [x, w]] of stations.entries()) {
        for (const [scale, z] of strips.slice(i, i + 2))
          pos.push(
            l * x,
            side * b * 0.5 * w * scale,
            z + deck * 0.4 * Math.pow(Math.max(0, 2 * x), 3),
          );
        const a = 2 * j;
        if (j) idx.push(a - 2, a - 1, a, a, a - 1, a + 1);
      }
      const g = new T.BufferGeometry();
      g.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
      g.setIndex(idx);
      g.computeVertexNormals();
      add(parent, g, strips[i][2]);
    }
  box(parent, -l * 0.499, 0, deck * 0.18, 0.005, b * 0.53, deck * 1.56, white);
}
function livery(side) {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 1024;
  const g = canvas.getContext("2d");
  g.fillStyle = "#f9faf1";
  g.fillRect(0, 0, 512, 1024);
  function stripe(y, h, c) {
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(0, y);
    g.lineTo(512, y - 146 * side);
    g.lineTo(512, y + h - 146 * side);
    g.lineTo(0, y + h);
    g.fill();
  }
  const d = side > 0 ? 146 : 0;
  stripe(-30, 86 + d, "#ffb617");
  stripe(510 + d, 350, "#112d47");
  stripe(484 + d, 16, "#1172a2");
  stripe(598 + d, 215, "#007db5");
  stripe(814 + d, 36, "#ffb617");
  g.fillStyle = "#102e47";
  g.font = "bold 55px Georgia, serif";
  g.textAlign = "center";
  g.fillText("SV Blue Dog", 256, 260);
  g.font = "bold 180px Arial";
  g.fillText("01", 256, 428);

  for (let i = 0; i < 1024; i += 64) {
    g.fillStyle = "#22354a22";
    g.fillRect(0, i, 512, 2);
  }
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 4;
  const mark = new Image();
  mark.onload = () => {
    g.drawImage(mark, 171, 675, 170, 153);
    map.needsUpdate = true;
  };
  mark.src = document.querySelector('meta[name="blue-dog-mark"]').content;
  return map;
}
// Reuse the SolidCraft loft sections in the rotating wing frame.
function masthead(rig, h, { stations, dimensions: d }) {
  const head = new T.Group();
  head.name = "W1F fixed ultrasonic head";
  head.scale.setScalar(0.001);
  head.position.z = h - stations[0].z / 1000;
  rig.add(head);
  const vertices = [],
    indices = [];
  const n = (stations[0].points.length - 1) * 2;
  // Sample the same smoothstep blend as the CAD generator between stations.
  const base = stations[0],
    top = stations.at(-1);
  for (let i = 0; i <= 24; i++) {
    const t = i / 24,
      w = t * t * (3 - 2 * t);
    const row = {
      z: base.z + (top.z - base.z) * t,
      points: base.points.map((p, k) =>
        p.map((v, j) => v + w * (top.points[k][j] - v)),
      ),
    };
    const ring = outline(row.points).slice(0, -1);
    ring.splice(row.points.length, 1);
    for (const [j, [x, y]] of ring.entries()) {
      vertices.push(x, y, row.z);
      if (i) {
        const a = i * n + j,
          b = i * n + ((j + 1) % n);
        indices.push(a - n, a, b, b, b - n, a - n);
      }
    }
  }
  const skin = new T.BufferGeometry();
  skin.setAttribute("position", new T.Float32BufferAttribute(vertices, 3));
  skin.setIndex(indices);
  skin.computeVertexNormals();
  add(head, skin, white);
  const gap = d.acousticPathM,
    lid = d.windLidM;
  post(head, 0, 0, -gap - d.windPlateM, d.windMirrorM / 2, d.windPlateM, steel);
  post(head, 0, 0, -gap, d.windPostM / 2, gap, dark);
  post(head, 0, 0, 0, d.windHeadM / 2, lid - 1.5, white);
  post(head, 0, 0, lid - 1.5, d.windHeadM / 2, 1.5, dark);
  const r = d.windCircleM / 2;
  for (const [x, y] of [
    [0, r],
    [r, 0],
    [0, -r],
    [-r, 0],
  ])
    post(head, x, y, -0.04, d.windCanM / 2, 0.04, steel);
  return head;
}

// Quantized STEP coordinates are hundredths of a millimetre. Meshes stay
// in one datum until translated to their CAD joint origins.
// A fleet viewport shows the outside of an assembled SC-01. The SolidCraft
// palette partitions vertices by body. Leave vertex colours, joint origins
// and dimensions intact and omit only enclosed parts from the draw index.
// This also keeps submillimetre skins from fighting the underlying lattice
// for the same depth samples. Unrecognised and research kits retain all faces.
export function exterior(name, xyz, ix, palette) {
  const bodyNames = new Set(palette?.map(([id]) => id));
  const wing = name === "Wing" &&
    ["Wing wrap", "Root cap", "Crown cap", "Spar"].every(id => bodyNames.has(id));
  const hull = name === "K1" &&
    ["Closed hull", "Sealed blade", "Ballast shoe"].every(id => bodyNames.has(id));
  if (!wing && !hull) return ix;
  const visible = new Uint8Array(xyz.length / 3);
  let base = 0;
  for (const [id, n] of palette) {
    const end = base + n;
    let show;
    if (wing) {
      show = ["Wing wrap", "Root cap", "Crown cap", "Spar", "RF bus extension"].includes(id);
    } else {
      show = ["Closed hull", "Sealed blade", "Ballast shoe",
        "Optical probe", "Lab cover", "K1 blank"].includes(id) ||
        id.startsWith("R1-") || id.startsWith("PV2 ");
      // Same deck and seal cutoff as the SC-01 instrument, in 0.01 mm.
      for (let i = base; !show && i < end; i++) show = xyz[3 * i + 2] >= 12450;
    }
    if (show) visible.fill(1, base, end);
    base = end;
  }
  if (base !== visible.length) throw Error("Invalid SC-01 body partition");
  const outside = [];
  for (let i = 0; i < ix.length; i += 3) {
    const a = ix[i], b = ix[i + 1], c = ix[i + 2];
    if (visible[a] !== visible[b] || visible[b] !== visible[c])
      throw Error("SC-01 face crosses a body boundary");
    if (visible[a]) outside.push(a, b, c);
  }
  return outside;
}

function assembly(c, cad) {
  const root = new T.Group(),
    body = new T.Group(),
    rig = new T.Group(),
    rudder = new T.Group(),
    head = new T.Group();
  body.position.fromArray(c.cg).negate();
  body.position.z += c.deck - cad.mast[2] / 1000;
  root.add(body);
  body.add(rig, rudder);
  rig.position.fromArray(cad.mast).multiplyScalar(0.001);
  rudder.position.fromArray(cad.helm).multiplyScalar(0.001);
  rig.add(head);
  head.position.z = (cad.face - cad.mast[2]) / 1000;
  const colors = {
    K1: 0xdedcd2,
    Chassis: steel,
    Wing: gold,
    PV2: 0x153765,
    Spar: dark,
    W1G: white,
    Rudder: blue,
    Stock: steel,
    PortFloat: white,
    StarboardFloat: white,
    Saddles: steel,
  };
  for (const [name, [xyz, ix, materials]] of Object.entries(cad.roots)) {
    if (name === "PV2" && !c.array) continue;
    const parent = ["Wing", "Spar", "W1G", "Radio"].includes(name)
      ? rig
      : ["Stock", "Rudder"].includes(name)
        ? rudder
        : body;
    const g = new T.BufferGeometry();
    g.setAttribute("position", new T.Float32BufferAttribute(xyz, 3));
    g.setIndex(c.exterior ? exterior(name, xyz, ix, materials) : ix);
    g.scale(0.00001, 0.00001, 0.00001);
    g.computeVertexNormals();
    const offset =
      parent === body ? new T.Vector3() : parent.position.clone().negate();
    if (name === "W1G" && cad.headDeltaMm) offset.z += 0.001 * cad.headDeltaMm;
    if (name === "Radio" && cad.feedDeltaMm) offset.z += 0.001 * cad.feedDeltaMm;
    const mesh = add(parent, g, materials?0xffffff:colors[name], ...offset.toArray());
    mesh.name = name;
    if (materials) {
      // A compact run palette keeps the native per-body materials without
      // the draw-call overhead of hundreds of individual meshes.
      const rgb=new Float32Array(xyz.length);
      let at=0;
      for (const [,count,tint] of materials) {
        const color=new T.Color(tint);
        for (let i=0;i<count;i++, at+=3) color.toArray(rgb,at);
      }
      if(at!==rgb.length) throw Error("Incomplete SC-01 palette");
      g.setAttribute("color",new T.BufferAttribute(rgb,3));
      mesh.material.vertexColors=true;
      mesh.material.flatShading=true;
    } else if (name === "W1G") {
      const pos = g.getAttribute("position");
      const rgb = [];
      for (let i = 0; i < pos.count; i++) {
        const z = pos.getZ(i) * 1000 - cad.face;
        const r = Math.hypot(
          pos.getX(i) * 1000 - cad.mast[0],
          pos.getY(i) * 1000,
        );
        const color =
          z >= 29
            ? white
            : r < 3
              ? steel
              : z >= -7 && z <= 0.01 && r < 20.1
                ? dark
                : z >= -8
                  ? 0xc88936
                  : white;
        rgb.push(...new T.Color(color).toArray());
      }
      g.setAttribute("color", new T.Float32BufferAttribute(rgb, 3));
      mesh.material.vertexColors = true;
    }
  }
  return {
    root,
    head,
    pose(f) {
      root.position.fromArray(f.p);
      const [x, y, z] = f.frd.map((v) => new T.Vector3(...v));
      root.quaternion.setFromRotationMatrix(
        new T.Matrix4().makeBasis(x, y.negate(), z.negate()),
      );
      rig.rotation.z = f.sail;
      rudder.rotation.z = -f.rudder;
    },
  };
}

export function vessel(c) {
  if (c.windHead?.cad) return assembly(c, c.windHead.cad);
  // Historical portable rigs predate the SC-01 assembly.
  const root = new T.Group(),
    body = new T.Group();
  body.position.fromArray(c.cg).negate();
  root.add(body);
  const { length: l, beam: b, deck: z, mast } = c;
  shell(body, l, b, z, c.depth, gold);
  box(
    body,
    c.keelX,
    0,
    -c.depth - c.span / 2,
    c.keel / c.span,
    0.018,
    c.span,
    dark,
  );
  const rudder = new T.Group();
  rudder.position.set(-c.arm, 0, -c.depth);
  body.add(rudder);
  box(
    rudder,
    0,
    0,
    -c.rudderSpan / 2,
    c.rudder / c.rudderSpan,
    0.012,
    c.rudderSpan,
    steel,
  );
  // The PV1 overlay replaces the illustrative hatch and rail furniture.
  if (c.array) {
    const a = c.array;
    for (const side of [-1, 1]) {
      const y = side * (a.innerM + a.widthM / 2);
      for (let i = 0; i < a.perSide; i++) {
        const x = a.aftM + (i + 0.5) * a.sectionM;
        // Lift the render above the curved review shell. CAD uses the flat datum.
        const top = z + 0.006 + a.thicknessM;
        box(
          body,
          x,
          y,
          top - a.thicknessM / 2,
          a.sectionM - 0.002,
          a.widthM,
          a.thicknessM,
          dark,
        );
        for (let j = 0; j < a.cellsInSeries; j++) {
          const pitch = a.cut.narrowWidthM + a.cut.gapM;
          box(
            body,
            x,
            y + (j - (a.cellsInSeries - 1) / 2) * pitch,
            top,
            a.cut.lengthM,
            a.cut.narrowWidthM,
            0.0006,
            blue,
          );
        }
      }
    }
  } else {
    // Hatch, deck tracks, instrument well, bridle, stern rails and lifting eyes.
    box(body, 0.125, 0, z + 0.017, 0.33, 0.238, 0.035, dark);
    box(body, 0.125, 0, z + 0.038, 0.301, 0.208, 0.012, steel);
    for (let i = 0; i < 10; i++)
      box(body, 0.017 + 0.024 * i, 0, z + 0.045, 0.011, 0.164, 0.003, dark);
    for (const sign of [-1, 1]) {
      for (let i = -2; i <= 2; i++)
        post(
          body,
          0.12 + 0.068 * i,
          0.106 * sign,
          z + 0.032,
          0.005,
          0.022,
          white,
        );
      box(body, -0.05, sign * 0.164, z + 0.01, 0.48, 0.012, 0.013, steel);
      wire(
        body,
        [-0.56, sign * 0.105, z],
        [-0.36, sign * 0.14, z + 0.065],
        0.005,
        steel,
      );
      post(body, -0.36, sign * 0.14, z, 0.006, 0.064, steel);
      post(
        body,
        0.332,
        sign * 0.087,
        z + 0.005,
        0.017,
        0.015,
        sign > 0 ? 0xdc471e : 0x00be8d,
      );
      wire(
        body,
        [0.3, sign * 0.114, z + 0.018],
        [0.535, 0, z + 0.038],
        0.003,
        dark,
      );
    }
  }
  post(body, mast, 0, z, 0.054, 0.035, dark);
  post(body, mast, 0, z + 0.035, 0.04, 0.016, gold);
  const rig = new T.Group();
  rig.position.set(mast, 0, c.windHead ? z : z + 0.057);
  body.add(rig);
  const h = Math.sqrt(c.sail * c.aspect),
    chord = c.sail / h;
  post(rig, 0, 0, -0.05, 0.011, h + 0.05, dark);
  const section = mounted(c.section),
    stride = section.length;
  for (const side of [-1, 1]) {
    const xyz = [],
      uv = [],
      indices = [];
    for (let j = 0; j <= 8; j++)
      for (let i = 0; i < stride; i++) {
        const [u, port, starboard] = section[i],
          v = j / 8;
        xyz.push(
          (u - c.pivot) * chord,
          (side === 1 ? port : starboard) * chord,
          v * h,
        );
        uv.push(side === -1 ? u : 1 - u, v);
        const k = stride * j + i;
        if (i && j)
          indices.push(k - stride - 1, k - stride, k, k - stride - 1, k, k - 1);
      }
    const g = new T.BufferGeometry();
    g.setAttribute("position", new T.Float32BufferAttribute(xyz, 3));
    g.setAttribute("uv", new T.Float32BufferAttribute(uv, 2));
    g.setIndex(indices);
    g.computeVertexNormals();
    const wing = add(rig, g, 0xffffff);
    wing.material.map = livery(side);
    wing.material.roughness = 0.74;
  }
  const cap = new T.Shape(
    outline(section).map(
      ([x, y]) => new T.Vector2((x - c.pivot) * chord, y * chord),
    ),
  );
  const [, port, starboard] = section[Math.round(c.pivot * (stride - 1))];
  for (const z of c.windHead ? [0] : [0, h]) {
    add(
      rig,
      new T.ExtrudeGeometry(cap, { depth: 0.004, bevelEnabled: false }),
      dark,
      0,
      0,
      z - 0.002,
    );
    // A bridge indicates the offset. No implicit recentering or fit credit.
    if (port < 0 || starboard > 0)
      wire(
        rig,
        [0, 0, z],
        [0, ((port + starboard) * chord) / 2, z],
        0.005,
        gold,
      );
  }
  const head = c.windHead && masthead(rig, h, c.windHead);
  return {
    root,
    head,
    pose(f) {
      root.position.fromArray(f.p);
      const [x, y, z] = f.frd.map((v) => new T.Vector3(...v));
      root.quaternion.setFromRotationMatrix(
        new T.Matrix4().makeBasis(x, y.negate(), z.negate()),
      );
      rig.rotation.z = f.sail;
      rudder.rotation.z = -f.rudder;
    },
  };
}
export function contact(actor) {
  const group = new T.Group(),
    r = actor.radius;
  if (actor.class === "Debris") {
    box(group, 0, 0, 0, 1.6 * r, 0.54 * r, 0.25 * r, 0x734a30);
  } else {
    shell(group, 1.9 * r, 0.72 * r, 0.18 * r, 0.14 * r, 0xff7338);
    box(group, 0, 0, 0.2 * r, 1.48 * r, 0.41 * r, 0.08 * r, 0xfc6031);
    if (actor.class === "Boat") {
      box(group, 0.1 * r, 0, 0.37 * r, 0.63 * r, 0.454 * r, 0.31 * r, dark);
      box(group, 0.1 * r, 0, 0.544 * r, 0.73 * r, 0.49 * r, 0.06 * r, white);
      post(group, 0, 0, 0.54 * r, 0.016 * r, 0.41 * r, gold);
    }
  }
  group.rotation.z = Math.atan2(actor.velocity[1], actor.velocity[0]);
  return group;
}
