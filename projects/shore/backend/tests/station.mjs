// UTF-8 JSON adapter only. Exercise the shipped WASM exports directly, without
// a shadow copy of station decisions, including a new instance on recovery.
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";

const compiled = await WebAssembly.compile(readFileSync(process.argv[2]));
let app;
const encode = new TextEncoder();
const decode = new TextDecoder();
for await (const line of createInterface({ input: process.stdin })) {
  const req = JSON.parse(line);
  if (!app || req.request.op === "init") {
    app = (await WebAssembly.instantiate(compiled, {})).exports;
  }
  const bytes = encode.encode(line);
  const start = app.alloc(bytes.length);
  new Uint8Array(app.memory.buffer, start, bytes.length).set(bytes);
  const length = app.call();
  const out = new Uint8Array(app.memory.buffer, app.result(), length);
  process.stdout.write(decode.decode(out) + "\n");
}
