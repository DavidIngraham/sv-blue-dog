// Render an offline comparison of matched 80 m departures from the trial archive.
import {readFileSync,writeFileSync,mkdirSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {join} from "node:path";
const raw=JSON.parse(gunzipSync(readFileSync(new URL("continuous.json.gz",import.meta.url))));
const {scores,groups,pairs}=raw;
const out=process.argv[2];
mkdirSync(out,{recursive:true});
const data=JSON.stringify({scores,groups,pairs}).replaceAll("<","\\u003c");
writeFileSync(join(out,"index.html"),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Fixed wing in swell</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1080px;padding:36px 4% 90px;background:#eff3ef;color:#143044;font:16px/1.5 system-ui}header{border-top:4px solid #153f50;padding:16px 0 10px;font-weight:700;color:#295267;letter-spacing:.1em;font-size:12px}h1{font:normal clamp(34px,5vw,53px)/1.09 Georgia;margin:2px 0}p{max-width:79ch}h2{letter-spacing:-.025em;font-size:22px;margin:24px 0 8px}section{background:#fff;border-radius:12px;padding:16px;margin:16px 0}button{color:inherit;cursor:pointer;font:inherit;border:1px solid #c8d8d6;border-radius:7px;text-align:left;background:white;padding:12px}button:hover,button[aria-pressed=true]{outline:2px solid #175c70;background:#f4fbfa}#cases{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:11px}.rail{display:flex;gap:4px;align-items:center;margin-top:5px}.rail i{background:#e2e8e7;width:6%;height:13px;border-radius:2px}.rail em{min-width:28px;font-weight:650;font-style:normal}.rail .old{background:#6885a3}.rail .new{background:#087765}.pass{color:#086952;font-size:12px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font:14px/1.55 system-ui;white-space:nowrap;font-variant-numeric:tabular-nums;text-align:right}td,th{padding:8px 9px;border-bottom:1px solid #dae5e4}td:first-child,th:first-child{text-align:left}th{background:#e9f0ef}.note{font-size:14px;color:#485f68}.yes{color:#086952;font-weight:650}.no{color:#934625}#detail p{margin:10px 0}#detail h2{margin:4px 0}.legend{display:flex;flex-wrap:wrap;gap:15px;font-size:14px}.legend b:first-child{color:#526f90}.legend b:last-child{color:#086952}#dev{width:100%;margin-top:10px}small{display:block;color:#536974}
@media(max-width:500px){body{padding:20px 3%}section{padding:11px}button{padding:9px;font-size:14px}.rail{gap:2px}#cases{grid-template-columns:1fr 1fr;gap:8px}.rail i{height:11px}td,th{padding:7px}}
</style>
<header>BLUE DOG &nbsp; / &nbsp; SC-01 &nbsp; / &nbsp; SIMULATION</header>
<h1>Can feathering keep the boat on course?</h1>
<p>Both pilots sail directly downwind with a fixed 0.28 m² wing. Each gets 150 seconds for the same 80 m departure. The 1.20 m boat has a 530 mm beam and a 200 mm rudder.</p>
<h2>Arrivals across six sites</h2>
<p class="legend"><b>■ Earlier pilot</b><b>■ Continuous feathering</b></p>
<div id="cases"></div>
<p class="note">Swell is the local wave field, with an 18–29 cm significant height across sites. Each row shows 12 attempts. A gap separates the two draws. Green check marks require at least five finishes on each draw. Select a condition to see matched outcomes below.</p>
<section id="detail" aria-live="polite"></section>
<h2>Development runs</h2>
<p class="note">These four earlier draws helped tune the controller. They are excluded from the eleven comparisons above.</p>
<button id="dev">Inspect development runs</button>
<p class="note">Wave height is the combined significant height of both components at each site. The sweep retains local periods, directions and opposing current. A successful passage in this simulator cannot establish a safe operating limit.</p>
<script>
const {scores,groups,pairs}=${data};
const names={light:'4 m/s · 6 cm',mid:'7 m/s · 14 cm',lower:'8 m/s · Swell',gentler:'10 m/s · 62.5% Swell',smaller:'10 m/s · 75% Swell',between:'10 m/s · 81.25% Swell',near:'10 m/s · 87.5% Swell',swell:'10 m/s · Swell',larger:'10 m/s · 125% Swell',strong:'12 m/s · Swell',storm:'12 m/s · 125% Swell',development:'Development · 10 m/s'};
const el=id=>document.getElementById(id);
function rail(r,cls){
 return '<div class="rail"><em>'+r.finish+'</em>'+Object.values(r.draws).map(n=>Array.from({length:6},(_,i)=>'<i class="'+(i<n?cls:'')+'"></i>').join('')).join('<span></span>')+'<span class="pass">'+(r.clears?'✓':'')+'</span></div>';
}
const table=(head,rows)=>'<div class="scroll"><table><thead><tr>'+head.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const outcome=t=>'<span class="'+(t.terminal==='finish'?'yes':'no')+'">'+t.terminal+'</span>';
function select(w){
 document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.value===w)));
 const p=pairs[w],s=scores[w],rows=groups[w], details=[];
 for(let i=0;i<rows.length;i+=2){
  const a=rows[i],b=rows[i+1];
  details.push([a.site,a.draw,(100*a.hsM).toFixed(1),outcome(a),outcome(b),a.east.toFixed(1),b.east.toFixed(1),b.peak.toFixed(1)+'°']);
 }
 const load=(name,x)=>[name,x.thrustN.toFixed(2),x.sideN.toFixed(2),x.rollW.toFixed(3),x.yawW.toFixed(3)];
 const metric=(name,x)=>[name,x.finish+' / '+x.n,x.early,x.eastM.toFixed(1),x.rollRmsDeg.toFixed(1)+'°',x.yawRmsDeg.toFixed(1)+'°',(100*x.slow).toFixed(1)+'%',(100*x.reverse).toFixed(1)+'%',x.driveW.toFixed(2)];
 el('detail').innerHTML='<h2>'+names[w]+'</h2><p>'+(p.both||0)+' arrived with both pilots · '+(p.gain||0)+' only with feathering · '+(p.loss||0)+' only with the earlier pilot · '+(p.neither||0)+' with neither</p>'+
 table(['Pilot','Arrivals','By 60 s','East m','Roll RMS','Yaw RMS','Slow','Reverse','Drive W'],[metric('Earlier',s.direct),metric('Continuous',s.continuous)])+
 '<p class="note">Slow counts samples below 0.65 m/s through water, including reverse motion. RMS means root mean square. Roll averages each departure equally. Yaw and speed use every observed sample. Stops can cut exposure short.</p>'+
 table(['Pilot','Thrust N','Mean absolute side force N','Roll W','Yaw W'],[load('Earlier',s.direct),load('Continuous',s.continuous)])+
 '<p class="note">During active predictions, negative sail power removes energy from that rotation. Positive power adds energy. Side force uses absolute values. The 10 m/s Swell comparison shows the conflict between roll and yaw.</p>'+
 table(['Site','Draw','Waves cm','Earlier','Continuous','Earlier m','New m','New peak heel'],details);
}
for(const [key,label] of Object.entries(names)){
 const b=key==='development'?el('dev'):document.createElement('button');
 if(key!=='development'){
  b.innerHTML='<b>'+label+'</b>'+rail(scores[key].direct,'old')+rail(scores[key].continuous,'new');
  el('cases').appendChild(b);
 }
 b.value=key;b.onclick=()=>select(key);
}
select("swell");
</script></html>`);
