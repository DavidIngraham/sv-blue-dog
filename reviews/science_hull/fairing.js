import * as T from "./replay/node_modules/three/build/three.module.js";
import { OrbitControls } from "./replay/node_modules/three/examples/jsm/controls/OrbitControls.js";
import { OBJLoader } from "./replay/node_modules/three/examples/jsm/loaders/OBJLoader.js";

const $=id=>document.getElementById(id);
const {mesh,d,rings,curve}=JSON.parse($("source").textContent);
const scene=new T.Scene(),gl=new T.WebGLRenderer({alpha:true,antialias:true});
$("stage").append(gl.domElement);
gl.setPixelRatio(Math.min(devicePixelRatio,2));
const camera=new T.OrthographicCamera(-1,1,1,-1,.1,10000);
camera.up.set(0,0,1);
const controls=new OrbitControls(camera,gl.domElement);
const draw=()=>gl.render(scene,camera);
controls.addEventListener("change",draw);
const sun=new T.DirectionalLight(0xffffff,2.3);
sun.position.set(-2,4,5);
scene.add(new T.HemisphereLight(0xffffff,0xd1dfef,1.85),sun);
const groups={};
for(const key of ["frame","dry","panel","screws","fixed","shell"]){
  groups[key]=new T.Group();scene.add(groups[key]);
}
let fixed=false;
for(const o of [...new OBJLoader().parse(mesh).children]){
  const n=o.name;
  if(n==="Bond rim")fixed=true;
  let g=fixed?"fixed":"frame", color=fixed?0x276482:0x799aab;
  if(/Pump reserve|lift clearance/.test(n)){g="dry";color=0x23878c}
  if(/Keel/.test(n))color=0xb17e5d;
  if(/cheek|foot|insert bar/.test(n))color=0x237d79;
  if(/Port fairing|Optical window|Head envelope/.test(n)){g="panel";color=n==="Optical window"?0x1de7df:0xe49b3a}
  if(/shank| head$/.test(n)){g="screws";color=0xc3d5e3}
  if(/ insert$|header/.test(n))color=0xb3c9ce;
  o.material=new T.MeshStandardMaterial({color,roughness:.6,side:T.DoubleSide,transparent:g==="dry",opacity:g==="dry"?.22:1,depthWrite:g!=="dry"});
  o.add(new T.LineSegments(new T.EdgesGeometry(o.geometry,32),new T.LineBasicMaterial({color:0x18354b,transparent:true,opacity:.55})));
  groups[g].add(o);
}
const lines=rings.map(([z,a,b,w])=>[...curve,...curve.slice(1,-1).reverse().map(([u,v])=>[u,-v])].map(([u,v])=>new T.Vector3(1000*(a+(b-a)*u),500*w*v,1000*z)));
const stroke=new T.LineBasicMaterial({color:0x468792,transparent:true,opacity:.43});
for(const ring of lines)groups.shell.add(new T.LineLoop(new T.BufferGeometry().setFromPoints(ring),stroke));
for(let i=0;i<lines[0].length;i+=10)groups.shell.add(new T.Line(new T.BufferGeometry().setFromPoints(lines.map(line=>line[i])),stroke));
function update(){
  for(const g of ["frame","dry","shell"])groups[g].visible=$(g).checked;
  groups.panel.visible=!$("hide").checked;
  groups.panel.position.y=+$("pull").value;
  groups.screws.visible=groups.panel.visible && !groups.panel.position.y;
  $("mm").textContent=$("pull").value+" mm";draw();
}
$("pull").max=d.withdrawal;
document.querySelectorAll("input").forEach(el=>el.oninput=update);
let span;
function size(){
 const w=$("stage").clientWidth,h=$("stage").clientHeight;
 const half=span/2*Math.max(1,w/h*.63);
 Object.assign(camera,{left:-half,right:half,top:half*h/w,bottom:-half*h/w});
 camera.updateProjectionMatrix();gl.setSize(w,h);draw();
}
const cases={
  assembled:[-450,1100,-260,285,0],
  apart:[-970,800,490,334,d.withdrawal],
  rear:[520,-1200,415,292,0],
  support:[-500,1240,150,496,0],
  whole:[-450,1700,710,1540,0]
};
function view(id){
 const [x,y,z,width,pull]=cases[id];
 span=width;camera.zoom=1;
 controls.target.set(d.centreX,id==="apart"?75:25,id==="whole"?-130:id==="support"?-65:d.centreZ+27);
 camera.position.copy(controls.target).add(new T.Vector3(x,y,z));
 $("frame").checked=id==="whole"||id==="support";$("dry").checked=$("shell").checked=id==="whole";
 $("hide").checked=false;$("pull").value=pull;
 document.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.id===id));
 controls.update();size();update();
}
for(const id in cases)$(id).onclick=()=>view(id);
gl.domElement.onclick=e=>{
 const b=gl.domElement.getBoundingClientRect(),ray=new T.Raycaster();
 ray.setFromCamera(new T.Vector2(2*(e.clientX-b.left)/b.width-1,1-2*(e.clientY-b.top)/b.height),camera);
 const hit=ray.intersectObjects(Object.values(groups).filter(g=>g.visible).flatMap(g=>g.children),false).find(v=>v.object.isMesh);
 if(hit)$("name").textContent=hit.object.name;
};
new ResizeObserver(size).observe($("stage"));
view("apart");
