// node studies/steering/point_report.mjs build/analysis/point OUTPUT
import {gunzipSync} from "node:zlib";
import {readFileSync as read, readdirSync, mkdirSync, writeFileSync} from "node:fs";
import {join} from "node:path";
import assert from "node:assert/strict";
const [folder,out]=process.argv.slice(2);
const groups=new Map();
for (const file of readdirSync(folder).filter(n=>n.endsWith(".json.gz"))){
  for(const r of JSON.parse(gunzipSync(read(join(folder,file)))).outcomes){
    const name=r.trim?["","Transverse target","+30° wing target","−30° wing target","Feather past 45°"][r.trim]:
      r.angle?(r.windOnly?"Wind only ":"Course ")+(r.angle>0?"+":"")+r.angle+"°":r.load<1?"70% wing force":"Original pilot";
    if(!groups.has(name)) groups.set(name,[]);
    groups.get(name).push(r);
  }
}
const key=r=>[r.site,r.draw,r.name].join("/");
const control=groups.get("Original pilot");
const counts=[];
for(const [name,rows] of groups){
  assert.equal(rows.length,24);
  assert.equal(new Set(rows.map(key)).size,24);
  assert(rows.every(x=>control.some(y=>key(y)===key(x))));
  counts.push([name,rows.filter(x=>x.outcome==="finish").length,rows.filter(x=>x.final==="finish").length]);
}
console.table(counts);
const data=control.map(x=>({label:x.site+" · "+x.name+" · "+(x.draw?"repeat":"first")+" · "+x.outcome,frames:x.frames.slice(0,x.ms/100+1)}));
mkdirSync(out,{recursive:true});
writeFileSync(join(out,"index.html"),`<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wing trim during a broach</title>
<style>
body{margin:auto;max-width:960px;padding:22px;font:16px/1.5 system-ui;color:#133b42;background:#f5f4ee}
h1{font:normal clamp(28px,4vw,42px) Georgia;margin:8px 0}
section{padding:18px;background:white;border-radius:10px;border:1px solid #d6dfdc;margin:16px 0}
small{color:#496765}select,button{font:inherit;color:#11484c;padding:8px;background:white;border-radius:5px;border:1px solid #77908e;cursor:pointer;max-width:100%}
select,input{width:100%}input{accent-color:#00776e;margin:14px 0}
svg{width:100%;max-width:410px}p{margin:6px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:12px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:6px;border-bottom:1px solid #dae3de}td:first-child,th:first-child{text-align:left}
button{margin:4px 4px 0 0}b{color:#07695f}strong{color:#ab4225}
@media(max-width:680px){.grid{grid-template-columns:1fr}body{padding:12px}section{padding:12px}}
</style>
<small>BLUE DOG · SC-01 · SIMULATED DEPARTURES</small>
<h1>When the wing starts pushing backwards</h1>
<p>The bow starts pointing east. Watch what happens when the boat swings across the wind and the wing stays nearly across the boat.</p>
<section>
<select id="pick" aria-label="Departure"></select>
<div class="grid">
<svg viewBox="0 0 340 332" role="img" aria-label="Plan view of wing, apparent air flow and sail force">
<defs><marker id="tip" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5L0 5Z" fill="#b24522"/></marker>
<marker id="flow" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5L0 5Z" fill="#15598b"/></marker></defs>
<g transform="translate(170 165)">
<circle r="140" fill="#f5fafa" stroke="#ccdad6"/><path d="M-140 0H140M0 -140V140" stroke="#adc4c1" stroke-dasharray="4 5"/>
<text y="-148" x="-8">N</text><text x="149" y="5">E</text>
<g id="boat"><path d="M98 0Q10 -65 -84 -24Q-100 0 -84 24Q10 65 98 0Z" fill="#daeae4" stroke="#23564f" stroke-width="2"/>
<path d="M-83 0H96" stroke="#23564f" stroke-dasharray="3 4"/><text x="53" y="6" font-size="12">Bow</text>
<path id="wing" d="M24 -33V33" stroke-width="8" stroke="#00786f" stroke-linecap="round"/>
<path id="force" stroke="#b24522" stroke-width="4" marker-end="url(#tip)"/>
<path id="air" d="M-127 0H-56" stroke="#15598b" stroke-width="4" marker-end="url(#flow)"/></g>
</g></svg>
<div><div id="moment"></div><table id="numbers"></table>
<p><b>Green</b> shows the chord of the wing. <span style="color:#15598b">Blue</span> shows apparent airflow at the rig. <strong>Orange</strong> shows sail force.</p></div>
</div>
<input id="slider" type="range" min="0" step="1" aria-label="Time in tenths of seconds">
<div id="jumps"></div>
<p><small>Schematic horizontal view using body axes and heading. Heel and pitch are omitted from the drawing. Angles to the apparent airflow range from 0° edge-on to 90° broadside. Wing offset is measured from the line across the hull.</small></p>
</section><section><h2>Matched arrivals out of 24</h2>
<table><thead><tr><th>Test</th><th>60 s</th><th>150 s</th></tr></thead><tbody>${counts.map(([label,a,b])=>"<tr><td>"+label+"</td><td>"+a+"</td><td>"+b+"</td></tr>").join("")}</tbody></table>
<p><small>Two hulls, six sites, two draws. Each leg is 80 m. Course tests rotate wind, waves and current together in the leg frame. Wind-only tests hold waves and current fixed. The 70% case scales wing forces in the simulator. Fixed targets apply in the pilot’s aft wind sector before drive limits. Feathering requests alignment with apparent airflow beyond 45° estimated heading error, within eligible commands. No hardware or mission credit.</small></p></section>
<script>
const data=${JSON.stringify(data).replaceAll("<","\\u003c")};
const el=s=>document.getElementById(s),pick=el("pick"),slider=el("slider");
data.forEach((r,i)=>pick.add(new Option(r.label,i)));
function draw(){
 const f=data[pick.value].frames[slider.value];
 el("boat").setAttribute("transform","rotate("+(-f.heading)+")");
 el("air").setAttribute("transform","rotate("+(-f.apparent)+")");
 el("wing").setAttribute("transform","rotate("+(-f.wing)+" 24 0)");
 const scale=Math.min(4.4,95/Math.hypot(f.forceX,f.forceY));
 el("force").setAttribute("d","M24 0l"+(f.forceX*scale)+" "+(-f.forceY*scale));
 el("force").style.opacity=Math.min(1,Math.hypot(f.forceX,f.forceY));
 el("moment").innerHTML="<b>"+(f.ms/1000).toFixed(1)+" s · "+f.mode+"</b>";
 el("numbers").innerHTML=[["Heading from east",f.heading+"°"],["Wing offset",f.wing+"°"],["Angle to airflow",f.incidence+"°"],["Force along hull",(f.forceX<0?"<strong>"+f.forceX+" N</strong>":f.forceX+" N")],["Forward speed",f.speed+" m/s"],["Heel",f.roll+"°"]].map(([a,b])=>"<tr><td>"+a+"</td><td>"+b+"</td></tr>").join("");
}
function change(){
 const p=data[pick.value].frames;
 slider.max=p.length-1;
 const j=p.findIndex(x=>Math.abs(x.heading)>=60);
 el("jumps").innerHTML="";
 const arr=j<0?[0,p.length-1]:[j-10,j,j+5,j+10];
 for(const i of arr.filter(t=>t>=0&&t<p.length)){
  const b=document.createElement("button");b.textContent=(i/10).toFixed(1)+" s";b.onclick=()=>{slider.value=i;draw()};el("jumps").append(b);
 }
 slider.value=j<0?0:Math.max(0,j-10);draw();
}
slider.oninput=draw;pick.onchange=change;
pick.value=data.findIndex(x=>x.label.startsWith("Lyle Sandbar · B530R280 · first"));change();
</script></html>`);
