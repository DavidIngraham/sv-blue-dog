/* Build the offline overlay and a static preview using only local assets. */
const fs=require('node:fs'),path=require('node:path');
const mods=path.resolve('projects/simulation/replay/node_modules');

const out='projects/ethernet_ais/cad/E2/Choke/',work='build/analysis/ais/ethernet/choke/';
const files={'three':mods+'/three/build/three.module.min.js','core':mods+'/three/build/three.core.min.js','three/examples/jsm/controls/OrbitControls.js':mods+'/three/examples/jsm/controls/OrbitControls.js'};
const imports={};
for(const [name,file] of Object.entries(files)) imports[name]='data:text/javascript;base64,'+Buffer.from(fs.readFileSync(file,'utf8').replaceAll('./three.core.min.js','core')).toString('base64');
const js=fs.readFileSync('projects/ethernet_ais/analysis/e2_scene.js','utf8');
const raw=JSON.parse(fs.readFileSync(out+'field.json'));
const fields=Object.fromEntries(['bare-10-12-2','single-10-12-2','best-12-12-2'].map(k=>[k,raw[k]]));
const models=JSON.parse(fs.readFileSync(work+'model.json')).filter(x=>x[0]!==236);
const html=fs.readFileSync('projects/ethernet_ais/analysis/e2_scene.html','utf8')+'<script>window.STUDY='+JSON.stringify({models,fields})+';<\/script><script type="importmap">'+JSON.stringify({imports})+'</script><script type="module">'+js+'<\/script><!--'+fs.readFileSync(mods+'/three/LICENSE')+'-->';
fs.writeFileSync(out+'patterns.html',html);
(async()=>{
const {chromium}=require(mods+'/playwright-core');
const b=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true,args:['--enable-unsafe-swiftshader','--disable-background-networking']});
try{
const p=await b.newPage({viewport:{width:1570,height:880}});
p.on('pageerror',err=>console.log(err.message));
await p.route('**/*',route=>route.request().url().startsWith('file:')?route.continue():route.abort());
await p.goto(require('node:url').pathToFileURL(path.resolve(out+'patterns.html')).href);
await p.waitForFunction(()=>window.done,null,{timeout:15000});
await p.screenshot({path:out+'patterns.png',fullPage:true});
console.log(await p.locator('.stats').allTextContents());
await p.selectOption('#freq','1');await p.selectOption('#mode','co');
await p.screenshot({path:out+'vertical.png',fullPage:true});
}finally{await b.close()}
})();
