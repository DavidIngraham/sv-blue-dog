// Lightweight orbit view of the actual outside surfaces. Kinematic illustration only.
function viewport(mesh) {
  const cv = document.getElementById("boat"),
    gl = cv.getContext("webgl2", { alpha: false, antialias: true });
  if (!gl) return () => {};
  const program = gl.createProgram();
  function compile(type, text) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, "#version 300 es\nprecision highp float;\n" + text);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
      throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
  }
  compile(
    gl.VERTEX_SHADER,
    `
 in vec3 pos;in vec3 shade;
 uniform float yaw,t,aspect,heel,wave;
 out vec3 point;out vec3 color;
 void main(){
    vec3 p=pos;
    color=shade;
    if (shade.x<0.0){
       p.z+=wave*(.012*sin(6.4*p.y+4.0*p.x+t)+.021*sin(2.6*p.x-2.1*p.y+1.1*t));
    }else{
       float a=heel+wave*.03*sin(.8*t);
       p.yz=mat2(cos(a),sin(a),-sin(a),cos(a))*p.yz;
       p.z+=wave*.016*sin(t);
    }
    point=p;
    p.z-=.47;
    p.xy=mat2(cos(yaw),sin(yaw),-sin(yaw),cos(yaw))*p.xy;
    float z=p.y*.90-p.z*.435;
    gl_Position=vec4(p.x*1.32/aspect,(p.z*.90+p.y*.435)*1.32,z*.09,1.+z*.165);
 }`,
  );
  compile(
    gl.FRAGMENT_SHADER,
    `
 in vec3 point;in vec3 color;
 out vec4 frag;
 void main(){
    vec3 norm=normalize(cross(dFdx(point),dFdy(point)));
    float k=dot(norm,normalize(vec3(-0.3,-0.6,0.8)));
    vec3 rgb=pow(color,vec3(.8))*(.67+.39*k)+vec3(.02,.04,.075);
    if(color.x<0.){
       float ripples=.5+.5*sin(72.*point.x+24.*sin(point.y*7.+point.x*5.)+2.*cos(point.x*4.));
       rgb=mix(vec3(.055,.17,.27),vec3(.25,.51,.65),(.43+norm.x*1.8+.15*ripples));
       float foam=smoothstep(.4,.6,ripples);
       rgb+=vec3(.31,.43,.52)*max(.0,3.*(norm.y-.1))*foam*max(.0,1.-.12*point.y);
       float shadow=1.-smoothstep(.1,.32,length(vec2(point.x*.33,point.y-.04)));
       rgb*=1.-.53*shadow;
    }
    frag=vec4(rgb,1.);
 }`,
  );
  gl.linkProgram(program);
  gl.useProgram(program);
  const data = [];
  for (const [rgb, p, ix] of mesh) {
    const bytes = (t) =>
      Uint8Array.from(atob(t), (c) => c.charCodeAt(0)).buffer;
    const xyz = new Int16Array(bytes(p)),
      idx = new Uint16Array(bytes(ix));
    for (const i of idx)
      data.push(
        xyz[3 * i] / 1e4,
        xyz[3 * i + 1] / 1e4,
        xyz[3 * i + 2] / 1e4,
        (rgb >> 16) / 255,
        ((rgb >> 8) & 255) / 255,
        (rgb & 255) / 255,
      );
  }
  for (let x = -50; x < 50; x++)
    for (let y = -50; y < 50; y++)
      for (const [a, b] of [
        [0, 0],
        [1, 0],
        [1, 1],
        [1, 1],
        [0, 1],
        [0, 0],
      ])
        data.push((x + a) / 10, (y + b) / 10, 0, -1, 0, 0);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
  for (const [name, start] of [
    ["pos", 0],
    ["shade", 12],
  ]) {
    const index = gl.getAttribLocation(program, name);
    gl.vertexAttribPointer(index, 3, gl.FLOAT, false, 24, start);
    gl.enableVertexAttribArray(index);
  }
  gl.enable(gl.DEPTH_TEST);
  let yaw = 0.55,
    drag = null;
  cv.onpointerdown = (e) => {
    drag = [e.clientX, yaw];
    cv.setPointerCapture(e.pointerId);
  };
  cv.onpointermove = (e) => {
    if (drag) yaw = drag[1] + (e.clientX - drag[0]) * 0.014;
  };
  cv.onpointerup = cv.onpointercancel = () => (drag = null);
  cv.onkeydown = (e) => {
    if (e.key === "ArrowLeft") yaw -= 0.2;
    if (e.key === "ArrowRight") yaw += 0.2;
  };
  const loc = Object.fromEntries(
    ["yaw", "aspect", "heel", "wave", "t"].map((n) => [
      n,
      gl.getUniformLocation(program, n),
    ]),
  );
  return (t, wind, wave) => {
    if (!cv.clientWidth || !cv.clientHeight) return;
    if (cv.width !== 2 * cv.clientWidth || cv.height !== 2 * cv.clientHeight) {
      cv.width = 2 * cv.clientWidth;
      cv.height = 2 * cv.clientHeight;
    }
    gl.viewport(0, 0, cv.width, cv.height);
    gl.clearColor(0.12, 0.25, 0.37, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    for (const [n, v] of Object.entries({
      yaw,
      t,
      heel: wind * 0.018,
      wave: 0.35 + wave * 1.8,
      aspect: cv.width / cv.height,
    }))
      gl.uniform1f(loc[n], v);
    gl.drawArrays(gl.TRIANGLES, 0, data.length / 6);
  };
}
