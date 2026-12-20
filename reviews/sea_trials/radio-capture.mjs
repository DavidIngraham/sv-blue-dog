// Reproduce a twelve-boat LoRa acquisition burst from the staged public
// solver. No station session or field source can supply an observation.
// These private test inputs are never included in the public replay.
import {readFile,writeFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import assert from "node:assert/strict";

const home=resolve(process.argv[2]);
const asset=(name)=>resolve(home,"sim",name);
const {Vessel,conditions}=await import(pathToFileURL(asset("vessel.js")));
const bundle=JSON.parse(await readFile(asset("cartridge.json")));
const module=await WebAssembly.compile(Buffer.from(bundle.wasm,"base64"));
const start=bundle.meta.valid_from;
const reports=[];
for(let i=0;i<12;i++) {
  const id="sc"+String(i+1).padStart(2,"0");
  const job=Object.values(bundle.jobs)[i%6];
  const v=await Vessel.create(bundle,module,id,i,{
    ...conditions(job),wind:3,wave:0.08,swell:0.05,
  },start);
  v.epoch=start*1000+i;
  const packet=v.status({active:"LoRa",mode:"Auto",generation:1,reason:"Cat-M down"},null);
  assert.equal(packet.vessel_id,id);
  assert.equal(packet.payload.path,"LoRa");
  assert(packet.payload.pose?.ms>0);
  reports.push(packet);
}
const bytes=reports.map(v=>Buffer.byteLength(JSON.stringify(v)));
console.log({solver:bundle.wasm_sha256,bytes});
await writeFile(process.argv[3],reports.map(v=>JSON.stringify(v)).join("\n")+"\n");
