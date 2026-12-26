// Render a self-contained comparison of paired departures and forecast errors.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';
const {scores,groups}=JSON.parse(gunzipSync(readFileSync(new URL('yaw.json.gz',import.meta.url))));
const follow=JSON.parse(gunzipSync(readFileSync(new URL('yaw_confirm.json.gz',import.meta.url))));
const extra=['direct','continuous','yaw'].map(m=>[621,734].map(d=>follow.rows.filter(r=>r.mode===m&&r.draw===d&&r.terminal==='finish').length));
const totals=Object.entries({smaller:'10 m/s · 75%',between:'10 m/s · 81.25%',near:'10 m/s · 87.5%',swell:'10 m/s · 100%',strong:'12 m/s · 100%'}).map(([key,name])=>{
  const rows=groups.screen[key].concat(key==='between'?follow.rows:groups.fresh[key]);
  return '<tr><td>'+name+'</td>'+['direct','continuous','yaw'].map(mode=>{
    const counts=[407,512,621,734].map(draw=>rows.filter(r=>r.mode===mode&&r.draw===draw&&r.terminal==='finish').length);
    return '<td class="'+(Math.min(...counts)>=5?'pass':'miss')+'">'+counts.reduce((a,b)=>a+b,0)+'/24</td>';
  }).join('')+'</tr>';
}).join('');
const out=process.argv[2]??'build/analysis/n1-resume/publication/yaw';
mkdirSync(out,{recursive:true});
const sites={};
for(const [phase,cases] of Object.entries(groups)){
  sites[phase]={};
  for(const [k,v] of Object.entries(cases)){
    const pairs={};
    for(const {draw,site,mode,terminal,hsM} of v){
      const row=pairs[draw+' '+site]??={draw,site,hsM};
      row[mode]=terminal;
    }
    sites[phase][k]=Object.values(pairs);
  }
}
const data=JSON.stringify({scores,sites}).replaceAll('<','\\u003c');
writeFileSync(join(out,'index.html'),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Yaw work in swell</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff4f5;color:#142f43;font:16px/1.5 system-ui}main{max-width:1000px;margin:auto;padding:24px}
header{background:#102d42;color:white;padding:24px;border-radius:14px}h1{font-size:clamp(25px,5vw,42px);letter-spacing:-.04em;margin:6px 0}
h2{font-size:21px;margin:0 0 6px}section{background:white;border-radius:14px;margin-top:18px;padding:20px}
small{letter-spacing:.12em;color:#a6e1dc;font-weight:700}p{margin:.5em 0}
select{font:inherit;background:white;color:#152e43;border:1px solid #89a2b3;border-radius:6px;padding:6px;max-width:100%}
label{display:block;margin-top:14px}table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
td,th{padding:7px;border-bottom:1px solid #dde5e7}th{font-weight:600}th:first-child,td:first-child{text-align:left}
.pass{background:#d1f2e8;color:#005747}.miss{color:#983c21;background:#fff1e7}
button{border:1px solid transparent;background:none;text-align:left;cursor:pointer;color:inherit;padding:6px;font:inherit}
button:hover,button[aria-pressed=true]{text-decoration:underline;font-weight:700}
tr.chosen{outline:2px solid #117981;outline-offset:-2px}
.note{color:#4c6374;font-size:14px}.wrap{overflow:auto}
@media(max-width:650px){main{padding:7px}header,section{padding:12px}table{font-size:12px}td,th,button{padding:5px 3px}th{overflow-wrap:anywhere}.pairs{min-width:420px}}
</style>
<main>
<header><small>BLUE DOG &nbsp; / &nbsp; VIRTUAL SEA TRIALS</small>
<h1>Yaw work in swell</h1><p>80 m downwind · 150 s · 0.28 m² fixed wing · six Gorge sites</p>
</header><section><h2>All four draws · verified finishes</h2><p class="note">Green requires at least five arrivals at six sites on every draw. At 81.25%, the yaw pilot missed three arrivals, all at Koberg Beach with stale inputs.</p><table><thead><tr><th>Wind · waves</th><th>Direct</th><th>Continuous</th><th>Yaw limit</th></tr></thead>${totals}</table></section><section><h2>Arrivals on each draw</h2><label>Wave draws &nbsp; <select id="phase"><option value="fresh">621 and 734 · fresh comparison</option><option value="screen">407 and 512 · height sweep</option><option value="tune">Four development draws</option></select></label><p class="note">Percentages scale local significant wave height. Select a condition to compare the same departures.</p>
<div class="wrap"><table><thead><tr><th>Wind · waves</th><th>Direct</th><th>Continuous</th><th>Yaw limit</th></tr></thead><tbody id="grid"></tbody></table></div><p class="note" id="source"></p></section>
<section><h2>Follow-up · 10 m/s at 81.25%</h2>
<p class="note">I repeated the promising height from the sweep using draws 621 and 734. This extra comparison only scores arrivals.</p>
<table><thead><tr><th>Draws</th><th>Direct</th><th>Continuous</th><th>Yaw limit</th></tr></thead>
<tr><td>621 + 734</td>${extra.map(v=>'<td class="'+(Math.min(...v)>=5?'pass':'miss')+'">'+v.join(' + ')+'</td>').join('')}</tr></table></section>
<div id="detail" aria-live="polite"></div>
</main><script>
const {scores,sites}=${data};
const label={light:'4 m/s · 6 cm',mid:'7 m/s · 14 cm',lower:'8 m/s · 100%',gentler:'10 m/s · 62.5%',smaller:'10 m/s · 75%',between:'10 m/s · 81.25%',near:'10 m/s · 87.5%',swell:'10 m/s · 100%',larger:'10 m/s · 125%',strong:'12 m/s · 100%',storm:'12 m/s · 125%'};
const byId=id=>document.getElementById(id), selector=byId('phase'), modes=['direct','continuous','yaw'];
const head='<th>Direct</th><th>Continuous</th><th>Yaw limit</th>';
function show(k){
  const phase=selector.value, data=scores[phase], g=data[k], y=g.yaw;
  byId('source').textContent=phase==='fresh'?'All three pilots ran on new draws.':'Direct and continuous results come from the prior fixed-wing archive. The yaw pilot ran on matching seeds.';
  byId('grid').innerHTML=Object.keys(label).filter(t=>data[t]).map(t=>'<tr class="'+(t===k?'chosen':'')+'"><th><button aria-pressed="'+(t===k)+'" data-cell="'+t+'">'+label[t]+'</button></th>'+modes.map(m=>{
    const s=data[t][m];return '<td class="'+(s.meets?'pass':'miss')+'">'+s.counts.join(' + ')+'</td>';
  }).join('')+'</tr>').join('');
  const metrics=[['Arrivals','finish',0],['Mean progress (m)','eastM',1],['Mean RMS heel (°)','rollRmsDeg',1],['Peak heel (°)','peakDeg',1],['Below steerage (%)','slow',1,100],['Moving astern (%)','reverse',1,100],['Sail into yaw (W)','yawW',3],['Sail into roll (W)','rollW',3],['Drive draw (W)','driveW',2]];
  const rows=metrics.map(([title,id,d,f=1])=>'<tr><td>'+title+'</td>'+modes.map(m=>'<td>'+(g[m][id]*f).toFixed(d)+'</td>').join('')+'</tr>').join('');
  const errors=['wing','helm'].map(a=>'<tr><td>'+a+'</td><td>'+y[a].n+'</td><td>'+y[a].immediateDeg?.toFixed(2)+'°</td><td>'+y[a].lagDeg?.toFixed(2)+'°</td></tr>').join('');
  const pairs=sites[phase][k].sort((a,b)=>a.draw-b.draw||a.site.localeCompare(b.site)).map(r=>'<tr><td>'+r.draw+' · '+r.site+' · '+(100*r.hsM).toFixed(1)+' cm</td>'+modes.map(m=>'<td class="'+(r[m]==='finish'?'pass':'miss')+'">'+r[m]+'</td>').join('')+'</tr>').join('');
  byId('detail').innerHTML='<section><h2>'+label[k]+' · '+y.n+' departures per pilot</h2><table><thead><tr><th>Motion and power</th>'+head+'</tr></thead>'+rows+'</table><p class="note">Negative sail power damps the corresponding rotation on average during active predictions. Drive power covers the whole leg. Steerage target is 0.65 m/s through water.</p></section>'+
    '<section><h2>Reversal forecasts on the yaw pilot</h2><p>Mean absolute shaft angle error 100 ms after a predicted reversal.</p><table><thead><tr><th>Axis</th><th>Samples</th><th>Immediate slew</th><th>With timing</th></tr></thead>'+errors+'</table><p class="note">'+y.excess+' of '+y.attempts+' selected plans ('+(100*y.excess/y.attempts).toFixed(1)+'%) exceeded the forecast yaw allowance. Each plan spans 600 ms and overlaps the next one.</p></section>'+
    '<section><h2>Matched departures</h2><div class="wrap"><table class="pairs"><thead><tr><th>Draw · site · height</th>'+head+'</tr></thead>'+pairs+'</table></div><p class="note">Stop names come from the simulation. A false finish means the reported arrival failed the independent check. This comparison does not establish a safe operating limit.</p></section>';
}
byId('grid').onclick=e=>{const k=e.target.dataset.cell;if(k){show(k);document.querySelector('[aria-pressed=true]').focus({preventScroll:true})}};
selector.onchange=()=>show('swell');show('swell');
</script></html>`);
