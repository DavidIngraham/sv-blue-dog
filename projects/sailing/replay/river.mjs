// ENU is also the render frame. Positions are metres and +Z is world up.
// Art direction, ripples in the reflection and froth are visual treatments only.
import * as T from "three";
import { meshField, elevation } from "./surface.mjs";
import { vessel, contact } from "./vessel.mjs";
import { landscape, at } from "./landscape.mjs";

// Allow the released mesh sampler and point query to be exercised directly
// against the paired WASM solver without a separate test implementation.
export { meshField, elevation };

const sun = new T.Vector3(0.83, -0.55, 0.23).normalize();
const common = `
uniform vec3 sun;
uniform sampler2D grain;
varying vec3 wp;
float noise2(vec2 p){return texture2D(grain,p/256.).r;}
float fbm(vec2 p){
 return noise2(p)*.52+noise2(p*2.07)*.27+noise2(p*4.19)*.14+noise2(p*8.42)*.07;
}
vec3 sky(vec3 v){
 float up=max(.0,v.z);
 float align=max(.0,dot(v,sun));
 vec3 col=mix(vec3(.95,.921,.82),vec3(.15,.51,.82),smoothstep(-.035,.51,pow(up,.69)));
 vec2 p=v.xy/max(.04,up)*vec2(1.25,2.65)+8.;
 float cloud=fbm(p);
 col=mix(col,mix(vec3(.76,.83,.87),vec3(1.,.992,.965),smoothstep(.5,.79,cloud)),smoothstep(.48,.69,cloud)*smoothstep(.04,.22,up));
 col+=vec3(.42,.34,.18)*pow(align,18.)+vec3(1.,.9,.62)*(pow(align,450.)*.55+smoothstep(.99977,.99989,align));
 return col;
}`;
const waterVertex = `
attribute vec2 slope;
varying vec3 wp;
varying vec2 tilt;
void main(){
 wp=(modelMatrix*vec4(position,1.)).xyz;
 tilt=slope;
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;
const waterFragment =
  common +
  `
uniform sampler2D reflection;
uniform mat4 mirror;
uniform vec2 boat, heading, wind;
uniform float elapsed, speed, bank, hull;
varying vec2 tilt;
void main(){
 vec3 eye=cameraPosition-wp;
 float dist=length(eye);
 eye/=dist;
 vec2 p=wp.xy;
 vec2 r=p+0.28*tilt;
 // Wind roughness modulates specularity only. The mesh is entirely physical.
 vec2 q=vec2(r.x+r.y,r.y-r.x);
 float ripple=noise2(q*vec2(12.,57.)+elapsed*.9)-.5;
 float chop=noise2(q*vec2(38.,115.)-elapsed*2.)-.5;
 vec2 detail=vec2(noise2(p*vec2(19.,37.)-elapsed*1.3)-.5,ripple)+.48*vec2(chop,-chop);
 float rough=clamp(length(wind)*.018,.0,.128);
 vec3 normal=normalize(vec3(-tilt+detail*rough,1.));
 float facing=clamp(dot(eye,normal),0.,1.);
 float fresnel=.034+.966*pow(1.-facing,4.3);
 vec3 refl=reflect(-eye,normal);
 vec4 proj=mirror*vec4(p,0.,1.);
 vec2 uv=proj.xy/proj.w*.5+.5+normal.xy*vec2(.11,.2);
 vec4 shore=texture2D(reflection,uv);
 vec3 env=sky(refl);
 env=mix(env,pow(shore.rgb,vec3(.455)),shore.a*.87);
 float mottled=fbm(r*vec2(1.2,2.2)+tilt)-.5;
 vec3 deep=mix(vec3(.018,.195,.247),vec3(.026,.48,.48),clamp(.54+tilt.y*.8+mottled+.9*wp.z,.0,1.));
 deep+=vec3(.055,.12,.09)*(1.-smoothstep(.0,6.,bank-abs(p.y)));
 vec3 col=mix(deep,env,clamp(.12+fresnel,.0,.96));
 float sparkle=max(0.,dot(refl,sun));
 col+=vec3(1.,.93,.73)*(.14*pow(sparkle,35.)+.7*pow(sparkle,280.)+2.2*pow(sparkle,1400.));
 vec2 local=p-boat;
 float aft=-dot(local,heading),side=abs(dot(local,vec2(-heading.y,heading.x)));
  col*=1.-hull*.63*exp(-2.6*aft*aft-15.*side*side);
 float trail=max(.0,aft+.47);
 float wake=(1.-smoothstep(.0,.06+.09*trail,abs(side-.06-.29*trail)))*smoothstep(-.53,-.18,aft);
 wake+=.38*(1.-smoothstep(.03,.3+.14*trail,side))*smoothstep(.26,.61,aft);
 float foam=noise2(r*43.+2.*detail)+noise2(r*133.);
 float white=wake*smoothstep(.28,1.45,foam)*exp(-trail*.56)*min(1.65,speed*1.52);
 // Broken white streaks on high, steep fronts of the resolved wave field.
 // Visual cue only. No artificial heave or force is added.
 float front=max(0.,-dot(tilt,wind/max(length(wind),.01)));
 float tips=smoothstep(.065,.23,wp.z)*smoothstep(.075,.20,front);
 float fleck=fbm(p*vec2(4.,2.)+3.*tilt+detail);
 white+=tips*smoothstep(.26,.68,fleck+.20*foam-.16)*smoothstep(4.,10.,length(wind));
 col=mix(col,vec3(.88,.97,.975),clamp(white,.0,.97));
 col=mix(col,vec3(.72,.825,.86),smoothstep(48.,380.,dist)*.78);
 gl_FragColor=vec4(col,1.);
}`;

function randomSource() {
  let seed = 8327;
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
function terrain(scene, bank, grain) {
  // Four ridgelines per bank. Sloped facets and tree silhouettes are static,
  // built in two draw calls. The waterline is the scenario bank.
  const rand = randomSource(),
    xyz = [],
    rgb = [];
  function tri(a, b, c, color, f = 1) {
    xyz.push(...a, ...b, ...c);
    for (let i = 0; i < 3; i++) rgb.push(color.r * f, color.g * f, color.b * f);
  }
  const palettes = [0x6e784e, 0x374b3e, 0x41576c, 0x66839b];
  for (let side of [-1, 1]) {
    for (let k = 3; k >= 0; k--) {
      const tint = new T.Color(palettes[k]),
        extent = 1800,
        step = [2, 3, 5, 7][k];
      const dist = bank + [0, 67, 200, 474][k],
        h = [3, 20, 47, 108][k];
      let prev;
      for (let x = -extent; x <= extent; x += step) {
        const u = x / (34 + 24 * k) + k * 31 + side * 12;
        const peak =
          h *
          (0.77 +
            0.23 * Math.sin(u) +
            0.11 * Math.cos(3.9 * u) +
            0.04 * Math.cos(10 * u) +
            0.32 * Math.sin(0.49 * u) +
            0.065 * rand());
        const col = [
          [x, side * dist, -1.5],
          [x, side * dist, 0.21 + rand() * 0.3],
          [x, side * (dist + 2 + h * 0.25), peak * 0.45],
          [x, side * (dist + 4 + h * (0.43 + rand() * 0.025)), peak * 0.84],
          [x, side * (dist + 7 + h * 0.8), peak],
        ];
        if (prev)
          for (let j = 0; j < 4; j++) {
            let color =
              j === 0
                ? new T.Color(0x9b9681)
                : j === 2 && k > 0
                  ? tint.clone().lerp(new T.Color(0x867468), 0.5)
                  : tint;
            let f = 0.74 + rand() * 0.21 + (side === -1 ? 0.15 : 0);
            tri(prev[j], col[j], col[j + 1], color, f);
            tri(prev[j], col[j + 1], prev[j + 1], color, f + 0.07);
          }
        prev = col;
      }
    }
  }
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.Float32BufferAttribute(xyz, 3));
  geo.setAttribute("color", new T.Float32BufferAttribute(rgb, 3));
  const rock = new T.MeshBasicMaterial({
    side: T.DoubleSide,
    vertexColors: true,
  });
  rock.onBeforeCompile = (shader) => {
    shader.uniforms.grain = { value: grain };
    shader.vertexShader =
      "varying vec3 point;\n" +
      shader.vertexShader.replace(
        "#include <begin_vertex>",
        "#include <begin_vertex>\npoint=position;",
      );
    shader.fragmentShader =
      "varying vec3 point;uniform sampler2D grain;\n" +
      shader.fragmentShader.replace(
        "#include <color_fragment>",
        `
    #include <color_fragment>
    vec2 p=vec2(point.x,point.z);
    float strata=texture2D(grain,p*vec2(.002,.012)).r;
    float scree=texture2D(grain,p*vec2(.011,.003)).r;
    float grit=texture2D(grain,p*vec2(.045,.065)).r;
    diffuseColor.rgb*=.28+.39*strata+.54*scree+.66*grit;
   `,
      );
  };
  scene.add(new T.Mesh(geo, rock));
  // An atlas of procedural bristled fir silhouettes with a shaded trunk.
  const sheet = document.createElement("canvas");
  sheet.width = 1024;
  sheet.height = 384;
  const pen = sheet.getContext("2d");
  for (let t = 0; t < 8; t++) {
    const x = 64 + 128 * t;
    pen.fillStyle = "#322c22";
    pen.fillRect(x - 2, 8, 4, 376);
    for (let i = 0; i < 450; i++) {
      const y = 345 - i * 0.76,
        sign = rand() < 0.5 ? -1 : 1;
      const w = sign * (y * 0.145 + 2) * (0.25 + rand() * 0.79);
      pen.strokeStyle =
        rand() < 0.14 ? "#668054" : sign < 0 ? "#314e3c" : "#173835";
      pen.lineWidth = 1 + rand() * 4;
      pen.beginPath();
      pen.moveTo(x, y);
      pen.lineTo(x + w, y + Math.abs(w) * 0.63);
      for (let j = 0; j < 9; j++) {
        const d = rand();
        pen.moveTo(x + w * d, y + Math.abs(w) * d * 0.63);
        pen.lineTo(
          x + w * d + sign * rand() * 9,
          y + Math.abs(w) * d * 0.63 + rand() * 14 - 4,
        );
      }
      pen.stroke();
    }
  }
  const map = new T.CanvasTexture(sheet);
  map.colorSpace = T.SRGBColorSpace;
  const p = [],
    uv = [],
    colors = [],
    idx = [];
  for (const side of [-1, 1])
    for (let i = 0; i < 12000; i++) {
      const x = rand() * 1600 - 550,
        depth = rand() ** 1.4 * 50 + 2.5,
        y = side * (bank + depth);
      const z = Math.min(2.25, depth * 0.18) - 0.46;
      const h =
        (2.6 + rand() ** 2 * 6) *
        (0.78 + 0.38 * Math.cos(0.092 * x)) *
        Math.min(1, 0.32 + 0.05 * depth);
      const w = h * 0.2,
        t = Math.floor(rand() * 8) / 8,
        shade = 0.6 + rand() * 1.06;
      const a = p.length / 3;
      p.push(x - w, y, z, x + w, y, z, x + w, y, z + h, x - w, y, z + h);
      uv.push(t, 0, t + 0.125, 0, t + 0.125, 1, t, 1);
      idx.push(a, a + 1, a + 2, a, a + 2, a + 3);
      for (let v = 0; v < 4; v++) colors.push(shade, shade, shade);
    }
  const trees = new T.BufferGeometry();
  trees.setAttribute("position", new T.Float32BufferAttribute(p, 3));
  trees.setAttribute("uv", new T.Float32BufferAttribute(uv, 2));
  trees.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
  trees.setIndex(idx);
  scene.add(
    new T.Mesh(
      trees,
      new T.MeshBasicMaterial({
        map,
        vertexColors: true,
        alphaTest: 0.29,
        side: T.DoubleSide,
      }),
    ),
  );
}

// Both the stand-alone simulator and the station use the same CAD selection.
export function installedKit(production,storm=false){
  const {K1,Spar,Rudder,W1G,Radio,Rig960,Rig720,Shoulders}=production.roots;
  const kit=storm?production.storm:production.normal;
  return {...kit, headDeltaMm:kit.face-production.normal.face, feedDeltaMm:kit.feed-production.normal.feed,
    roots: {K1,Spar,Rudder,W1G,Radio,Wing:storm?Rig720:Rig960,...(storm?{Saddles:Shoulders}:{})}};
}
export function river(canvas, c, array, windHead, atlas, { docked = false } = {}) {
  const renderer = new T.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(39, 1, 0.025, atlas ? 34000 : 2800),
    reflected = camera.clone();
  const target = new T.WebGLRenderTarget(576, 320);
  const gl = renderer.getContext();
  let pending = null;
  camera.up.set(0, 0, 1);
  reflected.up.set(0, 0, -1);
  scene.fog = new T.FogExp2(0xc4d9e4, 0.00214);
  const light = new T.DirectionalLight(0xfff0d8, 2.5);
  light.position.copy(sun);
  scene.add(
    light,
    light.target,
    new T.HemisphereLight(0xe7f4ff, 0x90b0bc, 2.38),
  );
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  light.castShadow = true;
  const shadowSize = docked ? 512 : 1024;
  light.shadow.mapSize.set(shadowSize, shadowSize);
  // The mirror and main camera share a single scene and directional light.
  // Draw the one shadow map once per display frame, including after a reset.
  if (docked) renderer.shadowMap.autoUpdate = false;
  Object.assign(light.shadow.camera, {
    left: -1,
    right: 1,
    top: 1,
    bottom: -1,
    near: 0.5,
    far: 7,
  });
  light.shadow.camera.updateProjectionMatrix();
  light.shadow.normalBias = 0.002;
  const rand = randomSource(),
    grain = new T.DataTexture(
      Uint8Array.from({ length: 65536 }, () => rand() * 256),
      256,
      256,
      T.RedFormat,
    );
  grain.wrapS = grain.wrapT = T.RepeatWrapping;
  grain.magFilter = T.LinearFilter;
  grain.minFilter = T.LinearMipMapLinearFilter;
  grain.generateMipmaps = true;
  grain.needsUpdate = true;
  const atmosphere = { sun: { value: sun }, grain: { value: grain } };
  const sky = new T.Mesh(
    new T.SphereGeometry(atlas ? 27000 : 2200, 36, 20),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: atmosphere,
      vertexShader:
        "varying vec3 wp;void main(){wp=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}",
      fragmentShader:
        common +
        "void main(){gl_FragColor=vec4(sky(normalize(wp-cameraPosition)),1.);}",
    }),
  );
  scene.add(sky);
  let boat;
  const field = meshField(),
    grid = new T.PlaneGeometry(1, 1, field.n - 1, field.n - 1);
  grid.setAttribute("position", new T.BufferAttribute(field.positions, 3));
  grid.setAttribute("slope", new T.BufferAttribute(field.slopes, 2));
  const u = {
    ...atmosphere,
    reflection: { value: target.texture },
    mirror: { value: new T.Matrix4() },
    elapsed: { value: 0 },
    boat: { value: new T.Vector2() },
    heading: { value: new T.Vector2() },
    wind: { value: new T.Vector2() },
    speed: { value: 0 },
    hull: { value: 1 },
    bank: { value: 0 },
  };
  const water = new T.Mesh(
    grid,
    new T.ShaderMaterial({
      uniforms: u,
      vertexShader: waterVertex,
      fragmentShader: waterFragment,
      side: T.DoubleSide,
    }),
  );
  water.frustumCulled = false;
  scene.add(water);
  let actor,
    second,
    world,
    site,
    land = new T.Group(),
    last,
    view = "Chase",
    turn = 0,
    pitch = 0,
    distance = 1,
    drag = null,
    dirty = true;
  scene.add(land);
  function release(group) {
    group.traverse((o) => {
      o.geometry?.dispose();
      o.material?.map?.dispose();
      o.material?.dispose();
    });
  }
  function setup(w, other, reach, alternate) {
    if (boat) {
      scene.remove(boat.root);
      release(boat.root);
    }
    const head = alternate
      ? {
          ...windHead,
          cad: {
            ...windHead.cad,
            face: alternate.face,
            headDeltaMm: alternate.headDeltaMm,
            feedDeltaMm: alternate.feedDeltaMm,
            roots: alternate.bodies ? alternate.roots : { ...windHead.cad.roots, ...alternate.roots },
          },
        }
      : windHead;
    boat = vessel({ ...c, array, windHead: head, exterior: docked });
    canvas.dataset.cadBodies=alternate?.bodies??"";
    scene.add(boat.root);
    boat.root.traverse((o) => {
      if (o.isMesh) o.castShadow = o.receiveShadow = true;
    });
    {
      release(land);
      land.clear();
      site = at(atlas, reach);
      scene.fog.density = site ? 0.000235 : 0.00214;
      if (site) {
        land.add(
          landscape(atlas, site, () => {
            dirty = true;
          }),
        );
      } else if (reach) {
        // Only the physical scene sees the shifted shoreline. Chart controls
        // and vessel planning continue to read the packaged survey.
        for (const [x, y, u, v, , kind] of reach.truth) {
          if (kind !== 2 && kind !== 3) continue;
          const bank = kind === 2;
          const patch = new T.Mesh(
            new T.BoxGeometry(u - x, v - y, bank ? 1.6 : 0.09),
            new T.MeshStandardMaterial({ color: bank ? 0x907c52 : 0x679b40 }),
          );
          patch.position.set((x + u) / 2, (y + v) / 2, bank ? 0 : 0.015);
          land.add(patch);
        }
      } else terrain(land, w.scenario.bank, grain);
    }
    world = w;
    last = null;
    if (actor) {
      scene.remove(actor);
      release(actor);
      actor = null;
    }
    if (w.scenario.actor) {
      actor = contact(w.scenario.actor);
      scene.add(actor);
    }
    if (second) {
      scene.remove(second);
      release(second);
      second = null;
    }
    if (other) {
      second = contact(other);
      scene.add(second);
    }
    u.bank.value = site ? 1e6 : w.scenario.bank;
    dirty = true;
  }
  function reset(name) {
    view = name;
    turn = 0;
    pitch = 0;
    distance = 1;
    dirty = true;
  }
  const size = new ResizeObserver(() => {
    dirty = true;
  });
  size.observe(canvas);
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    drag = [e.clientX, e.clientY];
  };
  canvas.onlostpointercapture = () => {
    drag = null;
  };
  canvas.onpointermove = (e) => {
    if (!drag) return;
    turn -= (e.clientX - drag[0]) * 0.008;
    pitch = Math.min(
      1.21,
      Math.max(-0.145, pitch + (e.clientY - drag[1]) * 0.005),
    );
    drag = [e.clientX, e.clientY];
    dirty = true;
  };
  canvas.onwheel = (e) => {
    e.preventDefault();
    distance = Math.max(
      0.51,
      Math.min(9, distance * Math.exp(e.deltaY * 0.001)),
    );
    dirty = true;
  };
  function draw(f, observerNs) {
    // After an isolated stress trial has stopped, only its exported wave
    // realization may be sampled further. Keep the actual final frame intact.
    const observer = observerNs != null;
    if (!dirty && observer && last?.ns === observerNs && last !== f) return;
    const sample = observer
      ? { p: [0, 0, 0], ns: observerNs, eta: elevation(world.waves, 0, 0, observerNs) }
      : f;
    if (!dirty && last === sample) return;
    const width = canvas.clientWidth,
      height = canvas.clientHeight;
    if (!width || !height) return;
    // A busy GPU must not serialise the simulation workers behind a queue
    // of obsolete pictures. Always draw the next available current frame.
    // Camera inputs and vessel changes redraw even if a frame is pending.
    if (pending) {
      if (!dirty && gl.clientWaitSync(pending, 0, 0) === gl.TIMEOUT_EXPIRED) return;
      gl.deleteSync(pending);
      pending = null;
    }
    const ratio = Math.min(
      1.7,
      devicePixelRatio,
      Math.sqrt(2500000 / (width * height)),
    );
    if (renderer.getPixelRatio() !== ratio) renderer.setPixelRatio(ratio);
    if (
      canvas.width !== Math.floor(width * ratio) ||
      canvas.height !== Math.floor(height * ratio)
    )
      renderer.setSize(width, height, false);
    camera.aspect = width / height;
    if (docked) {
      // A rippled reflection cannot resolve more detail than the viewport.
      // Round to tiles to limit reallocation while dragging the divider.
      target.setSize(
        Math.min(576, 32 * Math.ceil(canvas.width / 48)),
        Math.min(320, 32 * Math.ceil(canvas.height / 48)),
      );
    }
    const [x, y, z] = sample.p;
    boat.root.visible = !observer;
    if (!observer) boat.pose(f);
    const angle =
      turn +
      (observer
        ? world.scenario.direction + 1.04
        : view === "Reach" && site
        ? site.id === 10
          ? -0.92
          : site.id === 15
            ? -1.3
            : Math.PI * 0.52
        : f.yaw +
          (view === "Beam" ? -1.57 : view === "Chase" ? 2.34 : -Math.PI));
    const a = Math.min(
      1.54,
      (observer ? 0.35 : view === "Aerial" ? 1.31 : view === "Bow" ? 0.02 : 0.107) + pitch,
    );
    const d =
      distance *
      (observer
        ? 14
        : view === "Aerial"
        ? 15
        : view === "Bow"
          ? 0.41
          : view === "W1G"
            ? 0.32
            : view === "Reach"
              ? 4.7
              : 3.13) *
      Math.max(1, 0.67 / camera.aspect);
    // Keep close views at their original clearance, and recover depth
    // precision for the thin CAD skin at chase and overview distances.
    if (docked) camera.near = Math.max(0.025, Math.min(0.32, d * 0.075));
    camera.updateProjectionMatrix();
    const aim = new T.Vector3(
      x,
      y,
      z + (observer ? 0 : view === "Aerial" ? 0.02 : view === "Bow" ? 0.35 : 0.501),
    );
    if (!observer && view === "W1G") {
      boat.head.localToWorld(
        aim.set(0, 0, windHead.dimensions.acousticPathM / 2000),
      );
    } else if (!observer && view === "Bow") {
      aim.x += 0.64 * Math.cos(f.yaw);
      aim.y += 0.64 * Math.sin(f.yaw);
    }
    camera.position
      .copy(aim)
      .addScaledVector(
        new T.Vector3(
          Math.cos(a) * Math.cos(angle),
          Math.cos(a) * Math.sin(angle),
          Math.sin(a),
        ),
        d,
      );
    camera.position.z = observer
      ? Math.max(2.5, camera.position.z)
      : Math.max(
          camera.position.z,
          0.18 + elevation(world.waves, camera.position.x, camera.position.y, f.ns),
        );
    camera.lookAt(aim);
    const err = field.update(world.waves, sample, Math.max(1, d / 8), !!site);
    if (!(err <= c.parity)) throw Error("Hull / surface time mismatch");
    grid.attributes.position.needsUpdate =
      grid.attributes.slope.needsUpdate = true;
    water.position.set(x, y, 0);
    u.elapsed.value = sample.ns * 1e-9;
    u.hull.value = observer ? 0 : 1;
    u.boat.value.set(x, y);
    u.heading.value.set(Math.cos(f.yaw), Math.sin(f.yaw));
    u.wind.value.fromArray(observer ? world.scenario.wind : f.wind);
    u.speed.value = observer ? 0 : Math.hypot(...f.water_relative_flu.slice(0, 2));
    light.position.copy(sun).multiplyScalar(3).add(boat.root.position);
    light.target.position.copy(boat.root.position);
    if (actor) actor.visible = !observer;
    if (actor && !observer) {
      actor.position.fromArray(f.actor);
      actor.position.z = elevation(world.waves, ...f.actor.slice(0, 2), f.ns);
    }
    if (second) second.visible = !observer;
    if (second && !observer) {
      second.position.fromArray(f.second_actor);
      second.position.z = elevation(
        world.waves,
        ...f.second_actor.slice(0, 2),
        f.ns,
      );
    }
    // Reflect the scene about the mean plane. Surface normals distort this
    // radiance sample. No second displacement or secondary simulation clock.
    reflected.projectionMatrix.copy(camera.projectionMatrix);
    reflected.position.copy(camera.position);
    reflected.position.z *= -1;
    aim.z *= -1;
    reflected.lookAt(aim);
    reflected.updateMatrixWorld();
    u.mirror.value.multiplyMatrices(
      reflected.projectionMatrix,
      reflected.matrixWorldInverse,
    );
    water.visible = sky.visible = false;
    renderer.setRenderTarget(target);
    if (docked) renderer.shadowMap.needsUpdate = true;
    renderer.render(scene, reflected);
    water.visible = sky.visible = true;
    renderer.setRenderTarget(null);
    renderer.render(scene, camera);
    if (docked && gl.fenceSync)
      pending = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    canvas.dataset.ns = f.ns;
    if (observer) canvas.dataset.waveNs = observerNs;
    else delete canvas.dataset.waveNs;
    canvas.dataset.error = err;
    last = sample;
    dirty = false;
  }
  return {
    setup,
    draw,
    reset,
    dispose() {
      size.disconnect();
      if (pending) gl.deleteSync(pending);
      release(scene);
      target.dispose();
      grain.dispose();
      renderer.dispose();
    },
  };
}
