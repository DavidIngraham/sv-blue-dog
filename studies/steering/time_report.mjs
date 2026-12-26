// Local timing explorer. Carry confirmed stops forward and keep open legs explicit.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {join} from 'node:path';
const here=name=>readFileSync(new URL(name,import.meta.url));
const {replay,identities}=JSON.parse(gunzipSync(here('time_limits.json.gz')));
const bytes=here('steerage.json.gz');
assert.equal(createHash('sha256').update(bytes).digest('hex'),identities.standard.archive);
const {records,grid}=JSON.parse(gunzipSync(bytes));
const out=process.argv[2]??'build/analysis/n1-resume/publication/timing';
mkdirSync(out,{recursive:true});
const rows=records.filter(r=>r.mode==='both').map(r=>{
  const original=replay.standard[r.input]??r;
  const longer=replay.turn36[r.input]??original;
  const event=v=>[v.ms/1000,v.terminal];
  return [r.wind,r.draw,event(original),event(longer)];
});
const data=JSON.stringify({rows,minimum:grid.feather.minimumFinishes}).replaceAll('<','\\u003c');
writeFileSync(join(out,'index.html'),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Time to finish</title>
<style>
*{box-sizing:border-box}body{background:#edf3f3;color:#163047;font:16px/1.45 system-ui;margin:0}
main{max-width:940px;padding:20px;margin:auto}header,section{background:white;padding:20px 24px;border-radius:12px;margin-bottom:16px}
header{background:#123046;color:white;border-top:5px solid #269388}
small{letter-spacing:.13em;color:#9cede1;font-weight:650}h1,h2,p{margin:6px 0}h1{font-size:clamp(24px,4vw,36px)}h2{font-size:20px}
input,select,button{font:inherit;accent-color:#07766d}input{width:100%;display:block;margin:14px 0}
select,button{border:1px solid #94a9b7;color:#123046;border-radius:6px;background:white;padding:5px 9px;max-width:100%}
button{cursor:pointer}button[aria-pressed=true]{background:#183b50;color:white}
.note{font-size:14px;color:#4b6578}.spread{display:flex;align-items:center;justify-content:space-between;gap:7px;flex-wrap:wrap}
.bar{display:flex;border-radius:6px;overflow:hidden;height:22px;margin:12px 0}
.finish{background:#097b70}.open{background:#e3b245}.stop{background:#aa5144}
#labels i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:7px 4px;border-bottom:1px solid #dfe8eb}th:first-child,td:first-child{text-align:left}
.pass{color:#045b52;background:#d5f3ea;font-weight:700}.badge{background:#d5f3ea;padding:4px 8px;border-radius:5px}
@media(max-width:580px){main{padding:8px}header,section{padding:12px}button,td,th,#labels{font-size:12px}td,th{padding:6px 2px}button{padding:5px}th:first-child{width:31%}.note{font-size:13px}}
</style>
<main>
<header><small>BLUE DOG &nbsp; / &nbsp; VIRTUAL SEA TRIALS</small>
<h1>How much does the clock matter?</h1>
<p>252 departures · 80 m downwind · antenna correction and minimum steering speed</p></header>
<section>
<div class="spread"><label for="turn">Allowed time per turn</label><select id="turn"><option value="2">18 s · current pilot</option><option value="3">36 s · diagnostic only</option></select></div>
<div class="spread"><label for="time">Stop recording at</label><strong id="seconds"></strong></div>
<input id="time" type="range" min="0" max="300" value="150">
<div class="spread" id="presets"></div>
<div class="bar" id="bar"></div>
<div class="spread" id="labels" aria-live="polite"></div>
<p class="note">Open means the trial has no recorded terminal result yet. Stops include recovery requests and knockdown. The batch simulator reports a knockdown at the recording boundary.</p>
</section>
<section><h2>Arrivals and draws passing the screen</h2>
<p class="note">Green requires at least five arrivals at six sites on every draw. Percentages scale each site's local significant wave height. The last column counts passing draws.</p>
<table><thead><tr><th>Wind · waves</th><th>Arrivals</th><th>Open</th><th>Stops</th><th>Passes</th></tr></thead><tbody id="table"></tbody></table>
</section>
<section><h2>Why did the pilot stop?</h2><p id="stops"></p>
<p class="note">The longer turn window changes controller behavior only when the existing timer would have expired. Extra recording time alone leaves vessel decisions unchanged. These simulated outcomes describe a deliberately difficult test mix. They cannot establish mission reliability or a safe time allowance.</p></section>
</main>
<script>
const {rows,minimum}=${data};
const name={light:'4 m/s · 6 cm',mid:'7 m/s · 14 cm',lower:'8 m/s · 100%',gentler:'10 m/s · 62.5%',smaller:'10 m/s · 75%',between:'10 m/s · 81.25%',near:'10 m/s · 87.5%',swell:'10 m/s · 100%',larger:'10 m/s · 125%',strong:'12 m/s · 100%',storm:'12 m/s · 125%'};
const el=id=>document.getElementById(id);
function update(){
  const t=+el('time').value,mode=+el('turn').value;
  el('seconds').textContent=t+' s';
  const totals={finish:0,open:0,stop:0}, reasons={};
  el('table').innerHTML=Object.entries(name).map(([k,txt])=>{
    const v=rows.filter(x=>x[0]===k),draws={};
    let finish=0,open=0;
    for(const x of v){
      const [end,why]=x[mode];
      draws[x[1]]??=0;
      if(end>t||why==='timeout')open++;
      else if(why==='finish'){draws[x[1]]++;finish++}
      else reasons[why]=(reasons[why]??0)+1;
    }
    const stop=v.length-finish-open;
    totals.finish+=finish;totals.open+=open;totals.stop+=stop;
    const n=Object.keys(draws).length,pass=Object.values(draws).filter(x=>x>=minimum).length;
    return '<tr><td>'+txt+'</td><td>'+finish+'/'+v.length+'</td><td>'+open+'</td><td>'+stop+'</td><td class="'+(pass===n?'pass':'')+'">'+pass+'/'+n+'</td></tr>';
  }).join('');
  el('bar').innerHTML=Object.entries(totals).map(([key,n])=>'<div class="'+key+'" style="width:'+100*n/rows.length+'%"></div>').join('');
  el('labels').innerHTML=Object.entries(totals).map(([key,n])=>'<span><i class="'+key+'"></i><b>'+n+'</b> '+({finish:'arrivals',open:'open',stop:'stops'})[key]+'</span>').join('');
  el('stops').textContent=Object.entries(reasons).sort((a,b)=>b[1]-a[1]).map(([key,n])=>key+' '+n).join(' · ')||'No recorded stops yet.';
  for(const b of document.querySelectorAll('button'))b.setAttribute('aria-pressed',Number(b.value)===t);
}
for(const t of [60,90,120,150,180,240,300]){
  const b=document.createElement('button');b.textContent=t+' s';b.value=t;b.onclick=()=>{el('time').value=t;update()};el('presets').append(b);
}
el('time').oninput=el('turn').onchange=update;update();
</script></html>`);
