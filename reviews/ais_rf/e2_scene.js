/* E2 installed-pattern viewer. CAD Y is vertical. Azimuth rises toward +Z. */
import * as T from "three";
import {OrbitControls} from "three/examples/jsm/controls/OrbitControls.js";
const {models, fields}=window.STUDY;
const root=document.querySelector("#panels"), frames=[];
const cam=new T.OrthographicCamera(-320,320,320,-320,1,4000);
const colors=[0x5350b7,0x058bbb,0x00bfa1,0xe5bd33,0xee552a].map(c=>new T.Color(c));
function paint(db){
 const a=Math.min(3.999,Math.max(0,(db+18)/21*4)),i=Math.floor(a);
 return colors[i].clone().lerp(colors[i+1],a-i)
}
function metal(geometry,color){return new T.Mesh(geometry,new T.MeshStandardMaterial({color,side:T.DoubleSide,roughness:.57,metalness:.16}))}
const common=new T.Group();
for(const [id,color,xyz,indices] of models){
 if(id===236)continue;
 const g=new T.BufferGeometry();
 g.setAttribute("position",new T.Float32BufferAttribute(xyz,3));g.setIndex(indices);g.computeVertexNormals();
 common.add(metal(g,color))
}
const variants=[
 ["bare-10-12-2","Unchoked","10 turns · bonded shield",0],
 ["single-10-12-2","Lossy choke","10 turns · 125 Ω ∠15° · 25 mm",25],
 ["best-12-12-2","High-impedance target","12 turns · 2 kΩ ∠75° · 35 mm",35]
];
for(const [key,title,note,h] of variants){
 const card=document.createElement("section");
 card.innerHTML='<h2>'+title+'</h2><p>'+note+'</p><div class="stats"></div>';root.append(card);
 const scene=new T.Scene(),r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
 r.setPixelRatio(Math.min(2,devicePixelRatio));card.insertBefore(r.domElement,card.lastChild);
 const controls=new OrbitControls(cam,r.domElement);controls.enablePan=false;controls.minZoom=.6;controls.maxZoom=6;controls.enableDamping=false;
 scene.add(common.clone(),new T.HemisphereLight(0xffffff,0xc2d1df,2.15));
 const sun=new T.DirectionalLight(0xffffff,2.3);sun.position.set(2,4,3);scene.add(sun);
 const pts=[];for(let j=0;j<=480;j++){const a=j/480*Math.PI*2*(h===35?12:10);pts.push(new T.Vector3(10*Math.cos(a),90+56*j/480,10*Math.sin(a)))}
 scene.add(metal(new T.TubeGeometry(new T.CatmullRomCurve3(pts),480,.5,7),0xe8a346))
 if(h){const core=metal(new T.CylinderGeometry(7,7,16,28),0x232635);core.position.set(82,h,0);scene.add(core)}
 const surface=new T.Mesh(new T.BufferGeometry(),new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,transparent:true,opacity:.35,depthWrite:false}));
 const grid=new T.LineSegments(new T.BufferGeometry(),new T.LineBasicMaterial({color:0x143c61,transparent:true,opacity:.17,depthWrite:false}));
 const horizon=new T.LineLoop(new T.BufferGeometry(),new T.LineBasicMaterial({color:0x102a43,depthTest:false,transparent:true}));horizon.renderOrder=3;
 scene.add(surface,grid,horizon);
 frames.push({card,scene,r,key,surface,grid,horizon,controls})
}
function draw(){for(const f of frames){const w=f.card.clientWidth,h=Math.round(w*1.02);cam.left=-310;cam.right=310;cam.top=310*h/w;cam.bottom=-cam.top;cam.updateProjectionMatrix();f.r.setSize(w,h);f.r.render(f.scene,cam)}}
function reset(){cam.position.set(515,310,950);cam.zoom=1;cam.lookAt(0,0,0);draw()}
function update(){
 for(const {key,card,surface,grid,horizon} of frames){
 const array=fields[key][Number(document.querySelector("#freq").value)],mode=document.querySelector("#mode").value;
 const ps=[],cs=[],ix=[],lines=[],ring=[];let min=Infinity,eff=0;
 for(let i=0;i<72;i++)for(let j=0;j<=36;j++){
 const [v,q]=array[i][j],theta=j*Math.PI/36,phi=i*Math.PI/36;
 const db=10*Math.log10(Math.max(1e-10,mode==="co"?v:mode==="cross"?q:v+q));
 const radius=Math.max(0,Math.min(21,db+18))*13;
 const pt=[radius*Math.sin(theta)*Math.cos(phi),radius*Math.cos(theta),radius*Math.sin(theta)*Math.sin(phi)];
 ps.push(...pt);cs.push(...paint(db).toArray());
 eff+=(v+q)*Math.sin(theta)*Math.PI/(72*72);
 if(j===18){min=Math.min(min,10*Math.log10(v));ring.push(...pt)}
 const k=i*37+j,l=(i+1)%72*37+j;
 if(j<36)ix.push(k,l,k+1,l,l+1,k+1);
 if(j<36&&i%4===0)lines.push(k,k+1);
 if(j%3===0)lines.push(k,l)
 }
 function fill(obj,pts,indices){obj.geometry.dispose();obj.geometry=new T.BufferGeometry();obj.geometry.setAttribute("position",new T.Float32BufferAttribute(pts,3));if(indices)obj.geometry.setIndex(indices)}
 fill(surface,ps,ix);surface.geometry.setAttribute("color",new T.Float32BufferAttribute(cs,3));
 fill(grid,ps,lines);fill(horizon,ring);
 card.lastChild.innerHTML='<b>'+min.toFixed(2)+' dBi</b> vertical minimum<br><b>'+(eff*100).toFixed(1)+'%</b> total efficiency'
 }
 draw()
}
for(const f of frames)f.controls.addEventListener("change",draw);
for(const id of ["freq","mode"])document.querySelector("#"+id).onchange=update;
document.querySelector("#alpha").oninput=e=>{for(const f of frames){f.surface.material.opacity=e.target.value/100;f.grid.visible=f.horizon.visible=e.target.value>0}draw()};
document.querySelector("#reset").onclick=reset;
window.onresize=draw;reset();update();window.done=true
