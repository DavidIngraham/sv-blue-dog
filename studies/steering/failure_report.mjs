// node studies/steering/failure_report.mjs <trace directory> <output directory>
// Generate an offline explorer from the paired virtual departures, with no
// additional solver calls. Angles are degrees, positions and speeds are SI.
import {gunzipSync} from "node:zlib";
import {readFileSync as read, readdirSync, mkdirSync, writeFileSync} from "node:fs";
import {join} from "node:path";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";

const [dir,out] = process.argv.slice(2);
const files = readdirSync(dir).sort();
const results = [];
const bands = [];
const deg = x => Math.round(x * 180 / Math.PI);
const round = x => Math.round(x * 100) / 100;
const hash = path => createHash("sha256").update(read(path)).digest("hex");
for (const file of files) {
  const data = read(join(dir,file));
  if (file.startsWith("bands-")) bands.push(...JSON.parse(data));
  if (!file.endsWith(".json.gz")) continue;
  const {frames,health,...r} = JSON.parse(gunzipSync(data));
  const screen = frames.filter(f=>f.ms<=r.at);
  const index = screen.findIndex(f=>Math.abs(f.yaw)>=Math.PI/3);
  const f = screen[index];
  const end = screen.at(-1);
  if(r.original==="Turn") assert.equal(screen.at(-2).ms-screen.at(-2).started,18000);
  if(r.original==="Domain") assert(Math.abs(end.estRoll)>1.1 && !end.reason);
  if(r.original==="Servo") assert.equal(health.reason,"stall");
  const before = screen.slice(-182,-1);
  const avg = key => before.reduce((s,x)=>s+x[key],0)/before.length;
  results.push({...r,first:index,wet:f?.wet,opposed:f?.moment*f?.yaw<0,
    lastMode:screen.at(-2).mode,forward:avg("forward"),meanWet:avg("wet"),
    lastSeconds:frames.at(-1).ms/1000,
    samples:frames.map(p=>[deg(p.yaw),deg(p.target),deg(p.roll),deg(p.rudder),round(p.forward),
      round(p.x),p.mode,Math.round(100*p.wet),deg(p.sail),deg(p.estYaw)])});
}
assert.equal(results.length,168);
assert.equal(bands.length,72);
const key = r=>[r.name,r.site,r.draw].join("/");
assert.equal(new Set(results.map(key)).size,168);
for (const band of ["flat","local","incoming"]) {
  const group=bands.filter(r=>r.band===band);
  assert.equal(new Set(group.map(key)).size,24);
  assert(group.every(r=>results.some(x=>key(x)===key(r))));
}
const summary = {parent:hash(new URL("compact.json.gz",import.meta.url)),
  replay:hash(new URL("failure_replay.mjs",import.meta.url)),bands,
  runs:results.map(({samples,...r})=>r)};
writeFileSync(join(dir,"outcomes.json"),JSON.stringify(summary));
mkdirSync(out,{recursive:true});
const misses=results.filter(r=>r.original!=="finish");
const swung=misses.filter(r=>r.first>=0);
const turns=misses.filter(r=>r.original==="Turn");
const med=values=>values.sort((a,b)=>a-b)[Math.floor(values.length/2)];
console.log({misses:misses.length,swung:swung.length,wet:swung.filter(r=>r.wet>.9).length,
  opposed:swung.filter(r=>r.opposed).length,firstSeconds:med(swung.map(r=>r.first))/10,
  jibes:turns.filter(r=>r.lastMode==="Jibe").length,medianSpeed:med(turns.map(r=>r.forward)),
  medianWet:med(turns.map(r=>r.meanWet)),finished:results.filter(r=>r.extended==="finish").length});
const rows=JSON.stringify(results).replaceAll("<","\\u003c");
writeFileSync(join(out,"index.html"),`<!DOCTYPE html><html lang="en">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blue Dog · Where the turn gets away</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#f4f5ef;color:#15393e;font:16px/1.45 system-ui}
header{background:#15393e;color:white}main,header div{max-width:1040px;margin:auto;padding:22px}
h1{font:normal clamp(29px,5vw,46px) Georgia;margin:6px 0}small{color:#537173}
header small{color:#99d8c8;letter-spacing:.14em}h2{font-size:19px;margin:4px 0 9px}
select,button{border-radius:5px;font:inherit;padding:8px;background:#fff;color:#155f5c;border:1px solid #668c86;max-width:100%;cursor:pointer}
button:hover{background:#ddf5ec}select{width:100%}
section{background:white;border:1px solid #d5ddda;border-radius:9px;padding:18px;margin:14px 0}
.controls,.stats{display:flex;gap:10px;flex-wrap:wrap;margin:9px 0}
.stats{justify-content:space-between;font-variant-numeric:tabular-nums;gap:16px}
.stats b{display:block;font-size:22px;color:#103f46}
input{accent-color:#066960;width:100%;margin:14px 0;cursor:pointer}
svg{width:100%;height:auto;display:block;touch-action:pan-y}text{font:14px system-ui;fill:#456467}
a{color:#01635f}p{margin:8px 0}#status{font-weight:bold;color:#9f4d1a}
@media(max-width:600px){main,header div{padding:12px}section{padding:10px}.stats small{width:28%}.stats b{font-size:17px}button{font-size:14px}}
</style>
<header><div><small>BLUE DOG / 168 SIMULATED DEPARTURES</small><h1>Where the turn gets away</h1>80 m eastbound · 10 m/s following wind · Power planning enabled</div></header>
<main>
<div class="controls"><button data-case="Lyle Sandbar">Failed turn</button><button data-case="Koberg Beach">Heel stop</button><button data-case="Memaloose Island">Clean arrival</button><button data-case="Mosier">Late arrival</button></div>
<label for="run">Beam / rudder span · site · wave draw · original outcome → extended outcome</label>
<select id="run"></select>
<section><div id="status"></div><p id="explain"></p>
<div id="plot"></div>
<input aria-label="Replay time in tenths of seconds" id="time" type="range" min="0" step="1">
<div class="stats" id="stats"></div>
<button id="event">Jump to first 60° swing</button> <button id="end">Jump to stop</button>
<p><small>Drag the time slider or use the arrow keys. A negative forward speed means the boat is moving stern first relative to the mean current. Blade coverage does not measure steering force. The wing angle is relative to its transverse mount.</small></p>
</section>
<h2>Reading the stops</h2>
<p><b>Turn</b> means an 18 s maneuver deadline expired. <b>Domain</b> means the estimated roll exceeded 63° in these original stops. <b>Servo</b> records a stall report. <b>Stale</b> marks expired input. <b>Limit</b> is the 60 s recording cutoff. The same run continues to the first stop or 150 s.</p>
<p><a href="../compact/">Compare all 14 designs</a></p></main>
<script>
const runs=${rows};
const id=s=>document.getElementById(s), pick=id("run"),clock=id("time");
runs.forEach((r,i)=>pick.add(new Option(r.name.slice(1,4)+" / "+r.name.slice(5)+" mm · "+r.site+" · "+(r.draw?"repeat":"first")+" · "+r.original+(r.original==="Limit"?" → "+r.extended:""),i)));
let current;
function update(){
 const a=current.samples[+clock.value];
 const vals=[["Time",(+clock.value/10).toFixed(1)+" s"],["Pilot",a[6]],["Heading",a[0]+"°"],["Target",a[1]+"°"],["Estimate",a[9]+"°"],["Roll",a[2]+"°"],["Rudder",a[3]+"°"],["Blade wet",a[7]+"%"],["Wing",a[8]+"°"],["Forward",a[4]+" m/s"],["East",a[5]+" m"]];
 id("stats").innerHTML=vals.map(([k,v])=>"<small>"+k+"<b>"+v+"</b></small>").join("");
 const x=46+826*clock.value/clock.max;
 id("cursor").setAttribute("transform","translate("+x+" 0)");
}
function loadRun(){
 current=runs[pick.value];const r=current;
 clock.max=r.samples.length-1;clock.value=r.first<0?clock.max:r.first;
 id("event").disabled=r.first<0;
 id("status").textContent=r.extended+" at "+r.lastSeconds.toFixed(1)+" s · "+(r.first<0?"No 60° excursion in the original window":"First 60° excursion at "+(r.first/10).toFixed(1)+" s");
 id("explain").textContent=r.original==="Turn"?"The last maneuver was a "+r.lastMode.toLowerCase()+". Forward speed averaged "+r.forward.toFixed(2)+" m/s over the last 18 s, with "+Math.round(100*r.meanWet)+"% mean blade immersion.":r.original==="Limit"?"The dashed line marks the original 60 s cutoff. The remainder shows what happened with more time.":"Compare the heading change with heel and forward speed. The heading target stays near zero on a direct run east.";
 const x=i=>46+826*i/clock.max;
 let s='<svg viewBox="0 0 905 360" role="img" aria-label="Time histories for absolute heading, absolute heel and signed forward speed">';
 for(const [k,label,lo,hi,top,color] of [[0,"Heading away from east (°)",0,180,24,"#00796e"],[2,"Heel magnitude (°)",0,90,136,"#b85122"],[4,"Forward speed (m/s)",-2,3,248,"#345290"]]){
  const y=v=>top+80*(hi-v)/(hi-lo);
  s+='<text x="46" y="'+(top-6)+'" style="fill:'+color+';font-weight:bold">'+label+'</text>';
  for(const v of [lo,0===lo?(k?63:60):0,hi])s+='<path stroke="#d6e2de" d="M46 '+y(v)+'h826"/><text text-anchor="end" x="39" y="'+(y(v)+4)+'">'+v+'</text>';
  s+='<polyline stroke="'+color+'" stroke-width="2" fill="none" points="'+r.samples.map((a,i)=>x(i).toFixed(1)+","+y(k===4?a[k]:Math.abs(a[k])).toFixed(1)).join(" ")+'"/>';
 }
 for(let i=0;i<=5;i++)s+='<text x="'+x(i*clock.max/5)+'" y="352" text-anchor="middle">'+(i*clock.max/50).toFixed(1)+' s</text>';
 if(+clock.max>600)s+='<path stroke="#52605f" stroke-dasharray="5,4" d="M'+x(600)+' 18v310"/>';
 id("plot").innerHTML=s+'<path id="cursor" stroke="#1a3038" stroke-width="2" d="M0 22v306"/></svg>';update();
}
function example(site){pick.value=runs.findIndex(r=>r.site===site&&r.name===(site==="Koberg Beach"?"B505R200":"B530R280")&&r.draw===(site==="Mosier"?71:0));loadRun()}
document.querySelectorAll("[data-case]").forEach(b=>b.onclick=()=>example(b.dataset.case));
pick.onchange=loadRun;clock.oninput=update;
id("event").onclick=()=>{clock.value=current.first;update()};id("end").onclick=()=>{clock.value=clock.max;update()};
example("Lyle Sandbar");
</script></html>`);
