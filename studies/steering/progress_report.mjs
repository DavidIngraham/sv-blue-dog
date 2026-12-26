// Self-contained paired comparison, generated from the scored run without live data.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';

const {grid,groups,records}=JSON.parse(gunzipSync(readFileSync(new URL('progress.json.gz',import.meta.url))));
const out=process.argv[2]??'build/analysis/n1-resume/publication/progress';
mkdirSync(out,{recursive:true});
const rows=records.map(({wind,site,draw,mode,ms,east,vmgMps,driveJPerM,controlFraction,recoveryMs,
  openRecoveryMs,terminal,fault,hsM,extensions,sharedPrefix})=>
  ({wind,site,draw,mode,ms,east,vmgMps,driveJPerM,controlFraction,recoveryMs,
    openRecoveryMs,terminal,fault,hsM,extensions,sharedPrefix}));
const data=JSON.stringify({groups,rows,cfg:grid.progress,speed:grid.minimumMps}).replaceAll('<','\\u003c');
writeFileSync(join(out,"index.html"),`<!doctype html><html lang="en"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blue Dog | Control in Gorge swell</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#133546;background:#f4f6f4;font:16px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1140px;margin:auto;padding:28px 20px}h1,h2,h3,p{margin:0}h1{font-size:clamp(26px,4.4vw,46px);letter-spacing:-.045em;font-weight:700}
h2{font-size:21px;letter-spacing:-.02em}h3{font-size:16px}header{padding:25px 28px;background:#103348;color:white;border-radius:14px}
header p{color:#c4e7ed;max-width:68ch;margin-top:5px}.eyebrow{text-transform:uppercase;letter-spacing:.17em;color:#86e1cf;font-size:12px;font-weight:700}
section{margin-top:22px}.controls{display:flex;gap:12px;flex-wrap:wrap;align-items:center;justify-content:space-between}
button,select{font:inherit;color:inherit;cursor:pointer;border:1px solid #bbcece;background:white;padding:7px 10px;border-radius:7px}
button:hover{border-color:#077c72}button[aria-pressed=true]{background:#106e68;color:white;border-color:#106e68}
button:focus-visible,select:focus-visible{outline:3px solid #d38c22;outline-offset:2px}
#cases{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}#cases button,small,footer,.meta,details{font-size:14px}
#cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:12px 0}
article,.panel{background:white;border:1px solid #d7e3e0;border-radius:12px;padding:16px}
.big{display:block;font-weight:650;font-size:32px;color:#0b6a63;margin:5px 0;line-height:1.2}
.meta,footer,details{color:#536b75}article .meta{border-bottom:1px solid #dce8e6;padding:4px 0 10px;margin-bottom:8px}
article small{display:block;margin-top:4px}summary{cursor:pointer;color:#0b6760;font-weight:600}
.panel h2{margin-bottom:4px}.scroll{overflow:auto;max-height:490px}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:9px;text-align:right;border-bottom:1px solid #e0e8e7;white-space:nowrap}th:first-child,td:first-child{text-align:left}
thead{position:sticky;top:0;background:#e8f1f1;z-index:1}td b{font-weight:660;color:#106e68}
td .bar{background:linear-gradient(to right,#cfebe6 var(--value),transparent 0);padding:4px 5px;display:block}
#pairs .pair{text-align:left}#pairs td small{display:block;color:#576e76}#pairs tr:hover{background:#eef7f4}footer{margin:22px 0}
@media(max-width:900px){#cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){main{padding:12px}header{padding:20px}#cards{grid-template-columns:1fr}article,.panel{padding:13px}.big{font-size:27px}select{max-width:100%}}
</style>
<main>
<header><div class="eyebrow">BLUE DOG &nbsp; / &nbsp; Virtual sea trials</div>
<h1>Control in Gorge swell</h1>
<p>How much time does a productive turn need? Compare an 18-second limit with extra time earned by reducing heading error on the same 80 m downwind leg.</p></header>
<section>
<div class="controls"><h2>Wind and wave height</h2>
<select id="phase" aria-label="Wave draws"><option value="all">All draws</option><option value="prior">Original draws</option><option value="new">Two new draws</option></select></div>
<div id="cases"></div>
<div id="details" aria-live="polite"><p id="sample" class="meta"></p><div id="cards"></div><p id="events"></p></div>
</section>
<section class="panel"><h2>Across conditions</h2><p class="meta">Progress-aware pilot. Wave percentages scale both components at each site. Control and recovery have different denominators.</p>
<div class="scroll"><table><thead><tr><th>Wind / waves</th><th>Legs</th><th>Control</th><th>East m/s</th><th>Drive J/m</th><th>Recovered</th><th>Stops</th><th>Knockdowns</th></tr></thead><tbody id="overview"></tbody></table></div>
</section>
<section class="panel">
<div class="controls"><h2>Matched departures</h2><label><input type="checkbox" id="only"> Extended turns only</label></div>
<p class="meta" id="count"></p>
<div class="scroll"><table id="pairs"><thead><tr><th>Site · draw</th><th>Seconds</th><th>Control</th><th>East m</th><th>East m/s</th><th>Drive J/m</th><th>Recoveries</th><th>Event</th></tr></thead><tbody></tbody></table></div>
</section>
<section><details open><summary>Reading the trial</summary>
<p id="method"></p>
<p>Recovery starts after initial acquisition. A sustained loss counts even if the boat never regains control. The median uses completed recoveries only. Stopping early shortens exposure. An open leg at the recording limit has an unknown outcome.</p>
<p>All conditions combines the full sample. The five boundary settings have more draws than the other settings. The mixture represents this experiment only.</p>
<p>A knockdown can coincide with a supervisor fault. Stops count the departure once. Eastward speed includes current and time at launch. Energy covers the two drives and uses signed net progress. A dash means the denominator was unavailable or nonpositive.</p>
</details></section>
<footer>SC-01 · 1.20 m length limit · 0.53 m beam · 0.28 m² fixed wing · Experimental simulation only. No launch or operating approval.</footer>
</main><script>
const {groups,rows,cfg,speed}=${data};
const labels={total:"All conditions",light:"4 m/s · 6 cm",mid:"7 m/s · 14 cm",lower:"8 m/s · 100%",gentler:"10 m/s · 62.5%",smaller:"10 m/s · 75%",between:"10 m/s · 81.25%",near:"10 m/s · 87.5%",swell:"10 m/s · 100%",larger:"10 m/s · 125%",strong:"12 m/s · 100%",storm:"12 m/s · 125%"};
const get=id=>document.getElementById(id);
const num=(v,n=1)=>v==null?"—":v.toFixed(n);
const pct=v=>v==null?"—":num(100*v)+"%";
const recovery=r=>r.recovered+" / "+(r.recovered+r.unresolved);
const card=(label,main,baseline,lines)=>'<article><h3>'+label+'</h3><span class="big">'+main+'</span><p class="meta">18 s limit &nbsp; '+baseline+'</p>'+lines.map(v=>'<small>'+v+'</small>').join("")+'</article>';
let selected="smaller";
function draw(){
  const phase=get("phase").value,g=groups[phase];
  if(!g[selected]) selected="total";
  const keys=Object.keys(labels).filter(k=>g[k]);
  get("cases").innerHTML=keys.map(k=>'<button data-w="'+k+'" aria-pressed="'+(selected===k)+'">'+labels[k]+'</button>').join("");
  const {progress:p,fixed:f}=g[selected];
  const sample=rows.filter(r=>(selected==="total"||r.wind===selected)&&(phase==="all"||((phase==="new")===(r.draw>=1073))));
  const heights=sample.map(r=>r.hsM*100);
  get("sample").textContent=p.departures+" matched departures per pilot · "+num(Math.min(...heights))+"–"+num(Math.max(...heights))+" cm significant height · "+num(p.exposureS/60)+" min observed with progress checks";
  get("cards").innerHTML=[
    card("Controllability",pct(p.controlFraction),pct(f.controlFraction),[
      num(p.controlS,0)+" s tracking with speed and heel in bounds",
      "Heading "+pct(p.headingFraction)+" · speed "+pct(p.speedFraction)+" · heel "+pct(p.heelFraction)]),
    card("Productivity",num(p.vmgMps,3)+" m/s",num(f.vmgMps,3)+" m/s",[
      num(p.meanEastM)+" m mean eastward progress",num(p.driveJPerM,2)+" drive J/m vs "+num(f.driveJPerM,2)]),
    card("Recoverability",pct(p.recoveryFraction),pct(f.recoveryFraction),[
      recovery(p)+" episodes recovered · "+num(p.recoveryMedianS)+" s median",
      (p.departures-p.acquired)+" never acquired control"]),
    card("Safety",p.stops+" stops",f.stops+" stops",[
      p.knockdowns+" knockdowns · "+(p.faults.Servo||0)+" servo faults",
      p.lostWind+" wind losses · "+p.lostNav+" navigation losses",
      p.interventions+" supervisor interventions"])
  ].join("");
  get("events").textContent=(p.extended?p.turnsCompleted+" of "+p.extended+" extended turns completed. ":"No turn earned extra time. ")+
    "Verified arrivals "+p.arrivals+" vs "+f.arrivals+" with the fixed limit. "+p.open+" legs still open.";
  get("overview").innerHTML=keys.filter(k=>k!=="total").map(k=>{
    const r=g[k].progress;
    return '<tr><td>'+labels[k]+'</td><td>'+r.departures+'</td><td><span class="bar" style="--value:'+pct(r.controlFraction)+'">'+pct(r.controlFraction)+'</span></td><td>'+num(r.vmgMps,3)+'</td><td>'+num(r.driveJPerM,2)+'</td><td>'+recovery(r)+'</td><td>'+r.stops+'</td><td>'+r.knockdowns+'</td></tr>';
  }).join("");
  let html="",count=0;
  for(let i=0;i<sample.length;i+=2){
    const [a,b]=sample.slice(i,i+2);
    if(get("only").checked&&!b.extensions.length)continue;
    const dual=(fn)=>'<td><b>'+fn(b)+'</b><small>'+fn(a)+'</small></td>';
    const event=r=>r.terminal+(r.fault&&r.fault!==r.terminal?" + "+r.fault:"");
    const title=b.site+" · "+b.draw;
    const extra=b.extensions.map(t=>(t.jibe?"Jibe":"Tack")+
      (t.completed==null?" · no recorded completion":" · completed in "+num((t.completed-t.start)/1000)+" s")).join("<br>");
    html+='<tr><td>'+title+'<small>'+labels[b.wind]+' · '+num(b.hsM*100)+' cm'+(extra?"<br>"+extra:"")+'</small></td>'+
      dual(r=>num(r.ms/1000))+dual(r=>pct(r.controlFraction))+dual(r=>num(r.east))+
      dual(r=>num(r.vmgMps,3))+dual(r=>num(r.driveJPerM,2))+
      dual(r=>r.recoveryMs.length+" / "+(r.recoveryMs.length+(r.openRecoveryMs==null?0:1)))+dual(event)+'</tr>';
    count++;
  }
  get("count").textContent=count+" pairs. Progress-aware pilot above, fixed 18 s below. Scroll for more columns.";
  get("pairs").tBodies[0].innerHTML=html;
}
get("phase").onchange=draw;
get("only").onchange=draw;
get("cases").onclick=e=>{if(e.target.dataset.w){selected=e.target.dataset.w;draw();get("cases").querySelector('[aria-pressed=true]').focus({preventScroll:true})}};
get("method").textContent="The controller must have authority, track its command within "+num(cfg.headingRad*180/Math.PI)+"°, make at least "+speed+" m/s forward through the water and hold heel within "+num(cfg.heelRad*180/Math.PI)+"°. Both loss and recovery require "+cfg.holdS+" s. At "+cfg.normalS+" s and every "+cfg.windowS+" s thereafter, extra time requires at least "+num(cfg.gainRad*180/Math.PI)+"° of error reduction and continuing clearance. The turn ends by "+cfg.limitS+" s. Each recording lasts up to "+cfg.observeS+" s.";
draw();
</script></html>`);
