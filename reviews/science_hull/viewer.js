import * as T from "./replay/node_modules/three/build/three.module.js";
import { OrbitControls } from "./replay/node_modules/three/examples/jsm/controls/OrbitControls.js";

const $ = (id) => document.getElementById(id);
const { rows, xy, p, key, voyages } = JSON.parse($("source").textContent);
const state = [0, 0, 0],
  stage = $("stage");
const labels = ["Beam · mm", "Keel span · mm", "Sweep from vertical · °"];
const buttons = labels.map((label, i) => {
  const wrap = document.createElement("div");
  wrap.innerHTML = "<label>" + label + "<span class=group></span></label>";
  $("fields").append(wrap);
  return [-1, 0, 1].map((v) => {
    const row = rows.find((r) => r.index[i] === v);
    const button = document.createElement("button");
    button.textContent = [
      Math.round(1000 * row.beam),
      Math.round(1000 * row.span),
      row.sweepDeg,
    ][i];
    button.onclick = () => {
      state[i] = v;
      update();
    };
    wrap.querySelector("span").append(button);
    return button;
  });
});
let show = false,
  draw;
const contour = xy.concat(
  xy
    .slice(1, -1)
    .reverse()
    .map(([x, y]) => [x, -y]),
);
const around = ([z, a, b, w]) =>
  contour.map(([u, v]) => new T.Vector3(a + u * (b - a), (v * w) / 2, z));
const stageCanvas = document.createElement("canvas");
stage.append(stageCanvas);
function init() {
  const gl = new T.WebGLRenderer({
    canvas: stageCanvas,
    alpha: true,
    antialias: true,
  });
  gl.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.01, 25);
  camera.up.set(0, 0, 1);
  const orbit = new OrbitControls(camera, gl.domElement);
  orbit.enablePan = false;
  orbit.minZoom = 0.6;
  orbit.maxZoom = 6;
  const light = new T.DirectionalLight(0xfffdf5, 2.3);
  light.position.set(1, -2, 3);
  scene.add(light, new T.HemisphereLight(0xffffff, 0xcedce8, 1.5));
  function render() {
    gl.render(scene, camera);
  }
  orbit.addEventListener("change", render);
  function set(x, y, z) {
    camera.position.set(x, y, z);
    camera.zoom = 1;
    orbit.target.set(0, 0, -0.155);
    orbit.update();
    camera.updateProjectionMatrix();
    render();
  }
  $("iso").onclick = () => set(1.8, -3, 1.3);
  $("side").onclick = () => set(0, -3, -0.155);
  $("plan").onclick = () => set(0, -0.0001, 3);
  $("iso").click();
  new ResizeObserver(() => {
    const w = stage.clientWidth,
      h = stage.clientHeight,
      r = w / h;
    const half = Math.max(0.49, 0.77 / r);
    Object.assign(camera, {
      left: -half * r,
      right: half * r,
      top: half,
      bottom: -half,
    });
    camera.updateProjectionMatrix();
    gl.setSize(w, h);
    render();
  }).observe(stage);
  let hull;
  return (row) => {
    if (hull) {
      scene.remove(hull);
      hull.traverse((o) => {
        o.geometry?.dispose();
        o.material?.dispose();
      });
    }
    hull = new T.Group();
    scene.add(hull);
    const n = contour.length,
      levels = row.profile,
      verts = levels.flatMap(around),
      faces = [];
    for (let k = 0; k < levels.length - 1; k++) {
      for (let j = 0; j < n; j++) {
        const a = k * n + j,
          b = k * n + ((j + 1) % n);
        faces.push(a, a + n, b, b, a + n, b + n);
      }
    }
    const geo = new T.BufferGeometry().setFromPoints(verts);
    geo.setIndex(faces);
    geo.computeVertexNormals();
    const colors = verts.flatMap((v) =>
      new T.Color(v.z < row.level - 1e-6 ? 0x16829c : 0x184660).toArray(),
    );
    geo.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
    const material = new T.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.6,
      metalness: 0.04,
      side: T.DoubleSide,
      transparent: show,
      opacity: show ? 0.19 : 1,
      depthWrite: !show,
    });
    hull.add(new T.Mesh(geo, material));
    for (const s of [levels[0], levels.at(-1)]) {
      let pts = around(s),
        center = new T.Vector3((s[1] + s[2]) / 2, 0, s[0]);
      const cap = pts.flatMap((v, i) => [center, v, pts[(i + 1) % n]]);
      const surface = new T.BufferGeometry().setFromPoints(cap);
      surface.computeVertexNormals();
      hull.add(
        new T.Mesh(
          surface,
          new T.MeshStandardMaterial({
            side: T.DoubleSide,
            color: 0x83acb4,
            transparent: show,
            opacity: show ? 0.15 : 1,
            depthWrite: !show,
          }),
        ),
      );
    }
    for (const s of levels) {
      const focus = Math.abs(s[0] - row.level) < 1e-6;
      if (focus || row.stations.includes(s[0])) {
        const line = new T.LineLoop(
          new T.BufferGeometry().setFromPoints(around(s)),
          new T.LineBasicMaterial({
            color: focus ? 0xffffff : 0x063950,
            transparent: true,
            opacity: focus ? 1 : 0.35,
          }),
        );
        line.scale.set(1.001, 1.002, 1);
        hull.add(line);
      }
    }
    if (show) {
      const box = new T.Mesh(
        new T.BoxGeometry(p.labLength, p.labWidth, p.deck - p.labBottom),
        new T.MeshStandardMaterial({ color: 0xf7a538 }),
      );
      box.position.set(p.labX, 0, (p.deck + p.labBottom) / 2);
      hull.add(box);
      const toe = levels.filter((s) => s[0] <= row.toe + 1e-6).flatMap(around);
      const sub = new T.BufferGeometry().setFromPoints(toe);
      sub.setIndex(faces.slice(0, (toe.length - n) * 6));
      sub.computeVertexNormals();
      hull.add(
        new T.Mesh(
          sub,
          new T.MeshStandardMaterial({ color: 0x159374, side: T.DoubleSide }),
        ),
      );
    }
    render();
  };
}
try {
  draw = init();
} catch (e) {
  stageCanvas.remove();
  ["iso", "plan", "inside"].forEach((k) => ($(k).disabled = true));
  draw = (row) => {
    const pts = row.profile
      .map(([z, a]) => [a, -z])
      .concat([...row.profile].reverse().map(([z, a, b]) => [b, -z]));
    stage.innerHTML =
      '<svg width="100%" viewBox="-.75 -.2 1.5 .75"><polygon points="' +
      pts.map((p) => p.join(",")).join(" ") +
      '" fill="#14617b"/><path d="M-.65 ' +
      -row.level +
      'h1.3" stroke="white" stroke-width=".005"/></svg>';
    $("legend").textContent = "Profile · 3D requires WebGL";
  };
}
if (voyages.length) {
  $("compare").hidden = false;
  for (const [i, trial] of voyages.entries()) {
    const tr = $("trials").insertRow();
    const first = tr.insertCell();
    first.innerHTML =
      "<button>" +
      (i ? "Light" : "H1") +
      "</button> <small>" +
      trial.mass.toFixed(2) +
      " kg</small>";
    first.querySelector("button").onclick = () => {
      state.splice(0, 3, ...trial.index);
      update();
      $("stage").scrollIntoView({ block: "center", behavior: "smooth" });
    };
    for (const name of ["straight", "rough", "beat"]) {
      const m = trial.outcomes[name];
      tr.insertCell().innerHTML =
        (m.terminal === "finish" ? m.time.toFixed(1) + " s" : m.terminal) +
        "<small>" +
        m.tilt.toFixed(1) +
        "°</small>";
    }
  }
}
function update() {
  voyages.forEach((v, i) =>
    Array.from($("trials").rows[i].cells).forEach((c) =>
      c.classList.toggle("active", String(v.index) === String(state)),
    ),
  );
  const r = rows.find((r) => String(r.index) === String(state));
  buttons.forEach((g, i) =>
    g.forEach((b, j) => b.setAttribute("aria-pressed", j === state[i] + 1)),
  );
  $("inside").setAttribute("aria-pressed", show);
  $("inside").textContent = show ? "Hide lab" : "Show lab";
  $("legend").textContent = show
    ? "Orange · Lab reserve     /     Green · Ballast zone"
    : "Drag to rotate · Scroll to zoom";
  const mm = (v) => (1000 * v).toFixed(1) + " mm";
  $("measures").innerHTML = Object.entries({
    "Loaded mass": r.massKg.toFixed(2) + " kg",
    Draft: mm(r.draftM),
    "Keel area": r.keelM2.toFixed(3) + " m²",
    "Initial GM": mm(r.initialGMm),
    "Spare lab width per side": mm(r.labSideM),
    "Spare ballast capacity": r.ballastKg.toFixed(2) + " kg",
  })
    .map(([k, v]) => "<dt>" + k + "</dt><dd>" + v + "</dd>")
    .join("");
  $("status").className = r.screened ? "" : "fail";
  $("status").textContent = r.screened
    ? "Within preliminary limits"
    : "Insufficient ballast space · ticks blocked";
  $("cmd").textContent =
    "uv run python -m tools.boat_analysis.cli hull --index " +
    state.join(" ") +
    " --cad" +
    (r.screened ? " --ticks straight rough beat" : "");
  $("key").textContent =
    "Parent fingerprint  " +
    key.slice(0, 16) +
    "  ·  Study point  " +
    state.join(" / ");
  $("copy").textContent = "Copy command";
  draw(r);
}
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("cmd").textContent);
    $("copy").textContent = "Copied";
  } catch {
    window.getSelection().selectAllChildren($("cmd"));
    $("copy").textContent = "Selected";
  }
};
$("inside").onclick = () => {
  show = !show;
  update();
};
$("reset").onclick = () => {
  state.fill(0);
  show = false;
  update();
  $("iso").click();
};
update();
