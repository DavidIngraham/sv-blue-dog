import React,{useState,useRef,useEffect} from "react";
import {createRoot} from "react-dom/client";
import {verify,elevation} from "./surface.mjs";
import {mounted,outline as sectionOutline} from "./section.mjs";
import {HeavePlot} from "./HeavePlot.jsx";
import {WormDrive} from "./WormDrive.jsx";

const {row,config:c,pivot}=JSON.parse(document.getElementById("data").textContent);
const {trace,metrics:m,job}=row,{frames,world}=trace,s=world.scenario;
if(job.section?.installation) c.cg=job.section.installation.cg;
const error=verify(trace,c.parity);
const end=frames.length-1,deg=x=>Math.round(x*180/Math.PI)+"°", time=f=>f.ns/1e9;
const speed=f=>Math.hypot(...f.ground.slice(0,2));
const points=frames.map(f=>f.p);
 const mid=(Math.min(...points.map(p=>p[0]))+s.end)/2;
const span=Math.max(s.end-mid,Math.max(...points.map(p=>Math.max(Math.abs(p[0]-mid),Math.abs(p[1])*1.9))))+5;
const xy=([x,y])=>[180+155*(x-mid)/span,96-155*y/span];
const path=points.map(p=>xy(p).join(",")).join(" ");
const samples=frames.filter(f=>m.samples_ms.includes(f.ns/1e6));
const black="#022431",mint="#76ead7",gold="#ffb369";
function dot(p,r,color){
 const [cx,cy]=xy(p);return <circle cx={cx} cy={cy} r={r} fill={color}/>;
}
function Route({f}){
 const a=xy([0,0]),b=xy([s.end,0]);
 return <svg viewBox="0 0 360 190" aria-label="Route in east and north metres">
 <defs><pattern id="grid" width={1550/span} height={1550/span} patternUnits="userSpaceOnUse" x={a[0]} y={a[1]}>
 <path d={'M0 0H'+1550/span+'M0 0V'+1550/span} stroke="#2d525c" strokeWidth="1"/></pattern></defs>
 <rect width="360" height="190" fill="url(#grid)"/>
 {[-s.bank,s.bank].map(y=><path key={y} d={'M0 '+xy([0,y])[1]+'h360'} stroke="#bdab8d" strokeWidth="6"/>)}
 <path d={'M'+a+'L'+b} stroke="#bbc9c7" strokeDasharray="3 5"/>
 <polyline points={path} stroke={mint} fill="none" strokeWidth="1.3"/>
 {samples.filter(k=>k.ns<=f.ns).map(k=><g key={k.ns}>{dot(k.p,2,mint)}</g>)}
 {dot([s.end,0],4,"white")}
 {f.actor&&dot(f.actor,5,gold)}
 {f.second_actor&&dot(f.second_actor,5,gold)}
 {f.contacts?.tracks.filter(Boolean).map(t=><circle key={t.id} cx={xy([t.x,t.y])[0]} cy={xy([t.x,t.y])[1]} r={Math.max(4,310*(t.sigma_m??0)/span)} fill="none" stroke="white"/>)}
 <g transform={'translate('+xy(f.p)+') rotate('+(-f.yaw*180/Math.PI)+')'}><path d="M10 0L-6 -5L-3 0L-6 5Z" fill="white" stroke={black}/></g>
 <text x="10" y="17">N ↑</text><text x="350" y="181" textAnchor="end">10 m grid · E →</text></svg>
}

// Parallel projection centred on the actual CG. Camera rotates about world up.
// Every mesh node is sampled in global coordinates at the recorded instant.
function paint(canvas,f,az){
 const g=canvas.getContext("2d"),W=canvas.width,H=canvas.height,scale=W/4.5;
 const [x,y,z]=f.p,co=Math.cos(az),si=Math.sin(az);
 const project=([a,b,d])=>[W/2+scale*((a-x)*co+(b-y)*si),H*0.61-scale*(0.42*((b-y)*co-(a-x)*si)+0.908*d)];
 function poly(verts,fill,stroke,width=1){
 g.beginPath();for(const v of verts)g.lineTo(...project(v));
 if(fill){g.closePath();g.fillStyle=fill;g.fill();}
 if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke();}
 }
 g.fillStyle="#126374";g.fillRect(0,0,W,H);
 let prior;
 for(let j=25;j>=-25;j--){
 const strip=[];
 for(let i=-17;i<=17;i++){
 const a=x+0.15*(i*co-j*si),b=y+0.15*(i*si+j*co);
 strip.push([a,b,elevation(world.waves,a,b,f.ns)]);
 }
 if(prior)for(let i=1;i<strip.length;i++){
 const light=Math.max(17,Math.min(58,31+750*(prior[i][2]-strip[i][2])+350*(strip[i][2]-strip[i-1][2])+0.13*j));
 const color="hsl(192,60%,"+light+"%)";
 poly([prior[i-1],prior[i],strip[i],strip[i-1]],color,color,1.5);
 }
 prior=strip;
 }
 // Fixed half-metre grid makes drift, phase speed and local slope visible.
 for(let axis=0;axis<2;axis++)for(let j=-11;j<=11;j++){
 const line=[];
 for(let i=-35;i<=35;i++){
 const a=Math.floor(x*2)/2+(axis?j*.5:i*.15);
 const b=Math.floor(y*2)/2+(axis?i*.15:j*.5);
 line.push([a,b,elevation(world.waves,a,b,f.ns)]);
 }
 poly(line,null,axis?"#c8ffff30":"#c8ffff58",1.8);
 }
 const body=([a,b,d])=>f.p.map((v,i)=>v+(a-c.cg[0])*f.frd[0][i]-(b-c.cg[1])*f.frd[1][i]-(d-c.cg[2])*f.frd[2][i]);
 const outline=[[.5,0],[.27,.42],[-.1,.5],[-.46,.32],[-.49,0],[-.46,-.32],[-.1,-.5],[.27,-.42]];
 const top=outline.map(([a,b])=>body([a*c.length,b*c.beam,c.deck]));
 const bottom=outline.map(([a,b])=>body([a*c.length*.98,b*c.beam*.85,-.015]));
 for(let i=0;i<8;i++){
 const j=(i+1)%8;poly([top[i],top[j],bottom[j],bottom[i]],"#12394f","#092f43",2);
 }
 poly(top,"#ede8d6","#fff",3);
 poly([[.25,.08],[.09,.08],[.09,-.08],[.25,-.08]].map(a=>body([...a,c.deck+.01])),black);
 const wing=(l,h,y=0)=>body([c.mast+l*Math.cos(f.sail)-y*Math.sin(f.sail),l*Math.sin(f.sail)+y*Math.cos(f.sail),c.deck+h]);
 const chord=Math.sqrt(c.sail/c.aspect),height=Math.sqrt(c.sail*c.aspect);
 const section=mounted(job.section);
 const panel=(a,b,color)=>{
 for(const side of [1,2]){
 const strip=z=>section.map(p=>wing((p[0]-pivot)*chord,z,p[side]*chord));
 poly([...strip(a),...strip(b).reverse()],color,"#fff",.5);
 }
 };
 panel(0,height,"#fff9e8");panel(height*.69,height*.82,"#fc854e");
 poly(sectionOutline(section).map(([x,y])=>wing((x-pivot)*chord,height,y*chord)),"#203e4b","#203e4b",1);
 poly([wing(0,0),wing(0,height)],null,"#203e4b",3);
 for (const [u,v] of [f.actor,f.second_actor].filter(Boolean)){
 const h=elevation(world.waves,u,v,f.ns);
 poly([[-.35,-.6],[.35,-.6],[.35,.4],[0,.85],[-.35,.4]].map(([i,j])=>[i+u,j+v,h+.1]),gold,black,2);
 }
}

function Plot({index,label,primary,other,unit}){
 const series=[primary,other].map(fn=>frames.map(fn));
 const limit=Math.max(.01,...series.flat().map(Math.abs));
 return <div className="plot"><div>{label} <b>{primary(frames[index]).toFixed(2)} {unit}</b></div>
 <svg viewBox="0 0 370 86"><path d="M0 43H370" stroke="#38606a"/>
 {series.map((ys,i)=><polyline key={i} points={ys.map((y,j)=>[370*j/end,43-39*y/limit].join(",")).join(" ")} fill="none" stroke={i?gold:mint} strokeWidth="1.3"/>)}
 <path d={"M"+370*index/end+" 0v86"} stroke="white" /></svg></div>
}
function App(){
 const [i,set]=useState(0),[playing,play]=useState(false),[rate,setRate]=useState(1),[az,rotate]=useState(.52);
 const canvas=useRef(),f=frames[i],cmd=f.command;
 useEffect(()=>{paint(canvas.current,f,az)},[i,az]);
 useEffect(()=>{
 if(!playing)return;
 let timer,start=performance.now(),t0=time(f),j=i;
 function tick(now){
 const t=t0+(now-start)*rate/1000;
 while(j<end&&time(frames[j+1])<=t)j++;
 set(j);if(j===end)play(false);else timer=requestAnimationFrame(tick);
 }
 timer=requestAnimationFrame(tick);return ()=>cancelAnimationFrame(timer)
 },[playing,rate]);
 return <>
 <header><div><div className="brand">
 <img src={document.querySelector('meta[name="blue-dog-mark"]').content} width="42" height="38" alt=""/>
 <b>SV Blue Dog</b><small>NR-01 &nbsp; / &nbsp; SOFTWARE IN THE LOOP</small></div>
 <h1>{s.name.replaceAll("_"," ")} <span>· {job.policy} · {job.sensor?"MEMS EKF":"Legacy V1"}</span></h1></div>
 <div className="meta">Seed {job.seed} · {job.step_ms} ms<br/>Synthetic reach · {s.end} m</div></header>
 <section><div className="view"><canvas width="1440" height="830" ref={canvas}/>
 <strong>{cmd.mode} {cmd.fault!=="None"&&"· "+cmd.fault}</strong><label>Orbit <input aria-label="Orbit" type="range" min="-3.14" max="3.14" step=".02" value={az} onChange={e=>rotate(+e.target.value)}/></label></div>
 <aside><small>TRACK &nbsp; / &nbsp; ELIGIBLE SAMPLES</small><Route f={f}/>
 <dl>{[["Ground speed",speed(f).toFixed(2)+" m/s"],["Heading from east",deg(f.yaw)],["Sail / rudder",deg(f.sail)+" / "+deg(f.rudder)],["Reserve margin",(f.energy_j/3600-c.reserve).toFixed(2)+" Wh"],["Water at CG",f.eta.toFixed(3)+" m"],["Sail drive",f.forces_flu.sail.force[0].toFixed(2)+" N"]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl></aside></section>
 <nav><button onClick={()=>{if(i===end)set(0);play(!playing)}}>{playing?"Pause":i===end?"Replay":"Play"}</button>
 <input aria-label="Elapsed time" type="range" min="0" max={end} value={i} onChange={e=>{play(false);set(+e.target.value)}}/>
 <output>{time(f).toFixed(1)} / {time(frames[end]).toFixed(1)} s</output>
 <select aria-label="Rate" value={rate} onChange={e=>setRate(+e.target.value)}>{[.25,1,4,10].map(v=><option key={v} value={v}>{v}×</option>)}</select></nav>
 <article><Plot index={i} label="Roll / pitch" unit="°" primary={a=>a.roll*180/Math.PI} other={a=>a.pitch*180/Math.PI}/>
 <HeavePlot frames={frames} cgZ={c.cg[2]} index={i}/>
 <Plot index={i} label="Rudder / request" unit="°" primary={a=>a.rudder*180/Math.PI} other={a=>a.command.rudder*180/Math.PI}/>
 {f.dynamic_power&&<>
 <Plot index={i} label="Wing / rudder" unit=" W" primary={a=>a.dynamic_power.watts.wing} other={a=>a.dynamic_power.watts.rudder}/>
 <Plot index={i} label="State + drives / state" unit=" W" primary={a=>a.dynamic_power.watts.scoped} other={a=>a.dynamic_power.watts.state}/>
 <Plot index={i} label="Full bus / battery" unit=" W" primary={a=>a.dynamic_power.watts.bus} other={a=>a.dynamic_power.watts.battery}/>
 </>}
 {f.worm&&<>
 <Plot index={i} label="Wing speed / request" unit=" rad/s" primary={a=>a.worm.speedRadS} other={a=>a.worm.speedRequestRadS}/>
 <Plot index={i} label="q current / request" unit=" A" primary={a=>a.worm.iqA} other={a=>a.worm.iqRequestA}/>
 <Plot index={i} label="Wing torque / command" unit=" N m" primary={a=>a.worm.achievedNm} other={a=>a.worm.commandNm}/>
 </>}</article>
 <WormDrive frame={f} job={job} metrics={m}/>
 {f.dynamic_power&&<p>V2 · {job.low_power_control||"economy"} · State and drives exclude collision sensing. Full run mean {(m.dynamic_power.wh.scoped*3600/m.dynamic_power.elapsed_s).toFixed(3)} W · peak {m.dynamic_power.peak.scoped.toFixed(2)} W · full bus mean {(m.dynamic_power.wh.bus*3600/m.dynamic_power.elapsed_s).toFixed(2)} W.</p>}
 <footer>{(job.estimation_trial||job.estimators)&&<>Estimation trial{job.estimators&&" · wave "+job.estimators.wave+" · tracking "+job.estimators.tracking+" · current "+job.estimators.current}{m.forecast&&" · 0.5 s forecast "+m.forecast.comparisons+" matched"}{m.current&&" · "+m.current.comparisons+" current matches"}{m.contact_estimation&&" · "+m.contact_estimation.swaps+" contact swaps"}<br/></>}Outcome · {m.terminal} &nbsp; / &nbsp; {m.cells} of {m.total_cells} cells sampled &nbsp; / &nbsp; Maximum surface discrepancy {error.toExponential(1)} m<br/>Mint shows the first series, amber the second. Simulated observations only. Water grid spacing is 0.5 m.</footer>
 </>
}
createRoot(document.getElementById("app")).render(<App/>);
