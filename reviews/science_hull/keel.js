import * as T from "./replay/node_modules/three/build/three.module.js";
import {OrbitControls} from "./replay/node_modules/three/examples/jsm/controls/OrbitControls.js";

const $=id=>document.getElementById(id);
const {items,d}=JSON.parse($("source").textContent);
const scene=new T.Scene(),gl=new T.WebGLRenderer({alpha:true,antialias:true});
$("stage").append(gl.domElement);
gl.setPixelRatio(Math.min(devicePixelRatio,2));
const camera=new T.OrthographicCamera(-1,1,1,-1,.1,10000);
camera.up.set(0,0,1);
const controls=new OrbitControls(camera,gl.domElement);
const draw=()=>gl.render(scene,camera);
controls.addEventListener("change",draw);
const sun=new T.DirectionalLight(0xffffff,2.15);
sun.position.set(-2,-4,5);
scene.add(new T.HemisphereLight(0xffffff,0xd1dfef,1.85),sun);
const colors={hull:0xb4cbd4,shoe:0xe79543,blade:0x22648b,tail:0x178475,optic:0x52eac9,metal:0xb94c30,socket:0x347596,key:0xeaa739,core:0xb18150,web:0x254759};
for(const item of items){
 const geometry=new T.BufferGeometry();
 geometry.setAttribute("position",new T.Float32BufferAttribute(item.v,3));
 geometry.setIndex(item.f);
 const obj=new T.Mesh(geometry,new T.MeshStandardMaterial({color:colors[item.group],roughness:.65,flatShading:true,side:T.DoubleSide}));
 obj.add(new T.LineSegments(new T.EdgesGeometry(geometry,28),new T.LineBasicMaterial({color:0x173642,transparent:true,opacity:.52})));
 item.obj=obj;obj.name=item.name;scene.add(obj);
}
let mode,span;
function size(){
 const w=$("stage").clientWidth,h=$("stage").clientHeight;
 const half=span/2*Math.max(1,w/h*.74);
 Object.assign(camera,{left:-half,right:half,top:half*h/w,bottom:-half*h/w});
 camera.updateProjectionMatrix();gl.setSize(w,h);draw();
}
function update(){
 const integral=mode==="reference",inside=$("inside").checked,wide=$("wider").checked;
 const t=+$("pull").value;
 const stage=i=>Math.min(1,Math.max(0,t/20-i));
 const root=d.splitTravel*stage(4),shoe=d.splitTravel*stage(2);
 for(const {name,group,case:id,obj} of items){
   const blade=group==="blade",lab=group==="tail"||group==="optic";
   const top=name.startsWith("root"),pin=group==="metal",key=group==="key";
   obj.visible=integral ? lab||group==="hull"||id==="K0" :
     blade ? !inside&&id===(wide?"K2":"K1") :
     id==="K1-frame" ? inside :
     group==="hull"||group==="shoe" ? !inside :
     group==="tail" ? !inside : true;
   const shift=key&&top||group==="hull"||group==="web" ? 0 :
     group==="shoe"||group==="core"||key ? -root-shoe : -root;
   obj.position.set(lab?-stage(0)*135:0,pin?-stage(top?3:1)*145:0,lab?0:shift);
 }
 $("mm").textContent=t+"%";
 $("step").textContent=integral?"K0 keeps its ballast inside the continuous keel. Only the laboratory comes off.":t===0?"Both key pairs engaged.":t<=20?"Withdraw the isolated laboratory aft.":t<=40?"With the shoe supported, withdraw both lower pins.":t<=60?"Lower the closed ballast shoe.":t<=80?"Support the blade and withdraw both upper pins.":"Lower the blade. The hull, blade and ballast remain sealed.";
 draw();
}
function view(id){
 mode=id;
 const whole=id==="whole",frame=id==="frame",split=id==="apart"||frame;
 $("pull").value=split?100:0;$("pull").max=id==="reference"?20:100;
 $("inside").checked=frame;$("inside").disabled=$("wider").disabled=id==="reference";
 $("wider").checked=false;
 span=whole?1530:split?1130:880;camera.zoom=1;
 controls.target.set(whole?0:-75,0,whole?-135:split?-325:-245);
 camera.position.copy(controls.target).add(new T.Vector3(-490,-1300,frame?370:-290));
 document.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.id===id));
 controls.update();size();update();
}
for(const b of document.querySelectorAll("button"))b.onclick=()=>view(b.id);
for(const input of document.querySelectorAll("input"))input.oninput=()=>{
 if(input===$("inside"))$("wider").checked=false;
 if(input===$("wider"))$("inside").checked=false;
 update();
};
gl.domElement.onclick=e=>{
 const b=gl.domElement.getBoundingClientRect(),ray=new T.Raycaster();
 ray.setFromCamera(new T.Vector2(2*(e.clientX-b.left)/b.width-1,1-2*(e.clientY-b.top)/b.height),camera);
 const hit=ray.intersectObjects(items.map(i=>i.obj).filter(o=>o.visible),false)[0];
 if(hit)$("name").textContent=hit.object.name;
};
new ResizeObserver(size).observe($("stage"));
view("apart");
