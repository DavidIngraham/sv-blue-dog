/** Line-framed host composition: the host supplies public native facts. */
import {createInterface} from 'node:readline';
import {renderFaultTree,mermaid} from './graph.mjs';
const lines=createInterface({input:process.stdin}),input=lines[Symbol.asyncIterator]();
const send=message=>process.stdout.write(JSON.stringify(message)+'\n');
try{
 const first=await input.next();if(first.done)throw Error('Missing render request');
 const request=JSON.parse(first.value);let next=0;
 const rpc=async(method,params)=>{const id=++next;send({id,method,params});const line=await input.next();if(line.done)throw Error('Native fact provider closed');const reply=JSON.parse(line.value);if(reply.id!==id)throw Error('Native reply identity mismatch');if(reply.error)throw Error(reply.error);return reply.result;};
 const drawing=await renderFaultTree(rpc,request.view,request.referenceFlags);
 send({result:{drawing,mermaid:mermaid(drawing,request.direction??'BT')}});
}catch(error){send({error:{name:error.name,message:error.message}});process.exitCode=1;}
finally{lines.close();}
