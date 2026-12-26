// Self-contained paired comparison, generated from the scored run without live data.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {join} from 'node:path';

const moments = process.argv.includes("--moments");
const flow = moments || process.argv.includes("--flow");
const slug=moments?"moments":flow?"assist-flow":"assist";
const {grid,groups,records,checks,common,byDraw}=JSON.parse(gunzipSync(readFileSync(new URL(slug.replace("-","_")+".json.gz",import.meta.url))));
const out=process.argv.slice(2).find(x=>!x.startsWith("--"))??("build/analysis/n1-resume/publication/"+slug);
mkdirSync(out,{recursive:true});
const rows=records.map(({wind,site,draw,mode,ms,east,vmgMps,driveJPerM,controlFraction,recoveryMs,
  openRecoveryMs,terminal,fault,hsM,extensions,requests,early,observed,aligned,source,firstAssist,firstAnticipated,anticipated,immersionLimited})=>
  ({wind,site,draw,mode,ms,east,vmgMps,driveJPerM,controlFraction,recoveryMs,
    openRecoveryMs,terminal,fault,hsM,extensions,requests,early,observed,aligned,source,firstAssist,firstAnticipated,anticipated,immersionLimited}));
const data=JSON.stringify({groups,rows,cfg:grid.progress,speed:grid.minimumMps,flow,checks,common,byDraw}).replaceAll('<','\\u003c');
writeFileSync(join(out,"index.html"),`<!doctype html><html lang="en"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blue Dog | ${moments?"Yaw moment forecasts":flow?"Rudder flow forecast":"Sail-assisted turns in Gorge swell"}</title>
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
#moments{display:grid;gap:10px;margin:18px 0}
.line{display:grid;grid-template-columns:minmax(190px,1fr) 3fr 75px;align-items:center;gap:12px}
.line span{background:#e2edee;height:14px;border-radius:4px}
.line i{display:block;background:#15756c;height:100%;border-radius:4px}
.line b{text-align:right}.line:last-child i{background:#345c88}
#accuracy,#events{line-height:1.6}#events{padding:5px 0}
@media(max-width:650px){.line{grid-template-columns:1fr 68px;gap:5px}.line span{grid-row:2;grid-column:1/3}}
#envelope{margin-top:15px}.condition{display:grid;grid-template-columns:10rem minmax(80px,1fr) 9rem;align-items:center;gap:1rem;margin:11px 0}
.traces{background:repeating-linear-gradient(to right,#dde7e9 0 1px,transparent 1px 25%);border-right:1px solid #dde7e9;padding:2px 0}
.traces div{height:10px;background:#668399;margin:3px 0}.traces div+div{background:#097267}.condition b{font-size:15px}.condition small{display:block;color:#486175}
@media(max-width:590px){.condition{grid-template-columns:1fr auto;gap:3px}.traces{grid-row:2;grid-column:1/3}.condition small{font-size:12px}}
</style>
<main>
<header><div class="eyebrow">BLUE DOG &nbsp; / &nbsp; Virtual sea trials</div>
<h1>${moments?"Can the pilot predict a turn?":flow?"Anticipating a loss of rudder flow":"Sail-assisted turns in Gorge swell"}</h1>
<p>${moments?"The pilot estimates the wing’s shaft torque and the water flow at a moving rudder. Compare it with the progress-aware pilot below, then separate forecast errors from drive motion on the two fresh wave draws. ":flow?"This check adds measured slowdown, velocity rotation and a lower estimate of blade immersion. ":""}Both pilots use the same direct course, power limits and progress-aware turn clock. Compare the wing assist with the previous pilot over 80 m.</p></header>
<section>
<div class="controls"><h2>Wind and wave height</h2>
<select id="phase" aria-label="Wave draws"><option value="all">All draws</option><option value="prior">Previous draws</option><option value="new">Two new draws</option></select></div>
<div id="cases"></div>
<div id="details" aria-live="polite"><p id="sample" class="meta"></p><div id="cards"></div><p id="events"></p></div>
</section>
${moments?`<section class="panel">
<h2>How quickly does control fall away?</h2>
<p class="meta">Time in control from 0 to 100%. Blue shows the progress-aware pilot, green the new pilot. Each draw covers all six sites. The count shows how often control time improved on a complete draw.</p>
<div id="envelope"></div>
</section><section class="panel">
<div class="controls"><h2>Where does the forecast go wrong?</h2>
<select id="reversal" aria-label="Shaft reversal"><option value="all">All commands</option><option value="reverse">Reversals only</option><option value="other">No reversal</option></select></div>
<p class="meta">Independent of the filters above. Both forecasts see the same funded command on the 60 fresh departures. The simulation holds the targets on a copy while the live pilot keeps steering. A reversal is inferred separately for each shaft from encoder motion.</p>
<div class="scroll"><table><thead><tr><th>Axis · horizon</th><th>Checks</th><th>Previous error</th><th>New error</th><th>Load error</th><th>Shaft error</th><th>Delay effect</th><th>Later updates</th></tr></thead><tbody id="components"></tbody></table></div>
<p class="meta">Mean absolute yaw moment differences in N·m. The first two errors compare predictions with the held branch. Load error evaluates the new prediction at its forecast shaft angle. Shaft error measures the effect of substituting the achieved angle at the same boat state. These errors can cancel. Delay compares the target angle with the achieved angle. Later updates compare live and held loads, including the resulting change in motion.</p>
<p id="signs" style="margin-top:10px"></p>
<details><summary>Compare all four pilots on 120 common departures</summary>
<div class="scroll"><table><thead><tr><th>Pilot</th><th>Control</th><th>East m/s</th><th>Drive J/m</th><th>Recovered</th><th>Turn stops</th><th>Servo faults</th><th>Knockdowns</th><th>Arrivals</th></tr></thead><tbody id="three"></tbody></table></div>
<p class="meta">These are the four previous draws at five boundary conditions and six sites. The progress-aware pilot is the reference throughout the full grid. Shortfalls only keeps its routine steering until the new forecast detects insufficient rudder moment.</p></details></section>`:""}
<section class="panel"><h2>Did the wing help turn the boat?</h2>
<p class="meta">The bars use control updates, including repeated requests during a single turn. Direction refers to the sign of the requested yaw moment.</p>
<div id="moments"></div><p id="accuracy"></p>
<div id="story" hidden style="margin-top:14px;border-top:1px solid #cbdbdc;padding-top:12px">
<label><b>Inspect an early request</b> <select id="example" aria-label="Departure to inspect"></select></label>
<p id="timeline" style="margin-top:8px"></p><p id="forecast" class="meta"></p></div></section>
<section class="panel"><h2>Across conditions</h2><p class="meta">Sail-assisted pilot. Wave percentages scale both components at each site. Control and recovery have different denominators.</p>
<div class="scroll"><table><thead><tr><th>Wind / waves</th><th>Legs</th><th>Control</th><th>East m/s</th><th>Drive J/m</th><th>Recovered</th><th>Stops</th><th>Knockdowns</th></tr></thead><tbody id="overview"></tbody></table></div>
</section>
<section class="panel">
<div class="controls"><h2>Matched departures</h2><select id="only" aria-label="Filter matched departures"><option value="all">All pairs</option><option value="gained">New arrivals</option><option value="lost">Lost arrivals</option><option value="kd">New knockdowns</option><option value="early">Requests before speed loss</option></select></div>
<p class="meta" id="count"></p>
<div class="scroll"><table id="pairs"><thead><tr><th>Site · draw</th><th>Seconds</th><th>Control</th><th>East m</th><th>East m/s</th><th>Drive J/m</th><th>Recoveries</th><th>Event</th><th>First request</th></tr></thead><tbody></tbody></table></div>
</section>
<section><details open><summary>Reading the trial</summary>
<p id="method"></p>
<p>${flow?"This variant requires reduced predicted flow. It ignores a delayed reversal alone.":"Requests occur when predicted rudder moment falls short with low through-water speed, partial immersion or a delayed reversal."} An early request occurs while actual forward water speed is at least 0.65 m/s. The forecast and plant loads can differ because the controller revises its commands every 100 ms. The direction check omits predictions beyond the end of the record. A helpful moment can still be too small or too large.</p>
<p>Recovery starts after initial acquisition. A sustained loss counts even if the boat never regains control. The median uses completed recoveries only. Stopping early shortens exposure. An open leg at the recording limit has an unknown outcome.</p>
<p>The pooled results combine all conditions. ${flow&&!moments?"All five settings use the same four draws.":"The five boundary settings have more draws than the other settings."} The mixture represents this experiment only.</p>
<p>A knockdown can coincide with a supervisor fault. Stops count the departure once. Eastward speed includes current and time at launch. Energy covers the two drives and uses signed net progress. A dash means the denominator was unavailable or nonpositive.</p>
</details></section>
<footer>SC-01 · 1.20 m length limit · 0.53 m beam · 0.28 m² fixed wing · Experimental simulation only. No launch or operating approval.</footer>
</main><script>
const {groups,rows,cfg,speed,flow,checks,common,byDraw}=${data};
const labels={total:"All conditions",light:"4 m/s · 6 cm",mid:"7 m/s · 14 cm",lower:"8 m/s · 100%",gentler:"10 m/s · 62.5%",smaller:"10 m/s · 75%",between:"10 m/s · 81.25%",near:"10 m/s · 87.5%",swell:"10 m/s · 100%",larger:"10 m/s · 125%",strong:"12 m/s · 100%",storm:"12 m/s · 125%"};
const get=id=>document.getElementById(id);
const num=(v,n=1)=>v==null?"—":v.toFixed(n);
const pct=v=>v==null?"—":num(100*v)+"%";
const recovery=r=>r.recovered+" / "+(r.recovered+r.unresolved);
const card=(label,main,baseline,lines)=>'<article><h3>'+label+'</h3><span class="big">'+main+'</span><p class="meta">Previous &nbsp; '+baseline+'</p>'+lines.map(v=>'<small>'+v+'</small>').join("")+'</article>';
let selected="total";
function draw(){
  const phase=get("phase").value,g=groups[phase];
  if(!g[selected]) selected="total";
  const keys=Object.keys(labels).filter(k=>g[k]);
  get("cases").innerHTML=keys.map(k=>'<button data-w="'+k+'" aria-pressed="'+(selected===k)+'">'+labels[k]+'</button>').join("");
  const group=g[selected],{assist:p,progress:f}=group;
  const sample=rows.filter(r=>(selected==="total"||r.wind===selected)&&(phase==="all"||((phase==="new")===(r.draw>=(checks?1961:flow?1517:1295)))));
  if(byDraw){
    get("envelope").innerHTML=keys.filter(k=>k!=="total" && (selected==="total"||k===selected)).map(k=>{
      const draws=byDraw[k].filter(x=>phase==="all"||(phase==="new")===(x.draw>=1961));
      const a=g[k].progress.controlFraction, b=g[k].assist.controlFraction;
      return '<div class="condition"><b>'+labels[k]+'</b><div class="traces"><div style="width:'+pct(a)+'"></div><div style="width:'+pct(b)+'"></div></div><div><b>'+pct(a)+' → '+pct(b)+'</b><small>'+draws.filter(d=>d.change>0).length+' of '+draws.length+' draws better</small></div></div>';
    }).join("");
  }
  const heights=sample.map(r=>r.hsM*100);
  get("sample").textContent=p.departures+" matched departures per pilot · "+num(Math.min(...heights))+"–"+num(Math.max(...heights))+" cm significant height · "+num(p.exposureS/60)+" min observed with assistance enabled";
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
  get("events").textContent="Verified arrivals "+p.arrivals+" vs "+f.arrivals+". Assistance gained "+group.gained+" and lost "+group.lost+
    " on the same departures. Knockdowns avoided "+group.avoidedKnockdowns+" · new knockdowns "+group.newKnockdowns+".";
  const bar=(name,fraction)=>'<div class="line">'+name+'<span><i style="width:'+(fraction==null?'0%':pct(fraction))+'"></i></span><b>'+pct(fraction)+'</b></div>';
  get("moments").innerHTML=bar("Before speed loss",group.requests?group.beforeLoss/group.requests:null)
    +bar("Forecast in requested direction",group.forecastAligned)
    +bar("Simulated load in requested direction",group.plantAligned);
  const m=group.byMode;
  get("accuracy").textContent=group.requests+" requests across "+group.triggeredLegs+" legs. "+
    m.Tack+" in tacks, "+m.Jibe+" in jibes and "+m.Sail+" while tracking. "+
    (group.observed?group.observed+" predictions reached their forecast time. Mean absolute difference in immersed blade fraction "+
      num(group.wetMAE*100)+" percentage points.":"No forecast reached its comparison time.");
  const examples=[];
  if(flow){
    for(let i=0;i<sample.length;i+=2)if(sample[i+1].firstAnticipated)examples.push([sample[i],sample[i+1]]);
  }
  get("story").hidden=!examples.length;
  if(examples.length){
    const pick=get("example");
    pick.innerHTML=examples.map(([a,b],i)=>'<option value="'+i+'">'+b.site+' / '+b.draw+' / '+labels[b.wind]+'</option>').join("");
    const show=()=>{
      const [a,b]=examples[Number(pick.value)],f=b.firstAnticipated;
      get("timeline").textContent="At "+num(f.ms/1000)+" s the boat was making "+num(f.forward,2)+
        " m/s through water. Looking "+num(f.time_s)+" s ahead, the pilot predicted "+num(f.surge_mps,2)+
        " m/s with "+pct(f.wet)+" of the blade immersed.";
      get("forecast").textContent="Requested wing contribution "+num(f.gap_nm,2)+" N m. Selected forecast "+
        num(f.sail_nm,2)+" N m. Positive means a turn to port. Assisted outcome "+b.terminal+" at "+num(b.ms/1000)+
        " s. Previous outcome "+a.terminal+" at "+num(a.ms/1000)+" s. These outcomes reflect the whole leg.";
    };
    const highlight=examples.findIndex(([a,b])=>b.site==="Hood River Bridge"&&b.draw===1406&&b.wind==="swell");
    pick.value=String(Math.max(highlight,0));
    pick.onchange=show;
    show();
  }
  get("overview").innerHTML=keys.filter(k=>k!=="total").map(k=>{
    const r=g[k].assist;
    return '<tr><td>'+labels[k]+'</td><td>'+r.departures+'</td><td><span class="bar" style="--value:'+pct(r.controlFraction)+'">'+pct(r.controlFraction)+'</span></td><td>'+num(r.vmgMps,3)+'</td><td>'+num(r.driveJPerM,2)+'</td><td>'+recovery(r)+'</td><td>'+r.stops+'</td><td>'+r.knockdowns+'</td></tr>';
  }).join("");
  let html="",count=0;
  for(let i=0;i<sample.length;i+=2){
    const [a,b]=sample.slice(i,i+2);
    const outcome=get("only").value;
    if(outcome==="gained" && (a.terminal==="finish" || b.terminal!=="finish"))continue;
    if(outcome==="lost" && (a.terminal!=="finish" || b.terminal==="finish"))continue;
    if(outcome==="kd" && (a.terminal==="knockdown" || b.terminal!=="knockdown"))continue;
    if(outcome==="early" && !b.early)continue;
    const dual=(fn)=>'<td><b>'+fn(b)+'</b><small>'+fn(a)+'</small></td>';
    const event=r=>r.terminal+(r.fault&&r.fault!==r.terminal?" + "+r.fault:"");
    const title=b.site+" · "+b.draw;
    const first=b.firstAssist;
    const signal=first?first.mode+" at "+num(first.ms/1000)+" s / "+num(first.forward,2)+" m/s":"No request";
    const extra=b.extensions.map(t=>(t.jibe?"Jibe":"Tack")+
      (t.completed==null?" · no recorded completion":" · completed in "+num((t.completed-t.start)/1000)+" s")).join("<br>");
    html+='<tr><td>'+title+'<small>'+labels[b.wind]+' · '+num(b.hsM*100)+' cm'+(extra?"<br>"+extra:"")+'</small></td>'+
      dual(r=>num(r.ms/1000))+dual(r=>pct(r.controlFraction))+dual(r=>num(r.east))+
      dual(r=>num(r.vmgMps,3))+dual(r=>num(r.driveJPerM,2))+
      dual(r=>r.recoveryMs.length+" / "+(r.recoveryMs.length+(r.openRecoveryMs==null?0:1)))+dual(event)+'<td>'+signal+'<small>'+b.early+' early / '+b.requests+' updates</small></td></tr>';
    count++;
  }
  get("count").textContent=count+" pairs. Assisted pilot above, previous pilot below. Scroll for more columns.";
  get("pairs").tBodies[0].innerHTML=html;
}
if(checks){
  const render=()=>{
    const kind=get("reversal").value;
    const lines=[], signs=[];
    for(const ms of [100,600])for(const axis of ["sail","rudder"]){
      const values=checks.final[ms+"/"+axis+"/"+kind];
      if(!values)continue;
      lines.push("<tr><td>"+(axis==="sail"?"Wing":"Rudder")+" · "+ms+" ms</td><td>"+values.count+"</td>"+
        ["oldTotal","newTotal","newForce","newShaft","lag","replan"].map(k=>"<td>"+(k==="newTotal"?"<b>"+num(values[k],3)+"</b>":num(values[k],3))+"</td>").join("")+"</tr>");
      if(ms===600)signs.push((axis==="sail"?"wing ":"rudder ")+pct(values.oldSign)+" → "+pct(values.newSign));
    }
    get("components").innerHTML=lines.join("");
    get("signs").textContent="Correct moment direction at 600 ms with held commands, "+signs.join(" and ")+". Repeated measurements in one turn are correlated.";
  };
  get("reversal").onchange=render;
  render();
  get("three").innerHTML=[["progress","Progress-aware"],["flow","Early warning"],["moments","Revised moments"],["turnOnly","Shortfalls only"]].map(([key,label])=>{
    const p=common[key];
    return "<tr><td>"+label+"</td>"+[pct(p.controlFraction),num(p.vmgMps,3),num(p.driveJPerM,3),recovery(p),p.faults.Turn||0,p.faults.Servo||0,p.knockdowns,p.arrivals].map(v=>"<td>"+v+"</td>").join("")+"</tr>";
  }).join("");
}
get("phase").onchange=draw;
get("only").onchange=draw;
get("cases").onclick=e=>{if(e.target.dataset.w){selected=e.target.dataset.w;draw();get("cases").querySelector('[aria-pressed=true]').focus({preventScroll:true})}};
get("method").textContent="The controller must have authority, track its command within "+num(cfg.headingRad*180/Math.PI)+"°, make at least "+speed+" m/s forward through the water and hold heel within "+num(cfg.heelRad*180/Math.PI)+"°. Both loss and recovery require "+cfg.holdS+" s. At "+cfg.normalS+" s and every "+cfg.windowS+" s thereafter, extra time requires at least "+num(cfg.gainRad*180/Math.PI)+"° of error reduction and continuing clearance. The turn ends by "+cfg.limitS+" s. Each recording lasts up to "+cfg.observeS+" s.";
draw();
</script></html>`);
