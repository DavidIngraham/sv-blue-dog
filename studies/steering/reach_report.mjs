// Generate a portable, offline reader from the archived trial records.
import {readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {join} from "node:path";

const {screen,comparison,grid,rows}=JSON.parse(gunzipSync(readFileSync(new URL("reach.json.gz",import.meta.url))));
const out=process.argv[2];
mkdirSync(out,{recursive:true});
const shapes=Object.fromEntries(grid.candidates.map(x=>[x.name,[x.config.beam*1000,x.config.rudderSpan*1000,x.area,x.config.mast*1000,x.gz20M*1000]]));
const data=JSON.stringify({screen,comparison,shapes,rows}).replaceAll("<","\\u003c");
writeFileSync(join(out,"index.html"),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Downwind trials</title>
<style>
*{box-sizing:border-box}body{background:#f2f4ef;color:#142e3e;margin:auto;font:16px/1.5 system-ui;max-width:1110px;padding:28px 4% 56px}h1,h2{letter-spacing:-.035em;line-height:1.18;margin:12px 0}h1{font:normal clamp(32px,6vw,57px)/1.1 Georgia}h2{font-size:25px;margin-top:34px}p{max-width:77ch}small,label,.tag{font-weight:650;letter-spacing:.075em;font-size:12px;text-transform:uppercase;color:#335d68}.tag{border-top:4px solid #123c49;padding:16px 0 6px}section{background:white;border-radius:10px;padding:18px 22px;margin:18px 0}select,button{font:inherit;padding:7px 10px;border:1px solid #a3b7b5;background:white;color:inherit;border-radius:5px;cursor:pointer}select{margin:4px 8px 4px 0;max-width:100%}.scroll{overflow:auto;max-height:415px}table{width:100%;border-spacing:0;text-align:right;font-variant-numeric:tabular-nums;font-size:14px;white-space:nowrap}td,th{padding:9px 10px;border-bottom:1px solid #dde7e3}th{position:sticky;top:0;background:#e5edeb;color:#274f5c;font-size:13px}td:first-child,th:first-child{text-align:left}tr.chosen{background:#e4f6f0}button:hover,button:focus{background:#d2f3ea}b{font-variant-numeric:tabular-nums}.bars{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}.bar{height:12px;background:#e7eeed;border-radius:2px;margin:10px 0 5px}.bar i{display:block;height:100%;background:#147666;border-radius:2px}.bars b{font-size:24px}.bars span{font-size:14px}#totals{border-top:1px solid #dfe7e6;padding-top:10px}#totals b{color:#0a6359}.note{font-size:14px;color:#465966}.fail{color:#954221}.ok{color:#076350}
@media(max-width:650px){section{padding:14px}td,th{padding:8px}.bars{grid-template-columns:1fr;gap:8px}.bars b{font-size:19px}body{padding:16px 3%}.scroll{max-height:340px}}
</style>
<header class="tag">Blue Dog &nbsp; / &nbsp; SC-01 &nbsp; / &nbsp; Virtual trials</header>
<h1>How much wing can we carry?</h1>
<p>Each 1.20 m boat sailed an 80 m eastbound leg at Mosier and Lyle Sandbar in three conditions. The pilot could jibe between broad reaches. Each trial ended at arrival, a stop or 150 seconds.</p>
<section><small>Arrivals by wing area · 36 runs per wind column</small><div id="areas" class="scroll"></div>
<p class="note">Light and moderate runs use 0.06 and 0.14 m significant wave height. Swell uses the local two-component wave field. All three oppose 0.18 m/s of current.</p></section>
<h2>Check the second draw</h2>
<p>Six sites per wind column, with new waves and sensor errors. Direct uses the new thrust forecast without the optional reach. Previous uses the earlier power-limited pilot.</p>
<div class="scroll" id="repeat"></div>
<section><small id="selected"></small><div id="windStats" class="scroll"></div><p class="note">Select a pilot in the table above to compare its three wind conditions. Median time includes arrivals only. Mean progress includes every attempt. Braking and reverse flow are the shares of sampled time with negative sail thrust and negative forward speed through water.</p></section>
<p class="note">The star marks the highest ranked design. B, R, S and X identify beam, rudder span, wing span and mast station in millimetres. The 60-second column counts early arrivals across all three winds. The mast station is measured forward from midships. The power column counts 14-day windows above reserve out of 1,083. The target is 975.</p>
<h2>Compare all 54 designs</h2>
<label for="area">Area</label> <select id="area"><option value="">All areas</option></select>
<label for="mast">Station</label> <select id="mast"><option value="">All positions</option></select>
<p class="note">Select a rank to see each departure. Ranking favors the weakest wind result, then arrivals, energy windows, progress and lower roll.</p>
<div id="list" class="scroll"></div>
<section aria-live="polite"><small id="title"></small><p id="shape"></p><div class="bars" id="bars"></div><p id="totals"></p><div class="scroll" id="detail"></div></section>
<p class="note">These are design comparisons. A stop may occur before a large roll develops. Short runs and calm runs both affect averages. The solar calculation replays scheduled service with estimated drive duty. Neither exercise qualifies a vessel for launch.</p>
<script>
const {screen:ranked,comparison,shapes,rows}=${data};
const el=id=>document.getElementById(id);
const winds=['light','mid','swell'], labels=['4 m/s','7 m/s','10 m/s · Swell'];
const table=(head,body)=>'<table><thead><tr>'+head.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+body.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const area=x=>shapes[x.name][2].toFixed(2), mast=x=>shapes[x.name][3].toFixed(0);
const areas=[...new Set(ranked.map(area))].sort();
for(const x of areas)el('area').add(new Option(x+' m²',x));
for(const x of [...new Set(ranked.map(mast))].sort((a,b)=>a-b))el('mast').add(new Option(x+' mm',x));
el('areas').innerHTML=table(['Wing',...labels],areas.map(a=>[a+' m²',...winds.map(w=>ranked.filter(r=>area(r)===a).reduce((n,r)=>n+r.byWind[w].arrivals,0)+' / 36')]));
const values=r=>[...winds.map(w=>r.byWind[w].arrivals+' / '+r.byWind[w].n),r.total.by60+' / '+r.total.n,r.clear,r.total.driveW.toFixed(2)];
const heading=[...labels,'By 60 s','Windows','Drive W'];
el('repeat').innerHTML=table(['Boat','Pilot',...heading],comparison.map((r,i)=>[r.name+(r.name===ranked[0].name?' ★':''),'<button value="'+i+'">'+({old:'Previous',direct:'Direct',reach:'Reach'})[r.mode]+'</button>',...values(r)]));
function repeat(i){
 const t=comparison[i];
 document.querySelectorAll('#repeat button').forEach(b=>b.closest('tr').classList.toggle('chosen',+b.value===i));
 el('selected').textContent=t.name+' · '+t.mode+' · '+t.total.arrivals+' of 18 arrived';
 el('windStats').innerHTML=table(['Wind','Median s','Mean east m','Braking','Reverse','Misses'],winds.map((w,j)=>{
 const a=t.byWind[w];
 const misses=Object.entries(a.stops).filter(([k])=>k!=='finish').map(([k,v])=>v+' '+k).join(', ');
 return [labels[j],a.medianS?.toFixed(1)??'—',a.meanEastM.toFixed(1),(100*a.brakingFraction).toFixed(1)+'%',(100*a.reverseFraction).toFixed(1)+'%',misses||'—'];
 }));
}
el('repeat').onclick=e=>{if(e.target.tagName==='BUTTON')repeat(+e.target.value)};
repeat(comparison.findIndex(r=>r.name===ranked[0].name&&r.mode==='direct'));
function show(n){
 const r=ranked[n], [beam,blade,a,x,gz]=shapes[r.name], solar=r.power.six;
 document.querySelectorAll('#list button').forEach(b=>b.closest('tr').classList.toggle('chosen',+b.value===n));
 el('title').textContent='Screen rank '+(n+1)+' / 54';
 el('shape').textContent=beam+' mm beam · '+Math.round(blade)+' mm rudder · '+a.toFixed(2)+' m² wing · '+x+' mm station';
 el('bars').innerHTML=winds.map((w,i)=>{const m=r.byWind[w];return '<div><small>'+labels[i]+'</small><div class="bar"><i style="width:'+50*m.arrivals+'%"></i></div><b>'+m.arrivals+' / 2</b> &nbsp; <span>'+m.meanEastM.toFixed(1)+' m mean</span></div>'}).join('');
 el('totals').innerHTML='<b>'+r.clear+' / 1,083</b> energy windows · '+solar.netWhDay.toFixed(1)+' Wh/day solar · '+solar.loadWhDay.toFixed(1)+' Wh/day load · '+gz.toFixed(1)+' mm righting arm at 20°';
 el('detail').innerHTML=table(['Site','Wind','Outcome','Time s','East m','Peak heel','Jibe starts'],rows.filter(t=>t.name===r.name&&!t.draw).map(t=>[t.site,labels[winds.indexOf(t.wind)],'<b class="'+(t.terminal==='finish'?'ok':'fail')+'">'+t.terminal+'</b>',(t.ms/1000).toFixed(1),t.east.toFixed(1),t.peak.toFixed(1)+'°',t.jibes]));
}
function refresh(){
 const v=ranked.filter(r=>(!el('area').value||el('area').value===area(r))&&(!el('mast').value||el('mast').value===mast(r)));
 el('list').innerHTML=table(['Rank','Beam','Blade','m²','Station',...heading],v.map(r=>{const i=ranked.indexOf(r),s=shapes[r.name];return ['<button value="'+i+'">#'+(i+1)+'</button>',s[0],Math.round(s[1]),area(r),mast(r),...values(r)]}));
 el('list').scrollTop=0;show(ranked.indexOf(v[0]));
}
el('list').onclick=e=>{if(e.target.tagName==='BUTTON')show(+e.target.value)};
el('area').onchange=el('mast').onchange=refresh;refresh();
</script></html>`);
