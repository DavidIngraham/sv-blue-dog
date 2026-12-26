// Render the recorded simulations locally. No solver calls or mission verdicts.
// node studies/steering/stability_report.mjs build/analysis/jibe
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
const root = process.argv[2],
  get = (name) => join(root, name);
const hash = (b) => createHash("sha256").update(b).digest("hex");
const files = ["paired", "screen", "rig", "faults"].map((name, i) => {
  const data = JSON.parse(readFileSync(get(name + ".json")));
  assert.equal(data.suite, name);
  assert.equal(data.rows.length, [60, 44, 12, 12][i]);
  assert.equal(
    data.driver,
    hash(readFileSync(new URL("./stability.mjs", import.meta.url))),
  );
  return data;
});
for (const d of files.slice(1))
  for (const k of ["solver", "runtime", "profile", "modes"])
    assert.deepEqual(d[k], files[0][k]);
const replay = JSON.parse(readFileSync(get("forecast.json")));
assert.equal(replay.paired, hash(readFileSync(get("paired.json"))));
assert.equal(replay.solver, files[0].solver);
assert.equal(
  replay.driver,
  hash(readFileSync(new URL("./stability_forecast.mjs", import.meta.url))),
);
assert.equal(replay.rows.length, 6);
// The two boundary suites differ only in the pilot solver. Require the
// job objects themselves to match, including initial state and seed.
const previous = JSON.parse(readFileSync(get("previous.json")));
const boundary = JSON.parse(readFileSync(get("boundary.json")));
for (const k of [
  "engine",
  "runtime",
  "profile",
  "modes",
  "cartridge",
  "platform",
])
  for (const file of [previous, boundary])
    assert.deepEqual(file[k], files[0][k]);
assert.equal(boundary.solver, files[0].solver);
assert.equal(boundary.driver, files[0].driver);
assert.equal(previous.driver, boundary.driver);
assert.notEqual(previous.solver, boundary.solver);
for (const file of [previous, boundary]) {
  assert.equal(file.suite, "boundary");
  assert.equal(file.rows.length, 15);
}
for (const [i, r] of previous.rows.entries())
  assert.equal(r.input, boundary.rows[i].input);
const labels = {
  Prior: "Previous pilot",
  Revised: "Jibe pilot",
  Control: "Compensated W1G",
  Reference: "Ideal wind",
  Staged: "Ideal + launch",
  Predict: "Ideal + control",
  Balance: "Ideal + balance",
  Head: "W1G + control",
  Diverse: "Combined",
  Backup: "W1G + backup",
  Firmware: "Firmware W1G",
  Hybrid: "Firmware combined",
};
const data = files.flatMap(({ rows, suite }) =>
  rows.map((r) => ({ ...r, suite })),
);
for (const [file, mode] of [
  [previous, "Prior"],
  [boundary, "Revised"],
]) {
  data.push(...file.rows.map((r) => ({ ...r, suite: "boundary", mode })));
}
// Check historical closed-loop outcomes against the configured conditions
// and the unchanged standard control trajectories before displaying them.
const archived = [];
for (const suite of ["screen", "paired"]) {
  const source = readFileSync(get("earlier-" + suite + ".json"));
  const prior = JSON.parse(source);
  assert.equal(prior.suite, suite);
  assert.equal(prior.solver, previous.solver);
  for (const k of ["runtime", "modes", "profile"])
    assert.deepEqual(prior[k], files[0][k]);
  const current = files.find((f) => f.suite === suite).rows;
  assert.equal(current.length, prior.rows.length);
  for (const [i, r] of prior.rows.entries()) {
    for (const k of [
      "fit",
      "wind",
      "swell",
      "local",
      "site",
      "mode",
      "draw",
      "seed",
      "setup",
    ])
      assert.deepEqual(r[k], current[i][k]);
    if (r.mode === "Control")
      for (const k of ["terminal", "east", "ms", "peak"])
        assert.equal(r[k], current[i][k]);
    if (r.mode === "Diverse") data.push({ ...r, mode: "Prior", suite });
  }
  archived.push(hash(source));
}
const groups = [
  ["screen", "Wind and waves"],
  ["paired", "Six sites"],
  ["boundary", "New wave draws"],
  ["blank", "Sealed platform"],
  ["rig", "720 mm trial"],
  ["faults", "Faults"],
];
const fmt = (n, k = 1) => (n == null ? "—" : n.toFixed(k));
const site = (r) => r.site.replace(" Bridge", "").replace(" Island", "");
function condition(r) {
  const s = r.setup;
  if (r.suite === "boundary")
    return s.wind + " m/s · " + s.hs + " m · " + s.tp + " s · draw " + r.draw;
  if (s.outage)
    return (
      r.mode +
      " · wind cut at " +
      s.outage[0] / 1000 +
      " s" +
      (s.imu ? " + IMU loss" : "")
    );
  if (s.wind == null) return site(r);
  return (
    s.wind +
    " m/s · " +
    s.hs +
    " m · " +
    s.tp +
    " s · " +
    s.windDeg +
    "° / " +
    s.direction +
    "°"
  );
}
const select = (g) =>
  data.filter((r) =>
    g === "blank" ? r.setup.blank : r.suite === g && !r.setup.blank,
  );
function grid(g) {
  const rows = select(g),
    modes = Object.keys(labels).filter((m) => rows.some((r) => r.mode === m));
  const columns =
    g === "paired"
      ? [...new Set(rows.map(site))]
      : [...new Set(rows.map(condition))];
  const cell = (r) =>
    '<button data-id="' +
    data.indexOf(r) +
    '"><b></b><span>' +
    r.terminal +
    "</span></button>";
  const heads = g === "paired" ? columns : modes.map((m) => labels[m]);
  const body = (g === "paired" ? modes : columns)
    .map((key) => {
      const find = (h) =>
        rows.find((r) =>
          g === "paired"
            ? r.mode === key && site(r) === h
            : condition(r) === key && r.mode === h,
        );
      return (
        "<tr><th>" +
        (g === "paired" ? labels[key] : key) +
        "</th>" +
        (g === "paired" ? columns : modes)
          .map((h) => "<td>" + (find(h) ? cell(find(h)) : "") + "</td>")
          .join("") +
        "</tr>"
      );
    })
    .join("");
  return (
    '<div class="wrap"><table><thead><tr><th>Case</th>' +
    heads.map((h) => "<th>" + h + "</th>").join("") +
    "</tr></thead><tbody>" +
    body +
    "</tbody></table></div>"
  );
}
const finishes = (file, fresh = false) =>
  file.rows.filter((r) => (r.draw === 53) === fresh && r.terminal === "finish")
    .length;
const counts = (suite, mode) => {
  const trials = select(suite).filter((row) => row.mode === mode);
  return (
    trials.filter((row) => row.terminal === "finish").length +
    "/" +
    trials.length
  );
};
const help = {
  boundary:
    "At Hood River the earlier combined pilot finished " +
    finishes(previous) +
    " of 10 development departures. The jibe pilot finished " +
    finishes(boundary) +
    ". On the five reserved starts (draw 53), the two pilots finished " +
    finishes(previous, true) +
    " and " +
    finishes(boundary, true) +
    ", respectively. Each pair shares its forcing and seed. Columns show the same W1G, backup, balance and launch support. Cases list wind, combined significant height, incoming period and draw.",
  paired:
    "Previous pilot finished " +
    counts("paired", "Prior") +
    " and Combined finished " +
    counts("paired", "Diverse") +
    ". One preplanned departure per site and mode, 10 m/s following wind. Launch holds the level hull on a moving carriage until a grant. Control includes launch. Balance adds a synthetic mast channel to ideal wind and predictive control. Combined uses W1G, backup wind, staged launch, balance and control.",
  screen:
    "Finishes on the original screen were " +
    counts("screen", "Control") +
    " for standard W1G, " +
    counts("screen", "Prior") +
    " for the previous pilot and " +
    counts("screen", "Diverse") +
    " for Combined. Previous pilot and Combined have the same backup sensor, launch support and balance. Combined predicts through jibes. Wind speed · combined significant wave height · incoming peak period · wind / swell travel angles from east. The first 13 pairs share Hood River and one seed. The last three also change site and gust forcing. Each row is a sensitivity case.",
  blank:
    "Sealed platform, standard Swell. Matched seeds within each pair. These draws differ from the loaded six-site comparison.",
  rig: "720 mm installation with shoulders. Explicitly unreleased stress dynamics. Different loading, hydrostatics and wave model. This is a handling comparison only.",
  faults:
    "Common wind loss interrupts all wind instruments. A proposed correction after wind expiry stays in the trace. No new command is issued.",
};
const markup = `<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Blue Dog · Stability trials</title><style>
*{box-sizing:border-box}body{background:#f4f7f7;color:#153144;margin:0;font:15px/1.45 system-ui}main{max-width:1190px;margin:auto;padding:25px}header{background:#102f42;color:white;padding:22px 26px;border-radius:14px}h1{margin:6px 0;font-size:clamp(25px,4vw,38px);letter-spacing:-.04em}small{color:#7be2c7;font-weight:bold;letter-spacing:.13em}nav{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}button,select{font:inherit;cursor:pointer;border:1px solid #cad8db;background:white;padding:9px 12px;border-radius:7px;color:inherit}button[aria-pressed=true]{color:white;background:#156756}select{margin-left:auto}p{margin:8px 0 14px}.wrap{overflow:auto}table{border-spacing:4px;min-width:100%;font-size:14px}th{text-align:left;white-space:nowrap;padding:4px 8px}td button{border:none;width:100%;padding:5px 12px}button:hover,button:focus-visible,button.selected{outline:2px solid #123548}b,span{display:block}b{font-size:17px}span{font-size:12px}article{background:white;border:1px solid #ccdada;padding:14px 18px;border-radius:10px;margin:12px 0}footer,details{color:#476171;font-size:14px;overflow-wrap:anywhere}summary{cursor:pointer}details{margin-top:16px}code{font-size:12px}@media(max-width:640px){main{padding:12px}select{margin-left:0}th{white-space:normal;min-width:110px}tbody th{position:sticky;left:0;background:#f4f7f7}td button{min-width:98px}}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin:12px 0 0}
.flow div{border-top:3px solid #408274;padding:7px 10px;background:#eaf4f1;font-size:14px}
.flow b{font-size:14px;color:#18554a;margin-bottom:3px}
.flow div:last-child{border-color:#c28637;background:#fff5e6}
.flow div:last-child b{color:#825516}
#inspect{scroll-margin:15px}article b{margin-bottom:5px}
</style><main>
<header><small>SV BLUE DOG &nbsp; / &nbsp; SC-01 · SIMULATION ONLY</small><h1>How far did each departure get?</h1>80 m eastbound objective · terminal event or 60 seconds · 128 repeated departures + 15 matched pairs + historical comparisons</header>
<nav>${groups.map(([key, name]) => '<button data-tab="' + key + '">' + name + "</button>").join("")}<select id="metric" aria-label="Comparison metric"><option>East displacement</option><option>Time to stop</option><option>Peak heel</option><option>Drive permission</option><option>Net energy</option></select></nav>
${groups.map(([key]) => '<section hidden id="' + key + '"><p>' + help[key] + "</p>" + grid(key) + "</section>").join("")}
<article id="inspect" aria-live="polite"></article>
<div id="path"></div>
<article id="forecast">
<b>How well did Combined anticipate heel and steering?</b>
<p>At the start of the final 0.6 s, ${replay.rows.filter((r) => r.mode === "Jibe").length} of six boats were turning across the wind in Jibe mode. Prediction is active in both Sail and Jibe. The shaded regions mark forecasts during jibes.</p>
<p>Compare peak heel over six samples or the submerged rudder fraction three samples ahead. The pilot can change course or trim during each 0.6 s interval. A gap means no prediction was applied or the run ended before the full interval elapsed.</p>
<label>Departure <select id="location">${replay.rows.map((r, i) => '<option value="' + i + '">' + r.site + "</option>").join("")}</select></label>
<label>Forecast <select id="field"><option>Peak heel</option><option>Rudder submerged</option></select></label>
<p id="accuracy"></p>
<div id="summary" class="wrap"></div>
<div class="wrap"><svg viewBox="0 0 960 230" style="min-width:640px;width:100%" role="img" aria-label="Predicted peak heel and subsequent observed peak in degrees over time"></svg></div>
<span style="color:#0c7062;display:inline">Solid green &middot; predicted</span> &nbsp; <span style="color:#b0440a;display:inline">Dashed orange &middot; observed</span> &nbsp; &middot; Time of forecast in seconds
</article>
<footer>Select a cell for details. Displacement includes launch motion and drift. Darker shading means a larger value. Stale means a required observation expired. Domain marks a model limit. Limit means recording ended. Durations differ, so displacement and peak heel are not paired over equal exposure. Crossing the finish line on a single run cannot establish an operating limit.</footer>
<details><summary>Configuration and source fingerprints</summary>${files.map((f) => "<p>" + f.suite + " · " + f.rows.length + " runs<br>Cartridge <code>" + f.cartridge + "</code><br>Platform <code>" + f.platform + "</code><br>Driver <code>" + f.driver + "</code></p>").join("")}Earlier screen and paired files <code>${archived.join("<br>")}</code><br>Earlier solver <code>${previous.solver}</code><br>Earlier boundary driver <code>${previous.driver}</code><br>Jibe solver <code>${files[0].solver}</code><br>Forecast driver <code>${replay.driver}</code><br>Replay cartridge <code>${replay.cartridge}</code><br>OpenSysML <code>${files[0].runtime}</code></details>
</main><script>
const modes=${JSON.stringify(files[0].modes)}, labels=${JSON.stringify(labels)};
const rows=${JSON.stringify(data).replaceAll("<", "\\u003c")};
const metric=document.querySelector("#metric"),all=q=>document.querySelectorAll(q);
const fc=${JSON.stringify(replay.rows).replaceAll("<", "\\u003c")};
const chooser=document.querySelector("#location");
function summary(wet){
 const allPairs=fc.flatMap(r=>r.pairs);
 const groups=[["All windows",allPairs],["Sail",allPairs.filter(p=>p.mode==="Sail")],["Jibe",allPairs.filter(p=>p.mode==="Jibe")],["Heel at least 30 degrees",allPairs.filter(p=>p.actual>=30)],["Blade below 95% wet",allPairs.filter(p=>p.wet<0.95)]];
 const title=wet?"Wet area error in percentage points":"Peak heel error in degrees";
 document.querySelector("#summary").innerHTML="<table><thead><tr><th>"+title+"</th><th>Count</th><th>"+(wet?"Flat water":"Held target")+"</th><th>Revised</th></tr></thead><tbody>"+groups.map(([label,ps])=>{
 const mean=k=>ps.length?((wet?100:1)*ps.reduce((a,p)=>a+Math.abs(p[k]-(wet?p.wet:p.actual)),0)/ps.length).toFixed(2):"n/a";
 return "<tr><td>"+label+"</td><td>"+ps.length+"</td><td>"+mean(wet?"flat":"held")+"</td><td>"+mean(wet?"blade":"predicted")+"</td></tr>";
 }).join("")+"</tbody></table><p>Mean absolute errors across all six sites. The chart below shows the selected departure.</p>";
}
function plot(){
 const r=fc[chooser.selectedIndex],wet=document.querySelector("#field").selectedIndex===1;
 summary(wet);
 const ps=r.pairs.map(p=>wet?{...p,predicted:100*p.blade,actual:100*p.wet}:p);
 const limit=rows.find(x=>x.site===r.site && x.mode==="Diverse" && x.suite==="paired").ms;
 const max=wet?100:20*Math.ceil(Math.max(80,...ps.flatMap(p=>[p.predicted,p.actual]))/20);
 const x=t=>54+882*t/limit, y=a=>194-178*a/max;
 let svg="";
 for(const p of ps.filter(p=>p.mode==="Jibe"))svg+='<rect fill="#e3edf8" x="'+x(p.t)+'" y="16" width="'+(x(100)-54+0.4)+'" height="178"/>';
 const unit=wet?"%":"&deg;";
 for(let a=0;a<=max;a+=20)svg+='<path stroke="#dce5e5" d="M54 '+y(a)+'H936"/><text x="44" y="'+(y(a)+4)+'" text-anchor="end">'+a+unit+'</text>';
 for(let i=0;i<=5;i++)svg+='<text text-anchor="middle" x="'+x(limit*i/5)+'" y="220">'+(limit*i/5000).toFixed(1)+'</text>';
 for(const k of ["actual","predicted"]){
 const color=k==="actual"?"#b0440a":"#0c7062";
 const d=ps.map((p,i)=>(i&&p.t-ps[i-1].t===100?"L":"M")+x(p.t)+" "+y(p[k])).join(" ");
 svg+='<path fill="none" stroke-width="2.6" stroke="'+color+'" stroke-dasharray="'+(k==="actual"?"6 4":"none")+'" d="'+d+'"/>';
 for(const p of ps)svg+='<circle cx="'+x(p.t)+'" cy="'+y(p[k])+'" r="1.8" fill="'+color+'"><title>'+(p.t/1000).toFixed(1)+' s '+k+' '+p[k].toFixed(1)+unit+'</title></circle>';
 }
 const chart=document.querySelector("#forecast svg");
 chart.innerHTML=svg;
 chart.setAttribute("aria-label",wet?"Submerged rudder percentage at 300 ms":"Predicted and observed peak heel in degrees");
 if(wet){
    const mae=k=>100*r.pairs.reduce((a,p)=>a+Math.abs(p[k]-p.wet),0)/ps.length;
    document.querySelector("#accuracy").textContent="Mean absolute error after 0.3 s was "+mae("blade").toFixed(1)+" percentage points. The previous flat-water estimate on these same trajectories missed by "+mae("flat").toFixed(1)+" points. The measured quantity is area in water, before ventilation.";
    return;
 }
 document.querySelector("#accuracy").textContent=r.windows+" overlapping forecasts, mean absolute error "+r.mae.toFixed(1)+" degrees. Final interval "+(r.predicted==null?"began without an applied forecast ("+r.mode+")":"started with a prediction of "+r.predicted.toFixed(1)+" degrees")+" and reached "+r.observed.toFixed(1)+" degrees.";
}
document.querySelector("#field").onchange=plot;chooser.onchange=plot;plot();
function describe(b){
 for(const cell of all("[data-id]"))cell.classList.toggle("selected",cell===b);
 const r=rows[b.dataset.id];
 document.querySelector("#forecast").hidden=r.suite!=="paired";
 if(r.suite==="paired"){
   chooser.selectedIndex=fc.findIndex(x=>x.site===r.site);plot();
 }
 const [source,launch,predict,balance]=modes[r.suite==="boundary"||r.mode==="Prior"?"Diverse":r.mode]||["Head"];
 const wind=source==="Reference"?"Ideal rig wind":(r.mode==="Firmware"||r.mode==="Hybrid"?"Firmware W1G":"Compensated W1G")+(source==="Diverse"?" with a two-axis backup":"");
 const flow=[
  ["1 / Observe",wind+", inertial data, GPS and shaft position."+(balance?" Simulated mast balance.":"")],
  ["2 / Estimate","Correct for rig motion. Track wind age and heel. The independent roll estimate stays diagnostic."],
  ["3 / Plan","Follow the eastbound route. Use measured heel and gusts to trim the wing."],
  ["4 / Coordinate",predict?"Compare 36 wing and rudder pairs over "+${files[0].profile.horizonMs}+" ms "+(r.mode==="Prior"?"in Sail only.":"in Sail and Jibe with clear traffic."):"Use the standard wing and heading commands."],
  ["5 / Permit motion",(launch?"Hold level until a grant. ":"")+"The supervisor can inhibit both drives. A forecast cannot refresh wind."]];
 document.querySelector("#inspect").innerHTML="<b>"+labels[r.mode]+" &middot; "+r.site+" · "+r.fit+" · seed "+r.seed+" · "+r.terminal+"</b>"+(r.ms==null?"No trial admitted.":"First grant "+(r.granted==null?"absent":r.granted/1000+" s")+" · East "+r.east.toFixed(1)+" m · Peak heel "+r.peak.toFixed(1)+"° · End "+r.ms/1000+" s · Net draw "+r.netWh.toFixed(3)+" Wh<br>"+r.enabled+" enabled samples · "+r.helmLimit+" with rudder ≥ 0.5 rad in magnitude · "+r.active+" predictive samples · "+(r.jibe==null?"Earlier run without Jibe prediction":r.predictiveJibe+" of "+r.jibe+" enabled Jibe samples with prediction")+" · "+r.alternate+" alternate wind captures · "+r.shadow+" unapplied proposals");
 document.querySelector("#path").innerHTML='<div class="flow">'+flow.map(([title,body])=>'<div><b>'+title+'</b>'+body+'</div>').join("")+'</div><p>Drive motion changes the hull and rig response observed at the next sample.</p>';
}
function paint(){
 for(const b of all("[data-id]")){
 const r=rows[b.dataset.id],k=metric.selectedIndex;
 if(r.ms==null){b.querySelector("b").textContent="—";continue}
 const n=[r.east,r.ms/1000,r.peak,100*r.enabled/r.samples,r.netWh][k];
 b.querySelector("b").textContent=n.toFixed(k===4?3:1)+[" m"," s","°","%"," Wh"][k];
 b.style.background="hsl("+(k===2||k===4?36:171)+" 55% "+(96-31*Math.min(1,Math.max(0,n/[80,60,65,100,0.25][k])))+"%)";
 }}
for(const b of all("[data-id]"))b.onclick=()=>describe(b);
for(const tab of all("[data-tab]"))tab.onclick=()=>{
 for(const t of all("[data-tab]"))t.setAttribute("aria-pressed",t===tab);
 for(const s of all("section"))s.hidden=s.id!==tab.dataset.tab;
 describe(document.querySelector("section:not([hidden]) [data-id]"));
};
metric.onchange=paint;paint();document.querySelector("[data-tab]").click();
</script></html>`;
writeFileSync(get("stability.html"), markup);
for (const [group] of groups) {
  const rows = select(group);
  for (const mode of Object.keys(labels)) {
    const set = rows.filter((r) => r.mode === mode);
    if (set.length)
      console.log(
        group,
        mode,
        set.length,
        fmt(set.reduce((a, r) => a + (r.east ?? 0), 0)),
        set.map((r) => r.terminal).join("/"),
      );
  }
}
