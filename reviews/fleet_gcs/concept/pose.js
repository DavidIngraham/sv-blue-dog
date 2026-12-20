// Canonical source in projects/shore/web/pose.js. Stage the offline copy
// with uv run python -m reviews.fleet_gcs.pose --write.
// Operational receipt display. FLU body +X bow, +Y port, +Z up. Heading
// is clockwise true degrees. All other angles are radians. Distances in m.
// The independent simulation viewport and environment never enter this path.
(function (root) {
  "use strict";
  const pi = Math.PI,
    rad = pi / 180,
    tau = 2 * pi;
  const { sin, cos } = Math,
    finite = Number.isFinite;
  const add = (a, b) => a.map((v, i) => v + b[i]);
  const sub = (a, b) => a.map((v, i) => v - b[i]);
  const dot = (a, b) => a.reduce((t, v, i) => t + v * b[i], 0);
  const cross = ([x, y, z], [a, b, c]) => [
    y * c - z * b,
    z * a - x * c,
    x * b - y * a,
  ];
  const clamp = (v, a, b) => Math.max(a, Math.min(v, b));
  const xyz = (p, angle, x = 0) => {
    const c = cos(angle),
      s = sin(angle),
      dx = p[0] - x;
    return [x + dx * c - p[1] * s, dx * s + p[1] * c, p[2]];
  };
  const rotatingRig = ["sail", "wind", "shaft", "modem"];
  const faults = new Map([
    ["wind", "Wind sensor"],
    ["modem", "Cat-M"],
    ["leak", "Leak"],
    ["rudder", "Helm"],
  ]);
  const status = (m, role) =>
    rotatingRig.includes(role) ? m.wing : role === "rudder" ? m.rudder : 0;

  // Pose math kept explicit so we can check handedness and pivots against the
  // assembly outside WebGL. GL matrices below are flattened column by column.
  function transform(g, f) {
    if (
      !f ||
      f.valid === false ||
      (f.model && f.model !== g.model) ||
      ![f.heading, f.roll, f.pitch].every(finite)
    )
      return null;
    const yaw = (90 - f.heading) * rad;
    const pitch = (p) => [
      p[0] * cos(f.pitch) - p[2] * sin(f.pitch),
      p[1],
      p[2] * cos(f.pitch) + p[0] * sin(f.pitch),
    ];
    const rotate = ([x, y, z]) =>
      xyz(
        pitch([
          x,
          y * cos(f.roll) - z * sin(f.roll),
          y * sin(f.roll) + z * cos(f.roll),
        ]),
        yaw,
      );
    const base = [
      0,
      0,
      g.cg[2] - g.waterline + (finite(f.heave) ? f.heave : 0),
    ];
    const matrices = {};
    function frame(role) {
      const angle = status(f, role);
      if (!finite(angle)) return null;
      const anchor =
        role === "rudder" ? g.helm : rotatingRig.includes(role) ? g.mast : 0;
      const key = String(anchor);
      if (!matrices[key]) {
        const column = (p) => rotate(xyz(p, angle));
        const offset = add(
          base,
          rotate(sub(xyz([0, 0, 0], angle, anchor), g.cg)),
        );
        const matrix = [
          column([1, 0, 0]),
          column([0, 1, 0]),
          column([0, 0, 1]),
        ];
        matrices[key] = {
          matrix,
          offset,
          point: (p) => add(offset, rotate(xyz(p, angle))),
        };
      }
      return matrices[key];
    }
    function point(role, p) {
      return frame(role)?.point(p) ?? null;
    }
    function locate(id) {
      const entry = Array.from(faults).find(([, n]) => n === id);
      return entry && g.anchors[id] ? point(entry[0], g.anchors[id]) : null;
    }
    return { frame, point, locate, yaw, base };
  }

  // Earth-fixed after selection. A new receipt must not re-center the camera
  // on the current wave or suppress yaw by rotating the viewpoint with it.
  function camera(w, h, az, alt, zoom, focus = [0, 0, 0.365]) {
    const right = [cos(az), sin(az), 0];
    const eye = [sin(az) * cos(alt), -cos(az) * cos(alt), sin(alt)];
    const up = cross(eye, right);
    const px = Math.min(w / 1.97, h / 2.07) * zoom;
    const project = (p) => {
      const d = sub(p, focus);
      return [w / 2 + px * dot(d, right), h / 2 - px * dot(d, up)];
    };
    return { right, up, eye, px, project, focus, w, h };
  }

  const vertex = `
in vec3 position;
uniform mat3 body;
uniform vec3 origin;
uniform vec3 eye;
uniform vec3 right;
uniform vec3 up;
uniform vec3 focus;
uniform vec2 scale;
out vec3 world;
out vec3 part;
void main(){
  world=body*position+origin;
  part=position;
  vec3 v=world-focus;
  gl_Position=vec4(scale*vec2(dot(v,right),dot(v,up)),-dot(v,eye)*.25,1.);
}`;

  // Broad key and rim with a cool underwater cue. The amber wing wrap, actual
  // blue solar cuts and dark teal hull retain their CAD material families.
  const fragment = `
in vec3 world;
in vec3 part;
uniform vec3 eye;
uniform vec3 right;
uniform vec3 color;
uniform int role;
uniform bool datum;
uniform bool alert;
uniform bool stale;
out vec4 frag;
void main(){
 vec3 n=normalize(cross(dFdx(world),dFdy(world)));
 if(dot(n,eye)<0.)n=-n;
 vec3 light=normalize(-.49*right+.48*eye+vec3(.0,.0,1.0));
 float sky=.5+.5*n.z;
 float lambert=max(.0,dot(n,light));
 float rim=pow(1.-max(.0,dot(eye,n)),3.);
 vec3 r=reflect(-eye,n);
 float shine=pow(max(.0,dot(r,light)),31.);
 vec3 c=color;
 if(role==1){ // Hull coating and sheer contrast
   c=mix(c,vec3(.13,.45,.61),smoothstep(.01,.1,part.z));
   c=mix(c,vec3(.84,.92,.90),smoothstep(.102,.105,part.z));
   if(n.z>.79 && part.z>.12)c=vec3(.67,.76,.79);
 }
 if(role==2){ // Delineate the airfoil's leading edge with a highlight
   c*=1.06+.13*smoothstep(-.02,.25,part.x)+.10*smoothstep(.13,1.09,part.z);
   c=mix(c,vec3(1.,.81,.3),smoothstep(.25,.272,part.x));
 }
 if(role==3){
   c=mix(c,vec3(.105,.32,.59),.55+.25*sin(27.*part.x));
   shine+=.15*smoothstep(-.4,.85,r.z);
 }
 if(role==4)c=mix(c,vec3(.95,.64,.28),.37);
 vec3 rgb=c*(vec3(.51,.62,.69)+vec3(.53,.47,.4)*lambert+.16*sky)
         +vec3(.56,.82,.98)*(.32*rim+.36*shine);
 if(datum){
   float water=1.-smoothstep(-.012,.0,world.z);
   rgb=mix(rgb,rgb*vec3(.75,.96,1.12)+vec3(.008,.075,.11),water);
   float stripe=1.-smoothstep(.002,.009+fwidth(world.z),abs(world.z));
   if(role==1)rgb=mix(rgb,vec3(.44,.88,.93),stripe*.82);
 }
 if(alert)rgb=vec3(.81,.075,.11)+vec3(.18,.22,.16)*lambert+vec3(.17,.29,.27)*rim;
 if(stale)rgb=mix(vec3(dot(rgb,vec3(.25,.64,.11))),rgb,.19)*.72;
 frag=vec4(rgb,1.);
}`;

  function model(g) {
    const c = document.createElement("canvas");
    const gl = c.getContext("webgl2", {
      antialias: true,
      alpha: true,
      premultipliedAlpha: true,
      powerPreference: "low-power",
    });
    if (!gl) return null;
    const program = gl.createProgram();
    for (const [kind, text] of [
      [gl.VERTEX_SHADER, vertex],
      [gl.FRAGMENT_SHADER, fragment],
    ]) {
      const sh = gl.createShader(kind);
      gl.shaderSource(sh, "#version 300 es\nprecision highp float;\n" + text);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS))
        throw Error(gl.getShaderInfoLog(sh));
      gl.attachShader(program, sh);
      gl.deleteShader(sh);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS))
      throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const uniforms = Object.fromEntries(
      "body origin eye right up focus scale color role datum alert stale"
        .split(" ")
        .map((k) => [k, gl.getUniformLocation(program, k)]),
    );
    const decode = (s) =>
      Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer;
    const all = [],
      indices = [],
      groups = [];
    for (const [name, rgb, positions, faces] of g.groups) {
      const start = indices.length,
        base = all.length / 3;
      for (const n of new Int16Array(decode(positions))) all.push(n / g.scale);
      for (const n of new Uint16Array(decode(faces))) indices.push(n + base);
      const color = [16, 8, 0].map((k) => ((rgb >> k) & 255) / 255);
      const style = { hull: 1, sail: 2, cell: 3, rudder: 4 }[name] || 0;
      groups.push({ name, color, style, start, count: indices.length - start });
    }
    const points = gl.createBuffer(),
      triangles = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, points);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(all), gl.STATIC_DRAW);
    const at = gl.getAttribLocation(program, "position");
    gl.vertexAttribPointer(at, 3, gl.FLOAT, false, 0, 0);
    gl.enableVertexAttribArray(at);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, triangles);
    gl.bufferData(
      gl.ELEMENT_ARRAY_BUFFER,
      new Uint32Array(indices),
      gl.STATIC_DRAW,
    );
    function paint(ctx, pose, f, view) {
      const { eye, right, up, px, w, h, focus } = view;
      if (c.width !== ctx.canvas.width) c.width = ctx.canvas.width;
      if (c.height !== ctx.canvas.height) c.height = ctx.canvas.height;
      gl.viewport(0, 0, c.width, c.height);
      gl.clearColor(0, 0, 0, 0);
      gl.enable(gl.DEPTH_TEST);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(uniforms.eye, eye);
      gl.uniform3fv(uniforms.right, right);
      gl.uniform3fv(uniforms.up, up);
      gl.uniform3fv(uniforms.focus, focus);
      gl.uniform2f(uniforms.scale, (2 * px) / w, (2 * px) / h);
      gl.uniform1i(uniforms.datum, finite(f.heave));
      gl.uniform1i(uniforms.stale, !!f.stale);
      for (const { name, color, style, start, count } of groups) {
        const frame = pose.frame(name);
        if (!frame) continue;
        gl.uniformMatrix3fv(uniforms.body, false, frame.matrix.flat());
        gl.uniform3fv(uniforms.origin, frame.offset);
        gl.uniform3fv(uniforms.color, color);
        gl.uniform1i(uniforms.role, style);
        gl.uniform1i(
          uniforms.alert,
          faults.has(name) && f.faults?.includes(faults.get(name)) === true,
        );
        gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 4 * start);
      }
      ctx.drawImage(c, 0, 0, w, h);
    }
    function dispose() {
      gl.deleteBuffer(points);
      gl.deleteBuffer(triangles);
      gl.deleteProgram(program);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    }
    return { paint, dispose, lost: () => gl.isContextLost() };
  }

  // Draw screen-space instrument marks anchored to the very same 3D transform.
  // The datum is the loaded, mean water level. No simulated waves or camera bob.
  function line(ctx, a, b, color, width = 1) {
    ctx.lineWidth = width;
    ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.moveTo(...a);
    ctx.lineTo(...b);
    ctx.stroke();
  }
  function dotMark(ctx, x, y, r, fill, stroke, thickness = 1) {
    ctx.beginPath();
    ctx.arc(x, y, r, 0, tau);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.lineWidth = thickness;
      ctx.strokeStyle = stroke;
      ctx.stroke();
    }
  }
  function underlay(ctx, v, pose, f) {
    const { w, h, px, project } = v;
    const ocean = ctx.createLinearGradient(0, 0, 0, h);
    ocean.addColorStop(0, "#0a1825");
    ocean.addColorStop(0.68, "#163445");
    ocean.addColorStop(1, "#0b1b2a");
    ctx.fillStyle = ocean;
    ctx.fillRect(0, 0, w, h);
    if (!pose || !finite(f.heave)) return;
    const p = (x, y) => project([x, y, 0]);
    const [ox, oy] = p(0, 0);
    const fade = ctx.createRadialGradient(ox, oy, 0.1 * px, ox, oy, 1.16 * px);
    fade.addColorStop(0, "#85c3d359");
    fade.addColorStop(0.6, "#82bdd337");
    fade.addColorStop(1, "#71b8ca00");
    if (Math.abs(v.eye[2]) > 0.09) {
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(ox, oy, px * 1.16, 1.16 * px * Math.abs(v.eye[2]), 0, 0, tau);
      ctx.clip();
      for (let i = -10; i <= 10; i++) {
        const d = i / 10;
        for (const s of [false, true])
          line(
            ctx,
            s ? p(-1.1, d) : p(d, -1.1),
            s ? p(1.1, d) : p(d, 1.1),
            fade,
            i % 5 === 0 ? 0.98 : 0.53,
          );
      }
      ctx.restore();
    }
    const polar = (r, a) => p(r * sin(a), r * cos(a));
    ctx.beginPath();
    ctx.ellipse(ox, oy, 0.82 * px, 0.82 * px * Math.abs(v.eye[2]), 0, 0, tau);
    ctx.strokeStyle = "#74bcd662";
    ctx.lineWidth = 0.84;
    ctx.stroke();
    for (let i = 0; i < 72; i++) {
      const a = i * 5 * rad;
      line(
        ctx,
        polar(0.82, a),
        polar(i % 9 === 0 ? 0.9 : i % 3 === 0 ? 0.867 : 0.843, a),
        i === 0 ? "#8de7ff" : i % 9 === 0 ? "#acc8d9b0" : "#8bc3d666",
        i % 9 === 0 ? 1.3 : 0.75,
      );
    }
    const az = pi / 2 - pose.yaw;
    line(ctx, polar(0.76, az), polar(0.895, az), "#5be2ec", 1.2);
    const m = polar(0.91, az);
    for (const side of [-1, 1])
      line(ctx, m, polar(0.856, az + side * 0.026), "#5be2ec", 1.4);
    const north = polar(0.958, 0);
    if (north[1] < h - 13 && north[1] > 7 && north[0] > 9 && north[0] < w - 9) {
      ctx.font = "bold " + (h < 200 ? 9 : 11) + "px system-ui";
      ctx.fillStyle = "#80bcd2";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("N", ...north);
    }
    // A fixed vertical scale, one minor graduation per 5 cm. A receive-time
    // heave tick moves in real units alongside the horizontal reference.
    const x = w - 15,
      mark = oy - f.heave * px * Math.hypot(v.up[2], v.right[2]);
    if (h > 140 && Math.abs(v.up[2]) > 0.26) {
      const dy = px * 0.05 * v.up[2];
      for (let k = -3; k <= 3; k++)
        line(
          ctx,
          [x - (k === 0 ? 10 : 4), oy - k * dy],
          [x, oy - k * dy],
          k === 0 ? "#a6c2d0" : "#85b1bf8a",
        );
      line(ctx, [x - 12, mark], [x, mark], "#60dceb", 1.8);
    }
  }

  function flag(ctx, v, point, index) {
    const [sx, sy] = v.project(point),
      r = v.h < 210 ? 5.2 : 7.2;
    const x = clamp(sx, 12, v.w - 12),
      y = clamp(sy, 13, v.h - 14);
    const side = x < v.w * 0.5 ? -1 : 1;
    const destX = clamp(x + side * r * (3.4 + index * 0.44), 10, v.w - 10);
    const destY = clamp(y + (y > v.h * 0.52 ? -1 : 1) * r * 1.61, 14, v.h - 15);
    const a = [x, y],
      b = [destX, destY];
    line(ctx, a, b, "#2e1223", 3.3);
    line(ctx, a, b, "#ff776f", 1.2);
    dotMark(ctx, x, y, r, "#ff4a442f", "#ff6559", 1.7);
    dotMark(ctx, x, y, 1.55, "#fff8ee");
    // Sharp corners and a leader distinguish faults from round light glows,
    // even with the port symbol lit or without colour discrimination.
    ctx.save();
    ctx.translate(destX, destY);
    ctx.rotate(pi / 4);
    ctx.fillStyle = "#b82b24";
    ctx.strokeStyle = "#ffe4a5";
    ctx.lineWidth = 1.4;
    ctx.fillRect(-r, -r, 2 * r, 2 * r);
    ctx.strokeRect(-r, -r, 2 * r, 2 * r);
    ctx.restore();
    ctx.fillStyle = "#ffffff";
    ctx.font = "900 " + r * 1.8 + "px system-ui";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("!", destX, destY + 0.22);
  }
  function lamps(ctx, pose, v) {
    // Overlay symbols for a single reported group bit, never claims about
    // fixture coordinates, visibility sectors or the separate BD-53 status LED.
    const symbols = [
      [[0.29, 0.144, 0.129], "#ff3039", "#ff9991"],
      [[0.29, -0.144, 0.129], "#12ef8b", "#96ffca"],
      [[-0.61, 0, 0.129], "#daecff", "#ffffff"],
    ];
    const core = clamp(0.021 * v.px, 2.2, 4.3);
    for (const [location, base, rim] of symbols) {
      const [x, y] = v.project(pose.point("hull", location));
      const g = ctx.createRadialGradient(x, y, core * 0.7, x, y, core * 5.8);
      g.addColorStop(0, base + "ef");
      g.addColorStop(0.36, base + "67");
      g.addColorStop(1, base + "00");
      dotMark(ctx, x, y, core * 5.8, g);
      dotMark(ctx, x, y, core * 1.46, base, rim, 1.1);
      dotMark(ctx, x, y, core * 0.62, "#ffffff");
    }
  }

  // Attach to a CSS-sized 2D canvas. Each draw takes a complete normalized
  // receipt. Missing actuators stay hidden and unknown faults stay unlocated.
  // Dispose when retiring the host, not when temporarily moving a dock.
  function poseView(g, canvas) {
    const ctx = canvas.getContext("2d");
    let renderer = null;
    if (g && ctx) {
      try {
        renderer = model(g);
      } catch {
        console.warn("Vessel renderer unavailable");
      }
    }
    let f = {},
      pose = null,
      az = 0,
      alt = 0,
      zoom = 1,
      below = false,
      drag = null,
      disposed = false,
      last = null;
    function start(under) {
      below = under;
      az = (pose?.yaw ?? 0) - (under ? 0.68 : 0.41);
      alt = under ? -0.67 : 0.56;
      zoom = under ? 1.67 : 1;
    }
    function repaint() {
      const w = canvas.clientWidth,
        h = canvas.clientHeight;
      if (disposed || !w || !h || !ctx) return;
      const ratio = clamp(globalThis.devicePixelRatio || 1, 2, 3);
      if (
        canvas.width !== Math.round(w * ratio) ||
        canvas.height !== Math.round(h * ratio)
      ) {
        canvas.width = Math.round(w * ratio);
        canvas.height = Math.round(h * ratio);
      }
      ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0);
      const focus = below ? xyz([-0.2, 0, -0.06], pose?.yaw ?? 0) : undefined;
      const view = camera(w, h, az, alt, zoom, focus);
      underlay(ctx, view, pose, f);
      if (!pose || !renderer || renderer.lost()) return;
      renderer.paint(ctx, pose, f, view);
      if (f.navLights === true && !f.stale) lamps(ctx, pose, view);
      let j = 0;
      for (const id of f.faults || []) {
        const point = pose.locate(id);
        if (point) flag(ctx, view, point, j++);
      }
    }
    function draw(frame) {
      const next = {
        ...frame,
        faults: Array.isArray(frame?.faults) ? frame.faults.slice() : null,
      };
      const switched = f.vessel !== next.vessel;
      const available = !!pose;
      f = next;
      pose = renderer && !renderer.lost() ? transform(g, f) : null;
      if (switched || (!available && pose)) start(false);
      const key = JSON.stringify([
        f.vessel,
        f.valid,
        f.roll,
        f.pitch,
        f.heading,
        f.heave,
        f.wing,
        f.rudder,
        f.stale,
        f.faults,
        f.navLights,
        canvas.clientWidth,
        canvas.clientHeight,
        !!pose,
      ]);
      if (key !== last) {
        last = key;
        repaint();
      }
      return {
        absent: !pose,
        unlocated: (f.faults || []).filter((id) => !pose?.locate(id)),
      };
    }
    function reset() {
      start(false);
      repaint();
    }
    function underside() {
      start(true);
      repaint();
    }
    const events = new AbortController();
    const on = (name, fn) =>
      canvas.addEventListener(name, fn, {
        signal: events.signal,
        passive: false,
      });
    canvas.style.touchAction = "none";
    on("pointerdown", (e) => {
      if (e.button !== 0) return;
      drag = { x: e.clientX, y: e.clientY, az, alt, id: e.pointerId };
      canvas.setPointerCapture(e.pointerId);
    });
    on("pointermove", (e) => {
      if (e.pointerId !== drag?.id) return;
      az = drag.az - (e.clientX - drag.x) * 0.014;
      alt = clamp(drag.alt + (e.clientY - drag.y) * 0.012, -1.47, 1.47);
      repaint();
    });
    on("lostpointercapture", () => (drag = null));
    on("dblclick", reset);
    on("wheel", (e) => {
      e.preventDefault();
      zoom = clamp(zoom * Math.exp(-0.0015 * e.deltaY), 0.64, 3.5);
      repaint();
    });
    on("keydown", (e) => {
      switch (e.key) {
        case "ArrowLeft":
          az += 0.16;
          break;
        case "ArrowRight":
          az -= 0.16;
          break;
        case "ArrowUp":
          alt = clamp(alt + 0.12, -1.47, 1.47);
          break;
        case "ArrowDown":
          alt = clamp(alt - 0.12, -1.47, 1.47);
          break;
        case "+":
        case "=":
          zoom = clamp(zoom * 1.16, 0.64, 3.5);
          break;
        case "-":
          zoom = clamp(zoom / 1.16, 0.64, 3.5);
          break;
        case "Home":
          start(false);
          break;
        default:
          return;
      }
      e.preventDefault();
      e.stopPropagation();
      repaint();
    });
    const resize = new ResizeObserver(repaint);
    resize.observe(canvas);
    function dispose() {
      disposed = true;
      events.abort();
      resize.disconnect();
      renderer?.dispose();
      renderer = null;
    }
    return { draw, reset, underside, dispose };
  }
  root.poseView = Object.assign(poseView, { transform, camera });
})(globalThis);
