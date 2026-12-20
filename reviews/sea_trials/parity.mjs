// Run the actual offline WebAssembly solver without station, network or clock.
// All target changes are the same local simulator preview and commit sequence.
import {strict as assert} from "node:assert";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {join} from "node:path";

const [site, input] = process.argv.slice(2);
const read = name => JSON.parse(readFileSync(name, "utf8"));
const c = read(join(site, "cartridge.json")), bytes = Buffer.from(c.wasm,"base64");
const hash = x => createHash("sha256").update(x).digest("hex");
assert.equal(hash(bytes), c.wasm_sha256);
const mod = new WebAssembly.Module(bytes);
assert.deepEqual(WebAssembly.Module.imports(mod), []);
const probe = read(input);
const runs = [];
for (const row of probe.jobs){
    const e=new WebAssembly.Instance(mod,{}).exports;
    function invoke(name, data, ...args){
        if (data!=null){
            const ptr=e.input(data.length);
            new Uint8Array(e.memory.buffer,ptr,data.length).set(data);
        }
        const p=e[name](...args);
        const answer=JSON.parse(Buffer.from(e.memory.buffer,p,e.output_len()).toString("utf8"));
        assert(!answer.error, name+" "+answer.error);
        return answer;
    }
    const job=Buffer.from(row.input,"utf8");
    assert.equal(hash(job),row.sha256);
    assert.equal(invoke("preview",job).permitted,true);
    invoke("start",job);
    const maxAbs={positionM:0,estimateM:0,energyWh:0,angleRad:0};
    let frames=0, mismatches=0, firstMismatch=null, end=null;
    for (const point of row.points) {
        const reply=invoke("advance",null,point.ms,0);
        const f=reply.frame;
        const leg=reply.goal?.state ?? "launch";
        const diff=function(field,expect,seen) {
            if (expect===seen) return;
            mismatches++;
            if (!firstMismatch)firstMismatch={ms:point.ms,field,expect,seen};
        };
        function compare(key, x,y){
            assert(Number.isFinite(x)&&Number.isFinite(y));
            maxAbs[key]=Math.max(maxAbs[key],Math.abs(x-y));
        }
        diff("clock",point.ms,f.ns/1e6);
        diff("phase",point.phase,leg);
        diff("mode",point.mode,f.command.mode);
        diff("actuating",point.actuating,f.supervisor.enabled);
        diff("gate",point.gate,f.geography.reason);
        diff("fix valid",point.estimate!==null,f.estimate.nav_valid);
        for (let i=0;i<2;i++)compare("positionM",point.position[i],f.p[i]);
        if(point.estimate!==null && f.estimate.nav_valid){
            compare("estimateM",point.estimate[0],f.estimate.x);
            compare("estimateM",point.estimate[1],f.estimate.y);
        }
        compare("energyWh",point.wh,f.energy_j/3600);
        compare("angleRad",point.heading,f.command.heading);
        for(const angle of ["yaw","roll","sail"])compare("angleRad",point[angle],f.estimate[angle]);
        if(point.ms===row.goal.at_ms){
            for (const commit of [false,true]){
                const g=row.goal;
                const d=Buffer.from(JSON.stringify([g.center,g.radius_m,g.dwell_s,commit]),"utf8");
                assert.equal(invoke("loiter",d).permitted,true);
            }
        }
        frames++;
        if(reply.metrics){
            end={ms:point.ms,terminal:reply.metrics.terminal,fault:reply.metrics.fault,requestMs:reply.metrics.request_ms};
            break;
        }
    }
    runs.push({case:row.case,input:row.sha256,frames,mismatches,firstMismatch,maxAbs,end});
}
console.log(JSON.stringify({runtime:process.version,solver:c.wasm_sha256,runs}));
