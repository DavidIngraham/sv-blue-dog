// The WASM adapter owns the virtual clock. Recreate views after possible memory growth.
export async function engine(binary) {
  // Share compiled instructions across a fleet, never a solver or its memory.
  const instance = await WebAssembly.instantiate(binary, {});
  const e = (instance.instance || instance).exports;
  const decoder = new TextDecoder();
  function read(p) {
    const v = JSON.parse(
      decoder.decode(new Uint8Array(e.memory.buffer, p, e.output_len())),
    );
    if (v?.error) throw Error(v.error);
    return v;
  }
  function send(fn, batch) {
    const data = new TextEncoder().encode(JSON.stringify(batch));
    const p = e.input(data.length);
    new Uint8Array(e.memory.buffer, p, data.length).set(data);
    return read(fn());
  }
  return {
    start: (batch) => send(e.start, batch),
    startInteractive: (batch) => send(e.start_interactive, batch),
    preview: (batch) => send(e.preview, batch),
    previewInteractive: (batch) => send(e.preview_interactive, batch),
    score: (batch) => send(e.score, batch),
    steer: (helm, commit = true) => send(commit ? e.steer : e.preview_steer, helm),
    objective: (target, commit = false, deadlineMs = null, dock = false) =>
      send(e.objective, [target, commit, deadlineMs, dock]),
    loiter: (center, radius, dwell, commit = false, deadlineMs = null) =>
      send(e.loiter, [center, radius, dwell, commit, deadlineMs]),
    hold: () => read(e.hold()),
    interlock: (open) => read(e.interlock(Number(open))),
    supportsLoiter: typeof e.loiter === "function",
    memoryBytes: () => e.memory.buffer.byteLength,
    advance(ms, inhibit = false) {
      if (!Number.isSafeInteger(ms) || ms < 0 || ms > 0xffffffff)
        throw Error("Invalid virtual time");
      if (inhibit) read(e.hold());
      return read(e.advance(ms));
    },
  };
}
