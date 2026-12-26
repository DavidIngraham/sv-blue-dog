// Render the self-contained compact study from the archived paired runs.
// node studies/steering/compact_report.mjs <output-directory>
import {readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {join} from "node:path";
import assert from "node:assert/strict";

const out=process.argv[2];
const archive=JSON.parse(gunzipSync(readFileSync(new URL("compact.json.gz",import.meta.url))));
const groups=archive.score.groups;
const runs=Object.entries(archive).filter(([k])=>k.startsWith("grid-")).flatMap(([,v])=>v.rows);
assert.equal(runs.length,336);
const candidates=archive.grid.candidates.map(x=>({name:x.name,arm:x.gz20M*1000,deck:x.deck}));
const data=JSON.stringify({groups,runs,candidates}).replaceAll("<","\\u003c");
mkdirSync(out,{recursive:true});
writeFileSync(join(out,"index.html"),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog • Compact hull comparison</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f5ee;color:#173a40;font:16px/1.5 system-ui,sans-serif}
main,header div{max-width:1160px;margin:auto;padding:24px}header{background:#12393e;color:white}
header small{color:#9edfd2;letter-spacing:.16em;font-weight:bold}
h1,h2,p{margin:6px 0 12px}h1{font:normal clamp(29px,4vw,50px)/1.15 Georgia,serif}h2{font-size:19px}
.controls{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:20px}label{font-size:13px;font-weight:bold}
select{display:block;color:inherit;font-size:15px;background:white;border:1px solid #819a99;padding:9px;border-radius:5px;margin-top:5px}
.panels{display:grid;grid-template-columns:1.15fr 1fr;gap:18px}
section{border:1px solid #d0dad6;border-radius:9px;padding:18px;background:white;margin-bottom:16px;min-width:0}
svg{width:100%;height:auto;display:block}text{fill:#365259;font:14px system-ui}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}td,th{border-bottom:1px solid #dfe8e4;padding:8px 10px}th{font-size:13px}td:first-child,th:first-child{text-align:left}
button{font:inherit;border:0;background:none;color:#006b66;text-decoration:underline;cursor:pointer;padding:0}tr.on{background:#d8f4ed}small,footer{color:#536967}
strong{color:#005f5b}.key{font-weight:bold;font-size:14px}.key span{color:#ae5318;margin-left:14px}
#detail{border-top:4px solid #00847b}.stats{display:flex;flex-wrap:wrap;gap:12px 26px;margin:10px 0}
.stats b{display:block;font-size:22px;color:#00645b}footer{font-size:13px}
@media(max-width:820px){.panels{grid-template-columns:1fr;gap:0}main,header div{padding:16px}section{padding:12px}}
</style>
<header><div><small>BLUE DOG &nbsp; / &nbsp; SC-01 &nbsp; / &nbsp; VIRTUAL STUDY</small>
<h1>What does a wider hull buy?</h1>
<p>1.20 m overall · 960 mm wing · 14 designs · 336 simulated departures</p></div></header>
<main><div class="controls">
<label>Pilot<select id="budget"><option value="1">Power constrained</option><option value="0">Without power planning</option></select></label>
<label>Wave realization<select id="draw"><option value="combined">Both draws</option><option value="0">Development</option><option value="71">Repeat</option></select></label>
<label>Solar and load case<select id="pv"><option value="six">Six paired strings</option><option value="sixHot">Six paired, hot cells</option><option value="twelve">Twelve inputs</option><option value="hot">Twelve, hot cells</option><option value="eight">Eight active inputs</option><option value="floor">Six, low idle estimate</option><option value="aged">Six, aged pack</option></select></label></div>
<div class="panels"><section><h2>Roll by beam</h2><div class="key"><strong>● 200 mm rudder</strong><span>◆ 280 mm rudder</span></div><div id="plot"></div><small>Mean of each departure’s root-mean-square roll in degrees. Lower is better. A short failed run can also have little roll.</small></section>
<section id="detail" aria-live="polite"></section></div>
<section><h2>Select a beam and rudder span to inspect the trials</h2><div id="results" class="scroll"></div>
<small>East sums displacement at the stop, including drift. Watts are total simulated drive energy divided by elapsed time. Energy windows overlap.</small></section>
<section><h2 id="which"></h2><div id="sites" class="scroll"></div></section>
<footer>Simulated 80 m eastbound runs with launch support and a 60 s recording limit. The weather replay assumes four trips per day and protects return and recovery. The modeled 965 s trip exceeds the 900 s exercise allowance. No launch or science credit. The 380 mm hull cannot fit this panel layout.</footer></main>
<script>
const {groups,runs,candidates}=${data};
const el=id=>document.getElementById(id), span=n=>+n.slice(5), beam=n=>+n.slice(1,4);
let selected="B505R200";
function table(labels,rows){return "<table><thead><tr>"+labels.map(l=>"<th>"+l+"</th>").join("")+"</tr></thead><tbody>"+rows.map(([on,...cells])=>'<tr class="'+(on?"on":"")+'">'+cells.map(v=>"<td>"+v+"</td>").join("")+"</tr>").join("")+"</tbody></table>"}
function render(){
 const budget=el("budget").value==="1",draw=el("draw").value,pv=el("pv").value;
 const list=groups[draw].filter(r=>r.budget===budget);
 const r=list.find(r=>r.name===selected),g=candidates.find(c=>c.name===selected),p=r.power?.[pv];
 const x=n=>55+(beam(n)-380)*2.9,y=v=>210-(v-12)*13;
 let chart='<svg role="img" aria-label="Roll in degrees against beam in millimetres" viewBox="0 0 540 260">';
 for(const t of [12,15,18,21,24,27])chart+='<path stroke="#dae4e2" d="M48 '+y(t)+'h452"/><text x="10" y="'+(y(t)+5)+'">'+t+'°</text>';
 for(const b of [200,280]){
  const color=b===200?"#006b66":"#ae5318",points=list.filter(a=>span(a.name)===b);
  chart+='<polyline stroke="'+color+'" stroke-width="2.5" fill="none" points="'+points.map(a=>x(a.name)+","+y(a.rmsDeg)).join(" ")+'"/>';
  for(const a of points){
   const u=x(a.name),v=y(a.rmsDeg);
   if(b===200)chart+='<text text-anchor="middle" x="'+u+'" y="232">'+beam(a.name)+'</text>';
   if(a===r)chart+='<circle fill="none" stroke="#152f38" cx="'+u+'" cy="'+v+'" r="10"/>';
   chart+='<g data-name="'+a.name+'" style="cursor:pointer" fill="'+color+'" transform="translate('+u+' '+v+')"><title>'+a.name+' · '+a.rmsDeg+'°</title>'+(b===200?'<circle r="5"/>':'<path d="M0 -6L6 0L0 6L-6 0Z"/>')+'</g>';
  }
 }
 el("plot").innerHTML=chart+'<text text-anchor="middle" x="270" y="256">Beam (mm)</text></svg>';
 const title=beam(selected)+" mm beam · "+span(selected)+" mm rudder";
 const stats=[[r.finish+" / "+r.n,"Arrivals"],[r.rmsDeg.toFixed(1)+"°","Roll"],[g.arm.toFixed(1)+" mm","Righting arm at 20°"],[r.driveW.toFixed(2)+" W","Mean drive"],[r.samplePeakW.toFixed(2)+" W","Sampled peak"]];
 el("detail").innerHTML="<h2>"+title+'</h2><div class="stats">'+stats.map(([v,k])=>"<small><b>"+v+"</b>"+k+"</small>").join("")+"</div>"+(p?"<strong>"+p.clear+" / "+p.starts+" two-week starts above reserve</strong><p>"+p.netWhDay.toFixed(2)+" Wh/day available against "+p.loadWhDay.toFixed(2)+" Wh/day used. The 90% target requires 975 starts.</p><small>Summer "+p.seasons.JJA.join(" / ")+" · Winter "+p.seasons.DJF.join(" / ")+"</small>":"No panel fit with the required edge margin.");
 el("results").innerHTML=table(["Beam / span (mm)","Mass (kg)","Arrivals","East (m)","Roll (°)","Drive (W)","Starts above reserve"],list.map(a=>[a===r,'<button data-name="'+a.name+'">'+beam(a.name)+" / "+span(a.name)+"</button>",a.massKg.toFixed(2),a.finish+" / "+a.n,a.eastM.toFixed(0),a.rmsDeg.toFixed(1),a.driveW.toFixed(2),a.power?.[pv].clear??"No fit"]));
 el("which").textContent=title+" · Departure results";
 el("sites").innerHTML=table(["Site","Draw","Outcome","Seconds","East (m)","Peak roll (°)","Drive (Wh)"],runs.filter(a=>a.setup.name===selected&&a.setup.constrained===budget&&(draw==="combined"||+draw===a.draw)).map(a=>[a.terminal==="finish",a.site,a.draw?"Repeat":"Development",a.terminal,(a.ms/1000).toFixed(1),a.east.toFixed(1),a.peak.toFixed(1),a.driveWh.toFixed(4)]));
}
document.addEventListener("change",render);
document.addEventListener("click",e=>{const n=e.target.closest("[data-name]");if(n){selected=n.dataset.name;render();}});
render();
</script></html>`);
