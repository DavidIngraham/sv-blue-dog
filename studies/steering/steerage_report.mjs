// Generate a self-contained drill-down from the paired, verified study archive.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';
const {scores,records,grid,freshComparison:test}=JSON.parse(gunzipSync(readFileSync(new URL('steerage.json.gz',import.meta.url))));
const out=process.argv[2]??'build/analysis/n1-resume/publication/steerage';
mkdirSync(out,{recursive:true});
const rows=records.map(({suite,wind,mode,site,draw,terminal,reason,hsM,rejected,east,peak})=>
  ({suite,wind,mode,site,draw,terminal,reason,hsM,rejected,east,peak}));
const data=JSON.stringify({scores,rows,minimum:grid.feather.minimumFinishes,speed:grid.minimumMps}).replaceAll('<','\\u003c');
writeFileSync(join(out,'index.html'),`<!doctype html><html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Navigation and steering speed</title>
<style>
:root{font:16px/1.47 system-ui;color:#142d40;background:#eef3f4}
*{box-sizing:border-box}
main{margin:auto;max-width:1080px;padding:20px}
header,section{border-radius:14px;background:white;padding:20px 24px;margin-bottom:16px}
header{color:white;background:#112f44;border-top:5px solid #0d847a}
h1,h2,h3{line-height:1.2;margin:0 0 10px}
h1{font-size:clamp(24px,4vw,42px);letter-spacing:-.03em}h2{font-size:20px}h3{font-size:16px}
p{margin:6px 0}small{display:block;color:#9ee3dd;font-weight:650;letter-spacing:.14em;margin:0 0 10px}
button,select{font:inherit;cursor:pointer;border:1px solid #9eb1bd;border-radius:7px;padding:6px 10px;color:inherit;background:white}
select{max-width:100%;color:#142d40}label{display:inline-block;margin:8px 12px 0 0;max-width:100%}
table{border-collapse:collapse;text-align:right;width:100%;font-variant-numeric:tabular-nums}
td,th{padding:8px 7px;border-bottom:1px solid #dde6e9}
th{font-size:.92em;font-weight:650}
th:first-child,td:first-child{text-align:left}
td:first-child{color:#365467}
.note{font-size:14px;color:#4c6472}.wrap{overflow-x:auto}
#cases button{border:0;color:#0a6075;text-decoration:underline;text-underline-offset:3px;background:transparent;text-align:left;padding:4px}
#cases tr:has([aria-pressed=true]){outline:2px solid #145e73;outline-offset:-2px;background:#eef8fb}
#cases button[aria-pressed=true]{font-weight:700}
.good{background:#d2efe8;color:#005344}.bad{background:#fce8d9;color:#8c380f}
.marks{display:inline-flex;gap:4px;vertical-align:middle;justify-content:flex-end;min-width:134px}
.mark{display:inline-block;width:19px;font-size:13px;font-weight:700;text-align:center;border-radius:4px}
.total{display:inline-block;min-width:72px;font-weight:650}
#summary{display:grid;grid-template-columns:1fr 1fr;gap:16px}
#summary section{min-width:0}
.balance{padding:8px 12px;border-left:4px solid #0c837a;background:#edf8f5;margin:12px 0}
.scale{display:flex;align-items:center;gap:8px;font-size:14px;flex-wrap:wrap}.sample{padding:2px 8px;border-radius:4px}
#pairs{min-width:560px}
@media(max-width:780px){
  main{padding:8px}header,section{padding:14px}#summary{display:block}td,th{padding:6px 4px}
  .marks{display:flex;min-width:0;gap:2px;margin-top:3px}.total{min-width:0}.mark{width:14px;font-size:11px}
  table{font-size:13px}.note,.scale{font-size:13px}#cases th{overflow-wrap:anywhere}
}
</style>
<main>
<header><small>BLUE DOG &nbsp; / &nbsp; VIRTUAL SEA TRIALS</small>
<h1>Navigation and steering speed</h1>
<p>80 m downwind · 150 s · six Gorge sites · 1.20 m hull · 0.28 m² fixed wing</p>
<label>Explore conditions<br><select id="phase">
<option value="all">All paired draws</option>
<option value="fresh">New draws · 853 and 962</option>
<option value="screen">Height sweep · 407 and 512</option>
<option value="repeat">Boundary · 621 and 734</option>
<option value="factor">Isolated changes · 621 and 734</option>
</select></label></header>
<section><h2>Two unused draws · five settings</h2>
<div class="wrap"><table><thead><tr><th>Outcome</th><th>Yaw pilot</th><th>Both changes</th></tr></thead>
<tbody>${[['Verified finishes','finish',0],['Position RMS (m)','positionM',3],['Stale location stops','missingLocation',0],['Time below target (%)','slow',1,100]].map(([label,key,d,scale=1])=>'<tr><td>'+label+'</td>'+['yaw','both'].map(m=>'<td>'+(test[m][key]*scale).toFixed(d)+'</td>').join('')+'</tr>').join('')}</tbody></table></div>
<p class="balance">Across ${test.both.n} paired departures on draws 853 and 962, the combined pilot gained ${test.gained} finishes and lost ${test.lost}.</p></section>
<section><h2>Which conditions passed?</h2>
<p class="note">Select a wind and wave setting. Each small number counts verified arrivals at six sites on one draw. A setting passes when every draw has at least five arrivals. Percentages scale each site's local significant wave height.</p>
<div class="scale"><span class="sample good">5 or 6 · pass</span><span class="sample bad">0 to 4 · miss</span><span id="legend"></span></div>
<table id="cases"><thead><tr><th>Wind · waves</th><th>Yaw pilot</th><th>Both changes</th></tr></thead><tbody></tbody></table>
<p class="note">Both changes combine antenna correction with a minimum predicted steering speed. The extra settings outside the five boundary conditions have only two draws.</p></section>
<div id="details" aria-live="polite"></div>
<p class="note">All results come from simulation. The same seeds recur across weather settings. An arrival can include periods of low speed or excessive heel. These runs cannot establish an operating limit.</p>
</main>
<script>
const {scores,rows,minimum,speed}=${data};
const label={light:'4 m/s · 6 cm',mid:'7 m/s · 14 cm',lower:'8 m/s · 100%',gentler:'10 m/s · 62.5%',smaller:'10 m/s · 75%',between:'10 m/s · 81.25%',near:'10 m/s · 87.5%',swell:'10 m/s · 100%',larger:'10 m/s · 125%',strong:'12 m/s · 100%',storm:'12 m/s · 125%'};
const names={yaw:'Yaw pilot',antenna:'Antenna',floor:'Speed',both:'Both'};
const el=id=>document.getElementById(id);
const selector=el('phase');
let active='swell';
function result(v){
  return '<td><span class="marks">'+v.counts.map((n,i)=>'<span class="mark '+(n>=minimum?'good':'bad')+'" title="Draw '+v.draws[i]+'">'+n+'</span>').join('')+'</span> <span class="total">'+v.finish+'/'+v.n+'</span></td>';
}
function display(k){
  const phase=selector.value,data=scores[phase];
  if(!data[k])k=Object.keys(data)[0];
  active=k;
  const t=data[k],modes=phase==='factor'?Object.keys(names):['yaw','both'];
  const y=t.both;
  el('legend').textContent='Selected draws in order · '+y.draws.join(', ');
  document.querySelector('#cases tbody').innerHTML=Object.entries(data).map(([w,t])=>'<tr><th><button aria-pressed="'+(w===k)+'" data-w="'+w+'">'+label[w]+'</button></th>'+result(t.yaw)+result(t.both)+'</tr>').join('');
  const headings=modes.map(m=>'<th>'+names[m]+'</th>').join('');
  const metrics=(title,spec,summary)=>'<section><h2>'+title+'</h2><div class="wrap"><table><thead><tr><th>Measure</th>'+headings+'</tr></thead><tbody>'+spec.map(([name,key,digits=0,scale=1])=>'<tr><td>'+name+'</td>'+modes.map(m=>'<td>'+(t[m][key]==null?'—':(scale*t[m][key]).toFixed(digits))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><p class="note">'+summary+'</p></section>';
  const nav=metrics('Navigation',[
    ['Position RMS (m)','positionM',3],['Velocity RMS (m/s)','velocityMps',3],
    ['Peak error (m)','positionPeakM',2],['Rejected fixes','rejected'],['Oldest fix (s)','maxAgeMs',1,0.001],
    ['Usable samples (%)','validFraction',1,100],['Stale location stops','missingLocation'],['Stale wind stops','staleWind']
  ],'Root-mean-square horizontal errors use valid samples only. Velocity uses the latest estimate at each grant. Stale flags may overlap.');
  const motion=metrics('Progress and steering',[
    ['Arrivals','finish'],['Mean east (m)','eastM',1],['Mean RMS heel (°)','rollRmsDeg',1],
    ['Below '+speed+' m/s (%)','slow',1,100],['Astern (%)','reverse',1,100],
    ['Speed misses (%)','deficientFraction',1,100],['Yaw excess (%)','excessFraction',1,100],['Drive power (W)','driveW',2]
  ],'Speed misses count active forecasts below the required path. Actual low speed and reverse motion use all samples. A dash means the constraint was off.');
  const matched={};
  for(const r of rows){
    if(r.wind!==k||!modes.includes(r.mode)||(phase!=='all'&&r.suite!==phase))continue;
    const pair=matched[r.draw+' '+r.site]??={draw:r.draw,site:r.site,hs:r.hsM};
    pair[r.mode]=r;
  }
  const pairs=Object.values(matched).sort((a,b)=>a.draw-b.draw||a.site.localeCompare(b.site));
  const stop=r=>r.terminal==='Stale'&&r.reason===13?'Stale · location':r.terminal;
  const body=pairs.map(r=>'<tr><td>'+r.draw+' · '+r.site+' · '+(100*r.hs).toFixed(1)+' cm</td>'+modes.map(m=>'<td class="'+(r[m].terminal==='finish'?'good':'bad')+'">'+stop(r[m])+'</td>').join('')+'</tr>').join('');
  el('details').innerHTML='<section><h2>'+label[k]+' · '+y.n+' departures per pilot</h2><p class="balance">The combined pilot gained <b>'+t.gained.length+'</b> arrivals and lost <b>'+t.lost.length+'</b> compared with the yaw pilot on the same departures.</p><p class="note">Draws · '+y.draws.join(', ')+'. '+(phase==='factor'?'Antenna and Speed each enable one change in isolation.':'Select Isolated changes above to compare the two changes separately at 10 m/s in full swell.')+'</p></section>'+
    '<div id="summary">'+nav+motion+'</div><section><h2>Matched outcomes by site</h2><div class="wrap"><table id="pairs"><thead><tr><th>Draw · site · height</th>'+headings+'</tr></thead><tbody>'+body+'</tbody></table></div><p class="note">Stale · location indicates that the drift check lacked a usable location. A false finish failed the independent arrival check.</p></section>';
}
el('cases').onclick=e=>{const k=e.target.dataset.w;if(k){display(k);document.querySelector('[aria-pressed=true]').focus({preventScroll:true})}};
selector.onchange=()=>display(active);
display(active);
</script></html>`);
