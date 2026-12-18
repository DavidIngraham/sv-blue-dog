"""Build an offline comparison and nine-point worksheet from verified runs."""

import json
import numpy as np
from .air_field import CAD, OUT, digest

HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>W1F • One or four 6030s?</title>
<style>
*{box-sizing:border-box}body{background:#f5f4ed;color:#163b41;max-width:950px;margin:auto;padding:20px;font:16px/1.45 system-ui}h1,h2{line-height:1.1;letter-spacing:-.035em}h1{font-size:clamp(28px,5vw,46px);margin:.35em 0}h2{margin:0 0 14px}p{max-width:80ch}small{display:block;color:#436167}b,a{color:#007260}section{background:white;border-radius:14px;border:1px solid #c9d9d4;padding:20px;margin:16px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}.card{padding:14px;border-radius:10px;background:#e9f5f2;border-top:4px solid #007260}.four{background:#fff1e6;border-color:#b84c1d}.big{display:block;font-size:32px;font-weight:700}.row{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}input,select{font:inherit;accent-color:#007260;max-width:100%;border:1px solid #adbebb;border-radius:5px;padding:7px;color:inherit}input[type=range]{width:100%;margin:10px 0}svg{width:100%;display:block}.map{width:100%;max-width:335px;display:block;margin:auto}.key{height:10px;background:linear-gradient(90deg,#08669c,#f7f6eb,#b54316)}#grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}#grid input{min-width:0;width:100%}output{font-weight:650}footer{margin:20px 0}@media(max-width:610px){.pair{grid-template-columns:1fr;gap:10px}body{padding:10px}section{padding:14px}.big{font-size:25px}}
</style>
<small>BLUE DOG &nbsp; / &nbsp; W1F &nbsp; / &nbsp; DESKTOP TUNNEL</small>
<h1>One or four 6030s?</h1>
<p>A single fan is the simpler first test. Four parallel fans buy speed. Both draw through the same 200 mm square test section.</p>
<section>
<h2>Single fan · low-speed insert</h2>
<p>100 mm spacer, four 40 mm square holes and two equal openings. Adjust the covers only with power isolated and the prop stopped.</p>
<div class="pair"><div>
<label>Loaded RPM<br><select id="shaft"><option>4000</option><option selected>6000</option><option>8000</option></select></label>
<p><label>Open length per side<br><select id="slot"><option value="60">60 mm</option><option value="90">90 mm</option><option value="120">120 mm</option></select></label></p>
<label>Crossflow at head<br><select id="drift"><option value="0.002">2 mm/s</option><option value="0.005" selected>5 mm/s</option><option value="0.01">10 mm/s</option><option value="0.02">20 mm/s</option></select></label>
<p><label>Lane condition<br><select id="defect"><option value="centred">Straight and sealed</option><option value="leak">1% seam leak</option><option value="bow">3 mm wall bow</option></select></label></p></div>
<div class="card" id="low" aria-live="polite"></div></div>
<small>Assumes 90/110% extraction by the two columns of holes and ±0.25 inlet loss variation. The screen requires ±2% axial spread and at most 1° off-axis across nine points. Crossflow is an assumed residual inside the lane. Verify with an independent probe below the Calypso Mini’s 1 m/s threshold.</small>
</section>
<section>
<div class="row"><h2>Normal flow · insert removed</h2><select id="mode" aria-label="Comparison basis"><option value="rpm">Equal RPM per prop</option><option value="power">Equal total shaft power</option></select></div>
<label id="setting" for="rate"></label><input type="range" id="rate" min="0" max="7" step="1" value="3">
<div class="pair"><div id="one" class="card"></div><div id="four" class="card four"></div></div>
<svg viewBox="0 0 640 265" id="graph" aria-label="Central predicted speeds at equal RPM or power" role="img"></svg>
<small>Line segments join calculated points. Ranges span propeller and loss assumptions. They are not statistical confidence intervals. RPM is loaded mechanical speed, independent of any assumed throttle mapping. No operating point here establishes a safe motor speed.</small>
</section>
<section><h2>Normal flow at the probe plane</h2>
<div class="pair"><div>
<canvas class="map" width="455" height="455" id="plane"></canvas>
<div class="key"></div><div class="row"><small id="lo"></small><small>Local speed vs grid mean</small><small id="hi"></small></div>
</div><div><label>Outlet and fixture<br><select id="shape"><option value="1-centred">One · sealed</option><option value="4-centred">Four · sealed</option><option value="1-uneven">One · uneven suction</option><option value="4-uneven">Four · uneven suction</option><option value="1-leak">One · side leak</option><option value="1-bow">One · bowed wall</option></select></label>
<p><label>Inlet loss variation<br><select id="k"><option value="0">Ideal inlet</option><option value="0.25" selected>Modest · ±0.25 K</option><option value="0.75">Larger · ±0.75 K</option></select></label></p>
<div id="uniform"></div>
<p><small>Central 180 × 180 mm. Nine dots are 40 mm apart. The circle shows a 43 mm scale. Color limits change with the case. The inlet term is a separate pressure gradient across the central 80 mm, held constant beyond its edges. Off-axis angles reflect geometry only.</small></p></div></div>
<p>These are steady, empty-lane potential-flow calculations. They omit turbulence, boundary layers, fan swirl, sensor blockage, vibration and separated flow. Do not interpret the tiny ideal values as expected instrument accuracy.</p></section>
<section><h2>Check the actual stand</h2>
<div class="pair"><div><p>Enter nine mean speeds in m/s, looking downstream. Use equal averaging times and a fixed sensor orientation. Recheck centre speed after the traverse. Values stay in this tab.</p>
<div id="grid"></div></div><div><p id="check">Enter all nine readings to compare the map with the ±2% workshop goal.</p>
<small>A 1 Hz Calypso traverse can reveal persistent gradients. It cannot resolve blade-passing effects or certify turbulence. The 43 mm instrument also averages and disturbs the local flow.</small></div></div></section>
<footer><small>Gemfan static anchor from <a href="https://www.tytorobotics.com/blogs/articles/how-to-increase-drone-flight-time-and-lift-capacity">Tyto Robotics</a>. Advance curves from <a href="https://www.apcprop.com/performance-data-new/">APC</a>. See the accompanying Airflow.md for method and limitations.</small></footer>
<script>
const study=STUDY_DATA, fields=FIELD_DATA, maps=MAP_DATA, $=id=>document.getElementById(id)
const bypass=BYPASS_DATA
function lowFlow(){
 const row=bypass.flows.find(r=>r.plate && r.rpm===+$('shaft').value && r.mm===+$('slot').value)
 const field=bypass.quality.find(r=>r.distance_mm===300 && r.skew===0.1 && r.defect===$('defect').value)
 const floor=field.floors_mps[$('drift').value], fmt=x=>x.toFixed(2)
 $('low').innerHTML='<small>Estimated lane mean</small><h2>'+fmt(row.mps)+' m/s</h2>Scenario span '+fmt(row.low)+'–'+fmt(row.high)+' m/s<p>Bypass share '+Math.round(100*row.bypass_lps/row.total_lps)+'%</p><p>Uniformity floor '+fmt(floor)+' m/s</p><strong>'+(row.mps>=floor?'Central estimate meets screen':'Central estimate below floor')+'</strong>'
}
for(const id of ['shaft','slot','drift','defect']) $(id).onchange=lowFlow
lowFlow()
function graph(){
 let mode=$('mode').value, rpm=mode==='rpm',a=study.results[1][mode], keys=Object.keys(a), k=keys[+$('rate').value],ym=rpm?15:9
 $('setting').textContent=k+(rpm?' RPM per prop':' W total shaft power')
 let x=v=>52+550*(+v-keys[0])/(keys.at(-1)-keys[0]),y=v=>221-195*v/ym, h=''
 function text(x,y,s){return '<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="13" fill="#33555a">'+s+'</text>'}
 for(let v=0;v<=ym;v+=3) h+='<path d="M52 '+y(v)+'H602" stroke="#d1dedb"/>'+text(25,y(v)+4,v)
 for(let j of keys)h+=text(x(j),241,rpm?j/1000:j)
 h+=text(322,261,rpm?'Loaded speed (thousand RPM)':'Total shaft power (W)')+text(35,13,'m/s')
 for(let n of [1,4]){
 let d=study.results[n][mode],p=j=>rpm?d[j].central:d[j],c=p(k),color=n===1?'#007260':'#b84c1d'
 h+='<polyline fill="none" stroke-width="3" stroke="'+color+'" points="'+keys.map(j=>x(j)+','+y(p(j).mps)).join(' ')+'"/><circle cx="'+x(k)+'" cy="'+y(c.mps)+'" r="6" fill="'+color+'"/>'
 $(n===1?'one':'four').innerHTML=(n===1?'One cassette':'Four in parallel')+'<span class="big">'+c.mps.toFixed(2)+' m/s</span>'+Math.round(c.cfm)+' CFM · '+c.shaft_W.toFixed(1)+' W shaft · '+Math.round(c.Pa)+' Pa<small>'+(rpm?'Scenarios '+d[k].low.toFixed(1)+'–'+d[k].high.toFixed(1)+' m/s':Math.round(c.rpm)+' RPM each')+'</small>'
 }
 $('graph').innerHTML=h
}
function draw(){
 const key=$('shape').value, [n,s]=key.split('-'),f=fields['5mm-'+n][s],k=+$('k').value
 const grid=f.grid.flat().map(a=>a[0]),average=a=>a.reduce((x,y)=>x+y)/a.length
 const profile=(u,j,sign)=>Math.sqrt(u*u+k*sign*Math.min(1,Math.max(-1,j))/16)
 const signs=[-1,1].map(s=>grid.map((v,i)=>profile(v,i%3-1,s)))
 const peak=a=>Math.max(...a.map(v=>Math.abs(v/average(a)-1)))
 let sign=peak(signs[0])>peak(signs[1])?-1:1
 let mean=average(signs[(sign+1)/2]),a=maps[key].map((v,i)=>100*(profile(v,(i%91-45)/20,sign)/mean-1))
 let l=Math.max(...a.map(Math.abs)),ctx=$('plane').getContext('2d')
 for(let i=0;i<a.length;i++){
 let q=a[i]/l,v=q<0?[8,102,156]:[181,67,22]
 ctx.fillStyle='rgb('+[247,246,235].map((x,j)=>Math.round(x+(v[j]-x)*Math.abs(q))).join(',')+')'
 ctx.fillRect(i%91*5,(90-Math.floor(i/91))*5,5,5)
 }
 ctx.lineWidth=2;ctx.strokeStyle='#123a42'
 for(let size of [0,1,2])for(let j of [0,1,2]){
 ctx.beginPath();ctx.arc(127.5+100*size,127.5+100*j,5,0,Math.PI*2);ctx.fillStyle='white';ctx.fill();ctx.stroke()}
 ctx.beginPath();ctx.arc(227.5,227.5,53.75,0,Math.PI*2);ctx.stroke()
 $('lo').textContent='−'+l.toFixed(3)+'%';$('hi').textContent='+'+l.toFixed(3)+'%'
 $('uniform').innerHTML='<b class="big">±'+study.uniformity[key][k].toFixed(3)+'%</b>Max deviation among nine points<br>Peak tilt '+f.max_angle_deg.toFixed(3)+'°'
}
$('mode').onchange=()=>{$('rate').max=$('mode').value==='rpm'?7:3;$('rate').value=$('mode').value==='rpm'?3:2;graph()}
$('rate').oninput=graph;$('shape').onchange=$('k').onchange=draw
for(let i=0;i<9;i++)$('grid').innerHTML+='<input step="0.01" type="number" min="0" placeholder="m/s" aria-label="Point '+(i+1)+'">'
$('grid').oninput=()=>{
 let v=[...document.querySelectorAll('#grid input')].map(a=>a.valueAsNumber)
 if(v.some(x=>!(x>0))){$('check').textContent='Enter nine positive readings.';return}
 let m=v.reduce((x,y)=>x+y)/9,p=100*Math.max(...v.map(x=>Math.abs(x/m-1)))
 $('check').textContent='Mean '+m.toFixed(2)+' m/s. Peak deviation '+p.toFixed(2)+'%. '+(p<=2?'Inside':'Outside')+' the ±2% spatial goal.'
}
graph();draw()
</script></html>"""


def main():
    """Embed the calculated curves and decimated axial planes, without dependencies."""
    s = json.loads((OUT / "study.json").read_text())
    bypass = json.loads((OUT / "bypass.json").read_text())
    for report in (s, bypass):
        for name, h in report["hashes"].items():
            if digest(CAD.parents[2] / name) != h:
                raise ValueError(name)
    f = json.loads((OUT / "fields.json").read_text())
    maps = {}
    for name, h in f["planes"].items():
        if digest(OUT / name) != h:
            raise ValueError(name)
        maps[name[6:-4]] = np.load(OUT / name)[:, :, 0].round(8).ravel().tolist()
    html = (
        HTML.replace("STUDY_DATA", json.dumps(s))
        .replace("BYPASS_DATA", json.dumps(bypass))
        .replace("FIELD_DATA", json.dumps(f))
        .replace("MAP_DATA", json.dumps(maps))
    )
    (CAD / "Airflow.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    main()
