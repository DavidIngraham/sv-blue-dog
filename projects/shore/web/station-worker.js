// The browser station is the Rust application, including its edge and
// authorization decisions. This worker supplies storage, a clock and bytes.
const encode = new TextEncoder(),
  decode = new TextDecoder("utf-8", { fatal: true });
let db, machine, session, start, anchor, stopped;
const baseUTC = 1800000000;

function database() {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open("blue.static.station.v1", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("journal");
    open.onsuccess = () => resolve(open.result);
    open.onerror = () => reject(open.error);
  });
}
function checkpoint(value) {
  const write = value !== undefined;
  return new Promise((resolve, reject) => {
    const tx = db.transaction("journal", write ? "readwrite" : "readonly"),
      store = tx.objectStore("journal");
    const req = write ? store.put(value, session) : store.get(session);
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = () => reject(tx.error || Error("Checkpoint interrupted"));
  });
}
function clock() {
  return start + Math.floor((performance.now() - anchor) / 1000);
}
function call(request) {
  const data = encode.encode(JSON.stringify({ now: clock(), request }));
  const ptr = machine.alloc(data.length);
  new Uint8Array(machine.memory.buffer, ptr, data.length).set(data);
  const len = machine.call();
  const out = new Uint8Array(machine.memory.buffer, machine.result(), len);
  if (request.op === "export") return out.slice();
  return JSON.parse(decode.decode(out));
}
async function open(req) {
  session = req.session;
  db = await database();
  const prior = await checkpoint();
  const response = await fetch(
    new URL("./blue_station.wasm", import.meta.url),
    { credentials: "omit", mode: "same-origin" },
  );
  if (!response.ok) throw Error("Missing station WebAssembly");
  const { instance } = await WebAssembly.instantiate(
    await response.arrayBuffer(),
    {},
  );
  machine = instance.exports;
  start = baseUTC;
  if (prior) {
    const restored = JSON.parse(decode.decode(prior.state));
    if (!restored.ok) throw Error("Invalid saved browser station");
    req.seed = restored.value;
    start =
      prior.utc + Math.max(0, Math.floor((Date.now() - prior.wall) / 1000));
  }
  anchor = performance.now();
}
let waiting = [],
  replay = false,
  active = false;
// Coalesce concurrent boat updates into one atomic IndexedDB commit. No
// mutation is acknowledged before persistence. A failed store closes this
// worker to further requests until a deliberate reload.
async function flush() {
  const batch = waiting;
  waiting = [];
  let changed = false;
  const replies = [];
  try {
    if (stopped) throw stopped;
    for (const { id, request: q } of batch) {
      if (!machine) {
        if (q.op !== "init") throw Error("Boot the station first");
        await open(q);
      } else if (q.op === "init" || q.op === "export")
        throw Error("Private station operation");
      const result = call(q);
      // Entering replay invalidates incomplete reviews in the Rust station.
      // Persist that transition even if no boat steps before a reload.
      if (result.ok && q.op === "snapshot" && result.value.replay !== replay) {
        replay = result.value.replay;
        changed = true;
      }
      if (
        !["public", "snapshot", "preflight", "events", "summary"].includes(q.op)
      )
        changed = true;
      replies.push({ id, ...result });
    }
    if (changed)
      await checkpoint({
        utc: clock(),
        wall: Date.now(),
        state: call({ op: "export" }),
      });
    for (const r of replies) postMessage(r);
  } catch (e) {
    stopped = e;
    for (const { id } of batch)
      postMessage({ id, error: String(e.message || e) });
  }
  if (waiting.length) setTimeout(flush, 8);
  else active = false;
}
onmessage = ({ data }) => {
  waiting.push(data);
  if (!active) {
    active = true;
    setTimeout(flush, 8);
  }
};
