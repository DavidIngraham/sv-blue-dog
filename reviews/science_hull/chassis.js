import * as T from "./replay/node_modules/three/build/three.module.js";
import { OrbitControls } from "./replay/node_modules/three/examples/jsm/controls/OrbitControls.js";
import { OBJLoader } from "./replay/node_modules/three/examples/jsm/loaders/OBJLoader.js";

const $ = (id) => document.getElementById(id);
const { info, p, rings, curve, mesh, id } = JSON.parse($("source").textContent);
const stage = $("stage"),
  scene = new T.Scene(),
  gl = new T.WebGLRenderer({ alpha: true, antialias: true });
stage.appendChild(gl.domElement);
gl.setPixelRatio(Math.min(window.devicePixelRatio, 2));
const camera = new T.OrthographicCamera(-1, 1, 1, -1, 1, 9500);
camera.up.set(0, 0, 1);
const controls = new OrbitControls(camera, gl.domElement);
const draw = () => gl.render(scene, camera);
controls.addEventListener("change", draw);
const sun = new T.DirectionalLight(0xffffff, 2.25);
sun.position.set(2, -3, 5);
scene.add(sun, new T.HemisphereLight(0xffffff, 0xcbdce2, 1.8));
const groups = {},
  handles = {};
const colors = {
  closure: ["Keel closure", "#bd684e"],
  panel: ["Bulkheads", "#428597"],
  floor: ["Floors and bearers", "#348e80"],
  rail: ["Rails and shelf", "#265076"],
  support: ["Bearing housings", "#c4763c"],
  pump: ["Pump space", "#f49313"],
  access: ["Withdrawal path", "#eeb052"],
  lab: ["Dry tray", "#26b49f"],
  shell: ["H1 waterlines", "#94afbe"],
};
for (const [k, [label, color]] of Object.entries(colors)) {
  const g = (groups[k] = new T.Group());
  scene.add(g);
  const el = document.createElement("label");
  el.innerHTML =
    '<em style="background:' +
    color +
    '"></em>' +
    label +
    '<input type="checkbox" checked>';
  $("layers").append(el);
  const input = (handles[k] = el.querySelector("input"));
  input.onchange = () => {
    g.visible = input.checked;
    draw();
  };
}
const solid = new OBJLoader().parse(mesh);
for (const o of [...solid.children]) {
  const k = Object.keys(info.inventory).find((key) =>
    info.inventory[key].includes(o.name),
  );
  if (!k) throw Error(o.name);
  const color = colors[k][1],
    alpha = { access: 0.19, pump: 0.78, lab: 0.24 }[k] || 1;
  o.material = new T.MeshStandardMaterial({
    color,
    roughness: 0.65,
    metalness: 0.08,
    side: T.DoubleSide,
    opacity: alpha,
    transparent: alpha < 1,
    depthWrite: alpha === 1,
  });
  const edge = new T.LineSegments(
    new T.EdgesGeometry(o.geometry, 32),
    new T.LineBasicMaterial({
      color: alpha < 1 ? color : 0x15374b,
      transparent: true,
      opacity: 0.58,
    }),
  );
  o.add(edge);
  groups[k].add(o);
}
const outlines = rings.map(([z, a, b, w]) =>
  [
    ...curve,
    ...curve
      .slice(1, -1)
      .reverse()
      .map(([u, v]) => [u, -v]),
  ].map(
    ([u, v]) => new T.Vector3(1000 * (a + (b - a) * u), 500 * v * w, 1000 * z),
  ),
);
const material = new T.LineBasicMaterial({
  color: 0x4e829f,
  transparent: true,
  opacity: 0.28,
});
for (const row of outlines)
  groups.shell.add(
    new T.LineLoop(new T.BufferGeometry().setFromPoints(row), material),
  );
for (let j of [0, 20, 40, 60, 80, 100, 120, 140])
  groups.shell.add(
    new T.Line(
      new T.BufferGeometry().setFromPoints(outlines.map((row) => row[j])),
      material,
    ),
  );
function view(x, y, z, ct, zoom = 1) {
  camera.position.set(x, y, z);
  controls.target.set(...ct);
  camera.zoom = zoom;
  camera.updateProjectionMatrix();
  controls.update();
  draw();
}
function shell(visible) {
  handles.shell.checked = visible;
  handles.shell.onchange();
}
$("iso").onclick = () => {
  shell(true);
  view(1050, -2700, 1360, [-35, 0, -80]);
};
$("side").onclick = () => view(0, -2500, -90, [0, 0, -90]);
$("plan").onclick = () => view(0, -0.01, 3000, [0, 0, 0]);
$("aft").onclick = () => {
  shell(false);
  view(-2600, 0, 0, [0, 0, 0], 2.45);
};
$("lid").onclick = () => {
  for (const k of ["closure", "lab"]) {
    handles[k].checked = true;
    handles[k].onchange();
  }
  shell(false);
  view(-80, -520, -1750, [-24, 0, p.capTop * 1000], 2.6);
  const joint = info.space.keelClosure;
  $("detail").innerHTML = "<strong>Keel closure</strong><small>" +
    joint.lapMm + " mm overlap per side<br>" + joint.bondMm +
    " mm adhesive gap<br>" + joint.labGapMm + " mm to gross envelope after glass</small>";
};
$("pump").onclick = () => {
  shell(false);
  for (const k of ["pump", "access", "rail"]) {
    handles[k].checked = true;
    handles[k].onchange();
  }
  view(-200, 1200, 1300, [p.pumpX * 1000, p.pumpY * 1000, 45], 3.75);
  describe("Pump reserve only");
};
function describe(name) {
  const b = info.parts.find((b) => b.name === name);
  const text = b
    ? b.extentMm.map((n) => n.toFixed(1)).join(" × ") +
      " mm<br>" +
      (b.massKg * 1000).toFixed(1) +
      " g of PET-G"
    : name === "Dry tray lift clearance"
      ? "Unfitted volume · No printed mass"
      : name
        ? "120 × 60 × 65 mm pump bay<br>19 mm to dry ceiling"
        : "32 bodies · 25 constrained profiles<br>All within the 250 mm envelope";
  $("detail").innerHTML =
    "<strong>" + (name || "Print set") + "</strong><small>" + text + "</small>";
}
let start;
gl.domElement.addEventListener("pointerdown", (e) => {
  start = [e.clientX, e.clientY];
});
gl.domElement.addEventListener("pointerup", (e) => {
  if (!start || Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 4)
    return;
  const box = gl.domElement.getBoundingClientRect(),
    ray = new T.Raycaster();
  ray.setFromCamera(
    new T.Vector2(
      (2 * (e.clientX - box.left)) / box.width - 1,
      1 - (2 * (e.clientY - box.top)) / box.height,
    ),
    camera,
  );
  const hits = ray.intersectObjects(
    Object.values(groups)
      .filter((g) => g.visible)
      .flatMap((g) => g.children.filter((o) => o.isMesh)),
    false,
  );
  describe(hits[0]?.object.name);
});
new ResizeObserver(() => {
  const w = stage.clientWidth,
    h = stage.clientHeight,
    half = Math.max(405, (720 * h) / w);
  Object.assign(camera, {
    left: (-half * w) / h,
    right: (half * w) / h,
    top: half,
    bottom: -half,
  });
  camera.updateProjectionMatrix();
  gl.setSize(w, h);
  draw();
}).observe(stage);
$("hash").textContent = "Candidate " + id.slice(0, 12);
$("budget").textContent =
  (info.modeledKg * 1000).toFixed(0) + " g modelled · Excludes reserved spaces";
$("focus").textContent =
  info.collisions +
  " intersections in " +
  info.checkedBodies +
  " checked bodies";
$("iso").click();
describe();
